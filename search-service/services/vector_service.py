import os
import logging
from typing import List, Optional
from PIL import Image
from io import BytesIO
from qdrant_client import QdrantClient, models
from fastembed import SparseTextEmbedding
from embedding.siglip_encoder import SigLIPEncoder
from models.search import SearchProduct, SearchFilters
from ocr.ocr_service import OCRService
from reranker.reranker_service import RerankerService

logger = logging.getLogger(__name__)

class VectorSearchService:
    _instance = None
    
    def __new__(cls):
        # Singleton to prevent reloading model into memory per request
        if cls._instance is None:
            cls._instance = super(VectorSearchService, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
            
        self.qdrant_url = os.getenv("QDRANT_URL", "http://qdrant:6333")
        self.collection_name = "products"
        
        logger.info(f"[VectorSearch] Initializing Qdrant client at {self.qdrant_url}")
        self.client = QdrantClient(url=self.qdrant_url)
        
        logger.info("[VectorSearch] Booting SigLIP Encoder...")
        self.encoder = SigLIPEncoder()
        
        logger.info("[VectorSearch] Booting FastEmbed SparseTextEmbedding (BM25)...")
        self.sparse_encoder = SparseTextEmbedding(model_name="Qdrant/bm25")

        logger.info("[VectorSearch] Booting OCRService Pipeline...")
        self.ocr_service = OCRService()

        logger.info("[VectorSearch] Booting RerankerService...")
        self.reranker_service = RerankerService()
        
        self._initialized = True

    def search_by_image(self, image_bytes: bytes, limit: int = 10) -> List[SearchProduct]:
        """
        Takes raw image bytes, converts to vector, queries Qdrant, 
        and maps response to standardized SearchProduct models.
        """
        try:
            # Load as PIL
            img = Image.open(BytesIO(image_bytes))
            
            # 1. Generate Vector
            logger.info("[VectorSearch] Encoding image to vector space...")
            query_vector = self.encoder.get_image_embedding(img)
            
            # 2. Query Qdrant
            logger.info(f"[VectorSearch] Querying collection '{self.collection_name}' with limit={limit}")
            search_result = self.client.query_points(
                collection_name=self.collection_name,
                query=query_vector,
                limit=limit,
                with_payload=True
            ).points
            
            # 3. Map back to our shared domain model
            products = []
            for point in search_result:
                p = point.payload
                score = point.score
                
                products.append(SearchProduct(
                    product_id=str(p.get("product_id")),
                    name=p.get("name", "Unknown Product"),
                    price=p.get("price"),
                    brand=p.get("brand"),
                    category=p.get("category"),
                    image_url=p.get("image_url"),
                    relevance_score=float(score)
                ))
            
            logger.info(f"[VectorSearch] Found {len(products)} matching candidates.")
            return products
            
        except Exception as e:
            logger.error(f"[VectorSearch] CRITICAL FAIL during image search: {e}")
            raise e
            
    def search_by_text(self, text_query: str, limit: int = 10) -> List[SearchProduct]:
        """
        Text-to-Image cross modal search: encode user text, match against product images.
        """
        try:
            # 1. Generate Text Vector (SigLIP shared embedding space!)
            query_vector = self.encoder.get_text_embedding(text_query)
            
            # 2. Query - we query extra candidates for reranking
            rerank_limit = max(50, limit * 5)
            logger.info(f"[VectorSearch] Querying for {rerank_limit} initial candidates for reranking...")
            search_result = self.client.query_points(
                collection_name=self.collection_name,
                query=query_vector,
                limit=rerank_limit,
                with_payload=True
            ).points
            
            # 3. Prepare for reranking
            candidates = []
            for point in search_result:
                p = point.payload
                prod = SearchProduct(
                    product_id=str(p.get("product_id")),
                    name=p.get("name", "Unknown Product"),
                    price=p.get("price"),
                    brand=p.get("brand"),
                    category=p.get("category"),
                    image_url=p.get("image_url"),
                    relevance_score=float(point.score)
                )
                # Build rich content context
                desc = p.get("description", "")
                ocr = p.get("ocr_text", "")
                full_text = f"{prod.name} | {prod.brand} | {prod.category} | {desc} {ocr}".strip()
                candidates.append((prod, full_text))

            # 4. Skip Reranker for performance, return direct Qdrant matches
            logger.info("[VectorSearch] Skipping deep cross-encoder reranking for performance...")
            return [c[0] for c in candidates[:limit]]
        except Exception as e:
            logger.error(f"[VectorSearch] CRITICAL FAIL during text-vector search: {e}")
            raise e

    def _build_qdrant_filter(self, filters: SearchFilters) -> Optional[models.Filter]:
        """
        Translates user application filters into native Qdrant filter object.
        Currently supports Price Range, Brand match, and Category match.
        """
        if not filters:
            return None
            
        conditions = []
        
        # 1. Brand Filter (Keyword exact match)
        if filters.brand and filters.brand.strip():
            conditions.append(
                models.FieldCondition(
                    key="brand",
                    match=models.MatchValue(value=filters.brand.strip())
                )
            )
            
        # 2. Category Filter (Keyword exact match)
        if filters.category and filters.category.strip():
            conditions.append(
                models.FieldCondition(
                    key="category",
                    match=models.MatchValue(value=filters.category.strip())
                )
            )
            
        # 3. Price Range Filter
        price_range = {}
        if filters.price_min is not None:
            price_range["gte"] = float(filters.price_min)
        if filters.price_max is not None:
            price_range["lte"] = float(filters.price_max)
            
        if price_range:
            conditions.append(
                models.FieldCondition(
                    key="price",
                    range=models.Range(**price_range)
                )
            )
            
        if not conditions:
            return None
            
        return models.Filter(must=conditions)

    def hybrid_search(self, text_query: str = None, image_bytes: bytes = None, filters: SearchFilters = None, limit: int = 10) -> List[SearchProduct]:
        """
        Executes sophisticated Hybrid Search by fusing multiple queries using RRF (Reciprocal Rank Fusion).
        Supports combinations of:
        1. Image Only -> Dense Image search
        2. Text Only -> Dense Text search + BM25 sparse search
        3. Image + Text -> Fuses (Dense Image, Dense Text, BM25 sparse) for the absolute best context
        Additionally integrates metadata-based filtering (Brand, Price, Category) applied at fusion time.
        """
        try:
            prefetch_queries = []
            
            # 0. Prepare Global Filter
            qdrant_filter = self._build_qdrant_filter(filters)
            if qdrant_filter:
                logger.info(f"[HybridSearch] Applying metadata filters: {filters.model_dump(exclude_none=True)}")
            
            # --- MULTI-MODAL ANALYSIS ---
            
            # Step A: Image Vision processing
            ocr_detected_text = ""
            if image_bytes:
                logger.info("[HybridSearch] Phase 1: Vision Analysis (Dense & OCR)")
                img = Image.open(BytesIO(image_bytes))
                dense_image_vector = self.encoder.get_image_embedding(img)
                prefetch_queries.append(
                    models.Prefetch(query=dense_image_vector, limit=limit * 5)
                )
                
                # OCR Extraction: Scan the actual image for readable text (brands, models, labels)
                ocr_detected_text = self.ocr_service.extract_text_from_bytes(image_bytes)

            # Step B: Prepare the final context string for Keyword/Semantic matching
            # We combine human query + OCR keywords to maximize sparse vector hits!
            combined_text_context = ""
            if text_query and text_query.strip():
                combined_text_context += text_query.strip()
            if ocr_detected_text:
                combined_text_context += " " + ocr_detected_text
            
            final_text_input = combined_text_context.strip()

            # Step C: Process textual context (Human Query OR OCR detected keywords)
            if final_text_input:
                logger.info(f"[HybridSearch] Phase 2: Text Analysis on combined context: '{final_text_input}'")
                
                # Branch B: Semantic Text understanding (Dense)
                # (We only use manual query for semantic Dense match to keep intent pure,
                #  while using the full combined OCR for keyword sparse match)
                dense_text_search_input = text_query.strip() if (text_query and text_query.strip()) else ocr_detected_text
                dense_text_vector = self.encoder.get_text_embedding(dense_text_search_input)
                prefetch_queries.append(
                    models.Prefetch(query=dense_text_vector, limit=limit * 5)
                )

                # Branch C: Exact Keyword matching (Sparse/BM25)
                # Boosted using BOTH original prompt AND everything OCR found in image!
                sparse_embeddings = list(self.sparse_encoder.embed([final_text_input]))
                if sparse_embeddings:
                    s_vec = sparse_embeddings[0]
                    sparse_qdrant = models.SparseVector(
                        indices=s_vec.indices.tolist(),
                        values=s_vec.values.tolist()
                    )
                    prefetch_queries.append(
                        models.Prefetch(query=sparse_qdrant, using="bm25", limit=limit * 5)
                    )
            
            if not prefetch_queries:
                logger.warning("[HybridSearch] Executed without any valid input. Returning empty list.")
                return []

            # 3. Execute Fusion Query (RRF seamlessly handles 1, 2, or 3 branches)
            # OPTIMIZED: We fetch a tailored set of candidates. Lower count = FASTER reranking on CPU!
            rerank_limit = 20
            logger.info(f"[HybridSearch] Executing RRF Fusion for top {rerank_limit} candidates...")
            search_result = self.client.query_points(
                collection_name=self.collection_name,
                prefetch=prefetch_queries,
                query=models.FusionQuery(
                    fusion=models.Fusion.RRF
                ),
                query_filter=qdrant_filter, # Applies to all prefetch branches automatically
                limit=rerank_limit,
                with_payload=True
            ).points

            # 4. Prepare for Reranking (if we have text context to rerank against)
            rerank_query = text_query.strip() if (text_query and text_query.strip()) else ocr_detected_text
            
            candidates = []
            for point in search_result:
                p = point.payload
                prod = SearchProduct(
                    product_id=str(p.get("product_id")),
                    name=p.get("name", "Unknown Product"),
                    price=p.get("price"),
                    brand=p.get("brand"),
                    category=p.get("category"),
                    image_url=p.get("image_url"),
                    relevance_score=float(point.score)
                )
                desc = p.get("description", "")
                ocr = p.get("ocr_text", "")
                full_text = f"{prod.name} | {prod.brand} | {prod.category} | {desc} {ocr}".strip()
                candidates.append((prod, full_text))
                
            # Bypass cross-encoder reranking for extreme performance. RRF is good enough!
            final_products = [c[0] for c in candidates[:limit]]
            logger.info(f"[HybridSearch] Skipped slow reranking for performance. Returning top {len(final_products)} candidates.")
            return final_products

        except Exception as e:
            logger.error(f"[HybridSearch] CRITICAL FAIL: {e}")
            raise e
