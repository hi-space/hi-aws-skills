/**
 * concept-film, explainer-video engine · core/runtime/stage.js
 * The film's stage: one 2D canvas in 16:9 or 9:16, drawn as a pure function of time, with a list of every text box
 * that `readcheck` uses to find cut-off and overlapping text.
 */

import { clamp, lerp, noise2D, withAlpha, Easing } from "./motion.js";
import { FONT, withFont } from "./font.js";

export { FONT };

export const ASPECT_PRESETS = {
  "16:9": { width: 1920, height: 1080, safeX: 96, safeTop: 72, safeBottom: 92, isPortrait: false },
  "9:16": { width: 1080, height: 1920, safeX: 72, safeTop: 140, safeBottom: 220, isPortrait: true },
};

export function parseAspectParam(raw) {
  if (!raw) return "16:9";
  const v = String(raw).toLowerCase().replace("x", ":");
  if (v === "9:16" || v === "portrait" || v === "vertical" || v === "shorts") return "9:16";
  return "16:9";
}

export class ExplainerStage {
  constructor(options = {}) {
    const params = new URLSearchParams(typeof window !== "undefined" ? window.location.search : "");
    this.aspect = parseAspectParam(params.get("aspect") || options.aspect || "16:9");
    this.captureMode = params.get("capture") === "1" || options.capture === true;
    this.showSafeGuide = params.get("safe") === "1";
    this.showCaptions = params.get("nocap") !== "1"; // off: does the picture explain it without words?

    this.meta = {
      id: options.id || "explainer-demo",
      title: options.title || document.title || "",
      lang: options.lang || document.documentElement.lang || "en",
      aspects: options.aspects || Object.keys(ASPECT_PRESETS), // a film drawn for one format says so: ["16:9"]
      duration: options.duration || 15,
      fps: options.fps || 30,
      chapters: options.chapters || [],
      captions: options.captions || [],
      events: options.events || [],
      bgm: options.bgm,
      bgmGain: options.bgmGain,
      narration: options.narration,
      bg: options.bg || "#0B0F17",
    };

    this.container = options.container || document.body;
    this._setupDOM();
    this._applyDimensions();

    this.currentTime = 0;
    this.frameTexts = [];
    this.renderCallback = null;

    this._bindGlobals();
    window.addEventListener("resize", () => this._fitViewport());
  }

  _setupDOM() {
    document.documentElement.style.margin = "0";
    document.documentElement.style.padding = "0";
    document.documentElement.style.background = "#06080D";
    document.body.style.margin = "0";
    document.body.style.padding = "0";
    document.body.style.overflow = "hidden";
    document.body.style.background = "#06080D";
    document.body.style.display = "flex";
    document.body.style.alignItems = "center";
    document.body.style.justifyContent = "center";
    document.body.style.width = "100vw";
    document.body.style.height = "100vh";
    document.body.style.fontFamily = FONT;

    this.wrapper = document.createElement("div");
    this.wrapper.id = "explainer-stage-wrapper";
    this.wrapper.style.position = "relative";
    this.wrapper.style.overflow = "hidden";
    this.wrapper.style.boxShadow = this.captureMode ? "none" : "0 24px 80px rgba(0,0,0,0.65)";

    // Optional WebGL / Three.js background layer
    this.glContainer = document.createElement("div");
    this.glContainer.style.position = "absolute";
    this.glContainer.style.inset = "0";
    this.glContainer.style.pointerEvents = "none";
    this.wrapper.appendChild(this.glContainer);

    // Optional Deterministic CSS3 / SVG / Glassmorphism / 3D Perspective DOM Layer (1:1 logical W x H)
    this.domLayer = document.createElement("div");
    this.domLayer.id = "explainer-dom-layer";
    this.domLayer.style.position = "absolute";
    this.domLayer.style.left = "0";
    this.domLayer.style.top = "0";
    this.domLayer.style.transformOrigin = "0 0";
    this.domLayer.style.overflow = "hidden";
    this.domLayer.style.pointerEvents = "none";
    this.wrapper.appendChild(this.domLayer);

    // Primary 2D HiDPI Canvas (sits above domLayer for captions, particles & transitions)
    this.canvas = document.createElement("canvas");
    this.canvas.id = "explainer-canvas";
    this.canvas.style.position = "absolute";
    this.canvas.style.inset = "0";
    this.canvas.style.width = "100%";
    this.canvas.style.height = "100%";
    this.canvas.style.display = "block";
    this.canvas.style.pointerEvents = "none";
    this.wrapper.appendChild(this.canvas);
    this.ctx = this.canvas.getContext("2d");

    this.container.appendChild(this.wrapper);
  }

