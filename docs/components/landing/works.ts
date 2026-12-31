// What the landing page's art is made of. One form, from the logo: a ring cut into eleven steps, wound like a shell.
import type { Piece, Point, Tone, Work } from "./relief";

const TURN = Math.PI * 2, STEPS = 11;

/** A colour from landing.css, as the shader takes it. */
function tone(name: string): Tone {
  const brush = document.createElement("canvas").getContext("2d", { willReadFrequently: true })!;
  brush.fillStyle = getComputedStyle(document.querySelector(".nc-land")!).getPropertyValue(name).trim();
  brush.fillRect(0, 0, 1, 1);
  const [r, g, b] = brush.getImageData(0, 0, 1, 1).data;
  return [r / 255, g / 255, b / 255];
}
const blend = (a: Tone, b: Tone, part: number) => a.map((v, i) => v + (b[i] - v) * part) as Tone;

/** One step of a ring: its straight sides lie `gap` apart from the next step's, and its corners are round. */
function step(from: number, to: number, middle: number, gap: number, round: number): Piece["sides"] {
  const edge = (r: number, out: number): Point[] => {
    const at = (radius: number, side: number, inset: number): Point => {
      const angle = middle + side * (TURN / STEPS / 2 - (gap / 2 + inset) / radius);
      return [Math.sin(angle) * radius, Math.cos(angle) * radius];
    };
    const corner = (i: number, side: number) => {
      const a = (i / 5) * (TURN / 4);
      return at(r - out * round * (1 - Math.sin(a)), side, round * (1 - Math.cos(a)));
    };
    const line = Array.from({ length: 13 }, (_, i) => {
      const side = -1 + (i + 1) / 7, angle = middle + side * (TURN / STEPS / 2 - (gap / 2 + round) / r);
      return [Math.sin(angle) * r, Math.cos(angle) * r] as Point;
    });
    return [...[0, 1, 2, 3, 4, 5].map((i) => corner(i, -1)), ...line, ...[5, 4, 3, 2, 1, 0].map((i) => corner(i, 1))];
  };
  return [edge(to, 1), edge(from, -1)];
}

function shell(colour: (ring: number, step: number) => Tone, rings: number, growth: number): Piece[] {
  return Array.from({ length: rings * STEPS }, (_, i) => {
    const ring = Math.floor(i / STEPS), n = i % STEPS, from = growth ** ring, to = growth ** (ring + 1);
    const middle = ((n + 0.5) / STEPS) * TURN, r = (from + to) / 2;
    return {
      sides: step(from + 0.04, to - 0.04, middle, 0.09, Math.min(0.12, from * 0.07)),
      centre: [Math.sin(middle) * r, Math.cos(middle) * r], ring, tone: colour(ring, n),
    };
  });
}

/** Rows of long blocks, each row cut at its own places. */
function rows(colour: (row: number, block: number) => Tone, count: number, reach: number): Piece[] {
  const pieces: Piece[] = [], corner = 0.12;
  for (let row = 0; row < count; row++) {
    const low = row - count / 2 + 0.045, high = low + 0.91;
    let from = -reach - ((row * 1.7) % 3);
    for (let block = 0; from < reach; block++) {
      const long = [5.6, 2.2, 3.6, 1.2, 7.4][(block + row * 2) % 5], to = from + long - 0.09;
      const edge = (y: number, out: number): Point[] => {
        const bend = [0, 1, 2, 3, 4].map((i) => (i / 4) * (TURN / 4));
        return [...bend.map((a): Point => [from + corner * (1 - Math.cos(a)), y - out * corner * (1 - Math.sin(a))]),
          ...bend.reverse().map((a): Point => [to - corner * (1 - Math.cos(a)), y - out * corner * (1 - Math.sin(a))])];
      };
      pieces.push({ sides: [edge(high, 1), edge(low, -1)], centre: [(from + to) / 2, (low + high) / 2], ring: 0, tone: colour(row, block) });
      from += long;
    }
  }
  return pieces;
}

const growth = 1.34;
/** Heights that wind up the shell as a stair, in a slow swell that scrolling hurries along. */
const stair = (low: number, swell: number) => (piece: number, time: number, scrolled: number) => {
  const wound = piece / STEPS;
  return growth ** wound * (low + swell * Math.sin(wound * TURN * 0.5 - time * 0.35 - scrolled * 3));
};

