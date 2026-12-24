// The playground's Python worker, started by the page's own script before React and the editor load: Python's
// startup is the longest wait, and needs neither.
export const worker = new Worker(new URL("./worker.ts", import.meta.url), { type: "module" });

/** The worker's latest stage, for a component that starts listening after it was posted. */
export let stage: { stage: string; error?: string } = { stage: "idle" };
worker.addEventListener("message", ({ data }) => {
  if (data.stage) stage = data;
});
// A worker whose own script didn't load posts nothing: say so as it would.
worker.addEventListener("error", () => {
  if (stage.stage !== "ready") {
    worker.dispatchEvent(new MessageEvent("message", { data: { stage: "failed", error: "its files didn't load" } }));
  }
});
