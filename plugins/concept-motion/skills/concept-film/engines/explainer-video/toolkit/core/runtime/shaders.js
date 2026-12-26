/**
 * concept-film, explainer-video engine · core/runtime/shaders.js
 * A full-screen fragment shader behind the stage, driven by the film time.
 */

export const GLSL_PREAMBLE = `
precision highp float;
uniform vec2 u_resolution;
uniform float u_time;
uniform float u_aspect;
uniform vec4 u_params; // custom scene floats (x,y,z,w)
uniform vec3 u_c1;
uniform vec3 u_c2;
uniform vec3 u_c3;

mat2 rot2(float a) {
  float c = cos(a), s = sin(a);
  return mat2(c, -s, s, c);
}

float hash21(vec2 p) {
  p = fract(p * vec2(123.34, 456.21));
  p += dot(p, p + 45.32);
  return fract(p.x * p.y);
}

float noise2(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  float a = hash21(i);
  float b = hash21(i + vec2(1.0, 0.0));
  float c = hash21(i + vec2(0.0, 1.0));
  float d = hash21(i + vec2(1.0, 1.0));
  return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
}

float fbm(vec2 p) {
  float v = 0.0;
  float a = 0.5;
  mat2 m = mat2(1.6, 1.2, -1.2, 1.6);
  for (int i = 0; i < 5; i++) {
    v += a * noise2(p);
    p = m * p;
    a *= 0.5;
  }
  return v;
}
`;

function hexToRgb01(hex) {
  const h = String(hex || "#ffffff").replace("#", "");
  const full = h.length === 3 ? h.split("").map((c) => c + c).join("") : h;
  const n = parseInt(full, 16) || 0;
  return [((n >> 16) & 255) / 255, ((n >> 8) & 255) / 255, (n & 255) / 255];
}

export function createShaderBackdrop(stage, fragBody, opts = {}) {
  const glCanvas = document.createElement("canvas");
  glCanvas.style.width = "100%";
  glCanvas.style.height = "100%";
  glCanvas.style.display = "block";
  stage.glContainer.innerHTML = "";
  stage.glContainer.appendChild(glCanvas);

  const scale = opts.renderScale || 0.75; // crisp + super fast in both live 60fps & headless capture
  const gl =
    glCanvas.getContext("webgl", { preserveDrawingBuffer: true, antialias: false, depth: false }) ||
    glCanvas.getContext("experimental-webgl", { preserveDrawingBuffer: true });

  if (!gl) {
    return {
      render() {},
    };
  }

  const vertSrc = `
    attribute vec2 a_pos;
    void main() {
      gl_Position = vec4(a_pos, 0.0, 1.0);
    }
  `;
  const fragSrc = `${GLSL_PREAMBLE}\n${fragBody}`;

  const compile = (type, src) => {
    const sh = gl.createShader(type);
    gl.shaderSource(sh, src);
    gl.compileShader(sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) {
      console.error("Shader compile error:", gl.getShaderInfoLog(sh));
    }
    return sh;
  };

  const prog = gl.createProgram();
  gl.attachShader(prog, compile(gl.VERTEX_SHADER, vertSrc));
  gl.attachShader(prog, compile(gl.FRAGMENT_SHADER, fragSrc));
  gl.linkProgram(prog);
  gl.useProgram(prog);

  const buf = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, -1, 1, 1, -1, 1, 1]), gl.STATIC_DRAW);

  const aPos = gl.getAttribLocation(prog, "a_pos");
  gl.enableVertexAttribArray(aPos);
  gl.vertexAttribPointer(aPos, 2, gl.FLOAT, false, 0, 0);

  const uRes = gl.getUniformLocation(prog, "u_resolution");
  const uTime = gl.getUniformLocation(prog, "u_time");
  const uAspect = gl.getUniformLocation(prog, "u_aspect");
  const uParams = gl.getUniformLocation(prog, "u_params");
  const uC1 = gl.getUniformLocation(prog, "u_c1");
  const uC2 = gl.getUniformLocation(prog, "u_c2");
  const uC3 = gl.getUniformLocation(prog, "u_c3");

  const syncSize = () => {
    glCanvas.width = Math.max(2, Math.round(stage.W * scale));
    glCanvas.height = Math.max(2, Math.round(stage.H * scale));
    gl.viewport(0, 0, glCanvas.width, glCanvas.height);
  };
  syncSize();
  const prevResize = stage._onResizeHook;
  stage.onResize((w, h, p) => {
    if (prevResize) prevResize(w, h, p);
    syncSize();
  });

  const defC1 = hexToRgb01(opts.c1 || "#38BDF8");
  const defC2 = hexToRgb01(opts.c2 || "#A855F7");
  const defC3 = hexToRgb01(opts.c3 || "#FACC15");

  return {
    gl,
    canvas: glCanvas,
    render(t, uniforms = {}) {
      gl.useProgram(prog);
      gl.viewport(0, 0, glCanvas.width, glCanvas.height);
      gl.uniform2f(uRes, glCanvas.width, glCanvas.height);
      gl.uniform1f(uTime, t);
      gl.uniform1f(uAspect, glCanvas.width / glCanvas.height);
      const p = uniforms.params || [0, 0, 0, 0];
      gl.uniform4f(uParams, p[0] || 0, p[1] || 0, p[2] || 0, p[3] || 0);
      const c1 = uniforms.c1 ? hexToRgb01(uniforms.c1) : defC1;
      const c2 = uniforms.c2 ? hexToRgb01(uniforms.c2) : defC2;
      const c3 = uniforms.c3 ? hexToRgb01(uniforms.c3) : defC3;
      gl.uniform3f(uC1, c1[0], c1[1], c1[2]);
      gl.uniform3f(uC2, c2[0], c2[1], c2[2]);
      gl.uniform3f(uC3, c3[0], c3[1], c3[2]);
      gl.drawArrays(gl.TRIANGLES, 0, 6);
    },
  };
}
