// Python in a Web Worker: Pyodide, pandas and the notecharts wheel built from the same commit as the site.
// Messages in: { id, code }. Out: { stage } while loading, { id, result } per run.
import runtime from "./runtime.py?raw";
import { url } from "../url";

// Written by tooling/playground.py; its paths are relative to it.
const FILES = new URL(url("/nc/playground.json"), self.location.origin);
interface Files { pyodide: string; site: string; packages: string[]; archives: string[]; snapshot?: string }

const post = (message: object) => self.postMessage(message);

/** Our files, from the browser's own store, where ahead.ts may have put them; the last build's go. */
async function ours(names: string[]) {
  const urls = names.map((name) => new URL(name, FILES).href);
  const kept = await self.caches?.open("nc-python").catch(() => undefined); // none in some private windows
  const got = await Promise.all(urls.map(async (address) => {
    const found = await kept?.match(address);
    if (found) return found.arrayBuffer();
    const response = await fetch(address);
    if (!response.ok) throw new Error(`${response.status} for ${address}`);
    await kept?.put(address, response.clone()).catch(() => undefined); // a full disk costs a download next time
    return response.arrayBuffer();
  }));
  const folder = new URL(".", urls[0]).href; // the other branch's docs share this store
  for (const { url: old } of (await kept?.keys()) ?? []) {
    if (old.startsWith(folder) && !urls.includes(old)) await kept!.delete(old);
  }
  return got;
}

async function start() {
  post({ stage: "Python" });
  const files: Files = await (await fetch(FILES, { cache: "no-cache" })).json();
  // Fetched alongside the rest: unpacked once the packages are in place, before the first import.
  const downloads = ours([...files.archives, ...(files.snapshot ? [files.snapshot] : [])]);
  downloads.catch(() => undefined); // reported where it is awaited
  const { loadPyodide } = await import(/* @vite-ignore */ `${files.pyodide}pyodide.mjs`);
  // The memory of a Python that has started (tooling/snapshot.js). Pyodide keeps this private, so any fault means a
  // start from nothing, which takes twice as long.
  const saved = async () => {
    const packed = new Blob([(await downloads)[files.archives.length]]);
    return new Response(packed.stream().pipeThrough(new DecompressionStream("gzip"))).arrayBuffer();
  };
  const plain = () => loadPyodide({ indexURL: files.pyodide });
  const pyodide = files.snapshot
    ? await saved().then((_loadSnapshot) => loadPyodide({ indexURL: files.pyodide, _loadSnapshot })).catch((error) => {
      console.warn("Python's snapshot didn't load:", error);
      return plain();
    })
    : await plain();
  pyodide.runPython("import random; random.seed()"); // else the snapshot's next random number is everyone's
  post({ stage: "numpy and pandas" });
  await pyodide.loadPackage(files.packages);
  for (const archive of (await downloads).slice(0, files.archives.length)) pyodide.unpackArchive(archive, "zip", { extractDir: files.site });
  post({ stage: "notecharts" });
  pyodide.runPython(runtime);
  post({ stage: "ready" });
  // In an object: a Pyodide proxy returned from an async function is probed for then(), as a thenable.
  return { run: pyodide.globals.get("run") as (code: string) => string };
}

const ready = start().catch((error) => {
  post({ stage: "failed", error: String(error) });
  throw error;
});

interface Run { id: number; code: string }

self.onmessage = async ({ data }: MessageEvent<Run>) => {
  try {
    const { run } = await ready;
    post({ id: data.id, result: JSON.parse(run(data.code)) });
  } catch (error) {
    post({ id: data.id, result: { error: String(error) } });
  }
};
