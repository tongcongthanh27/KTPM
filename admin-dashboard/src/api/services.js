import client from './client';

export const productsService = {
  getAll: (categoryId = '') => {
    const params = categoryId ? { category_id: categoryId } : {};
    return client.get('product/products/', { params }).then(res => res.data);
  },
  getById: (id) => client.get(`product/products/${id}/`).then(res => res.data),
  create: (data) => client.post('product/products/', data).then(res => res.data),
  update: (id, data) => client.put(`product/products/${id}/`, data).then(res => res.data),
  delete: (id) => client.delete(`product/products/${id}/`).then(res => res.data),
};

export const categoriesService = {
  getAll: () => client.get('product/categories/').then(res => res.data),
  create: (data) => client.post('product/categories/', data).then(res => res.data),
  update: (id, data) => client.put(`product/categories/${id}/`, data).then(res => res.data),
  delete: (id) => client.delete(`product/categories/${id}/`).then(res => res.data),
};

export const usersService = {
  getAll: () => client.get('customer/customers/').then(res => res.data),
  create: (data) => client.post('customer/customers/', data).then(res => res.data),
  update: (id, data) => client.put(`customer/customers/${id}/`, data).then(res => res.data),
  delete: (id) => client.delete(`customer/customers/${id}/`).then(res => res.data),
};

export const ordersService = {
  getAll: (filters = {}) => client.get('order/orders/', { params: filters }).then(res => res.data),
  action: (id, actionData) => client.put(`admin/orders/${id}/action/`, actionData).then(res => res.data),
};

export const statsService = {
  getProducts: () => client.get('admin/stats/products/').then(res => res.data),
  getOrders: (startDate, endDate) => {
    const params = {};
    if (startDate) params.start_date = startDate;
    if (endDate) params.end_date = endDate;
    return client.get('admin/stats/orders/', { params }).then(res => res.data);
  },
  getCustomers: () => client.get('admin/stats/customers/').then(res => res.data),
};
