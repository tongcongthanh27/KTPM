import { useState, useEffect } from 'react';
import { ordersService } from '../api/services';
import { CheckCircle, XCircle, Search } from 'lucide-react';

export default function OrdersPage() {
  const [orders, setOrders] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  
  const [filters, setFilters] = useState({
    status: '',
    start_date: '',
    end_date: ''
  });

  useEffect(() => {
    fetchData();
  }, [filters]);

  const fetchData = async () => {
    setLoading(true);
    try {
      // Remove empty filters
      const activeFilters = Object.fromEntries(
        Object.entries(filters).filter(([_, v]) => v !== '')
      );
      const data = await ordersService.getAll(activeFilters);
      setOrders(data);
    } catch (err) {
      console.error('Failed to fetch orders', err);
    } finally {
      setLoading(false);
    }
  };

  const handleAction = async (id, action) => {
    let confirmMessage = `Bạn có chắc chắn muốn ${action === 'APPROVED' ? 'duyệt' : 'từ chối'} đơn hàng này?`;
    
    if (action === 'REJECTED') {
      const order = orders.find(o => o.id === id);
      if (order && order.payment_status === 'PAID') {
        confirmMessage = 'Đơn hàng này đã thanh toán. Từ chối đơn hàng sẽ tự động HOÀN TIỀN cho khách. Tiếp tục?';
      }
    }

    if (window.confirm(confirmMessage)) {
      try {
        await ordersService.action(id, { status: action });
        fetchData();
      } catch (err) {
        console.error('Failed to update action', err);
        alert('Có lỗi xảy ra');
      }
    }
  };



  return (
    <div>
      <div style={{ marginBottom: '1.5rem' }}>
        <h4 style={{ color: 'var(--text-secondary)', fontWeight: '400', marginBottom: '0.5rem' }}>
          e-Commerce <span style={{ color: 'var(--text-primary)' }}>/ Đơn Hàng</span>
        </h4>
        <h1 style={{ fontSize: '1.5rem', fontWeight: '600' }}>Danh sách Đơn Hàng</h1>
      </div>

      <div className="card table-container">
        <div style={{ padding: '1.5rem', borderBottom: '1px solid var(--border-color)', display: 'flex', gap: '1rem', alignItems: 'flex-end' }}>
          <div style={{ flex: 1, maxWidth: '200px' }}>
            <label style={{ display: 'block', marginBottom: '0.5rem', color: 'var(--text-secondary)' }}>Trạng thái</label>
            <select 
              className="input-field" 
              value={filters.status} 
              onChange={e => setFilters({...filters, status: e.target.value})}
            >
              <option value="">Tất cả trạng thái</option>
              <option value="PENDING">Chờ xử lý (Pending)</option>
              <option value="PAID">Đã thanh toán (Paid)</option>
              <option value="APPROVED">Đã duyệt (Approved)</option>
              <option value="REJECTED">Đã từ chối (Rejected)</option>
            </select>
          </div>
          <div style={{ flex: 1, maxWidth: '200px' }}>
            <label style={{ display: 'block', marginBottom: '0.5rem', color: 'var(--text-secondary)' }}>Mã đơn hàng</label>
            <div style={{ position: 'relative' }}>
              <Search size={18} style={{ position: 'absolute', left: '10px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-secondary)' }} />
              <input 
                type="text" 
                placeholder="Tìm mã đơn..." 
                className="input-field" 
                style={{ paddingLeft: '2.5rem' }}
                value={searchQuery}
                onChange={e => setSearchQuery(e.target.value)}
              />
            </div>
          </div>
        </div>

        {loading ? (
          <div style={{ padding: '2rem', textAlign: 'center' }}>Đang tải...</div>
        ) : (
          <table className="table" style={{ margin: 0 }}>
            <thead>
              <tr>
                <th>Mã Đơn</th>
                <th>Khách Hàng (ID)</th>
                <th>Tổng Tiền</th>
                <th>Trạng Thái</th>
                <th>Thanh Toán</th>
                <th>Ngày Đặt</th>
                <th>Thao Tác</th>
              </tr>
            </thead>
            <tbody>
              {orders.filter(o => 
                o.id.toString().includes(searchQuery) || 
                (o.customer_id && o.customer_id.toString().includes(searchQuery))
              ).length === 0 ? (
                <tr>
                  <td colSpan="7" style={{ textAlign: 'center', padding: '2rem', color: 'var(--text-secondary)' }}>
                    Không tìm thấy đơn hàng nào.
                  </td>
                </tr>
              ) : orders.filter(o => 
                o.id.toString().includes(searchQuery) || 
                (o.customer_id && o.customer_id.toString().includes(searchQuery))
              ).map(o => (
                <tr key={o.id}>
                  <td>#{o.id}</td>
                  <td>{o.customer_id}</td>
                  <td style={{ fontWeight: '500' }}>{parseFloat(o.total_amount).toLocaleString('vi-VN')} đ</td>
                  <td>
                    <span className={`badge ${o.status === 'APPROVED' ? 'badge-success' : o.status === 'REJECTED' ? 'badge-danger' : o.status === 'PAID' ? 'badge-info' : 'badge-warning'}`}>
                      {o.status}
                    </span>
                  </td>
                  <td>
                    <span className={`badge ${o.payment_status === 'PAID' ? 'badge-success' : o.payment_status === 'REFUNDED' ? 'badge-info' : 'badge-warning'}`}>
                      {o.payment_status}
                    </span>
                  </td>
                  <td>{new Date(o.created_at).toLocaleString('vi-VN')}</td>
                  <td>
                    {((o.status || '').toUpperCase() === 'PENDING' || (o.status || '').toUpperCase() === 'PAID') && (
                      <div style={{ display: 'flex', gap: '0.5rem' }}>
                        <button onClick={() => handleAction(o.id, 'APPROVED')} title="Chấp nhận" style={{ background: '#fff', border: '1px solid var(--success-color)', color: 'var(--success-color)', cursor: 'pointer', padding: '0.25rem 0.5rem', borderRadius: '4px', display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                          <CheckCircle size={16} /> Chấp nhận
                        </button>
                        <button onClick={() => handleAction(o.id, 'REJECTED')} title="Từ chối" style={{ background: '#fff', border: '1px solid var(--danger-color)', color: 'var(--danger-color)', cursor: 'pointer', padding: '0.25rem 0.5rem', borderRadius: '4px', display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                          <XCircle size={16} /> Từ chối
                        </button>
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
