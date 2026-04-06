import { useMemo } from 'react';
import { useNavigate } from 'react-router-dom';
import DocumentBadge from '../components/DocumentBadge';
import { useAppState } from '../state';

export default function ComparePage() {
  const navigate = useNavigate();
  const { documents, selectedDocIds, selectedDocs, toggleSelectDoc, clearSelection } = useAppState();

  const canCompare = selectedDocIds.length === 2;
  const compareHint = useMemo(() => {
    if (selectedDocIds.length < 2) return 'Chọn đúng 2 tài liệu để bật nút Compare.';
    return `${selectedDocs[0].name} vs ${selectedDocs[1].name}`;
  }, [selectedDocIds.length, selectedDocs]);

  return (
    <div className="page-grid single-column">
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
            disabled={!canCompare}
            onClick={() => navigate('/results')}
          >
            Compare
          </button>
        </div>
      </section>
    </div>
  );
}
