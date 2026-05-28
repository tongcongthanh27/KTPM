import pandas as pd
import pymysql
import os
from pathlib import Path

# Database connection settings (matching docker-compose for product-service)
DB_SETTINGS = {
    "host": "localhost",
    "port": 3307, # Mapped port in docker-compose
    "user": "app_user",
    "password": "app_password",
    "database": "product_db"
}

def sync_products():
    print("Connecting to MySQL (product_db)...")
    try:
        conn = pymysql.connect(**DB_SETTINGS)
        cursor = conn.cursor()
    except Exception as e:
        print(f"Connection failed: {e}. Make sure bookstore-mysql is running and port 3307 is mapped.")
        return

    # Load product.csv
    csv_path = Path("product.csv")
    if not csv_path.exists():
        print("product.csv not found.")
        return
    
    df = pd.read_csv(csv_path)
    print(f"Found {len(df)} products in CSV.")

    # Clear existing products to avoid conflicts and ensure clean sync
    print("Clearing existing products in core_book...")
    cursor.execute("DELETE FROM core_book")
    
    # Ingest products
    # core_book table structure based on models.py:
    # id, external_id, name, product_type, brand, price, stock, short_description, description, 
    # attributes, rating_average, review_count, quantity_sold, created_at, ...
    
    sql = """
        INSERT INTO core_book (
            id, name, product_type, brand, price, stock, 
            short_description, description, attributes, 
            rating_average, review_count, quantity_sold, 
            image_base_url, image_large_url, image_medium_url, 
            image_small_url, image_thumbnail_url,
            source_category, source_brand, created_at
        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
    """
    
    records = []
    for _, row in df.iterrows():
        # Map fields
        records.append((
            int(row['id']),
            str(row['name']),
            str(row['product_type']),
            str(row['brand']),
            float(row['price']),
            int(row['stock']),
            str(row['short_description']),
            str(row['description']),
            str(row['attributes']),
            float(row['rating_average']),
            int(row['review_count']),
            int(row['quantity_sold']),
            str(row['image_url']),
            "", "", "", "", # Image URL variants
            str(row['product_type']),
            str(row['brand'])
        ))
    
    print(f"Inserting {len(records)} records...")
    cursor.executemany(sql, records)
    conn.commit()
    print("Sync complete.")
    conn.close()

if __name__ == "__main__":
    sync_products()
