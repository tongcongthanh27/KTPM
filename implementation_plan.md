# Admin Dashboard cho hệ thống E-commerce

## Tổng quan

Xây dựng một **Admin Dashboard** (trang quản trị) dạng Single Page Application, tích hợp vào project hiện tại dưới dạng một Vite React app riêng biệt (`admin-dashboard/`), chạy song song với `storefront/`. Dashboard sẽ giao tiếp với các microservice backend hiện có qua **API Gateway** (proxy pattern giống storefront).

## Kiến trúc tổng thể

```mermaid
graph LR
    subgraph Frontend
        A[Admin Dashboard :5174]
    end
    subgraph Backend
        B[API Gateway :8000]
        C[product-service]
        D[order-service]
        E[customer-service]
        F[catalog-service]
        G[manager-service]
    end
    A -->|"HTTP /api/*"| B
    B --> C
    B --> D
    B --> E
    B --> F
    B --> G
```

---

## User Review Required

> [!IMPORTANT]
> **Tài khoản Admin được seed cứng**: Username `admin`, mật khẩu `123456`. Tài khoản này sẽ được lưu trong `manager-service` với một bảng `AdminUser` mới, sử dụng Django password hashing. Admin login qua API Gateway → manager-service.

> [!IMPORTANT]
> **Approach: Tạo project Vite React mới** (`admin-dashboard/`) thay vì nhúng vào `storefront/` hiện tại. Lý do:
> - Tách biệt hoàn toàn logic admin vs. customer
> - Dễ bảo trì, deploy riêng
> - Không ảnh hưởng đến storefront đang chạy
> - Có thể chạy dev song song trên port khác (5174)

> [!WARNING]
> **Backend cần mở rộng API**: Một số API hiện tại chưa hỗ trợ đầy đủ cho admin (VD: order-service chưa có endpoint PUT để duyệt/từ chối đơn, product-service chưa có thống kê, customer-service chưa có API update/delete). Cần bổ sung các endpoint này.

## Open Questions

> [!IMPORTANT]
> 1. **Về phân quyền**: Có cần phân quyền nhiều role (super admin, manager, staff) hay chỉ cần 1 role admin duy nhất?
> 2. **Về export dữ liệu**: Có cần chức năng xuất Excel/CSV cho thống kê không?
> 3. **Về chart library**: Dự định dùng **Chart.js** (lightweight) cho biểu đồ thống kê. Bạn có yêu cầu gì khác không?

---

## Proposed Changes

### Component 1: Manager Service — Admin Authentication

Bổ sung model `AdminUser` và API đăng nhập admin vào `manager-service`.

#### [MODIFY] [models.py](file:///d:/N4_HK2/e-com/manager-service/core/models.py)
- Thêm model `AdminUser` với fields: `username`, `password_hash`, `email`, `is_active`, `created_at`
- Seed data: tạo admin/123456 qua Django migration

#### [NEW] admin_seed_migration (manager-service/core/migrations/)
- Migration file tự động tạo tài khoản `admin` / `123456` khi chạy `migrate`

#### [MODIFY] [views.py](file:///d:/N4_HK2/e-com/manager-service/core/views.py)
- Thêm `AdminLoginAPIView`: nhận `username` + `password`, trả về token (Django signing)
- Thêm `AdminVerifyTokenAPIView`: verify token, dùng cho middleware check auth

#### [MODIFY] [serializers.py](file:///d:/N4_HK2/e-com/manager-service/core/serializers.py)
- Thêm `AdminLoginSerializer`

#### [MODIFY] [urls.py](file:///d:/N4_HK2/e-com/manager-service/core/urls.py)
- Thêm routes: `admin/login/`, `admin/verify/`

---

### Component 2: API Gateway — Admin Routes

Mở rộng API Gateway để proxy các request từ admin dashboard.

#### [MODIFY] [views.py](file:///d:/N4_HK2/e-com/api-gateway/core/views.py)
- Thêm `AdminLoginGatewayAPIView`: proxy đến manager-service `/admin/login/`
- Thêm `AdminProductStatsGatewayAPIView`: gom data từ product-service (tổng SP, theo category, top selling...)
- Thêm `AdminOrderStatsGatewayAPIView`: gom data từ order-service
- Thêm `AdminCustomerStatsGatewayAPIView`: gom data từ customer-service
- Thêm `AdminOrderActionGatewayAPIView`: proxy duyệt/từ chối đơn hàng

