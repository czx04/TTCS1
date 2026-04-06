import { useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import DocumentBadge from '../components/DocumentBadge';
import { useAppState } from '../state';

export default function DocumentsPage() {
  const fileInputRef = useRef(null);
  const navigate = useNavigate();
  const { documents, addUploadedFiles, selectedDocIds, toggleSelectDoc } = useAppState();

  const openFileDialog = () => fileInputRef.current?.click();

  const onFilesChosen = (event) => {
    const files = Array.from(event.target.files || []);
    if (!files.length) return;
    addUploadedFiles(files);
    event.target.value = '';
  };

  return (
    <div className="page-grid">
      <section className="panel">
        <h3>Upload tài liệu</h3>
        <p>Kéo thả hoặc chọn file PDF/DOCX/TXT để đưa vào kho tài liệu.</p>
        <input
          ref={fileInputRef}
          hidden
          type="file"
          multiple
          accept=".pdf,.doc,.docx,.txt"
          onChange={onFilesChosen}
        />
        <button className="primary-btn" onClick={openFileDialog}>
          Chọn file
        </button>
      </section>

      <section className="panel">
        <div className="panel-head">
          <h3>Quản lý tài liệu</h3>
          <button className="secondary-btn" onClick={() => navigate('/compare')}>
            Sang màn Compare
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
                  <p>
                    {doc.size} • {doc.uploadedAt}
                  </p>
                </div>
                <span className="status-pill">{doc.status}</span>
              </article>
            );
          })}
        </div>
        <p className="muted">Đã chọn: {selectedDocIds.length}/2 tài liệu để so sánh</p>
      </section>
    </div>
  );
}
