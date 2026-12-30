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

    // only export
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
    // end

    // only video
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
    // end

    // ── Layout that depends on the drawn width ────────────────────────────

    // only title names pie numbers
    function fitter(chart, options) {
        // Called between setOption and the first drawing. The function it returns fits the chart to its
        // width now, by writing into the merged options that ECharts draws from.
        const model = chart.getModel(), all = (name, use) => model.eachComponent(name, use), fits = [];
        const part = (name, i = 0) => (model.getComponent(name, i) || {}).option;
        const px = size => String(size).endsWith('%') ? parseFloat(size) * chart.getWidth() / 100 : +size || 0;
        const sides = box => px(box.left) + px(box.right);
        // only title names pie
        const typeset = (text, font, width) => {
            const block = new window.echarts.graphic.Text({ style: { text, font, width, overflow: 'break' } });
            const { width: wide, height } = block.getBoundingRect();
            // A broken line can start with the space it broke at
            return { wide, height, lines: block.childrenRef().map(line => line.style.text.trim()) };
        };
        // ECharts spaces lines by the width of a Chinese character, so they overlap where no font has one
        const space = (style, font) => {
            style.lineHeight = style.lineHeight || +(/([\d.]+)px/.exec(font) || [])[1] || typeset('A', font).height;
            return style.lineHeight;
        };
        // end

        // only title
        // A title wraps before the toolbox, or a colour key beside it, and what sits under it moves down by
        // the lines it adds. One the options place or wrap themselves stays as given, and so does a top they
        // state, unless it is the one notecharts gave for a single line (config.bands).
        const title = model.getComponent('title'), given = options.title || {}, style = given.textStyle || {};
        const free = title && title.option.show && !Array.isArray(given) && !style.width && !style.rich
            && !['left', 'right', 'top', 'bottom', 'textAlign'].some(key => key in given);
        const { text, subtext } = free ? title.option : {}, under = [];
        ['legend', 'matrix', 'grid', 'series'].forEach(name => all(name, ({ option }, i) => {
            const { top } = [].concat(options[name] || [])[i] || {};
            const ours = top === undefined || top === (config.bands[name] || config.bands.top);
            if (ours && typeof option.top === 'number') under.push({ option, top: option.top });
        }));
        function fitTitle() {
            const box = title.option, left = px(box.left), tools = part('toolbox'), key = part('visualMap');
            const icons = tools && tools.show ? Object.values(tools.feature).filter(icon => icon.show !== false).length : 0;
            const edge = Math.max(left, icons && px(tools.right) + icons * (tools.itemSize + tools.itemGap),
                // 24 px for the labels at the ends of the key
                key && typeof key.top === 'number' ? px(key.right) + key.itemHeight + 24 : 0);
            const width = chart.getWidth() - edge - (box.left === 'center' ? edge : left);
            let extra = 0;
            [['text', text, 'textStyle'], ['subtext', subtext, 'subtextStyle']].forEach(([key, words, style]) => {
                if (!words) return;
                const font = title.getModel(style).getFont(), { lines } = typeset(words, font, width);
                box[key] = lines.join('\n');
                if (lines.length > 1) extra += (lines.length - 1) * space(box[style], font);
            });
            under.forEach(({ option, top }) => { option.top = top + extra; });
        }
        if (free) fits.push(fitTitle);
        // end

        // only names
        // Category names along the bottom. ECharts drops the names that don't fit; every name shows here, on
        // up to three lines or else slanted, while its category is wide enough. Names with numbers in them
        // (dates, years) have an order to read the gaps by, so those are dropped rather than slanted.
        all('xAxis', axis => {
            const { type, axisLabel: label, gridIndex } = axis.option, grid = part('grid', gridIndex), mode = grid.outerBoundsMode;
            const own = label.rotate || label.width || label.formatter || label.interval !== 'auto';
            if (type === 'category' && !own) fits.push(() => fitNames(axis, label, grid, mode));
        });
        function fitNames(axis, label, grid, mode) {
            const matrix = part('matrix');
            let width = chart.getWidth();
            if (matrix) {
                // facet=: the grid is in one of its cells
                const { x, y } = matrix;
                width = (width - sides(matrix) - (y.show ? y.levelSize : 0)) / (x.length || x.data.length);
            }
            // Where the y axis' labels take their room from the plot, 40 px for them: they aren't drawn yet
            width -= sides(grid) + (mode === 'same' ? 40 : 0);
            const categories = axis.getCategories(), band = width / categories.length, room = band - 6;
            const texts = band < 18 ? [] : categories.map(String), font = axis.getModel('axisLabel').getFont();
            const wide = name => typeset(name, font).wide;
            const wraps = texts.length && texts.every(name => wide(name) <= room * 2.5 && wide(name.replace(/\s+/g, '\n')) <= room);
            const slants = !wraps && !texts.every(name => /\d/.test(name));
            Object.assign(label, {
                interval: wraps || slants ? 0 : 'auto', rotate: slants ? 45 : 0, hideOverlap: true,
                width: wraps ? room : slants ? 140 : undefined, overflow: wraps ? 'break' : 'truncate',
            });
            if (wraps) space(label, font);
            // Slanted names take their room from the plot, not from a legend under it
            grid.outerBoundsMode = slants ? 'same' : mode;
        }
        // end

        // only pie
        // A pie whose labels wrap, as pie()'s do, makes room beside it for each on one line, or for its longest
        // word where that would leave a pie under 30 % of the width.
        all('series', series => {
            const { type, label, radius } = series.option;
            if (type === 'pie' && label.show && label.overflow === 'break' && !label.width) fits.push(() => fitPie(series, radius));
        });
        function fitPie(series, radius) {
            const box = series.option, width = chart.getWidth(), font = series.getModel('label').getFont();
            const labels = series.getRawData().mapArray(i => `${series.getRawData().getName(i)} 88.8%`);
            // Beside the text: its line, the gaps around it and a few pixels for kerning, which ECharts leaves
            // out when it breaks a line. It would break some that fit, so those that fit aren't left to it.
            const left = texts => width - 2 * Math.max(...texts.map(text => typeset(text, font).wide + 40));
            const line = left(labels), least = width * 0.3, fits = line > least;
            const room = fits ? line : Math.max(least, left(labels.map(text => text.replace(/\s+/g, '\n'))));
            const size = Math.min(width, chart.getHeight() - px(box.top) - px(box.bottom)) * parseFloat([].concat(radius).pop()) / 100;
            const fit = r => String(r).endsWith('%') ? parseFloat(r) * Math.min(1, room / size) + '%' : r;
            box.radius = Array.isArray(radius) ? radius.map(fit) : fit(radius);
            Object.assign(box.label, fits ? { overflow: 'truncate', width: undefined }
                : { overflow: 'break', width: (width - Math.min(size, room)) / 2 - 36 });
            if (!fits) space(box.label, font);
        }
        // end

        // only numbers
        // Numbers along the bottom: spaceTicks may drop some, unless the options say how many there are. facet=
        // does, and hides the labels that touch.
        all('xAxis', (axis, i) => {
            const { type, axisLabel: label } = axis.option;
            const { interval, splitNumber } = [].concat((options.baseOption || options).xAxis || [])[i] || {};
            axis.spaced = type === 'value' && !label.rotate && (part('matrix') && label.hideOverlap || (interval || splitNumber) === undefined);
        });
        // end
        return () => fits.forEach(fit => fit());
    }
    // end

    function describe(model) {
        // What a screen reader says: the titles, the kinds of chart, then each series' values, or their ranges
        // past ten. ECharts' own text reads its table out as stored: positions for categories, milliseconds, NaN.
        const kinds = model.getLocaleModel().get(['series', 'typeNames']);
        const { title, grid, matrix } = model.option, { text, subtext } = [].concat(title)[0] || {};
        const say = (value, { type, ordinalMeta }) => type === 'ordinal' ? (ordinalMeta ? ordinalMeta.categories[value] : value)
            : !Number.isFinite(value) ? 'no value'
            : type === 'time' ? window.echarts.time.format(value, '{yyyy}-{MM}-{dd} {HH}:{mm}').replace(' 00:00', '')
            : +value.toPrecision(6);
        const all = model.getSeries(), types = new Set(all.map(one => kinds[one.subType.replace(/3D|custom/, '')] || kinds.chart));
        const values = all.slice(0, 10).map(one => {
            const data = one.getRawData(), count = data.count(), named = one.name.includes('\0') ? '' : one.name;
            const dims = data.dimensions.map(name => data.getDimensionInfo(name)).filter(dim => !dim.isExtraCoord);
            // facet= names its panels in a matrix' cells
            const { coord } = [].concat(grid)[one.option.xAxisIndex] || {};
            const panel = coord && [].concat(matrix?.[0]?.body?.data || []).find(cell => `${cell.coord}` === `${coord}`);
            const items = count > 10 ? [`${count} values`, ...dims.filter(dim => dim.type !== 'ordinal' && !dim.coordDimIndex)
                .map(dim => `${dim.name} ${data.getDataExtent(dim.name).map(value => say(value, dim)).join(' to ')}`)]
                : data.mapArray(i => {
                    const parts = dims.map(dim => say(data.get(dim.name, i), dim)), name = data.getName(i);
                    return [...(name === named || parts.includes(name) ? [] : [name]), ...parts].join(' ').trim();
                });
            return [panel && panel.value, named].filter(Boolean).join(', ') + ': ' + (items.join(', ') || 'no values');
        });
        return [text, subtext, [...types].join(', '), ...values].filter(Boolean).join('. ')
            .replace(/{\w+\|([^}]*)}/g, '$1').replace(/\. : /g, '. ');
    }

    // only numbers
    function spaceTicks() {
        // Where the numbers along the bottom would touch, every 2nd, 4th, 5th or 10th tick is kept, or the
        // two ends, on an axis as long as before. It runs after ECharts lays out the axes, when the ticks and
        // the width are known, and before the marks. Each update makes new scales, with all their ticks.
        window.echarts.registerLayout(999, (model, api) => model.eachComponent('xAxis', ({ axis, spaced, option }) => {
            const { scale, grid } = axis, ticks = scale.getTicks, all = ticks.call(scale).map(tick => tick.value);
            // The first and last gaps can be shorter: an axis may end off its step
            const step = all[2] - all[1], font = axis.getLabelModel().getFont();
            const touch = () => {
                let end = -Infinity, half = 0;
                const labels = axis.getViewLabels().filter(label => label.formattedLabel);
                return labels.length < 2 || labels.some(({ formattedLabel: text, tick }) => {
                    const from = end, room = half + 8;
                    end = axis.dataToCoord(tick.value);
                    half = new window.echarts.graphic.Text({ style: { text, font } }).getBoundingRect().width / 2;
                    return Math.abs(end - from) < room + half;
                });
            };
            if (!spaced || !step || !touch()) return;
            const least = [1, 2, 4, 5, 10, 0].find(times => {
                // 0 is for the two ends
                scale.getTicks = how => ticks.call(scale, how).filter(({ value }) =>
                    Math.abs(value / step - Math.round(value / step / (times || 1)) * (times || 1)) < 1e-6
                    && (times || value === all[0] || value === all[all.length - 1]));
                return !touch();
            });
            if (least === undefined) {
                scale.getTicks = ticks;
                option.axisLabel.hideOverlap = true;
            }
            grid.resize(grid.model, api);
        }));
    }
    // end

    // only labels
    function pickLabelInk() {
        // A label inside a mark (a heatmap's cell, a bar) is black or white, whichever stands out more: at
        // least 4.58:1 on any colour. ECharts picks from three greys by a rougher rule, down to 3:1.
        const echarts = window.echarts, path = Object.getPrototypeOf(echarts.graphic.Rect.prototype);
        const theirs = path.getInsideTextFill;
        path.getInsideTextFill = function () {
            const fill = this.style.fill, color = typeof fill === 'string' && echarts.color.parse(fill);
            // Charts that others drew on the page keep their own
            if (!color || color[3] < 1 || !this.__zr || !this.__zr.notecharts) return theirs.call(this);
            const [r, g, b] = color.map(v => v > 10 ? ((v / 255 + 0.055) / 1.055) ** 2.4 : v / 3294.6);
            return 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.179 ? '#000' : '#fff';
        };
    }
    // end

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
            // Once a page, by the first chart that needs it: they change ECharts itself
            // only labels
            loading.labels = loading.labels || (pickLabelInk(), true);
            // end
            // only numbers
            loading.numbers = loading.numbers || (spaceTicks(), true);
            // end
            for (const [name, geo] of Object.entries(maps)) window.echarts.registerMap(name, geo);

            // A widget redrawing its chart
            const existing = window.echarts.getInstanceByDom(el);
            const chart = existing || window.echarts.init(el, theme, {
                renderer: config.renderer, devicePixelRatio: config.devicePixelRatio,
            });
            // only export
            // Capture the final frame, not one mid-animation
            if (config.export && config.export !== 'video') {
                // A timeline's options sit under baseOption
                const base = options.baseOption || options;
                base.animation = false;
                [].concat(base.series || []).forEach(series => { series.animation = false; });
            }
            // end
            chart.getZr().notecharts = true;
            // only video
            if (config.export === 'video') window.__notechartsFrame = recorder(chart, advance, options);
            // end
            chart.setOption(options, { notMerge: true, lazyUpdate: true });
            const { aria } = chart.getModel().option;
            if (aria.enabled === undefined) aria.enabled = true;
            if (!Object.keys(aria.label || {}).length) aria.label = { description: describe(chart.getModel()) };
            // only title names pie numbers
            chart.fit = fitter(chart, options);
            chart.fit();
            // end
            // Draws what lazyUpdate put off
            chart.setOption({});
            // only export
            if (config.export && config.export !== 'video') {
                // ECharts-GL draws on later frames and loads label textures between them.
                for (let frame = 0; frame < 5; frame++) {
                    advance(200);
                    await new Promise(resolve => turn(resolve));
                }
                publish('notecharts-image', chart.getDataURL({ type: config.export, excludeComponents: ['toolbox'] }));
            }
            // end
            if (!config.export && !existing) {
                // observe() reports the size at once, and a resize ends the entry animation. fit() reads the width
                // off zrender, which would still have the last one.
                let size = `${el.clientWidth}x${el.clientHeight}`;
                new ResizeObserver(() => {
                    const now = `${el.clientWidth}x${el.clientHeight}`;
                    if (now !== size && !chart.isDisposed()) { size = now; if (chart.fit) { chart.getZr().resize(); chart.fit(); } chart.resize(); }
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
