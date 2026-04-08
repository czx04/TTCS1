export default function DiffText({ parts }) {
  return (
    <span>
      {parts.map((part, index) => {
        let className = '';

        if (part.added) className = 'diff-added';
        else if (part.removed) className = 'diff-removed';
        else className = 'diff-normal';

        return (
          <span key={index} className={className}>
            {part.value}
          </span>
        );
      })}
    </span>
  );
}