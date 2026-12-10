/**
 * Decorative network of concepts joined to the ideas they build on, echoing
 * the synaptic T in the logo. Stretched to fill its box; hidden from screen
 * readers. Colours may be CSS variables, so the graph follows light and dark.
 */
export function ConceptGraph({
  className,
  line = "var(--graph-line)",
  node = "var(--graph-node)",
  fill = "var(--graph-fill)",
}: {
  className?: string;
  line?: string;
  node?: string;
  fill?: string;
}) {
  return (
    <svg
      className={className}
      viewBox="0 0 640 540"
      preserveAspectRatio="none"
      aria-hidden="true"
      focusable="false"
    >
      <g style={{ stroke: line, fill: "none" }} strokeWidth="1.5">
        <path d="M40 470 L180 380 L330 430 L470 300 L610 360" />
        <path d="M180 380 L250 210 L420 150 L470 300" />
        <path d="M250 210 L90 120" />
        <path d="M420 150 L590 70" />
      </g>
      <g style={{ fill, stroke: node }} strokeWidth="2">
        <circle cx="40" cy="470" r="7" />
        <circle cx="180" cy="380" r="9" />
        <circle cx="330" cy="430" r="7" />
        <circle cx="470" cy="300" r="9" />
        <circle cx="610" cy="360" r="7" />
        <circle cx="250" cy="210" r="8" />
        <circle cx="420" cy="150" r="9" />
        <circle cx="90" cy="120" r="6" />
        <circle cx="590" cy="70" r="7" />
      </g>
    </svg>
  );
}