  _applyDimensions() {
    const preset = ASPECT_PRESETS[this.aspect];
    this.W = preset.width;
    this.H = preset.height;
    this.isPortrait = preset.isPortrait;
    this.safe = {
      x: preset.safeX,
      y: preset.safeTop,
      w: preset.width - preset.safeX * 2,
      h: preset.height - preset.safeTop - preset.safeBottom,
      left: preset.safeX,
      right: preset.width - preset.safeX,
      top: preset.safeTop,
      bottom: preset.height - preset.safeBottom,
    };

    // Render crisp 1:1 logical video buffer (1920x1080 or 1080x1920)
    this.canvas.width = this.W;
    this.canvas.height = this.H;
    this.domLayer.style.width = `${this.W}px`;
    this.domLayer.style.height = `${this.H}px`;
    this._fitViewport();
    if (this._onResizeHook) {
      this._onResizeHook(this.W, this.H, this.isPortrait);
    }
  }

  _fitViewport() {
    if (this.captureMode) {
      this._viewScale = 1;
      this.wrapper.style.width = `${this.W}px`;
      this.wrapper.style.height = `${this.H}px`;
      this.domLayer.style.transform = "scale(1)";
      document.body.style.width = `${this.W}px`;
      document.body.style.height = `${this.H}px`;
      return;
    }
    const vw = window.innerWidth;
    const vh = window.innerHeight;
    const scale = Math.min(vw / this.W, vh / this.H);
    this._viewScale = scale;
    this.wrapper.style.width = `${Math.round(this.W * scale)}px`;
    this.wrapper.style.height = `${Math.round(this.H * scale)}px`;
    this.domLayer.style.transform = `scale(${scale})`;
  }

  setAspect(aspect) {
    const next = parseAspectParam(aspect);
    if (next === this.aspect) return;
    this.aspect = next;
    this._applyDimensions();
    this.seekTo(this.currentTime);
  }

  onResize(fn) {
    this._onResizeHook = fn;
  }

  _bindGlobals() {
    window.EXPLAINER_META = this.meta;
    window.DUR = this.meta.duration;
    window.EV = this.meta.events;
    window.STAGE = this;
    window.seekTo = (t) => this.seekTo(t);
    window.render = (t) => this.seekTo(t);
    window.__EXPLAINER_READCHECK__ = (t) => {
      if (typeof t === "number") this.seekTo(t);
      const allTexts = this.frameTexts.slice();
      if (this.domLayer && this.domLayer.children.length > 0) {
        const wrapRect = this.wrapper.getBoundingClientRect();
        const invScale = wrapRect.width > 0 ? this.W / wrapRect.width : 1;
        const nodes = this.domLayer.querySelectorAll("[data-rc]");
        nodes.forEach((el) => {
          const st = window.getComputedStyle(el);
          const op = parseFloat(st.opacity || "1");
          if (st.display === "none" || st.visibility === "hidden" || op < 0.25) return;
          const txt = (el.textContent || "").trim();
          if (!txt) return;
          const r = el.getBoundingClientRect();
          if (r.width < 2 || r.height < 2) return;
          allTexts.push({
            text: txt.slice(0, 80),
            role: el.getAttribute("data-rc") || "dom",
            size: Math.round(parseFloat(st.fontSize)),
            x0: Math.round((r.left - wrapRect.left) * invScale),
            y0: Math.round((r.top - wrapRect.top) * invScale),
            x1: Math.round((r.right - wrapRect.left) * invScale),
            y1: Math.round((r.bottom - wrapRect.top) * invScale),
            alpha: Number(op.toFixed(2)),
          });
        });
      }
      return {
        id: this.meta.id,
        time: this.currentTime,
        aspect: this.aspect,
        width: this.W,
        height: this.H,
        safe: this.safe,
        texts: allTexts,
      };
    };
  }

  /**
   * Anti-Slideshow Virtual Camera transform around canvas center + optional deterministic micro-shake.
   */
  useCamera(cam = {}, drawFn) {
    const {
      x = 0, // offset in logical pixels (positive = camera moves right, world shifts left)
      y = 0,
      zoom = 1,
      rotate = 0,
      shake = 0,
      t = this.currentTime,
      seed = 77,
    } = cam;

    const ctx = this.ctx;
    ctx.save();
    const sx = shake > 0 ? noise2D(t * 19.3, 1.7, seed) * shake : 0;
    const sy = shake > 0 ? noise2D(3.1, t * 21.7, seed + 5) * shake : 0;
    const sr = shake > 0 ? noise2D(t * 14.1, 8.2, seed + 11) * (shake * 0.0006) : 0;

    ctx.translate(this.W * 0.5 + sx, this.H * 0.5 + sy);
    ctx.scale(zoom, zoom);
    if (rotate || sr) ctx.rotate(rotate + sr);
    ctx.translate(-this.W * 0.5 - x, -this.H * 0.5 - y);

    drawFn(ctx);
    ctx.restore();
  }

