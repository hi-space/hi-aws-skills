/**
 * concept-film, explainer-video engine · core/runtime/cinema.js
 * Ten caption looks (one or two balanced lines), cut transitions, a scene resolver, and picture grading
 * (vignette, letterbox, grain).
 */

import { clamp, lerp, noise2D, withAlpha, Easing } from "./motion.js";
import { FONT, withFont } from "./font.js";

export function resolveScene(t, scenes) {
  for (let i = 0; i < scenes.length; i++) {
    const s = scenes[i];
    const isLast = i === scenes.length - 1;
    if ((t >= s.start && t < s.end) || (isLast && t >= s.start)) {
      const dur = Math.max(0.05, s.end - s.start);
      const localT = clamp(t - s.start, 0, dur);
      const p = clamp(localT / dur, 0, 1);
      return { index: i, scene: s, localT, progress: p, duration: dur, total: scenes.length };
    }
  }
  return { index: 0, scene: scenes[0], localT: 0, progress: 0, duration: 1, total: scenes.length };
}

export function drawCutTransition(stage, t, cutTimes = [], mode = "flash", opts = {}) {
  const ctx = stage.ctx;
  const W = stage.W;
  const H = stage.H;
  const halfWin = opts.window || 0.2;

  for (let i = 0; i < cutTimes.length; i++) {
    const ct = cutTimes[i];
    const dt = t - ct;
    if (Math.abs(dt) > halfWin) continue;
    const k = 1 - Math.abs(dt) / halfWin;

    ctx.save();
    if (mode === "flash") {
      const color = opts.color || "#FFF8E7";
      ctx.fillStyle = withAlpha(color, Math.pow(k, 1.9) * 0.72);
      ctx.fillRect(0, 0, W, H);
    } else if (mode === "shutter") {
      const sweep = (dt + halfWin) / (halfWin * 2);
      const barW = W * 1.35;
      const x = lerp(-barW, W, Easing.easeInOutCubic(sweep));
      ctx.translate(x, 0);
      ctx.transform(1, 0, -0.2, 1, 0, 0);
      ctx.fillStyle = opts.color || "#FF4F1F";
      ctx.fillRect(0, 0, barW * 0.36, H);
      ctx.fillStyle = opts.secondary || "#09090B";
      ctx.fillRect(barW * 0.1, 0, barW * 0.22, H);
    } else if (mode === "glitch") {
      const slices = 10;
      for (let s = 0; s < slices; s++) {
        const n = noise2D(s * 3.7, t * 42, i * 19 + 7);
        if (Math.abs(n) < 0.24) continue;
        const sy = (s / slices) * H;
        const sh = (H / slices) * 0.85;
        const shift = n * 76 * k;
        ctx.fillStyle = s % 2 === 0 ? `rgba(0, 245, 212, ${0.26 * k})` : `rgba(255, 30, 95, ${0.26 * k})`;
        ctx.fillRect(shift, sy, W, sh * 0.42);
      }
    } else if (mode === "iris") {
      const maxR = Math.hypot(W, H) * 0.55;
      const r = maxR * (1 - Math.pow(k, 1.35));
      ctx.fillStyle = opts.color || "#090B10";
      ctx.beginPath();
      ctx.rect(0, 0, W, H);
      ctx.arc(W * 0.5, H * 0.5, Math.max(2, r), 0, Math.PI * 2, true);
      ctx.fill();
    } else if (mode === "paper") {
      const sweep = Math.pow(k, 1.25);
      const y = H * (1 - sweep);
      ctx.fillStyle = opts.color || "#F4EFE6";
      ctx.fillRect(0, y, W, H - y);
    }
    ctx.restore();
  }
}

/**
 * Splits text that is wider than `wrapW` into two balanced lines.
 */
