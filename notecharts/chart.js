function notecharts(config, payload) {
    'use strict';

    // include _codec.js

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
            // Fonts Google doesn't serve fail here; they may be local
            await new Promise(resolve => {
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

    // ── Layout that depends on the drawn width ────────────────────────────

    function fitter(chart) {
        // Called between setOption and the first drawing. The function it returns fits the chart to its
        // width now, by writing into the merged options that ECharts draws from.
        const model = chart.getModel();
        const measure = (text, font) => new window.echarts.graphic.Text({ style: { text, font } }).getBoundingRect();
        const px = size => String(size).endsWith('%') ? parseFloat(size) * chart.getWidth() / 100 : +size || 0;

        // Category names along the bottom. ECharts drops the names that don't fit; every name shows here, on
        // up to three lines or else slanted, while its category is wide enough. Names with numbers in them
        // (dates, years) have an order to read the gaps by, so those are dropped rather than slanted.
        const names = [];
        model.eachComponent('xAxis', axis => {
            const label = axis.option.axisLabel;
            const own = label.rotate || label.width || label.formatter || label.interval !== 'auto';
            if (axis.option.type === 'category' && !own) names.push({ axis, label });
        });
        function fitNames({ axis, label }) {
            const matrix = model.getComponent('matrix'), sides = box => px(box.left) + px(box.right);
            const grid = model.getComponent('grid', axis.option.gridIndex || 0).option;
            let width = chart.getWidth();
            if (matrix) {
                // facet=: the grid is in one of its cells
                const { x, y } = matrix.option;
                width = (width - sides(matrix.option) - (y.show ? y.levelSize : 0)) / (x.length || x.data.length);
            }
            // Where the y axis' labels take their room from the plot, 40 px for them: they aren't drawn yet
            width -= sides(grid) + (grid.outerBoundsMode === 'same' ? 40 : 0);
            const categories = axis.getCategories(), band = width / categories.length, room = band - 6;
            const texts = band < 18 ? [] : categories.map(String), font = axis.getModel('axisLabel').getFont();
            const wraps = texts.length > 0 && texts.every(text => measure(text, font).width <= room * 2.5
                && measure(text.split(/\s+/).join('\n'), font).width <= room);
            const slants = !wraps && !texts.every(text => /\d/.test(text));
            Object.assign(label, {
                interval: wraps || slants ? 0 : 'auto', rotate: slants ? 45 : 0, hideOverlap: true,
                width: wraps ? room : slants ? 140 : undefined, overflow: wraps ? 'break' : 'truncate',
            });
        }
        return () => names.forEach(fitNames);
    }

    // ── Rendering ─────────────────────────────────────────────────────────

    function element() {
        return new Promise(resolve => (function find() {
            const el = document.getElementById(config.id);
            el ? resolve(el) : requestAnimationFrame(find);
        })());
    }

    // Read back by notecharts/_export.py from the DOM dump
    function publish(id, text) {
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
            const { options, maps, theme } = await decode(payload);
            await fonts;
            for (const [name, geo] of Object.entries(maps)) window.echarts.registerMap(name, geo);

            // A widget redrawing its chart
            const existing = window.echarts.getInstanceByDom(el);
            const chart = existing || window.echarts.init(el, theme, {
                renderer: config.renderer, devicePixelRatio: config.devicePixelRatio,
            });
            // Capture the final frame, not one mid-animation
            if (config.export && config.export !== 'video') {
                // A timeline's options sit under baseOption
                const base = options.baseOption || options;
                base.animation = false;
                [].concat(base.series || []).forEach(series => { series.animation = false; });
            }
            if (config.export === 'video') window.__notechartsFrame = recorder(chart, advance, options);
            chart.setOption(options, { notMerge: true, lazyUpdate: true });
            chart.fit = fitter(chart);
            chart.fit();
            // Draws what lazyUpdate put off
            chart.setOption({});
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
                    if (now !== size) { size = now; chart.fit(); chart.resize(); }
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
