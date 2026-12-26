/**
 * concept-film, explainer-video engine · core/runtime/cinema-fx.js
 * 2D effects for the stage canvas: a camera that pushes in and kicks on cuts, spotlight backdrop, dust in the light,
 * a frosted card, a pipe with moving packets, and an exposure flash.
 */

import { TAU, clamp, lerp, Easing, createRng, noise2D, withAlpha } from "./motion.js";

/**
 * A camera for `stage.useCamera(cam, draw)` that pushes in slowly and kicks a little on each cut.
 */
export function computeBeatCamera(t, cutTimes = [3.3, 6.6, 10.0, 13.3, 16.6], opts = {}) {
  const {
    baseZoom = 1.0,
    pushZoom = 0.055,
    punchZoom = 0.045,
    driftX = 10,
    driftY = 7,
    punchShake = 3.5,
    seed = 77,
  } = opts;

  const sorted = [0, ...cutTimes, 999].sort((a, b) => a - b);
  let segStart = 0;
  let segEnd = 5;
  for (let i = 0; i < sorted.length - 1; i++) {
    if (t >= sorted[i] && t < sorted[i + 1]) {
      segStart = sorted[i];
      segEnd = sorted[i + 1];
      break;
    }
  }
  const segDur = Math.max(0.5, Math.min(8.0, segEnd - segStart));
  const segProgress = clamp((t - segStart) / segDur, 0, 1);

  let punch = 0;
  let shake = 0;
  for (const ct of cutTimes) {
    const dt = t - ct;
    if (dt >= -0.02 && dt < 0.28) {
      const k = 1 - clamp(Math.abs(dt) / 0.28, 0, 1);
      punch = Math.max(punch, k * k);
      if (dt >= 0 && dt < 0.16) shake = Math.max(shake, (1 - dt / 0.16) * punchShake);
    }
  }

  const zoom = baseZoom + pushZoom * Easing.easeOutSine(segProgress) + punchZoom * punch;
  const x = noise2D(t * 0.38, 1.7, seed) * driftX;
  const y = noise2D(3.1, t * 0.34, seed + 5) * driftY;
  const angle = noise2D(t * 0.22, 8.4, seed + 11) * 0.0045;

  return { zoom, x, y, angle, shake, t };
}

/**
 * Draws a volumetric dark or tinted studio backdrop with dual radial auroras,
 * overhead spotlight cone, and subtle architectural registration ticks.
 */
export function drawSpotlightBackdrop(ctx, W, H, t, opts = {}) {
  const {
    bgTop = "#060812",
    bgBottom = "#0B1020",
    primaryGlow = "#38BDF8",
    secondaryGlow = "#A855F7",
    glowAlpha = 0.22,
    coneAlpha = 0.10,
    gridSpacing = 64,
    gridAlpha = 0.045,
  } = opts;

  ctx.save();
  const bg = ctx.createLinearGradient(0, 0, 0, H);
  bg.addColorStop(0, bgTop);
  bg.addColorStop(1, bgBottom);
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, W, H);

  // Dual drifting ambient auroras
  const ax = W * (0.32 + 0.08 * Math.sin(t * 0.45));
  const ay = H * (0.34 + 0.06 * Math.cos(t * 0.38));
  const r1 = Math.max(W, H) * 0.56;
  const g1 = ctx.createRadialGradient(ax, ay, 0, ax, ay, r1);
  g1.addColorStop(0, withAlpha(primaryGlow, glowAlpha));
  g1.addColorStop(0.55, withAlpha(primaryGlow, glowAlpha * 0.32));
  g1.addColorStop(1, "rgba(0,0,0,0)");
  ctx.fillStyle = g1;
  ctx.fillRect(0, 0, W, H);

  const bx = W * (0.72 + 0.07 * Math.cos(t * 0.41));
  const by = H * (0.64 + 0.06 * Math.sin(t * 0.33));
  const r2 = Math.max(W, H) * 0.50;
  const g2 = ctx.createRadialGradient(bx, by, 0, bx, by, r2);
  g2.addColorStop(0, withAlpha(secondaryGlow, glowAlpha * 0.85));
  g2.addColorStop(0.55, withAlpha(secondaryGlow, glowAlpha * 0.25));
  g2.addColorStop(1, "rgba(0,0,0,0)");
  ctx.fillStyle = g2;
  ctx.fillRect(0, 0, W, H);

  // Subtle scrolling micro-grid
  if (gridAlpha > 0) {
    ctx.strokeStyle = `rgba(255,255,255,${gridAlpha})`;
    ctx.lineWidth = 1;
    const offY = (t * 14) % gridSpacing;
    ctx.beginPath();
    for (let x = 0; x <= W; x += gridSpacing) {
      ctx.moveTo(x, 0);
      ctx.lineTo(x, H);
    }
    for (let y = -gridSpacing + offY; y <= H; y += gridSpacing) {
      ctx.moveTo(0, y);
      ctx.lineTo(W, y);
    }
    ctx.stroke();
  }

  // Overhead volumetric studio cone
  if (coneAlpha > 0) {
    const cone = ctx.createLinearGradient(W * 0.5, 0, W * 0.5, H * 0.85);
    cone.addColorStop(0, withAlpha("#FFFFFF", coneAlpha));
    cone.addColorStop(1, "rgba(255,255,255,0)");
    ctx.fillStyle = cone;
    ctx.beginPath();
    ctx.moveTo(W * 0.36, 0);
    ctx.lineTo(W * 0.64, 0);
    ctx.lineTo(W * 0.92, H * 0.92);
    ctx.lineTo(W * 0.08, H * 0.92);
    ctx.closePath();
    ctx.fill();
  }
  ctx.restore();
}

