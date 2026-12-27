// The payload decoder, the inverse of _codec.py. chart.js calls decode(text), and _html.py builds the two
// files into one function, so the same rules hold here: no comment after code, every statement ends with
// a semicolon, and no string spans lines.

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
        // only tables
        string() { const n = r.uvarint(); at += n; return utf8.decode(bytes.subarray(at - n, at)); },
        float64() { at += 8; return view.getFloat64(at - 8, true); },
        // end
        uint32() { at += 4; return view.getUint32(at - 4, true); },
        take(n) { at += n; return bytes.subarray(at - n, at); },
    };
    return r;
}

// only tables
// A count, then zigzag-coded differences
function readDeltas(r) {
    const ints = new Array(r.uvarint());
    for (let i = 0, value = 0; i < ints.length; i++) {
        const z = r.uvarint();
        ints[i] = value += z % 2 ? -(z + 1) / 2 : z / 2;
    }
    return ints;
}

// only times
const twoDigits = Array.from({ length: 60 }, (_, i) => String(i).padStart(2, '0'));

// YYYY-MM-DD of a day count since 1970 (H. Hinnant's civil_from_days)
function dateText(days) {
    const z = days + 719468, era = Math.floor(z / 146097), doe = z - era * 146097;
    const yoe = Math.floor((doe - Math.floor(doe / 1460) + Math.floor(doe / 36524) - Math.floor(doe / 146096)) / 365);
    const doy = doe - (365 * yoe + Math.floor(yoe / 4) - Math.floor(yoe / 100)), mp = Math.floor((5 * doy + 2) / 153);
    const month = mp < 10 ? mp + 3 : mp - 9, year = yoe + era * 400 + (month <= 2);
    return `${String(year).padStart(4, '0')}-${twoDigits[month]}-${twoDigits[doy - Math.floor((153 * mp + 2) / 5) + 1]}`;
}

// As Python's isoformat() wrote them
function timeTexts(counts, unit, suffix) {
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
// end

function readValues(r, kind, n) {
    // Integers at a decimal scale
    if (kind === 0) {
        const scale = 10 ** r.byte();
        return readDeltas(r).map(v => v / scale);
    }
    if (kind === 1) return Array.from({ length: n }, r.float64);
    // Dictionary-coded strings
    if (kind === 2) {
        const strings = Array.from({ length: r.uvarint() }, r.string);
        return Array.from({ length: n }, () => strings[r.uvarint()]);
    }
    // only mixed
    if (kind === 4) return JSON.parse(r.string());
    // end
    // only times
    // ISO timestamps
    const unit = r.byte(), suffix = r.string();
    return timeTexts(readDeltas(r), unit, suffix);
    // end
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

// only maps
// A geometry's coordinates, from the points of all of them and "<start> <points in each line>"
function readLines(text, points) {
    const space = text.indexOf(' ');
    let at = +text.slice(0, space);
    const take = count => Array.isArray(count) ? count.map(take) : points.slice(at, at += count);
    return take(JSON.parse(text.slice(space)));
}
// end

function restoreTables(node, tables) {
    for (const key of Object.keys(node)) {
        const value = node[key];
        const marker = typeof value === 'string' && /^@@C(\d+)@@$/.exec(value);
        // only maps
        if (key === 'coordinates' && /^@@L\d+ /.test(value)) {
            node[key] = readLines(value.slice(3), tables[tables.length - 1]);
            continue;
        }
        // end
        if (marker) node[key] = tables[+marker[1]];
        else if (value && typeof value === 'object') restoreTables(value, tables);
    }
    return node;
}
// end

async function decode(text) {
    const inflated = new Blob([fromBase64(text)]).stream().pipeThrough(new DecompressionStream('deflate-raw'));
    const r = reader(new Uint8Array(await new Response(inflated).arrayBuffer()));
    // Only JS values need eval, which a strict CSP forbids
    const javascript = r.byte() === 1;
    const source = utf8.decode(r.take(r.uint32()));
    const tree = javascript ? new Function('return ' + source)() : JSON.parse(source);
    // only tables
    const tables = Array.from({ length: r.uvarint() }, () => readTable(r));
    if (tables.length) restoreTables(tree, tables);
    // end
    return tree;
}
