import apiClient from "./client";

/**
 * Standard text/sql search 
 * Reuses the existing SearchResponse (pagination, query, etc) format.
 */
export async function performTextSearch(query, page = 1, size = 20) {
    const response = await apiClient.post("/search/", {
        query: query,
        pagination: {
            page: page,
            size: size
        },
        filters: {},
        sort: { field: "relevance", direction: "desc" }
    });
    return response.data;
}

/**
 * Fast image-only search (Returns plain list of SearchProduct)
 */
export async function performImageSearch(file, limit = 12) {
    const formData = new FormData();
    formData.append("file", file);
    
    const response = await apiClient.post(`/search/search/image?limit=${limit}`, formData, {
        headers: {
            "Content-Type": "multipart/form-data",
        },
    });
    
    return response.data;
}

/**
 * Advanced Hybrid Search combining Text and Binary components
 * (Returns list of SearchProduct)
 */
export async function performHybridSearch({ textQuery, file, limit = 12, filters = {} }) {
    const formData = new FormData();
    
    if (textQuery) formData.append("text_query", textQuery);
    if (file) formData.append("file", file);
    
    formData.append("limit", limit);
    
    if (filters.brand) formData.append("brand", filters.brand);
    if (filters.category) formData.append("category", filters.category);
    if (filters.priceMin) formData.append("price_min", filters.priceMin);
    if (filters.priceMax) formData.append("price_max", filters.priceMax);

    const response = await apiClient.post("/search/search/hybrid", formData, {
        headers: {
            "Content-Type": "multipart/form-data",
        },
    });
    
    return response.data;
}
