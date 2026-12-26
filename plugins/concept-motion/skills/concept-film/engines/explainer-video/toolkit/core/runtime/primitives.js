/**
 * concept-film, explainer-video engine · core/runtime/primitives.js
 * 2D parts for the stage canvas: paper, grids, highlighter, stamp, window frame, charts, a world map with routes and
 * pins, isometric blocks, and flow arrows.
 */

import { clamp, lerp, withAlpha, createRng, Easing, TAU } from "./motion.js";
import { FONT, withFont } from "./font.js";

// ---------------------------------------------------------------------------
// 1. Backdrops, Grids & Atmospheric Post-FX
// ---------------------------------------------------------------------------

export function drawPaperBackground(ctx, W, H, baseColor = "#F5F0E6", speckColor = "#1F1D1A", seed = 101) {
  ctx.save();
  ctx.fillStyle = baseColor;
  ctx.fillRect(0, 0, W, H);

  // Subtle warm radial vignette
  const grad = ctx.createRadialGradient(W * 0.5, H * 0.45, Math.min(W, H) * 0.15, W * 0.5, H * 0.5, Math.max(W, H) * 0.78);
  grad.addColorStop(0, "rgba(255,255,255,0.18)");
  grad.addColorStop(1, "rgba(120,100,72,0.12)");
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, W, H);

  // Deterministic tactile paper fibers & specks
  const rng = createRng(seed);
  ctx.fillStyle = withAlpha(speckColor, 0.045);
  for (let i = 0; i < 380; i++) {
    const x = rng() * W;
    const y = rng() * H;
    const r = 0.6 + rng() * 1.6;
    ctx.fillRect(x, y, r, r);
  }
  ctx.strokeStyle = withAlpha(speckColor, 0.03);
  ctx.lineWidth = 1;
  for (let i = 0; i < 90; i++) {
    const x = rng() * W;
    const y = rng() * H;
    const len = 6 + rng() * 18;
    const ang = rng() * TAU;
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(x + Math.cos(ang) * len, y + Math.sin(ang) * len);
    ctx.stroke();
  }
  ctx.restore();
}

export function drawTechGrid(ctx, W, H, { spacing = 60, minor = "rgba(255,255,255,0.04)", major = "rgba(255,255,255,0.09)", majorEvery = 4, offsetX = 0, offsetY = 0 } = {}) {
  ctx.save();
  ctx.lineWidth = 1;
  const cols = Math.ceil(W / spacing) + 2;
  const rows = Math.ceil(H / spacing) + 2;
  const ox = ((offsetX % spacing) + spacing) % spacing;
  const oy = ((offsetY % spacing) + spacing) % spacing;

  for (let i = -1; i < cols; i++) {
    const x = Math.round(i * spacing + ox) + 0.5;
    ctx.strokeStyle = i % majorEvery === 0 ? major : minor;
    ctx.beginPath();
    ctx.moveTo(x, 0);
    ctx.lineTo(x, H);
    ctx.stroke();
  }
  for (let j = -1; j < rows; j++) {
    const y = Math.round(j * spacing + oy) + 0.5;
    ctx.strokeStyle = j % majorEvery === 0 ? major : minor;
    ctx.beginPath();
    ctx.moveTo(0, y);
    ctx.lineTo(W, y);
    ctx.stroke();
  }
  ctx.restore();
}

export function drawDotGrid(ctx, W, H, { spacing = 44, radius = 1.4, color = "rgba(255,255,255,0.12)" } = {}) {
  ctx.save();
  ctx.fillStyle = color;
  for (let x = spacing * 0.5; x < W; x += spacing) {
    for (let y = spacing * 0.5; y < H; y += spacing) {
      ctx.beginPath();
      ctx.arc(x, y, radius, 0, TAU);
      ctx.fill();
    }
  }
  ctx.restore();
}

export function drawRadialGlow(ctx, cx, cy, radius, color, alpha = 0.25) {
  if (alpha <= 0 || radius <= 0) return;
  ctx.save();
  const g = ctx.createRadialGradient(cx, cy, 0, cx, cy, radius);
  g.addColorStop(0, withAlpha(color, alpha));
  g.addColorStop(0.5, withAlpha(color, alpha * 0.35));
  g.addColorStop(1, withAlpha(color, 0));
  ctx.fillStyle = g;
  ctx.beginPath();
  ctx.arc(cx, cy, radius, 0, TAU);
  ctx.fill();
  ctx.restore();
}

