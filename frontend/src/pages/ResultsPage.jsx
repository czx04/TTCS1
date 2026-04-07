import { useEffect, useMemo, useRef, useState } from 'react';
import { Navigate } from 'react-router-dom';
import { useAppState } from '../state';

export default function ResultsPage() {
  const { report, selectedDocIds, selectedDocs } = useAppState();
  const [activeIndex, setActiveIndex] = useState(0);
  const leftRefs = useRef([]);
  const rightRefs = useRef([]);

  if (selectedDocIds.length < 2) {
    return <Navigate to="/compare" replace />;
  }

  const leftDocName = selectedDocs[0]?.name || report.file_a;
  const rightDocName = selectedDocs[1]?.name || report.file_b;

  const fullA = useMemo(() => buildViewerEntries(report, 'a'), [report]);
  const fullB = useMemo(() => buildViewerEntries(report, 'b'), [report]);

  const leftAnchorMap = useMemo(
    () => buildAnchorMap(report.results, 'a', fullA.entries.length),
    [report.results, fullA.entries.length]
  );
  const rightAnchorMap = useMemo(
    () => buildAnchorMap(report.results, 'b', fullB.entries.length),
    [report.results, fullB.entries.length]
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
        <h3>Phần khác nhau ({report.results.length})</h3>
        <div className="metrics-row">
          <span>Tổng chunk: {report.total}</span>
          <span>So sánh: {report.compared}</span>
          <span>Giống nhau: {report.skipped_identical}</span>
        </div>
        <div className="changes-list">
          {report.results.map((item, index) => (
            <button
              key={`${item.article}-${index}`}
              className={`change-item ${activeIndex === index ? 'active' : ''}`}
              onClick={() => jumpToChange(index)}
            >
              <strong>Điều {item.article}</strong>
              <p>{item.analysis}</p>
            </button>
          ))}
        </div>
      </section>

      <section className="compare-columns">
        <article className="panel viewer">
          <h4>{leftDocName}</h4>
          <div className="doc-content">
            {fullA.entries.map((entry, index) => (
              <p
                key={`a-${entry.article}-${index}`}
                ref={(el) => {
                  leftRefs.current[index] = el;
                }}
                className={leftAnchorMap[activeIndex] === index ? 'highlight' : ''}
              >
                {fullA.isFullText && <span className="unit-label">¶{index + 1}</span>}
                {entry.text}
              </p>
            ))}
          </div>
        </article>

        <article className="panel viewer">
          <h4>{rightDocName}</h4>
          <div className="doc-content">
            {fullB.entries.map((entry, index) => (
              <p
                key={`b-${entry.article}-${index}`}
                ref={(el) => {
                  rightRefs.current[index] = el;
                }}
                className={rightAnchorMap[activeIndex] === index ? 'highlight' : ''}
              >
                {fullB.isFullText && <span className="unit-label">¶{index + 1}</span>}
                {entry.text}
              </p>
            ))}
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
    entries: report.results.map((item) => ({
      article: item.article,
      text: `Điều ${item.article}: ${item[field]}`,
    })),
  };
}

function buildAnchorMap(results, side, entryCount) {
  return results.map((item, resultIndex) => {
    const topLevelPosition = item[`position_${side}`];
    const citationPosition = item[`citation_${side}`]?.position;
    const unitIndex = Number(topLevelPosition?.unit_index ?? citationPosition?.unit_index);

    if (Number.isInteger(unitIndex) && unitIndex > 0) {
      const zeroBasedIndex = unitIndex - 1;
      if (zeroBasedIndex >= 0 && zeroBasedIndex < entryCount) {
        return zeroBasedIndex;
      }
    }

    return resultIndex < entryCount ? resultIndex : null;
  });
}
