import { EXPLANATION_LEVELS, type ExplanationLevel } from "../lib/explanations";

/** A two-way switch between Simplified and Regular explanations. */
export function ExplanationToggle({
  level,
  onChange,
}: {
  level: ExplanationLevel;
  onChange: (level: ExplanationLevel) => void;
}) {
  return (
    <div className="explain-toggle" role="radiogroup" aria-label="Explanations">
      <span className="explain-toggle-label">Explanations</span>
      {EXPLANATION_LEVELS.map((item) => (
        <button
          key={item.id}
          type="button"
          role="radio"
          aria-checked={level === item.id}
          title={item.hint}
          className={`explain-option${level === item.id ? " explain-option-selected" : ""}`}
          onClick={() => onChange(item.id)}
        >
          {item.label}
        </button>
      ))}
    </div>
  );
}
