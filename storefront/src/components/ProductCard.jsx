import { Link } from "react-router-dom";
import { formatPrice } from "../utils/currency";
import { trackUserAction } from "../api/track";

function ProductCard({ product, onAdd }) {
    const image =
        product.image_medium_url || product.image_small_url || product.image_thumbnail_url || product.image_base_url || product.image_url ||
        "https://via.placeholder.com/320x320?text=Product";

    const currentUser = (() => {
        try {
            const raw = localStorage.getItem("current_user");
            return raw ? JSON.parse(raw) : null;
        } catch {
            return null;
        }
    })();

    const handleDetailClick = () => {
        if (currentUser?.id) {
            trackUserAction(currentUser.id, product.id, "click");
        }
    };

    return (
        <div className="col-12 col-sm-6 col-md-4 col-xl-3 d-flex">
            <div className="card h-100 shadow-sm product-card w-100">
                <img src={image} referrerPolicy="no-referrer" className="card-img-top" alt={product.name || product.title} />
                <div className="card-body d-flex flex-column">
                    <div className="d-flex justify-content-between align-items-start mb-1">
                        <small className="text-muted text-uppercase">{product.product_type || product.productType || "item"}</small>
                        <div className="d-flex gap-1 flex-wrap justify-content-end">
                            {product.recommendation_type === 'ai' && <small className="badge bg-danger">Gợi ý AI</small>}
                            {product.recommendation_type === 'general' && <small className="badge bg-warning text-dark">Gợi ý</small>}
                            {product.brand && <small className="badge text-bg-light border">{product.brand}</small>}
                        </div>
                    </div>
                    <h6 className="card-title mt-1 line-clamp-2">{product.name || product.title}</h6>
                    <div className="fw-semibold text-danger mb-3">{formatPrice(product.price)}</div>

                    <div className="d-flex gap-2 mt-auto">
                        <Link 
                            to={`/products/${product.id}`} 
                            className="btn btn-outline-secondary btn-sm flex-grow-1"
                            onClick={handleDetailClick}
                        >
                            Detail
                        </Link>
                        <button className="btn btn-danger btn-sm" onClick={() => onAdd(product)}>
                            +
                        </button>
                    </div>
                </div>
            </div>
        </div>
    );
}

export default ProductCard;
