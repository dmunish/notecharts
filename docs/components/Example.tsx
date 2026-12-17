import { useEffect, useRef, type ReactNode } from "react";
import { url } from "./url";

interface Drawn { config: unknown; payload: string; height: number | string }
interface Shown { chart?: Drawn; dark?: Drawn; output?: string; error?: string; playground: string }

/** A code block and what it shows when run: a live chart, printed output, or the error. */
export function Example({ data, children }: { data: string; children?: ReactNode }) {
  const shown: Shown = JSON.parse(data);
  const chart = useRef<HTMLElement>(null);
  useEffect(() => chart.current?.removeAttribute("data-wait"), []); // effects run once hydrated: see charts.js
  return (
    <figure className="nc-example not-prose">
      <div className="nc-example-code">{children}</div>
      {shown.chart && (
        <div className="nc-example-chart">
          <nc-chart
            ref={chart}
            data-wait=""
            style={{ height: typeof shown.chart.height === "number" ? `${shown.chart.height}px` : shown.chart.height }}
            data-chart={JSON.stringify(shown.chart)}
            data-dark={shown.dark && JSON.stringify(shown.dark)}
          />
        </div>
      )}
      {shown.output && <pre className="nc-example-output">{shown.output}</pre>}
      {shown.error && <pre className="nc-example-output nc-error">{shown.error}</pre>}
      <figcaption className="nc-example-bar">
        <span className="nc-mono">{shown.chart ? "◇ Output · live" : "◇ Output"}</span>
        <a href={url(shown.playground)} className="nc-mono">Open in playground ↗</a>
      </figcaption>
    </figure>
  );
}

declare module "react" {
  namespace JSX {
    interface IntrinsicElements {
      "nc-chart": {
        "data-chart": string; "data-dark"?: string; "data-wait"?: string; style?: React.CSSProperties;
        ref?: React.Ref<HTMLElement>;
      };
    }
  }
}
