import csv
import json
import os
import django
from decimal import Decimal

# Setup Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from core.models import Product, Category

CSV_PATH = '/app/product_crawled.csv'  # Inside container

def main():
    print("Clearing existing data...")
    Product.objects.all().delete()
    Category.objects.all().delete()
    
    # Store categories
    categories = {}
    
    print(f"Reading from {CSV_PATH}...")
    with open(CSV_PATH, 'r', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        count = 0
        for row in reader:
            cat_name = row.get('category', 'Unknown')
            if cat_name not in categories:
                cat, _ = Category.objects.get_or_create(name=cat_name)
                categories[cat_name] = cat
                
            try:
                attrs = json.loads(row.get('attributes', '{}'))
            except:
                attrs = {}
                
            # Parse price safely
            try:
                price = Decimal(row.get('price', 0))
            except:
                price = Decimal(0)
                
            p = Product(
                id=int(row['id']),
                external_id=int(row['id']),
                name=row.get('name', ''),
                product_type=row.get('product_type', 'book'),
                category=categories[cat_name],
                brand=row.get('brand', ''),
                price=price,
                stock=int(row.get('stock', 0) or 0),
                short_description=row.get('short_description', ''),
                description=row.get('description', ''),
                attributes=attrs,
                rating_average=Decimal(row.get('rating_average', 0) or 0),
                review_count=int(row.get('review_count', 0) or 0),
                quantity_sold=int(row.get('quantity_sold', 0) or 0),
                image_base_url=row.get('image_url', ''),
                source_category=row.get('category', ''),
                source_brand=row.get('brand', '')
            )
            p.save()
            count += 1
            if count % 50 == 0:
                print(f"Imported {count} products...")
                
    print(f"Successfully imported {count} products!")

if __name__ == '__main__':
    main()
