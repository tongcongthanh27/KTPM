import { useState, useEffect } from 'react';
import { productsService, categoriesService } from '../api/services';
import { Edit2, Trash2, Plus, Search } from 'lucide-react';

export default function ProductsPage() {
  const [products, setProducts] = useState([]);
  const [categories, setCategories] = useState([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');
  const [filterType, setFilterType] = useState('all');
  const [currentPage, setCurrentPage] = useState(1);
  const itemsPerPage = 20;
  const [showModal, setShowModal] = useState(false);
  const [editingId, setEditingId] = useState(null);
  const [formData, setFormData] = useState({
    name: '',
    description: '',
    price: '',
    stock: '',
    category_id: '',
    image_base_url: ''
  });

  useEffect(() => {
    fetchData();
  }, []);

  useEffect(() => {
    setCurrentPage(1); // Reset to page 1 when search or filter changes
  }, [searchQuery, filterType]);

  const fetchData = async () => {
    try {
      const [prods, cats] = await Promise.all([
        productsService.getAll(),
        categoriesService.getAll()
      ]);
      setProducts(prods);
      setCategories(cats);
    } catch (err) {
      console.error('Failed to fetch data', err);
    } finally {
      setLoading(false);
    }
  };

  const openModal = (product = null) => {
    if (product) {
      setEditingId(product.id);
      setFormData({
        name: product.name,
        description: product.description || '',
        price: product.price,
        stock: product.stock,
        category_id: product.category || '',
        image_base_url: product.image_base_url || product.image_thumbnail_url || ''
      });
    } else {
      setEditingId(null);
      setFormData({ name: '', description: '', price: '', stock: '', category_id: '', image_base_url: '' });
    }
    setShowModal(true);
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      const payload = {
        ...formData,
        price: parseFloat(formData.price),
        stock: parseInt(formData.stock),
        category: formData.category_id ? parseInt(formData.category_id) : null
      };
      
      if (editingId) {
        await productsService.update(editingId, payload);
      } else {
        await productsService.create(payload);
      }
      setShowModal(false);
      fetchData();
    } catch (err) {
      console.error('Failed to save product', err);
      alert('Có lỗi xảy ra khi lưu sản phẩm');
    }
  };

  const handleDelete = async (id) => {
    if (window.confirm('Bạn có chắc chắn muốn xóa sản phẩm này?')) {
      try {
        await productsService.delete(id);
        fetchData();
      } catch (err) {
        console.error('Failed to delete', err);
        alert('Không thể xóa sản phẩm');
      }
    }
  };

  if (loading) return <div style={{ color: 'white' }}>Đang tải...</div>;

  return (
    <div>
      <div style={{ marginBottom: '1.5rem' }}>
        <h4 style={{ color: 'var(--text-secondary)', fontWeight: '400', marginBottom: '0.5rem' }}>
          e-Commerce <span style={{ color: 'var(--text-primary)' }}>/ Sản Phẩm</span>
        </h4>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <h1 style={{ fontSize: '1.5rem', fontWeight: '600' }}>Danh sách Sản Phẩm</h1>
          <button className="btn btn-primary" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }} onClick={() => openModal()}>
            <Plus size={18} /> Thêm Sản Phẩm
          </button>
        </div>
      </div>

      <div className="card table-container">
        <div style={{ padding: '1.5rem', borderBottom: '1px solid var(--border-color)', display: 'flex', gap: '1rem', alignItems: 'center' }}>
          <div style={{ position: 'relative', flex: 1, maxWidth: '300px' }}>
            <Search size={18} style={{ position: 'absolute', left: '10px', top: '50%', transform: 'translateY(-50%)', color: 'var(--text-secondary)' }} />
            <input 
              type="text" 
              placeholder="Tìm kiếm sản phẩm..." 
              className="input-field" 
              style={{ paddingLeft: '2.5rem' }}
              value={searchQuery}
              onChange={e => setSearchQuery(e.target.value)}
            />
          </div>
          <select className="input-field" style={{ width: 'auto' }} value={filterType} onChange={e => setFilterType(e.target.value)}>
            <option value="all">Tất cả sản phẩm</option>
            <option value="top-selling">Bán chạy nhất</option>
            <option value="out-of-stock">Sắp hết hàng</option>
          </select>
        </div>
        <table className="table" style={{ margin: 0 }}>
          <thead>
            <tr>
              <th>ID</th>
              <th>Ảnh</th>
              <th>Tên Sản Phẩm</th>
              <th>Giá</th>
              <th>Tồn Kho</th>
              <th>Đã Bán</th>
              <th>Danh Mục</th>
              <th>Thao Tác</th>
            </tr>
          </thead>
          <tbody>
            {products
              .filter(p => {
                if (filterType === 'out-of-stock') return p.stock === 0;
                return true;
              })
              .filter(p => p.name.toLowerCase().includes(searchQuery.toLowerCase()) || p.id.toString().includes(searchQuery))
              .sort((a, b) => {
                if (filterType === 'top-selling') return (b.quantity_sold || 0) - (a.quantity_sold || 0);
                return b.id - a.id;
              })
              .slice((currentPage - 1) * itemsPerPage, currentPage * itemsPerPage)
              .map(p => {
              const cat = categories.find(c => c.id === p.category);
              const imageUrl = p.image_base_url || p.image_thumbnail_url;
              return (
                <tr key={p.id} className="clickable" onClick={() => openModal(p)} title="Nhấn để xem chi tiết / sửa">
                  <td>#{p.id}</td>
                  <td>
                    {imageUrl ? (
                      <img src={imageUrl} alt={p.name} style={{ width: '40px', height: '40px', objectFit: 'cover', borderRadius: '4px' }} />
                    ) : (
                      <div style={{ width: '40px', height: '40px', background: 'var(--border-color)', borderRadius: '4px' }}></div>
                    )}
                  </td>
                  <td style={{ fontWeight: '500' }}>{p.name}</td>
                  <td>{parseFloat(p.price).toLocaleString('vi-VN')} đ</td>
                  <td>
                    <span className={`badge ${p.stock > 0 ? 'badge-success' : 'badge-danger'}`}>
                      {p.stock > 0 ? `Còn hàng (${p.stock})` : 'Hết hàng'}
                    </span>
                  </td>
                  <td>{p.quantity_sold || 0}</td>
                  <td>{cat ? cat.name : 'Không có'}</td>
                  <td onClick={e => e.stopPropagation()}>
                    <div style={{ display: 'flex', gap: '0.5rem' }}>
                      <button onClick={() => openModal(p)} style={{ background: 'none', border: 'none', color: 'var(--accent-color)', cursor: 'pointer' }}><Edit2 size={18} /></button>
                      <button onClick={() => handleDelete(p.id)} style={{ background: 'none', border: 'none', color: 'var(--danger-color)', cursor: 'pointer' }}><Trash2 size={18} /></button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {(() => {
        const filteredProducts = products
          .filter(p => {
            if (filterType === 'out-of-stock') return p.stock === 0;
            return true;
          })
          .filter(p => p.name.toLowerCase().includes(searchQuery.toLowerCase()) || p.id.toString().includes(searchQuery));
          
        const totalPages = Math.ceil(filteredProducts.length / itemsPerPage);
        
        if (totalPages <= 1) return null;
        
        return (
          <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '1rem', marginTop: '1.5rem' }}>
            <button 
              className="btn" 
              disabled={currentPage === 1}
              onClick={() => setCurrentPage(prev => Math.max(prev - 1, 1))}
              style={{ background: currentPage === 1 ? 'var(--border-color)' : 'var(--accent-color)', color: 'white', opacity: currentPage === 1 ? 0.5 : 1 }}
            >
              Trước
            </button>
            <span style={{ color: 'var(--text-secondary)' }}>Trang {currentPage} / {totalPages}</span>
            <button 
              className="btn" 
              disabled={currentPage === totalPages}
              onClick={() => setCurrentPage(prev => Math.min(prev + 1, totalPages))}
              style={{ background: currentPage === totalPages ? 'var(--border-color)' : 'var(--accent-color)', color: 'white', opacity: currentPage === totalPages ? 0.5 : 1 }}
            >
              Sau
            </button>
          </div>
        );
      })()}

      {showModal && (
        <div className="modal-overlay" onClick={() => setShowModal(false)}>
          <div className="modal-content" onClick={e => e.stopPropagation()}>
            <h2 style={{ marginBottom: '1.5rem' }}>{editingId ? 'Sửa Sản Phẩm' : 'Thêm Sản Phẩm'}</h2>
            <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              <div>
                <label style={{ display: 'block', marginBottom: '0.5rem', color: 'var(--text-secondary)' }}>Tên sản phẩm *</label>
                <input type="text" className="input-field" required value={formData.name} onChange={e => setFormData({...formData, name: e.target.value})} />
              </div>
              <div>
                <label style={{ display: 'block', marginBottom: '0.5rem', color: 'var(--text-secondary)' }}>Mô tả</label>
                <textarea className="input-field" rows={3} value={formData.description} onChange={e => setFormData({...formData, description: e.target.value})}></textarea>
              </div>
              <div style={{ display: 'flex', gap: '1rem' }}>
                <div style={{ flex: 1 }}>
                  <label style={{ display: 'block', marginBottom: '0.5rem', color: 'var(--text-secondary)' }}>Giá *</label>
                  <input type="number" step="0.01" className="input-field" required value={formData.price} onChange={e => setFormData({...formData, price: e.target.value})} />
                </div>
                <div style={{ flex: 1 }}>
                  <label style={{ display: 'block', marginBottom: '0.5rem', color: 'var(--text-secondary)' }}>Tồn kho *</label>
                  <input type="number" className="input-field" required value={formData.stock} onChange={e => setFormData({...formData, stock: e.target.value})} />
                </div>
              </div>
              <div>
                <label style={{ display: 'block', marginBottom: '0.5rem', color: 'var(--text-secondary)' }}>Danh mục</label>
                <select className="input-field" value={formData.category_id} onChange={e => setFormData({...formData, category_id: e.target.value})}>
                  <option value="">Chọn danh mục</option>
                  {categories.map(c => (
                    <option key={c.id} value={c.id}>{c.name}</option>
                  ))}
                </select>
              </div>
              <div>
                <label style={{ display: 'block', marginBottom: '0.5rem', color: 'var(--text-secondary)' }}>URL Ảnh</label>
                {formData.image_base_url && (
                  <div style={{ marginBottom: '1rem', display: 'flex', justifyContent: 'center' }}>
                    <img src={formData.image_base_url} alt="Preview" style={{ width: '150px', height: '150px', objectFit: 'cover', borderRadius: '8px', border: '1px solid var(--border-color)' }} />
                  </div>
                )}
                <input type="url" className="input-field" value={formData.image_base_url} onChange={e => setFormData({...formData, image_base_url: e.target.value})} placeholder="https://..." />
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