#### [MODIFY] [urls.py](file:///d:/N4_HK2/e-com/api-gateway/core/urls.py)
- Thêm routes:
  - `admin/login/`
  - `admin/stats/products/`
  - `admin/stats/orders/`
  - `admin/stats/customers/`
  - `admin/orders/<id>/action/`
  - Tận dụng `ProxyAPIView` hiện có cho CRUD operations

---

### Component 3: Product Service — Mở rộng API

#### [MODIFY] [views.py](file:///d:/N4_HK2/e-com/product-service/core/views.py)
- Thêm `ProductStatsAPIView`: trả về thống kê (tổng SP, theo category, theo product_type, top bán chạy, sắp hết hàng...)

#### [MODIFY] [urls.py](file:///d:/N4_HK2/e-com/product-service/core/urls.py)
- Thêm route: `products/stats/`

---

### Component 4: Order Service — Mở rộng API

#### [MODIFY] [models.py](file:///d:/N4_HK2/e-com/order-service/core/models.py)
- Thêm status choices: `APPROVED` (đã duyệt), `REJECTED` (đã từ chối)

#### [MODIFY] [views.py](file:///d:/N4_HK2/e-com/order-service/core/views.py)
- Thêm `OrderDetailAPIView`: GET/PUT cho 1 order cụ thể (duyệt/từ chối)
- Thêm `OrderStatsAPIView`: thống kê (tổng đơn, theo status, doanh thu, theo thời gian...)

#### [MODIFY] [urls.py](file:///d:/N4_HK2/e-com/order-service/core/urls.py)
- Thêm routes: `orders/<id>/`, `orders/stats/`

---

### Component 5: Customer Service — Mở rộng API

#### [MODIFY] [views.py](file:///d:/N4_HK2/e-com/customer-service/core/views.py)
- Mở rộng `CustomerDetailAPIView`: hỗ trợ PUT (update) và DELETE
- Thêm `CustomerStatsAPIView`: thống kê (tổng khách, mới trong 7/30 ngày...)

#### [MODIFY] [urls.py](file:///d:/N4_HK2/e-com/customer-service/core/urls.py)
- Thêm routes: `customers/<id>/`, `customers/stats/`

---

### Component 6: Admin Dashboard Frontend (NEW PROJECT)

Tạo project Vite React mới tại `d:\N4_HK2\e-com\admin-dashboard\`.

#### [NEW] admin-dashboard/ (project root)
- `package.json` — React, react-router-dom, axios, chart.js, react-chartjs-2
- `vite.config.js` — proxy `/api/` → `http://localhost:8000`
- `index.html`

#### [NEW] admin-dashboard/src/api/
- `client.js` — axios instance, auto-attach admin token
- `auth.js` — login API
- `products.js` — CRUD products, stats
- `categories.js` — CRUD categories
- `orders.js` — list, detail, action (approve/reject), stats
- `customers.js` — CRUD customers, stats

#### [NEW] admin-dashboard/src/components/
- `Sidebar.jsx` — Navigation sidebar (Dashboard, Products, Categories, Orders, Customers)
- `Header.jsx` — Top bar (admin info, logout)
- `ProtectedRoute.jsx` — Redirect to login if not authenticated
- `StatsCard.jsx` — Reusable card cho hiển thị số liệu
- `DataTable.jsx` — Reusable table component (sort, search, pagination)
- `Modal.jsx` — Reusable modal cho create/edit forms
- `ConfirmDialog.jsx` — Dialog xác nhận xóa/duyệt/từ chối
- `StatusBadge.jsx` — Badge hiển thị trạng thái đơn hàng (màu sắc)
- `ChartCard.jsx` — Wrapper cho biểu đồ

#### [NEW] admin-dashboard/src/pages/
- `LoginPage.jsx` — Trang đăng nhập admin (modern, dark theme)
- `DashboardPage.jsx` — Tổng quan: KPIs (tổng SP, tổng đơn, tổng khách, doanh thu), biểu đồ đơn hàng theo thời gian, biểu đồ top categories
- `ProductsPage.jsx` — Danh sách SP, search, filter theo category/type, thêm/sửa/xóa
- `ProductFormModal.jsx` — Modal form thêm/sửa sản phẩm
- `CategoriesPage.jsx` — Danh sách category, thêm/sửa/xóa, xem SP trong category
- `CategoryFormModal.jsx` — Modal form thêm/sửa category
- `OrdersPage.jsx` — Danh sách đơn hàng, filter theo status, duyệt/từ chối đơn
- `OrderDetailModal.jsx` — Modal xem chi tiết đơn hàng
- `CustomersPage.jsx` — Danh sách khách hàng, thêm/sửa/xóa

