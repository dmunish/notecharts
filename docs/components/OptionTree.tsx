import type { ReactNode } from "react";

interface Row { k: string; t: string[]; d?: string; p?: string; e?: string[]; a?: 1; c?: Row[]; v?: { kind: string; c: Row[] }[] }
interface Tree { doc: string; rows: Row[] }

const trees = import.meta.glob<Tree>("../generated/options/*.json", { eager: true, import: "default" });
const ECHARTS = "https://echarts.apache.org/en/";

/** Text with `code` spans marked. */
const inline = (text: string): ReactNode[] => text.split("`").map((part, i) => (i % 2 ? <code key={i}>{part}</code> : part));

interface Step { k: string; list: boolean }

/** Where a key sits in an options dict, as Python: its ancestors' keys nested, a list where ECharts takes one. */
function python(path: Step[], series: string | null): string {
  if (series && path.length === 1 && path[0].k === "type") return `{"series": [{"type": "${series}"}]}`;
  let text = "...";
  for (let i = path.length - 1; i >= 0; i--) {
    const { k, list } = path[i];
    text = `"${k}": ${list ? `[{${text}}]` : `{${text}}`}`;
    if (i === path.length - 1) text = `"${k}": ...`;
  }
  return series ? `{"series": [{"type": "${series}", ${text}}]}` : `{${text}}`;
}

function Rows({ rows, path, doc, series }: { rows: Row[]; path: Step[]; doc: string; series: string | null }) {
  return rows.map((row) => {
    const here = [...path, { k: row.k, list: !!row.a }];
    const id = here.map((step) => step.k).join(".");
    const kids = row.c ?? [];
    return (
      // A component's page is one row that holds all its keys, so it starts open.
      <details className="nc-opt" id={id} key={id} open={!path.length && rows.length === 1}>
        <summary>
          <code className="nc-opt-key">{row.k}</code>
          <span className="nc-opt-types">{row.t.join(" | ")}{row.a ? " (list)" : ""}</span>
          {row.d !== undefined && <span className="nc-opt-default">= {row.d}</span>}
          {row.t.includes("Function") && <span className="nc-opt-flag">JS()</span>}
        </summary>
        <div className="nc-opt-body">
          {row.p && <p>{inline(row.p)}</p>}
          {row.e && <p>Values: {row.e.map((v, i) => <span key={v}>{i ? ", " : ""}<code>"{v}"</code></span>)}</p>}
          <p><code className="nc-opt-python">{python(here, series)}</code></p>
          <p><a href={`${ECHARTS}${doc}#${series ? `series-${series}.` : ""}${id}`}>On echarts.apache.org ↗</a></p>
          {kids.length > 0 && <div className="nc-opt-children"><Rows rows={kids} path={here} doc={doc} series={series} /></div>}
          {row.v?.map((variant) => (
            <div className="nc-opt-children" key={variant.kind}>
              <p>When <code>"type": "{variant.kind}"</code>:</p>
              <Rows rows={variant.c} path={here} doc={doc} series={series} />
            </div>
          ))}
        </div>
      </details>
    );
  });
}

/** An options page: every key of a component or series type, nested, each with its Python path. */
export function OptionTree({ id, series = null }: { id: string; series?: string | null }) {
  const tree = trees[`../generated/options/${id}.json`];
  if (!tree) throw new Error(`no option tree for ${id}`);
  return <div className="nc-options not-prose"><Rows rows={tree.rows} path={[]} doc={tree.doc} series={series} /></div>;
}
