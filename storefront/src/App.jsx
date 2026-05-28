import { useMemo, useState, useEffect } from "react";
import { Route, Routes } from "react-router-dom";
import { addToCart, removeCartItem, updateCartQuantity } from "./api/cart";
import AuthPage from "./pages/AuthPage";
import ChatWidget from "./components/ChatWidget";
import Header from "./components/Header";
import CartPage from "./pages/CartPage";
import HomePage from "./pages/HomePage";
import ProductDetailPage from "./pages/ProductDetailPage";
import SearchResultsPage from "./pages/SearchResultsPage";
import ImageSearchPage from "./pages/ImageSearchPage";
import MyOrdersPage from "./pages/MyOrdersPage";
import { loadCart, saveCart } from "./utils/storage";
import { trackUserAction } from "./api/track";

function App() {
  const [currentUser, setCurrentUser] = useState(() => {
    const raw = localStorage.getItem("current_user");
    return raw ? JSON.parse(raw) : null;
  });
  const [cartItems, setCartItems] = useState(() => loadCart(currentUser?.id));
  const [alert, setAlert] = useState(null);

  const showAlert = (message, type = "success") => {
    setAlert({ message, type });
    setTimeout(() => setAlert(null), 3000);
  };

  useEffect(() => {
    setCartItems(loadCart(currentUser?.id));
  }, [currentUser]);

  const cartCount = useMemo(
    () => cartItems.reduce((sum, item) => sum + Number(item.quantity || 0), 0),
    [cartItems],
  );

  const onAddToCart = async (product, quantity = 1) => {
    const existing = cartItems.find((item) => String(item.id) === String(product.id));
    const nextItems = existing
      ? cartItems.map((item) =>
        String(item.id) === String(product.id)
          ? { ...item, quantity: item.quantity + quantity }
          : item,
      )
      : [...cartItems, { ...product, quantity }];

    setCartItems(nextItems);
    saveCart(nextItems, currentUser?.id);
    showAlert("Đã thêm sản phẩm vào giỏ hàng!", "success");

    if (currentUser?.id) {
      trackUserAction(currentUser.id, product.id, "add_to_cart");
    }

    try {
      await addToCart({
        product_id: product.id,
        quantity,
        customer_id: currentUser?.id,
        product_type: product.productType || product.source_category || "book",
      });
    } catch (error) {
      console.error("Cart API error", error?.response?.data || error.message);
    }
  };

  const updateQty = async (id, quantity) => {
    const safeQuantity = Math.max(1, quantity);
    const previous = cartItems;
    const targetItem = cartItems.find((item) => String(item.id) === String(id));
    const next = previous
      .map((item) => (String(item.id) === String(id) ? { ...item, quantity: safeQuantity } : item))
      .filter((item) => item.quantity > 0);

    setCartItems(next);
    saveCart(next, currentUser?.id);
    showAlert("Đã cập nhật số lượng sản phẩm!", "success");

    if (!currentUser?.id || !targetItem) {
      return;
    }

    try {
      await updateCartQuantity({
        customer_id: currentUser.id,
        product_id: targetItem.id,
        quantity: safeQuantity,
      });
    } catch (error) {
      console.error("Update cart quantity failed", error?.response?.data || error.message);
      setCartItems(previous);
      saveCart(previous, currentUser?.id);
    }
  };

  const removeItem = async (id) => {
    const previous = cartItems;
    const targetItem = cartItems.find((item) => String(item.id) === String(id));
    const next = previous.filter((item) => String(item.id) !== String(id));

    setCartItems(next);
    saveCart(next, currentUser?.id);
    showAlert("Đã xóa sản phẩm khỏi giỏ hàng!", "danger");

    if (!currentUser?.id || !targetItem) {
      return;
    }

    try {
      await removeCartItem({
        customer_id: currentUser.id,
        product_id: targetItem.id,
      });
    } catch (error) {
      console.error("Remove cart item failed", error?.response?.data || error.message);
      setCartItems(previous);
      saveCart(previous, currentUser?.id);
    }
  };

  const onCheckoutSuccess = () => {
    setCartItems([]);
    saveCart([], currentUser?.id);
  };

  const onAuthSuccess = (data) => {
    if (data?.token) {
      localStorage.setItem("jwt_token", data.token);
    }
    if (data?.customer) {
      localStorage.setItem("current_user", JSON.stringify(data.customer));
      setCurrentUser(data.customer);
    }
  };

  const onLogout = () => {
    localStorage.removeItem("jwt_token");
    localStorage.removeItem("current_user");
    setCurrentUser(null);
  };

  return (
    <div className="min-vh-100 app-shell">
      <Header cartCount={cartCount} currentUser={currentUser} onLogout={onLogout} />
      <main className="container py-4">
        <Routes>
          <Route path="/" element={<HomePage onAddToCart={onAddToCart} currentUser={currentUser} />} />
          <Route path="/products/:id" element={<ProductDetailPage onAddToCart={onAddToCart} />} />
          <Route
            path="/cart"
            element={<CartPage cartItems={cartItems} updateQty={updateQty} removeItem={removeItem} currentUser={currentUser} onCheckoutSuccess={onCheckoutSuccess} showAlert={showAlert} />}
          />
          <Route path="/auth" element={<AuthPage onAuthSuccess={onAuthSuccess} />} />
          <Route path="/search" element={<SearchResultsPage onAddToCart={onAddToCart} />} />
          <Route path="/image-search" element={<ImageSearchPage onAddToCart={onAddToCart} />} />
          <Route path="/orders" element={<MyOrdersPage currentUser={currentUser} />} />
        </Routes>
      </main>
      <ChatWidget currentUser={currentUser} />

      {alert && (
        <div 
          className="custom-floating-toast shadow-lg position-fixed border-0 rounded-3 px-4 py-3" 
          style={{ 
            top: "90px", 
            right: "20px", 
            zIndex: 9999, 
            minWidth: "280px",
            animation: "slideIn 0.3s ease",
            backdropFilter: "blur(8px)",
            backgroundColor: alert.type === "success" ? "rgba(40, 167, 69, 0.95)" : "rgba(220, 53, 69, 0.95)",
            color: "#fff",
            boxShadow: "0 10px 30px rgba(0, 0, 0, 0.15)"
          }}
        >
          <div className="d-flex align-items-center gap-2">
            <span style={{ fontSize: "1.25rem" }}>{alert.type === "success" ? "✅" : "🗑️"}</span>
            <div className="fw-bold">{alert.message}</div>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
