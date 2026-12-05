function notecharts(config, payload) {
    'use strict';

    // ── Payload decoding: inverse of notecharts/_codec.py ─────────────────

    const Z85 = '0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ.-:+=^!/*?&<>()[]{}@%$#';
    const Z85_VALUE = Object.fromEntries([...Z85].map((c, i) => [c, i]));
    const utf8 = new TextDecoder();

    function fromZ85(text) {
        const bytes = new Uint8Array(Math.floor(text.length / 5) * 4 + Math.max(text.length % 5 - 1, 0));
        let at = 0;
        for (let i = 0; i < text.length; i += 5) {
            const chunk = text.slice(i, i + 5);
            let n = 0;
            for (const c of chunk) n = n * 85 + Z85_VALUE[c];
            for (let j = chunk.length - 2; j >= 0; j--) bytes[at++] = Math.floor(n / 2 ** (8 * j)) % 256;
        }
        return bytes;
    }

    function reader(bytes) {
        let at = 0;
        const view = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength);
        const r = {
            byte: () => bytes[at++],
            uvarint() {
                let value = 0, scale = 1, b;
                do { b = bytes[at++]; value += (b & 0x7f) * scale; scale *= 128; } while (b & 0x80);
                return value;
            },
            string() { const n = r.uvarint(); at += n; return utf8.decode(bytes.subarray(at - n, at)); },
            float64() { at += 8; return view.getFloat64(at - 8, true); },
            uint32() { at += 4; return view.getUint32(at - 4, true); },
            take(n) { at += n; return bytes.subarray(at - n, at); },
        };
        return r;
    }

    function readDeltas(r) {  // a count, then zigzag-coded differences
        const ints = new Array(r.uvarint());
        for (let i = 0, value = 0; i < ints.length; i++) {
            const z = r.uvarint();
            ints[i] = value += z % 2 ? -(z + 1) / 2 : z / 2;
        }
        return ints;
    }

    function timeText(count, unit) {  // as Python's isoformat() wrote it
        if (unit === 0) return new Date(count * 864e5).toISOString().slice(0, 10);
        const text = new Date(unit === 1 ? count * 1000 : Math.floor(count / 1000)).toISOString().slice(0, 19);
        const micro = unit === 2 ? ((count % 1e6) + 1e6) % 1e6 : 0;
        return micro ? `${text}.${String(micro).padStart(6, '0')}` : text;
    }

    function readValues(r, kind, n) {
        if (kind === 0) {  // integers at a decimal scale
            const scale = 10 ** r.byte();
            return readDeltas(r).map(v => v / scale);
        }
        if (kind === 1) return Array.from({ length: n }, r.float64);
        if (kind === 2) {  // dictionary-coded strings
            const strings = Array.from({ length: r.uvarint() }, r.string);
            return Array.from({ length: n }, () => strings[r.uvarint()]);
        }
        const unit = r.byte(), suffix = r.string();  // ISO timestamps
        return readDeltas(r).map(count => timeText(count, unit) + suffix);
    }

    function readColumn(r, rows) {
        const kind = r.byte(), nulls = new Set(readDeltas(r));
        const values = readValues(r, kind, rows - nulls.size);
        if (!nulls.size) return values;
        let next = 0;
        return Array.from({ length: rows }, (_, i) => nulls.has(i) ? null : values[next++]);
    }

    function readTable(r) {
        const shape = r.byte(), width = r.uvarint();
        const keys = shape === 2 ? Array.from({ length: width }, r.string) : null;
        const rows = r.uvarint();
        const columns = Array.from({ length: width }, () => readColumn(r, rows));
        if (shape === 0) return columns[0];
        return Array.from({ length: rows }, (_, i) => keys
            ? Object.fromEntries(keys.map((key, c) => [key, columns[c][i]]))
            : columns.map(column => column[i]));
    }

    function restoreTables(node, tables) {
        for (const key of Object.keys(node)) {
            const value = node[key];
            const marker = typeof value === 'string' && /^@@C(\d+)@@$/.exec(value);
            if (marker) node[key] = tables[+marker[1]];
            else if (value && typeof value === 'object') restoreTables(value, tables);
        }
        return node;
    }

    function decode(text) {
        const r = reader(window.fzstd.decompress(fromZ85(text)));
        const tree = new Function('return ' + utf8.decode(r.take(r.uint32())))();
        const tables = Array.from({ length: r.uvarint() }, () => readTable(r));
        return restoreTables(tree, tables);
    }

    // ── Libraries and fonts ───────────────────────────────────────────────

    const loading = (window.__notecharts = window.__notecharts || {});

    function load(name) {
        if (window[name]) return Promise.resolve();
        const url = config.libraries[name];
        return (loading[url] = loading[url] || fetchScript(url));
    }

    function fetchScript(url) {
        if (window.define && window.define.amd) {
            // Under RequireJS (classic Jupyter, VS Code) a UMD bundle registers an anonymous
            // AMD module instead of a global, so evaluate it with the AMD/CommonJS names hidden.
            return fetch(url)
                .then(response => response.ok ? response.text() : Promise.reject(new Error(`could not load ${url}`)))
                .then(code => new Function('define', 'module', 'exports', 'require', code).call(window));
        }
        return new Promise((resolve, reject) => {
            const script = document.createElement('script');
            script.src = url;
            script.onload = resolve;
            script.onerror = () => reject(new Error(`could not load ${url}`));
            document.head.appendChild(script);
        });
    }

    const GENERIC_FONTS = new Set(['serif', 'sans-serif', 'monospace', 'cursive', 'fantasy', 'system-ui',
        'ui-serif', 'ui-sans-serif', 'ui-monospace', 'ui-rounded', 'math', 'emoji', 'fangsong',
        'inherit', 'initial', 'unset']);

    function fontFamilies(node, found = new Set()) {
        for (const [key, value] of Object.entries(node)) {
            if (key === 'fontFamily' && typeof value === 'string') {
                value.split(',').map(f => f.trim().replace(/^["']|["']$/g, ''))
                    .filter(f => f && !GENERIC_FONTS.has(f.toLowerCase()))
                    .forEach(f => found.add(f));
            } else if (value && typeof value === 'object') {
                fontFamilies(value, found);
            }
        }
        return found;
    }

    // Google serves the weights a family has from this list and ignores the rest.
    const FONT_WEIGHTS = [300, 400, 500, 600, 700, 800];

    async function loadFonts(...sources) {
        const families = [...fontFamilies(sources)];
        if (!families.length) return;
        const href = 'https://fonts.googleapis.com/css2?display=swap&' + families
            .map(f => `family=${encodeURIComponent(f)}:wght@${FONT_WEIGHTS.join(';')}`).join('&');
        if (!document.querySelector(`link[href="${href}"]`)) {
            await new Promise(resolve => {  // fonts Google doesn't serve fail here; they may be local
                const link = Object.assign(document.createElement('link'), { rel: 'stylesheet', href });
                link.onload = link.onerror = resolve;
                document.head.appendChild(link);
            });
        }
        // Canvas text never redraws, so every weight must be ready before the first frame.
        await Promise.all(families.flatMap(f => FONT_WEIGHTS.map(
            w => document.fonts.load(`${w} 16px "${f}"`).catch(() => null))));
    }

    // ── Rendering ─────────────────────────────────────────────────────────

    function element() {
        return new Promise(resolve => (function find() {
            const el = document.getElementById(config.id);
            el ? resolve(el) : requestAnimationFrame(find);
        })());
    }

    function publish(id, text) {  // read back by notecharts/_export.py from the DOM dump
        const out = Object.assign(document.createElement('pre'), { id, textContent: text });
        document.body.appendChild(out);
    }

    async function render() {
        const el = await element();
        try {
            await load('echarts');
            await Promise.all([load('echarts-gl'), load('fzstd')]);
            const { options, maps } = decode(payload);
            await loadFonts(options, config.theme);
            for (const [name, geo] of Object.entries(maps)) window.echarts.registerMap(name, geo);

            const chart = window.echarts.init(el, config.theme, {
                renderer: config.renderer, devicePixelRatio: config.devicePixelRatio,
            });
            if (config.export) {  // capture the final frame, not one mid-animation
                const base = options.baseOption || options;  // a timeline's options sit under baseOption
                base.animation = false;
                [].concat(base.series || []).forEach(series => { series.animation = false; });
            }
            chart.setOption(options);
            if (config.export) {
                // ECharts-GL draws on later frames and loads label textures asynchronously. Exports
                // run on the headless browser's virtual clock, so this wait costs no real time.
                await new Promise(resolve => setTimeout(resolve, 1000));
                publish('notecharts-image', chart.getDataURL({ type: config.export, excludeComponents: ['toolbox'] }));
            } else {
                new ResizeObserver(() => chart.resize()).observe(el);
            }
        } catch (error) {
            el.textContent = `notecharts: ${error.message}`;
            if (config.export) publish('notecharts-error', error.message);
            console.error(error);
        }
    }

    return render();
}
