// <nc-chart data-chart='{config, payload}' data-dark='...'>: a chart built at build time by notecharts,
// drawn by notecharts' own chart.js (beside this file, loaded once) when it scrolls near the viewport. In the site's
// dark mode it draws its dark twin, when the look has one. A custom element, so it redraws itself whenever a
// framework puts it back into the page.

let script;
const load = () => (script ??= new Promise((resolve, reject) => {
  const tag = Object.assign(document.createElement('script'), { src: new URL('chart.js', import.meta.url).href, onload: resolve, onerror: reject });
  document.head.append(tag);
}));
const dark = () => document.documentElement.classList.contains('dark');
const seen = new IntersectionObserver((entries) => {
  for (const entry of entries) if (entry.isIntersecting) { seen.unobserve(entry.target); entry.target.draw(); }
}, { rootMargin: '300px' });

class NcChart extends HTMLElement {
  connectedCallback() {
    seen.observe(this);
  }
  disconnectedCallback() {
    seen.unobserve(this);
    this.dispose();
  }
  dispose() {
    const old = this.firstElementChild;
    if (old && window.echarts) window.echarts.getInstanceByDom(old)?.dispose();
    this.replaceChildren();
  }
  async draw() {
    const which = dark() && this.dataset.dark ? 'dark' : 'chart';
    if (this.drawn === which) return;
    await Promise.all([load(), hydrated(this)]);
    this.dispose();
    const { config, payload } = JSON.parse(this.dataset[which]);
    const id = `${config.id}-${which}`;
    const div = Object.assign(document.createElement('div'), { id });
    div.style.cssText = 'width:100%;height:100%';
    this.append(div);
    this.drawn = which;
    window.notecharts({ ...config, id }, JSON.parse(payload)); // the payload is kept as the script's string literal
  }
}

// Content inside a React island is hydrated; drawing first would give React DOM it didn't render. Astro removes
// the island's ssr attribute once hydrated.
function hydrated(element) {
  const island = element.closest('astro-island[ssr]');
  if (!island) return Promise.resolve();
  return new Promise((resolve) => {
    const watch = new MutationObserver(() => {
      if (!island.hasAttribute('ssr')) { watch.disconnect(); resolve(); }
    });
    watch.observe(island, { attributes: true, attributeFilter: ['ssr'] });
  });
}

customElements.define('nc-chart', NcChart);
new MutationObserver(() => {
  for (const chart of document.querySelectorAll('nc-chart')) if (chart.drawn) chart.draw();
}).observe(document.documentElement, { attributes: true, attributeFilter: ['class'] });
