import { Link, useLocation, useNavigate } from 'react-router-dom';
import { LayoutDashboard, Package, Folders, Users, ShoppingCart, LogOut } from 'lucide-react';

export default function Sidebar() {
  const location = useLocation();
  const navigate = useNavigate();

  const handleLogout = () => {
    localStorage.removeItem('adminToken');
    localStorage.removeItem('adminUsername');
    navigate('/login');
  };

  const menuItems = [
    { path: '/', label: 'Dashboard', icon: LayoutDashboard },
    { path: '/products', label: 'Sản Phẩm', icon: Package },
    { path: '/categories', label: 'Danh Mục', icon: Folders },
    { path: '/users', label: 'Người Dùng', icon: Users },
    { path: '/orders', label: 'Đơn Hàng', icon: ShoppingCart },
  ];

  return (
    <div style={{
      width: '250px',
      height: '100vh',
      position: 'fixed',
      left: 0,
      top: 0,
      background: 'var(--card-bg)',
      borderRight: '1px solid var(--border-color)',
      display: 'flex',
      flexDirection: 'column',
      padding: '1.5rem',
      zIndex: 100
    }}>
      <h2 style={{
        fontSize: '1.5rem',
        fontWeight: '700',
        color: 'var(--text-primary)',
        marginBottom: '2rem',
        letterSpacing: '-0.5px'
      }}>
        Sneat Admin
      </h2>
      
      <nav style={{ flex: 1, display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
        {menuItems.map(item => {
          const Icon = item.icon;
          const isActive = location.pathname === item.path || (item.path !== '/' && location.pathname.startsWith(item.path));
          return (
            <Link
              key={item.path}
              to={item.path}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: '1rem',
                padding: '0.625rem 1rem',
                borderRadius: '0.375rem',
                textDecoration: 'none',
                color: isActive ? 'var(--accent-color)' : 'var(--text-secondary)',
                background: isActive ? 'rgba(105, 108, 255, 0.16)' : 'transparent',
                transition: 'all 0.2s',
                fontWeight: isActive ? '600' : '400'
              }}
            >
              <Icon size={20} color={isActive ? 'var(--accent-color)' : 'currentColor'} />
              {item.label}
            </Link>
          );
        })}
      </nav>
      
      <button 
        onClick={handleLogout}
        className="btn"
        style={{
          background: 'rgba(239, 68, 68, 0.1)',
          color: 'var(--danger-color)',
          border: '1px solid rgba(239, 68, 68, 0.2)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          gap: '0.5rem'
        }}
      >
        <LogOut size={18} />
        Đăng xuất
      </button>
    </div>
  );
}
