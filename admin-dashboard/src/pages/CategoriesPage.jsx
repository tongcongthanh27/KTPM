import { useState, useEffect } from 'react';
import { categoriesService, productsService } from '../api/services';
import { Edit2, Trash2, Plus, ExternalLink, Search } from 'lucide-react';
import { useNavigate } from 'react-router-dom';

export default function CategoriesPage() {
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [showModal, setShowModal] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [formData, setFormData] = useState({ name: '', description: '' });
  
  const [showProductsModal, setShowProductsModal] = useState(false);
  const [categoryProducts, setCategoryProducts] = useState([]);
  const [selectedCategory, setSelectedCategory] = useState(null);

  const navigate = useNavigate();

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const cats = await categoriesService.getAll();
      setCategories(cats);
    } catch (err) {
      console.error('Failed to fetch', err);
    } finally {
      setLoading(false);
    }
  };

  const openModal = (cat = null) => {
    if (cat) {
      setEditingId(cat.id);
      setFormData({ name: cat.name, description: cat.description || '' });
    } else {
      setEditingId(null);
      setFormData({ name: '', description: '' });
    }
    setShowModal(true);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      if (editingId) {
        await categoriesService.update(editingId, formData);
      } else {
        await categoriesService.create(formData);
      }
      setShowModal(false);
      fetchData();
    } catch (err) {
      alert('Lỗi lưu danh mục');
    }
  };

  const handleDelete = async (id) => {
    if (window.confirm('Xóa danh mục này?')) {
      try {
        await categoriesService.delete(id);
        fetchData();
      } catch (err) {
        alert('Không thể xóa');
      }
    }
  };

  const handleViewProducts = async (cat) => {
    try {
      setSelectedCategory(cat);
      const prods = await productsService.getAll(cat.id);
      setCategoryProducts(prods);
      setShowProductsModal(true);
    } catch (err) {
      alert('Không thể lấy danh sách sản phẩm');
    }
  };

  if (loading) return <div>Đang tải...</div>;

  return (
    <div>
      <div style={{ marginBottom: '1.5rem' }}>
        <h4 style={{ color: 'var(--text-secondary)', fontWeight: '400', marginBottom: '0.5rem' }}>
          e-Commerce <span style={{ color: 'var(--text-primary)' }}>/ Danh Mục</span>
        </h4>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <h1 style={{ fontSize: '1.5rem', fontWeight: '600' }}>Danh sách Danh Mục</h1>
          <button className="btn btn-primary" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }} onClick={() => openModal()}>
            <Plus size={18} /> Thêm Danh Mục
          </button>
        </div>
      </div>

      <div className="card table-container">
        <div style={{ padding: '1.5rem', borderBottom: '1px solid var(--border-color)', display: 'flex', gap: '1rem', alignItems: 'center' }}>
          <div style={{ position: 'relative', flex: 1, maxWidth: '300px' }}>
            <Search size={18} style={{ position: 'absolute', left: '10px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-secondary)' }} />
            <input 
              type="text" 
              placeholder="Tìm kiếm danh mục..." 
              className="input-field" 
              style={{ paddingLeft: '2.5rem' }}
              value={searchQuery}
              onChange={e => setSearchQuery(e.target.value)}
            />
          </div>
        </div>
        <table className="table" style={{ margin: 0 }}>
          <thead>
            <tr>
              <th>ID</th>
              <th>Tên Danh Mục</th>
              <th>Mô Tả</th>
              <th>Sản Phẩm</th>
              <th>Thao Tác</th>
            </tr>
          </thead>
          <tbody>
            {categories.filter(c => c.name.toLowerCase().includes(searchQuery.toLowerCase())).map(c => (
              <tr key={c.id}>
                <td>#{c.id}</td>
                <td style={{ fontWeight: '500' }}>{c.name}</td>
                <td>{c.description}</td>
                <td>
                  <button onClick={() => handleViewProducts(c)} style={{ background: 'none', border: 'none', color: 'var(--accent-color)', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                    <ExternalLink size={16} /> Xem
                  </button>
                </td>
                <td>
                  <div style={{ display: 'flex', gap: '0.5rem' }}>
                    <button onClick={() => openModal(c)} style={{ background: 'none', border: 'none', color: 'var(--accent-color)', cursor: 'pointer' }}><Edit2 size={18} /></button>
                    <button onClick={() => handleDelete(c.id)} style={{ background: 'none', border: 'none', color: 'var(--danger-color)', cursor: 'pointer' }}><Trash2 size={18} /></button>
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
            <h2 style={{ marginBottom: '1.5rem' }}>{editingId ? 'Sửa Danh Mục' : 'Thêm Danh Mục'}</h2>
            <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              <div>
                <label style={{ display: 'block', marginBottom: '0.5rem', color: 'var(--text-secondary)' }}>Tên danh mục *</label>
                <input type="text" className="input-field" required value={formData.name} onChange={e => setFormData({...formData, name: e.target.value})} />
              </div>
              <div>
                <label style={{ display: 'block', marginBottom: '0.5rem', color: 'var(--text-secondary)' }}>Mô tả</label>
                <textarea className="input-field" rows={3} value={formData.description} onChange={e => setFormData({...formData, description: e.target.value})}></textarea>
              </div>
              <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '1rem', marginTop: '1rem' }}>
                <button type="button" className="btn" onClick={() => setShowModal(false)} style={{ background: 'var(--border-color)', color: 'white' }}>Hủy</button>
                <button type="submit" className="btn btn-primary">Lưu</button>
              </div>
            </form>
          </div>
        </div>
      )}

      {showProductsModal && (
        <div className="modal-overlay" onClick={() => setShowProductsModal(false)}>
          <div className="modal-content" style={{ maxWidth: '800px' }} onClick={e => e.stopPropagation()}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
              <h2>Sản phẩm trong: {selectedCategory?.name}</h2>
              <button onClick={() => navigate('/products')} className="btn btn-primary">Quản lý Sản Phẩm</button>
            </div>
            
            {categoryProducts.length === 0 ? (
              <p style={{ color: 'var(--text-secondary)' }}>Không có sản phẩm nào trong danh mục này.</p>
            ) : (
              <div className="table-container">
                <table className="table">
                  <thead>
                    <tr>
                      <th>ID</th>
                      <th>Tên Sản Phẩm</th>
                      <th>Giá</th>
                      <th>Kho</th>
                    </tr>
                  </thead>
                  <tbody>
                    {categoryProducts.map(p => (
                      <tr key={p.id}>
                        <td>#{p.id}</td>
                        <td>{p.name}</td>
                        <td>{parseFloat(p.price).toLocaleString('vi-VN')} đ</td>
                        <td>{p.stock}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            
            <div style={{ display: 'flex', justifyContent: 'flex-end', marginTop: '1.5rem' }}>
              <button onClick={() => setShowProductsModal(false)} className="btn" style={{ background: 'var(--border-color)', color: 'white' }}>Đóng</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
