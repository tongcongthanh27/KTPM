import csv
import sys

sys.stdout.reconfigure(encoding='utf-8')

input_file = "product_crawled.csv"
output_file = "product_crawled.csv"

# Load original data
products = []
with open(input_file, "r", encoding="utf-8-sig") as f:
    reader = csv.DictReader(f)
    fieldnames = reader.fieldnames
    for row in reader:
        products.append(row)

print(f"Loaded {len(products)} products from {input_file}.")

changes = []

for p in products:
    pid = int(p["id"])
    name = p["name"]
    name_lower = name.lower()
    
    orig_type = p["product_type"]
    orig_cat = p["category"]
    
    new_type = orig_type
    new_cat = orig_cat
    
    # EXACT classification based on IDs and precise semantic matching
    
    # 1. Handle the "Thời trang" block mismatch
    if pid == 81:
        # Viên uống đau nhức xương khớp -> Beauty & Health
        new_type = "beauty"
        new_cat = "Làm đẹp"
        
    # 2. Handle the "Thể thao" block mismatches
    elif 321 <= pid <= 360:
        # Check footwear first to avoid gift items like "tặng kèm tất" matching clothing!
        if any(kw in name_lower for kw in ["giày", "sandal", "dép", "bata", "sneaker"]):
            new_type = "shoes"
            new_cat = "Giày dép"
        # Clothing in sports
        elif any(kw in name_lower for kw in ["quần", "áo", "tất", "vớ", "short"]):
            new_type = "clothes"
            new_cat = "Thời trang"
        else:
            # Other sports equipment stays as shoes (Footwear) under category "Thể thao"
            new_type = "shoes"
            new_cat = "Thể thao"
            
    # 3. Handle the "Đồ chơi" block mismatches
    elif 401 <= pid <= 440:
        # Milk products in toys block
        if any(kw in name_lower for kw in ["sữa", "milo", "ensure", "dielac", "anlene", "nan", "meiji", "friso", "optimum", "growplus", "nutifood", "sure prevent", "sure diacerna", "enfagrow"]):
            new_type = "food"
            new_cat = "Bách hóa"
        # Diapers, wipes, toothpaste in toys block
        elif any(kw in name_lower for kw in ["tã", "bỉm", "huggies", "sunmate", "khăn ướt", "tấm lót", "kem đánh răng", "colgate"]):
            new_type = "beauty"
            new_cat = "Làm đẹp"
        # Actual toys (DUKA Chữ Cái, Chữ Số)
        else:
            new_type = "book"
            new_cat = "Đồ chơi"
            
    # 4. Standard mapping for other blocks to keep them correct
    else:
        # Phone block (1-40) -> phone / Điện thoại
        if 1 <= pid <= 40:
            new_type = "phone"
            new_cat = "Điện thoại"
        # Laptop block (41-80) -> laptop / Laptop
        elif 41 <= pid <= 80:
            new_type = "laptop"
            new_cat = "Laptop"
        # Sách block (121-160) -> book / Sách
        elif 121 <= pid <= 160:
            new_type = "book"
            new_cat = "Sách"
        # Làm đẹp block (161-200) -> beauty / Làm đẹp
        elif 161 <= pid <= 200:
            new_type = "beauty"
            new_cat = "Làm đẹp"
        # Gia dụng block (201-240) -> appliance / Gia dụng
        elif 201 <= pid <= 240:
            new_type = "appliance"
            new_cat = "Gia dụng"
        # Giày dép block (241-280) -> shoes / Giày dép
        elif 241 <= pid <= 280:
            new_type = "shoes"
            new_cat = "Giày dép"
        # Bách hóa block (281-320) -> food / Bách hóa
        elif 281 <= pid <= 320:
            new_type = "food"
            new_cat = "Bách hóa"
        # Thiết bị số block (361-400) -> components / Thiết bị số
        elif 361 <= pid <= 400:
            new_type = "components"
            new_cat = "Thiết bị số"

    if new_type != orig_type or new_cat != orig_cat:
        changes.append({
            "id": pid,
            "name": name,
            "old_type": orig_type,
            "new_type": new_type,
            "old_cat": orig_cat,
            "new_cat": new_cat
        })
        p["product_type"] = new_type
        p["category"] = new_cat

# Save corrected data back to CSV
with open(output_file, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(products)

print(f"\nSuccessfully updated {len(changes)} products in {output_file}.")
print("\n--- ALL CHANGES MADE ---")
for c in changes:
    print(f"ID {c['id']}: {c['name'][:50]} | Type: {c['old_type']} -> {c['new_type']} | Cat: {c['old_cat']} -> {c['new_cat']}")
