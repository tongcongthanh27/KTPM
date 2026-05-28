import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { applyCoupon, getCartByCustomer, addToCart, removeCartItem, updateCartQuantity } from "../api/cart";
import { createOrder } from "../api/orders";
import CartList from "../components/cart/CartList";
import OrderSummary from "../components/cart/OrderSummary";
import CartSkeleton from "../components/cart/CartSkeleton";
import apiClient from "../api/client";
import { trackUserAction } from "../api/track";

function CartPage({ cartItems, updateQty, removeItem, currentUser, onCheckoutSuccess, showAlert }) {
    const navigate = useNavigate();
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");

    const [updatingItemId, setUpdatingItemId] = useState("");
    const [removingItemId, setRemovingItemId] = useState("");
    const [promoMessage, setPromoMessage] = useState("");
    const [isPromoFreeShipping, setIsPromoFreeShipping] = useState(false);
    const [isCartLoading, setIsCartLoading] = useState(true);

    useEffect(() => {
        const timer = setTimeout(() => setIsCartLoading(false), 350);
        return () => clearTimeout(timer);
    }, []);

    const subtotal = cartItems.reduce((sum, item) => sum + Number(item.price || 0) * item.quantity, 0);
    const shipping = isPromoFreeShipping || subtotal > 300000 ? 0 : 30000;
    const total = subtotal + shipping;

    const getItemKey = (item) => `${item.id}-${item.productType || "product"}`;

    const handleDecrease = async (item) => {
        const key = getItemKey(item);
        try {
            setUpdatingItemId(key);
            await Promise.resolve(updateQty(item.id, item.quantity - 1));
        } finally {
            setUpdatingItemId("");
        }
    };

    const handleIncrease = async (item) => {
        const key = getItemKey(item);
        try {
            setUpdatingItemId(key);
            await Promise.resolve(updateQty(item.id, item.quantity + 1));
        } finally {
            setUpdatingItemId("");
        }
    };

    const handleRemove = async (item) => {
        const key = getItemKey(item);
        setRemovingItemId(key);
        setTimeout(async () => {
            try {
                await Promise.resolve(removeItem(item.id));
            } finally {
                setRemovingItemId("");
            }
        }, 220);
    };

    const handleApplyPromo = async (code) => {
        if (!code) {
            setIsPromoFreeShipping(false);
            setPromoMessage("Please enter a promo code");
            return;
        }

        if (currentUser?.id) {
            try {
                const couponResult = await applyCoupon({
                    customer_id: currentUser.id,
                    code,
                });
                const freeShipping = Boolean(couponResult?.free_shipping);
                setIsPromoFreeShipping(freeShipping);
                setPromoMessage(couponResult?.message || (freeShipping ? "Promo applied successfully" : "Promo applied"));
                return;
            } catch (couponError) {
                console.warn("Coupon API fallback", couponError?.response?.data || couponError.message);
            }
        }

        if (code === "FREESHIP") {
            setIsPromoFreeShipping(true);
            setPromoMessage("Promo applied: Free shipping on this order");
            return;
        }
        setIsPromoFreeShipping(false);
        setPromoMessage("Promo code is not valid or expired");
    };

    const handlePayment = async () => {
        if (!cartItems.length) {
            setError("Cart is empty");
            return;
        }

        if (!currentUser) {
            setError("Please log in to checkout");
            return;
        }

        try {
            setLoading(true);
            setError("");

            // 1. Get or create the backend cart
            const cart = await getCartByCustomer(currentUser.id);
            if (!cart?.id) {
                setError("Cannot find or create cart for current user");
                return;
            }

            // 2. Fetch existing items in the backend cart
            const existingItemsResp = await apiClient.get(`/api/cart/cart-items/?cart_id=${cart.id}`);
            const backendItems = Array.isArray(existingItemsResp.data) ? existingItemsResp.data : [];

            // 3. Delete backend items that are NOT in the frontend cart
            for (const bItem of backendItems) {
                const stillExists = cartItems.some(fItem => String(fItem.id) === String(bItem.product_id));
                if (!stillExists) {
                    try {
                        await removeCartItem({
                            customer_id: currentUser.id,
                            product_id: bItem.product_id
                        });
                    } catch (e) {
                        console.warn("Sync: failed to remove item", bItem.product_id, e);
                    }
                }
            }

            // 4. Add/Update backend items to match frontend cart
            for (const fItem of cartItems) {
                const matchingBItem = backendItems.find(bItem => String(bItem.product_id) === String(fItem.id));
                if (!matchingBItem) {
                    // Add new item
                    try {
                        await addToCart({
                            product_id: fItem.id,
                            quantity: fItem.quantity,
                            customer_id: currentUser.id,
                            product_type: fItem.productType || fItem.source_category || "book",
                        });
                    } catch (e) {
                        console.warn("Sync: failed to add item", fItem.id, e);
                    }
                } else if (Number(matchingBItem.quantity) !== Number(fItem.quantity)) {
                    // Update quantity
                    try {
                        await updateCartQuantity({
                            customer_id: currentUser.id,
                            product_id: fItem.id,
                            quantity: fItem.quantity,
                        });
                    } catch (e) {
                        console.warn("Sync: failed to update quantity", fItem.id, e);
                    }
                }
            }

            const orderPayload = {
                customer_id: currentUser.id,
                cart_id: cart.id,
                payment_method: "CREDIT_CARD",
                shipping_method: "STANDARD",
            };

            const order = await createOrder(orderPayload);

            // Log purchase action for all items to update user behavior sequence
            for (const item of cartItems) {
                try {
                    await trackUserAction(currentUser.id, item.id, "purchase");
                } catch (e) {
                    console.warn("Tracking: failed to log purchase", item.id, e);
                }
            }

            showAlert?.("🎉 Đặt hàng thành công! Đơn hàng đang chờ duyệt.", "success");

            setTimeout(() => {
                onCheckoutSuccess?.();
                navigate("/");
            }, 2500);

        } catch (err) {
            const errorMsg = err.response?.data?.detail || err.message || "Thanh toán thất bại";
            setError(errorMsg);
            showAlert?.(errorMsg, "danger");
            console.error("Order creation error:", err);
        } finally {
            setLoading(false);
        }
    };

    if (isCartLoading) {
        return <CartSkeleton />;
    }

    if (!cartItems.length) {
        return (
            <section className="cart-empty-state text-center py-5">
                <div className="cart-empty-icon" aria-hidden="true">CART</div>
                <h2 className="mb-2">Giỏ hàng trống</h2>
                <p className="text-muted mb-0">Bạn chưa có sản phẩm nào trong giỏ hàng.</p>
                <Link className="btn btn-dark mt-4 px-4 py-2" to="/">
                    Continue shopping
                </Link>
            </section>
        );
    }

    return (
        <div className="cart-page">
            <div className="cart-layout">
                <div className="cart-left">
                    <CartList
                        items={cartItems}
                        updatingItemId={updatingItemId}
                        removingItemId={removingItemId}
                        onDecrease={handleDecrease}
                        onIncrease={handleIncrease}
                        onRemove={handleRemove}
                    />
                </div>

                <div className="cart-right">
                    <div className="cart-summary-sticky">
                        <OrderSummary
                            subtotal={subtotal}
                            shipping={shipping}
                            total={total}
                            currentUser={currentUser}
                            loading={loading}
                            promoMessage={promoMessage}
                            onApplyPromo={handleApplyPromo}
                            onCheckout={handlePayment}
                        />
                    </div>
                </div>
            </div>

            {error && <div className="alert alert-danger small mt-3 mb-0">{error}</div>}
        </div>
    );
}

export default CartPage;
