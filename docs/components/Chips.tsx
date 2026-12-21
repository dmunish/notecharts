import { Children, isValidElement, useState, type ReactElement, type ReactNode } from "react";

/** A reference page's text, and beside it the examples, one at a time: two columns where there is room. */
export function Split({ children }: { children?: ReactNode }) {
  return <div className="nc-split">{children}</div>;
}

export function Doc({ children }: { children?: ReactNode }) {
  return <div className="nc-doc">{children}</div>;
}

export function Chip({ children }: { label: string; children?: ReactNode }) {
  return <>{children}</>;
}

/** Chips that choose which example shows; only the chosen one is drawn. */
export function Chips({ children }: { children?: ReactNode }) {
  const chips = Children.toArray(children).filter(isValidElement) as ReactElement<{ label: string; children?: ReactNode }>[];
  const [current, setCurrent] = useState(0);
  return (
    <aside className="nc-chips" aria-label="Examples">
      <div className="nc-chips-bar" role="group" aria-label="Examples">
        {chips.map((chip, i) => (
          <button key={i} type="button" aria-pressed={i === current} onClick={() => setCurrent(i)}>{chip.props.label}</button>
        ))}
      </div>
      {chips[current]}
    </aside>
  );
}
