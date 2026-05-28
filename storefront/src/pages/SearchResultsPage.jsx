import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { performTextSearch } from "../api/search";
import LoadingState from "../components/LoadingState";
import ProductCard from "../components/ProductCard";

function SearchResultsPage({ onAddToCart }) {
    const [searchParams] = useSearchParams();
    const query = searchParams.get("q") || "";
    
    const [products, setProducts] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [totalResults, setTotalResults] = useState(0);

    useEffect(() => {
        const loadResults = async () => {
            if (!query) {
                setLoading(false);
                return;
            }
            
            try {
                setLoading(true);
                setError("");
                
                // Perform text search against retrieval backend
                const data = await performTextSearch(query);
                
                // Normalize domain model to front-end shape expected by ProductCard
                const rawItems = data.items || [];
                const normalized = rawItems.map(p => ({
                    id: p.product_id,
                    name: p.name,
                    title: p.name,
                    price: p.price,
                    brand: p.brand,
                    category: p.category,
                    product_type: p.category,
                    image_medium_url: p.image_url,
                    image_base_url: p.image_url
                }));
                
                setProducts(normalized);
                setTotalResults(data.total || normalized.length);
            } catch (err) {
                console.error(err);
                setError("Dịch vụ tìm kiếm hiện không khả dụng.");
            } finally {
                setLoading(false);
            }
        };

        loadResults();
    }, [query]);

    if (!query) {
        return (
            <div className="container py-5 text-center text-muted">
                <h3>Không có từ khóa nào được nhập.</h3>
            </div>
        );
    }

    return (
        <div className="container py-4">
            <div className="mb-4">
                <h3 className="fw-bold">Kết quả tìm kiếm cho "{query}"</h3>
                <p className="text-muted">{loading ? "Đang tìm kiếm..." : `Tìm thấy ${totalResults} sản phẩm.`}</p>
            </div>

            {loading ? (
                <LoadingState text="Đang phân tích kết quả..." />
            ) : error ? (
                <div className="alert alert-danger">{error}</div>
            ) : products.length > 0 ? (
                <div className="row g-3">
                    {products.map((product) => (
                        <ProductCard 
                            key={product.id} 
                            product={product} 
                            onAdd={onAddToCart} 
                        />
                    ))}
                </div>
            ) : (
                <div className="py-5 text-center text-muted border rounded bg-light">
                    <p className="fs-5 mb-0">Rất tiếc, chúng tôi không tìm thấy kết quả nào khớp với yêu cầu của bạn.</p>
                    <small>Hãy thử từ khóa khác hoặc tải ảnh lên để tìm.</small>
                </div>
            )}
        </div>
    );
}

export default SearchResultsPage;
