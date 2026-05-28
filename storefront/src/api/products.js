import apiClient from "./client";

export async function fetchAllProducts() {
    const response = await apiClient.get("/products/");
    return response.data;
}

export async function fetchProductById(id) {
    const response = await apiClient.get(`/products/${id}/`);
    return response.data;
}

export async function fetchRecommendations(userId, query, brand) {
    const response = await apiClient.get(`/recommend/${userId}/`, {
        params: { query, brand }
    });
    return response.data;
}

// Backward compatibility or categorized views if needed
export const fetchBooks = () => fetchAllProducts();
export const fetchClothes = () => fetchAllProducts();

