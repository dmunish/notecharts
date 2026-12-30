// The two shaders of the landing page: the shell behind reeded glass, and a million in dots.
import { slices } from "./shell";

const COMMON = `precision highp float;
uniform vec2 size, mouse; uniform float ratio, time, go, near;
uniform vec3 blue, teal, night, white;
// The brand's ramp: night, blue, teal, white.
vec3 ramp(float v) {
  vec3 c = mix(mix(night, blue, 0.3), blue, smoothstep(0.0, 0.34, v));
  c = mix(c, mix(blue, teal, 0.55), smoothstep(0.34, 0.58, v));
  c = mix(c, mix(teal, white, 0.35), smoothstep(0.58, 0.8, v));
  return mix(c, white, smoothstep(0.8, 1.0, v));
}
float hash(vec2 p) { return fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453); }
vec2 here() { return vec2(gl_FragCoord.x, size.y * ratio - gl_FragCoord.y) / ratio; }
`;

const SHELL = `${COMMON}
const float PI = 3.14159265;
void main() {
  vec2 p = here();
  bool wide = size.x > 900.0;
  vec2 centre = wide ? size * vec2(0.79, 0.56) : size * vec2(0.72, 0.83);
  float unit = (wide ? min(size.y * 0.0108, size.x * 0.0066) : size.x * 0.0068) * (1.0 + go * 0.9);
  // Reeded glass: each stripe bends what is behind it. The pointer clears it.
  float pitch = size.x / (wide ? 84.0 : 34.0), rib = fract(p.x / pitch) - 0.5;
  float clear = near * exp(-dot(p - mouse, p - mouse) / (unit * unit * 900.0));
  p.x -= rib * pitch * mix(1.7 + go * 5.0, 0.0, clear);
  vec2 q = (p - centre) / unit;
  float r = length(q), a = mod(atan(q.x, -q.y) + go * 0.7 + 2.0 * PI, 2.0 * PI);
  float turn = a / (2.0 * PI) * ${slices.toFixed(1)}, slice = floor(turn);
  float edge = 70.0 * pow(0.9162, slice), soft = 0.9 / unit;
  float inside = smoothstep(11.5 - soft, 11.5 + soft, r) * (1.0 - smoothstep(edge - soft, edge + soft, r));
  // Each slice is two folds, lit from the pointer, or from a light that drifts round.
  vec2 light = mix(vec2(sin(time * 0.25), -cos(time * 0.25)) * 60.0, (mouse - centre) / unit, near);
  float lit = 0.5 + 0.5 * dot(normalize(q), normalize(light + 0.001));
  float fold = pow(fract(turn * 2.0), mix(2.4, 0.6, lit));
  float v = fold * mix(0.62, 1.0, clamp((r - 11.5) / (edge - 11.5), 0.0, 1.0)) * mix(0.7, 1.08, lit);
  vec3 c = mix(blue, ramp(v), inside);
  gl_FragColor = vec4(c + (hash(floor(gl_FragCoord.xy)) - 0.5) * 0.07 * inside, 1.0);
}`;

const MILLION = `${COMMON}
uniform sampler2D word;
float on(vec2 cell) { return texture2D(word, cell / size).a; }
void main() {
  vec2 p = here(), step = vec2(size.x > 900.0 ? 9.0 : 6.0, 0.0); step.y = step.x * 1.732;
  vec2 one = (floor(p / step) + 0.5) * step, two = (floor(p / step - 0.5) + 1.0) * step;
  vec2 cell = distance(p, one) < distance(p, two) ? one : two;
  float lens = near * exp(-dot(cell - mouse, cell - mouse) / 16000.0);
  float wave = 0.5 + 0.5 * sin(cell.x * 0.006 + cell.y * 0.009 - time * 0.7);
  float lit = on(cell) * smoothstep(0.0, 0.12, go * 1.25 - hash(cell));
  float radius = step.x * (mix(0.05 + 0.06 * wave, mix(0.3, 0.49, wave), lit) + lens * mix(0.2, 0.06, lit));
  float dot_ = smoothstep(radius + 0.6, radius - 0.6, distance(p, cell));
  vec3 colour = mix(white * mix(0.5, 1.0, lens), ramp(0.32 + 0.6 * wave + lens * 0.3), lit);
  gl_FragColor = vec4(mix(night, colour, dot_), 1.0);
}`;

