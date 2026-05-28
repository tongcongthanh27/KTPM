import requests
import csv
import time
import random
import io

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept": "application/json, text/plain, */*",
    "Referer": "https://tiki.vn/"
}

CATEGORIES = {
    "Điện thoại": {"id": 1789, "type": "phone"},
    "Laptop": {"id": 1846, "type": "laptop"},
    "Thời trang": {"id": 931, "type": "clothes"},
    "Sách": {"id": 8322, "type": "book"},
    "Làm đẹp": {"id": 1520, "type": "beauty"},
    "Gia dụng": {"id": 1882, "type": "appliance"},
    "Giày dép": {"id": 1686, "type": "shoes"},
    "Bách hóa": {"id": 4384, "type": "groceries"},
    "Thể thao": {"id": 1975, "type": "sports"},
    "Thiết bị số": {"id": 1815, "type": "digital"},
    "Đồ chơi": {"id": 2549, "type": "toys"}
}

def fetch_products(cat_name, config, limit=30):
    print(f"[*] Crawling category: {config['type']}...")
    url = f"https://tiki.vn/api/v2/products?limit={limit}&category={config['id']}"
    try:
        r = requests.get(url, headers=HEADERS, timeout=10)
        if r.status_code != 200:
            print(f"[!] Error code {r.status_code} for {cat_name}")
            return []
        
        raw_items = r.json().get('data', [])
        extracted = []
        for i in raw_items:
            # Extracting the highest quality thumbnail available or main image
            img_url = i.get('thumbnail_url') or ''
            
            item = {
                "name": i.get('name', ''),
                "product_type": config['type'],
                "category": cat_name,
                "brand": i.get('brand_name', 'Unknown'),
                "price": int(i.get('price', 0)),
                "stock": random.randint(10, 100),
                "short_description": i.get('short_description', f"Sản phẩm {i.get('name')} chính hãng."),
                "description": i.get('short_description', ''),
                "attributes": "{}",
                "rating_average": float(i.get('rating_average', 0)),
                "review_count": int(i.get('review_count', 0)),
                "quantity_sold": random.randint(0, 1000),
                "image_url": img_url
            }
            # Only include items with valid images
            if img_url and "http" in img_url:
                extracted.append(item)
        
        print(f"[+] Collected {len(extracted)} items.")
        return extracted
    except Exception as e:
        print(f"[!] Exception crawling category.")
        return []

def main():
    all_products = []
    for cat, cfg in CATEGORIES.items():
        items = fetch_products(cat, cfg, limit=40)
        all_products.extend(items)
        time.sleep(1.5)  # Ethical polite scraping delay
    
    if not all_products:
        print("[X] FAILED to retrieve any products.")
        return

    output_file = "product_crawled.csv"
    fields = ["id", "name", "product_type", "category", "brand", "price", "stock", 
              "short_description", "description", "attributes", "rating_average", 
              "review_count", "quantity_sold", "image_url"]
    
    print(f"[*] Saving {len(all_products)} total items to {output_file}...")
    
    # Use encoding utf-8-sig so Excel opens Vietnamese correctly
    with io.open(output_file, 'w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for idx, item in enumerate(all_products, start=1):
            item['id'] = idx
            writer.writerow(item)
            
    print("[OK] Done! File generated successfully.")

if __name__ == "__main__":
    main()