  /**
   * Draw text AND automatically register its screen-space bounding box for readcheck QA.
   */
  drawText(text, x, y, opts = {}) {
    const str = String(text ?? "");
    if (!str.trim()) return { width: 0, height: 0 };

    const {
      size = 36,
      weight = 700,
      style = "normal",
      color = "#FFFFFF",
      align = "left",
      baseline = "alphabetic",
      alpha = 1,
      letterSpacing = 0,
      maxWidth = null,
      strokeColor = null,
      strokeWidth = 0,
      shadowBlur = 0,
      shadowColor = "rgba(0,0,0,0.45)",
      decorative = false, // set true for background watermarks not meant for readcheck
      role = "body",
    } = opts;
    const family = withFont(opts.family);

    const ctx = this.ctx;
    ctx.save();
    ctx.globalAlpha *= clamp(alpha, 0, 1);
    let effectiveSize = size;
    ctx.font = `${style} ${weight} ${effectiveSize.toFixed(1)}px ${family}`;
    ctx.textAlign = align;
    ctx.textBaseline = baseline;
    if ("letterSpacing" in ctx) {
      ctx.letterSpacing = `${letterSpacing}px`;
    }

    // Proportional font-size fit when maxWidth is set — NEVER horizontally squash glyphs!
    let m = ctx.measureText(str);
    if (maxWidth && maxWidth > 10 && m.width > maxWidth) {
      const ratio = maxWidth / m.width;
      effectiveSize = Math.max(11, size * ratio);
      ctx.font = `${style} ${weight} ${effectiveSize.toFixed(1)}px ${family}`;
      if ("letterSpacing" in ctx && letterSpacing !== 0) {
        ctx.letterSpacing = `${(letterSpacing * ratio).toFixed(2)}px`;
      }
      m = ctx.measureText(str);
    }

    if (shadowBlur > 0) {
      ctx.shadowBlur = shadowBlur;
      ctx.shadowColor = shadowColor;
    }

    if (strokeColor && strokeWidth > 0) {
      ctx.strokeStyle = strokeColor;
      ctx.lineWidth = strokeWidth * (effectiveSize / size);
      ctx.lineJoin = "round";
      ctx.strokeText(str, x, y);
    }

    ctx.fillStyle = color;
    ctx.fillText(str, x, y);

    // Measure local box & project through current CTM into canvas pixels
    const rawW = m.width;
    const ascent = m.actualBoundingBoxAscent || effectiveSize * 0.78;
    const descent = m.actualBoundingBoxDescent || effectiveSize * 0.22;

    let lx0 = x;
    if (align === "center") lx0 = x - rawW / 2;
    else if (align === "right" || align === "end") lx0 = x - rawW;
    const lx1 = lx0 + rawW;

    let ly0 = y - ascent;
    let ly1 = y + descent;
    if (baseline === "top" || baseline === "hanging") {
      ly0 = y;
      ly1 = y + effectiveSize;
    } else if (baseline === "middle") {
      ly0 = y - (ascent + descent) * 0.5;
      ly1 = y + (ascent + descent) * 0.5;
    } else if (baseline === "bottom" || baseline === "ideographic") {
      ly0 = y - effectiveSize;
      ly1 = y;
    }

    const effectiveAlpha = ctx.globalAlpha;
    if (!decorative && effectiveAlpha >= 0.25 && rawW > 2) {
      const ctm = ctx.getTransform();
      const pts = [
        ctm.transformPoint(new DOMPoint(lx0, ly0)),
        ctm.transformPoint(new DOMPoint(lx1, ly0)),
        ctm.transformPoint(new DOMPoint(lx1, ly1)),
        ctm.transformPoint(new DOMPoint(lx0, ly1)),
      ];
      const xs = pts.map((p) => p.x);
      const ys = pts.map((p) => p.y);
      this.frameTexts.push({
        text: str,
        role,
        size: Math.round(effectiveSize * Math.hypot(ctm.c, ctm.d)), // px in the frame, after the camera
        x0: Math.round(Math.min(...xs)),
        y0: Math.round(Math.min(...ys)),
        x1: Math.round(Math.max(...xs)),
        y1: Math.round(Math.max(...ys)),
        alpha: Number(effectiveAlpha.toFixed(2)),
      });
    }

    ctx.restore();
    return { width: rawW, height: ascent + descent };
  }