export type Surface = { canvas: HTMLCanvasElement; draw(time: number, go: number, x: number, y: number, near: number): void; resize(): void };

export function surface(canvas: HTMLCanvasElement, name: string): Surface | undefined {
  const gl = canvas.getContext("webgl", { antialias: false, powerPreference: "low-power" });
  if (!gl) return;  // the section's own colour stays
  const program = gl.createProgram()!;
  for (const [type, source] of [[gl.VERTEX_SHADER, "attribute vec2 at; void main() { gl_Position = vec4(at, 0.0, 1.0); }"], [gl.FRAGMENT_SHADER, name === "shell" ? SHELL : MILLION]] as const) {
    const shader = gl.createShader(type)!;
    gl.shaderSource(shader, source); gl.compileShader(shader); gl.attachShader(program, shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) console.error(gl.getShaderInfoLog(shader));
  }
  gl.linkProgram(program); gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  gl.enableVertexAttribArray(0); gl.bindAttribLocation(program, 0, "at"); gl.vertexAttribPointer(gl.getAttribLocation(program, "at"), 2, gl.FLOAT, false, 0, 0);
  const at = (uniform: string) => gl.getUniformLocation(program, uniform);
  const [size, mouse, time, go, near] = ["size", "mouse", "time", "go", "near"].map(at);
  let width = 0, height = 0;

  function word() {  // "1M", as a mask
    const mask = document.createElement("canvas"), pen = mask.getContext("2d")!, wide = width > 900;
    mask.width = width; mask.height = height;
    const tall = wide ? Math.min((height - 390) / 0.71, width * 0.62) : width * 0.62;
    pen.font = `700 ${tall}px "Google Sans"`; pen.letterSpacing = `${-tall * 0.05}px`; pen.textAlign = "right";
    pen.fillText("1M", width - (wide ? 48 : 8), wide ? height - 190 : canvas.parentElement!.querySelector<HTMLElement>(".points")!.offsetTop - 32);
    gl!.bindTexture(gl!.TEXTURE_2D, gl!.createTexture());
    gl!.texImage2D(gl!.TEXTURE_2D, 0, gl!.RGBA, gl!.RGBA, gl!.UNSIGNED_BYTE, mask);
    for (const [key, value] of [[gl!.TEXTURE_MIN_FILTER, gl!.LINEAR], [gl!.TEXTURE_WRAP_S, gl!.CLAMP_TO_EDGE], [gl!.TEXTURE_WRAP_T, gl!.CLAMP_TO_EDGE]]) gl!.texParameteri(gl!.TEXTURE_2D, key, value);
  }
  return {
    canvas,
    resize() {
      width = canvas.clientWidth; height = canvas.clientHeight;
      const ratio = Math.min(devicePixelRatio, 1.5);
      canvas.width = width * ratio; canvas.height = height * ratio;
      gl.viewport(0, 0, canvas.width, canvas.height);
      gl.uniform2f(size, width, height); gl.uniform1f(at("ratio"), canvas.height / height);
      const pen = document.createElement("canvas").getContext("2d", { willReadFrequently: true })!, style = getComputedStyle(canvas);
      for (const [uniform, token] of [["blue", "blue"], ["teal", "teal"], ["night", "on-teal"], ["white", "on-blue"]]) {
        pen.fillStyle = style.getPropertyValue(`--nc-${token}`); pen.fillRect(0, 0, 1, 1);
        const [r, g, b] = pen.getImageData(0, 0, 1, 1).data;
        gl.uniform3f(at(uniform), r / 255, g / 255, b / 255);
      }
      if (name === "million") word();
    },
    draw(now, progress, x, y, close) {
      gl.uniform1f(time, now); gl.uniform1f(go, progress); gl.uniform2f(mouse, x, y); gl.uniform1f(near, close);
      gl.drawArrays(gl.TRIANGLES, 0, 3);
    },
  };
}
