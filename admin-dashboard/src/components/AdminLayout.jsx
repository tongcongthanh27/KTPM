import { Outlet, Navigate } from 'react-router-dom';
import Sidebar from './Sidebar';

export default function AdminLayout() {
  const token = localStorage.getItem('adminToken');
  
  if (!token) {
    return <Navigate to="/login" replace />;
  }

  return (
    <div style={{ display: 'flex', minHeight: '100vh', background: 'var(--bg-color)' }}>
      <Sidebar />
      <div style={{ marginLeft: '250px', flex: 1, padding: '2rem', width: 'calc(100% - 250px)' }}>
        <Outlet />
      </div>
    </div>
  );
}
