import { useEffect, useMemo, useRef, useState } from 'react';
import { Navigate } from 'react-router-dom';
import { useAppState } from '../state';
import { getDiffParts } from '../utils/diff';
import DiffText from '../components/DiffText';

export default function ResultsPage() {
  const { report, selectedDocIds, selectedDocs } = useAppState();
  const [activeIndex, setActiveIndex] = useState(0);
  const leftRefs = useRef([]);
  const rightRefs = useRef([]);

  if (!report) {
    return <Navigate to="/compare" replace />;
  }

  if (selectedDocIds.length < 2) {
    return <Navigate to="/compare" replace />;
  }

  const leftDocName = selectedDocs[0]?.name || report.file_a;
  const rightDocName = selectedDocs[1]?.name || report.file_b;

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
                {item.analysis}
              </p>
            </button>
          ))}
        </div>
      </section>

      <section className="compare-columns">
        <article className="panel viewer">
          <h4>{leftDocName}</h4>
          <div className="doc-content">
            {fullA.entries.map((entry, index) => {
              const item = report.results.find(r => r.article === entry.article);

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
              const item = report.results.find(r => r.article === entry.article);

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
        text,
      })),
    };
  }

  const field = side === 'a' ? 'evidence_a' : 'evidence_b';
  return {
    isFullText: false,
    entries: report.results.map((item) => {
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

function buildAnchorMap(results, side, entryCount) {
  return results.map((item, resultIndex) => {
    const indexByArticle = results.findIndex(r => r.article === item.article);
    if (indexByArticle !== -1 && indexByArticle < entryCount) {
      return indexByArticle;
    }

    return resultIndex < entryCount ? resultIndex : null;
  });
}
