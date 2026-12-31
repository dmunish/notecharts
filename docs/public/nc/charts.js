// <nc-chart data-chart='{config, payload}' data-dark='...'>: a chart built at build time by notecharts,
// drawn by notecharts' own chart.js (beside this file, loaded once) when it scrolls near the viewport. In the site's
// dark mode it draws its dark twin, when the look has one. A custom element, so it redraws itself whenever a
// framework puts it back into the page. Inside hydrated content it waits while it has data-wait: drawing first gave
// React DOM it didn't render, and it threw the page away. The component removes it in an effect, which React runs
// only once hydrated; Astro's ssr attribute went sooner. Its aria-label names the chart from the start: an image until
// it is drawn, then a group around the drawing, whose own label (ECharts') reads out the data. With data-src the chart
// and its dark twin come from that address when it is near.

let script, drawings = 0;
const load = () => (script ??= new Promise((resolve, reject) => {
  const tag = Object.assign(document.createElement('script'), { src: new URL('chart.js', import.meta.url).href, onload: resolve, onerror: reject });
  document.head.append(tag);
}));
const dark = () => document.documentElement.classList.contains('dark');
const seen = new IntersectionObserver((entries) => {
  for (const entry of entries) if (entry.isIntersecting) { seen.unobserve(entry.target); entry.target.near = true; entry.target.draw(); }
}, { rootMargin: '300px' });

class NcChart extends HTMLElement {
  static observedAttributes = ['data-wait'];
  attributeChangedCallback() {
    if (this.near) this.draw();
  }
  connectedCallback() {
    this.setAttribute('role', 'img');
    seen.observe(this);
  }
  disconnectedCallback() {
    seen.unobserve(this);
    this.dispose();
    this.drawn = this.near = undefined;
  }
  dispose() {
    const old = this.firstElementChild;
    if (old && window.echarts) window.echarts.getInstanceByDom(old)?.dispose();
    this.replaceChildren();
  }
  async draw() {
    if (this.dataset.src && !this.dataset.chart) {
      const { chart, dark } = await (this.fetched ??= fetch(this.dataset.src).then((answer) => answer.json()));
      this.dataset.chart = JSON.stringify(chart);
      if (dark) this.dataset.dark = JSON.stringify(dark);
    }
    const which = dark() && this.dataset.dark ? 'dark' : 'chart';
    if (this.drawn === which || this.hasAttribute('data-wait')) return;
    this.drawn = which; // before the await, so a second call meanwhile doesn't draw over this one
    await load();
    this.dispose();
    const { config, payload } = JSON.parse(this.dataset[which]);
    const id = `${config.id}-${++drawings}`; // a page may show one chart twice
    const div = Object.assign(document.createElement('div'), { id });
    div.style.cssText = 'width:100%;height:100%';
    this.append(div);
    this.setAttribute('role', 'group');
    window.notecharts({ ...config, id }, JSON.parse(payload)); // the payload is kept as the script's string literal
  }
}

customElements.define('nc-chart', NcChart);
new MutationObserver(() => {
  for (const chart of document.querySelectorAll('nc-chart')) if (chart.drawn) chart.draw();
}).observe(document.documentElement, { attributes: true, attributeFilter: ['class'] });