export function drawVignette(ctx, W, H, alpha = 0.42, color = "#000000") {
  ctx.save();
  const g = ctx.createRadialGradient(W * 0.5, H * 0.5, Math.min(W, H) * 0.32, W * 0.5, H * 0.5, Math.hypot(W, H) * 0.56);
  g.addColorStop(0, withAlpha(color, 0));
  g.addColorStop(1, withAlpha(color, alpha));
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, W, H);
  ctx.restore();
}

export function drawScanlines(ctx, W, H, alpha = 0.06, step = 4) {
  ctx.save();
  ctx.fillStyle = `rgba(0, 0, 0, ${alpha})`;
  for (let y = 0; y < H; y += step) {
    ctx.fillRect(0, y, W, 1.5);
  }
  ctx.restore();
}

// ---------------------------------------------------------------------------
// 2. Editorial, Cards, Highlighter & Window Chrome
// ---------------------------------------------------------------------------

export function drawCard(ctx, x, y, w, h, {
  radius = 22,
  fill = "rgba(19, 25, 38, 0.85)",
  stroke = "rgba(255,255,255,0.12)",
  strokeWidth = 1.5,
  shadowBlur = 28,
  shadowY = 12,
  shadowColor = "rgba(0,0,0,0.35)",
  alpha = 1,
  accentTop = null,
} = {}) {
  ctx.save();
  ctx.globalAlpha *= clamp(alpha, 0, 1);
  if (shadowBlur > 0) {
    ctx.shadowBlur = shadowBlur;
    ctx.shadowOffsetY = shadowY;
    ctx.shadowColor = shadowColor;
  }
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, radius);
  ctx.fillStyle = fill;
  ctx.fill();

  ctx.shadowBlur = 0;
  ctx.shadowOffsetY = 0;
  if (stroke && strokeWidth > 0) {
    ctx.strokeStyle = stroke;
    ctx.lineWidth = strokeWidth;
    ctx.stroke();
  }

  if (accentTop) {
    ctx.save();
    ctx.clip();
    ctx.fillStyle = accentTop;
    ctx.fillRect(x, y, w, 5);
    ctx.restore();
  }
  ctx.restore();
}

export function drawRippedPaperCard(ctx, x, y, w, h, {
  fill = "#FFFDF8",
  stroke = "rgba(25,23,20,0.14)",
  shadowColor = "rgba(20,18,14,0.18)",
  seed = 19,
  jag = 6,
  alpha = 1,
} = {}) {
  const rng = createRng(seed);
  ctx.save();
  ctx.globalAlpha *= clamp(alpha, 0, 1);
  ctx.shadowBlur = 24;
  ctx.shadowOffsetY = 10;
  ctx.shadowColor = shadowColor;

  ctx.beginPath();
  ctx.moveTo(x, y);
  // Top clean edge, bottom & right organic torn edge
  const stepsX = Math.max(8, Math.floor(w / 22));
  for (let i = 1; i <= stepsX; i++) {
    const px = x + (i / stepsX) * w;
    const py = y + (rng() - 0.5) * (jag * 0.45);
    ctx.lineTo(px, py);
  }
  const stepsY = Math.max(6, Math.floor(h / 22));
  for (let j = 1; j <= stepsY; j++) {
    const px = x + w + (rng() - 0.5) * (jag * 0.6);
    const py = y + (j / stepsY) * h;
    ctx.lineTo(px, py);
  }
  for (let i = stepsX - 1; i >= 0; i--) {
    const px = x + (i / stepsX) * w;
    const py = y + h + (rng() - 0.5) * jag;
    ctx.lineTo(px, py);
  }
  ctx.closePath();

  ctx.fillStyle = fill;
  ctx.fill();
  ctx.shadowBlur = 0;
  ctx.shadowOffsetY = 0;
  if (stroke) {
    ctx.strokeStyle = stroke;
    ctx.lineWidth = 1.4;
    ctx.stroke();
  }
  ctx.restore();
}

export function drawHighlighter(ctx, x, y, w, h, progress = 1, color = "#FDE047", alpha = 0.68) {
  const p = clamp(progress, 0, 1);
  if (p <= 0.005) return;
  const curW = w * Easing.easeOutQuart(p);
  ctx.save();
  ctx.globalAlpha *= alpha;
  ctx.fillStyle = color;
  ctx.beginPath();
  ctx.moveTo(x + 4, y + 2);
  ctx.lineTo(x + curW, y);
  ctx.lineTo(x + curW - 5, y + h);
  ctx.lineTo(x, y + h - 2);
  ctx.closePath();
  ctx.fill();
  ctx.restore();
}