const _dustCache = new Map();
/**
 * Renders deterministic 3-depth parallax bokeh & floating studio dust particles.
 */
export function drawBokehDust(ctx, W, H, t, opts = {}) {
  const { count = 34, color = "#BAE6FD", accent = "#FACC15", alpha = 0.35, seed = 901 } = opts;
  const key = `${seed}:${count}`;
  if (!_dustCache.has(key)) {
    const rng = createRng(seed);
    _dustCache.set(
      key,
      Array.from({ length: count }, (_, i) => ({
        u: rng(),
        v: rng(),
        depth: 0.35 + rng() * 0.95,
        r: rng() > 0.84 ? 5.5 + rng() * 9.0 : 1.6 + rng() * 2.8,
        ph: rng() * TAU,
        warm: i % 5 === 0,
      }))
    );
  }
  const pts = _dustCache.get(key);
  ctx.save();
  for (const p of pts) {
    const px = ((p.u * W + Math.sin(t * 0.55 * p.depth + p.ph) * 28 * p.depth) % W + W) % W;
    const py = ((p.v * H - t * 18 * p.depth) % H + H) % H;
    const tw = 0.55 + 0.45 * Math.sin(t * 2.1 + p.ph);
    const col = p.warm ? accent : color;
    if (p.r > 5) {
      const grd = ctx.createRadialGradient(px, py, 0, px, py, p.r * 2.2);
      grd.addColorStop(0, withAlpha(col, alpha * 0.48 * tw));
      grd.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = grd;
      ctx.beginPath();
      ctx.arc(px, py, p.r * 2.2, 0, TAU);
      ctx.fill();
    } else {
      ctx.fillStyle = withAlpha(col, alpha * tw);
      ctx.beginPath();
      ctx.arc(px, py, p.r, 0, TAU);
      ctx.fill();
    }
  }
  ctx.restore();
}

/**
 * Draws a frosted glass card with:
 * - Soft ambient drop shadow
 * - Tinted translucent gradient surface
 * - Optional animated diagonal specular sheen sweep
 * - Crisp 1px top-lit specular border + optional colored accent glow
 */
export function drawLiquidGlassCard(ctx, x, y, w, h, opts = {}) {
  const {
    radius = 22,
    tintTop = "rgba(17, 24, 42, 0.90)",
    tintBottom = "rgba(9, 13, 26, 0.94)",
    accent = "#38BDF8",
    borderAlpha = 0.45,
    shadowBlur = 34,
    shadowAlpha = 0.52,
    sheenTime = null,
    alpha = 1,
    glow = false,
  } = opts;
  if (alpha <= 0.01) return;

  ctx.save();
  ctx.globalAlpha = clamp(alpha, 0, 1);

  // 1. Deep Studio Shadow (+ optional colored rim bloom)
  ctx.shadowColor = glow ? withAlpha(accent, 0.36) : `rgba(0, 0, 0, ${shadowAlpha})`;
  ctx.shadowBlur = shadowBlur;
  ctx.shadowOffsetY = glow ? 0 : 14;

  const surf = ctx.createLinearGradient(x, y, x, y + h);
  surf.addColorStop(0, tintTop);
  surf.addColorStop(1, tintBottom);
  ctx.fillStyle = surf;
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, radius);
  ctx.fill();

  // Reset shadow before clipped sheen & rims
  ctx.shadowColor = "transparent";
  ctx.shadowBlur = 0;
  ctx.shadowOffsetY = 0;

  // 2. Clipped subtle top inner highlight + optional animated sheen sweep
  ctx.save();
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, radius);
  ctx.clip();

  const topGlow = ctx.createLinearGradient(x, y, x, y + Math.min(80, h * 0.45));
  topGlow.addColorStop(0, withAlpha(accent, 0.14));
  topGlow.addColorStop(1, "rgba(255,255,255,0)");
  ctx.fillStyle = topGlow;
  ctx.fillRect(x, y, w, Math.min(80, h * 0.45));

  if (sheenTime !== null) {
    const u = ((sheenTime * 0.42) % 2.2) - 0.6;
    const sx = x + u * w;
    const sheen = ctx.createLinearGradient(sx - 90, y, sx + 90, y + h * 0.6);
    sheen.addColorStop(0, "rgba(255,255,255,0)");
    sheen.addColorStop(0.5, "rgba(255,255,255,0.075)");
    sheen.addColorStop(1, "rgba(255,255,255,0)");
    ctx.fillStyle = sheen;
    ctx.fillRect(x, y, w, h);
  }
  ctx.restore();

  // 3. Specular 1.5px gradient border (bright top-left -> subtle bottom-right)
  const rim = ctx.createLinearGradient(x, y, x + w * 0.6, y + h);
  rim.addColorStop(0, "rgba(255, 255, 255, 0.48)");
  rim.addColorStop(0.38, withAlpha(accent, borderAlpha));
  rim.addColorStop(1, "rgba(255, 255, 255, 0.10)");
  ctx.strokeStyle = rim;
  ctx.lineWidth = 1.6;
  ctx.beginPath();
  ctx.roundRect(x + 0.8, y + 0.8, w - 1.6, h - 1.6, radius);
  ctx.stroke();

  ctx.restore();
}

