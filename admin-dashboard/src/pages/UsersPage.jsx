import { useState, useEffect } from 'react';
import { usersService } from '../api/services';
import { Edit2, Trash2, Plus, Search } from 'lucide-react';

export default function UsersPage() {
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [formData, setFormData] = useState({ 
    username: '', 
    email: '', 
    first_name: '', 
    last_name: '', 
    password: '' 
  });

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const data = await usersService.getAll();
      setUsers(data);
    } catch (err) {
      console.error('Failed to fetch', err);
    } finally {
      setLoading(false);
    }
  };

  const openModal = (user = null) => {
    if (user) {
      setEditingId(user.id);
      setFormData({ 
        username: user.username, 
        email: user.email, 
        first_name: user.first_name || '', 
        last_name: user.last_name || '',
        password: '' // Don't populate password on edit
      });
    } else {
      setEditingId(null);
      setFormData({ username: '', email: '', first_name: '', last_name: '', password: '' });
    }
    setShowModal(true);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const payload = { ...formData };
      if (editingId && !payload.password) {
        delete payload.password; // Don't send empty password when updating
      }
      
      if (editingId) {
        await usersService.update(editingId, payload);
      } else {
        await usersService.create(payload);
      }
      setShowModal(false);
      fetchData();
    } catch (err) {
      alert('Lỗi lưu người dùng');
    }
  };

  const handleDelete = async (id) => {
    if (window.confirm('Xóa người dùng này?')) {
      try {
        await usersService.delete(id);
        fetchData();
      } catch (err) {
        alert('Không thể xóa');
      }
    }
  };

  if (loading) return <div>Đang tải...</div>;

  return (
    <div>
      <div style={{ marginBottom: '1.5rem' }}>
        <h4 style={{ color: 'var(--text-secondary)', fontWeight: '400', marginBottom: '0.5rem' }}>
          Hệ Thống <span style={{ color: 'var(--text-primary)' }}>/ Người Dùng</span>
        </h4>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <h1 style={{ fontSize: '1.5rem', fontWeight: '600' }}>Quản lý Người Dùng</h1>
        </div>
      </div>

      <div className="card table-container">
        <div style={{ padding: '1.5rem', borderBottom: '1px solid var(--border-color)', display: 'flex', gap: '1rem', alignItems: 'center', justifyContent: 'space-between' }}>
          <div style={{ position: 'relative', flex: 1, maxWidth: '300px' }}>
            <Search size={18} style={{ position: 'absolute', left: '10px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-secondary)' }} />
            <input 
              type="text" 
              placeholder="Tìm kiếm người dùng..." 
              className="input-field" 
              style={{ paddingLeft: '2.5rem' }}
              value={searchQuery}
              onChange={e => setSearchQuery(e.target.value)}
            />
          </div>
          <button className="btn btn-primary" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }} onClick={() => openModal()}>
            <Plus size={18} /> Thêm Người Dùng
          </button>
        </div>
        <table className="table">
          <thead>
            <tr>
              <th>ID</th>
              <th>Tên Đăng Nhập</th>
              <th>Email</th>
              <th>Họ Tên</th>
              <th>Ngày Tham Gia</th>
              <th>Thao Tác</th>
            </tr>
          </thead>
          <tbody>
            {users.filter(u => 
              u.username?.toLowerCase().includes(searchQuery.toLowerCase()) || 
              u.email?.toLowerCase().includes(searchQuery.toLowerCase()) ||
              (u.first_name && u.first_name.toLowerCase().includes(searchQuery.toLowerCase())) ||
              (u.last_name && u.last_name.toLowerCase().includes(searchQuery.toLowerCase()))
            ).map(u => (
              <tr key={u.id}>
                <td>#{u.id}</td>
                <td style={{ fontWeight: '500' }}>{u.username}</td>
                <td>{u.email}</td>
                <td>{u.first_name} {u.last_name}</td>
                <td>{new Date(u.created_at).toLocaleDateString('vi-VN')}</td>
                <td>
                  <div style={{ display: 'flex', gap: '0.5rem' }}>
                    <button onClick={() => openModal(u)} style={{ background: 'none', border: 'none', color: 'var(--accent-color)', cursor: 'pointer' }}><Edit2 size={18} /></button>
                    <button onClick={() => handleDelete(u.id)} style={{ background: 'none', border: 'none', color: 'var(--danger-color)', cursor: 'pointer' }}><Trash2 size={18} /></button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {showModal && (
        <div className="modal-overlay" onClick={() => setShowModal(false)}>
          <div className="modal-content" onClick={e => e.stopPropagation()}>
            <h2 style={{ marginBottom: '1.5rem' }}>{editingId ? 'Sửa Người Dùng' : 'Thêm Người Dùng'}</h2>
            <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              <div>
                <label style={{ display: 'block', marginBottom: '0.5rem', color: 'var(--text-secondary)' }}>Tên đăng nhập *</label>
                <input type="text" className="input-field" required value={formData.username} onChange={e => setFormData({...formData, username: e.target.value})} />
              </div>
              <div>
                <label style={{ display: 'block', marginBottom: '0.5rem', color: 'var(--text-secondary)' }}>Email *</label>
                <input type="email" className="input-field" required value={formData.email} onChange={e => setFormData({...formData, email: e.target.value})} />
              </div>
              <div style={{ display: 'flex', gap: '1rem' }}>
                <div style={{ flex: 1 }}>
                  <label style={{ display: 'block', marginBottom: '0.5rem', color: 'var(--text-secondary)' }}>Họ</label>
                  <input type="text" className="input-field" value={formData.first_name} onChange={e => setFormData({...formData, first_name: e.target.value})} />
                </div>
                <div style={{ flex: 1 }}>
                  <label style={{ display: 'block', marginBottom: '0.5rem', color: 'var(--text-secondary)' }}>Tên</label>
                  <input type="text" className="input-field" value={formData.last_name} onChange={e => setFormData({...formData, last_name: e.target.value})} />
                </div>
              </div>
              <div>
                <label style={{ display: 'block', marginBottom: '0.5rem', color: 'var(--text-secondary)' }}>
                  Mật khẩu {editingId && '(để trống nếu không đổi)'} {!editingId && '*'}
                </label>
                <input type="password" className="input-field" required={!editingId} value={formData.password} onChange={e => setFormData({...formData, password: e.target.value})} />
              </div>
              
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '1rem', marginTop: '1rem' }}>
                <button type="button" className="btn" onClick={() => setShowModal(false)} style={{ background: 'var(--border-color)', color: 'white' }}>Hủy</button>
                <button type="submit" className="btn btn-primary">Lưu</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
