import { useEffect, useMemo, useRef, useState } from 'react';
import { Navigate } from 'react-router-dom';
import { useAppState } from '../state';
import { getDiffParts } from '../utils/diff';
import DiffText from '../components/DiffText';

export default function ResultsPage() {
  const {
    activeSessionId,
    comparisonSessions,
    deleteComparisonSession,
    openComparisonSession,
    report,
    selectedDocs,
  } = useAppState();
  const [activeIndex, setActiveIndex] = useState(0);
  const leftRefs = useRef([]);
  const rightRefs = useRef([]);

  const activeSession = useMemo(
    () => comparisonSessions.find((session) => session.id === activeSessionId),
    [activeSessionId, comparisonSessions]
  );

  const leftDocName = selectedDocs[0]?.name || activeSession?.docA?.name || report?.file_a;
  const rightDocName = selectedDocs[1]?.name || activeSession?.docB?.name || report?.file_b;

  const fullA = useMemo(() => buildViewerEntries(report, 'a'), [report]);
  const fullB = useMemo(() => buildViewerEntries(report, 'b'), [report]);

  const leftAnchorMap = useMemo(
    () => buildAnchorMap(report.results || [], 'a', fullA.entries.length),
    [report, fullA.entries.length]
  );
  const rightAnchorMap = useMemo(
    () => buildAnchorMap(report.results || [], 'b', fullB.entries.length),
    [report, fullB.entries.length]
  );

  const jumpToChange = (index) => {
    setActiveIndex(index);
  };

  useEffect(() => {
    const leftAnchor = leftAnchorMap[activeIndex];
    const rightAnchor = rightAnchorMap[activeIndex];

    if (Number.isInteger(leftAnchor) && leftRefs.current[leftAnchor]) {
      leftRefs.current[leftAnchor].scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
    if (Number.isInteger(rightAnchor) && rightRefs.current[rightAnchor]) {
      rightRefs.current[rightAnchor].scrollIntoView({ behavior: 'smooth', block: 'center' });
    }
  }, [activeIndex, leftAnchorMap, rightAnchorMap]);

  if (!report) {
    return <Navigate to="/compare" replace />;
  }

  return (
    <div className="result-layout">
      <section className="panel result-summary">
        <h3>Phần khác nhau ({report.results?.length || 0})</h3>
        <div className="metrics-row">
          <span>Tổng chunk: {report.total || 0}</span>
          <span>So sánh: {report.compared || 0}</span>
          <span>Giống nhau: {report.skipped_identical || 0}</span>
        </div>
        <div className="changes-list">
          {(report.results || []).map((item, index) => (
            <button
              key={`${item.article}-${index}`}
              className={`change-item ${activeIndex === index ? 'active' : ''}`}
              onClick={() => jumpToChange(index)}
            >
              <strong>Điều {item.article}</strong>
              <p>
                {item.change_type === 'added' && '🟢 '}
                {item.change_type === 'deleted' && '🔴 '}
                {item.change_type === 'modified' && '🟡 '}
                {stripSourceCitation(item.analysis)}
              </p>
            </button>
          ))}
        </div>

        <div className="saved-sessions-block">
          <div className="panel-head compact-head">
            <h3>Phiên đã lưu</h3>
            <span className="muted">{comparisonSessions.length}</span>
          </div>
          {comparisonSessions.length === 0 ? (
            <p className="empty-text">Chưa có phiên so sánh nào.</p>
          ) : (
            <div className="session-list compact-session-list">
              {comparisonSessions.map((session) => (
                <article
                  key={session.id}
                  className={`session-item ${activeSessionId === session.id ? 'active' : ''}`}
                >
                  <button
                    className="session-open-btn"
                    onClick={() => {
                      openComparisonSession(session.id);
                      setActiveIndex(0);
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
        </div>
      </section>

      <section className="compare-columns">
        <article className="panel viewer">
          <h4>{leftDocName}</h4>
          <div className="doc-content">
            {fullA.entries.map((entry, index) => {
              const item = (report.results || []).find(r => r.article === entry.article);

              return (
                <p
                  key={`a-${entry.article}-${index}`}
                  ref={(el) => {
                    leftRefs.current[index] = el;
                  }}
                  className={`
                    ${leftAnchorMap[activeIndex] === index ? 'highlight' : ''}
                    ${item?.change_type === 'added' ? 'block-added' : ''}
                    ${item?.change_type === 'deleted' ? 'block-removed' : ''}
                  `}
                >
                  {fullA.isFullText && (
                      <span className="unit-label">¶{index + 1}</span>
                  )}

                  {(() => {
                    if (item?.change_type === 'added') {
                      return <span className="diff-removed">Không tồn tại</span>;
                    }

                    return <span>{entry.rawText}</span>;
                  })()}
              </p>
            );
          })}
          </div>
        </article>

        <article className="panel viewer">
          <h4>{rightDocName}</h4>
          <div className="doc-content">
            {fullB.entries.map((entry, index) => {
              const item = (report.results || []).find(r => r.article === entry.article);

              return (
                <p
                  key={`b-${entry.article}-${index}`}
                  ref={(el) => {
                    rightRefs.current[index] = el;
                  }}
                  className={`
                    ${rightAnchorMap[activeIndex] === index ? 'highlight' : ''}
                    ${item?.change_type === 'added' ? 'block-added' : ''}
                    ${item?.change_type === 'deleted' ? 'block-removed' : ''}
                  `}
                >
                  {fullB.isFullText && (
                    <span className="unit-label">¶{index + 1}</span>
                  )}

                  {(() => {
                    if (item?.change_type === 'added') {
                      return <span className="diff-added">{entry.rawText}</span>;
                    }

                    if (item?.change_type === 'deleted') {
                      return <span className="diff-removed">Không tồn tại</span>;
                    }

                    const other = fullA.entries.find(e => e.article === entry.article);
                    const otherSide = other?.rawText || '';

                    const parts = getDiffParts(otherSide, entry.rawText);

                    return <DiffText parts={parts} />;
                  })()}
                </p>
              );
            })}
          </div>
        </article>
      </section>
    </div>
  );
}

function buildViewerEntries(report, side) {
  if (!report) {
    return {
      isFullText: false,
      entries: [],
    };
  }

  const unitCandidates = [
    report[`document_${side}_units`],
    report[`units_${side}`],
    report[side === 'a' ? 'full_text_units_a' : 'full_text_units_b'],
  ];

  const units = unitCandidates.find((value) => Array.isArray(value) && value.length > 0);
  if (units) {
    return {
      isFullText: true,
      entries: units.map((text, index) => ({
        article: `${index + 1}`,
        rawText: text || '',
      })),
    };
  }

  const field = side === 'a' ? 'evidence_a' : 'evidence_b';
  const results = report.results || [];
  return {
    isFullText: false,
    entries: results.map((item) => {
      const text = item[field];

      return {
        article: item.article,
        rawText: text || '',
        displayText: text
          ? `Điều ${item.article}: ${text}`
          : 'Không tồn tại',
      };
    }),
  };
}

function stripSourceCitation(text) {
  return (text || '')
    .replace(/\s*\[\s*Nguồn\s*:?[^\]]*\]\s*/gi, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

function formatSessionTime(value) {
  if (!value) return '';
  return new Intl.DateTimeFormat('vi-VN', {
    dateStyle: 'short',
    timeStyle: 'short',
  }).format(new Date(value));
}

function buildAnchorMap(results, side, entryCount) {
  return results.map((item, resultIndex) => {
    const indexByArticle = results.findIndex(r => r.article === item.article);
    if (indexByArticle !== -1 && indexByArticle < entryCount) {
      return indexByArticle;
    }

    return resultIndex < entryCount ? resultIndex : null;
  });
}