export function drawWindowChrome(ctx, stage, x, y, w, h, {
  title = "terminal — zsh",
  dark = true,
  radius = 18,
  alpha = 1,
  accent = "#38BDF8",
} = {}) {
  const headerH = 44;
  drawCard(ctx, x, y, w, h, {
    radius,
    fill: dark ? "rgba(13, 17, 26, 0.94)" : "#FFFFFF",
    stroke: dark ? "rgba(255,255,255,0.14)" : "rgba(15,23,42,0.14)",
    shadowBlur: 36,
    shadowY: 16,
    alpha,
  });

  ctx.save();
  ctx.globalAlpha *= clamp(alpha, 0, 1);
  ctx.beginPath();
  ctx.moveTo(x, y + headerH);
  ctx.lineTo(x + w, y + headerH);
  ctx.strokeStyle = dark ? "rgba(255,255,255,0.09)" : "rgba(15,23,42,0.08)";
  ctx.lineWidth = 1;
  ctx.stroke();

  const dots = ["#FF5F56", "#FFBD2E", "#27C93F"];
  dots.forEach((c, i) => {
    ctx.beginPath();
    ctx.arc(x + 22 + i * 20, y + headerH / 2, 6, 0, TAU);
    ctx.fillStyle = c;
    ctx.fill();
  });
  ctx.restore();

  if (stage && title) {
    stage.drawText(title, x + w / 2, y + headerH / 2, {
      size: 16,
      weight: 600,
      color: dark ? "rgba(226,232,240,0.72)" : "rgba(51,65,85,0.78)",
      align: "center",
      baseline: "middle",
      family: withFont('ui-monospace, SFMono-Regular, Menlo, monospace'),
      alpha,
      decorative: true,
    });
  }

  return { contentX: x + 24, contentY: y + headerH + 20, contentW: w - 48, contentH: h - headerH - 36, accent };
}

export function drawStamp(ctx, stage, cx, cy, label, progress, {
  color = "#DC2626",
  angle = -0.14,
  size = 44,
} = {}) {
  const p = clamp(progress, 0, 1);
  if (p <= 0) return;
  const slam = Easing.easeOutBack(p, 1.8);
  const scale = lerp(2.2, 1.0, clamp(p / 0.35, 0, 1));
  const alpha = clamp(p * 3.2, 0, 0.92);

  ctx.save();
  ctx.translate(cx, cy);
  ctx.rotate(angle);
  ctx.scale(scale, scale);
  ctx.globalAlpha *= alpha;

  ctx.font = `900 ${size}px ${FONT}`;
  const tw = ctx.measureText(label).width;
  const padX = 28;
  const padY = 12;
  const bw = tw + padX * 2;
  const bh = size + padY * 2;

  ctx.strokeStyle = color;
  ctx.lineWidth = 5;
  ctx.strokeRect(-bw / 2, -bh / 2, bw, bh);
  ctx.lineWidth = 1.8;
  ctx.strokeRect(-bw / 2 + 7, -bh / 2 + 7, bw - 14, bh - 14);

  if (stage) {
    stage.drawText(label, 0, 0, {
      size,
      weight: 900,
      color,
      align: "center",
      baseline: "middle",
      letterSpacing: 3,
      alpha: slam > 0 ? 1 : 0,
      role: "stamp",
    });
  }
  ctx.restore();
}

// ---------------------------------------------------------------------------
// 3. Data Visualization Primitives
// ---------------------------------------------------------------------------

/**
 * Animated Line + Area Chart with live tip dot & value readout.
 */
