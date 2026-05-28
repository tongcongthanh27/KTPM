import os
import logging
import psycopg2
from psycopg2.extras import RealDictCursor
import requests
from PIL import Image
from io import BytesIO
from qdrant_client import QdrantClient
from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, VectorParams, PointStruct, SparseVectorParams, Modifier, SparseIndexParams
import concurrent.futures
from fastembed import SparseTextEmbedding

# Import our existing encoder
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from embedding.siglip_encoder import SigLIPEncoder
from ocr.ocr_service import OCRService

# Configure Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger("indexer")

# Settings from environment
POSTGRES_URL = os.getenv("POSTGRES_URL", "postgresql://ecom_user:ecom_password@ecom-postgres:5432/ecom_db")
# Important: Inside docker compose network, target name is 'qdrant'
QDRANT_URL = os.getenv("QDRANT_URL", "http://qdrant:6333") 
COLLECTION_NAME = "products"
BATCH_SIZE = 10  # Number of images to embed at once

def download_image(url):
    try:
        response = requests.get(url, timeout=5, headers={"User-Agent": "Mozilla/5.0"})
        response.raise_for_status()
        raw_bytes = response.content
        img = Image.open(BytesIO(raw_bytes)).convert("RGB")
        return img, raw_bytes
    except Exception as e:
        logger.warning(f"Failed to download image {url}: {e}")
        return None, None

def main():
    logger.info("Initializing SigLIP Encoder...")
    encoder = SigLIPEncoder()
    
    logger.info("Initializing OCR Service...")
    ocr_service = OCRService()
    
    logger.info("Connecting to Qdrant at %s...", QDRANT_URL)
    qdrant = QdrantClient(url=QDRANT_URL)
    
    logger.info("Initializing FastEmbed SparseTextEmbedding for BM25...")
    # Plan recommends BM25, fastembed provides lightweight models for this
    sparse_model = SparseTextEmbedding(model_name="Qdrant/bm25")
    
    # Determine dynamic dimension size by testing the model once
    logger.info("Determining model dimension size...")
    dummy_img = Image.new('RGB', (224, 224), color='red')
    dummy_vector = encoder.get_image_embedding(dummy_img)
    vector_size = len(dummy_vector)
    logger.info(f"Detected vector dimension size: {vector_size}")

    # Setup/Reset Qdrant Collection
    if qdrant.collection_exists(collection_name=COLLECTION_NAME):
        logger.info(f"Collection '{COLLECTION_NAME}' exists. Deleting it to restart fresh...")
        qdrant.delete_collection(collection_name=COLLECTION_NAME)
    
    logger.info(f"Creating collection '{COLLECTION_NAME}' with dense & sparse vectors...")
    qdrant.create_collection(
        collection_name=COLLECTION_NAME,
        # Dense vector config (unnamed default or named, keeping default for backward compat compatibility if needed)
        vectors_config=VectorParams(size=vector_size, distance=Distance.COSINE),
        # Sparse vector config for keyword/BM25 search
        sparse_vectors_config={
            "bm25": SparseVectorParams(
                modifier=Modifier.IDF,
                index=SparseIndexParams(on_disk=True)
            )
        }
    )

    # 1. Fetch data from Postgres
    logger.info("Connecting to Postgres to fetch product data...")
    try:
        conn = psycopg2.connect(POSTGRES_URL, cursor_factory=RealDictCursor)
        with conn.cursor() as cur:
            cur.execute("""
                SELECT product_id, name, category, brand, price, image_url, content 
                FROM search_products 
                WHERE image_url IS NOT NULL AND image_url LIKE 'http%';
            """)
            products = cur.fetchall()
        conn.close()
    except Exception as e:
        logger.error(f"Failed to connect to Postgres: {e}")
        return

    logger.info(f"Found {len(products)} products with valid image URLs.")
    if not products:
        logger.error("No products found. Aborting.")
        return

    points = []
    success_count = 0
    
    # Loop in batches to save memory and parallelize
    for i in range(0, len(products), BATCH_SIZE):
        batch_products = products[i : i + BATCH_SIZE]
        logger.info(f"Processing batch {i // BATCH_SIZE + 1}/{(len(products)-1)//BATCH_SIZE + 1}...")
        
        # Step A: Download images in parallel
        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
            # Map URLs to products to download
            future_to_product = {
                executor.submit(download_image, p['image_url']): p 
                for p in batch_products
            }
            
            ready_images = []
            ready_bytes = []
            ready_products = []
            
            for future in concurrent.futures.as_completed(future_to_product):
                p = future_to_product[future]
                try:
                    img, raw_bytes = future.result()
                    if img and raw_bytes:
                        ready_images.append(img)
                        ready_bytes.append(raw_bytes)
                        ready_products.append(p)
                except Exception as exc:
                     logger.warning(f"Processing exception for {p['image_url']}: {exc}")
            
        if not ready_images:
            continue
            
        # Step B: Run heavy batch SigLIP embedding
        # Step B: Run heavy batch SigLIP embedding + FastEmbed BM25
        try:
            logger.info(f"Generating embeddings for {len(ready_images)} images in this batch...")
            dense_vectors = encoder.get_batch_image_embeddings(ready_images)
            
            # Run OCR extraction sequentially (usually better memory/cpu management for models)
            logger.info("Extracting text from images via OCR...")
            ocr_texts = []
            for img_b in ready_bytes:
                try:
                    text = ocr_service.extract_text_from_bytes(img_b)
                    ocr_texts.append(text)
                except Exception as e:
                    logger.warning(f"OCR error: {e}")
                    ocr_texts.append("")

            # Prepare text corpus for sparse encoding 
            # combining attributes, product content, and text extracted directly from images via OCR!
            text_corpus = []
            for p, ocr_t in zip(ready_products, ocr_texts):
                combined = f"{p.get('name', '')} {p.get('brand', '')} {p.get('category', '')} {p.get('content', '')} {ocr_t}".strip()
                text_corpus.append(combined)

            logger.info(f"Generating BM25 sparse vectors...")
            sparse_embeddings = list(sparse_model.embed(text_corpus))
            
            # Step C: Format into Qdrant points with multiple vectors
            batch_points = []
            for idx, (prod, d_vec, s_vec, ocr_t) in enumerate(zip(ready_products, dense_vectors, sparse_embeddings, ocr_texts)):
                point_id = success_count + 1
                
                # Convert FastEmbed structure to dictionary shape Qdrant expects for sparse
                sparse_qdrant = {
                    "indices": s_vec.indices.tolist(),
                    "values": s_vec.values.tolist()
                }
                
                batch_points.append(PointStruct(
                    id=point_id,
                    vector={
                        "": d_vec, # "" is default unnamed dense vector
                        "bm25": sparse_qdrant
                    },
                    payload={
                        "product_id": prod["product_id"],
                        "name": prod["name"],
                        "category": prod["category"],
                        "brand": prod["brand"],
                        "price": prod["price"],
                        "image_url": prod["image_url"],
                        "description": prod.get("content", ""),
                        "ocr_text": ocr_t
                    }
                ))
                success_count += 1
            
            # Upsert to Qdrant
            qdrant.upsert(
                collection_name=COLLECTION_NAME,
                wait=True,
                points=batch_points
            )
            logger.info(f"Successfully indexed {len(batch_points)} items.")
            
        except Exception as e:
            logger.error(f"Failed batch embedding/upsert: {e}")

    logger.info(f"\n[COMPLETED] Successfully embedded and indexed {success_count} products into Qdrant!")

if __name__ == "__main__":
    main()
