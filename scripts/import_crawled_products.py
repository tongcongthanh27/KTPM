"""Import crawled product data into search_products table with image_url handling."""

import csv
import os
import re
import unicodedata
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import psycopg2
from psycopg2.extras import execute_values

SOURCE_CSV = Path("product_crawled.csv")
DATABASE_URL = "postgresql://ecom_user:ecom_password@ecom-postgres:5432/ecom_db"
TABLE_NAME = "search_products"
BATCH_SIZE = 200

def normalize_text(value: str | None) -> str:
    if not value: return ""
    normalized = unicodedata.normalize("NFKD", value)
    without_accents = "".join(
        character for character in normalized if not unicodedata.combining(character)
    )
    without_punctuation = re.sub(r"[^\w\s]", " ", without_accents.lower())
    return " ".join(without_punctuation.split())

def clean_text(value: str | None) -> str:
    if not value: return ""
    return " ".join(value.replace("\r", " ").replace("\n", " ").split())

@dataclass
class ParsedProduct:
    product_id: str
    name: str
    normalized_name: str
    product_type: str
    price: int | None
    rating: float | None
    review_count: int | None
    stock: int | None
    category: str
    brand: str
    content: str
    attributes: dict[str, Any]
    image_url: str
    created_at: datetime

def ensure_schema(conn):
    print("[*] Checking table schema and adding missing columns...")
    with conn.cursor() as cursor:
        # Ensure image_url exists in table
        cursor.execute(f"ALTER TABLE {TABLE_NAME} ADD COLUMN IF NOT EXISTS image_url TEXT;")
    conn.commit()

def parse_row(row: dict) -> ParsedProduct:
    # Clean values
    name = clean_text(row.get("name"))
    p_type = row.get("product_type", "general")
    
    desc = clean_text(row.get("description"))
    s_desc = clean_text(row.get("short_description"))
    content = " ".join(x for x in [s_desc, desc] if x)
    
    try:
        attrs = json.loads(row.get("attributes", "{}"))
    except:
        attrs = {}
        
    return ParsedProduct(
        product_id=str(row['id']), # Prefixing to prevent collision if necessary
        name=name,
        normalized_name=normalize_text(name),
        product_type=p_type,
        price=int(row.get("price", 0)),
        rating=float(row.get("rating_average", 0)),
        review_count=int(row.get("review_count", 0)),
        stock=int(row.get("stock", 0)),
        category=row.get("category", "Unknown"),
        brand=row.get("brand", "Unknown"),
        content=content or name,
        attributes=attrs,
        image_url=row.get("image_url", ""),
        created_at=datetime.now(timezone.utc)
    )

def main():
    if not SOURCE_CSV.exists():
        print(f"[X] Source {SOURCE_CSV} not found!")
        return
    
    print(f"[*] Connecting to postgres at {DATABASE_URL}...")
    try:
        conn = psycopg2.connect(DATABASE_URL)
    except Exception as e:
        print(f"[X] Failed to connect: {e}")
        return
    
    ensure_schema(conn)
    
    rows = []
    with open(SOURCE_CSV, 'r', encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append(parse_row(r))
    
    print(f"[*] Parsed {len(rows)} rows. Upserting to {TABLE_NAME}...")
    
    insert_sql = f"""
        INSERT INTO {TABLE_NAME} (
            product_id, name, normalized_name, product_type, price,
            rating, review_count, stock, category, brand,
            content, attributes, image_url, created_at
        ) VALUES %s
        ON CONFLICT (product_id) DO UPDATE SET
            name = EXCLUDED.name,
            normalized_name = EXCLUDED.normalized_name,
            product_type = EXCLUDED.product_type,
            price = EXCLUDED.price,
            rating = EXCLUDED.rating,
            review_count = EXCLUDED.review_count,
            stock = EXCLUDED.stock,
            category = EXCLUDED.category,
            brand = EXCLUDED.brand,
            content = EXCLUDED.content,
            attributes = EXCLUDED.attributes,
            image_url = EXCLUDED.image_url,
            created_at = EXCLUDED.created_at
    """
    
    payload = [
        (
            r.product_id, r.name, r.normalized_name, r.product_type, r.price,
            r.rating, r.review_count, r.stock, r.category, r.brand,
            r.content, json.dumps(r.attributes), r.image_url, r.created_at
        )
        for r in rows
    ]
    
    with conn.cursor() as cursor:
        execute_values(cursor, insert_sql, payload, page_size=BATCH_SIZE)
    conn.commit()
    conn.close()
    
    print(f"[OK] Successfully imported {len(payload)} items!")

if __name__ == "__main__":
    main()
