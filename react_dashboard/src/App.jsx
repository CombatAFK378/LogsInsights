import React, { useEffect, useState } from "react";
import axios from "axios";

const BACKEND_URL = "http://localhost:5000";

function App() {
  const [logs, setLogs] = useState([]);
  const [messages, setMessages] = useState([]);
  const [userInput, setUserInput] = useState("");
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(false);
  const [stats, setStats] = useState({ chromadb_count: 0, logs_added: 0 });

  const fetchLogs = async () => {
    try {
      const res = await axios.get(`${BACKEND_URL}/logs?limit=100`);
      const results = res.data?.data?.result || [];

      if (results.length > 0) {
        const newLogs = results.flatMap((r) =>
          r.values.map((v) => ({
            timestamp: new Date(parseInt(v[0]) / 1000000).toLocaleString(),
            message: v[1],
            level: getLogLevel(v[1]),
            job: r.stream?.job || "unknown",
          }))
        );
        newLogs.sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp));
        setLogs(newLogs);
      } else {
        setLogs([]);
      }
      setError(null);
    } catch (err) {
      setError("Error fetching logs: " + err.message);
      console.error(err);
    }
  };

  const fetchStats = async () => {
    try {
      const res = await axios.get(`${BACKEND_URL}/health`);
      setStats({
        chromadb_count: res.data.chromadb_count || 0,
        logs_added: res.data.logs_added || 0,
        logs_processed: res.data.logs_processed || 0,
      });
    } catch (err) {
      console.error("Error fetching stats:", err);
    }
  };

  const getLogLevel = (message) => {
    const upper = message.toUpperCase();
    if (upper.includes("ERROR") || upper.includes("[ERROR]")) return "error";
    if (upper.includes("WARNING") || upper.includes("[WARNING]")) return "warning";
    if (upper.includes("INFO") || upper.includes("[INFO]")) return "info";
    return "default";
  };

  const sendChat = async () => {
    if (!userInput.trim()) return;

    const query = userInput.trim();
    setUserInput("");
    setMessages((prev) => [...prev, { sender: "user", text: query }]);

    try {
      setLoading(true);
      const res = await axios.post(`${BACKEND_URL}/chat`, { message: query });

      const aiResponse = res.data?.answer || "No AI response.";
      const logsFound = res.data?.logs_found || 0;
      const totalInDb = res.data?.total_in_db || 0;

      setMessages((prev) => [
        ...prev,
        {
          sender: "ai",
          text: aiResponse,
          meta: `📊 Found ${logsFound} relevant logs out of ${totalInDb} total in ChromaDB`,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { sender: "ai", text: "❌ Error: " + err.message },
      ]);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchLogs();
    fetchStats();

    const logsInterval = setInterval(fetchLogs, 15000);
    const statsInterval = setInterval(fetchStats, 5000);

    return () => {
      clearInterval(logsInterval);
      clearInterval(statsInterval);
    };
  }, []);

  return (
    <div className="app-container">
      {/* Header Stats Bar */}
      <div className="stats-bar">
        <div className="stat-card">
          <div className="stat-icon">📊</div>
          <div className="stat-info">
            <div className="stat-label">ChromaDB</div>
            <div className="stat-value">{stats.chromadb_count}</div>
          </div>
        </div>
        
        <div className="stat-card">
          <div className="stat-icon">✅</div>
          <div className="stat-info">
            <div className="stat-label">Added</div>
            <div className="stat-value">{stats.logs_added}</div>
          </div>
        </div>
        
        <div className="stat-card">
          <div className="stat-icon">📝</div>
          <div className="stat-info">
            <div className="stat-label">Displayed</div>
            <div className="stat-value">{logs.length}</div>
          </div>
        </div>
        
        <div className="stat-card">
          <div className="stat-icon">⏱️</div>
          <div className="stat-info">
            <div className="stat-label">Polling</div>
            <div className="stat-value">15s</div>
          </div>
        </div>
        
        <button className="refresh-btn" onClick={() => { fetchLogs(); fetchStats(); }}>
          🔄 Refresh Now
        </button>
      </div>

      <div className="main-content">
        {/* LEFT: Logs Panel */}
        <div className="panel logs-panel">
          <div className="panel-header">
            <h2 className="panel-title">📜 Real-Time Logs</h2>
          </div>

          {error && <div className="error-banner">{error}</div>}

          <div className="log-container">
            {logs.length > 0 ? (
              logs.map((log, index) => (
                <div key={index} className={`log-entry log-${log.level}`}>
                  <span className="log-timestamp">{log.timestamp}</span>
                  <span className="log-source">[{log.job}]</span>
                  <span className={`log-badge badge-${log.level}`}>
                    [{log.level.toUpperCase()}]
                  </span>
                  <span className="log-text">{log.message}</span>
                </div>
              ))
            ) : (
              <div className="empty-state">⏳ Waiting for logs...</div>
            )}
          </div>
        </div>

        {/* RIGHT: Chat Panel */}
        <div className="panel chat-panel">
          <div className="panel-header">
            <h2 className="panel-title">🤖 AI Observability Assistant</h2>
          </div>

          <div className="chat-container">
            {messages.length === 0 && (
              <div className="chat-empty">
                <div className="welcome-icon">👋</div>
                <p className="welcome-text">Hi! Ask me about your system logs and performance.</p>
                <p className="welcome-hint">Try: "Show me all errors" or "What's causing high CPU?"</p>
              </div>
            )}

            {messages.map((m, i) => (
              <div key={i} className={`message-wrapper ${m.sender}`}>
                <div className={`message message-${m.sender}`}>
                  <div className="message-sender">{m.sender === "user" ? "You" : "🤖 AI"}</div>
                  <div className="message-content">{m.text}</div>
                  {m.meta && <div className="message-meta">{m.meta}</div>}
                </div>
              </div>
            ))}

            {loading && (
              <div className="message-wrapper ai">
                <div className="message message-ai loading">
                  <div className="loading-dots">
                    <span></span>
                    <span></span>
                    <span></span>
                  </div>
                  <span className="loading-text">Analyzing logs with AI...</span>
                </div>
              </div>
            )}
          </div>

          <div className="input-wrapper">
            <input
              className="chat-input"
              placeholder="Ask about system performance, errors, or patterns..."
              value={userInput}
              onChange={(e) => setUserInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && sendChat()}
              disabled={loading}
            />
            <button
              className="send-btn"
              onClick={sendChat}
              disabled={loading || !userInput.trim()}
            >
              {loading ? "⏳" : "📤"}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
