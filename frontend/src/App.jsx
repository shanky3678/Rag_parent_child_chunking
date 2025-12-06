import { useEffect, useRef, useState } from "react";
import { fetchDocuments, fetchLogs, query, uploadPdf } from "./api";

export default function App() {
  const [documents, setDocuments] = useState([]);
  const [selectedDocs, setSelectedDocs] = useState([]);
  const [messages, setMessages] = useState([
    { role: "assistant", text: "Upload a PDF and ask away. I will search the small chunks but feed full parents to answer." },
  ]);
  const [question, setQuestion] = useState("");
  const [contexts, setContexts] = useState([]);
  const [tokenUsage, setTokenUsage] = useState(null);
  const [uploadStats, setUploadStats] = useState(null);
  const [uploading, setUploading] = useState(false);
  const [loading, setLoading] = useState(false);
  const [logs, setLogs] = useState([]);
  const fileInput = useRef(null);

  useEffect(() => {
    refreshDocuments();
    refreshLogs();
  }, []);

  const refreshDocuments = async () => {
    try {
      const docs = await fetchDocuments();
      setDocuments(docs);
    } catch (err) {
      console.error(err);
    }
  };

  const refreshLogs = async () => {
    try {
      const entries = await fetchLogs();
      setLogs(entries);
    } catch (err) {
      console.error(err);
    }
  };

  const handleUpload = async (event) => {
    const file = event.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      const res = await uploadPdf(file);
      setUploadStats({
        name: res.document.original_name,
        parents: res.parent_chunks,
        children: res.child_chunks,
        tokens: res.ingestion_tokens,
      });
      await refreshDocuments();
    } catch (err) {
      alert(err.message);
    } finally {
      setUploading(false);
      if (fileInput.current) fileInput.current.value = "";
    }
  };

  const handleAsk = async () => {
    if (!question.trim()) return;
    const userMessage = { role: "user", text: question };
    setMessages((prev) => [...prev, userMessage]);
    setLoading(true);
    try {
      const res = await query(question, selectedDocs.length ? selectedDocs : undefined);
      setMessages((prev) => [...prev, { role: "assistant", text: res.answer }]);
      setContexts(res.contexts);
      setTokenUsage(res.token_usage);
      refreshLogs();
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", text: `Something went wrong: ${err.message}` },
      ]);
    } finally {
      setQuestion("");
      setLoading(false);
    }
  };

  const toggleDocSelection = (id) => {
    setSelectedDocs((prev) =>
      prev.includes(id) ? prev.filter((d) => d !== id) : [...prev, id]
    );
  };

  return (
    <div className="page">
      <div className="hero">
        <div>
          <p className="pill">Parent Retrieval · Small-to-Big</p>
          <h1 className="title">Chunk small to search, answer big to reason</h1>
          <p style={{ maxWidth: 640, color: "#475569", marginTop: 4 }}>
            We index tiny child chunks for precise hits, then route answers from the richer parent
            passages to reduce hallucinations on sprawling PDFs.
          </p>
        </div>
      </div>

      <div className="layout">
        <div className="card">
          <h3>Upload PDFs</h3>
          <p style={{ color: "#475569" }}>
            PDFs are split into parent (~4k chars) and child (~800 chars) chunks by default. Search
            runs on children; responses use the richer parent passages.
          </p>
          <div className="upload">
            <input
              type="file"
              accept="application/pdf"
              id="pdf"
              onChange={handleUpload}
              ref={fileInput}
            />
            <label htmlFor="pdf">
              {uploading ? "Uploading…" : "Upload PDF"}
            </label>
            <div className="status">
              {uploading
                ? "Processing and chunking…"
                : uploadStats
                ? `Last upload "${uploadStats.name}": parents ${uploadStats.parents}, children ${uploadStats.children}, tokens indexed ${uploadStats.tokens}.`
                : "Supports multiple uploads; selection below scopes your questions."}
            </div>
          </div>

          <h3 style={{ marginTop: 16 }}>Documents</h3>
          <div className="doc-list">
            {documents.length === 0 && <div className="doc-item">No documents yet.</div>}
            {documents.map((doc) => (
              <label key={doc.id} className="doc-item">
                <input
                  type="checkbox"
                  checked={selectedDocs.includes(doc.id)}
                  onChange={() => toggleDocSelection(doc.id)}
                  style={{ marginRight: 8 }}
                />
                <strong>{doc.original_name}</strong> · {doc.page_count} pages
              </label>
            ))}
          </div>
        </div>

        <div className="card chat">
          <div className="mini-metrics">
            <div className="metric">
              <div className="metric-label">Total tokens (last 50)</div>
              <div className="metric-value">
                {logs.reduce((sum, l) => sum + l.total_tokens, 0)}
              </div>
            </div>
            <div className="metric">
              <div className="metric-label">Requests logged</div>
              <div className="metric-value">{logs.length}</div>
            </div>
            <div className="metric">
              <div className="metric-label">Last question</div>
              <div className="metric-value">
                {logs[0]?.question?.slice(0, 40) || "—"}
              </div>
            </div>
          </div>

          <div className="messages">
            {messages.map((msg, idx) => (
              <div key={idx} className={`bubble ${msg.role}`}>
                {msg.text}
              </div>
            ))}
          </div>

          <div className="input-bar">
            <input
              type="text"
              placeholder="Ask anything about your PDFs…"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && handleAsk()}
              disabled={loading}
            />
            <button onClick={handleAsk} disabled={loading}>
              {loading ? "Thinking…" : "Send"}
            </button>
          </div>

          {contexts.length > 0 && (
            <div className="contexts">
              <strong>Contexts sent to the model</strong>
              {contexts.map((ctx, idx) => (
                <div key={idx} className="context">
                  <div style={{ fontWeight: 600, marginBottom: 4 }}>
                    Doc #{ctx.document_id} · pages {ctx.page_range}
                  </div>
                  <div style={{ fontSize: 14, color: "#0f172a" }}>{ctx.content}</div>
                </div>
              ))}
              {tokenUsage && (
                <div className="context">
                  <div style={{ fontWeight: 600, marginBottom: 4 }}>Token usage</div>
                  <div style={{ fontSize: 14, color: "#0f172a" }}>
                    Prompt: {tokenUsage.prompt_tokens} · Completion: {tokenUsage.completion_tokens} · Total: {tokenUsage.total_tokens}
                  </div>
                </div>
              )}
              {logs.length > 0 && (
                <div className="context">
                  <div style={{ fontWeight: 600, marginBottom: 4 }}>Recent requests</div>
                  <div style={{ fontSize: 13, color: "#0f172a", display: "grid", gap: 6 }}>
                    {logs.slice(0, 5).map((log) => (
                      <div key={log.id}>
                        <div style={{ fontWeight: 600 }}>
                          {new Date(log.created_at).toLocaleTimeString()} · {log.total_tokens} tok
                        </div>
                        <div style={{ color: "#475569" }}>{log.question.slice(0, 120)}</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
