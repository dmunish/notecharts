// Runs a chart fragment's <script> (stdin) against stub echarts/DOM and prints what
// reached ECharts, so tests exercise the real chart.js. Functions print as "[function]".
const vm = require('vm');

const html = require('fs').readFileSync(0, 'utf8');
const script = html.slice(html.indexOf('<script>') + 8, html.lastIndexOf('</script>'));

const result = { options: null, maps: {}, theme: null, error: null, fonts: [], resizes: 0 };
const element = { clientWidth: 600, clientHeight: 400, set textContent(text) { result.error = text; } };
const window = {
    'echarts-gl': {},
    echarts: {
        init: (el, theme) => {
            result.theme = theme;
            return { setOption: (options) => { result.options = options; }, resize() { result.resizes++; }, getDataURL: () => '' };
        },
        registerMap: (name, geo) => { result.maps[name] = geo; },
        getInstanceByDom: () => null,
    },
};
const document = {
    getElementById: () => element,
    createElement: () => ({}),
    querySelector: () => null,
    head: { appendChild: (el) => { result.fonts.push(el.href); el.onload && el.onload(); } },
    body: { appendChild() {} },
    fonts: { load: async () => [] },
};
const context = {
    window, document, console, TextDecoder, Blob, Response, DecompressionStream, atob,
    // As in a browser: observe() reports the current size at once, then each change
    ResizeObserver: class { constructor(callback) { this.callback = callback; }
                            observe(el) { this.callback(); el.clientWidth = 500; this.callback(); } },
    requestAnimationFrame: setImmediate, setTimeout,
};
const codeGeneration = { strings: process.argv[2] !== 'no-eval' };  // as a strict Content Security Policy
Promise.resolve(vm.runInNewContext(script, vm.createContext(context, { codeGeneration }))).then(() => {
    process.stdout.write(JSON.stringify(result, (_, v) => typeof v === 'function' ? '[function]' : v));
});