function layoutBalancedCaption(ctx, text, fontSpec, wrapW) {
  ctx.save();
  ctx.font = fontSpec;
  const fullW = ctx.measureText(text).width;
  if (fullW <= wrapW || !text.includes(" ")) {
    ctx.restore();
    return { lines: [text], maxLineW: Math.min(wrapW, fullW) };
  }
  // Split near character midpoint on a word boundary
  const words = text.split(/\s+/);
  let bestIdx = Math.max(1, Math.floor(words.length / 2));
  let bestDiff = Infinity;
  for (let i = 1; i < words.length; i++) {
    const l1 = words.slice(0, i).join(" ");
    const l2 = words.slice(i).join(" ");
    const diff = Math.abs(ctx.measureText(l1).width - ctx.measureText(l2).width);
    if (diff < bestDiff) {
      bestDiff = diff;
      bestIdx = i;
    }
  }
  const line1 = words.slice(0, bestIdx).join(" ");
  const line2 = words.slice(bestIdx).join(" ");
  const w1 = ctx.measureText(line1).width;
  const w2 = ctx.measureText(line2).width;
  ctx.restore();
  return { lines: [line1, line2], maxLineW: Math.min(wrapW, Math.max(w1, w2)) };
}

function drawCaptionLines(stage, lines, cx, centerY, size, lineGap, textOpts) {
  if (lines.length === 1) {
    stage.drawText(lines[0], cx, centerY, { ...textOpts, size, baseline: "middle", role: "caption" });
  } else {
    const offset = (size + lineGap) * 0.5;
    stage.drawText(lines[0], cx, centerY - offset, { ...textOpts, size, baseline: "middle", role: "caption" });
    stage.drawText(lines[1], cx, centerY + offset, { ...textOpts, size, baseline: "middle", role: "caption" });
  }
}

/**
 * Draws the active cue in one of ten looks: cinema_yellow, paper_strip, kinetic_pop (word by word), terminal_cli,
 * chalk_dust, swiss_brutal, vhs_osd, rpg_pixel, minimal_whisper, and glass_spatial for any other name. kinetic_pop
 * stays on one line, so give it short cues.
 */
