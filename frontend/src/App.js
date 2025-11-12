import React, { useState, useRef, useEffect } from 'react';
import axios from 'axios';
import ReactMarkdown from 'react-markdown';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { vscDarkPlus } from 'react-syntax-highlighter/dist/esm/styles/prism';
import DocumentsModal from './DocumentsModal';
import './App.css';

const API_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

function App() {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [conversationId, setConversationId] = useState(null);
  const [useRag, setUseRag] = useState(true);
  const [stats, setStats] = useState(null);
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [settingsOpen, setSettingsOpen] = useState(false);
  const [documentsOpen, setDocumentsOpen] = useState(false);
  const [chatHistory, setChatHistory] = useState([]);
  const [documents, setDocuments] = useState([]);
  const [settings, setSettings] = useState({
    llmModel: 'gpt-4o-mini',
    embeddingModel: 'text-embedding-3-small',
    temperature: 0.7,
    maxTokens: 1000,
  });
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    fetchStats();
    loadChatHistory();
    fetchDocuments();
  }, []);

  useEffect(() => {
    saveChatHistory();
  }, [chatHistory]);

  const fetchStats = async () => {
    try {
      const response = await axios.get(`${API_URL}/stats`);
      setStats(response.data);
    } catch (error) {
      console.error('Error fetching stats:', error);
    }
  };

  const fetchDocuments = async () => {
    try {
      const response = await axios.get(`${API_URL}/documents`);
      setDocuments(response.data.documents || []);
    } catch (error) {
      console.error('Error fetching documents:', error);
    }
  };

  const handleDocumentsUpdate = () => {
    fetchDocuments();
    fetchStats();
  };

  const loadChatHistory = () => {
    const saved = localStorage.getItem('chatHistory');
    if (saved) {
      try {
        setChatHistory(JSON.parse(saved));
      } catch (e) {
        console.error('Error loading chat history:', e);
      }
    }
  };

  const saveChatHistory = () => {
    localStorage.setItem('chatHistory', JSON.stringify(chatHistory));
  };

  const saveCurrentChat = () => {
    if (messages.length > 0 && conversationId) {
      const title = messages[0].content.substring(0, 50) + (messages[0].content.length > 50 ? '...' : '');
      const existingIndex = chatHistory.findIndex(chat => chat.id === conversationId);

      const chatData = {
        id: conversationId,
        title,
        messages,
        timestamp: new Date().toISOString(),
        useRag,
      };

      if (existingIndex >= 0) {
        const updated = [...chatHistory];
        updated[existingIndex] = chatData;
        setChatHistory(updated);
      } else {
        setChatHistory([chatData, ...chatHistory]);
      }
    }
  };

  const loadChat = (chat) => {
    saveCurrentChat();
    setMessages(chat.messages);
    setConversationId(chat.id);
    setUseRag(chat.useRag);
  };

  const deleteChat = (chatId, e) => {
    e.stopPropagation();
    setChatHistory(chatHistory.filter(chat => chat.id !== chatId));
    if (conversationId === chatId) {
      newChat();
    }
  };

  const newChat = () => {
    saveCurrentChat();
    setMessages([]);
    setConversationId(null);
  };

  const sendMessage = async (e) => {
    e.preventDefault();
    if (!input.trim()) return;

    const userMessage = { role: 'user', content: input };
    setMessages((prev) => [...prev, userMessage]);
    setInput('');
    setLoading(true);

    try {
      const response = await axios.post(`${API_URL}/chat`, {
        message: input,
        conversation_id: conversationId,
        use_rag: useRag,
        settings: settings,
      });

      const assistantMessage = {
        role: 'assistant',
        content: response.data.response,
        sources: response.data.sources || [],
      };

      setMessages((prev) => [...prev, assistantMessage]);
      setConversationId(response.data.conversation_id);
    } catch (error) {
      console.error('Error sending message:', error);
      const errorMessage = {
        role: 'assistant',
        content: 'Sorry, there was an error processing your request. Please try again.',
        error: true,
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setLoading(false);
    }
  };

  const exportChat = () => {
    const chatData = {
      conversationId,
      messages,
      timestamp: new Date().toISOString(),
      settings,
    };
    const blob = new Blob([JSON.stringify(chatData, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `chat-${conversationId || 'export'}.json`;
    a.click();
  };

  return (
    <div className="App">
      <div className={`sidebar ${sidebarOpen ? 'open' : 'closed'}`}>
        <div className="sidebar-header">
          <h2>Chat History</h2>
          <button onClick={newChat} className="new-chat-btn" title="New Chat">
            ➕
          </button>
        </div>
        <div className="chat-list">
          {chatHistory.map((chat) => (
            <div
              key={chat.id}
              className={`chat-item ${conversationId === chat.id ? 'active' : ''}`}
              onClick={() => loadChat(chat)}
            >
              <div className="chat-item-content">
                <div className="chat-title">{chat.title}</div>
                <div className="chat-timestamp">
                  {new Date(chat.timestamp).toLocaleDateString()}
                </div>
              </div>
              <button
                className="delete-chat-btn"
                onClick={(e) => deleteChat(chat.id, e)}
                title="Delete"
              >
                🗑️
              </button>
            </div>
          ))}
          {chatHistory.length === 0 && (
            <div className="no-chats">No chat history yet</div>
          )}
        </div>
      </div>

      <div className="main-content">
        <header className="App-header">
          <div className="header-left">
            <button
              className="sidebar-toggle"
              onClick={() => setSidebarOpen(!sidebarOpen)}
              title="Toggle Sidebar"
            >
              {sidebarOpen ? '◀' : '▶'}
            </button>
            <h1>AI Chatbot with RAG</h1>
          </div>
          <div className="header-controls">
            <label className="rag-toggle">
              <input
                type="checkbox"
                checked={useRag}
                onChange={(e) => setUseRag(e.target.checked)}
              />
              Use RAG
            </label>
            {stats && (
              <div className="stats">
                📚 {stats.points_count || 0} docs
              </div>
            )}
            <button onClick={() => setDocumentsOpen(true)} className="documents-btn" title="Documents">
              📁 Documents
            </button>
            <button onClick={() => setSettingsOpen(true)} className="settings-btn" title="Settings">
              ⚙️ Settings
            </button>
            {messages.length > 0 && (
              <button onClick={exportChat} className="export-btn" title="Export Chat">
                💾 Export
              </button>
            )}
          </div>
        </header>

        <div className="chat-container">
          <div className="messages">
            {messages.length === 0 && (
              <div className="welcome-message">
                <h2>Welcome to AI Chatbot!</h2>
                <p>
                  {useRag
                    ? 'Ask me anything about your documents in the knowledge base.'
                    : 'Chat with me about anything!'}
                </p>
                <div className="features">
                  <div className="feature">
                    <h3>🎯 RAG-Powered</h3>
                    <p>Retrieval-Augmented Generation for accurate responses</p>
                  </div>
                  <div className="feature">
                    <h3>📄 Document Support</h3>
                    <p>PDF, DOCX, TXT, and MD files</p>
                  </div>
                  <div className="feature">
                    <h3>💬 Chat History</h3>
                    <p>Save and resume conversations</p>
                  </div>
                </div>
              </div>
            )}

            {messages.map((message, index) => (
              <div key={index} className={`message ${message.role}`}>
                <div className="message-content">
                  <div className="message-role">
                    {message.role === 'user' ? '👤 You' : '🤖 AI'}
                  </div>
                  <div className="message-text">
                    <ReactMarkdown
                      components={{
                        code({ node, inline, className, children, ...props }) {
                          const match = /language-(\w+)/.exec(className || '');
                          return !inline && match ? (
                            <SyntaxHighlighter
                              style={vscDarkPlus}
                              language={match[1]}
                              PreTag="div"
                              {...props}
                            >
                              {String(children).replace(/\n$/, '')}
                            </SyntaxHighlighter>
                          ) : (
                            <code className={className} {...props}>
                              {children}
                            </code>
                          );
                        },
                      }}
                    >
                      {message.content}
                    </ReactMarkdown>
                  </div>
                  {message.sources && message.sources.length > 0 && (
                    <div className="sources">
                      <details>
                        <summary>📚 Sources ({message.sources.length})</summary>
                        {message.sources.map((source, idx) => (
                          <div key={idx} className="source">
                            <div className="source-header">
                              <span className="source-name">
                                {source.metadata?.source || 'Unknown'}
                              </span>
                              <span className="source-score">
                                {(source.score * 100).toFixed(0)}%
                              </span>
                            </div>
                            <div className="source-content">{source.content}</div>
                          </div>
                        ))}
                      </details>
                    </div>
                  )}
                </div>
              </div>
            ))}

            {loading && (
              <div className="message assistant">
                <div className="message-content">
                  <div className="message-role">🤖 AI</div>
                  <div className="message-text loading">
                    <span className="dot"></span>
                    <span className="dot"></span>
                    <span className="dot"></span>
                  </div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          <form onSubmit={sendMessage} className="input-form">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Type your message..."
              disabled={loading}
              className="message-input"
            />
            <button type="submit" disabled={loading || !input.trim()} className="send-btn">
              📤
            </button>
          </form>
        </div>
      </div>

      <DocumentsModal
        isOpen={documentsOpen}
        onClose={() => setDocumentsOpen(false)}
        documents={documents}
        onUpdate={handleDocumentsUpdate}
      />

      {settingsOpen && (
        <div className="modal-overlay" onClick={() => setSettingsOpen(false)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2>⚙️ Settings</h2>
              <button onClick={() => setSettingsOpen(false)} className="close-btn">
                ✕
              </button>
            </div>
            <div className="modal-content">
              <div className="setting-group">
                <label>LLM Model</label>
                <select
                  value={settings.llmModel}
                  onChange={(e) =>
                    setSettings({ ...settings, llmModel: e.target.value })
                  }
                >
                  <optgroup label="OpenAI">
                    <option value="gpt-4o">GPT-4o</option>
                    <option value="gpt-4o-mini">GPT-4o Mini</option>
                    <option value="gpt-4-turbo">GPT-4 Turbo</option>
                    <option value="gpt-3.5-turbo">GPT-3.5 Turbo</option>
                  </optgroup>
                  <optgroup label="Local (Ollama)">
                    <option value="llama3.2:latest">Llama 3.2</option>
                    <option value="llama2:latest">Llama 2</option>
                    <option value="mistral:latest">Mistral</option>
                    <option value="codellama:latest">Code Llama</option>
                  </optgroup>
                </select>
              </div>

              <div className="setting-group">
                <label>Embedding Model</label>
                <select
                  value={settings.embeddingModel}
                  onChange={(e) =>
                    setSettings({ ...settings, embeddingModel: e.target.value })
                  }
                >
                  <optgroup label="OpenAI">
                    <option value="text-embedding-3-small">Text Embedding 3 Small</option>
                    <option value="text-embedding-3-large">Text Embedding 3 Large</option>
                    <option value="text-embedding-ada-002">Ada 002</option>
                  </optgroup>
                  <optgroup label="Local (Ollama)">
                    <option value="nomic-embed-text:latest">Nomic Embed Text</option>
                    <option value="mxbai-embed-large:latest">MxBai Embed Large</option>
                  </optgroup>
                </select>
              </div>

              <div className="setting-group">
                <label>Temperature: {settings.temperature}</label>
                <input
                  type="range"
                  min="0"
                  max="2"
                  step="0.1"
                  value={settings.temperature}
                  onChange={(e) =>
                    setSettings({ ...settings, temperature: parseFloat(e.target.value) })
                  }
                />
                <small>Higher values make output more random</small>
              </div>

              <div className="setting-group">
                <label>Max Tokens: {settings.maxTokens}</label>
                <input
                  type="range"
                  min="100"
                  max="4000"
                  step="100"
                  value={settings.maxTokens}
                  onChange={(e) =>
                    setSettings({ ...settings, maxTokens: parseInt(e.target.value) })
                  }
                />
                <small>Maximum length of the response</small>
              </div>
            </div>
            <div className="modal-footer">
              <button onClick={() => setSettingsOpen(false)} className="save-btn">
                Save Settings
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
