// Moves the landing page: the art, the tabs, the looks and the copy buttons. It is imported for what it does, so
// package.json lists it under sideEffects: a build drops it otherwise.
import { url } from "../url";
import { relief } from "./relief";
import { works } from "./works";

const all = <T extends HTMLElement>(selector: string, root: ParentNode = document) => [...root.querySelectorAll<T>(selector)];

for (const canvas of all<HTMLCanvasElement>("[data-art]")) relief(canvas, works[canvas.dataset.art!]());

// Templates: a tab shows its code and its chart. Arrow keys move between tabs, as readers of tabs expect.
const tabs = all('[role="tab"]');
const choose = (chosen: HTMLElement) => {
  for (const tab of tabs) {
    tab.setAttribute("aria-selected", String(tab === chosen));
    tab.tabIndex = tab === chosen ? 0 : -1;
    document.getElementById(tab.getAttribute("aria-controls")!)!.hidden = tab !== chosen;
  }
};
tabs.forEach((tab, i) => {
  tab.addEventListener("click", () => choose(tab));
  tab.addEventListener("keydown", (e) => {
    const by = { ArrowRight: 1, ArrowLeft: -1 }[e.key];
    if (!by) return;
    e.preventDefault();
    const next = tabs[(i + by + tabs.length) % tabs.length];
    choose(next);
    next.focus();
  });
});

// Looks: the same chart again, in the look chosen.
const looks = all("[data-look]");
let drawn: Promise<Record<string, unknown>> | undefined, chosen = false;
const press = (look: string) => {
  looks.forEach((each) => each.setAttribute("aria-pressed", String(each.dataset.look === look)));
  document.querySelector("[data-look-name]")!.textContent = look;
};
/** Until one is chosen, the chart is drawn in the site's own mode. */
const follow = () => { if (!chosen) press(document.documentElement.classList.contains("dark") ? "dark" : "light"); };
new MutationObserver(follow).observe(document.documentElement, { attributes: true, attributeFilter: ["class"] });
follow();
for (const button of looks) button.addEventListener("click", async () => {
  chosen = true;
  press(button.dataset.look!);
  const { look } = button.dataset, themes = await (drawn ??= fetch(url("/nc/looks/landing-looks.json")).then((answer) => answer.json()));
  if (button.getAttribute("aria-pressed") !== "true") return;  // another was pressed meanwhile
  const old = document.querySelector<HTMLElement>(".looks nc-chart")!, next = old.cloneNode() as HTMLElement;
  delete next.dataset.dark;
  next.dataset.chart = JSON.stringify(themes[look!]);
  old.replaceWith(next);
});

// The Showcase's charts keep the size they were laid out for, and are scaled to the page.
const fit = new ResizeObserver((boxes) => {
  for (const { target, contentRect } of boxes) (target as HTMLElement).style.setProperty("--scale", String(contentRect.width / Number((target as HTMLElement).dataset.width)));
});
for (const box of all("[data-width]")) fit.observe(box);

// A chart that zooms with the wheel would catch a reader scrolling past, so the wheel is the page's until a click.
let zoomed: Element | null = null;
const under = (e: Event) => (e.target as Element).closest?.("nc-chart") ?? null;
addEventListener("click", (e) => { zoomed = under(e); });
addEventListener("pointerover", (e) => { if (under(e) !== zoomed) zoomed = null; });
addEventListener("wheel", (e) => { if (under(e) && under(e) !== zoomed) e.stopPropagation(); }, { capture: true, passive: true });

for (const button of all("[data-copy]")) {
  const label = button.querySelector("span")!;
  button.addEventListener("click", async () => {
    await navigator.clipboard.writeText(button.dataset.copy!);
    label.textContent = "Copied";
    setTimeout(() => { label.textContent = "Copy"; }, 1500);
  });
}