  /**
   * Multi-line wrapped text helper with automatic readcheck registration per line.
   */
  drawParagraph(text, x, y, maxWidth, lineHeight, opts = {}) {
    const words = String(text ?? "").split(/\s+/).filter(Boolean);
    if (!words.length) return 0;
    const {
      size = 32,
      weight = 600,
      style = "normal",
    } = opts;
    const family = withFont(opts.family);

    const ctx = this.ctx;
    ctx.save();
    ctx.font = `${style} ${weight} ${Math.round(size)}px ${family}`;
    const lines = [];
    let current = words[0];
    for (let i = 1; i < words.length; i++) {
      const candidate = `${current} ${words[i]}`;
      if (ctx.measureText(candidate).width <= maxWidth) {
        current = candidate;
      } else {
        lines.push(current);
        current = words[i];
      }
    }
    lines.push(current);
    ctx.restore();

    for (let i = 0; i < lines.length; i++) {
      this.drawText(lines[i], x, y + i * lineHeight, { ...opts, maxWidth });
    }
    return lines.length * lineHeight;
  }

  /**
   * Pill badge with label text.
   */
  drawChip(label, x, y, opts = {}) {
    const {
      size = 20,
      weight = 700,
      padX = 18,
      padY = 9,
      bg = "rgba(255,255,255,0.1)",
      border = "rgba(255,255,255,0.22)",
      color = "#FFFFFF",
      align = "left",
      alpha = 1,
      dotColor = null,
      radius = 999,
    } = opts;
    const family = withFont(opts.family);

    const ctx = this.ctx;
    ctx.save();
    ctx.globalAlpha *= clamp(alpha, 0, 1);
    ctx.font = `${weight} ${Math.round(size)}px ${family}`;
    const tw = ctx.measureText(label).width;
    const dotSpace = dotColor ? size * 0.95 : 0;
    const w = tw + padX * 2 + dotSpace;
    const h = size + padY * 2;
    let bx = x;
    if (align === "center") bx = x - w / 2;
    else if (align === "right") bx = x - w;

    ctx.beginPath();
    ctx.roundRect(bx, y, w, h, Math.min(radius, h / 2));
    ctx.fillStyle = bg;
    ctx.fill();
    if (border) {
      ctx.strokeStyle = border;
      ctx.lineWidth = 1.5;
      ctx.stroke();
    }

    if (dotColor) {
      ctx.beginPath();
      ctx.arc(bx + padX + size * 0.28, y + h / 2, size * 0.24, 0, Math.PI * 2);
      ctx.fillStyle = dotColor;
      ctx.fill();
    }
    ctx.restore();

    this.drawText(label, bx + padX + dotSpace, y + h / 2, {
      size,
      weight,
      family,
      color,
      align: "left",
      baseline: "middle",
      alpha,
      role: "chip",
    });

    return { x: bx, y, width: w, height: h };
  }

  /** The lines of a caption: as written with "\n", or else one line, or two of about equal width. Set ctx.font first. */
  captionLines(text, maxWidth) {
    const width = (line) => this.ctx.measureText(line).width;
    if (text.includes("\n") || width(text) <= maxWidth) return text.split("\n");
    const words = text.split(/\s+/);
    const splits = words.slice(1).map((_, i) => [words.slice(0, i + 1).join(" "), words.slice(i + 1).join(" ")]);
    const widest = (pair) => Math.max(...pair.map(width));
    return splits.length ? splits.reduce((best, pair) => (widest(pair) < widest(best) ? pair : best)) : [text];
  }

