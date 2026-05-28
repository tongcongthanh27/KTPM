import { useEffect, useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { statsService, productsService, ordersService } from '../api/services';
import { Package, ShoppingCart, Users, DollarSign, ArrowRight, TrendingUp } from 'lucide-react';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  ArcElement,
  Filler
} from 'chart.js';
import { Line, Doughnut } from 'react-chartjs-2';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  ArcElement,
  Filler
);

export default function DashboardPage() {
  const [stats, setStats] = useState({
    products: null,
    orders: null,
    customers: null,
  });
  const [topProducts, setTopProducts] = useState([]);
  const [recentTransactions, setRecentTransactions] = useState([]);

  const [dateRange, setDateRange] = useState({
    start_date: '',
    end_date: ''
  });

  useEffect(() => {
    fetchStats();
  }, [dateRange]);

  const fetchStats = async () => {
    try {
      const [prodRes, ordRes, custRes, allProds, allOrders] = await Promise.all([
        statsService.getProducts(),
        statsService.getOrders(dateRange.start_date, dateRange.end_date),
        statsService.getCustomers(),
        productsService.getAll(),
        ordersService.getAll()
      ]);
      setStats({
        products: prodRes,
        orders: ordRes,
        customers: custRes,
      });
      setTopProducts(allProds.sort((a,b) => (b.quantity_sold || 0) - (a.quantity_sold || 0)).slice(0, 5));
      setRecentTransactions(allOrders.slice(0, 5));
    } catch (err) {
      console.error('Failed to fetch stats', err);
    }
  };

  const navigate = useNavigate();

  const StatCard = ({ title, value, icon: Icon, color, linkTo }) => (
    <div 
      className="card" 
      onClick={() => linkTo && navigate(linkTo)}
      style={{ 
        padding: '1.5rem', display: 'flex', alignItems: 'center', gap: '1rem', 
        cursor: linkTo ? 'pointer' : 'default',
        transition: 'transform 0.2s',
      }}
      onMouseEnter={e => linkTo && (e.currentTarget.style.transform = 'translateY(-2px)')}
      onMouseLeave={e => linkTo && (e.currentTarget.style.transform = 'translateY(0)')}
    >
      <div style={{ background: `rgba(${color}, 0.1)`, color: `rgb(${color})`, padding: '1rem', borderRadius: '12px' }}>
        <Icon size={24} />
      </div>
      <div>
        <h3 style={{ color: 'var(--text-secondary)', fontSize: '0.875rem', fontWeight: '500', marginBottom: '0.25rem' }}>{title}</h3>
        <p style={{ fontSize: '1.5rem', fontWeight: 'bold' }}>{value !== null && value !== undefined ? value : '...'}</p>
      </div>
    </div>
  );

  const chartData = {
    labels: stats.orders?.recent_orders?.map(o => o.day) || [],
    datasets: [
      {
        label: 'Doanh thu (đ)',
        data: stats.orders?.recent_orders?.map(o => parseFloat(o.revenue || 0)) || [],
        borderColor: 'rgb(105, 108, 255)',
        backgroundColor: 'rgba(105, 108, 255, 0.2)',
        yAxisID: 'y',
        tension: 0.4,
        fill: true,
        pointBackgroundColor: '#fff',
        pointBorderColor: '#696cff'
      },
      {
        label: 'Số đơn hàng',
        data: stats.orders?.recent_orders?.map(o => o.count) || [],
        borderColor: 'rgb(113, 221, 55)',
        backgroundColor: 'rgba(113, 221, 55, 0.2)',
        yAxisID: 'y1',
        tension: 0.4,
        fill: true,
        pointBackgroundColor: '#fff',
        pointBorderColor: '#71dd37'
      }
    ],
  };

  const chartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    interaction: {
      mode: 'index',
      intersect: false,
    },
    scales: {
      y: {
        type: 'linear',
        display: true,
        position: 'left',
        ticks: { color: 'var(--text-secondary)' },
        grid: { color: 'var(--border-color)', drawBorder: false }
      },
      y1: {
        type: 'linear',
        display: false,
        position: 'right',
      },
      x: {
        ticks: { color: 'var(--text-secondary)' },
        grid: { display: false, drawBorder: false }
      }
    },
    plugins: {
      legend: { display: false }
    }
  };

  const doughnutData = {
    labels: stats.orders?.by_status?.map(s => s.status) || [],
    datasets: [{
      data: stats.orders?.by_status?.map(s => s.count) || [],
      backgroundColor: [
        '#696cff', // Primary
        '#71dd37', // Success
        '#ffab00', // Warning
        '#ff3e1d', // Danger
        '#03c3ec'  // Info
      ],
      borderWidth: 0,
      hoverOffset: 4
    }]
  };

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem' }}>
        <h1 style={{ fontSize: '1.875rem', fontWeight: 'bold' }}>Dashboard</h1>
        <div style={{ display: 'flex', gap: '1rem' }}>
          <div>
            <label style={{ display: 'block', fontSize: '0.875rem', color: 'var(--text-secondary)', marginBottom: '0.25rem' }}>Từ ngày (Đơn hàng)</label>
            <input 
              type="date" 
              className="input-field" 
              style={{ padding: '0.5rem', background: 'var(--card-bg)' }}
              value={dateRange.start_date}
              onChange={e => setDateRange({...dateRange, start_date: e.target.value})}
            />
          </div>
          <div>
            <label style={{ display: 'block', fontSize: '0.875rem', color: 'var(--text-secondary)', marginBottom: '0.25rem' }}>Đến ngày (Đơn hàng)</label>
            <input 
              type="date" 
              className="input-field" 
              style={{ padding: '0.5rem', background: 'var(--card-bg)' }}
              value={dateRange.end_date}
              onChange={e => setDateRange({...dateRange, end_date: e.target.value})}
            />
          </div>
        </div>
      </div>
      
      {/* Row 1: Welcome & Stats */}
      <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '1.5rem', marginBottom: '1.5rem' }}>
        {/* Welcome Card */}
        <div className="card" style={{ display: 'flex', flexDirection: 'row', overflow: 'hidden' }}>
          <div style={{ padding: '1.5rem', flex: 1, display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
            <h3 style={{ fontSize: '1.25rem', color: 'var(--accent-color)', marginBottom: '1rem' }}>Chúc mừng Admin! 🎉</h3>
            <p style={{ color: 'var(--text-secondary)', marginBottom: '1rem' }}>
              Bạn vừa đạt doanh thu <span style={{ fontWeight: 'bold', color: 'var(--text-primary)' }}>{stats.orders?.total_revenue ? `${parseFloat(stats.orders.total_revenue).toLocaleString('vi-VN')} đ` : '0 đ'}</span> hôm nay.
              Tiếp tục duy trì phong độ và kiểm tra chi tiết các đơn hàng mới nhé!
            </p>
            <div>
              <Link to="/orders" className="btn btn-primary" style={{ display: 'inline-flex', fontSize: '0.875rem' }}>Xem Đơn Hàng</Link>
            </div>
          </div>
          <div style={{ padding: '1.5rem', display: 'flex', alignItems: 'center' }}>
            <img src="https://demos.themeselection.com/sneat-bootstrap-html-admin-template-free/assets/img/illustrations/man-with-laptop-light.png" alt="Welcome" style={{ height: '140px' }} />
          </div>
        </div>

        {/* Mini Stats */}
        <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '1.5rem' }}>
          <StatCard title="Đơn Hàng" value={stats.orders?.total_orders} icon={ShoppingCart} color="105, 108, 255" />
          <StatCard title="Sản Phẩm" value={stats.products?.total_products} icon={Package} color="113, 221, 55" />
          <StatCard title="Khách Hàng" value={stats.customers?.total_customers} icon={Users} color="3, 195, 236" />
          <div className="card" style={{ padding: '1.5rem', display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
             <h3 style={{ fontSize: '1rem', color: 'var(--text-secondary)' }}>Hết hàng</h3>
             <p style={{ fontSize: '1.5rem', fontWeight: 'bold', color: 'var(--danger-color)', marginTop: '0.5rem' }}>{stats.products?.out_of_stock || 0}</p>
          </div>
        </div>
      </div>

      {/* Row 2: Charts */}
      <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: '1.5rem', marginBottom: '1.5rem' }}>
        <div className="card">
          <div style={{ padding: '1.5rem', borderBottom: '1px solid var(--border-color)' }}>
            <h3 style={{ fontSize: '1.125rem', fontWeight: '600' }}>Biểu đồ Doanh Thu</h3>
          </div>
          <div style={{ padding: '1.5rem', height: '350px' }}>
            <Line options={chartOptions} data={chartData} />
          </div>
        </div>

        <div className="card">
          <div style={{ padding: '1.5rem', borderBottom: '1px solid var(--border-color)' }}>
            <h3 style={{ fontSize: '1.125rem', fontWeight: '600' }}>Thống kê Đơn Hàng</h3>
          </div>
          <div style={{ padding: '1.5rem', display: 'flex', justifyContent: 'center', height: '350px' }}>
            <Doughnut data={doughnutData} options={{ maintainAspectRatio: false, plugins: { legend: { position: 'bottom' } } }} />
          </div>
        </div>
      </div>

      {/* Row 3: Lists */}
      <div style={{ display: 'grid', gridTemplateColumns: '1fr 2fr', gap: '1.5rem' }}>
        {/* Top Products */}
        <div className="card">
          <div style={{ padding: '1.5rem', borderBottom: '1px solid var(--border-color)', display: 'flex', justifyContent: 'space-between' }}>
            <h3 style={{ fontSize: '1.125rem', fontWeight: '600' }}>Sản Phẩm Bán Chạy</h3>
          </div>
          <ul style={{ listStyle: 'none', padding: 0, margin: 0 }}>
            {topProducts.map((p, i) => (
              <li key={p.id} style={{ display: 'flex', alignItems: 'center', padding: '1rem 1.5rem', borderBottom: i < topProducts.length - 1 ? '1px solid var(--border-color)' : 'none' }}>
                <img src={p.image_base_url || p.image_thumbnail_url} alt={p.name} style={{ width: '40px', height: '40px', borderRadius: '8px', objectFit: 'cover', marginRight: '1rem' }} />
                <div style={{ flex: 1 }}>
                  <h4 style={{ fontSize: '0.9375rem', fontWeight: '600', marginBottom: '0.25rem', color: 'var(--text-primary)' }}>{p.name}</h4>
                  <p style={{ fontSize: '0.8125rem', color: 'var(--text-secondary)' }}>{parseFloat(p.price).toLocaleString('vi-VN')} đ</p>
                </div>
                <div style={{ fontWeight: '600', color: 'var(--success-color)' }}>{p.quantity_sold} đã bán</div>
              </li>
            ))}
          </ul>
        </div>

        {/* Recent Transactions */}
        <div className="card table-container">
          <div style={{ padding: '1.5rem', borderBottom: '1px solid var(--border-color)' }}>
            <h3 style={{ fontSize: '1.125rem', fontWeight: '600' }}>Giao Dịch Gần Đây</h3>
          </div>
          <table className="table" style={{ margin: 0 }}>
            <thead>
              <tr>
                <th>Mã Đơn</th>
                <th>Ngày</th>
                <th>Trạng Thái</th>
                <th>Thanh Toán</th>
                <th>Tổng Tiền</th>
              </tr>
            </thead>
            <tbody>
              {recentTransactions.map(o => (
                <tr key={o.id}>
                  <td style={{ color: 'var(--accent-color)', fontWeight: '600' }}>#{o.id}</td>
                  <td>{new Date(o.created_at).toLocaleDateString('vi-VN')}</td>
                  <td>
                    <span className={`badge ${o.status === 'APPROVED' ? 'badge-success' : o.status === 'REJECTED' ? 'badge-danger' : 'badge-warning'}`}>
                      {o.status}
                    </span>
                  </td>
                  <td>
                    <span className={`badge ${o.payment_status === 'PAID' ? 'badge-success' : o.payment_status === 'REFUNDED' ? 'badge-info' : 'badge-warning'}`}>
                      {o.payment_status}
                    </span>
                  </td>
                  <td style={{ fontWeight: '600' }}>{parseFloat(o.total_amount).toLocaleString('vi-VN')} đ</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
