// Python in a Web Worker: Pyodide, pandas and the notecharts wheel built from the same commit as the site.
// Messages in: { id, code }. Out: { stage } while loading, { id, result } per run.
import runtime from "./runtime.py?raw";
import { url } from "../url";

const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";
const WHEEL = new URL(url(`/wheels/${import.meta.env.PUBLIC_NOTECHARTS_WHEEL}`), self.location.origin).href;
// Runtime dependencies of the wheel, less IPython, which runtime.py stubs.
const DEPENDENCIES = ["palettable", "typing-extensions", "websocket-client"];

const post = (message: object) => self.postMessage(message);

async function start() {
  post({ stage: "Python" });
  const { loadPyodide } = await import(/* @vite-ignore */ `${PYODIDE}pyodide.mjs`);
  const pyodide = await loadPyodide({ indexURL: PYODIDE });
  post({ stage: "numpy and pandas" });
  await pyodide.loadPackage(["micropip", "numpy", "pandas"]);
  post({ stage: "notecharts" });
  const micropip = pyodide.pyimport("micropip");
  await micropip.install(DEPENDENCIES);
  await micropip.install.callKwargs(WHEEL, { deps: false });
  pyodide.runPython(runtime);
  post({ stage: "ready" });
  // In an object: a Pyodide proxy returned from an async function is probed for then(), as a thenable.
  return { run: pyodide.globals.get("run") as (code: string) => string };
}

const ready = start().catch((error) => {
  post({ stage: "failed", error: String(error) });
  throw error;
});

self.onmessage = async ({ data }: MessageEvent<{ id: number; code: string }>) => {
  try {
    const { run } = await ready;
    const started = performance.now();
    const result = JSON.parse(run(data.code));
    post({ id: data.id, result: { ...result, ms: Math.round(performance.now() - started) } });
  } catch (error) {
    post({ id: data.id, result: { error: String(error) } });
  }
};
