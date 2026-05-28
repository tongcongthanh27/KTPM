import { useEffect, useMemo, useState } from "react";
import { fetchAllProducts, fetchRecommendations } from "../api/products";
import LoadingState from "../components/LoadingState";
import ProductCard from "../components/ProductCard";

function HomePage({ onAddToCart, currentUser }) {
    const [products, setProducts] = useState([]);
    const [aiSuggestion, setAiSuggestion] = useState(null);
    const [generalRecommendations, setGeneralRecommendations] = useState([]);
    const [keyword, setKeyword] = useState("");
    const [selectedCategory, setSelectedCategory] = useState("all");
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    useEffect(() => {
        const load = async () => {
            try {
                setLoading(true);
                const data = await fetchAllProducts();
                setProducts(data);
            } catch (err) {
                setError(err.message || "Failed to load products");
            } finally {
                setLoading(false);
            }
        };

        load();
    }, []);

    useEffect(() => {
        if (currentUser?.id) {
            const loadAI = async () => {
                try {
                    const data = await fetchRecommendations(currentUser.id);
                    setAiSuggestion(data.ai_recommendation);
                    setGeneralRecommendations(data.general_recommendations || []);
                } catch (err) {
                    console.warn("AI recommendation fetch failed", err);
                }
            };
            loadAI();
        }
    }, [currentUser?.id]);

    const CATEGORY_LABELS = {
        "all": "Tất cả",
        "phone": "Điện thoại",
        "laptop": "Máy tính",
        "clothes": "Thời trang",
        "book": "Sách",
        "food": "Đồ ăn",
        "drink": "Nước uống",
        "shoes": "Giày dép",
        "components": "Linh kiện",
        "appliance": "Điện máy",
        "beauty": "Làm đẹp"
    };

    const categories = useMemo(() => {
        const types = products.map(p => p.product_type || p.productType).filter(Boolean);
        return ["all", ...new Set(types)];
    }, [products]);

    const filtered = useMemo(() => {
        let result = products;
        
        const q = keyword.toLowerCase().trim();
        if (q) {
            result = result.filter((item) => (item.name || item.title || "").toLowerCase().includes(q));
        }
        
        if (selectedCategory !== "all") {
            result = result.filter(item => (item.product_type || item.productType) === selectedCategory);
        }
        
        return result;
    }, [products, keyword, selectedCategory]);

    if (loading) {
        return <LoadingState text="Loading products" />;
    }

    if (error) {
        return <div className="alert alert-danger">{error}</div>;
    }

    return (
        <div>
            <section className="hero-surface rounded-4 p-4 p-md-5 mb-4 text-white">
                <h2 className="mb-2">Daily Drops. Clean Commerce.</h2>
                <p className="mb-0 text-white-50">Discovery optimized. Multicategory storefront powered by Python microservices.</p>
            </section>

            {aiSuggestion && (
                <div className="bg-light p-4 rounded-4 mb-4 border shadow-sm">
                    <div className="d-flex align-items-center gap-2 mb-3">
                        <span className="badge bg-danger">Gợi ý</span>
                        <h5 className="m-0 fw-bold">Sản phẩm dành riêng cho bạn</h5>
                    </div>
                    <div className="row align-items-center">
                        <div className="col-md-3">
                            <ProductCard product={aiSuggestion} onAdd={onAddToCart} />
                        </div>
                        <div className="col-md-9 pt-3 pt-md-0">
                            <p className="lead mb-2">Dựa trên lịch sử xem sản phẩm của bạn</p>
                            <p className="text-muted">
                                Chúng tôi nhận thấy bạn có thể đang tìm kiếm sản phẩm này dựa trên lịch sử duyệt web của bạn.
                            </p>
                        </div>
                    </div>
                </div>
            )}

            {generalRecommendations.length > 0 && (
                <div className="mb-5">
                    <div className="d-flex align-items-center gap-2 mb-3">
                        <span className="fs-4">✨</span>
                        <h4 className="m-0 fw-bold">Gợi ý thêm dành cho bạn</h4>
                    </div>
                    <div className="row g-3">
                        {generalRecommendations.map((item) => (
                            <ProductCard key={`rec-${item.id}`} product={item} onAdd={onAddToCart} />
                        ))}
                    </div>
                </div>
            )}

            <div className="category-filters-wrap mb-4 overflow-auto">
                <div className="d-flex gap-2 pb-2" style={{ minWidth: "max-content" }}>
                    {categories.map(cat => (
                        <button
                            key={cat}
                            className={`btn btn-sm rounded-pill px-3 ${selectedCategory === cat ? "btn-dark shadow-sm" : "btn-outline-secondary"}`}
                            onClick={() => setSelectedCategory(cat)}
                        >
                            {CATEGORY_LABELS[cat] || cat.replace(/-/g, " ")}
                        </button>
                    ))}
                </div>
            </div>

            <div className="d-flex justify-content-between align-items-center flex-wrap gap-2 mb-3">
                <h4 className="m-0 fw-bold">
                    {CATEGORY_LABELS[selectedCategory] || selectedCategory.replace(/-/g, " ")} ({filtered.length})
                </h4>
                <div className="search-box position-relative">
                    <input
                        type="text"
                        className="form-control form-control-sm"
                        style={{ width: 200 }}
                        placeholder="Search items..."
                        value={keyword}
                        onChange={(e) => setKeyword(e.target.value)}
                    />
                </div>
            </div>

            <div className="row g-3">
                {filtered.map((item) => (
                    <ProductCard key={`${item.product_type || "product"}-${item.id}`} product={item} onAdd={onAddToCart} />
                ))}
                {filtered.length === 0 && (
                    <div className="col-12 py-5 text-center text-muted">
                        No products found matching your selection.
                    </div>
                )}
            </div>
        </div>
    );
}

export default HomePage;
