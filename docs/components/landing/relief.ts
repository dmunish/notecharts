// The landing page's art: solid pieces on a flat ground, seen from above in one hard light. works.ts says what each
// picture is made of. WebGL2 by hand, because a picture is one draw call and one more for its shadows.

export type Point = [x: number, y: number];
export type Tone = [r: number, g: number, b: number];
/** A solid. Its outline is two sides with as many points each, both from left to right. */
export type Piece = { sides: [Point[], Point[]]; centre: Point; ring: number; tone: Tone };
export type Work = {
  pieces: Piece[];
  /** How high a piece stands when nobody touches it, by the time in seconds and the screens scrolled past. */
  height: (piece: number, time: number, scrolled: number) => number;
  /** How far the pointer sinks a piece, and how far around it. */
  press: number; reach: number; bevel: number;
  ground: Tone; shade: Tone;
  /** The colour of the piece under the pointer. */
  mark: Tone;
  /** Where the camera and the light stand: turned by yaw, tilted by pitch from straight above. */
  view: { yaw: number; pitch: number }; light: { yaw: number; pitch: number };
  /** Half the width of what the light covers. */
  extent: number;
  /** Where the middle lies in the canvas, from 0 to 1, and how many pixels a unit is. */
  frame: (width: number, height: number) => { x: number; y: number; unit: number };
  /** How far a ring turns at a time, for works whose rings turn. */
  notch?: number;
};

const VERTEX = `#version 300 es
precision highp float;
layout(location=0) in vec3 at; layout(location=1) in vec3 normal; layout(location=2) in vec3 tone; layout(location=3) in float piece;
uniform highp sampler2D state; uniform mat4 view, sun; uniform vec3 mark;
out vec3 facing, colour; out vec4 lit; out float marked;
void main() {
  vec3 s = texelFetch(state, ivec2(int(piece), 0), 0).xyz;
  mat2 turn = mat2(cos(s.y), sin(s.y), -sin(s.y), cos(s.y));
  // at.z is 1 at a piece's foot, else how far below its top the point is, as a negative number.
  vec3 p = vec3(turn * at.xy, at.z > 0.5 ? -0.5 : s.x + at.z);
  facing = vec3(turn * normal.xy, normal.z); colour = mix(tone, mark, s.z); marked = s.z;
  lit = sun * vec4(p + facing * 0.03, 1.0);
  gl_Position = view * vec4(p, 1.0);
}`;
const FRAGMENT = `#version 300 es
precision highp float;
in vec3 facing, colour; in vec4 lit; in float marked;
uniform highp sampler2DShadow depths; uniform vec3 towards, shade; uniform float texel;
out vec4 o;
void main() {
  vec3 at = lit.xyz * 0.5 + 0.5;
  float open = 0.0;
  for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) open += texture(depths, vec3(at.xy + vec2(x, y) * texel, at.z - 0.0008));
  open = mix(open / 9.0, 1.0, marked);  // no shadow falls on the piece under the pointer
  vec3 n = normalize(facing);
  float light = clamp(dot(n, towards) / towards.z, 0.0, 1.0) * open;
  o = vec4(mix(mix(colour, shade, 0.86), colour, light * 0.78 + 0.22 * n.z * n.z), 1.0);
}`;
const NOTHING = `#version 300 es
void main() {}`;

/** A view without perspective, as a matrix. */
function look({ yaw, pitch }: Work["view"], sx: number, sy: number, x: number, y: number, deep: number) {
  const c = Math.cos(yaw), s = Math.sin(yaw), cp = Math.cos(pitch), sp = Math.sin(pitch);
  return new Float32Array([c * sx, s * cp * sy, (s * sp) / deep, 0, -s * sx, c * cp * sy, (c * sp) / deep, 0, 0, sp * sy, -cp / deep, 0, x, y, 0, 1]);
}

