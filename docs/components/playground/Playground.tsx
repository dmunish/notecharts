import { useEffect, useRef, useState } from "react";
import { EditorView, keymap, lineNumbers, highlightActiveLine } from "@codemirror/view";
import { EditorState } from "@codemirror/state";
import { defaultKeymap, history, historyKeymap, indentWithTab } from "@codemirror/commands";
import { HighlightStyle, bracketMatching, indentOnInput, syntaxHighlighting } from "@codemirror/language";
import { python } from "@codemirror/lang-python";
import { tags } from "@lezer/highlight";
import { PRESETS } from "./presets";
import { fromHash, toHash } from "./share";
import { url } from "../url";
import { stage as started, worker } from "./boot";

interface Result {
  chart?: { config: Record<string, unknown>; payload: string };
  value?: string;
  stdout?: string;
  error?: string;
  line?: number;
  ms?: number;
}

const highlight = HighlightStyle.define([
  { tag: tags.keyword, color: "var(--nc-code-keyword)" },
  { tag: [tags.string, tags.special(tags.string)], color: "var(--nc-code-string)" },
  { tag: [tags.number, tags.bool, tags.null], color: "var(--nc-code-number)" },
  { tag: tags.comment, color: "var(--nc-ink-3)", fontStyle: "italic" },
  { tag: [tags.function(tags.variableName), tags.function(tags.propertyName)], color: "var(--nc-code-function)" },
  { tag: tags.definition(tags.variableName), color: "var(--nc-ink)" },
]);

const label = ({ stage, error }: typeof started) => (stage === "failed" ? `failed: ${error}` : stage);

// notecharts' own chart.js, inlined into the frame: a sandboxed frame has an opaque origin, which dev servers refuse.
const script = fetch(url("/nc/chart.js")).then((r) => r.text()).then((js) => js.replace(/<\/script/gi, "<\\/script"));

/** The chart's page inside the sandboxed frame: chart.js, given the run's config and payload. */
function frame(chart: Result["chart"], js: string) {
  if (!chart) return "";
  const data = JSON.stringify({ config: { ...chart.config, id: "chart" }, payload: chart.payload }).replace(/</g, "\\u003c");
  return `<!doctype html><html><head><meta charset="utf-8"><style>html,body,#chart{margin:0;width:100%;height:100%;overflow:hidden}</style>
<script>${js}</script></head><body><div id="chart"></div>
<script>const d=${data};notecharts(d.config,JSON.parse(d.payload));</script></body></html>`;
}

export function Playground() {
  const host = useRef<HTMLDivElement>(null);
  const view = useRef<EditorView>(null);
  const runs = useRef(0);
  const [stage, setStage] = useState(label(started));
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<Result>({});
  const [copied, setCopied] = useState(false);
  const [js, setJs] = useState("");

  const code = () => view.current?.state.doc.toString() ?? "";

  function run() {
    setBusy(true);
    worker.postMessage({ id: ++runs.current, code: code() });
  }

  function load(text: string) {
    view.current?.dispatch({ changes: { from: 0, to: view.current.state.doc.length, insert: text } });
  }

  async function share() {
    window.history.replaceState(null, "", `#code=${await toHash(code())}`);
    await navigator.clipboard.writeText(location.href);
    setCopied(true);
    setTimeout(() => setCopied(false), 1600);
  }

  useEffect(() => {
    const listen = ({ data }: MessageEvent) => {
      if (data.stage) setStage(label(data));
      if (data.result && data.id === runs.current) {
        setResult(data.result);
        setBusy(false);
      }
    };
    worker.addEventListener("message", listen);
    setStage(label(started)); // whatever it reached while the editor loaded
    const runKey = { key: "Mod-Enter", run: () => (run(), true) };
    view.current = new EditorView({
      parent: host.current!,
      state: EditorState.create({
        doc: PRESETS[0].code,
        extensions: [
          lineNumbers(), highlightActiveLine(), history(), bracketMatching(), indentOnInput(),
          keymap.of([runKey, indentWithTab, ...defaultKeymap, ...historyKeymap]),
          python(), syntaxHighlighting(highlight), EditorView.lineWrapping,
        ],
      }),
    });
    script.then(setJs);
    fromHash(location.hash).then((text) => {
      if (text) load(text);
      run();
    });
    return () => {
      view.current?.destroy();
      worker.removeEventListener("message", listen);
    };
  }, []);

  const ready = stage === "ready";
  return (
    <div className="nc-playground">
      <section className="nc-pg-pane">
        <header className="nc-pg-bar">
          <span>main.py</span>
          <select aria-label="Examples" value="" onChange={(e) => { load(PRESETS[+e.target.value].code); run(); }}>
            <option value="" disabled>Examples</option>
            {PRESETS.map((p, i) => <option key={p.name} value={i}>{p.name}</option>)}
          </select>
          <span className="nc-pg-spacer" />
          <button type="button" onClick={share}>{copied ? "Link copied" : "Share"}</button>
          <button type="button" className="nc-pg-run" onClick={run} disabled={busy}>
            {busy ? "Running…" : "Run"} <kbd>Ctrl ↵</kbd>
          </button>
        </header>
        <div ref={host} className="nc-pg-editor" />
      </section>
      <section className="nc-pg-pane">
        <header className="nc-pg-bar">
          <span>Output</span>
          <span className="nc-pg-spacer" />
          <span className="nc-pg-status">
            {ready ? (result.ms != null ? `ran in ${result.ms} ms` : "ready") : stage === "idle" ? "starting" : `loading ${stage}…`}
          </span>
        </header>
        <div className="nc-pg-output">
          {result.chart && js ? (
            <iframe title="Chart" sandbox="allow-scripts" srcDoc={frame(result.chart, js)} />
          ) : (
            <div className="nc-pg-empty">
              {ready || result.error ? "The last line's chart shows here." : "Starting Python in your browser: about 15 s the first time, then cached."}
            </div>
          )}
        </div>
        {(result.stdout || result.value || result.error) && (
          <pre className={`nc-pg-console${result.error ? " nc-error" : ""}`}>
            {result.stdout}{result.value}{result.error && `${result.line ? `Line ${result.line}: ` : ""}${result.error}`}
          </pre>
        )}
      </section>
    </div>
  );
}
