import urllib.request
import json
import ssl

def fetch_tiki(category_id, keyword):
    url = f"https://tiki.vn/api/v2/products?limit=20&category={category_id}&q={urllib.parse.quote(keyword)}"
    req = urllib.request.Request(url, headers={
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/113.0.0.0 Safari/537.36',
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
            results.append({
                'name': p.get('name'),
                'price': p.get('price'),
                'image_url': p.get('thumbnail_url')
            })
        return results
    except Exception as e:
        print("Error:", e)
        return []

import urllib.parse
if __name__ == '__main__':
    print("Laptops:", fetch_tiki(8095, "laptop"))
    print("Shirts:", fetch_tiki(914, "áo thun nam"))
