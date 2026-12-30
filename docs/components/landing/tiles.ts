// Nine kinds of chart as patterns, each 300 x 300 and moving with t, in radians.
import { reach, slices } from "./shell";

type Pen = CanvasRenderingContext2D;
type Ink = { night: string; white: string; blue: string; teal: string };
const S = 300, TURN = Math.PI * 2;

function stroke(g: Pen, colour: string, width: number, path: () => void) {
  g.strokeStyle = colour; g.lineWidth = width; g.beginPath(); path(); g.stroke();
}

const TILES: Record<string, [keyof Ink, (g: Pen, c: Ink, t: number) => void]> = {
  pie: ["white", (g, c, t) => {
    let from = -Math.PI / 2;
    [0.38, 0.27, 0.2, 0.15].forEach((part, k) => {
      const to = from + (part + 0.05 * Math.sin(t) * (k % 2 ? -1 : 1)) * TURN;
      g.save(); g.beginPath(); g.moveTo(150, 150); g.arc(150, 150, 122, from, k === 3 ? 1.5 * Math.PI : to); g.clip();
      g.translate(150, 150); g.rotate([0, 90, 45, -45][k] * Math.PI / 180); g.fillStyle = c.night;
      for (let x = -140; x < 140; x += 14) g.fillRect(x, -140, 8, 280);
      g.restore(); from = to;
    });
  }],
  cones: ["night", (g, c, t) => {
    for (let i = 0; i < 9; i++) {
      const x = i % 3 * 100, y = Math.floor(i / 3) * 100, k = (i * 5 + 1) % 4, cx = x + (k === 1 || k === 2 ? 100 : 0), cy = y + (k > 1 ? 100 : 0);
      const cone = g.createConicGradient(k * Math.PI / 2 + Math.sin(t + i) * 0.35, cx, cy);
      ([[0, c.night], [0.06, c.blue], [0.17, c.teal], [0.235, c.white], [0.25, c.white], [0.251, c.night], [1, c.night]] as const).forEach(([at, colour]) => cone.addColorStop(at, colour));
      g.fillStyle = cone; g.fillRect(x, y, 100.5, 100.5);
    }
  }],
  sankey: ["blue", (g, c, t) => {
    const order = [0, 1, 2, 3, 4, 10, 11, 12, 5, 6, 7, 13, 14, 8, 9];
    order.forEach((o, i) => {
      const a = 20 + i * 18.5 + 5 * Math.sin(t + i / 3), b = o * 13.5 + (o > 7 ? 84 : 14) + 9 * Math.sin(t + o / 4);
      const path = () => { g.moveTo(-5, a); g.bezierCurveTo(150, a, 150, b, 305, b); };
      stroke(g, c.blue, 13, path); stroke(g, c.white, 10, path);
    });
  }],
  ridges: ["night", (g, c, t) => {
    for (let j = 0; j < 15; j++) {
      const base = 76 + j * 16, grow = Math.sin((j + 1) / 16 * Math.PI);
      g.beginPath(); g.moveTo(-9, 330);
      for (let x = -9; x <= 309; x += 3) g.lineTo(x, base - grow * (62 * Math.exp(-(((x - 100 - j * 4 - 26 * Math.sin(t)) / 40) ** 2)) + 40 * Math.exp(-(((x - 220 + j * 3) / 28) ** 2)) * (1 + 0.5 * Math.cos(t))));
      g.lineTo(309, 330); g.closePath(); g.fillStyle = c.night; g.fill(); g.strokeStyle = c.white; g.lineWidth = 6; g.stroke();
    }
  }],
  radar: ["white", (g, c, t) => {
    for (let i = 0; i < 8; i++) stroke(g, c.night, 8, () => {
      const r = 20 + i * 15.5;
      for (let a = 0; a < 6; a++) {
        const s = r * (1 - i / 7 * (0.2 + 0.16 * Math.sin(t + a * 2.4))), at = -Math.PI / 2 + a * TURN / 6;
        g[a ? "lineTo" : "moveTo"](150 + Math.cos(at) * s, 150 + Math.sin(at) * s);
      }
      g.closePath();
    });
  }],
  scatter: ["teal", (g, c, t) => {
    g.fillStyle = c.night;
    for (let i = 0; i < 12; i++) for (let j = 0; j < 12; j++) {
      const far = Math.hypot(i - 4 - 3 * Math.cos(t), j - 6.5 - 3 * Math.sin(t));
      g.beginPath(); g.arc(12.5 + i * 25, 12.5 + j * 25, 12 * Math.max(0.08, Math.min(1, 1.15 - far / 8)), 0, TURN); g.fill();
    }
  }],
  area: ["night", (g, c, t) => {
    g.fillStyle = c.white;
    for (let i = 0; i < 20; i++) {
      const y = 145 - 66 * Math.sin(i * 0.38 + t);
      g.fillRect(i * 15, y, 10, 300); g.fillRect(i * 15 + 10, 0, 5, y);
    }
  }],
  heat: ["blue", (g, c, t) => {
    g.fillStyle = c.white;
    for (let i = 0; i < 15; i++) for (let j = 0; j < 10; j++) g.fillRect(i * 20, j * 30, 20 * (0.5 + 0.44 * Math.sin(i * 0.42 + 1 + t) * Math.cos(j * 0.55 - i * 0.12)), 28);
  }],
  rose: ["white", (g, c, t) => {
    g.fillStyle = c.blue; g.strokeStyle = c.white; g.lineWidth = 3;
    for (let i = 0; i < slices; i++) {
      const r = 136 * reach(i) * (1 + 0.1 * Math.sin(t) * Math.sin(t + i)), a = i * TURN / slices - Math.PI / 2, b = a + TURN / slices;
      g.beginPath(); g.arc(138, 152, r, a, b); g.arc(138, 152, 22, b, a, true); g.closePath(); g.fill(); g.stroke();
    }
  }],
};

export function drawTile(canvas: HTMLCanvasElement, t: number) {
  const g = canvas.getContext("2d")!, style = getComputedStyle(canvas), token = (name: string) => style.getPropertyValue(`--nc-${name}`).trim();
  const ink = { night: token("on-teal"), white: token("on-blue"), blue: token("blue"), teal: token("teal") };
  const [paper, draw] = TILES[canvas.dataset.tile!];
  if (canvas.width !== 600) canvas.width = canvas.height = 600;
  g.setTransform(2, 0, 0, 2, 0, 0); g.fillStyle = ink[paper]; g.fillRect(0, 0, S, S);
  draw(g, ink, t);
}