export function drawLineChart(ctx, stage, box, values, progress, {
  color = "#38BDF8",
  fillTopAlpha = 0.32,
  lineWidth = 4.5,
  gridColor = "rgba(255,255,255,0.09)",
  labels = [],
  labelColor = "rgba(148,163,184,0.85)",
  minVal = null,
  maxVal = null,
  formatTip = null,
  tipBg = "#0F172A",
} = {}) {
  if (!values || values.length < 2) return null;
  const p = clamp(progress, 0, 1);
  const lo = minVal !== null ? minVal : Math.min(...values) * 0.9;
  const hi = maxVal !== null ? maxVal : Math.max(...values) * 1.08;
  const span = Math.max(1e-6, hi - lo);

  const { x, y, w, h } = box;
  ctx.save();
  // Horizontal grid lines
  ctx.strokeStyle = gridColor;
  ctx.lineWidth = 1;
  for (let i = 0; i <= 4; i++) {
    const gy = y + (i / 4) * h;
    ctx.beginPath();
    ctx.moveTo(x, gy);
    ctx.lineTo(x + w, gy);
    ctx.stroke();
  }

  const pts = values.map((v, idx) => ({
    x: x + (idx / (values.length - 1)) * w,
    y: y + h - clamp((v - lo) / span, 0, 1) * h,
    v,
  }));

  if (labels.length && stage) {
    const step = Math.max(1, Math.ceil(labels.length / 6));
    for (let i = 0; i < labels.length; i += step) {
      const lx = x + (i / Math.max(1, labels.length - 1)) * w;
      stage.drawText(labels[i], lx, y + h + 26, {
        size: 18,
        weight: 600,
        color: labelColor,
        align: "center",
        decorative: true,
      });
    }
  }

  if (p <= 0.005) {
    ctx.restore();
    return null;
  }

  const exactIdx = p * (pts.length - 1);
  const whole = Math.floor(exactIdx);
  const frac = exactIdx - whole;
  const visible = pts.slice(0, whole + 1);
  let tip = pts[whole];
  if (whole < pts.length - 1 && frac > 0) {
    const next = pts[whole + 1];
    tip = {
      x: lerp(pts[whole].x, next.x, frac),
      y: lerp(pts[whole].y, next.y, frac),
      v: lerp(pts[whole].v, next.v, frac),
    };
    visible.push(tip);
  }

  // Area fill
  if (fillTopAlpha > 0 && visible.length >= 2) {
    ctx.beginPath();
    ctx.moveTo(visible[0].x, y + h);
    visible.forEach((pt) => ctx.lineTo(pt.x, pt.y));
    ctx.lineTo(tip.x, y + h);
    ctx.closePath();
    const grad = ctx.createLinearGradient(0, y, 0, y + h);
    grad.addColorStop(0, withAlpha(color, fillTopAlpha));
    grad.addColorStop(1, withAlpha(color, 0));
    ctx.fillStyle = grad;
    ctx.fill();
  }

  // Stroke path
  ctx.beginPath();
  visible.forEach((pt, idx) => {
    if (idx === 0) ctx.moveTo(pt.x, pt.y);
    else ctx.lineTo(pt.x, pt.y);
  });
  ctx.strokeStyle = color;
  ctx.lineWidth = lineWidth;
  ctx.lineCap = "round";
  ctx.lineJoin = "round";
  ctx.stroke();

  // Tip beacon
  ctx.beginPath();
  ctx.arc(tip.x, tip.y, lineWidth * 2.4, 0, TAU);
  ctx.fillStyle = withAlpha(color, 0.26);
  ctx.fill();
  ctx.beginPath();
  ctx.arc(tip.x, tip.y, lineWidth * 1.15, 0, TAU);
  ctx.fillStyle = "#FFFFFF";
  ctx.strokeStyle = color;
  ctx.lineWidth = 3;
  ctx.fill();
  ctx.stroke();

  ctx.restore();

  if (formatTip && stage) {
    const labelStr = formatTip(tip.v);
    stage.drawChip(labelStr, clamp(tip.x, x + 60, x + w - 60), Math.max(y - 10, tip.y - 52), {
      size: 20,
      weight: 800,
      bg: tipBg,
      border: color,
      color: "#FFFFFF",
      align: "center",
    });
  }

  return tip;
}

/**
 * Vertical or Horizontal Bar Chart.
 */
