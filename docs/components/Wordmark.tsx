/** The wordmark: a diamond in orange, the name in near black. */
export function Wordmark() {
  return (
    <span className="nc-wordmark">
      <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true">
        <path d="M8 1 15 8 8 15 1 8Z" fill="var(--nc-accent)" />
      </svg>
      notecharts
    </span>
  );
}
