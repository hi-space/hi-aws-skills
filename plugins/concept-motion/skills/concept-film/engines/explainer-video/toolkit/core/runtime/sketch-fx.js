/**
 * concept-film, explainer-video engine · core/runtime/sketch-fx.js
 * Hand-made looks for the stage canvas: chalk and marker strokes, a simple drawn figure, watercolour, paper cut-outs,
 * halftone dots, and photo cards with yarn and pins.
 */

import { clamp, lerp, noise2D, withAlpha } from "./motion.js";

/**
 * A chalk line along the points `[[x, y], ...]`, drawn up to `progress` (0 to 1).
 */
export function drawChalkStroke(ctx, points, progress = 1, opts = {}) {
  if (!points || points.length < 2 || progress <= 0.005) return;
  const { color = "#F8FAFC", width = 4.5, roughness = 2.2, seed = 17, alpha = 0.92 } = opts;

  // Compute total length
  const segLens = [];
  let total = 0;
  for (let i = 1; i < points.length; i++) {
    const d = Math.hypot(points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1]);
    segLens.push(d);
    total += d;
  }
  const targetLen = total * clamp(progress, 0, 1);

  ctx.save();
  ctx.lineCap = "round";
  ctx.lineJoin = "round";

  for (let pass = 0; pass < 3; pass++) {
    ctx.beginPath();
    ctx.strokeStyle = withAlpha(color, alpha * (pass === 0 ? 0.85 : 0.34));
    ctx.lineWidth = width * (pass === 0 ? 1 : 0.65);

    let acc = 0;
    for (let i = 0; i < segLens.length; i++) {
      if (acc >= targetLen) break;
      const [x0, y0] = points[i];
      const [x1, y1] = points[i + 1];
      const seg = segLens[i];
      const frac = clamp((targetLen - acc) / Math.max(0.001, seg), 0, 1);
      const ex = lerp(x0, x1, frac);
      const ey = lerp(y0, y1, frac);

      const steps = Math.max(2, Math.ceil((seg * frac) / 10));
      for (let s = 0; s <= steps; s++) {
        const u = s / steps;
        const px = lerp(x0, ex, u) + noise2D(u * 7.3 + i, pass * 4.1, seed) * roughness;
        const py = lerp(y0, ey, u) + noise2D(pass * 5.9, u * 7.3 + i, seed + 3) * roughness;
        if (i === 0 && s === 0) ctx.moveTo(px, py);
        else ctx.lineTo(px, py);
      }
      acc += seg;
    }
    ctx.stroke();
  }
  ctx.restore();
}

/**
 * Draws a sketchy hand-drawn circle/ellipse with progressive stroke reveal.
 */
export function drawSketchCircle(ctx, cx, cy, rx, ry, progress = 1, opts = {}) {
  const pts = [];
  const steps = 44;
  const seed = opts.seed || 31;
  const wobble = opts.wobble ?? 2.6;
  for (let i = 0; i <= steps; i++) {
    const a = (i / steps) * Math.PI * 2 * 1.06; // slight hand overshoot!
    const jx = noise2D(Math.cos(a) * 2, Math.sin(a) * 2, seed) * wobble;
    const jy = noise2D(Math.sin(a) * 2, Math.cos(a) * 2, seed + 9) * wobble;
    pts.push([cx + Math.cos(a) * rx + jx, cy + Math.sin(a) * ry + jy]);
  }
  if (opts.chalk) {
    drawChalkStroke(ctx, pts, progress, opts);
  } else {
    drawMarkerStroke(ctx, pts, progress, opts);
  }
}

/**
 * A marker line along the points `[[x, y], ...]`, drawn up to `progress` (0 to 1).
 */
