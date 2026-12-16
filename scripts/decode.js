// Times decoding each payload with notecharts' own decoder, and fails if a method gives back a
// different tree than plain JSON. Arguments: the manifest payload.py writes, and _codec.js.
const fs = require('fs');
const zlib = require('zlib');
const [manifestPath, codecPath] = process.argv.slice(2);

const source = fs.readFileSync(codecPath, 'utf8');
const start = source.indexOf('const utf8'), end = source.indexOf('async function decode');
if (start < 0 || end < 0) throw new Error('_codec.js no longer has the decoder this benchmark expects');
const { fromBase64, reader, readTable, restoreTables, utf8 } = new Function(
    source.slice(start, end) + 'return { fromBase64, reader, readTable, restoreTables, utf8 };')();

let javascript = false;
const parse = (text, js = javascript) => js ? new Function('return ' + text)() : JSON.parse(text);

function unpack(bytes) {
    const r = reader(bytes);
    const js = r.byte() === 1;
    const tree = parse(utf8.decode(r.take(r.uint32())), js);
    const tables = Array.from({ length: r.uvarint() }, () => readTable(r));
    return tables.length ? restoreTables(tree, tables) : tree;
}

const inflate = text => new Uint8Array(zlib.inflateRawSync(fromBase64(text)));
const unzstd = text => new Uint8Array(zlib.zstdDecompressSync(fromBase64(text)));
const DECODERS = {
    'json': text => parse(text),
    'codec': text => unpack(fromBase64(text)),
    'deflate': text => parse(utf8.decode(inflate(text))),
    'zstd': text => parse(utf8.decode(unzstd(text))),
    'codec+deflate': text => unpack(inflate(text)),
    'codec+zstd': text => unpack(unzstd(text)),
};

function bestMs(fn, arg, budget = 1000, most = 10) {
    const times = [];
    while (times.length < 3 || (times.reduce((a, b) => a + b) < budget && times.length < most)) {
        const t0 = performance.now();
        fn(arg);
        times.push(performance.now() - t0);
    }
    return Math.min(...times);
}

const reference = {}, out = [];
for (const job of JSON.parse(fs.readFileSync(manifestPath, 'utf8'))) {
    javascript = job.javascript;
    const text = fs.readFileSync(job.file, 'utf8'), decode = DECODERS[job.method];
    const tree = JSON.stringify(decode(text));
    if (job.method === 'json') reference[job.label] = tree;
    else if (tree !== reference[job.label]) throw new Error(`${job.method} changed ${job.label}`);
    decode(text);  // let the JIT warm up
    out.push(bestMs(decode, text));
}
process.stdout.write(JSON.stringify(out));
