// The chart's page inside a sandboxed frame: notecharts' own chart.js, inlined because a sandboxed frame has an
// opaque origin, which dev servers refuse.
import scrollbars from "../../styles/scrollbars.css?raw";
import { url } from "../url";

export interface Drawn { config: Record<string, unknown>; payload: string }

export const script = () =>
  fetch(url("/nc/chart.js")).then((r) => (r.ok ? r.text() : Promise.reject(r.status))).then((js) => js.replace(/<\/script/gi, "<\\/script"));

export function frame(chart: Drawn, js: string) {
  const data = JSON.stringify({ config: { ...chart.config, id: "chart" }, payload: chart.payload })
    .replace(/</g, "\\u003c");
  return `<!doctype html><html><head><meta charset="utf-8"><style>html,body,#chart{margin:0;width:100%;height:100%;overflow:hidden}</style>
<script>${js}</script></head><body><div id="chart"></div>
<script>const d=${data};notecharts(d.config,JSON.parse(d.payload));</script></body></html>`;
}

/** The page of HTML that a script displayed. It is sandboxed as a chart is, since a shared link can hold any script;
 * the frame's allow lets a click copy. Its text and ground follow the site's light or dark, which a frame inherits. */
export const displayed = (html: string) =>
  `<!doctype html><meta charset="utf-8"><style>:root{color-scheme:light dark;--nc-line:color-mix(in srgb,CanvasText 14%,transparent);--nc-muted:color-mix(in srgb,CanvasText 60%,transparent)}body{margin:0}${scrollbars}</style>${html}`;
