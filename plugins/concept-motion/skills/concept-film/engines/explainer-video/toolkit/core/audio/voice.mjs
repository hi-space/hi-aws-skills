/**
 * concept-film, explainer-video engine · core/audio/voice.mjs
 * Decides which voice a film gets, and has the narration read aloud. No voice is the default.
 */

import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { pythonWith } from "../env.mjs";

/**
 * null for a film without a voice, or { engine, offset, ... }. A film stays without one unless an option asks for it,
 * also when the page has narration. Only `online` leads to a network request.
 */
export function planVoice(narration, { file, local = false, online = false, name, offset } = {}) {
  const asked = [file && "--voice-file", local && "--local-voice", online && "--online-voice"].filter(Boolean);
  if (asked.length > 1) throw new Error(`Choose one voice, not ${asked.join(" and ")}.`);
  if (!asked.length) {
    if (name || offset !== undefined) throw new Error("--voice-name and --voice-offset need --voice-file, --local-voice or --online-voice.");
    return null;
  }
  if (offset !== undefined && !(offset >= 0)) throw new Error("--voice-offset must be 0 or more.");
  if (file) {
    if (name) throw new Error("--voice-name does not apply to a recording.");
    if (!fs.existsSync(file)) throw new Error(`There is no recording at ${file}.`);
    return { engine: "recording", file, offset: offset ?? 0 };
  }
  if (!narration?.length) throw new Error(`${asked[0]} reads the film's narration aloud, but the film page has none.`);
  const timed = typeof narration !== "string"; // [{ at, text }]
  if (timed && offset) throw new Error("--voice-offset does not apply to narration lines that have their own times.");
  return { engine: online ? "edge-tts" : "macos-say", narration, timed, name, offset: timed ? 0 : (offset ?? 0.25) };
}

/** Runs one of the scripts in this folder. What it says on failure becomes the error. */
export function runPython(modules, script, args) {
  const file = fileURLToPath(new URL(script, import.meta.url));
  try {
    return JSON.parse(execFileSync(pythonWith(...modules), [file, ...args], { encoding: "utf-8", stdio: "pipe" }).trim().split("\n").pop());
  } catch (e) {
    throw new Error(String(e.stderr || e.message).trim().slice(-1500));
  }
}

/** Has a plan from `planVoice` read aloud into `dir`. Returns { engine, voice, wav, srt }. */
export function speak(plan, { lang, duration }, dir) {
  if (plan.engine === "recording") return { engine: plan.engine, voice: path.basename(plan.file), wav: plan.file, srt: null };
  const [wav, srt] = [path.join(dir, "voice.wav"), path.join(dir, "voice.srt")];
  const args = ["--out-wav", wav, "--out-srt", srt, "--srt-offset", String(plan.offset), "--lang", lang || "en"];
  const text = path.join(dir, plan.timed ? "lines.json" : "text.txt");
  fs.writeFileSync(text, plan.timed ? JSON.stringify(plan.narration) : plan.narration);
  args.push(...(plan.timed ? ["--lines-file", text, "--film-duration", String(duration)] : ["--script-file", text]));
  if (plan.name) args.push("--voice", plan.name);
  if (plan.engine === "edge-tts") args.push("--online");
  return { ...runPython([], "tts_align.py", args), wav, srt: fs.existsSync(srt) ? srt : null };
}
