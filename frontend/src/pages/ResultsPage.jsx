import { useMemo, useRef, useState } from 'react';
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

  const fullA = useMemo(() => buildPseudoFullDoc(report.results, 'evidence_a'), [report.results]);
  const fullB = useMemo(() => buildPseudoFullDoc(report.results, 'evidence_b'), [report.results]);

  const jumpToChange = (index) => {
    setActiveIndex(index);
    leftRefs.current[index]?.scrollIntoView({ behavior: 'smooth', block: 'center' });
    rightRefs.current[index]?.scrollIntoView({ behavior: 'smooth', block: 'center' });
  };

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
            {fullA.map((entry, index) => (
              <p
                key={`a-${entry.article}-${index}`}
                ref={(el) => {
                  leftRefs.current[index] = el;
                }}
                className={index === activeIndex ? 'highlight' : ''}
              >
                {entry.text}
              </p>
            ))}
          </div>
        </article>

        <article className="panel viewer">
          <h4>{rightDocName}</h4>
          <div className="doc-content">
            {fullB.map((entry, index) => (
              <p
                key={`b-${entry.article}-${index}`}
                ref={(el) => {
                  rightRefs.current[index] = el;
                }}
                className={index === activeIndex ? 'highlight' : ''}
              >
                {entry.text}
              </p>
            ))}
          </div>
        </article>
      </section>
    </div>
  );
}

function buildPseudoFullDoc(results, field) {
  return results.map((item) => ({
    article: item.article,
    text: `Điều ${item.article}: ${item[field]}`,
  }));
}
