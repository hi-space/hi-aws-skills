/**
 * The bundled Korean and Latin font (Pretendard, variable weight 45 to 920).
 *
 * Every module that draws text imports this one, and this one waits until the font is loaded. So a film's own
 * code starts with the font ready: text in the 2D canvas, in a texture and in the DOM has the right glyphs from
 * the first frame, and a missing font file stops the film instead of changing how it looks.
 */

const NAME = "Pretendard Variable";
const FILE = "/assets/fonts/PretendardVariable.woff2";

/** Font stack for on-screen text. Use it for `ctx.font` and CSS too: ctx.font = `800 64px ${FONT}`. */
export const FONT = `"${NAME}", Pretendard, -apple-system, "Apple SD Gothic Neo", "Noto Sans KR", sans-serif`;

/** Adds the bundled font to another stack, so Hangul in a Latin display face does not fall back to the system font. */
export function withFont(family = FONT) {
  if (family.includes(NAME)) return family;
  const generic = family.match(/(^|,)\s*(sans-serif|serif|monospace|system-ui)\s*$/);
  const named = generic ? family.slice(0, generic.index) : family;
  return [named, `"${NAME}"`, generic && generic[2]].filter(Boolean).join(", ");
}

if (typeof document !== "undefined") {
  const face = new FontFace(NAME, `url("${FILE}")`, { weight: "45 920" });
  document.fonts.add(face);
  try {
    await face.load();
  } catch {
    throw new Error(`The bundled font did not load. The film folder needs ${FILE.slice(1)}; new-film.mjs puts it there.`);
  }
}
