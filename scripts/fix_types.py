import csv

mapping = {
    'groceries': 'food',
    'sports': 'shoes',
    'digital': 'components',
    'toys': 'book'
}

data = []
with open('product_crawled.csv', 'r', encoding='utf-8-sig') as f:
    reader = csv.DictReader(f)
    fields = reader.fieldnames
    for r in reader:
        orig = r['product_type']
        r['product_type'] = mapping.get(orig, orig)
        data.append(r)

with open('product_crawled.csv', 'w', encoding='utf-8-sig', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(data)

print(f"Successfully re-mapped {len(data)} rows.")
