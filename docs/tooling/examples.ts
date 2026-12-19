// What a ```python run block or an <Example id> shows, looked up in what tooling/snippets.py and
// tooling/examples.py wrote. Engine-neutral: an engine's plugin (adapters/*) calls this and renders <Example>.
import { createHash } from "node:crypto";
import { readFileSync, statSync } from "node:fs";
import { join, relative, resolve } from "node:path";

const docs = resolve(import.meta.dirname, "..");
const content = join(docs, "content", "docs");
const pages = new Map<string, { time: number; results: Record<string, unknown> }>();

export const isRunBlock = (lang?: string | null, meta?: string | null) =>
  lang === "python" && /(^|\s)run(\s|$)/.test(meta ?? "");

export const stripRun = (meta?: string | null) => (meta ?? "").replace(/(^|\s)run(?=\s|$)/, "").trim();

export function exampleFor(file: string, code: string): Record<string, unknown> {
  const page = relative(content, file).replace(/\.mdx?$/, "").split(/[\\/]/).join("__");
  const path = join(docs, "generated", "snippets", `${page}.json`);
  let time = 0;
  try {
    time = statSync(path).mtimeMs;
  } catch {}
  if (pages.get(page)?.time !== time) {
    pages.set(page, { time, results: time ? JSON.parse(readFileSync(path, "utf8")) : {} });
  }
  const key = createHash("sha1").update(code.trim()).digest("hex").slice(0, 16);
  const found = pages.get(page)!.results[key];
  if (!found) throw new Error(`${file}: a python run block has no result; run "bun run gen"`);
  return found as Record<string, unknown>;
}

const files = new Map<string, { time: number; example: Record<string, unknown> }>();

/** What tooling/examples.py kept of docs/examples/<id>.py, read again whenever the build rewrites it. */
export function exampleById(id: string): Record<string, unknown> {
  const path = join(docs, "generated", "examples", `${id}.json`);
  let time = 0;
  try {
    time = statSync(path).mtimeMs;
  } catch {
    throw new Error(`<Example id="${id}">: no docs/examples/${id}.py, or it hasn't run; run "bun run gen"`);
  }
  if (files.get(id)?.time !== time) files.set(id, { time, example: JSON.parse(readFileSync(path, "utf8")) });
  return files.get(id)!.example;
}
