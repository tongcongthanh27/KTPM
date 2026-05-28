import csv
import json
import random

# Product Templates for expansion
TEMPLATES = {
    "phone": [
        {"name": "iPhone 15 Pro Max", "brand": "Apple", "price_range": (30000000, 35000000)},
        {"name": "Samsung Galaxy S24 Ultra", "brand": "Samsung", "price_range": (27000000, 32000000)},
        {"name": "Xiaomi 14 Pro", "brand": "Xiaomi", "price_range": (15000000, 20000000)},
    ],
    "laptop": [
        {"name": "MacBook Pro 14 M3", "brand": "Apple", "price_range": (38000000, 45000000)},
        {"name": "Dell XPS 15 9530", "brand": "Dell", "price_range": (40000000, 50000000)},
        {"name": "Asus ROG Zephyrus G14", "brand": "Asus", "price_range": (30000000, 40000000)},
    ],
    "clothes": [
        {"name": "Áo Thun Airism", "brand": "Uniqlo", "price_range": (300000, 500000)},
        {"name": "Quần Jean 501", "brand": "Levi's", "price_range": (1500000, 2500000)},
        {"name": "Áo Khoác Gió", "brand": "The North Face", "price_range": (2000000, 4000000)},
    ],
    "book": [
        {"name": "Đắc Nhân Tâm", "brand": "First News", "price_range": (80000, 150000)},
        {"name": "Nhà Giả Kim", "brand": "Nhã Nam", "price_range": (70000, 120000)},
        {"name": "Sapiens", "brand": "Omega Plus", "price_range": (200000, 300000)},
    ],
    "food": [
        {"name": "Mì Hảo Hảo", "brand": "Acecook", "price_range": (4000, 6000)},
        {"name": "Hạt Điều Rang Muối", "brand": "Bazan", "price_range": (150000, 250000)},
        {"name": "Bánh Pía Sóc Trăng", "brand": "Tân Huê Viên", "price_range": (80000, 120000)},
    ],
    "drink": [
        {"name": "Cà Phê Trung Nguyên Sáng Tạo 1", "brand": "Trung Nguyên", "price_range": (60000, 90000)},
        {"name": "Trà Xanh Thái Nguyên", "brand": "Tân Cương", "price_range": (120000, 200000)},
        {"name": "Rượu Vang Đà Lạt", "brand": "Ladofoods", "price_range": (150000, 400000)},
    ],
    "shoes": [
        {"name": "Giày Sneaker Air Force 1", "brand": "Nike", "price_range": (2500000, 3500000)},
        {"name": "Giày Chạy Bộ Ultraboost", "brand": "Adidas", "price_range": (3000000, 4500000)},
        {"name": "Giày Hunter X", "brand": "Biti's", "price_range": (800000, 1200000)},
    ],
    "components": [
        {"name": "Card Đồ Họa RTX 4090", "brand": "ASUS", "price_range": (50000000, 65000000)},
        {"name": "CPU Intel Core i9-14900K", "brand": "Intel", "price_range": (14000000, 16000000)},
        {"name": "RAM Trident Z5 RGB", "brand": "G.Skill", "price_range": (3000000, 5000000)},
    ],
    "appliance": [
        {"name": "Nồi Cơm Điện Cao Tần", "brand": "Tiger", "price_range": (6000000, 12000000)},
        {"name": "Máy Lọc Không Khí", "brand": "Sharp", "price_range": (3000000, 7000000)},
        {"name": "Quạt Cây Inverter", "brand": "Panasonic", "price_range": (2000000, 4000000)},
    ],
    "beauty": [
        {"name": "Serum Vitamin C", "brand": "La Roche-Posay", "price_range": (800000, 1200000)},
        {"name": "Kem Chống Nắng Anthelios", "brand": "La Roche-Posay", "price_range": (400000, 600000)},
        {"name": "Nước Tẩy Trang Micellar", "brand": "Bioderma", "price_range": (300000, 500000)},
    ]
}

SPEC_OPTIONS = {
    "phone": {"ram": ["8GB", "12GB"], "storage": ["256GB", "512GB"], "color": ["Titan", "Black"]},
    "laptop": {"ram": ["16GB", "32GB"], "ssd": ["512GB", "1TB"], "cpu": ["M3", "i7"]},
    "clothes": {"size": ["M", "L", "XL"], "material": ["Cotton", "Airism"]},
    "book": {"pages": ["300", "500"], "author": ["Paulo Coelho", "Dale Carnegie"]},
    "food": {"weight": ["100g", "500g", "1kg"], "expiry": ["6 tháng", "1 năm"]},
    "drink": {"volume": ["330ml", "500ml", "1.5L"], "origin": ["Việt Nam", "Đức"]},
    "shoes": {"size": ["38", "40", "42"], "type": ["Sneaker", "Running"]},
    "components": {"warranty": ["2 năm", "3 năm"], "type": ["VGA", "CPU", "RAM"]},
    "appliance": {"power": ["1000W", "2000W"], "color": ["White", "Silver"]},
    "beauty": {"skin_type": ["All", "Oily", "Dry"], "volume": ["30ml", "50ml", "100ml"]}
}

def generate_products(count_per_type=10):
    products = []
    pid = 1
    
    TYPE_CATEGORIES = {
        "phone": "Điện thoại", "laptop": "Máy tính", "clothes": "Thời trang", "book": "Sách",
        "food": "Thực phẩm", "drink": "Đồ uống", "shoes": "Giày dép", "components": "Linh kiện",
        "appliance": "Điện gia dụng", "beauty": "Làm đẹp"
    }
    
    for ptype, templates in TEMPLATES.items():
        category = TYPE_CATEGORIES[ptype]
        
        for _ in range(count_per_type):
            tmpl = random.choice(templates)
            specs = {k: random.choice(v) for k, v in SPEC_OPTIONS[ptype].items()}
            
            p = {
                "id": pid,
                "name": f"{tmpl['name']} {specs.get('storage', specs.get('color', ''))}",
                "product_type": ptype,
                "category": category,
                "brand": tmpl["brand"],
                "price": random.randint(tmpl["price_range"][0], tmpl["price_range"][1]),
                "stock": random.randint(5, 100),
                "short_description": f"Sản phẩm {tmpl['name']} chính hãng thương hiệu {tmpl['brand']}.",
                "description": f"Đây là mô tả chi tiết cho {tmpl['name']}. Sản phẩm sở hữu thiết kế hiện đại, hiệu năng mạnh mẽ với các thông số: {specs}.",
                "attributes": json.dumps(specs, ensure_ascii=False),
                "rating_average": round(random.uniform(4.0, 5.0), 1),
                "review_count": random.randint(5, 300),
                "quantity_sold": random.randint(1, 150),
            }
            
            # Images
            if ptype == "phone": p["image_url"] = "https://images.unsplash.com/photo-1511707171634-5f897ff02aa9?q=80&w=800"
            elif ptype == "laptop": p["image_url"] = "https://images.unsplash.com/photo-1496181133206-80ce9b88a853?q=80&w=800"
            elif ptype == "clothes": p["image_url"] = "https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?q=80&w=800"
            else: p["image_url"] = "https://images.unsplash.com/photo-1544640808-32ca72ac7f07?q=80&w=800"
            
            products.append(p)
            pid += 1
            
    return products

def save_to_csv(products, output_path):
    if not products: return
    fieldnames = list(products[0].keys())
    with open(output_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(products)
    print(f"Generated {len(products)} products in {output_path}")

if __name__ == "__main__":
    data = generate_products(10)
    save_to_csv(data, "product.csv")