/** Every piece as triangles: its top, a narrow bevel that catches the light, and its walls. */
function mesh(work: Work) {
  const out: number[] = [], { bevel } = work;
  const add = ([x, y]: Point, z: number, normal: number[], tone: Tone, piece: number) => out.push(x, y, z, ...normal, ...tone, piece);
  work.pieces.forEach(({ sides: [upper, lower], tone }, piece) => {
    const line = [...upper, ...[...lower].reverse()], count = line.length;
    const outward = line.map((_, i): Point => {
      const a = line[(i + count - 1) % count], b = line[(i + 1) % count], d = Math.hypot(b[0] - a[0], b[1] - a[1]) || 1;
      return [-(b[1] - a[1]) / d, (b[0] - a[0]) / d];
    });
    const inner = line.map(([x, y], i): Point => [x - outward[i][0] * bevel, y - outward[i][1] * bevel]);
    const band = (i: number, j: number, from: Point[], z0: number, to: Point[], z1: number, flat: number, rise: number) => {
      const normal = (k: number) => [outward[k][0] * flat, outward[k][1] * flat, rise];
      for (const [k, line, z] of [[i, from, z0], [j, from, z0], [i, to, z1], [j, from, z0], [j, to, z1], [i, to, z1]] as [number, Point[], number][]) add(line[k], z, normal(k), tone, piece);
    };
    for (let i = 0; i + 1 < upper.length; i++) for (const k of [i, i + 1, count - 1 - i, i + 1, count - 2 - i, count - 1 - i]) add(inner[k], 0, [0, 0, 1], tone, piece);
    for (let i = 0; i < count; i++) {
      const j = (i + 1) % count;
      band(i, j, inner, 0, line, -bevel, Math.SQRT1_2, Math.SQRT1_2);
      band(i, j, line, -bevel, line, 1, 1, 0);
    }
  });
  const far = work.extent * 6;
  for (const [x, y] of [[-1, -1], [1, -1], [-1, 1], [1, -1], [1, 1], [-1, 1]]) add([x * far, y * far], 0, [0, 0, 1], work.ground, work.pieces.length);
  return new Float32Array(out);
}

function program(gl: WebGL2RenderingContext, fragment: string) {
  const made = gl.createProgram()!;
  for (const [kind, source] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, fragment]] as const) {
    const shader = gl.createShader(kind)!;
    gl.shaderSource(shader, source);
    gl.compileShader(shader);
    gl.attachShader(made, shader);
  }
  gl.linkProgram(made);
  if (!gl.getProgramParameter(made, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(made) ?? "the art's shader didn't link");
  return made;
}

const SHADOW = 2048;
const still = matchMedia("(prefers-reduced-motion: reduce)");

