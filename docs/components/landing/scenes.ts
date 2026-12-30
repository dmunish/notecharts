// Moves the landing page. Scrolling sets three numbers a scene, and landing.css turns them into motion: --in wipes it
// over the last scene, --go moves its picture, --pts opens its row of points.
import { surface, type Surface } from "./surfaces";
import { drawTile } from "./tiles";

const page = document.querySelector<HTMLElement>(".nc-land")!;
const still = matchMedia("(prefers-reduced-motion: reduce)");
const roomy = matchMedia("(min-width: 1000px) and (min-height: 620px) and (prefers-reduced-motion: no-preference)");
const clamp = (v: number) => Math.min(1, Math.max(0, v));
const between = (v: number, from: number, to: number) => clamp((v - from) / (to - from));
const all = <T extends HTMLElement>(selector: string, root: ParentNode = page) => [...root.querySelectorAll<T>(selector)];

const pointer = { x: -1e4, y: -1e4, here: 0 };
addEventListener("pointermove", (e) => { if (e.pointerType === "mouse") { pointer.x = e.clientX; pointer.y = e.clientY; pointer.here = 1; } }, { passive: true });
document.documentElement.addEventListener("pointerleave", () => { pointer.here = 0; });

type Scene = { element: HTMLElement; first: boolean; wipes: boolean; at?: number; surface?: Surface; near: number; x: number; y: number; go: number };
const scenes: Scene[] = all("[data-scene]").map((element, i) => {
  const canvas = element.querySelector<HTMLCanvasElement>("[data-surface]");
  return { element, first: i === 0, wipes: element.classList.contains("scene"), surface: canvas ? surface(canvas, canvas.dataset.surface!) : undefined, near: 0, x: 0, y: 0, go: 0 };
});

const looks = all("[data-look]"), formats = all("[data-format]"), tiles = all<HTMLCanvasElement>("[data-tile]");
const look = (i: number) => {
  if (looks[i].getAttribute("aria-pressed") === "true") return;
  looks.forEach((b, k) => b.setAttribute("aria-pressed", String(k === i)));
  page.querySelector("[data-look-name]")!.textContent = looks[i].dataset.look!;
};
const format = (i: number) => {
  formats.forEach((f, k) => f.classList.toggle("on", k === i));
  page.querySelector("[data-format-name]")!.textContent = formats[i].dataset.format!;
};
looks.forEach((b, i) => { b.addEventListener("click", () => look(i)); b.addEventListener("pointerenter", (e) => { if (e.pointerType === "mouse") look(i); }); });
formats.forEach((f, i) => f.addEventListener("pointerenter", () => format(i)));

// A bar under the pointer says its value.
const bars = page.querySelector<HTMLElement>(".bars")!, value = bars.querySelector("output")!, top = bars.querySelector<HTMLElement>(".top")!;
const read = (bar: HTMLElement) => {
  value.textContent = bar.dataset.value!;
  bars.style.setProperty("--x", `${(bar.offsetLeft / bars.clientWidth) * 100}%`);
  value.classList.toggle("flip", bar.offsetLeft < bars.clientWidth / 3);
};
bars.addEventListener("pointerover", (e) => { const bar = (e.target as HTMLElement).closest("i"); if (bar) read(bar); });
bars.addEventListener("pointerleave", () => read(top));

const phases = tiles.map((_, i) => i * 0.7), hovered = new Set<number>();
tiles.forEach((tile, i) => { tile.addEventListener("pointerenter", () => hovered.add(i)); tile.addEventListener("pointerleave", () => hovered.delete(i)); });

const steps = { looks: -1, formats: -1 };
function place(scene: Scene, now: number, moved: number) {
  const { element } = scene, box = element.getBoundingClientRect(), tall = innerHeight;
  const seen = box.bottom > 0 && box.top < tall;
  if (roomy.matches && scene.wipes) {
    const target = (56 - box.top) / tall;
    scene.at = scene.at === undefined || !seen ? target : scene.at + (target - scene.at) * (1 - Math.exp(-moved * 14));  // glides after the wheel
    const at = scene.at, enter = scene.first ? 1 : between(at, 0, 0.6);
    scene.go = scene.first ? between(at, 0, 1.1) : between(at, 0.35, 1.05);
    element.classList.toggle("waiting", enter <= 0);
    element.classList.toggle("wiping", enter > 0 && enter < 1);
    if (!seen) return;
    element.style.setProperty("--in", enter.toFixed(4));
    element.style.setProperty("--go", scene.go.toFixed(4));
    element.style.setProperty("--pts", (1 - (1 - between(at, 0.85, 1.15)) ** 3).toFixed(4));
    // Scrolling steps through the looks and formats; a step only counts when it changes, so a hover stays.
    for (const [name, list, set] of [["looks", looks, look], ["formats", formats, format]] as const) {
      if (element.dataset.scene !== name) continue;
      const step = Math.min(list.length - 1, Math.floor(between(at, 0.6, 1.4) * list.length));
      if (step !== steps[name]) { steps[name] = step; set(step); }
    }
  } else scene.go = element.dataset.scene === "million" ? 1 : 0;
  if (!seen || !scene.surface || element.classList.contains("waiting")) return;
  const next = element.nextElementSibling as HTMLElement | null;
  if (roomy.matches && scene.wipes && next && next.getBoundingClientRect().top < 56 - tall * 0.62) return;  // covered
  const area = scene.surface.canvas.getBoundingClientRect();
  scene.near += (pointer.here - scene.near) * Math.min(1, moved * 5);
  if (scene.near < 0.02) { scene.x = pointer.x - area.left; scene.y = pointer.y - area.top; }
  scene.x += (pointer.x - area.left - scene.x) * Math.min(1, moved * 8); scene.y += (pointer.y - area.top - scene.y) * Math.min(1, moved * 8);
  scene.surface.draw(now, scene.go, scene.x, scene.y, scene.near);
}

let last = 0, frame = 0;
function tick(ms: number) {
  const now = ms / 1000, moved = Math.min(0.05, now - last); last = now;
  for (const scene of scenes) place(scene, now, moved);
  for (const i of hovered) drawTile(tiles[i], (phases[i] += moved * 1.6));
  if (!still.matches) frame = requestAnimationFrame(tick);
}
function layout() {
  cancelAnimationFrame(frame);
  page.classList.toggle("pinned", roomy.matches);
  for (const { element, surface } of scenes) {
    if (!roomy.matches) for (const name of ["--in", "--go", "--pts"]) element.style.removeProperty(name);
    if (!roomy.matches) element.classList.remove("waiting", "wiping");
    surface?.resize();
  }
  tiles.forEach((tile, i) => drawTile(tile, phases[i]));
  read(top);
  frame = requestAnimationFrame(tick);
}
for (const query of [still, roomy]) query.addEventListener("change", layout);
addEventListener("resize", layout);
new MutationObserver(layout).observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });  // light and dark
layout();
document.fonts.load('700 20px "Google Sans"').then(layout);

for (const button of all("[data-copy]")) {
  const label = button.querySelector("span")!;
  button.addEventListener("click", async () => {
    await navigator.clipboard.writeText(button.dataset.copy!);
    label.textContent = "Copied"; setTimeout(() => (label.textContent = "Copy"), 1500);
  });
}