export function drawBarChart(ctx, stage, box, items, progress, {
  horizontal = false,
  maxVal = null,
  labelColor = "#E2E8F0",
  valueColor = "#FFFFFF",
  radius = 10,
  gapRatio = 0.28,
} = {}) {
  if (!items || !items.length) return;
  const hi = maxVal !== null ? maxVal : Math.max(...items.map((d) => d.value)) * 1.12;
  const { x, y, w, h } = box;
  const n = items.length;

  if (!horizontal) {
    const slotW = w / n;
    const barW = slotW * (1 - gapRatio);
    items.forEach((it, i) => {
      const localP = Easing.easeOutCubic(clamp((progress - i * 0.08) / 0.65, 0, 1));
      const bh = clamp(it.value / hi, 0, 1) * h * localP;
      const bx = x + i * slotW + (slotW - barW) * 0.5;
      const by = y + h - bh;

      ctx.save();
      ctx.beginPath();
      ctx.roundRect(bx, by, barW, Math.max(2, bh), [radius, radius, 3, 3]);
      ctx.fillStyle = it.color || "#38BDF8";
      ctx.fill();
      ctx.restore();

      if (stage && localP > 0.15) {
        stage.drawText(it.label, bx + barW / 2, y + h + 28, {
          size: 20,
          weight: 600,
          color: labelColor,
          align: "center",
          maxWidth: slotW - 6,
          alpha: localP,
        });
        if (it.displayValue !== undefined || it.format) {
          const vText = it.format ? it.format(it.value * localP) : it.displayValue;
          stage.drawText(vText, bx + barW / 2, by - 12, {
            size: 21,
            weight: 800,
            color: valueColor,
            align: "center",
            alpha: localP,
          });
        }
      }
    });
  } else {
    const slotH = h / n;
    const barH = slotH * (1 - gapRatio);
    const labelCol = Math.min(220, w * 0.28);
    const trackW = w - labelCol - 110;
    items.forEach((it, i) => {
      const localP = Easing.easeOutCubic(clamp((progress - i * 0.07) / 0.65, 0, 1));
      const bw = Math.max(8, clamp(it.value / hi, 0, 1) * trackW * localP);
      const by = y + i * slotH + (slotH - barH) * 0.5;
      const bx = x + labelCol;

      ctx.save();
      ctx.beginPath();
      ctx.roundRect(bx, by, bw, barH, radius);
      ctx.fillStyle = it.color || "#38BDF8";
      ctx.fill();
      ctx.restore();

      if (stage && localP > 0.1) {
        stage.drawText(it.label, bx - 16, by + barH / 2, {
          size: 22,
          weight: 700,
          color: labelColor,
          align: "right",
          baseline: "middle",
          maxWidth: labelCol - 20,
          alpha: localP,
        });
        const vText = it.format ? it.format(it.value * localP) : String(Math.round(it.value * localP));
        stage.drawText(vText, bx + bw + 14, by + barH / 2, {
          size: 22,
          weight: 800,
          color: valueColor,
          align: "left",
          baseline: "middle",
          alpha: localP,
        });
      }
    });
  }
}

export function drawCandlestickChart(ctx, box, candles, progress, {
  upColor = "#10B981",
  downColor = "#EF4444",
  maColor = "#FACC15",
} = {}) {
  if (!candles || !candles.length) return;
  const { x, y, w, h } = box;
  const lo = Math.min(...candles.map((c) => c.low)) * 0.985;
  const hi = Math.max(...candles.map((c) => c.high)) * 1.015;
  const span = Math.max(1e-6, hi - lo);
  const slotW = w / candles.length;
  const bodyW = Math.max(4, slotW * 0.58);
  const visibleCount = Math.ceil(clamp(progress, 0, 1) * candles.length);

  ctx.save();
  const maPts = [];
  for (let i = 0; i < visibleCount; i++) {
    const c = candles[i];
    const cx = x + (i + 0.5) * slotW;
    const yHigh = y + h - ((c.high - lo) / span) * h;
    const yLow = y + h - ((c.low - lo) / span) * h;
    const yOpen = y + h - ((c.open - lo) / span) * h;
    const yClose = y + h - ((c.close - lo) / span) * h;
    const isUp = c.close >= c.open;
    const col = isUp ? upColor : downColor;

    ctx.strokeStyle = col;
    ctx.lineWidth = 2;
    ctx.beginPath();
    ctx.moveTo(cx, yHigh);
    ctx.lineTo(cx, yLow);
    ctx.stroke();

    const top = Math.min(yOpen, yClose);
    const bh = Math.max(3, Math.abs(yClose - yOpen));
    ctx.fillStyle = col;
    ctx.fillRect(cx - bodyW / 2, top, bodyW, bh);

    // 4-period moving average
    const slice = candles.slice(Math.max(0, i - 3), i + 1);
    const avg = slice.reduce((acc, item) => acc + item.close, 0) / slice.length;
    maPts.push({ x: cx, y: y + h - ((avg - lo) / span) * h });
  }

  if (maPts.length >= 2) {
    ctx.beginPath();
    maPts.forEach((pt, idx) => (idx === 0 ? ctx.moveTo(pt.x, pt.y) : ctx.lineTo(pt.x, pt.y)));
    ctx.strokeStyle = maColor;
    ctx.lineWidth = 3;
    ctx.stroke();
  }
  ctx.restore();
}

