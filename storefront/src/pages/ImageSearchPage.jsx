import { useEffect, useState, useRef } from "react";
import { performImageSearch, performHybridSearch } from "../api/search";
import LoadingState from "../components/LoadingState";
import ProductCard from "../components/ProductCard";

function ImageSearchPage({ onAddToCart }) {
    const [selectedFile, setSelectedFile] = useState(null);
    const [previewUrl, setPreviewUrl] = useState(null);
    const [products, setProducts] = useState([]);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");
    const [textQuery, setTextQuery] = useState("");
    const [isDragging, setIsDragging] = useState(false);

    const fileInputRef = useRef(null);

    // Helper: Load image file, generate local preview URL
    const handleImageSelection = (file) => {
        if (!file || !file.type.startsWith("image/")) return;
        
        setSelectedFile(file);
        const objectUrl = URL.createObjectURL(file);
        setPreviewUrl(objectUrl);
        
        // Auto trigger search immediately after setting file 
        // (optional, but user usually wants direct feedback). 
        // We delay slightly to let set state commit.
        setTimeout(() => runSearch(file, textQuery), 50);
    };

    // Effect: Listen for paste events globally on the document
    useEffect(() => {
        const handleGlobalPaste = (event) => {
            const items = (event.clipboardData || event.originalEvent.clipboardData).items;
            for (let index in items) {
                const item = items[index];
                if (item.kind === 'file' && item.type.startsWith('image/')) {
                    const blob = item.getAsFile();
                    handleImageSelection(blob);
                    break; // stop at first image
                }
            }
        };

        window.addEventListener("paste", handleGlobalPaste);
        return () => {
            window.removeEventListener("paste", handleGlobalPaste);
            if (previewUrl) URL.revokeObjectURL(previewUrl);
        };
    }, [previewUrl]);

    const runSearch = async (fileToUse = selectedFile, manualText = textQuery) => {
        if (!fileToUse) return;

        try {
            setLoading(true);
            setError("");
            
            let rawResults = [];
            if (manualText && manualText.trim()) {
                // Hybrid search if text refinement present
                rawResults = await performHybridSearch({
                    file: fileToUse,
                    textQuery: manualText
                });
            } else {
                // Pure image vision search
                rawResults = await performImageSearch(fileToUse);
            }

            // Map response object keys to visual card expected keys
            const normalized = rawResults.map(p => ({
                id: p.product_id,
                name: p.name,
                title: p.name,
                price: p.price,
                brand: p.brand,
                category: p.category,
                product_type: p.category,
                image_medium_url: p.image_url,
                image_base_url: p.image_url,
                relevance_score: p.relevance_score
            }));
            
            setProducts(normalized);
        } catch (err) {
            console.error(err);
            setError("Đã xảy ra lỗi khi phân tích hình ảnh. Vui lòng thử lại.");
        } finally {
            setLoading(false);
        }
    };

    const handleFileChange = (e) => {
        if (e.target.files && e.target.files[0]) {
            handleImageSelection(e.target.files[0]);
        }
    };

    const handleDrop = (e) => {
        e.preventDefault();
        setIsDragging(false);
        if (e.dataTransfer.files && e.dataTransfer.files[0]) {
            handleImageSelection(e.dataTransfer.files[0]);
        }
    };

    const triggerSearchSubmit = (e) => {
        e.preventDefault();
        if (selectedFile) runSearch();
    };

    return (
        <div className="container py-4">
            <div className="text-center mb-5">
                <h2 className="fw-bold text-gradient">Tìm kiếm bằng hình ảnh</h2>
                <p className="text-muted">Tìm kiếm trực quan thông minh được cung cấp bởi AI.</p>
            </div>

            <div className="row">
                <div className="col-lg-4 mb-4">
                    <div className="card shadow-sm border-0 sticky-top" style={{ top: "100px" }}>
                        <div className="card-body p-4">
                            <h5 className="card-title fw-bold mb-3">Tải hình ảnh lên</h5>
                            
                            {/* Dropzone wrapper */}
                            <div 
                                className={`border border-2 border-dashed rounded-4 text-center p-4 mb-3 position-relative cursor-pointer transition-all 
                                    ${isDragging ? "border-primary bg-primary bg-opacity-10" : "border-secondary bg-light"}
                                    ${previewUrl ? "p-2" : "py-5"}`}
                                style={{ minHeight: "180px", cursor: "pointer" }}
                                onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }}
                                onDragLeave={() => setIsDragging(false)}
                                onDrop={handleDrop}
                                onClick={() => fileInputRef.current.click()}
                            >
                                {previewUrl ? (
                                    <img 
                                        src={previewUrl} 
                                        className="img-fluid rounded-3 shadow-sm" 
                                        alt="Preview" 
                                        style={{ maxHeight: "240px", width: "auto", objectFit: "contain" }}
                                    />
                                ) : (
                                    <div>
                                        <div className="fs-1 text-secondary opacity-50 mb-2">📷</div>
                                        <p className="mb-1 fw-medium text-dark">Kéo thả file vào đây</p>
                                        <p className="small text-muted mb-0">hoặc nhấn để chọn tệp</p>
                                    </div>
                                )}
                                <input 
                                    type="file" 
                                    ref={fileInputRef} 
                                    onChange={handleFileChange} 
                                    accept="image/*" 
                                    className="d-none" 
                                />
                            </div>

                            {/* Instructions */}
                            <div className="bg-light p-3 rounded-3 small text-muted mb-3 border">
                                <div className="d-flex align-items-center mb-1">
                                    <span className="badge bg-dark me-2">MẸO</span>
                                    <span className="fw-medium text-dark">Cách dùng cực nhanh:</span>
                                </div>
                                <ul className="mb-0 ps-3 mt-2">
                                    <li>Nhấn tổ hợp phím <strong>Ctrl + V</strong> ở bất kỳ đâu trên trang để dán ảnh từ bộ nhớ tạm.</li>
                                    <li>Hoặc Kéo trực tiếp một bức ảnh từ máy tính thả vào khung này.</li>
                                </ul>
                            </div>

                            <hr className="text-muted" />
                            
                            <form onSubmit={triggerSearchSubmit}>
                                <div className="mb-3">
                                    <label className="form-label small fw-semibold text-uppercase text-muted">Thu hẹp bằng văn bản (Tùy chọn)</label>
                                    <input 
                                        type="text" 
                                        className="form-control rounded-pill" 
                                        placeholder="ví dụ: màu đen, size M..." 
                                        value={textQuery}
                                        onChange={(e) => setTextQuery(e.target.value)}
                                    />
                                </div>
                                <button 
                                    type="submit" 
                                    className="btn btn-danger w-100 fw-bold py-2 rounded-pill shadow-sm"
                                    disabled={!selectedFile || loading}
                                >
                                    {loading ? "Đang quét ảnh..." : "Tìm kiếm ngay"}
                                </button>
                            </form>
                        </div>
                    </div>
                </div>

                <div className="col-lg-8">
                    {loading ? (
                        <div className="card shadow-sm border-0 text-center py-5 h-100 d-flex align-items-center justify-content-center">
                            <LoadingState text="AI đang phân tích từng pixel & trích xuất văn bản trong ảnh của bạn..." />
                        </div>
                    ) : error ? (
                        <div className="alert alert-danger">{error}</div>
                    ) : products.length > 0 ? (
                        <div>
                            <div className="d-flex justify-content-between align-items-center mb-3">
                                <h5 className="m-0 fw-bold">Kết quả phù hợp nhất</h5>
                                <small className="text-muted">Sắp xếp theo độ liên quan AI</small>
                            </div>
                            <div className="row g-3">
                                {products.map((prod, index) => (
                                    <ProductCard 
                                        key={`${prod.id}-${index}`} 
                                        product={prod} 
                                        onAdd={onAddToCart} 
                                    />
                                ))}
                            </div>
                        </div>
                    ) : (
                        <div className="card shadow-sm border-0 h-100 d-flex align-items-center justify-content-center bg-light text-center p-5 text-muted">
                            <div className="opacity-50 mb-3">
                                <svg width="64" height="64" fill="currentColor" viewBox="0 0 16 16">
                                  <path d="M10.5 8.5a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0z"/>
                                  <path d="M2 4a2 2 0 0 0-2 2v6a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V6a2 2 0 0 0-2-2h-1.172a2 2 0 0 1-1.414-.586l-.828-.828A2 2 0 0 0 9.172 2H6.828a2 2 0 0 0-1.414.586l-.828.828A2 2 0 0 1 3.172 4H2zm.5 2a.5.5 0 1 1 0-1 .5.5 0 0 1 0 1zm9 2.5a3.5 3.5 0 1 1-7 0 3.5 3.5 0 0 1 7 0z"/>
                                </svg>
                            </div>
                            <h4>Sẵn sàng tìm kiếm trực quan?</h4>
                            <p className="max-width-400 mx-auto text-muted small">
                                Tải lên hình ảnh sản phẩm bạn mong muốn, hệ thống trí tuệ nhân tạo sẽ ngay lập tức scan và tìm những sản phẩm tương tự nhất từ kho lưu trữ.
                            </p>
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
}

export default ImageSearchPage;