export function drawMarkerStroke(ctx, points, progress = 1, opts = {}) {
  if (!points || points.length < 2 || progress <= 0.005) return;
  const { color = "#111827", width = 5, wobble = 1.4, seed = 23, alpha = 0.96 } = opts;

  const segLens = [];
  let total = 0;
  for (let i = 1; i < points.length; i++) {
    const d = Math.hypot(points[i][0] - points[i - 1][0], points[i][1] - points[i - 1][1]);
    segLens.push(d);
    total += d;
  }
  const targetLen = total * clamp(progress, 0, 1);

  ctx.save();
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  ctx.strokeStyle = withAlpha(color, alpha);
  ctx.lineWidth = width;
  ctx.beginPath();

  let acc = 0;
  for (let i = 0; i < segLens.length; i++) {
    if (acc >= targetLen) break;
    const [x0, y0] = points[i];
    const [x1, y1] = points[i + 1];
    const seg = segLens[i];
    const frac = clamp((targetLen - acc) / Math.max(0.001, seg), 0, 1);
    const ex = lerp(x0, x1, frac);
    const ey = lerp(y0, y1, frac);
    const steps = Math.max(2, Math.ceil((seg * frac) / 14));
    for (let s = 0; s <= steps; s++) {
      const u = s / steps;
      const px = lerp(x0, ex, u) + noise2D(u * 4.5 + i, 1.1, seed) * wobble;
      const py = lerp(y0, ey, u) + noise2D(2.3, u * 4.5 + i, seed + 5) * wobble;
      if (i === 0 && s === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    }
    acc += seg;
  }
  ctx.stroke();
  ctx.restore();
}

/**
 * Draws an expressive hand-drawn explainer character (pose: "idea", "point", "confused", "celebrate", "laptop").
 */
export function drawSketchCharacter(ctx, x, y, scale = 1, pose = "point", t = 0, opts = {}) {
  const col = opts.color || "#111827";
  const accent = opts.accent || "#EF4444";
  const chalk = !!opts.chalk;
  const strokeFn = chalk ? drawChalkStroke : drawMarkerStroke;
  const prog = opts.progress ?? 1;
  const bob = Math.sin(t * 3.4) * 3 * scale;

  ctx.save();
  ctx.translate(x, y + bob);

  // Head
  drawSketchCircle(ctx, 0, -68 * scale, 22 * scale, 23 * scale, prog, {
    color: col,
    width: 4.5 * scale,
    chalk,
    seed: 11,
  });

  // Expressive eyes
  if (prog > 0.5) {
    ctx.fillStyle = col;
    ctx.beginPath();
    ctx.arc(-7 * scale, -71 * scale, 2.8 * scale, 0, Math.PI * 2);
    ctx.arc(8 * scale, -71 * scale, 2.8 * scale, 0, Math.PI * 2);
    ctx.fill();
  }

  // Spine
  strokeFn(ctx, [[0, -44 * scale], [-2 * scale, 18 * scale]], prog, { color: col, width: 4.5 * scale, seed: 12 });

  // Legs
  strokeFn(ctx, [[-2 * scale, 18 * scale], [-22 * scale, 72 * scale]], prog, { color: col, width: 4.5 * scale, seed: 13 });
  strokeFn(ctx, [[-2 * scale, 18 * scale], [20 * scale, 72 * scale]], prog, { color: col, width: 4.5 * scale, seed: 14 });

  // Arms by pose
  if (pose === "celebrate") {
    const wave = Math.sin(t * 8) * 8 * scale;
    strokeFn(ctx, [[0, -28 * scale], [-38 * scale, -64 * scale + wave]], prog, { color: col, width: 4.5 * scale, seed: 15 });
    strokeFn(ctx, [[0, -28 * scale], [40 * scale, -66 * scale - wave]], prog, { color: col, width: 4.5 * scale, seed: 16 });
  } else if (pose === "confused") {
    strokeFn(ctx, [[0, -28 * scale], [-28 * scale, 4 * scale]], prog, { color: col, width: 4.5 * scale, seed: 15 });
    strokeFn(ctx, [[0, -28 * scale], [26 * scale, -45 * scale], [14 * scale, -68 * scale]], prog, { color: col, width: 4.5 * scale, seed: 16 });
    if (prog > 0.6) {
      ctx.font = `900 ${Math.round(30 * scale)}px Georgia, serif`;
      ctx.fillStyle = accent;
      ctx.fillText("?", 28 * scale, -84 * scale);
    }
  } else {
    // "point" / "idea"
    strokeFn(ctx, [[0, -28 * scale], [-26 * scale, 8 * scale]], prog, { color: col, width: 4.5 * scale, seed: 15 });
    strokeFn(ctx, [[0, -28 * scale], [48 * scale, -46 * scale]], prog, { color: col, width: 4.5 * scale, seed: 16 });
    if (pose === "idea" && prog > 0.65) {
      // Glowing lightbulb above head
      drawSketchCircle(ctx, 0, -116 * scale, 13 * scale, 15 * scale, 1, { color: accent, width: 3.5 * scale, chalk });
      for (let r = 0; r < 5; r++) {
        const a = -Math.PI + (r / 4) * Math.PI;
        strokeFn(
          ctx,
          [
            [Math.cos(a) * 20 * scale, -116 * scale + Math.sin(a) * 20 * scale],
            [Math.cos(a) * 30 * scale, -116 * scale + Math.sin(a) * 30 * scale],
          ],
          1,
          { color: accent, width: 3 * scale }
        );
      }
    }
  }
  ctx.restore();
}

/**
 * Multi-layered translucent Watercolor / Ink wash pigment cloud with wet organic rim.
 */
export function drawWatercolorWash(ctx, cx, cy, rx, ry, color, opts = {}) {
  const { layers = 4, alpha = 0.16, seed = 55 } = opts;
  ctx.save();
  for (let l = 0; l < layers; l++) {
    ctx.beginPath();
    const pts = 32;
    for (let i = 0; i <= pts; i++) {
      const a = (i / pts) * Math.PI * 2;
      const n = 0.82 + 0.34 * noise2D(Math.cos(a) * 1.8 + l, Math.sin(a) * 1.8, seed + l * 7);
      const px = cx + Math.cos(a) * rx * n * (1 - l * 0.07);
      const py = cy + Math.sin(a) * ry * n * (1 - l * 0.07);
      if (i === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    }
    ctx.closePath();
    ctx.fillStyle = withAlpha(color, alpha);
    ctx.fill();
    if (l === 0) {
      ctx.strokeStyle = withAlpha(color, alpha * 1.65);
      ctx.lineWidth = 1.6;
      ctx.stroke();
    }
  }
  ctx.restore();
}

/**
 * Draws a tactile Papercraft Cutout shape with deep elevation drop-shadow and crisp paper rim highlight.
 */
export function drawPaperCutout(ctx, buildPathFn, opts = {}) {
  const {
    fill = "#F97316",
    elevation = 18,
    shadowColor = "rgba(15, 23, 42, 0.34)",
    rimColor = "rgba(255, 255, 255, 0.42)",
  } = opts;

  ctx.save();
  ctx.shadowColor = shadowColor;
  ctx.shadowBlur = elevation * 1.4;
  ctx.shadowOffsetX = elevation * 0.28;
  ctx.shadowOffsetY = elevation * 0.65;
  ctx.beginPath();
  buildPathFn(ctx);
  ctx.fillStyle = fill;
  ctx.fill();

  ctx.shadowColor = "transparent";
  ctx.strokeStyle = rimColor;
  ctx.lineWidth = 2;
  ctx.stroke();
  ctx.restore();
}

/**
 * A pinned photo card. x, y is its centre; `drawPhotoFn(ctx, w, h)` draws the photo.
 */
export function drawPolaroidCard(stage, x, y, w, h, rotRad, label, drawPhotoFn, opts = {}) {
  const ctx = stage.ctx;
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(rotRad);

  // Drop shadow + thick cream photo paper
  ctx.shadowColor = "rgba(0, 0, 0, 0.52)";
  ctx.shadowBlur = 28;
  ctx.shadowOffsetY = 12;
  ctx.fillStyle = opts.paperColor || "#FAF7F0";
  ctx.fillRect(-w * 0.5, -h * 0.5, w, h);
  ctx.shadowColor = "transparent";

  // Inner dark photo frame
  const pad = 16;
  const bottomBar = 56;
  const pw = w - pad * 2;
  const ph = h - pad - bottomBar;
  const px = -w * 0.5 + pad;
  const py = -h * 0.5 + pad;

  ctx.save();
  ctx.beginPath();
  ctx.rect(px, py, pw, ph);
  ctx.clip();
  ctx.fillStyle = "#18181B";
  ctx.fillRect(px, py, pw, ph);
  if (drawPhotoFn) drawPhotoFn(ctx, px, py, pw, ph);
  ctx.restore();

  // Metallic Red Push-Pin at top center
  const pinY = -h * 0.5 + 10;
  ctx.fillStyle = "rgba(0,0,0,0.35)";
  ctx.beginPath();
  ctx.arc(3, pinY + 5, 10, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = opts.pinColor || "#DC2626";
  ctx.beginPath();
  ctx.arc(0, pinY, 10, 0, Math.PI * 2);
  ctx.fill();
  ctx.fillStyle = "rgba(255,255,255,0.55)";
  ctx.beginPath();
  ctx.arc(-3, pinY - 3, 3.2, 0, Math.PI * 2);
  ctx.fill();

  if (label) {
    stage.drawText(label, 0, h * 0.5 - bottomBar * 0.48, {
      size: opts.labelSize || 21,
      weight: 700,
      family: '"Marker Felt", "Courier New", Georgia, serif',
      color: "#18181B",
      align: "center",
      baseline: "middle",
      maxWidth: w - 28,
      role: "card-label",
    });
  }
  ctx.restore();
}

/**
 * A slightly sagging thread between two pins.
 */
export function drawRedYarn(ctx, x1, y1, x2, y2, progress = 1, opts = {}) {
  if (progress <= 0.01) return;
  const p = clamp(progress, 0, 1);
  const ex = lerp(x1, x2, p);
  const ey = lerp(y1, y2, p);
  const mx = (x1 + ex) * 0.5;
  const my = (y1 + ey) * 0.5 + (opts.sag ?? 26) * p;

  ctx.save();
  ctx.shadowColor = "rgba(0,0,0,0.45)";
  ctx.shadowBlur = 8;
  ctx.shadowOffsetY = 5;
  ctx.strokeStyle = opts.color || "#EF4444";
  ctx.lineWidth = opts.width || 4;
  ctx.lineCap = "round";
  ctx.beginPath();
  ctx.moveTo(x1, y1);
  ctx.quadraticCurveTo(mx, my, ex, ey);
  ctx.stroke();
  ctx.restore();
}

/**
 * Printed halftone dots in a rectangle.
 */
export function drawHalftoneDots(ctx, x, y, w, h, opts = {}) {
  const { spacing = 14, radius = 3.2, color = "rgba(15, 23, 42, 0.14)", angle = 0.26 } = opts;
  ctx.save();
  ctx.beginPath();
  ctx.rect(x, y, w, h);
  ctx.clip();
  ctx.translate(x + w * 0.5, y + h * 0.5);
  ctx.rotate(angle);
  ctx.fillStyle = color;
  const span = Math.hypot(w, h) * 0.6;
  for (let gx = -span; gx <= span; gx += spacing) {
    for (let gy = -span; gy <= span; gy += spacing) {
      ctx.beginPath();
      ctx.arc(gx, gy, radius, 0, Math.PI * 2);
      ctx.fill();
    }
  }
  ctx.restore();
}
