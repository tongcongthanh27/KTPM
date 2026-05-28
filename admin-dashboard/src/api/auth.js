import client from './client';

export const login = async (username, password) => {
  const response = await client.post('admin/login/', { username, password });
  return response.data;
};

export const verifyToken = async (token) => {
  const response = await client.post('admin/verify/', { token });
  return response.data;
};
