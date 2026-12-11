function notecharts(config, payload) {
    'use strict';

    // ── Payload decoding: inverse of notecharts/_codec.py ─────────────────

    const utf8 = new TextDecoder();

    function fromBase64(text) {
        const binary = atob(text), bytes = new Uint8Array(binary.length);
        for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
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

    const twoDigits = Array.from({ length: 60 }, (_, i) => String(i).padStart(2, '0'));

    function dateText(days) {  // YYYY-MM-DD of a day count since 1970 (H. Hinnant's civil_from_days)
        const z = days + 719468, era = Math.floor(z / 146097), doe = z - era * 146097;
        const yoe = Math.floor((doe - Math.floor(doe / 1460) + Math.floor(doe / 36524) - Math.floor(doe / 146096)) / 365);
        const doy = doe - (365 * yoe + Math.floor(yoe / 4) - Math.floor(yoe / 100)), mp = Math.floor((5 * doy + 2) / 153);
        const month = mp < 10 ? mp + 3 : mp - 9, year = yoe + era * 400 + (month <= 2);
        return `${String(year).padStart(4, '0')}-${twoDigits[month]}-${twoDigits[doy - Math.floor((153 * mp + 2) / 5) + 1]}`;
    }

    function timeTexts(counts, unit, suffix) {  // as Python's isoformat() wrote them
        let lastDay = NaN, date = '';
        return counts.map(count => {
            const seconds = unit === 0 ? count * 86400 : unit === 1 ? count : Math.floor(count / 1e6);
            const day = Math.floor(seconds / 86400), s = seconds - day * 86400;
            if (day !== lastDay) { lastDay = day; date = dateText(day); }
            if (unit === 0) return date + suffix;
            const micro = unit === 2 ? count - seconds * 1e6 : 0;
            const text = `${date}T${twoDigits[Math.floor(s / 3600)]}:${twoDigits[Math.floor(s / 60) % 60]}:${twoDigits[s % 60]}`;
            return (micro ? `${text}.${String(micro).padStart(6, '0')}` : text) + suffix;
        });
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
        return timeTexts(readDeltas(r), unit, suffix);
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
        // Assigning a "__proto__" key would set the prototype instead, so only fromEntries is safe there.
        if (!keys || keys.includes('__proto__')) {
            return Array.from({ length: rows }, (_, i) => keys
                ? Object.fromEntries(keys.map((key, c) => [key, columns[c][i]]))
                : columns.map(column => column[i]));
        }
        const table = new Array(rows);
        for (let i = 0; i < rows; i++) {
            const row = {};
            for (let c = 0; c < width; c++) row[keys[c]] = columns[c][i];
            table[i] = row;
        }
        return table;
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

    async function decode(text) {
        const inflated = new Blob([fromBase64(text)]).stream().pipeThrough(new DecompressionStream('deflate-raw'));
        const r = reader(new Uint8Array(await new Response(inflated).arrayBuffer()));
        const javascript = r.byte() === 1;  // only JS values need eval, which a strict CSP forbids
        const source = utf8.decode(r.take(r.uint32()));
        const tree = javascript ? new Function('return ' + source)() : JSON.parse(source);
        const tables = Array.from({ length: r.uvarint() }, () => readTable(r));
        return tables.length ? restoreTables(tree, tables) : tree;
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

    async function loadFonts(fonts) {
        if (!fonts) return;
        const href = fonts.stylesheet;
        if (href && !document.querySelector(`link[href="${href}"]`)) {
            await new Promise(resolve => {  // fonts Google doesn't serve fail here; they may be local
                const link = Object.assign(document.createElement('link'), { rel: 'stylesheet', href });
                link.onload = link.onerror = resolve;
                document.head.appendChild(link);
            });
        }
        // Canvas text never redraws, so every weight must be ready before the first frame.
        await Promise.all(fonts.families.flatMap(f => fonts.weights.map(
            w => document.fonts.load(`${w} 16px "${f}"`).catch(() => null))));
    }

    // ── Exports: a clock that moves only when it is stepped ────────────────

    function stoppedClock() {
        // ECharts animates on requestAnimationFrame and Date, and a timeline plays on setTimeout.
        // Replacing them before ECharts loads makes each frame depend on its time alone: headless
        // Chromium's virtual clock draws no animation frames.
        let now = 0, next = 0, frames = [], timers = [];
        const RealDate = Date, start = RealDate.now();
        window.Date = class extends RealDate {
            constructor(...args) { super(...(args.length ? args : [start + now])); }
            static now() { return start + now; }
        };
        performance.now = () => now;
        window.requestAnimationFrame = callback => (frames.push({ id: ++next, callback }), next);
        window.setTimeout = (callback, ms = 0, ...args) =>
            (timers.push({ id: ++next, at: now + ms, callback: () => callback(...args) }), next);
        window.cancelAnimationFrame = window.clearTimeout = id => {
            frames = frames.filter(frame => frame.id !== id);
            timers = timers.filter(timer => timer.id !== id);
        };
        return function advance(ms) {
            const end = now + ms;
            for (let due; (due = timers.filter(t => t.at <= end).sort((a, b) => a.at - b.at || a.id - b.id)[0]);) {
                timers.splice(timers.indexOf(due), 1);
                now = Math.max(now, due.at);
                due.callback();
            }
            now = end;
            const run = frames;
            frames = [];
            run.forEach(frame => frame.callback(now));
        };
    }

    function recorder(chart, advance, options) {
        // Called before setOption, whose options it may change. The function it returns moves the clock
        // on by ms and returns the frame as a PNG, or null when nothing was drawn since the last one,
        // and whether the chart has finished: nothing drawn (ECharts-GL's autoRotate isn't an ECharts
        // animation), no animation left and, when a timeline plays, its last period reached.
        let drawn = true;
        const timeline = [].concat((options.baseOption || options).timeline || [])[0];
        const playing = timeline && timeline.autoPlay && (timeline.data || []).length > 1;
        // Played once: a bar race's update animation often lasts the whole playInterval, so a looping
        // timeline starts again before its last animation has finished.
        if (playing) timeline.loop = false;
        const last = playing && (timeline.rewind ? 0 : timeline.data.length - 1);
        let index = playing && (timeline.currentIndex || 0);
        chart.on('rendered', () => { drawn = true; });
        chart.on('timelinechanged', event => { index = event.currentIndex; });
        return ms => {
            advance(ms);
            const zr = chart.getZr(), background = zr.getBackgroundColor();
            const changed = drawn, image = changed ? chart.getDataURL({
                type: 'png', excludeComponents: ['toolbox'],
                // most videos have no transparency, which turns black there
                backgroundColor: background && background !== 'transparent' ? background : '#ffffff',
            }) : null;
            drawn = false;
            return { image, done: !changed && zr.animation.isFinished() && index === last };
        };
    }

    // ── Lines without dots, except at isolated points ─────────────────────

    function keepIsolatedDots() {
        // ECharts draws every dot of a line or none, and a point with no neighbour has no line either. With
        // "showSymbol": "isolated", the connected points have no symbol while the series is drawn, and get it
        // back afterwards, because hovering makes its dot from it.
        if (loading.isolated) return;
        loading.isolated = true;
        const eachLine = (ecModel, change) => ecModel.eachSeriesByType('line', series => {
            if (series.get('showSymbol') === 'isolated') change(series.getData(), series);
        });
        window.echarts.registerUpdateLifecycle('series:beforeupdate', ecModel => eachLine(ecModel, (data, series) => {
            const points = data.getLayout('points') || [], symbol = data.getVisual('symbol'), drawn = [];
            for (let i = 0; i < points.length / 2; i++) if (!isNaN(points[2 * i]) && !isNaN(points[2 * i + 1])) drawn.push(i);
            const gap = series.get('connectNulls') ? Infinity : 1;
            drawn.forEach((i, n) => {
                if (!(i - drawn[n - 1] <= gap || drawn[n + 1] - i <= gap)) data.setItemVisual(i, 'symbol', symbol);
            });
            data.setVisual({ symbol: 'none', connectedSymbol: symbol });
        }));
        window.echarts.registerUpdateLifecycle('series:afterupdate', ecModel => eachLine(ecModel, data =>
            data.setVisual('symbol', data.getVisual('connectedSymbol'))));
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
        const turn = setTimeout, advance = config.export && stoppedClock();
        try {
            const fonts = loadFonts(config.fonts);
            await load('echarts');
            await Promise.all(Object.keys(config.libraries).filter(name => name !== 'echarts').map(load));
            const { options, maps } = await decode(payload);
            await fonts;
            for (const [name, geo] of Object.entries(maps)) window.echarts.registerMap(name, geo);

            keepIsolatedDots();
            const existing = window.echarts.getInstanceByDom(el);  // a widget redrawing its chart
            const chart = existing || window.echarts.init(el, config.theme, {
                renderer: config.renderer, devicePixelRatio: config.devicePixelRatio,
            });
            if (config.export && config.export !== 'video') {  // capture the final frame, not one mid-animation
                const base = options.baseOption || options;  // a timeline's options sit under baseOption
                base.animation = false;
                [].concat(base.series || []).forEach(series => { series.animation = false; });
            }
            if (config.export === 'video') window.__notechartsFrame = recorder(chart, advance, options);
            chart.setOption(options, { notMerge: true });
            if (config.export && config.export !== 'video') {
                // ECharts-GL draws on later frames and loads label textures between them.
                for (let frame = 0; frame < 5; frame++) {
                    advance(200);
                    await new Promise(resolve => turn(resolve));
                }
                publish('notecharts-image', chart.getDataURL({ type: config.export, excludeComponents: ['toolbox'] }));
            } else if (!config.export && !existing) {
                // observe() reports the size at once, and a resize ends the entry animation
                let size = `${el.clientWidth}x${el.clientHeight}`;
                new ResizeObserver(() => {
                    const now = `${el.clientWidth}x${el.clientHeight}`;
                    if (now !== size) { size = now; chart.resize(); }
                }).observe(el);
            }
            return chart;
        } catch (error) {
            el.textContent = `notecharts: ${error.message}`;
            if (config.export) publish('notecharts-error', error.message);
            console.error(error);
        }
    }

    return render();
}
