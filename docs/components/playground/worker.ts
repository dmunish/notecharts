// Python in a Web Worker: Pyodide, pandas and the notecharts wheel built from the same commit as the site.
// Messages in: { id, code, restyle? }. Out: { stage } while loading, { id, result } per run.
import runtime from "./runtime.py?raw";
import { url } from "../url";

// Written by tooling/playground.py; its paths are relative to it.
const FILES = new URL(url("/nc/playground.json"), self.location.origin);
interface Files { pyodide: string; site: string; packages: string[]; wheels: string[]; bytecode: string }

const post = (message: object) => self.postMessage(message);
const ours = (name: string) => new URL(`../wheels/${name}`, FILES).href;

async function start() {
  post({ stage: "Python" });
  const files: Files = await (await fetch(FILES)).json();
  // Fetched alongside the rest: unpacked once the packages are in place, before the first import.
  const bytecode = fetch(ours(files.bytecode)).then((r) => r.arrayBuffer());
  const { loadPyodide } = await import(/* @vite-ignore */ `${files.pyodide}pyodide.mjs`);
  const pyodide = await loadPyodide({ indexURL: files.pyodide });
  post({ stage: "numpy and pandas" });
  // One call, no micropip: Pyodide's own packages and our wheels, which name no dependencies to resolve.
  await pyodide.loadPackage([...files.packages, ...files.wheels.map(ours)]);
  pyodide.unpackArchive(await bytecode, "zip", { extractDir: files.site });
  post({ stage: "notecharts" });
  pyodide.runPython(runtime);
  post({ stage: "ready" });
  // In an object: a Pyodide proxy returned from an async function is probed for then(), as a thenable.
  return {
    run: pyodide.globals.get("run") as (code: string) => string,
    restyle: pyodide.globals.get("restyle") as (code: string, keyword: string, value: string) => string,
  };
}

const ready = start().catch((error) => {
  post({ stage: "failed", error: String(error) });
  throw error;
});

interface Run { id: number; code: string; restyle?: [string, string] }

self.onmessage = async ({ data }: MessageEvent<Run>) => {
  try {
    const { run, restyle } = await ready;
    const started = performance.now();
    const code = data.restyle ? restyle(data.code, ...data.restyle) : data.code;
    const result = JSON.parse(run(code));
    post({ id: data.id, code: data.restyle && code, result: { ...result, ms: Math.round(performance.now() - started) } });
  } catch (error) {
    post({ id: data.id, result: { error: String(error) } });
  }
};