export function drawDonutChart(ctx, cx, cy, radius, thickness, segments, progress = 1) {
  const total = segments.reduce((s, it) => s + it.value, 0) || 1;
  const maxAngle = TAU * Easing.easeOutQuart(clamp(progress, 0, 1));
  let cursor = -Math.PI / 2;

  ctx.save();
  ctx.lineWidth = thickness;
  ctx.lineCap = "butt";

  // Background ring
  ctx.beginPath();
  ctx.arc(cx, cy, radius, 0, TAU);
  ctx.strokeStyle = "rgba(255,255,255,0.08)";
  ctx.stroke();

  let swept = 0;
  for (const seg of segments) {
    const segAngle = (seg.value / total) * TAU;
    const drawAngle = Math.max(0, Math.min(segAngle - 0.025, maxAngle - swept));
    if (drawAngle > 0.005) {
      ctx.beginPath();
      ctx.arc(cx, cy, radius, cursor, cursor + drawAngle);
      ctx.strokeStyle = seg.color;
      ctx.stroke();
    }
    cursor += segAngle;
    swept += segAngle;
    if (swept >= maxAngle) break;
  }
  ctx.restore();
}

// ---------------------------------------------------------------------------
// 4. Built-in Offline Vector World Cartography & Geopolitics Primitives
// ---------------------------------------------------------------------------

// Simplified recognizable landmass polygons in [longitude, latitude]
export const WORLD_LANDMASSES = [
  // North America
  [[-165, 64], [-140, 70], [-110, 72], [-82, 68], [-62, 52], [-55, 47], [-70, 42], [-80, 26], [-90, 20], [-84, 10], [-96, 16], [-106, 23], [-118, 33], [-125, 48], [-145, 60]],
  // Greenland
  [[-54, 60], [-44, 60], [-22, 70], [-18, 81], [-48, 82], [-60, 75]],
  // South America
  [[-80, 10], [-62, 11], [-50, 1], [-35, -6], [-39, -18], [-48, -28], [-58, -38], [-68, -54], [-74, -50], [-71, -30], [-77, -12], [-81, -4]],
  // Europe
  [[-10, 36], [-9, 43], [-4, 48], [2, 51], [8, 55], [10, 63], [22, 70], [38, 68], [45, 55], [40, 44], [28, 41], [23, 37], [15, 38], [12, 44], [5, 43], [-5, 36]],
  // UK / Ireland
  [[-6, 50], [1, 51], [-2, 58], [-7, 57]],
  // Africa
  [[-17, 15], [-13, 28], [-6, 35], [10, 37], [32, 31], [43, 12], [51, 11], [41, -3], [35, -18], [28, -33], [18, -34], [14, -22], [12, -6], [9, 4], [-8, 5]],
  // Asia
  [[36, 36], [48, 42], [65, 55], [95, 72], [140, 70], [170, 65], [155, 52], [140, 45], [130, 35], [121, 30], [114, 22], [108, 12], [102, 2], [96, 16], [88, 22], [78, 8], [68, 23], [56, 25], [48, 30], [36, 28]],
  // Japan
  [[130, 32], [136, 35], [141, 41], [144, 44], [140, 38], [133, 33]],
  // Indonesia / SE Asia islands
  [[96, 5], [105, -6], [116, -8], [120, -4], [108, 1]],
  [[110, 1], [118, 4], [117, -3], [111, -3]],
  // Australia
  [[114, -22], [129, -13], [142, -11], [153, -26], [148, -38], [138, -35], [129, -32], [115, -34]],
  // New Zealand
  [[167, -45], [174, -37], [177, -40], [170, -46]],
];

export function lonLatToXY(lon, lat, box) {
  const nx = (lon + 180) / 360;
  const clampedLat = clamp(lat, -72, 82);
  // Equirectangular-Mercator hybrid clean aesthetic
  const ny = 1 - (clampedLat + 68) / 152;
  return {
    x: box.x + nx * box.w,
    y: box.y + clamp(ny, 0.02, 0.98) * box.h,
  };
}

