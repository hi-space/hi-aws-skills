// Small pure helpers shared by every sim. Everything animated must be a pure
// function of `t` (seconds) so live playback and frame capture match.

export const clamp01 = (x) => Math.min(1, Math.max(0, x));
export const lerp = (a, b, k) => a + (b - a) * k;
export const smooth = (x) => {
  const k = clamp01(x);
  return k * k * (3 - 2 * k);
};
export const easeOutCubic = (x) => 1 - Math.pow(1 - clamp01(x), 3);
export const easeInOutCubic = (x) => {
  const k = clamp01(x);
  return k < 0.5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
};
export const easeOutExpo = (x) => (x >= 1 ? 1 : 1 - Math.pow(2, -10 * clamp01(x)));
export const easeOutBack = (x, s = 1.7) => {
  const k = clamp01(x) - 1;
  return 1 + (s + 1) * k * k * k + s * k * k;
};
/** 0..1 progress of t between t0 and t1, eased. */
export const prog = (t, t0, t1, ease = easeInOutCubic) => ease((t - t0) / (t1 - t0));

/** Seeded PRNG (mulberry32). Same seed → same sequence. */
export const rng = (seed) => {
  let s = seed >>> 0;
  return () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let x = s;
    x = Math.imul(x ^ (x >>> 15), x | 1);
    x ^= x + Math.imul(x ^ (x >>> 7), x | 61);
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  };
};

/** Stateless hash noise in [0,1). */
export const hash = (n) => {
  const x = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};

/** Random unit vector from a PRNG. */
export const randDir = (r) => {
  const u = r() * 2 - 1;
  const a = r() * Math.PI * 2;
  const s = Math.sqrt(1 - u * u);
  return [s * Math.cos(a), u, s * Math.sin(a)];
};

/**
 * Keyframed value: keys = [[t, value], ...] with numbers or arrays of numbers.
 * Eased between keys, held outside.
 */
export const keyed = (keys, t, ease = easeInOutCubic) => {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 0; i < keys.length - 1; i++) {
    const [t0, v0] = keys[i];
    const [t1, v1] = keys[i + 1];
    if (t <= t1) {
      const k = ease((t - t0) / (t1 - t0));
      return Array.isArray(v0) ? v0.map((v, j) => lerp(v, v1[j], k)) : lerp(v0, v1, k);
    }
  }
  return keys[keys.length - 1][1];
};

/**
 * A smooth path through keys = [[t, [numbers]], ...]: monotone cubic, so it passes a key
 * without stopping and never overshoots. For cameras; `keyed` stops at every key.
 */
export const through = (keys) => {
  const n = keys.length;
  const span = keys.slice(1).map(([t], i) => t - keys[i][0]);
  const slope = (i, c) => (keys[i + 1][1][c] - keys[i][1][c]) / span[i];
  const tangents = keys.map(([, v], i) => v.map((_, c) => {
    if (i === 0 || i === n - 1) return 0;
    const a = slope(i - 1, c);
    const b = slope(i, c);
    if (a * b <= 0) return 0;
    const wa = 2 * span[i] + span[i - 1];
    const wb = span[i] + 2 * span[i - 1];
    return (wa + wb) / (wa / a + wb / b);
  }));
  return (t) => {
    if (n === 1) return [...keys[0][1]];
    let i = 0;
    while (i < n - 2 && t > keys[i + 1][0]) i++;
    const u = clamp01((t - keys[i][0]) / span[i]);
    const p0 = (1 + 2 * u) * (1 - u) ** 2;
    const m0 = u * (1 - u) ** 2 * span[i];
    const m1 = u * u * (u - 1) * span[i];
    return keys[i][1].map((v, c) => p0 * v + m0 * tangents[i][c] + (1 - p0) * keys[i + 1][1][c] + m1 * tangents[i + 1][c]);
  };
};

export const fmt = (n, d = 0) =>
  Number(n).toLocaleString('en-US', {minimumFractionDigits: d, maximumFractionDigits: d});
export const pad = (n, w) => String(Math.max(0, Math.floor(n))).padStart(w, '0');

/** Escape plain text before interpolating it into HTML. */
export const esc = (s) =>
  String(s ?? '').replace(/[&<>"']/g, (c) => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'})[c]);

/** Deep merge plain objects; arrays and scalars from `b` replace `a`. */
export const merge = (a, b) => {
  if (!b || typeof b !== 'object' || Array.isArray(b)) return b === undefined ? a : b;
  const out = {...a};
  for (const k of Object.keys(b)) {
    out[k] =
      a && typeof a[k] === 'object' && !Array.isArray(a[k]) && a[k] !== null ? merge(a[k], b[k]) : b[k];
  }
  return out;
};
