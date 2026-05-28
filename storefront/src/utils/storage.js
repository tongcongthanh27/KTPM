const CART_KEY = "storefront_cart";

export function loadCart(userId) {
    try {
        const key = userId ? `${CART_KEY}_${userId}` : CART_KEY;
        const raw = localStorage.getItem(key);
        return raw ? JSON.parse(raw) : [];
    } catch {
        return [];
    }
}

export function saveCart(items, userId) {
    const key = userId ? `${CART_KEY}_${userId}` : CART_KEY;
    localStorage.setItem(key, JSON.stringify(items));
}