export function drawWorldMap(ctx, box, {
  fill = "rgba(56, 189, 248, 0.14)",
  stroke = "rgba(56, 189, 248, 0.45)",
  graticule = "rgba(148, 163, 184, 0.09)",
  lineWidth = 1.6,
} = {}) {
  ctx.save();
  // Graticule lines
  if (graticule) {
    ctx.strokeStyle = graticule;
    ctx.lineWidth = 1;
    for (let lon = -150; lon <= 150; lon += 30) {
      const p0 = lonLatToXY(lon, -60, box);
      const p1 = lonLatToXY(lon, 78, box);
      ctx.beginPath();
      ctx.moveTo(p0.x, p0.y);
      ctx.lineTo(p1.x, p1.y);
      ctx.stroke();
    }
    for (let lat = -45; lat <= 60; lat += 30) {
      const p0 = lonLatToXY(-178, lat, box);
      const p1 = lonLatToXY(178, lat, box);
      ctx.beginPath();
      ctx.moveTo(p0.x, p0.y);
      ctx.lineTo(p1.x, p1.y);
      ctx.stroke();
    }
  }

  ctx.fillStyle = fill;
  ctx.strokeStyle = stroke;
  ctx.lineWidth = lineWidth;
  ctx.lineJoin = "round";

  for (const poly of WORLD_LANDMASSES) {
    ctx.beginPath();
    poly.forEach(([lon, lat], idx) => {
      const pt = lonLatToXY(lon, lat, box);
      if (idx === 0) ctx.moveTo(pt.x, pt.y);
      else ctx.lineTo(pt.x, pt.y);
    });
    ctx.closePath();
    ctx.fill();
    ctx.stroke();
  }
  ctx.restore();
}

export function drawRouteArc(ctx, p1, p2, progress, {
  color = "#FACC15",
  lift = 0.24,
  lineWidth = 3.5,
  dashed = false,
} = {}) {
  const p = clamp(progress, 0, 1);
  if (p <= 0.005) return p1;

  const mx = (p1.x + p2.x) * 0.5;
  const dist = Math.hypot(p2.x - p1.x, p2.y - p1.y);
  const my = (p1.y + p2.y) * 0.5 - dist * lift;

  const sample = (u) => {
    const inv = 1 - u;
    return {
      x: inv * inv * p1.x + 2 * inv * u * mx + u * u * p2.x,
      y: inv * inv * p1.y + 2 * inv * u * my + u * u * p2.y,
    };
  };

  ctx.save();
  ctx.beginPath();
  const steps = 42;
  for (let i = 0; i <= steps; i++) {
    const u = (i / steps) * p;
    const pt = sample(u);
    if (i === 0) ctx.moveTo(pt.x, pt.y);
    else ctx.lineTo(pt.x, pt.y);
  }
  if (dashed) ctx.setLineDash([8, 6]);
  ctx.strokeStyle = color;
  ctx.lineWidth = lineWidth;
  ctx.lineCap = "round";
  ctx.stroke();

  const head = sample(p);
  ctx.setLineDash([]);
  ctx.beginPath();
  ctx.arc(head.x, head.y, lineWidth * 1.9, 0, TAU);
  ctx.fillStyle = withAlpha(color, 0.32);
  ctx.fill();
  ctx.beginPath();
  ctx.arc(head.x, head.y, lineWidth * 0.95, 0, TAU);
  ctx.fillStyle = "#FFFFFF";
  ctx.fill();
  ctx.restore();
  return head;
}

export function drawMapPin(ctx, stage, x, y, label, progress, {
  color = "#F97316",
  pulsePhase = 0,
  labelOffsetY = -28,
} = {}) {
  const p = clamp(progress, 0, 1);
  if (p <= 0) return;
  const drop = Easing.easeOutBack(p, 1.6);

  ctx.save();
  const ringR = 10 + ((pulsePhase % 1) * 26);
  ctx.beginPath();
  ctx.arc(x, y, ringR, 0, TAU);
  ctx.strokeStyle = withAlpha(color, (1 - (pulsePhase % 1)) * 0.65 * p);
  ctx.lineWidth = 2;
  ctx.stroke();

  ctx.beginPath();
  ctx.arc(x, y, 7.5 * drop, 0, TAU);
  ctx.fillStyle = color;
  ctx.fill();
  ctx.lineWidth = 2.5;
  ctx.strokeStyle = "#FFFFFF";
  ctx.stroke();
  ctx.restore();

  if (stage && label) {
    stage.drawChip(label, x, y + labelOffsetY - 18, {
      size: 18,
      weight: 700,
      bg: "rgba(10, 15, 26, 0.88)",
      border: color,
      color: "#FFFFFF",
      align: "center",
      alpha: clamp(p * 1.5, 0, 1),
    });
  }
}

