import { useEffect, useRef, useState } from "react";
import { EditorView, keymap, lineNumbers, highlightActiveLine } from "@codemirror/view";
import { EditorState } from "@codemirror/state";
import { defaultKeymap, history, historyKeymap, indentWithTab } from "@codemirror/commands";
import { HighlightStyle, bracketMatching, indentOnInput, syntaxHighlighting } from "@codemirror/language";
import { python } from "@codemirror/lang-python";
import { tags } from "@lezer/highlight";
import { fromHash, toHash } from "./share";
import { url } from "../url";
import { stage as started, worker } from "./boot";
import { displayed, download, frame, script, type Drawn } from "./frame";

interface Result {
  chart?: Drawn & { theme?: string };
  options?: string;
  js?: string;
  renderer?: string | null;
  looks?: string[];
  value?: string;
  html?: string;
  stdout?: string;
  error?: string;
  line?: number;
  ms?: number;
}

const highlight = HighlightStyle.define([
  // VS Code's colours, from styles/tokens.css, as the site's other code has them.
  { tag: tags.keyword, color: "var(--nc-code-control)" },
  { tag: [tags.operatorKeyword, tags.bool, tags.null], color: "var(--nc-code-keyword)" },
  { tag: [tags.string, tags.special(tags.string)], color: "var(--nc-code-string)" },
  { tag: tags.number, color: "var(--nc-code-number)" },
  { tag: [tags.function(tags.variableName), tags.function(tags.propertyName)], color: "var(--nc-code-function)" },
  { tag: tags.className, color: "var(--nc-code-type)" },
  { tag: [tags.variableName, tags.propertyName], color: "var(--nc-code-variable)" },
  { tag: tags.comment, color: "var(--nc-code-comment)" },
]);

const label = ({ stage, error }: typeof started) => (stage === "failed" ? `failed: ${error}` : stage);

type Tab = "python" | "options" | "js";
const TABS: [Tab, string][] = [["python", "Python"], ["options", "Options"], ["js", "JavaScript"]];
/** An example file, opened at /playground or /examples/<id>: its code and the chart the site's build drew. */
export interface Opened { code: string; result: Result; missing?: string[] }

/** Whether the address carries its own code, which then replaces the example's. */
const LINKED = location.hash.startsWith("#code=");

/** The dark or light twin of *look*, where it has one. */
const twin = (look: string, looks: string[]) => {
  const other = look === "light" ? "dark" : look === "dark" ? "light" : look.endsWith("-dark") ? look.slice(0, -5) : `${look}-dark`;
  return looks.includes(other) ? other : undefined;
};

