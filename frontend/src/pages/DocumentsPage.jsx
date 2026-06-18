import { useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import DocumentBadge from '../components/DocumentBadge';
import { useAppState } from '../state';

const API = "http://127.0.0.1:8000";

export default function DocumentsPage() {
  const fileInputRef = useRef(null);
  const navigate = useNavigate();
  const { documents, addUploadedFiles, selectedDocIds, toggleSelectDoc, setDocumentsFromServer } = useAppState();

  const openFileDialog = () => fileInputRef.current?.click();

  useEffect(() => {
    const fetchDocs = async () => {
      try {
        const token = localStorage.getItem("access_token");

        const res = await fetch(`${API}/documents`, {
          headers: {
            Authorization: `Bearer ${token}`
          }
        });

        const data = await res.json();

        if (Array.isArray(data)) {
          setDocumentsFromServer(data);
        }
      } catch (err) {
        console.error("Load documents error:", err);
      }
    };

    fetchDocs();
  }, []);

  // const onFilesChosen = (event) => {
  //   const files = Array.from(event.target.files || []);
  //   if (!files.length) return;
  //   addUploadedFiles(files);
  //   event.target.value = '';
  // };

  const onFilesChosen = async (event) => {
    const files = Array.from(event.target.files || []);
    if (!files.length) return;

    try {
      const token = localStorage.getItem("access_token");

      const formData = new FormData();
      files.forEach((file) => {
        formData.append("files", file);
      });

      const res = await fetch(`${API}/documents/upload`, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${token}`
        },
        body: formData
      });

      const data = await res.json();

      // 👉 backend trả về list document
      addUploadedFiles(data);

    } catch (err) {
      console.error("Upload error:", err);
    }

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
          <button className="secondary-btn" onClick={() => navigate('/compare')} disabled={selectedDocIds.length < 2}>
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
