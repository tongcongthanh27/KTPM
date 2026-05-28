import { useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { sendChatMessage } from "../api/chat";

const renderMessageText = (text) => {
    if (!text) return null;

    const regex = /\[PRODUCT:([^\]]+)\]/g;
    const parts = [];
    let lastIndex = 0;
    let match;

    while ((match = regex.exec(text)) !== null) {
        if (match.index > lastIndex) {
            parts.push({
                type: 'text',
                content: text.substring(lastIndex, match.index)
            });
        }

        const rawData = match[1];
        const [id, name, price, imageUrl] = rawData.split('|').map(s => s ? s.trim() : '');
        parts.push({
            type: 'product',
            data: { id, name, price, imageUrl }
        });

        lastIndex = regex.lastIndex;
    }

    if (lastIndex < text.length) {
        parts.push({
            type: 'text',
            content: text.substring(lastIndex)
        });
    }

    if (parts.length === 0) {
        return <span style={{ whiteSpace: 'pre-line' }}>{text}</span>;
    }

    return parts.map((part, i) => {
        if (part.type === 'text') {
            return <span key={i} style={{ whiteSpace: 'pre-line' }}>{part.content}</span>;
        } else {
            const { id, name, price, imageUrl } = part.data;
            if (!id && !name) return null; // Guard

            const formattedPrice = price && !isNaN(Number(price))
                ? new Intl.NumberFormat("vi-VN", { style: "currency", currency: "VND" }).format(Number(price))
                : "Liên hệ";
            
            const finalImg = imageUrl && imageUrl.startsWith('http')
                ? imageUrl
                : "https://via.placeholder.com/150?text=No+Image";
            
            return (
                <div key={i} className="chat-product-card card my-2 border shadow-sm d-flex flex-row align-items-center gap-2 p-2 bg-white" style={{ maxWidth: '100%', cursor: 'default', minWidth: '240px' }}>
                    <img 
                        src={finalImg} 
                        alt={name} 
                        style={{ width: '60px', height: '60px', objectFit: 'cover', borderRadius: '4px', border: '1px solid #eee' }}
                        onError={(e) => { e.target.src = "https://via.placeholder.com/150?text=No+Image"; }}
                    />
                    <div className="flex-grow-1 min-width-0 text-start" style={{ lineHeight: 1.3 }}>
                        <div className="fw-bold text-truncate" style={{ fontSize: '0.85rem', color: '#333' }} title={name}>
                            {name || 'Sản phẩm'}
                        </div>
                        <div className="text-danger fw-bold" style={{ fontSize: '0.8rem', marginTop: '2px' }}>
                            {formattedPrice}
                        </div>
                        {id && (
                            <Link 
                                to={`/products/${id}`} 
                                className="btn btn-sm btn-danger py-0 px-3 mt-1" 
                                style={{ fontSize: '0.7rem', borderRadius: '12px', display: 'inline-block' }}
                            >
                                Chi tiết
                            </Link>
                        )}
                    </div>
                </div>
            );
        }
    });
};

function ChatWidget({ currentUser }) {
    const [isOpen, setIsOpen] = useState(false);
    const [input, setInput] = useState("");
    const [isSending, setIsSending] = useState(false);
    const [messages, setMessages] = useState([
        {
            id: "welcome",
            role: "assistant",
            text: "Xin chao. Minh la tro ly mua sam. Ban muon tim san pham nao?",
        },
    ]);
    const viewportRef = useRef(null);

    const userId = useMemo(() => String(currentUser?.id || "guest"), [currentUser?.id]);

    const scrollToBottom = () => {
        if (viewportRef.current) {
            viewportRef.current.scrollTop = viewportRef.current.scrollHeight;
        }
    };

    const pushMessage = (role, text) => {
        setMessages((prev) => [
            ...prev,
            {
                id: `${role}-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
                role,
                text,
            },
        ]);
        window.setTimeout(scrollToBottom, 0);
    };

    const submitMessage = async () => {
        const query = input.trim();
        if (!query || isSending) {
            return;
        }

        pushMessage("user", query);
        setInput("");

        try {
            setIsSending(true);
            const data = await sendChatMessage({ user_id: userId, query, debug: true });
            const answer = String(data?.response || data?.detail || "Xin loi, hien tai toi chua tra loi duoc.").trim();
            pushMessage("assistant", answer);
        } catch (error) {
            const detail =
                error?.response?.data?.detail ||
                error?.message ||
                "Khong the ket noi chatbot luc nay. Vui long thu lai.";
            pushMessage("assistant", String(detail));
        } finally {
            setIsSending(false);
        }
    };

    return (
        <>
            <button
                type="button"
                className="chat-fab btn"
                onClick={() => setIsOpen((prev) => !prev)}
                aria-label={isOpen ? "Close chat" : "Open chat"}
                title={isOpen ? "Close chat" : "Open chat"}
            >
                {isOpen ? "-" : "..."}
            </button>

            <section className={`chat-panel card border-0 shadow-lg ${isOpen ? "open" : ""}`} aria-hidden={!isOpen}>
                <header className="chat-panel-head d-flex align-items-center justify-content-between">
                    <div>
                        <strong>Assistant</strong>
                        <div className="small text-muted">E-com chat API</div>
                    </div>
                    <button type="button" className="btn btn-sm btn-outline-secondary" onClick={() => setIsOpen(false)}>
                        Close
                    </button>
                </header>

                <div className="chat-panel-body" ref={viewportRef}>
                    {messages.map((msg) => (
                        <div key={msg.id} className={`chat-bubble ${msg.role === "user" ? "chat-bubble-user" : "chat-bubble-assistant"}`}>
                            {renderMessageText(msg.text)}
                        </div>
                    ))}
                    {isSending ? <div className="chat-bubble chat-bubble-assistant">Dang tra loi...</div> : null}
                </div>

                <footer className="chat-panel-foot d-flex gap-2">
                    <input
                        type="text"
                        className="form-control"
                        placeholder="Nhap cau hoi cua ban..."
                        value={input}
                        onChange={(event) => setInput(event.target.value)}
                        onKeyDown={(event) => {
                            if (event.key === "Enter") {
                                event.preventDefault();
                                submitMessage();
                            }
                        }}
                        disabled={isSending}
                    />
                    <button type="button" className="btn btn-danger" onClick={submitMessage} disabled={isSending || !input.trim()}>
                        Send
                    </button>
                </footer>
            </section>
        </>
    );
}

export default ChatWidget;