#### [NEW] admin-dashboard/src/styles/
- `index.css` — Design system: dark theme, CSS variables, glassmorphism effects
- `App.css` — Layout styles (sidebar + main content)

#### [NEW] admin-dashboard/src/App.jsx
- React Router setup: Login, Dashboard, Products, Categories, Orders, Customers
- Protected routes wrapper
- Layout: Sidebar + Header + Main content

---

## Chi tiết UI/UX Design

### Theme & Design System
- **Dark mode** primary: `#0f1117` (background), `#1a1d27` (card bg)
- **Accent color**: Gradient `#6366f1` → `#8b5cf6` (Indigo → Purple)
- **Typography**: Google Font "Inter"
- **Cards**: Glassmorphism effect (`backdrop-filter: blur`, `border: 1px solid rgba(255,255,255,0.08)`)
- **Micro-animations**: Hover effects, slide-in transitions, number counting animations
- **Responsive**: Collapsible sidebar, mobile-friendly tables

### Trang Login
- Centered form, gradient background
- Logo + "Admin Panel" title
- Username + Password fields
- "Đăng nhập" button với loading state
- Error message animation

### Trang Dashboard (Tổng quan)
- **4 Stats Cards** hàng ngang: Tổng sản phẩm, Tổng đơn hàng, Tổng khách hàng, Doanh thu
- **Biểu đồ cột**: Đơn hàng theo status (PENDING, PAID, APPROVED, REJECTED, COMPLETED)
- **Biểu đồ tròn**: Sản phẩm theo category
- **Bảng**: Top 5 sản phẩm bán chạy nhất
- **Bảng**: 5 đơn hàng mới nhất

### Trang Products
- **Header**: Title + nút "Thêm sản phẩm" 
- **Filter bar**: Search by name, filter by category, filter by product_type
- **Data Table**: ID, Hình ảnh (thumbnail), Tên, Loại, Category, Giá, Tồn kho, Đã bán, Actions (Sửa/Xóa)
- **Modal Form**: Name, Type (dropdown), Category (dropdown), Brand, Price, Stock, Description, Image URLs

### Trang Categories
- **Header**: Title + nút "Thêm category"
- **Data Table**: ID, Tên, Slug, Mô tả, Số SP, Actions
- **Modal Form**: Name, Slug (auto-generate), Description
- **Expand row**: Xem danh sách SP trong category, thêm/xóa SP khỏi category

### Trang Orders
- **Header**: Title
- **Filter bar**: Filter by status, search by customer ID
- **Data Table**: Order ID, Customer ID, Tổng tiền, Trạng thái (badge), Payment, Shipment, Ngày tạo, Actions
- **Actions**: Duyệt đơn (PAID → APPROVED), Từ chối đơn (→ REJECTED), Xem chi tiết
- **Detail Modal**: Thông tin đơn + danh sách items (product name, qty, price)

### Trang Customers
- **Header**: Title + nút "Thêm khách hàng"
- **Data Table**: ID, Tên, Email, Địa chỉ, Ngày tạo, Actions (Sửa/Xóa)
- **Modal Form**: Name, Email, Address

---

## Verification Plan

### Automated Tests
1. **Backend API kiểm tra**:
   ```bash
   # Test admin login
   curl -X POST http://localhost:8000/admin/login/ -d '{"username":"admin","password":"123456"}'
   
   # Test stats endpoints  
   curl http://localhost:8000/api/product/products/stats/
   curl http://localhost:8000/api/order/orders/stats/
   curl http://localhost:8000/api/customer/customers/stats/
   
   # Test order action
   curl -X PUT http://localhost:8000/api/order/orders/1/ -d '{"status":"APPROVED"}'
   ```

2. **Frontend build check**:
   ```bash
   cd admin-dashboard && npm run build
   ```

### Manual Verification
- Đăng nhập admin/123456 → redirect Dashboard
- Kiểm tra 4 KPI cards hiển thị đúng số liệu
- CRUD sản phẩm: thêm/sửa/xóa → verify lại bảng
- CRUD category + quản lý SP trong category
- Duyệt/từ chối đơn hàng → badge thay đổi trạng thái
- CRUD khách hàng
- Responsive: thu nhỏ cửa sổ → sidebar collapse
- Logout → redirect login
