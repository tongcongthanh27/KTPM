# Hệ thống E-commerce Microservices & Gợi ý AI

Chào mừng bạn đến với dự án E-commerce Microservices! Dự án này được thiết kế theo kiến trúc Microservices kết hợp với Hệ thống Tìm kiếm Vector (Qdrant), Cơ sở dữ liệu đồ thị (Neo4j) để theo dõi hành vi người dùng, và Trí tuệ nhân tạo (AI Model) để gợi ý sản phẩm cá nhân hóa.

Hướng dẫn này dành cho **người mới bắt đầu** (Absolute Beginner) để có thể chạy dự án trơn tru từ A-Z.

---

## 🛠 1. Yêu cầu hệ thống (Prerequisites)

Trước khi bắt đầu, máy tính của bạn cần cài đặt:
1. **Docker Desktop**: Công cụ chạy các container (Microservices, MySQL, Neo4j, Qdrant...).
2. **Python 3.10+**: Để chạy các script nạp dữ liệu (seeding).
3. (Tùy chọn) `Git` để clone source code.

---

## 🚀 2. Khởi chạy Hệ thống bằng Docker

Hệ thống bao gồm hàng loạt các microservices (Product, Cart, Order, Gateway, Storefront...) và các CSDL đi kèm. Bạn không cần chạy từng cái một, Docker Compose sẽ làm giúp bạn.

Mở Terminal (hoặc PowerShell/Command Prompt) tại thư mục gốc của dự án (`e-com`) và chạy:

```bash
docker compose up -d --build
```

Đợi khoảng 2-5 phút để Docker tải image và khởi động tất cả các services.
Sau khi xong, giao diện Frontend sẽ có tại: **http://localhost:5173**

---

## 💾 3. Nạp Dữ liệu (Seed Data)

Khi mới chạy lên, Database sẽ trống trơn. Bạn cần làm theo các bước sau để "bơm" dữ liệu vào các Database. Đảm bảo file `product_crawled.csv` (chứa dữ liệu sản phẩm chuẩn) đang nằm ở thư mục gốc của dự án.

### Bước 3.1: Nạp dữ liệu vào Database chính (MySQL)
Dữ liệu hiển thị chi tiết sản phẩm được lưu ở MySQL (quản lý bởi `product-service`). Để nạp dữ liệu vào đây:

1. Copy file CSV vào container của product-service:
```bash
docker cp product_crawled.csv product-service:/app/product_crawled.csv
```
2. Chạy script import bên trong container:
```bash
docker exec product-service python /app/import_crawled_data.py
```
Lúc này, toàn bộ sản phẩm đã có trong MySQL!

### Bước 3.2: Nạp dữ liệu cho Tìm kiếm & Gợi ý (PostgreSQL + Qdrant)
Hệ thống tìm kiếm nâng cao (Vector Search/BM25) sử dụng dữ liệu từ Postgres rồi đẩy sang Qdrant. 
Tại máy host của bạn (yêu cầu cài các thư viện trong `requirements.txt`), chạy lệnh:

```bash
python scripts/seed_data.py --source product_crawled.csv --products 0
```
*(Số `0` có nghĩa là nạp toàn bộ sản phẩm)*

### Bước 3.3: Tạo Dữ liệu Giả lập Hành vi người dùng (Neo4j)
Để AI có thể học và gợi ý, nó cần biết người dùng click/mua gì. Ta sẽ dùng script giả lập một lượng lớn người dùng (ví dụ 50 user) thực hiện mua hàng, click sản phẩm:

```bash
python scripts/simulate_system_via_gateway.py --source product_crawled.csv --products 0 --users 50
```
Lệnh này sẽ gọi qua API Gateway và tự động tạo các hành vi (click, add to cart, order) và lưu vào cơ sở dữ liệu đồ thị **Neo4j**.

---

## 🤖 4. Huấn luyện Mô hình Trí Tuệ Nhân Tạo (AI Model)

Sau khi đã có lịch sử hành vi của user trong Neo4j (từ Bước 3.3), ta cần dạy cho AI nhận biết thói quen của người dùng để đưa ra Gợi ý "Dành riêng cho bạn".

Chạy lệnh sau tại thư mục gốc:
```bash
python scripts/train_best_model.py
```

**Quá trình này sẽ:**
1. Rút trích (Extract) dữ liệu chuỗi hành vi từ Neo4j.
2. Huấn luyện một mạng Neural (Tensorflow/Keras).
3. Xuất ra 2 file quan trọng ở thư mục gốc: `model_best.keras` và `product_tokens.json`.

*(Note: Mỗi khi bạn muốn AI thông minh hơn với tập dữ liệu mới, chỉ cần chạy lại lệnh train này)*

### Khởi động lại Backend để nhận AI Model mới:
API Gợi ý (`ecom-service`) cần được restart lại để nạp file `model_best.keras` vào bộ nhớ RAM:

```bash
docker restart ecom-service-api
```

---

## 🎉 5. Tận hưởng thành quả

Bây giờ hệ thống của bạn đã hoạt động hoàn hảo! 
1. Truy cập **http://localhost:5173**
2. Bạn sẽ thấy danh sách các sản phẩm (từ MySQL)
3. Phần **"Gợi ý thêm dành cho bạn"** hoạt động cực nhanh và đa dạng (không bị bó hẹp 1 loại).
4. Click vào 2-3 sản phẩm bất kỳ, sau đó tải lại trang chủ. Bạn sẽ thấy mục AI **"Sản phẩm dành riêng cho bạn"** xuất hiện ngay lập tức dựa trên những gì bạn vừa click! (Hoạt động trơn tru nhờ vào Neo4j và mô hình bạn vừa train).

Chúc bạn thành công!
