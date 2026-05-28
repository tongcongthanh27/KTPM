import apiClient from "./client";

export async function trackUserAction(userId, productId, action) {
    if (!userId || !productId || !action) return;
    try {
        await apiClient.post("/track/", {
            user_id: String(userId),
            product_id: Number(productId),
            action: String(action),
            timestamp: new Date().toISOString()
        });
    } catch (error) {
        console.warn("Tracking failed", error?.response?.data || error.message);
    }
}
