import { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import DocumentBadge from '../components/DocumentBadge';
import { useAppState } from '../state';

const API = "http://localhost:8000";

export default function ComparePage() {
  const navigate = useNavigate();
  const {
    activeSessionId,
    comparisonSessions,
    deleteComparisonSession,
    documents,
    openComparisonSession,
    saveComparisonSession,
    selectedDocIds,
    selectedDocs,
    toggleSelectDoc,
    clearSelection,
  } = useAppState();
  const [loading, setLoading] = useState(false);

  const canCompare = selectedDocs.length === 2;
  const compareHint = useMemo(() => {
    if (selectedDocs.length < 2) return 'Chọn đúng 2 tài liệu để bật nút Compare.';
    return `${selectedDocs[0].name} vs ${selectedDocs[1].name}`;
  }, [selectedDocs]);

  const handleCompare = async () => {
    if (!canCompare) return;

    try {
      setLoading(true);

      const token = localStorage.getItem("access_token");

      const res = await fetch(`${API}/compare`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`
        },
        body: JSON.stringify({
          file_a_id: selectedDocs[0].id,
          file_b_id: selectedDocs[1].id
        })
      });

      const data = await res.json();

      if (!res.ok) {
        throw new Error(data.detail || "Compare failed");
      }

      saveComparisonSession(data, selectedDocs);

      navigate('/results');

    } catch (err) {
      console.error("Compare error:", err);
      alert("Lỗi khi so sánh tài liệu");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="compare-page-grid">
      <section className="panel">
        <div className="panel-head">
          <h3>Chọn 2 tài liệu để so sánh</h3>
          <button className="ghost-btn" onClick={clearSelection}>
            Bỏ chọn
          </button>
        </div>

        <div className="doc-list">
          {documents.map((doc) => {
            const selected = selectedDocIds.includes(doc.id);
            return (
              <article
                key={doc.id}
                className={`doc-item ${selected ? 'selected' : ''}`}
                onClick={() => toggleSelectDoc(doc.id)}
              >
                <DocumentBadge doc={doc} />
                <div>
                  <strong>{doc.name}</strong>
                  <p>{doc.size}</p>
                </div>
                <span className={`checkbox-like ${selected ? 'checked' : ''}`}>{selected ? '✓' : ''}</span>
              </article>
            );
          })}
        </div>

        <div className="compare-footer">
          <p>{compareHint}</p>
          <button
            className="primary-btn"
            disabled={!canCompare || loading}
            onClick={handleCompare}
          >
            {loading ? "Đang so sánh 2 văn bản..." : "Compare"}
          </button>
        </div>
      </section>

      <section className="panel history-panel">
        <div className="panel-head">
          <h3>Phiên đã so sánh</h3>
          <span className="muted">{comparisonSessions.length} phiên</span>
        </div>

        {comparisonSessions.length === 0 ? (
          <p className="empty-text">Chưa có phiên so sánh nào.</p>
        ) : (
          <div className="session-list">
            {comparisonSessions.map((session) => (
              <article
                key={session.id}
                className={`session-item ${activeSessionId === session.id ? 'active' : ''}`}
              >
                <button
                  className="session-open-btn"
                  onClick={() => {
                    openComparisonSession(session.id);
                    navigate('/results');
                  }}
                >
                  <strong>{session.title}</strong>
                  <span>{formatSessionTime(session.createdAt)}</span>
                  <small>{session.report?.results?.length || 0} khác biệt</small>
                </button>
                <button
                  className="session-delete-btn"
                  onClick={() => deleteComparisonSession(session.id)}
                  aria-label={`Xóa phiên ${session.title}`}
                >
                  Xóa
                </button>
              </article>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}

function formatSessionTime(value) {
  if (!value) return '';
  return new Intl.DateTimeFormat('vi-VN', {
    dateStyle: 'short',
    timeStyle: 'short',
  }).format(new Date(value));
}
