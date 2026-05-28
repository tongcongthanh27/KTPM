import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getCustomerOrders } from "../api/orders";
import { fetchProductById } from "../api/products";
import LoadingState from "../components/LoadingState";
import { formatPrice } from "../utils/currency";

function formatOrderCode(order) {
    const date = new Date(order.created_at || Date.now());
    const y = date.getFullYear();
    const m = String(date.getMonth() + 1).padStart(2, "0");
    const d = String(date.getDate()).padStart(2, "0");
    const suffix = String(order.id % 1000).padStart(3, "0");
    return `DH-${y}${m}${d}-${suffix}`;
}

function MyOrdersPage({ currentUser }) {
    const [orders, setOrders] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [productCache, setProductCache] = useState({});

    useEffect(() => {
        const loadOrders = async () => {
            if (!currentUser?.id) {
                setLoading(false);
                return;
            }
            try {
                const data = await getCustomerOrders(currentUser.id);
                const orderList = Array.isArray(data) ? data : [];
                setOrders(orderList);

                // Resolve product names for all unique product_ids
                const allProductIds = new Set();
                orderList.forEach(order => {
                    (order.items || []).forEach(item => {
                        if (item.product_id) allProductIds.add(String(item.product_id));
                    });
                });

                const cache = {};
                await Promise.all(
                    [...allProductIds].map(async (pid) => {
                        try {
                            const product = await fetchProductById(pid);
                            if (product) {
                                cache[pid] = product;
                            }
                        } catch (e) {
                            console.warn("Failed to fetch product info for", pid, e);
                        }
                    })
                );
                setProductCache(cache);
            } catch (err) {
                console.error("Load orders error:", err);
                setError("Không thể tải danh sách đơn hàng.");
            } finally {
                setLoading(false);
            }
        };
        loadOrders();
    }, [currentUser]);

    if (!currentUser) {
        return (
            <div className="container py-5 text-center">
                <div className="mb-4">
                    <span className="fs-1">🔒</span>
                </div>
                <h3 className="mb-3 fw-bold">Vui lòng đăng nhập</h3>
                <p className="text-muted">Bạn cần đăng nhập để xem lịch sử đơn hàng của mình.</p>
                <Link to="/auth" className="btn btn-danger mt-3 px-4 py-2 rounded-pill">
                    Đăng nhập ngay
                </Link>
            </div>
        );
    }

    if (loading) {
        return <LoadingState text="Đang tải danh sách đơn hàng..." />;
    }

    const renderStatusBadge = (status) => {
        const s = String(status).toUpperCase();
        if (s === "PAID") {
            return (
                <span className="badge bg-warning text-dark px-3 py-2 rounded-pill" style={{ fontSize: "0.85rem", border: "1px solid #ffd33d" }}>
                    Paid / Chờ nhân viên duyệt đơn
                </span>
            );
        } else if (s === "COMPLETED") {
            return (
                <span className="badge bg-success text-white px-3 py-2 rounded-pill" style={{ fontSize: "0.85rem" }}>
                    Hoàn thành
                </span>
            );
        } else if (s === "PENDING") {
            return (
                <span className="badge bg-secondary text-white px-3 py-2 rounded-pill" style={{ fontSize: "0.85rem" }}>
                    Chờ thanh toán
                </span>
            );
        } else if (s === "FAILED") {
            return (
                <span className="badge bg-danger text-white px-3 py-2 rounded-pill" style={{ fontSize: "0.85rem" }}>
                    Thất bại
                </span>
            );
        }
        return (
            <span className="badge bg-dark text-white px-3 py-2 rounded-pill" style={{ fontSize: "0.85rem" }}>
                {status}
            </span>
        );
    };

    const getProductInfo = (productId) => {
        const pid = String(productId);
        const cached = productCache[pid];
        return {
            name: cached?.name || cached?.title || `Sản phẩm`,
            image: cached?.image_small_url || cached?.image_thumbnail_url || cached?.image_medium_url || cached?.image_base_url || null,
        };
    };

    return (
        <div className="container py-4">
            <div className="d-flex justify-content-between align-items-center mb-4 pb-2 border-bottom">
                <div>
                    <h2 className="fw-bold m-0 text-dark">Đơn hàng của tôi</h2>
                    <p className="text-muted mb-0 small">Theo dõi và quản lý lịch sử mua sắm của bạn</p>
                </div>
                <Link to="/" className="btn btn-outline-dark btn-sm rounded-pill px-3">
                    Tiếp tục mua sắm
                </Link>
            </div>

            {error && <div className="alert alert-danger">{error}</div>}

            {orders.length === 0 ? (
                <div className="py-5 text-center text-muted border rounded bg-white shadow-sm">
                    <div className="mb-3">
                        <span className="fs-1">📦</span>
                    </div>
                    <p className="fs-5 mb-0 fw-semibold text-secondary">Bạn chưa có đơn hàng nào.</p>
                    <p className="text-muted small">Hãy tiếp tục khám phá các sản phẩm tuyệt vời của ShopClone!</p>
                    <Link to="/" className="btn btn-danger mt-3 px-4 py-2 rounded-pill">
                        Mua sắm ngay
                    </Link>
                </div>
            ) : (
                <div className="row g-4">
                    {orders.map((order) => (
                        <div key={order.id} className="col-12">
                            <div className="card shadow-sm border-0 rounded-4 overflow-hidden" style={{ background: "rgba(255, 255, 255, 0.95)" }}>
                                <div className="card-header bg-light d-flex flex-wrap justify-content-between align-items-center py-3 px-4 border-0">
                                    <div className="d-flex align-items-center gap-3">
                                        <div>
                                            <span className="text-muted small">Mã đơn hàng </span>
                                            <span className="fw-bold text-dark">{formatOrderCode(order)}</span>
                                        </div>
                                        <span className="text-muted d-none d-sm-inline">|</span>
                                        <div className="text-muted small">
                                            Ngày đặt: <span className="fw-semibold">{new Date(order.created_at || Date.now()).toLocaleDateString("vi-VN", {
                                                year: "numeric",
                                                month: "2-digit",
                                                day: "2-digit",
                                                hour: "2-digit",
                                                minute: "2-digit"
                                            })}</span>
                                        </div>
                                    </div>
                                    <div className="mt-2 mt-md-0">
                                        {renderStatusBadge(order.status)}
                                    </div>
                                </div>
                                <div className="card-body px-4 py-3">
                                    <div className="table-responsive">
                                        <table className="table table-hover align-middle mb-0">
                                            <thead className="table-light text-muted small uppercase">
                                                <tr>
                                                    <th>Sản phẩm</th>
                                                    <th className="text-center">Số lượng</th>
                                                    <th className="text-end">Đơn giá</th>
                                                    <th className="text-end">Thành tiền</th>
                                                </tr>
                                            </thead>
                                            <tbody>
                                                {order.items && order.items.map((item, idx) => {
                                                    const productInfo = getProductInfo(item.product_id);
                                                    return (
                                                        <tr key={idx}>
                                                            <td>
                                                                <div className="d-flex align-items-center gap-3 py-1">
                                                                    <div className="bg-light rounded overflow-hidden" style={{ width: "50px", height: "50px", flexShrink: 0 }}>
                                                                        {productInfo.image ? (
                                                                            <img 
                                                                                src={productInfo.image} 
                                                                                alt={productInfo.name} 
                                                                                style={{ width: "100%", height: "100%", objectFit: "cover" }}
                                                                            />
                                                                        ) : (
                                                                            <div className="d-flex align-items-center justify-content-center w-100 h-100">📦</div>
                                                                        )}
                                                                    </div>
                                                                    <div>
                                                                        <h6 className="mb-0 fw-bold text-dark">{productInfo.name}</h6>
                                                                    </div>
                                                                </div>
                                                            </td>
                                                            <td className="text-center fw-bold">{item.quantity}</td>
                                                            <td className="text-end">{formatPrice(item.unit_price)}</td>
                                                            <td className="text-end fw-extrabold text-dark">{formatPrice(Number(item.unit_price) * item.quantity)}</td>
                                                        </tr>
                                                    );
                                                })}
                                            </tbody>
                                        </table>
                                    </div>
                                </div>
                                <div className="card-footer bg-white d-flex flex-wrap justify-content-between align-items-center py-3 px-4 border-top">
                                    <div className="d-flex gap-3 text-muted small">
                                        <div>
                                            Thanh toán: <span className="fw-bold text-success text-uppercase">{order.payment_status}</span>
                                        </div>
                                        <span>|</span>
                                        <div>
                                            Vận chuyển: <span className="fw-bold text-info text-uppercase">{order.shipment_status}</span>
                                        </div>
                                    </div>
                                    <div className="text-end mt-2 mt-sm-0">
                                        <span className="text-muted me-2 small">Tổng số tiền:</span>
                                        <span className="fs-4 fw-bold text-danger">{formatPrice(order.total_amount)}</span>
                                    </div>
                                </div>
                            </div>
                        </div>
                    ))}
                </div>
            )}
        </div>
    );
}

export default MyOrdersPage;
