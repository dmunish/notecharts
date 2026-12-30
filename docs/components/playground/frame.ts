// The chart's page inside a sandboxed frame: notecharts' own chart.js, inlined because a sandboxed frame has an
// opaque origin, which dev servers refuse. A download is the same page in export mode, as to_image() draws it.
import scrollbars from "../../styles/scrollbars.css?raw";
import { url } from "../url";

export interface Drawn { config: Record<string, unknown>; payload: string }

export const script = () =>
  fetch(url("/nc/chart.js")).then((r) => (r.ok ? r.text() : Promise.reject(r.status))).then((js) => js.replace(/<\/script/gi, "<\\/script"));

export function frame(chart: Drawn, js: string, extra: Record<string, unknown> = {}, after = "") {
  const data = JSON.stringify({ config: { ...chart.config, ...extra, id: "chart" }, payload: chart.payload })
    .replace(/</g, "\\u003c");
  return `<!doctype html><html><head><meta charset="utf-8"><style>html,body,#chart{margin:0;width:100%;height:100%;overflow:hidden}</style>
<script>${js}</script></head><body><div id="chart"></div>
<script>const d=${data};notecharts(d.config,JSON.parse(d.payload));${after}</script></body></html>`;
}

/** The page of HTML that a script displayed. It is sandboxed as a chart is, since a shared link can hold any script;
 * the frame's allow lets a click copy. Its text and ground follow the site's light or dark, which a frame inherits. */
export const displayed = (html: string) =>
  `<!doctype html><meta charset="utf-8"><style>:root{color-scheme:light dark;--nc-line:color-mix(in srgb,CanvasText 14%,transparent);--nc-muted:color-mix(in srgb,CanvasText 60%,transparent)}body{margin:0}${scrollbars}</style>${html}`;

/** Save *chart* as a PNG or SVG file, drawn at *width* by *height* in a hidden frame. */
export function download(chart: Drawn, js: string, type: "png" | "svg", width: number, height: number) {
  const hidden = document.createElement("iframe");
  const done = () => {
    window.removeEventListener("message", listen);
    hidden.remove();
  };
  const listen = ({ source, data }: MessageEvent) => {
    if (source !== hidden.contentWindow || typeof data?.image !== "string") return;
    const link = document.createElement("a");
    link.href = data.image;
    link.download = `chart.${type}`;
    link.click();
    done();
  };
  window.addEventListener("message", listen);
  setTimeout(done, 30_000);
  hidden.sandbox.add("allow-scripts");
  hidden.style.cssText = `position:fixed;left:-10000px;border:0;width:${width}px;height:${height}px`;
  // chart.js leaves the image in the page, where notecharts' Python reads it; here it is posted out.
  const post = "new MutationObserver((_,o)=>{const e=document.getElementById('notecharts-image');" +
    "if(e){o.disconnect();parent.postMessage({image:e.textContent},'*')}}).observe(document.body,{childList:true});";
  const extra = { export: type, renderer: type === "svg" ? "svg" : "canvas", devicePixelRatio: 2 };
  hidden.srcdoc = frame(chart, js, extra, post);
  document.body.appendChild(hidden);
}
