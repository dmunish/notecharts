import { Children, isValidElement, type ReactNode } from "react";

/** The call of a function or class, with a link to its source. */
export function Signature({ kind, source, children }: { kind: string; source: string; children?: ReactNode }) {
  return (
    <div className="nc-signature not-prose">
      <div className="nc-signature-bar">
        <span>{kind}</span>
        <a href={source}>Source ↗</a>
      </div>
      {children}
    </div>
  );
}

export function Params({ children }: { children?: ReactNode }) {
  return <div className="nc-params">{children}</div>;
}

/** One parameter, attribute or exception: its name, type and default, and beside them what it means. The name is
 * the first child, a heading, so the table of contents lists it; or `name`, for one that needs no anchor. */
export function Param({ name, type, default: value, children }:
  { name?: string; type?: string; default?: string; children?: ReactNode }) {
  const [heading, ...rest] = name ? [<strong key="name">{name}</strong>, children] : Children.toArray(children).filter(isValidElement);
  return (
    <div className="nc-param">
      <div className="nc-param-head">
        {heading}
        {(type || value) && <span>{[type, value].filter(Boolean).join(" = ")}</span>}
      </div>
      <div className="nc-param-body">{rest}</div>
    </div>
  );
}
