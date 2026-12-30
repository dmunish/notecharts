import { Children, isValidElement, useState, type ReactElement, type ReactNode } from "react";

export function Chip({ children }: { label: string; children?: ReactNode }) {
  return <>{children}</>;
}

/** A reference page's examples, and the tabs that choose one; only the chosen one is drawn. */
export function Chips({ children }: { children?: ReactNode }) {
  const chips = Children.toArray(children).filter(isValidElement) as ReactElement<{ label: string; children?: ReactNode }>[];
  const [current, setCurrent] = useState(0);
  return (
    <section className="nc-chips" aria-label="Examples">
      {chips.length > 1 && <div className="nc-chips-bar" role="group" aria-label="Examples">
        {chips.map((chip, i) => (
          <button key={i} type="button" aria-pressed={i === current} onClick={() => setCurrent(i)}>{chip.props.label}</button>
        ))}
      </div>}
      {chips[current]}
    </section>
  );
}
