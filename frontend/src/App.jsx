import { useState, useRef, useEffect } from 'react';
import './index.css';

const API_BASE_URL = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000').replace(/\/+$/, '');

function createId() {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID();
  }
  return `id-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

// A styled Chat Interface
export default function App() {
  const [sessionId] = useState(() => createId());
  const [messages, setMessages] = useState([
    {
      id: 'welcome',
      role: 'ai',
      text: 'Hello! I am your AI Customer Assistant. How can I help you regarding our return policies or your specific orders?'
    }
  ]);
  const [input, setInput] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const [apiStatus, setApiStatus] = useState('checking'); // 'checking' | 'online' | 'offline'
  const messagesEndRef = useRef(null);

  // Check backend connectivity on mount
  useEffect(() => {
    let active = true;
    const checkHealth = async () => {
      try {
        const res = await fetch(`${API_BASE_URL}/health`);
        if (active) setApiStatus(res.ok ? 'online' : 'offline');
      } catch {
        if (active) setApiStatus('offline');
      }
    };
    void checkHealth();
    return () => {
      active = false;
    };
  }, []);

  // Auto-scroll to bottom of chat
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isTyping]);

  const sendMessage = async () => {
    const userMessage = input.trim();
    if (!userMessage || isTyping) return;

    setMessages(prev => [...prev, { id: createId(), role: 'human', text: userMessage }]);
    setInput('');
    setIsTyping(true);

    try {
      const response = await fetch(`${API_BASE_URL}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          session_id: sessionId,
          message: userMessage
        })
      });

      if (!response.ok) {
        let errorDetail = `Server error (${response.status})`;
        try {
          const errData = await response.json();
          if (errData?.detail) {
            errorDetail = typeof errData.detail === 'string' ? errData.detail : JSON.stringify(errData.detail);
          }
        } catch {
          // Ignore non-JSON error body
        }
        setApiStatus('online');
        setMessages(prev => [...prev, { id: createId(), role: 'ai', text: `Sorry, the assistant returned an error: ${errorDetail}` }]);
        return;
      }

      const data = await response.json();
      setApiStatus('online');
      setMessages(prev => [...prev, { id: createId(), role: 'ai', text: data.response }]);
    } catch (error) {
      console.error('Chat request failed:', error);
      setApiStatus('offline');
      setMessages(prev => [
        ...prev,
        {
          id: createId(),
          role: 'ai',
          text: `Sorry, I'm having trouble connecting to the backend at ${API_BASE_URL}. Make sure the FastAPI server is running!`
        }
      ]);
    } finally {
      setIsTyping(false);
    }
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    void sendMessage();
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      if (e.nativeEvent.isComposing || e.keyCode === 229) {
        return;
      }
      e.currentTarget.form?.requestSubmit();
    }
  };

  return (
    <main style={styles.container}>
      <header style={styles.header}>
        <div style={styles.headerTop}>
          <div style={styles.headerTitle}>
            <div
              style={{
                ...styles.statusDot,
                backgroundColor:
                  apiStatus === 'online'
                    ? 'var(--success)'
                    : apiStatus === 'offline'
                    ? 'var(--error)'
                    : '#f59e0b',
                boxShadow:
                  apiStatus === 'online'
                    ? '0 0 8px var(--success)'
                    : apiStatus === 'offline'
                    ? '0 0 8px var(--error)'
                    : '0 0 8px #f59e0b'
              }}
              aria-hidden="true"
            ></div>
            <h1 style={styles.title}>InstaHelp AI</h1>
          </div>
          <span
            style={{
              ...styles.statusBadge,
              color:
                apiStatus === 'online'
                  ? 'var(--success)'
                  : apiStatus === 'offline'
                  ? 'var(--error)'
                  : 'var(--text-secondary)'
            }}
            role="status"
            aria-live="polite"
          >
            {apiStatus === 'online'
              ? 'Backend Online'
              : apiStatus === 'offline'
              ? 'Backend Offline'
              : 'Connecting...'}
          </span>
        </div>
        <p style={styles.subtitle}>Order Lookup • RAG Policies • Ticket Management</p>
      </header>

      <div
        style={styles.chatArea}
        role="log"
        aria-live="polite"
        aria-label="Conversation transcript"
      >
        {messages.map((msg) => (
          <div key={msg.id} style={msg.role === 'ai' ? styles.messageWrapperAI : styles.messageWrapperHuman}>
            {msg.role === 'ai' && <div style={styles.avatarAI} aria-hidden="true">AI</div>}
            <div style={msg.role === 'ai' ? styles.bubbleAI : styles.bubbleHuman}>
              {msg.text}
            </div>
          </div>
        ))}
        {isTyping && (
          <div style={styles.messageWrapperAI} role="status" aria-label="Assistant is typing">
            <div style={styles.avatarAI} aria-hidden="true">AI</div>
            <div style={{ ...styles.bubbleAI, ...styles.typingIndicator }}>
              <span className="dot" style={{ animationDelay: '0s' }}></span>
              <span className="dot" style={{ animationDelay: '0.2s' }}></span>
              <span className="dot" style={{ animationDelay: '0.4s' }}></span>
            </div>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      <form style={styles.inputArea} onSubmit={handleSubmit}>
        <label htmlFor="chat-input" className="visually-hidden">
          Message
        </label>
        <textarea
          id="chat-input"
          className="chat-input"
          style={styles.input}
          placeholder="Ask about our policies or check your order (e.g. ORD123)..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          rows="1"
        />
        <button
          type="submit"
          className="send-button"
          style={styles.sendButton}
          aria-label="Send message"
          disabled={isTyping || !input.trim()}
        >
          <svg
            aria-hidden="true"
            width="20"
            height="20"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <line x1="22" y1="2" x2="11" y2="13"></line>
            <polygon points="22 2 15 22 11 13 2 9 22 2"></polygon>
          </svg>
        </button>
      </form>
    </main>
  );
}

// Inline styles designed for a dark aesthetic
const styles = {
  container: {
    width: '100%',
    maxWidth: '900px',
    height: '85vh',
    backgroundColor: 'var(--bg-secondary)',
    borderRadius: '24px',
    boxShadow: '0 20px 40px rgba(0,0,0,0.4), inset 0 1px 1px rgba(255,255,255,0.05)',
    border: '1px solid var(--border-light)',
    display: 'flex',
    flexDirection: 'column',
    overflow: 'hidden',
    animation: 'pulse-glow 4s infinite, slideUp 0.6s ease-out'
  },
  header: {
    padding: '1.5rem 2rem',
    borderBottom: '1px solid var(--border-light)',
    backgroundColor: 'var(--bg-tertiary)',
  },
  headerTop: {
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'space-between',
    gap: '12px',
    marginBottom: '4px'
  },
  headerTitle: {
    display: 'flex',
    alignItems: 'center',
    gap: '12px'
  },
  statusBadge: {
    fontSize: '0.78rem',
    fontWeight: 600,
    letterSpacing: '0.02em'
  },
  title: {
    fontSize: '1.5rem',
    fontWeight: 700,
    lineHeight: 1.25
  },
  statusDot: {
    width: '10px',
    height: '10px',
    borderRadius: '50%',
    flexShrink: 0,
    backgroundColor: 'var(--success)',
    boxShadow: '0 0 8px var(--success)'
  },
  subtitle: {
    color: 'var(--text-secondary)',
    fontSize: '0.85rem',
    opacity: 0.8
  },
  chatArea: {
    flex: 1,
    overflowY: 'auto',
    padding: '2rem',
    display: 'flex',
    flexDirection: 'column',
    gap: '1.5rem',
  },
  messageWrapperAI: {
    display: 'flex',
    gap: '1rem',
    alignItems: 'flex-end',
    animation: 'slideUp 0.3s ease-out'
  },
  messageWrapperHuman: {
    display: 'flex',
    justifyContent: 'flex-end',
    gap: '1rem',
    alignItems: 'flex-end',
    animation: 'slideUp 0.3s ease-out'
  },
  avatarAI: {
    width: '36px',
    height: '36px',
    flexShrink: 0,
    borderRadius: '12px',
    color: '#ffffff',
    background: 'linear-gradient(135deg, var(--accent-primary), var(--accent-secondary))',
    display: 'flex',
    justifyContent: 'center',
    alignItems: 'center',
    fontSize: '0.8rem',
    fontWeight: 'bold',
    boxShadow: '0 4px 10px rgba(99, 102, 241, 0.4)'
  },
  bubbleAI: {
    maxWidth: '75%',
    backgroundColor: 'var(--bg-tertiary)',
    padding: '1rem 1.2rem',
    borderRadius: '16px 16px 16px 4px',
    border: '1px solid rgba(255,255,255,0.05)',
    color: 'var(--text-primary)',
    lineHeight: '1.5',
    fontSize: '0.95rem',
    whiteSpace: 'pre-wrap',
    overflowWrap: 'anywhere'
  },
  bubbleHuman: {
    maxWidth: '75%',
    background: 'linear-gradient(135deg, var(--accent-primary), var(--accent-secondary))',
    padding: '1rem 1.2rem',
    borderRadius: '16px 16px 4px 16px',
    color: '#ffffff',
    lineHeight: '1.5',
    fontSize: '0.95rem',
    whiteSpace: 'pre-wrap',
    overflowWrap: 'anywhere',
    boxShadow: '0 8px 20px var(--accent-glow)'
  },
  typingIndicator: {
    display: 'flex',
    gap: '4px',
    alignItems: 'center',
    padding: '1rem'
  },
  inputArea: {
    padding: '1.5rem 2rem',
    borderTop: '1px solid var(--border-light)',
    backgroundColor: 'var(--bg-tertiary)',
    display: 'flex',
    gap: '1rem',
    alignItems: 'flex-end'
  },
  input: {
    flex: 1,
    backgroundColor: 'var(--bg-primary)',
    border: '1px solid var(--border-light)',
    borderRadius: '16px',
    padding: '1.2rem 1.5rem',
    color: 'var(--text-primary)',
    fontSize: '0.95rem',
    lineHeight: '1.5',
    maxHeight: '160px',
    outline: 'none',
    resize: 'none',
    transition: 'border-color 0.3s ease, box-shadow 0.3s ease',
  },
  sendButton: {
    width: '54px',
    height: '54px',
    flexShrink: 0,
    borderRadius: '16px',
    border: 'none',
    background: 'linear-gradient(135deg, var(--accent-primary), var(--accent-secondary))',
    color: 'white',
    display: 'flex',
    justifyContent: 'center',
    alignItems: 'center',
    cursor: 'pointer',
    transition: 'transform 0.2s ease, box-shadow 0.2s ease',
  }
};