export const works: Record<string, () => Work> = {
  opening() {
    const blue = tone("--art-blue"), white = tone("--art-white"), night = tone("--art-night"), teal = tone("--art-teal");
    return {
      pieces: shell((ring, n) => (ring === 6 && n === 6 ? teal : white), 8, growth),
      height: stair(0.42, 0.3), press: 2.2, reach: 1.7, bevel: 0.035, ground: blue, mark: teal, shade: blend(blue, night, 0.3),
      view: { yaw: 0.5, pitch: 0.72 }, light: { yaw: 2.2, pitch: 0.85 }, extent: 13, notch: TURN / STEPS,
      frame: (w, h) => (w >= 900 ? { x: 0.8, y: 0.55, unit: Math.min(h / 15.5, w / 28) } : { x: 0.58, y: 0.5, unit: w / 18 }),
    };
  },
  pause() {
    const blue = tone("--art-blue"), white = tone("--art-white"), night = tone("--art-night"), teal = tone("--art-teal");
    const pieces = rows((row, block) => ((row * 7 + block * 3) % 19 === 0 ? teal : (row * 5 + block) % 7 === 0 ? white : blue), 11, 16);
    return {
      pieces,
      height: (i, time, scrolled) => {
        const [x, y] = pieces[i].centre;
        return 1.3 + 1.1 * Math.sin(x * 0.33 + y * 0.5 - time * 0.4 - scrolled * 2) * Math.cos(y * 0.35 + time * 0.13);
      },
      press: 1.8, reach: 2, bevel: 0.035, ground: night, mark: teal, shade: night,
      view: { yaw: -0.6, pitch: 0.75 }, light: { yaw: 1.9, pitch: 0.85 }, extent: 17,
      frame: (w, h) => (w >= 900 ? { x: 0.62, y: 0.16, unit: w / 24 } : { x: 0.5, y: 0.5, unit: w / 12 }),
    };
  },
  closing() {
    const white = tone("--art-white"), night = tone("--art-night"), teal = tone("--art-teal");
    return {
      pieces: shell((ring, n) => (ring === 6 && n === 8 ? white : teal), 9, growth),
      height: stair(0.3, 0.22), press: 2.2, reach: 1.7, bevel: 0.035, ground: night, mark: white, shade: blend(teal, night, 0.85),
      view: { yaw: 2.4, pitch: 0.45 }, light: { yaw: 3.6, pitch: 0.9 }, extent: 17, notch: TURN / STEPS,
      frame: (w, h) => (w >= 900 ? { x: 0.97, y: 0.86, unit: Math.min(h / 15, w / 27) } : { x: 0.85, y: 0.8, unit: w / 17 }),
    };
  },
  relief() {
    const blue = tone("--art-blue"), white = tone("--art-white"), teal = tone("--art-teal");
    const pieces = rows((row, block) => (row === 5 && block === 3 ? teal : white), 14, 13);
    return {
      pieces,
      height: (i, time, scrolled) => {
        const [x, y] = pieces[i].centre;
        return 0.9 + 0.8 * Math.sin(x * 0.5 - y * 0.4 + time * 0.35 + scrolled * 2);
      },
      press: 1.2, reach: 1.6, bevel: 0.035, ground: white, mark: teal, shade: blue,
      view: { yaw: 0.7, pitch: 0.6 }, light: { yaw: 2.6, pitch: 0.9 }, extent: 17,
      frame: (w, h) => ({ x: 0.5, y: 0.55, unit: Math.max(h / 13, w / 13) }),
    };
  },
  ring() {
    const blue = tone("--art-blue"), white = tone("--art-white"), night = tone("--art-night");
    return {
      pieces: shell((ring, n) => (ring === 4 && n === 6 ? white : blue), 6, growth),
      height: stair(0.4, 0.34), press: 1.2, reach: 1, bevel: 0.03, ground: night, mark: tone("--art-teal"), shade: night,
      view: { yaw: -0.4, pitch: 0.68 }, light: { yaw: 1.6, pitch: 0.85 }, extent: 8, notch: TURN / STEPS,
      frame: (w, h) => ({ x: 0.5, y: 0.56, unit: Math.min(h / 9.6, w / 12.5) }),
    };
  },
};
