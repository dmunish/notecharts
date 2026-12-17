import type { ReactNode } from "react";

/** The call of a function or class, with a link to its source. */
export function Signature({ kind, source, children }: { kind: string; source: string; children?: ReactNode }) {
  return (
    <div className="nc-signature not-prose">
      <div className="nc-signature-bar nc-mono">
        <span>◇ {kind}</span>
        <a href={source}>Source ↗</a>
      </div>
      {children}
    </div>
  );
}

export function Params({ children }: { children?: ReactNode }) {
  return <dl className="nc-params">{children}</dl>;
}

/** One parameter (or attribute, or exception): its name, type and default, then its description. */
export function Param({ name, type, default: value, children }:
  { name: string; type?: string; default?: string; children?: ReactNode }) {
  return (
    <div className="nc-param" id={name}>
      <dt>
        <a href={`#${name}`} className="nc-param-name">{name}</a>
        {type && <code className="nc-param-type">{type}</code>}
        {value && <span className="nc-param-default">= {value}</span>}
      </dt>
      <dd>{children}</dd>
    </div>
  );
}
