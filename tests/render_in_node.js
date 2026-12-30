// Runs a chart fragment's <script> (stdin) against stub echarts/DOM and prints what
// reached ECharts, so tests exercise the real chart.js. Functions print as "[function]".
const vm = require('vm');

const html = require('fs').readFileSync(0, 'utf8');
const script = html.slice(html.indexOf('<script>') + 8, html.lastIndexOf('</script>'));

const result = { options: null, maps: {}, theme: null, error: null, fonts: [], resizes: 0, frames: 0 };
let frames = 0, disposed = false;
const draw = () => { if (++frames < 3) window.requestAnimationFrame(draw); };  // as ECharts-GL does
const element = { clientWidth: 600, clientHeight: 400, set textContent(text) { result.error = text; } };
const window = {
    requestAnimationFrame() {},  // headless, a page may be given no frame before its time is up
    'echarts-gl': {},
    echarts: {
        registerLayout() {}, graphic: { Rect: class extends class {} {} },
        init: (el, theme) => {
            result.theme = theme;
            const nothing = () => {};  // chart.js fits the merged options to the width, which needs ECharts itself
            return { setOption: (options, how) => { how ? result.options = options : window.requestAnimationFrame(draw); },
                     getZr: () => ({ resize() {} }), getModel: () => ({ option: { aria: { label: { description: '' } } }, getComponent: nothing, eachComponent: nothing }),
                     isDisposed: () => disposed, resize() { result.resizes++; }, getDataURL: () => { result.frames = frames; return ''; } };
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
                            observe(el) { this.callback(); el.clientWidth = 500; this.callback();
                                          disposed = true; el.clientWidth = 0; this.callback(); } },  // taken off the page
    requestAnimationFrame: setImmediate, setTimeout, performance: {},
};
const codeGeneration = { strings: process.argv[2] !== 'no-eval' };  // as a strict Content Security Policy
Promise.resolve(vm.runInNewContext(script, vm.createContext(context, { codeGeneration }))).then(() => {
    process.stdout.write(JSON.stringify(result, (_, v) => typeof v === 'function' ? '[function]' : v));
});
