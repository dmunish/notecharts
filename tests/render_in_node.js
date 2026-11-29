// Runs a chart's <script> (read from stdin) with stub echarts/fzstd and prints
// what reached setOption/registerMap, so tests exercise the real JS decoder.
const vm = require('vm');
const zlib = require('zlib');

const html = require('fs').readFileSync(0, 'utf8');
const script = html.slice(html.indexOf('<script>') + 8, html.lastIndexOf('</script>'));

const result = { options: null, maps: {} };
const ctx = {
    console, TextDecoder, setInterval, clearInterval,
    document: { getElementById: () => ({}) },
    window: {
        addEventListener() {},
        fzstd: { decompress: (b) => new Uint8Array(zlib.zstdDecompressSync(b)) },
        echarts: {
            init: () => ({ setOption: (o) => { result.options = o; } }),
            registerMap: (name, data) => { result.maps[name] = data; },
        },
    },
};
vm.runInNewContext(script, ctx);
process.stdout.write(JSON.stringify(result));