// ---------------------------------------------------------------------------
// 5. Isometric 2.5D Blocks & Flow Connectors
// ---------------------------------------------------------------------------

export function drawIsoPrism(ctx, cx, cy, rx, ry, height, {
  topColor = "#38BDF8",
  leftColor = "#0284C7",
  rightColor = "#0369A1",
  stroke = "rgba(255,255,255,0.28)",
  alpha = 1,
} = {}) {
  ctx.save();
  ctx.globalAlpha *= clamp(alpha, 0, 1);
  const topY = cy - height;

  // Left face
  ctx.beginPath();
  ctx.moveTo(cx - rx, topY);
  ctx.lineTo(cx, topY + ry);
  ctx.lineTo(cx, cy + ry);
  ctx.lineTo(cx - rx, cy);
  ctx.closePath();
  ctx.fillStyle = leftColor;
  ctx.fill();
  if (stroke) {
    ctx.strokeStyle = stroke;
    ctx.lineWidth = 1.2;
    ctx.stroke();
  }

  // Right face
  ctx.beginPath();
  ctx.moveTo(cx + rx, topY);
  ctx.lineTo(cx, topY + ry);
  ctx.lineTo(cx, cy + ry);
  ctx.lineTo(cx + rx, cy);
  ctx.closePath();
  ctx.fillStyle = rightColor;
  ctx.fill();
  if (stroke) ctx.stroke();

  // Top face
  ctx.beginPath();
  ctx.moveTo(cx, topY - ry);
  ctx.lineTo(cx + rx, topY);
  ctx.lineTo(cx, topY + ry);
  ctx.lineTo(cx - rx, topY);
  ctx.closePath();
  ctx.fillStyle = topColor;
  ctx.fill();
  if (stroke) ctx.stroke();

  ctx.restore();
}

export function drawFlowEdge(ctx, p1, p2, progress, {
  color = "#6366F1",
  packetT = null,
  packetColor = "#38BDF8",
  lineWidth = 2.8,
  vertical = false,
} = {}) {
  const p = clamp(progress, 0, 1);
  if (p <= 0) return;

  const c1 = vertical ? { x: p1.x, y: lerp(p1.y, p2.y, 0.5) } : { x: lerp(p1.x, p2.x, 0.5), y: p1.y };
  const c2 = vertical ? { x: p2.x, y: lerp(p1.y, p2.y, 0.5) } : { x: lerp(p1.x, p2.x, 0.5), y: p2.y };

  const bezier = (u) => {
    const inv = 1 - u;
    return {
      x: inv ** 3 * p1.x + 3 * inv ** 2 * u * c1.x + 3 * inv * u ** 2 * c2.x + u ** 3 * p2.x,
      y: inv ** 3 * p1.y + 3 * inv ** 2 * u * c1.y + 3 * inv * u ** 2 * c2.y + u ** 3 * p2.y,
    };
  };

  ctx.save();
  ctx.beginPath();
  const steps = 36;
  for (let i = 0; i <= steps; i++) {
    const pt = bezier((i / steps) * p);
    if (i === 0) ctx.moveTo(pt.x, pt.y);
    else ctx.lineTo(pt.x, pt.y);
  }
  ctx.strokeStyle = color;
  ctx.lineWidth = lineWidth;
  ctx.lineCap = "round";
  ctx.stroke();

  if (packetT !== null && p >= 0.95) {
    const u = ((packetT % 1) + 1) % 1;
    const pkt = bezier(u);
    ctx.beginPath();
    ctx.arc(pkt.x, pkt.y, lineWidth * 2.4, 0, TAU);
    ctx.fillStyle = withAlpha(packetColor, 0.35);
    ctx.fill();
    ctx.beginPath();
    ctx.arc(pkt.x, pkt.y, lineWidth * 1.15, 0, TAU);
    ctx.fillStyle = "#FFFFFF";
    ctx.fill();
  }
  ctx.restore();
}
