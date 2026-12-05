// Runs a chart fragment's <script> (stdin) against stub echarts/fzstd/DOM and prints what
// reached ECharts, so tests exercise the real chart.js. Functions print as "[function]".
const vm = require('vm');
const zlib = require('zlib');

const html = require('fs').readFileSync(0, 'utf8');
const script = html.slice(html.indexOf('<script>') + 8, html.lastIndexOf('</script>'));

const result = { options: null, maps: {}, theme: null, error: null, fonts: [] };
const element = { set textContent(text) { result.error = text; } };
const window = {
    'echarts-gl': {},
    fzstd: { decompress: (bytes) => new Uint8Array(zlib.zstdDecompressSync(bytes)) },
    echarts: {
        init: (el, theme) => {
            result.theme = theme;
            return { setOption: (options) => { result.options = options; }, resize() {}, getDataURL: () => '' };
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
    window, document, console, TextDecoder,
    ResizeObserver: class { observe() {} },
    requestAnimationFrame: setImmediate, setTimeout,
};
const codeGeneration = { strings: process.argv[2] !== 'no-eval' };  // as a strict Content Security Policy
Promise.resolve(vm.runInNewContext(script, vm.createContext(context, { codeGeneration }))).then(() => {
    process.stdout.write(JSON.stringify(result, (_, v) => typeof v === 'function' ? '[function]' : v));
});
