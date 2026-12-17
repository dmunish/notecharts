/** Single-weight line drawings for the feature cards, in the ink of the card they sit on. */
export function Art({ kind }: { kind: "rings" | "layers" | "venn" | string }) {
  const stroke = { fill: "none", stroke: "currentColor", strokeWidth: 1.4 };
  return (
    <svg viewBox="0 0 200 160" className="nc-art" aria-hidden="true">
      {kind === "rings" && (
        <g {...stroke}>
          {[64, 50, 37, 25].map((r) => <circle key={r} cx="100" cy={144 - r} r={r} />)}
          {[["−", 30], ["+", 57], ["−", 83], ["+", 113]].map(([s, y]) => (
            <text key={y} x="100" y={y} textAnchor="middle" fontSize="13" fill="currentColor" stroke="none">{s}</text>
          ))}
        </g>
      )}
      {kind === "layers" && (
        <g {...stroke}>
          <path d="M100 14 L160 140 L40 140 Z" />
          {[0.25, 0.42, 0.58, 0.74, 0.88].map((t) => (
            <path key={t} d={`M100 14 L${40 + 120 * t} 140`} />
          ))}
          {[54, 78, 102, 124].map((y) => {
            const half = ((y - 14) / 126) * 60;
            return <path key={y} d={`M${100 - half} ${y} L100 ${y - 8} L${100 + half} ${y}`} />;
          })}
        </g>
      )}
      {kind === "venn" && (
        <g {...stroke}>
          <defs>
            <pattern id="nc-hatch" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)">
              <line x1="0" y1="0" x2="0" y2="5" stroke="currentColor" strokeWidth="1.2" />
            </pattern>
            <clipPath id="nc-venn-a"><circle cx="100" cy="58" r="40" /></clipPath>
            <clipPath id="nc-venn-b"><circle cx="78" cy="98" r="40" /></clipPath>
          </defs>
          <g clipPath="url(#nc-venn-a)">
            <g clipPath="url(#nc-venn-b)">
              <circle cx="122" cy="98" r="40" fill="url(#nc-hatch)" stroke="none" />
            </g>
          </g>
          <circle cx="100" cy="58" r="40" />
          <circle cx="78" cy="98" r="40" />
          <circle cx="122" cy="98" r="40" />
        </g>
      )}
    </svg>
  );
}