/**
 * A pipe along the points `[[x, y], ...]` with packets moving through it, for whatever the system passes on.
 */
export function drawEnergyConduit(ctx, points, t, opts = {}) {
  if (!points || points.length < 2) return;
  const {
    color = "#38BDF8",
    width = 3.5,
    pulses = 2,
    speed = 0.55,
    progress = 1,
    alpha = 0.85,
    dashed = false,
  } = opts;
  if (progress <= 0.01 || alpha <= 0.01) return;

  // Build cumulative arc lengths
  const segs = [];
  let totalLen = 0;
  for (let i = 0; i < points.length - 1; i++) {
    const [x0, y0] = points[i];
    const [x1, y1] = points[i + 1];
    const len = Math.hypot(x1 - x0, y1 - y0);
    segs.push({ x0, y0, x1, y1, len, acc: totalLen });
    totalLen += len;
  }
  if (totalLen < 1) return;

  const sampleAt = (u) => {
    const target = clamp(u, 0, 1) * totalLen;
    for (const s of segs) {
      if (target <= s.acc + s.len || s === segs[segs.length - 1]) {
        const f = s.len > 0 ? clamp((target - s.acc) / s.len, 0, 1) : 0;
        return [lerp(s.x0, s.x1, f), lerp(s.y0, s.y1, f)];
      }
    }
    return points[points.length - 1];
  };

  ctx.save();
  ctx.globalAlpha = clamp(alpha, 0, 1);
  ctx.lineCap = "round";
  ctx.lineJoin = "round";

  // Outer soft glow
  ctx.strokeStyle = withAlpha(color, 0.24);
  ctx.lineWidth = width * 3.2;
  ctx.beginPath();
  const steps = Math.max(12, Math.round(32 * progress));
  for (let i = 0; i <= steps; i++) {
    const [px, py] = sampleAt((i / steps) * progress);
    if (i === 0) ctx.moveTo(px, py);
    else ctx.lineTo(px, py);
  }
  ctx.stroke();

  // Core crisp line
  if (dashed) ctx.setLineDash([10, 7]);
  ctx.strokeStyle = withAlpha(color, 0.88);
  ctx.lineWidth = width;
  ctx.stroke();
  ctx.setLineDash([]);

  // Traveling luminous comet orbs
  if (progress > 0.25) {
    for (let k = 0; k < pulses; k++) {
      const u = (((t * speed + k / pulses) % 1) + 1) % 1;
      if (u > progress) continue;
      const [ox, oy] = sampleAt(u);
      const g = ctx.createRadialGradient(ox, oy, 0, ox, oy, width * 4.5);
      g.addColorStop(0, "#FFFFFF");
      g.addColorStop(0.35, color);
      g.addColorStop(1, "rgba(0,0,0,0)");
      ctx.fillStyle = g;
      ctx.beginPath();
      ctx.arc(ox, oy, width * 4.5, 0, TAU);
      ctx.fill();
    }
  }
  ctx.restore();
}

/**
 * A short exposure flash with an edge glow on each cut.
 */
export function drawImpactFlash(stage, t, beatTimes = [], opts = {}) {
  const { color = "#E0F2FE", window = 0.16, strength = 0.34 } = opts;
  const { ctx, W, H } = stage;
  for (const bt of beatTimes) {
    const dt = t - bt;
    if (dt >= 0 && dt < window) {
      const k = Math.pow(1 - dt / window, 2) * strength;
      ctx.save();
      ctx.fillStyle = withAlpha(color, k);
      ctx.fillRect(0, 0, W, H);
      ctx.restore();
    }
  }
}