/** Draws a work while it is in view. Pieces sink under the pointer, the one it is on changes colour, and a click turns the ring it lands on. */
export function relief(canvas: HTMLCanvasElement, work: Work) {
  const gl = canvas.getContext("webgl2", { antialias: true, alpha: false, powerPreference: "low-power" });
  if (!gl) return;  // the section keeps its colour and its words
  const { pieces } = work, wide = pieces.length + 1;
  const paint = program(gl, FRAGMENT), depth = program(gl, NOTHING);
  const data = mesh(work), corners = data.length / 10;
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
  let offset = 0;
  [3, 3, 3, 1].forEach((size, i) => {
    gl.enableVertexAttribArray(i);
    gl.vertexAttribPointer(i, size, gl.FLOAT, false, 40, offset);
    offset += size * 4;
  });
  gl.enable(gl.DEPTH_TEST);

  // Unit 0 holds every piece's height, angle and how far it has taken the pointer's colour, unit 1 the light's view of the depths.
  const state = new Float32Array(wide * 4), shadows = gl.createTexture(), buffer = gl.createFramebuffer();
  gl.activeTexture(gl.TEXTURE1);
  gl.bindTexture(gl.TEXTURE_2D, shadows);
  gl.texStorage2D(gl.TEXTURE_2D, 1, gl.DEPTH_COMPONENT24, SHADOW, SHADOW);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_COMPARE_MODE, gl.COMPARE_REF_TO_TEXTURE);
  gl.bindFramebuffer(gl.FRAMEBUFFER, buffer);
  gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.DEPTH_ATTACHMENT, gl.TEXTURE_2D, shadows, 0);
  gl.activeTexture(gl.TEXTURE0);
  gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);

  const { yaw, pitch } = work.light, deep = work.extent * 4;
  const sun = look(work.light, 1 / work.extent, 1 / work.extent, 0, 0, deep);
  for (const each of [paint, depth]) {
    gl.useProgram(each);
    gl.uniformMatrix4fv(gl.getUniformLocation(each, "sun"), false, sun);
    gl.uniformMatrix4fv(gl.getUniformLocation(each, "view"), false, sun);
  }
  gl.useProgram(paint);
  gl.uniform1i(gl.getUniformLocation(paint, "depths"), 1);
  gl.uniform1f(gl.getUniformLocation(paint, "texel"), 0.75 / SHADOW);
  gl.uniform3f(gl.getUniformLocation(paint, "towards"), -Math.sin(yaw) * Math.sin(pitch), -Math.cos(yaw) * Math.sin(pitch), Math.cos(pitch));
  gl.uniform3f(gl.getUniformLocation(paint, "shade"), ...work.shade);
  gl.uniform3f(gl.getUniformLocation(paint, "mark"), ...work.mark);
  const view = gl.getUniformLocation(paint, "view");

  let width = 0, height = 0, frame = { x: 0.5, y: 0.5, unit: 1 };
  const resize = () => {
    const ratio = Math.min(devicePixelRatio, 1.5);
    width = canvas.clientWidth;
    height = canvas.clientHeight;
    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(height * ratio);
    frame = work.frame(width, height);
  };

  const heights = pieces.map((_, i) => work.height(i, 0, 0)), speeds = pieces.map(() => 0), glows = pieces.map(() => 0);
  const rings = Array.from({ length: Math.max(...pieces.map((p) => p.ring)) + 1 }, () => ({ angle: 0, speed: 0, goal: 0 }));
  const pointer = { x: 0, y: 0, here: false, down: false, free: false };
  const c = Math.cos(work.view.yaw), s = Math.sin(work.view.yaw), low = Math.cos(work.view.pitch), high = Math.sin(work.view.pitch);
  /** How far the top of a piece is from the pointer on the screen, squared, in units. */
  const away = (i: number) => {
    const { centre: [x, y], ring } = pieces[i], { angle } = rings[ring], ca = Math.cos(angle), sa = Math.sin(angle);
    const tx = x * ca - y * sa, ty = x * sa + y * ca;
    const right = c * tx - s * ty, up = (s * tx + c * ty) * low + heights[i] * high;
    return ((pointer.x - frame.x * width) / frame.unit - right) ** 2 + ((frame.y * height - pointer.y) / frame.unit - up) ** 2;
  };

  const outlines = pieces.map(({ sides: [upper, lower], centre: [x, y] }) => {
    const line = [...upper, ...[...lower].reverse()];
    return { line, wide: Math.max(...line.map((p) => Math.hypot(p[0] - x, p[1] - y))) };
  });
  const within = (line: Point[], x: number, y: number) => {
    let inside = false;
    for (let i = 0, j = line.length - 1; i < line.length; j = i++) {
      const [ax, ay] = line[i], [bx, by] = line[j];
      if (ay > y !== by > y && x < ((bx - ax) * (y - ay)) / (by - ay) + ax) inside = !inside;
    }
    return inside;
  };
  /** The piece seen under the pointer, its walls too: the first one met going down along the line of sight. */
  const under = () => {
    if (!pointer.here || !pointer.free) return -1;
    const right = (pointer.x - frame.x * width) / frame.unit, up = (frame.y * height - pointer.y) / frame.unit;
    for (let z = Math.max(...heights); z > 0; z -= 0.06) {
      const along = (up - z * high) / low, px = c * right + s * along, py = c * along - s * right;
      for (let i = 0; i < pieces.length; i++) {
        if (heights[i] < z) continue;
        const { centre: [x, y], ring } = pieces[i], { angle } = rings[ring], ca = Math.cos(angle), sa = Math.sin(angle);
        const qx = px * ca + py * sa, qy = py * ca - px * sa;
        if (Math.hypot(qx - x, qy - y) < outlines[i].wide && within(outlines[i].line, qx, qy)) return i;
      }
    }
    return -1;
  };

  let time = 0, turned = 0, turns = 0;
  function move(dt: number) {
    const scrolled = -canvas.getBoundingClientRect().top / innerHeight;
    time += dt;
    if (work.notch && time - turned > 2.2) {  // left alone, one ring turns at a time
      turned = time;
      rings[(turns * 5 + 2) % rings.length].goal += work.notch * (turns++ % 2 ? -1 : 1);
    }
    for (const ring of rings) {
      ring.speed += ((ring.goal - ring.angle) * 70 - ring.speed * 9) * dt;
      ring.angle += ring.speed * dt;
    }
    const pressed = pieces.map((_, i) => (pointer.here ? work.press * (pointer.down ? 1.5 : 1) * Math.exp(-away(i) / work.reach ** 2) : 0));
    const marked = under(), step = dt ? 1 - Math.exp(-dt * 16) : 1;
    pieces.forEach(({ ring }, i) => {
      speeds[i] += ((Math.max(0.04, work.height(i, time, scrolled) - pressed[i]) - heights[i]) * 130 - speeds[i] * 13) * dt;
      heights[i] += speeds[i] * dt;
      glows[i] += (Number(i === marked) - glows[i]) * step;
      state.set([Math.max(0.02, heights[i]), rings[ring].angle, glows[i]], i * 4);
    });
  }
  function draw() {
    gl!.texImage2D(gl!.TEXTURE_2D, 0, gl!.RGBA32F, wide, 1, 0, gl!.RGBA, gl!.FLOAT, state);
    gl!.bindFramebuffer(gl!.FRAMEBUFFER, buffer);
    gl!.viewport(0, 0, SHADOW, SHADOW);
    gl!.clear(gl!.DEPTH_BUFFER_BIT);
    gl!.useProgram(depth);
    gl!.drawArrays(gl!.TRIANGLES, 0, corners);
    gl!.bindFramebuffer(gl!.FRAMEBUFFER, null);
    gl!.viewport(0, 0, canvas.width, canvas.height);
    gl!.clear(gl!.DEPTH_BUFFER_BIT);
    gl!.useProgram(paint);
    gl!.uniformMatrix4fv(view, false, look(work.view, (2 * frame.unit) / width, (2 * frame.unit) / height, frame.x * 2 - 1, 1 - frame.y * 2, deep));
    gl!.drawArrays(gl!.TRIANGLES, 0, corners);
  }

  let last = 0, request = 0, seen = false;
  const tick = (now: number) => {
    const dt = Math.min(0.04, (now - last) / 1000) / 2;  // two short steps: a slow frame would shake the springs
    last = now;
    move(dt);
    move(dt);
    draw();
    request = requestAnimationFrame(tick);
  };
  const run = () => {
    cancelAnimationFrame(request);
    if (!seen) return;
    move(0);
    draw();
    last = performance.now();
    if (!still.matches) request = requestAnimationFrame(tick);
  };
  new ResizeObserver(() => { resize(); run(); }).observe(canvas);
  new IntersectionObserver(([entry]) => { seen = entry.isIntersecting; run(); }).observe(canvas);
  still.addEventListener("change", run);

  const area = canvas.parentElement!;
  const place = (e: PointerEvent) => {
    const box = canvas.getBoundingClientRect();
    pointer.x = e.clientX - box.left;
    pointer.y = e.clientY - box.top;
    pointer.here = true;
    pointer.free = !(e.target as HTMLElement).closest("a, button");
    if (still.matches) run();
  };
  area.addEventListener("pointermove", place, { passive: true });
  area.addEventListener("pointerleave", () => { pointer.here = pointer.down = false; if (still.matches) run(); });
  area.addEventListener("pointerdown", (e) => {
    if ((e.target as HTMLElement).closest("a, button")) return;
    place(e);
    pointer.down = true;
    if (!work.notch) return;
    const off = pieces.map((_, i) => away(i)), hit = under();
    rings[pieces[hit < 0 ? off.indexOf(Math.min(...off)) : hit].ring].goal += work.notch;
    turned = time;
  });
  for (const end of ["pointerup", "pointercancel"] as const) area.addEventListener(end, (e) => {
    pointer.down = false;
    if (e.pointerType !== "mouse") pointer.here = false;
  });
}
