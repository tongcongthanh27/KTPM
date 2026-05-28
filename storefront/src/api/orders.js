import apiClient from "./client";

export async function createOrder(payload) {
    const response = await apiClient.post("/orders/", payload);
    return response.data;
}

export async function getCustomerOrders(customerId) {
    const response = await apiClient.get(`/orders/?customer_id=${customerId}`);
    return response.data;
}
