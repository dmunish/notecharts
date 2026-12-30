import { Children, isValidElement, useEffect, useRef, useState, type ReactElement, type ReactNode } from "react";
import scrollbars from "../styles/scrollbars.css?raw";
import { url } from "./url";

interface Drawn { config: unknown; payload: string; height: string }
interface Table { columns: string[]; rows: string[][]; size: [number, number] }
interface Shown {
  id?: string; title?: string; partial?: boolean; table?: Table; output_table?: Table;
  chart?: Drawn; dark?: Drawn; theme?: string | null; output?: string; html?: string; error?: string; playground: string;
}
type Panel = "data" | "options" | "looks";

/** Rows as a table, with how many there are in all. */
function DataTable({ table }: { table: Table }) {
  const [rows, columns] = table.size;
  return (
    <div className="nc-example-table">
      <table>
        <thead><tr>{table.columns.map((c) => <th key={c}>{c}</th>)}</tr></thead>
        <tbody>{table.rows.map((row, i) => <tr key={i}>{row.map((v, j) => <td key={j}>{v}</td>)}</tr>)}</tbody>
      </table>
      <p>{rows > table.rows.length ? `The first ${table.rows.length} of ${rows.toLocaleString("en")} rows` : `${rows} rows`}, {columns} columns.</p>
    </div>
  );
}

/** What a call displays in a notebook, apart from the page's styles and it from theirs. Only for HTML from the build. */
function Displayed({ html }: { html: string }) {
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    (box.current!.shadowRoot ?? box.current!.attachShadow({ mode: "open" })).innerHTML = `<style>${scrollbars}</style>${html}`;
  }, [html]);
  return <div ref={box} className="nc-example-html" />;
}

/** The code an example file holds, its live chart or output, and what it was drawn from, its options and its looks. */
export function Example({ data, children }: { data: string; children?: ReactNode }) {
  const shown: Shown = JSON.parse(data);
  // An example file's code comes as parts (see adapters/*/examples.ts); a ```python run block as one code block.
  const parts = Object.fromEntries(
    Children.toArray(children).filter(isValidElement).map((c) => [(c as ReactElement<Record<string, unknown>>).props["data-part"], c]),
  ) as Record<string, ReactNode>;
  const [hydrated, setHydrated] = useState(false);
  const [all, setAll] = useState(false);
  const [panel, setPanel] = useState<Panel | null>(null);
  const [looks, setLooks] = useState<Record<string, Drawn> | null>(null);
  const [look, setLook] = useState<string | null>(null);
  useEffect(() => setHydrated(true), []); // effects run once hydrated: see charts.js

  function open(next: Panel) {
    setPanel(panel === next ? null : next);
    if (next === "looks" && !looks && shown.id) {
      fetch(url(`/nc/looks/${shown.id}.json`)).then((r) => r.json()).then(setLooks);
    }
  }

  const chart = look && looks ? looks[look] : shown.chart;
  const tabs: [Panel, string][] = [];
  if (shown.chart && shown.table) tabs.push(["data", "Data"]);
  if (shown.chart && parts.options) tabs.push(["options", "Options"]);
  if (shown.chart && shown.id) tabs.push(["looks", "Looks"]);
  return (
    <figure className="nc-example not-prose">
      <div className="nc-example-code">{shown.id ? (all ? parts.code : parts.shown) : children}</div>
      {chart && (
        <div className="nc-example-chart">
          <nc-chart
            key={look ?? ""}
            role="img"
            aria-label={shown.title}
            data-wait={hydrated ? undefined : ""}
            style={{ height: shown.chart!.height }}
            data-chart={JSON.stringify(chart)}
            data-dark={look ? undefined : shown.dark && JSON.stringify(shown.dark)}
          />
        </div>
      )}
      {shown.output_table && <DataTable table={shown.output_table} />}
      {shown.html && <Displayed html={shown.html} />}
      {shown.output && <pre className="nc-example-output">{shown.output}</pre>}
      {shown.error && <pre className="nc-example-output nc-error">{shown.error}</pre>}
      <figcaption className="nc-example-bar">
        {shown.partial && (
          <button type="button" aria-pressed={all} onClick={() => setAll(!all)}>{all ? "Show the new lines" : "Show all code"}</button>
        )}
        {tabs.map(([name, label]) => (
          <button key={name} type="button" aria-pressed={panel === name} onClick={() => open(name)}>{label}</button>
        ))}
        <span className="nc-example-spacer" />
        <a href={url(shown.playground)}>Open in playground</a>
      </figcaption>
      {panel === "data" && shown.table && <DataTable table={shown.table} />}
      {panel === "options" && <div className="nc-example-panel">{parts.options}</div>}
      {panel === "looks" && (
        <div className="nc-example-looks">
          {looks ? Object.keys(looks).map((name) => (
            <button key={name} type="button" aria-pressed={(look ?? shown.theme ?? "light") === name} onClick={() => setLook(name)}>
              theme="{name}"
            </button>
          )) : "Loading the looks…"}
        </div>
      )}
    </figure>
  );
}

declare module "react" {
  namespace JSX {
    interface IntrinsicElements {
      "nc-chart": {
        role: string; "aria-label"?: string; "data-chart": string; "data-dark"?: string; "data-wait"?: string; style?: React.CSSProperties;
        ref?: React.Ref<HTMLElement>; key?: string;
      };
    }
  }
}
