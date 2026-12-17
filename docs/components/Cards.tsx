import type { ReactNode } from "react";
import { url } from "./url";

/** Chamfered link cards, numbered 001, 002, … in reading order. */
export function Cards({ children }: { children?: ReactNode }) {
  return <div className="nc-cards not-prose">{children}</div>;
}

export function Card({ title, href, children }: { title: string; href?: string; children?: ReactNode }) {
  // The title is the link, stretched over the card in CSS: a card's text can hold links, and links can't nest.
  return (
    <div className="nc-card">
      {href ? <a className="nc-card-title" href={url(href)}>{title}</a> : <div className="nc-card-title">{title}</div>}
      <div className="nc-card-body">{children}</div>
    </div>
  );
}
