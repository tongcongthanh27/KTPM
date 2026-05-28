# 🔍 Phân tích hệ thống Recommendation & Behavior Tracking

## 1. Thông tin User `long43872@gmail.com`

| Thuộc tính | Giá trị |
|---|---|
| **Email** | `long43872@gmail.com` |
| **Customer ID (MySQL)** | `1` |
| **Tên** | B22DCCN504_Phạm Ngọc Long |
| **Neo4j User Node** | ❌ **Không tồn tại** (trước khi test) |

---

## 2. Trạng thái Behavior Logging (User → Neo4j)

### ✅ Backend Track API hoạt động tốt

Flow hoạt động: `FE (track.js)` → `API Gateway (/track/)` → `ecom-service (views_track.py)` → `Neo4j (log_user_action)`

- [track.js](file:///d:/N4_HK2/e-com/storefront/src/api/track.js) gửi `POST /track/` với `{user_id, product_id, action, timestamp}`
- [views_track.py](file:///d:/N4_HK2/e-com/e-com-service/core/views_track.py) nhận request và gọi `log_user_action()`
- [db_service.py:log_user_action](file:///d:/N4_HK2/e-com/e-com-service/services/db_service.py#L253-L282) ghi vào Neo4j bằng Cypher: `MERGE (u:User) → MERGE (u)-[r:ACTION]->(p:Product)`

### ⚠️ FE có gọi tracking ở 3 nơi:

| Vị trí | Action | File |
|---|---|---|
| Click vào sản phẩm | `click` | [ProductCard.jsx:21](file:///d:/N4_HK2/e-com/storefront/src/components/ProductCard.jsx#L21) |
| Xem chi tiết sản phẩm | `view` | [ProductDetailPage.jsx:97](file:///d:/N4_HK2/e-com/storefront/src/pages/ProductDetailPage.jsx#L97) |
| Thêm vào giỏ hàng | `add_to_cart` | [App.jsx:53](file:///d:/N4_HK2/e-com/storefront/src/App.jsx#L53) |

### 🔴 Vấn đề chính: User `long43872@gmail.com` (ID=1) chưa có behavior trong Neo4j

**Nguyên nhân:** Neo4j chỉ chứa data giả lập cho 500 user (ID: `2001`-`2500`) được import từ CSV. User thật đăng ký qua FE có ID=1, nằm ngoài dải ID giả lập.

**Test xác nhận:** Khi gọi trực tiếp API track → Neo4j **đã ghi thành công**:
```
POST /track {user_id: "1", product_id: "237", action: "click"}
→ 200 OK: "Action 'click' logged successfully"
→ Neo4j: (User {id:"1"})-[:CLICK {timestamp:"2026-05-27T12:31:50"}]->(Product {id:"237"})
```

> [!IMPORTANT]
> **Kết luận:** Backend track hoạt động đúng. Nhưng user ID=1 chưa tương tác đủ trên FE nên Neo4j chưa có đủ behavior data để AI model dự đoán.

---

## 3. Trạng thái Lấy Sản Phẩm Gợi Ý từ Neo4j

### Flow Recommendation:

```mermaid
sequenceDiagram
    participant FE as Storefront
    participant GW as API Gateway
    participant EC as Ecom Service
    participant N4 as Neo4j
    participant AI as AI Model
    participant SS as Search Service

    FE->>GW: GET /recommend/{user_id}/
    GW->>EC: GET /recommend/{user_id}
    EC->>N4: get_user_history(user_id)
    N4-->>EC: [product_id list]
    EC->>AI: predict_next_product(history)
    AI-->>EC: predicted_product_id
    EC->>EC: get_product_by_id(predicted_id)
    EC->>SS: search_products(query)
    SS-->>EC: general_recommendations
    EC-->>GW: {ai_recommendation, general_recommendations, user_history}
    GW-->>FE: JSON response
```

### Test kết quả cho user ID=1:

```json
{
  "user_id": "1",
  "ai_recommendation": null,        // ← Không có gợi ý AI (history quá ít)
  "general_recommendations": [],     // ← Search service không trả kết quả
  "user_history": ["237"]            // ← Neo4j đã trả đúng history
}
```

> [!WARNING]
> **`ai_recommendation: null`** — AI model cần ít nhất 5 product IDs trong history (window_size=5 trong [ai_model.py:63](file:///d:/N4_HK2/e-com/e-com-service/utils/ai_model.py#L63)). User chỉ có 1 interaction.
>
> **`general_recommendations: []`** — Search service query mặc định là "sách kiến trúc" ([views_recommend.py:21](file:///d:/N4_HK2/e-com/e-com-service/core/views_recommend.py#L21)), có thể search service chưa index đủ data.

---

## 4. FE Tag cho Sản Phẩm Gợi Ý

### ✅ ProductDetailPage — ĐÃ CÓ TAG

Trong [ProductDetailPage.jsx:408-412](file:///d:/N4_HK2/e-com/storefront/src/pages/ProductDetailPage.jsx#L408-L412), mỗi sản phẩm trong `recommendations` đã hiển thị badge "Gợi ý":

```jsx
{rec.recommendation_type && (
    <span className={rec.recommendation_type === 'ai' 
        ? "badge text-bg-danger mb-2"    // đỏ cho AI
        : "badge text-bg-warning text-dark mb-2"  // vàng cho general
    } style={{ fontSize: '0.7rem' }}>
        Gợi ý
    </span>
)}
```

Ngoài ra, AI recommendation riêng cũng có badge ở [line 373-374](file:///d:/N4_HK2/e-com/storefront/src/pages/ProductDetailPage.jsx#L373-L374):
```jsx
<span className="badge text-bg-danger mb-2">Dựa trên sở thích của bạn</span>
```

### 🔴 HomePage — KHÔNG CÓ TAG cho general recommendations

Trong [HomePage.jsx:93-111](file:///d:/N4_HK2/e-com/storefront/src/pages/HomePage.jsx#L93-L111), chỉ hiển thị **1 sản phẩm AI recommendation** duy nhất. Không có phần hiển thị `general_recommendations` với tag.

Thêm nữa, khi load `general_recommendations` từ API, HomePage chỉ lấy `data.ai_recommendation` mà **không lấy** `data.general_recommendations` (xem [HomePage.jsx:34-35](file:///d:/N4_HK2/e-com/storefront/src/pages/HomePage.jsx#L34-L35)):

```jsx
const data = await fetchRecommendations(currentUser.id);
setAiSuggestion(data.ai_recommendation);
// ❌ THIẾU: không lấy data.general_recommendations
```

### 🔴 ProductCard — KHÔNG CÓ TAG recommendation

[ProductCard.jsx](file:///d:/N4_HK2/e-com/storefront/src/components/ProductCard.jsx) không có prop/logic nào để hiển thị tag "Gợi ý" hay "AI recommended". Khi hiển thị trên HomePage, tất cả product đều giống nhau, không phân biệt đâu là sản phẩm được recommend.

---

## 5. Neo4j Data Overview

| Metric | Giá trị |
|---|---|
| Total User nodes | 500 (ID: 2001-2500) |
| Total Product nodes | 440 |
| VIEW relationships | 1,672 |
| ADD_TO_CART | 1,405 |
| CLICK | 1,310 |
| SEARCH | 1,167 |
| WISHLIST | 847 |
| PURCHASE | 699 |
| REVIEW | 128 |
| **User ID=1 behaviors** | **1** (chỉ từ test thủ công) |

---

## 6. Tóm tắt các vấn đề & Khuyến nghị

### Vấn đề phát hiện:

| # | Vấn đề | Mức độ | Vị trí |
|---|---|---|---|
| 1 | **HomePage thiếu section hiển thị general_recommendations với tag** | 🔴 Cao | [HomePage.jsx](file:///d:/N4_HK2/e-com/storefront/src/pages/HomePage.jsx) |
| 2 | **ProductCard không có prop `isRecommended` hay badge** | 🔴 Cao | [ProductCard.jsx](file:///d:/N4_HK2/e-com/storefront/src/components/ProductCard.jsx) |
| 3 | **User thật (ID=1) chưa có đủ behavior data** cho AI model | 🟡 Trung bình | Cần tương tác thêm hoặc seed data |
| 4 | **general_recommendations trống** do search query mặc định không match | 🟡 Trung bình | [views_recommend.py:21](file:///d:/N4_HK2/e-com/e-com-service/core/views_recommend.py#L21) |

### Khuyến nghị sửa:

1. **Thêm tag "Gợi ý" vào `ProductCard.jsx`** — nhận prop `recommendationType` và hiển thị badge tương ứng
2. **HomePage hiển thị `general_recommendations`** — fetch thêm `data.general_recommendations` và render riêng section "Sản phẩm gợi ý cho bạn" với tag
3. **Seed thêm behavior cho user ID=1** — hoặc tạo script auto-seed, hoặc user cần tương tác thêm trên FE
4. **Cải thiện fallback query recommend** — thay vì "sách kiến trúc" cố định, dùng product_type phổ biến từ history