  /** Captions in a dark box inside the safe area, from cues `[{ start, end, text }]`. */
  drawCaptions(t, cues = this.meta.captions, opts = {}) {
    const active = this.showCaptions && (cues || []).find((c) => t >= c.start && t < c.end);
    if (!active) return;

    const {
      bg = "rgba(10, 14, 23, 0.84)",
      color = "#FFFFFF",
      accent = "#FACC15",
      size = this.isPortrait ? 42 : 36,
      y = this.safe.bottom - (this.isPortrait ? 52 : 28), // middle of the last line
    } = opts;

    const enter = Easing.easeOutCubic(clamp((t - active.start) / 0.16, 0, 1));
    const exit = Easing.easeOutCubic(clamp((active.end - t) / 0.14, 0, 1));
    const alpha = Math.min(enter, exit);
    const lift = lerp(12, 0, enter);

    const ctx = this.ctx;
    ctx.save();
    ctx.font = `700 ${size}px ${FONT}`;
    const maxW = this.safe.w - 48;
    const lines = this.captionLines(active.text, maxW);
    const lineH = Math.round(size * 1.34);
    const boxW = Math.min(maxW, Math.max(...lines.map((line) => ctx.measureText(line).width))) + 56;
    const boxH = lineH * lines.length + 14;
    const top = y - lineH / 2 - 7 - lineH * (lines.length - 1) + lift;

    ctx.globalAlpha = alpha;
    ctx.beginPath();
    ctx.roundRect(this.W / 2 - boxW / 2, top, boxW, boxH, 16);
    ctx.fillStyle = bg;
    ctx.fill();
    ctx.strokeStyle = withAlpha(accent, 0.45);
    ctx.lineWidth = 1.5;
    ctx.stroke();
    ctx.restore();

    lines.forEach((line, i) =>
      this.drawText(line, this.W / 2, top + 7 + lineH * (i + 0.5), {
        size,
        weight: 700,
        color,
        align: "center",
        baseline: "middle",
        maxWidth: maxW,
        alpha,
        role: "caption",
      })
    );
  }

  /**
   * Chapter progress bar along the bottom edge.
   */
  drawChapterRail(t, chapters = this.meta.chapters, opts = {}) {
    if (!chapters || !chapters.length) return;
    const {
      accent = "#38BDF8",
      track = "rgba(255,255,255,0.14)",
      textColor = "rgba(255,255,255,0.72)",
      activeTextColor = "#FFFFFF",
      height = 5,
    } = opts;

    const dur = Math.max(0.1, this.meta.duration);
    const y = this.H - (this.isPortrait ? 38 : 22);
    const x0 = this.safe.left;
    const totalW = this.safe.w;
    const gap = 10;
    const ctx = this.ctx;

    chapters.forEach((ch, idx) => {
      const start = ch.start ?? (idx / chapters.length) * dur;
      const end = ch.end ?? ((idx + 1) / chapters.length) * dur;
      const segX = x0 + (start / dur) * totalW;
      const segW = Math.max(20, ((end - start) / dur) * totalW - (idx < chapters.length - 1 ? gap : 0));
      const p = clamp((t - start) / Math.max(0.05, end - start), 0, 1);
      const isActive = t >= start && t < end;

      ctx.save();
      ctx.beginPath();
      ctx.roundRect(segX, y, segW, height, 3);
      ctx.fillStyle = track;
      ctx.fill();

      if (p > 0) {
        ctx.beginPath();
        ctx.roundRect(segX, y, Math.max(4, segW * p), height, 3);
        ctx.fillStyle = accent;
        ctx.fill();
      }
      ctx.restore();

      if (ch.title && (!this.isPortrait || chapters.length <= 4)) {
        this.drawText(ch.title, segX, y - 9, {
          size: this.isPortrait ? 16 : 15,
          weight: isActive ? 700 : 500,
          color: isActive ? activeTextColor : textColor,
          baseline: "bottom",
          maxWidth: segW - 6,
          decorative: true, // edge chrome indicator
        });
      }
    });
  }

  _drawSafeOverlay() {
    if (!this.showSafeGuide) return;
    const ctx = this.ctx;
    ctx.save();
    ctx.strokeStyle = "rgba(56, 189, 248, 0.65)";
    ctx.lineWidth = 2;
    ctx.setLineDash([10, 8]);
    ctx.strokeRect(this.safe.x, this.safe.y, this.safe.w, this.safe.h);
    ctx.restore();
  }

  seekTo(t) {
    this.currentTime = clamp(t, 0, this.meta.duration);
    this.frameTexts = [];
    this.ctx.setTransform(1, 0, 0, 1, 0, 0);
    this.ctx.clearRect(0, 0, this.W, this.H);

    if (this.renderCallback) {
      this.renderCallback(this.currentTime, this);
    }
    this._drawSafeOverlay();
    window.READY = true;
  }

  /** Draws the first frame. Outside the renderer (no `?capture=1`) the film then plays in a loop. */
  start(renderCallback) {
    this.renderCallback = renderCallback;
    this.seekTo(0);
    if (this.captureMode) return;

    let last = null;
    const tick = (now) => {
      if (last !== null) this.seekTo((this.currentTime + Math.min(0.1, (now - last) / 1000)) % this.meta.duration);
      last = now;
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  }
}