export function Playground({ opened }: { opened: Opened }) {
  const host = useRef<HTMLDivElement>(null);
  const view = useRef<EditorView>(null);
  const runs = useRef(0);
  const [stage, setStage] = useState(label(started));
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<Result>(LINKED ? {} : opened.result);
  const [tab, setTab] = useState<Tab>("python");
  const output = useRef<HTMLDivElement>(null);
  const [copied, setCopied] = useState(false);
  const [js, setJs] = useState("");
  const [lost, setLost] = useState(false); // the script that draws charts didn't load

  const code = () => view.current?.state.doc.toString() ?? "";

  function run(restyle?: [string, string]) {
    setBusy(true);
    worker.postMessage({ id: ++runs.current, code: code(), restyle });
  }

  function load(text: string) {
    view.current?.dispatch({ changes: { from: 0, to: view.current.state.doc.length, insert: text } });
  }

  async function share() {
    // An example left as it was has its own address; anything edited travels in the playground's hash.
    if (code() === opened.code) {
      await navigator.clipboard.writeText(location.origin + location.pathname);
    } else {
      const link = `${url("/playground")}#code=${await toHash(code())}`;
      window.history.replaceState(null, "", link);
      await navigator.clipboard.writeText(location.href);
    }
    setCopied(true);
    setTimeout(() => setCopied(false), 1600);
  }

  useEffect(() => {
    const listen = ({ data }: MessageEvent) => {
      if (data.stage) setStage(label(data));
      if (data.result && data.id === runs.current) {
        if (data.code) load(data.code);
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
        doc: LINKED ? "" : opened.code,
        extensions: [
          lineNumbers(), highlightActiveLine(), history(), bracketMatching(), indentOnInput(),
          keymap.of([runKey, indentWithTab, ...defaultKeymap, ...historyKeymap]),
          python(), syntaxHighlighting(highlight), EditorView.lineWrapping,
        ],
      }),
    });
    script().then(setJs, () => setLost(true));
    // An example with its chart already drawn waits to be run; anything else runs once Python is up.
    if (LINKED) {
      fromHash(location.hash).then((text) => {
        load(text ?? opened.code);
        run();
      });
    } else if (!opened.result.chart) {
      run();
    }
    return () => {
      view.current?.destroy();
      worker.removeEventListener("message", listen);
    };
  }, []);

  // An example that imports what the browser's Python lacks is read and drawn, not run.
  const lacks = opened.missing?.join(", ");
  const ready = stage === "ready" && !lacks;
  const chart = result.chart;
  const failed = stage.startsWith("failed");
  const empty = lost ? "The chart couldn't load. Reload the page to try again."
    : chart ? "Loading the chart…"
    : failed ? "Reload the page to try again, or run the code in your notebook."
    : ready || result.error ? "The last line's chart shows here."
    : "Starting Python in your browser: about 15 s the first time, then cached.";
  const looks = result.looks ?? [];
  const look = chart?.theme ?? "light";
  const other = twin(look, looks);
  const idle = !ready || busy || !chart;
  const save = (type: "png" | "svg") => {
    const box = output.current!.querySelector("iframe")!;
    download(chart!, js, type, box.clientWidth, box.clientHeight);
  };
  return (
    <div className="nc-playground">
      <section className="nc-pg-pane">
        <header className="nc-pg-bar">
          {TABS.map(([name, text]) => (
            <button key={name} type="button" className="nc-pg-tab" aria-pressed={tab === name} onClick={() => setTab(name)}>{text}</button>
          ))}
          <span className="nc-pg-spacer" />
          <button type="button" onClick={share}>{copied ? "Link copied" : "Share"}</button>
          <button type="button" className="nc-pg-run" onClick={() => run()} disabled={!ready || busy}>
            {busy && ready ? "Running…" : "Run"}
          </button>
        </header>
        <div ref={host} className="nc-pg-editor" hidden={tab !== "python"} />
        {tab !== "python" && (
          <pre className="nc-pg-code">{(tab === "js" ? result.js : result.options) ?? "Run the code to see this."}</pre>
        )}
      </section>
      <section className="nc-pg-pane">
        <header className="nc-pg-bar">
          <select aria-label="Look" value={look} disabled={idle} onChange={(e) => run(["theme", e.target.value])}>
            {(looks.includes(look) ? looks : [look, ...looks]).map((name) => <option key={name}>{name}</option>)}
          </select>
          <button type="button" aria-pressed={look === "dark" || look.endsWith("-dark")} disabled={idle || !other}
            onClick={() => run(["theme", other!])}>Dark</button>
          <select aria-label="Renderer" value={result.renderer ?? "canvas"} disabled={idle} onChange={(e) => run(["renderer", e.target.value])}>
            <option>canvas</option>
            <option>svg</option>
          </select>
          <span className="nc-pg-spacer" />
          <span className="nc-pg-status">
            {lacks ? `Needs ${lacks}: run it in your notebook` : ready ? (result.ms != null ? `ran in ${result.ms} ms` : "ready") : failed ? "Python didn't start" : "Python is loading; you can edit meanwhile"}
          </span>
        </header>
        <div ref={output} className="nc-pg-output">
          {chart && js ? (
            <iframe title="Chart" sandbox="allow-scripts" srcDoc={frame(chart, js)} />
          ) : result.html ? (
            <iframe title="Output" sandbox="allow-scripts" allow="clipboard-write *" srcDoc={displayed(result.html)} />
          ) : (
            <div className="nc-pg-empty">{empty}</div>
          )}
        </div>
        {chart && js && (
          <footer className="nc-pg-bar nc-pg-foot">
            <button type="button" onClick={() => save("png")}>Download PNG</button>
            <button type="button" onClick={() => save("svg")}>Download SVG</button>
          </footer>
        )}
        {(result.stdout || result.value || result.error) && (
          <pre className={`nc-pg-console${result.error ? " nc-error" : ""}`}>
            {result.stdout}{result.value}{result.error && `${result.line ? `Line ${result.line}: ` : ""}${result.error}`}
          </pre>
        )}
      </section>
    </div>
  );
}