export function drawStyledCaptions(stage, t, cues, stylePreset = "cinema_yellow", opts = {}) {
  if (!stage.showCaptions || !cues || !cues.length) return;
  const active = cues.find((c) => t >= c.start && t < c.end);
  if (!active) return;

  const ctx = stage.ctx;
  const W = stage.W;
  const H = stage.H;
  const enter = Easing.easeOutCubic(clamp((t - active.start) / 0.16, 0, 1));
  const exit = Easing.easeOutCubic(clamp((active.end - t) / 0.14, 0, 1));
  const alpha = Math.min(enter, exit);
  const lift = lerp(8, 0, enter);

  const rawText = String(active.text || "").trim();
  const cleanText = rawText.replace(/\*/g, "");
  const baseY = opts.y ?? (stage.isPortrait ? H - 236 : H - 76);
  const maxBoxW = stage.isPortrait ? stage.safe.w - 24 : Math.min(1380, stage.safe.w - 80);
  const innerWrapW = maxBoxW - 56;

  // 1. Documentary subtitle
  if (stylePreset === "cinema_yellow") {
    const size = opts.size || (stage.isPortrait ? 42 : 36);
    const family = FONT;
    const { lines, maxLineW } = layoutBalancedCaption(ctx, cleanText, `600 ${size}px ${family}`, innerWrapW);
    const bw = maxLineW + 48;
    const bh = lines.length * size + (lines.length - 1) * 8 + 24;
    const bx = W * 0.5 - bw * 0.5;
    const by = baseY - bh * 0.5 + lift;

    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.shadowColor = "rgba(0, 0, 0, 0.45)";
    ctx.shadowBlur = 18;
    ctx.shadowOffsetY = 5;
    ctx.fillStyle = "rgba(8, 10, 15, 0.78)";
    ctx.beginPath();
    ctx.roundRect(bx, by, bw, bh, 10);
    ctx.fill();
    ctx.shadowColor = "transparent";
    ctx.strokeStyle = "rgba(255, 228, 100, 0.22)";
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.restore();

    drawCaptionLines(stage, lines, W * 0.5, by + bh * 0.5 + 1, size, 8, {
      weight: 600,
      family,
      color: opts.color || "#FFE875",
      align: "center",
      maxWidth: innerWrapW,
      alpha,
    });
    return;
  }

  // 2. Paper strip with a coloured spine
  if (stylePreset === "paper_strip") {
    const size = opts.size || (stage.isPortrait ? 42 : 36);
    const family = withFont('Georgia, "Iowan Old Style", "Times New Roman", serif');
    const { lines, maxLineW } = layoutBalancedCaption(ctx, cleanText, `700 ${size}px ${family}`, innerWrapW);
    const bw = maxLineW + 58;
    const bh = lines.length * size + (lines.length - 1) * 8 + 26;
    const bx = W * 0.5 - bw * 0.5;
    const by = baseY - bh * 0.5 + lift;

    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.shadowColor = "rgba(15, 23, 42, 0.20)";
    ctx.shadowBlur = 20;
    ctx.shadowOffsetY = 6;
    ctx.fillStyle = opts.bg || "#FFFDF8";
    ctx.beginPath();
    ctx.roundRect(bx, by, bw, bh, 6);
    ctx.fill();
    ctx.shadowColor = "transparent";
    ctx.strokeStyle = "rgba(20, 20, 19, 0.14)";
    ctx.lineWidth = 1;
    ctx.stroke();

    // Subtle editorial crimson left spine + bottom highlighter progress rule
    ctx.fillStyle = opts.accent || "#E11D48";
    ctx.fillRect(bx, by, 5, bh);
    const sweep = Easing.easeOutCubic(clamp((t - active.start) / 0.45, 0, 1));
    ctx.fillStyle = withAlpha(opts.highlight || "#FACC15", 0.36);
    ctx.fillRect(bx + 18, by + bh - 10, (bw - 32) * sweep, 5);
    ctx.restore();

    drawCaptionLines(stage, lines, W * 0.5 + 2, by + bh * 0.5, size, 8, {
      weight: 700,
      family,
      color: opts.color || "#141413",
      align: "center",
      maxWidth: innerWrapW,
      alpha,
    });
    return;
  }

  // 3. Word by word, the spoken word on a coloured pill
  if (stylePreset === "kinetic_pop") {
    const cleanWords = rawText.split(/\s+/).filter(Boolean).map((w) => w.replace(/\*/g, ""));
    if (!cleanWords.length) return;
    const baseSize = opts.size || (stage.isPortrait ? 42 : 36);
    const family = FONT;
    const cueDur = Math.max(0.15, active.end - active.start);
    const activeIdx = Math.min(cleanWords.length - 1, Math.floor(((t - active.start) / cueDur) * cleanWords.length));

    ctx.save();
    ctx.font = `800 ${baseSize}px ${family}`;
    const baseGap = Math.max(11, baseSize * 0.34);
    const activeExtra = 10; // extra breathing room around highlighted word pill!
    let rawSum = cleanWords.reduce((acc, w) => acc + ctx.measureText(w).width, 0) + baseGap * Math.max(0, cleanWords.length - 1) + activeExtra * 2;
    const scale = rawSum > innerWrapW ? innerWrapW / rawSum : 1;
    const finalSize = Math.max(21, Math.round(baseSize * scale));
    const gap = baseGap * scale;
    const padPill = 8 * scale;

    ctx.font = `800 ${finalSize}px ${family}`;
    const widths = cleanWords.map((w) => ctx.measureText(w).width);
    const totalW =
      widths.reduce((a, b) => a + b, 0) +
      gap * Math.max(0, cleanWords.length - 1) +
      (activeIdx > 0 ? padPill : 0) +
      (activeIdx < cleanWords.length - 1 ? padPill : 0);

    // Subtle dark translucent container pill behind entire phrase for 100% contrast on any background
    const boxW = totalW + 44;
    const boxH = finalSize + 28;
    const boxX = W * 0.5 - boxW * 0.5;
    const boxY = baseY - boxH * 0.5 + lift;

    ctx.globalAlpha = alpha;
    ctx.shadowColor = "rgba(0,0,0,0.42)";
    ctx.shadowBlur = 18;
    ctx.shadowOffsetY = 5;
    ctx.fillStyle = "rgba(9, 11, 17, 0.82)";
    ctx.beginPath();
    ctx.roundRect(boxX, boxY, boxW, boxH, 12);
    ctx.fill();
    ctx.shadowColor = "transparent";
    ctx.strokeStyle = "rgba(255,255,255,0.14)";
    ctx.lineWidth = 1;
    ctx.stroke();

    // Draw active word accent pill with clean separation
    let curX = W * 0.5 - totalW * 0.5;
    const wordCenters = [];
    for (let i = 0; i < cleanWords.length; i++) {
      if (i === activeIdx && i > 0) curX += padPill;
      if (i === activeIdx) {
        ctx.fillStyle = opts.accent || "#FACC15";
        ctx.beginPath();
        ctx.roundRect(curX - padPill, boxY + 6, widths[i] + padPill * 2, boxH - 12, 7);
        ctx.fill();
      }
      wordCenters.push(curX + widths[i] * 0.5);
      curX += widths[i] + gap + (i === activeIdx && i < cleanWords.length - 1 ? padPill : 0);
    }
    ctx.restore();

    for (let i = 0; i < cleanWords.length; i++) {
      const isSpoken = i === activeIdx;
      stage.drawText(cleanWords[i], wordCenters[i], boxY + boxH * 0.5 + 1, {
        size: finalSize,
        weight: 800,
        family,
        color: isSpoken ? (opts.activeText || "#09090B") : (opts.color || "#FAFAFA"),
        align: "center",
        baseline: "middle",
        alpha,
        decorative: i > 0,
        role: "caption",
      });
    }
    return;
  }

  // 4. Console
  if (stylePreset === "terminal_cli") {
    const size = opts.size || (stage.isPortrait ? 42 : 36);
    const family = withFont('"JetBrains Mono", ui-monospace, "SF Mono", Menlo, monospace');
    const prefix = "› ";
    const { lines, maxLineW } = layoutBalancedCaption(ctx, prefix + cleanText, `500 ${size}px ${family}`, innerWrapW);
    const bw = maxLineW + 48;
    const bh = lines.length * size + (lines.length - 1) * 8 + 24;
    const bx = W * 0.5 - bw * 0.5;
    const by = baseY - bh * 0.5 + lift;

    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.shadowColor = "rgba(0, 0, 0, 0.48)";
    ctx.shadowBlur = 18;
    ctx.shadowOffsetY = 5;
    ctx.fillStyle = opts.bg || "rgba(7, 13, 12, 0.90)";
    ctx.beginPath();
    ctx.roundRect(bx, by, bw, bh, 8);
    ctx.fill();
    ctx.shadowColor = "transparent";
    ctx.strokeStyle = withAlpha(opts.accent || "#34D399", 0.38);
    ctx.lineWidth = 1.2;
    ctx.stroke();
    ctx.restore();

    drawCaptionLines(stage, lines, W * 0.5, by + bh * 0.5 + 1, size, 8, {
      weight: 500,
      family,
      color: opts.color || "#A7F3D0",
      align: "center",
      maxWidth: innerWrapW,
      alpha,
    });
    return;
  }

  // 5. Chalkboard serif
  if (stylePreset === "chalk_dust") {
    const size = opts.size || (stage.isPortrait ? 42 : 36);
    const family = withFont('Georgia, "Iowan Old Style", "Times New Roman", serif');
    const { lines, maxLineW } = layoutBalancedCaption(ctx, cleanText, `italic 600 ${size}px ${family}`, innerWrapW);
    const bw = maxLineW + 52;
    const bh = lines.length * size + (lines.length - 1) * 8 + 26;
    const bx = W * 0.5 - bw * 0.5;
    const by = baseY - bh * 0.5 + lift;

    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.fillStyle = "rgba(11, 25, 18, 0.82)";
    ctx.beginPath();
    ctx.roundRect(bx, by, bw, bh, 10);
    ctx.fill();
    ctx.strokeStyle = "rgba(253, 224, 71, 0.32)";
    ctx.lineWidth = 1.2;
    ctx.stroke();
    ctx.restore();

    drawCaptionLines(stage, lines, W * 0.5, by + bh * 0.5, size, 8, {
      weight: 600,
      style: "italic",
      family,
      color: opts.color || "#F8FAFC",
      align: "center",
      maxWidth: innerWrapW,
      alpha,
    });
    return;
  }

  // 6. Dark pill with a coloured bar
  if (stylePreset === "swiss_brutal") {
    const size = opts.size || (stage.isPortrait ? 42 : 36);
    const family = FONT;
    const { lines, maxLineW } = layoutBalancedCaption(ctx, cleanText, `600 ${size}px ${family}`, innerWrapW);
    const bw = maxLineW + 56;
    const bh = lines.length * size + (lines.length - 1) * 8 + 24;
    const bx = W * 0.5 - bw * 0.5;
    const by = baseY - bh * 0.5 + lift;

    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.shadowColor = "rgba(0, 0, 0, 0.24)";
    ctx.shadowBlur = 18;
    ctx.shadowOffsetY = 6;
    ctx.fillStyle = opts.bg || "rgba(17, 17, 20, 0.92)";
    ctx.beginPath();
    ctx.roundRect(bx, by, bw, bh, 8);
    ctx.fill();
    ctx.shadowColor = "transparent";
    ctx.strokeStyle = "rgba(255, 255, 255, 0.14)";
    ctx.lineWidth = 1;
    ctx.stroke();
    ctx.fillStyle = opts.accent || "#FF4F1F";
    ctx.beginPath();
    ctx.roundRect(bx + 6, by + 6, 4, bh - 12, 2);
    ctx.fill();
    ctx.restore();

    drawCaptionLines(stage, lines, W * 0.5 + 3, by + bh * 0.5 + 1, size, 8, {
      weight: 600,
      family,
      color: opts.color || "#FAFAFA",
      align: "center",
      maxWidth: innerWrapW,
      alpha,
    });
    return;
  }

  // 7. Video deck bar
  if (stylePreset === "vhs_osd") {
    const size = opts.size || (stage.isPortrait ? 42 : 36);
    const family = withFont('"JetBrains Mono", ui-monospace, Menlo, monospace');
    const { lines, maxLineW } = layoutBalancedCaption(ctx, cleanText, `600 ${size}px ${family}`, innerWrapW);
    const bw = maxLineW + 48;
    const bh = lines.length * size + (lines.length - 1) * 8 + 22;
    const bx = W * 0.5 - bw * 0.5;
    const by = baseY - bh * 0.5 + lift;

    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.fillStyle = "rgba(8, 10, 16, 0.86)";
    ctx.fillRect(bx, by, bw, bh);
    ctx.fillStyle = "#EF4444";
    ctx.fillRect(bx, by, 4, bh);
    ctx.strokeStyle = "rgba(255,255,255,0.18)";
    ctx.lineWidth = 1;
    ctx.strokeRect(bx, by, bw, bh);
    ctx.restore();

    drawCaptionLines(stage, lines, W * 0.5 + 2, by + bh * 0.5 + 1, size, 8, {
      weight: 600,
      family,
      color: "#F8FAFC",
      align: "center",
      maxWidth: innerWrapW,
      alpha,
    });
    return;
  }

  // 8. Pixel game dialog frame
  if (stylePreset === "rpg_pixel") {
    const size = opts.size || (stage.isPortrait ? 42 : 36);
    const family = withFont('"JetBrains Mono", ui-monospace, "Courier New", monospace');
    const { lines, maxLineW } = layoutBalancedCaption(ctx, cleanText, `700 ${size}px ${family}`, innerWrapW);
    const bw = maxLineW + 56;
    const bh = lines.length * size + (lines.length - 1) * 8 + 28;
    const bx = W * 0.5 - bw * 0.5;
    const by = baseY - bh * 0.5 + lift;

    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.fillStyle = opts.bg || "rgba(15, 23, 42, 0.94)";
    ctx.fillRect(bx, by, bw, bh);
    ctx.strokeStyle = "#F8FAFC";
    ctx.lineWidth = 3;
    ctx.strokeRect(bx + 1.5, by + 1.5, bw - 3, bh - 3);
    ctx.strokeStyle = opts.accent || "#38BDF8";
    ctx.lineWidth = 1.5;
    ctx.strokeRect(bx + 7, by + 7, bw - 14, bh - 14);
    ctx.restore();

    drawCaptionLines(stage, lines, W * 0.5, by + bh * 0.5 + 1, size, 8, {
      weight: 700,
      family,
      color: opts.color || "#F8FAFC",
      align: "center",
      maxWidth: innerWrapW,
      alpha,
    });
    return;
  }

  // 9. Quiet serif pill
  if (stylePreset === "minimal_whisper") {
    const size = opts.size || (stage.isPortrait ? 42 : 36);
    const family = withFont('Georgia, "Iowan Old Style", serif');
    const { lines, maxLineW } = layoutBalancedCaption(ctx, cleanText, `500 ${size}px ${family}`, innerWrapW);
    const bw = maxLineW + 44;
    const bh = lines.length * size + (lines.length - 1) * 8 + 20;
    const bx = W * 0.5 - bw * 0.5;
    const by = baseY - bh * 0.5 + lift;

    const isDarkText = opts.color && /^#(0|1|2|3)/.test(opts.color);
    ctx.save();
    ctx.globalAlpha = alpha;
    ctx.fillStyle = isDarkText ? "rgba(250, 248, 244, 0.82)" : "rgba(8, 9, 13, 0.72)";
    ctx.beginPath();
    ctx.roundRect(bx, by, bw, bh, 999);
    ctx.fill();
    ctx.restore();

    drawCaptionLines(stage, lines, W * 0.5, by + bh * 0.5 + 1, size, 8, {
      weight: 500,
      letterSpacing: 0.3,
      family,
      color: opts.color || "#F1F5F9",
      align: "center",
      maxWidth: innerWrapW,
      alpha,
    });
    return;
  }

  // 10. Default: "glass_spatial", a frosted dark pill
  const size = opts.size || (stage.isPortrait ? 42 : 36);
  const family = FONT;
  const { lines, maxLineW } = layoutBalancedCaption(ctx, cleanText, `500 ${size}px ${family}`, innerWrapW);
  const bw = maxLineW + 52;
  const bh = lines.length * size + (lines.length - 1) * 8 + 24;
  const bx = W * 0.5 - bw * 0.5;
  const by = baseY - bh * 0.5 + lift;

  ctx.save();
  ctx.globalAlpha = alpha;
  ctx.shadowColor = "rgba(0, 0, 0, 0.38)";
  ctx.shadowBlur = 20;
  ctx.shadowOffsetY = 6;
  const grad = ctx.createLinearGradient(bx, by, bx, by + bh);
  grad.addColorStop(0, opts.bgTop || "rgba(24, 27, 38, 0.86)");
  grad.addColorStop(1, opts.bgBottom || "rgba(10, 12, 20, 0.92)");
  ctx.fillStyle = grad;
  ctx.beginPath();
  ctx.roundRect(bx, by, bw, bh, lines.length > 1 ? 14 : 999);
  ctx.fill();
  ctx.shadowColor = "transparent";
  ctx.strokeStyle = opts.border || "rgba(255, 255, 255, 0.16)";
  ctx.lineWidth = 1;
  ctx.stroke();
  ctx.restore();

  drawCaptionLines(stage, lines, W * 0.5, by + bh * 0.5 + 1, size, 8, {
    weight: 500,
    family,
    color: opts.color || "#FAFAFA",
    align: "center",
    maxWidth: innerWrapW,
    alpha,
  });
}

