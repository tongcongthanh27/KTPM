import pandas as pd
import urllib.request
import json
import ssl
import urllib.parse
import sys

# Fix printing encoding if needed
sys.stdout.reconfigure(encoding='utf-8')

CSV_PATH = 'product_crawled.csv'

def fetch_tiki(keyword):
    url = f"https://tiki.vn/api/v2/products?limit=20&q={urllib.parse.quote(keyword)}"
    req = urllib.request.Request(url, headers={
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)',
        'Accept': 'application/json'
    })
    
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE

    try:
        response = urllib.request.urlopen(req, context=ctx).read()
        data = json.loads(response)
        
        results = []
        for p in data.get('data', []):
            if p.get('thumbnail_url'):
                results.append({
                    'name': p.get('name'),
                    'price': p.get('price'),
                    'image_url': p.get('thumbnail_url')
                })
        return results
    except Exception as e:
        print("Error fetching Tiki:", e)
        return []

def clean_csv():
    df = pd.read_csv(CSV_PATH)
    
    CATEGORY_RENAME = {
        'Laptop': 'Máy tính',
        'Thiết bị số': 'Linh kiện',
        'Bách hóa': 'Đồ ăn',
        'Gia dụng': 'Điện máy'
    }
    df['category'] = df['category'].replace(CATEGORY_RENAME)
    
    EXACT_MAP = {
        'Điện thoại': 'phone',
        'Máy tính': 'laptop',
        'Làm đẹp': 'beauty',
        'Thời trang': 'clothes',
        'Điện máy': 'appliance',
        'Sách': 'book',
        'Giày dép': 'shoes',
        'Đồ ăn': 'food',
        'Linh kiện': 'components'
    }
    
    tiki_laptops = fetch_tiki("laptop")
    tiki_shirts = fetch_tiki("áo thun nam")
    
    # If API fails, fallback to some static ones we fetched earlier
    if len(tiki_laptops) < 20:
        print("Warning: Did not get 20 laptops from Tiki.")
    if len(tiki_shirts) < 20:
        print("Warning: Did not get 20 shirts from Tiki.")

    new_rows = []
    for category_name, product_type in EXACT_MAP.items():
        subset = df[df['category'] == category_name].copy()
        subset = subset.head(20)
        subset['product_type'] = product_type
        
        if category_name == 'Máy tính' and len(tiki_laptops) > 0:
            subset['name'] = [tiki_laptops[i % len(tiki_laptops)]['name'] for i in range(len(subset))]
            subset['price'] = [tiki_laptops[i % len(tiki_laptops)]['price'] for i in range(len(subset))]
            subset['image_url'] = [tiki_laptops[i % len(tiki_laptops)]['image_url'] for i in range(len(subset))]
            subset['image_thumbnail_url'] = subset['image_url']
            
        elif category_name == 'Thời trang' and len(tiki_shirts) > 0:
            subset['name'] = [tiki_shirts[i % len(tiki_shirts)]['name'] for i in range(len(subset))]
            subset['price'] = [tiki_shirts[i % len(tiki_shirts)]['price'] for i in range(len(subset))]
            subset['image_url'] = [tiki_shirts[i % len(tiki_shirts)]['image_url'] for i in range(len(subset))]
            subset['image_thumbnail_url'] = subset['image_url']
            
        new_rows.append(subset)
        
    final_df = pd.concat(new_rows, ignore_index=True)
    final_df.to_csv(CSV_PATH, index=False)
    print(f"Cleaned CSV saved to {CSV_PATH}. Total items: {len(final_df)}")

if __name__ == '__main__':
    clean_csv()
