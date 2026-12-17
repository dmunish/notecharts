import type { ReactNode } from "react";
import { url } from "./url";

/** Chamfered link cards, numbered 001, 002, … in reading order. */
export function Cards({ children }: { children?: ReactNode }) {
  return <div className="nc-cards not-prose">{children}</div>;
}

export function Card({ title, href, children }: { title: string; href?: string; children?: ReactNode }) {
  const body = (
    <>
      <div className="nc-card-title">{title}</div>
      <div className="nc-card-body">{children}</div>
    </>
  );
  return href ? <a className="nc-card" href={url(href)}>{body}</a> : <div className="nc-card">{body}</div>;
}
