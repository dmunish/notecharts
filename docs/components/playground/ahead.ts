// On every page, what the playground needs before it is opened. Once the page is idle its files are downloaded, so
// opening it costs no download: Pyodide's into the HTTP cache, where jsDelivr lets them stay a year, and ours into the
// store the worker reads. Python itself starts when the reader follows a first link within the site, which keeps the
// document and so the worker. Not on load: it holds 270 MB in every tab, and most tabs are read and closed. A phone does
// neither: 28 MB of mobile data is for the playground's own page to ask for.
import { url } from "../url";

const { connection, deviceMemory = 8 } = navigator as Navigator & {
  connection?: { saveData?: boolean; effectiveType?: string }; deviceMemory?: number; // Chromium's only
};
const frugal = connection?.saveData || /2g/.test(connection?.effectiveType ?? "") || matchMedia("(pointer: coarse)").matches;
const opened = () => document.querySelector(".nc-playground") !== null; // it loads everything itself
const idle = () => new Promise<void>((resolve) => ("requestIdleCallback" in window ? requestIdleCallback(() => resolve()) : setTimeout(resolve, 200)));

async function download() {
  await idle();
  if (opened() || sessionStorage.getItem("nc-prefetched")) return;
  const files = new URL(url("/nc/playground.json"), location.origin);
  const { prefetch, archives, snapshot } = await (await fetch(files, { cache: "no-cache" })).json();
  const kept = await caches.open("nc-python");
  await Promise.all([
    // The same CORS requests the worker makes, so they find these in the cache.
    ...prefetch.map((file: string) => fetch(file, { priority: "low" }).then((r) => r.arrayBuffer())),
    ...[...archives, ...(snapshot ? [snapshot] : [])].map(async (name: string) => {
      const file = new URL(name, files).href;
      if (!(await kept.match(file))) await kept.add(new Request(file, { priority: "low" }));
    }),
  ]);
  sessionStorage.setItem("nc-prefetched", "1");
}

if (!frugal) {
  const downloaded = download().catch(() => undefined); // the playground tries again, and says what failed
  if (deviceMemory >= 8) {
    document.addEventListener("astro:after-swap", async () => {
      await downloaded;
      await idle();
      import("./boot");
    }, { once: true });
  }
}