export function drawCinemaAtmosphere(stage, t, opts = {}) {
  const ctx = stage.ctx;
  const W = stage.W;
  const H = stage.H;
  const {
    vignette = 0.38,
    letterbox = 0,
    sprockets = false,
    lightLeak = 0,
    scanlines = 0,
    grain = 0,
  } = opts;

  ctx.save();
  if (vignette > 0) {
    const r = Math.hypot(W, H) * 0.55;
    const vg = ctx.createRadialGradient(W * 0.5, H * 0.5, r * 0.44, W * 0.5, H * 0.5, r);
    vg.addColorStop(0, "rgba(0,0,0,0)");
    vg.addColorStop(1, `rgba(0,0,0,${vignette})`);
    ctx.fillStyle = vg;
    ctx.fillRect(0, 0, W, H);
  }

  if (lightLeak > 0) {
    const lx = W * (0.15 + 0.7 * (0.5 + 0.5 * Math.sin(t * 0.7)));
    const ly = H * 0.2;
    const lg = ctx.createRadialGradient(lx, ly, 20, lx, ly, W * 0.55);
    lg.addColorStop(0, `rgba(255, 120, 40, ${0.2 * lightLeak})`);
    lg.addColorStop(0.5, `rgba(255, 45, 95, ${0.08 * lightLeak})`);
    lg.addColorStop(1, "rgba(0,0,0,0)");
    ctx.globalCompositeOperation = "screen";
    ctx.fillStyle = lg;
    ctx.fillRect(0, 0, W, H);
    ctx.globalCompositeOperation = "source-over";
  }

  if (scanlines > 0) {
    ctx.fillStyle = `rgba(0, 0, 0, ${scanlines})`;
    for (let y = 0; y < H; y += 4) {
      ctx.fillRect(0, y, W, 1.5);
    }
  }

  if (grain > 0) {
    const count = Math.round(110 * grain);
    for (let i = 0; i < count; i++) {
      const gx = ((i * 7919 + Math.floor(t * 30) * 104729) % 10000) / 10000;
      const gy = ((i * 6271 + Math.floor(t * 30) * 88607) % 10000) / 10000;
      ctx.fillStyle = i % 3 === 0 ? `rgba(255,255,255,${0.07 * grain})` : `rgba(0,0,0,${0.1 * grain})`;
      ctx.fillRect(gx * W, gy * H, 2, 2);
    }
  }

  if (letterbox > 0 && !stage.isPortrait) {
    const bh = Math.round(H * letterbox);
    ctx.fillStyle = "#050608";
    ctx.fillRect(0, 0, W, bh);
    ctx.fillRect(0, H - bh, W, bh);
  }

  if (sprockets) {
    const stripW = stage.isPortrait ? 40 : 48;
    ctx.fillStyle = "#0A0A0A";
    ctx.fillRect(0, 0, stripW, H);
    ctx.fillRect(W - stripW, 0, stripW, H);
    const holeH = 24;
    const holeW = 16;
    const step = 50;
    const scroll = (t * 160) % step;
    ctx.fillStyle = "#E7E2D5";
    for (let y = -step + scroll; y < H + step; y += step) {
      ctx.beginPath();
      ctx.roundRect(stripW * 0.5 - holeW * 0.5, y, holeW, holeH, 4);
      ctx.roundRect(W - stripW * 0.5 - holeW * 0.5, y, holeW, holeH, 4);
      ctx.fill();
    }
  }
  ctx.restore();
}
