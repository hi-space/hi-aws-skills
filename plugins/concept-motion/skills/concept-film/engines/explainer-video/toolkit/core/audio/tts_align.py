#!/usr/bin/env python3
"""
concept-film, explainer-video engine · core/audio/tts_align.py
Reads the narration aloud and writes its captions (.srt).

- Default: the voice of macOS (`say`). Nothing leaves the computer.
- With --online: edge-tts, a neural voice. This sends the narration text to Microsoft's speech service.

When a voice cannot be made, the script stops with an error. It never swaps one engine for the other, and it never
writes a silent track.
"""

import argparse
import asyncio
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import wave

ONLINE_VOICES = {
    "en": "en-US-ChristopherNeural",
    "ko": "ko-KR-SunHiNeural",
    "zh": "zh-CN-YunxiNeural",
    "ja": "ja-JP-NanamiNeural",
}
LOCAL_VOICES = {"en": "Samantha", "ko": "Yuna", "zh": "Tingting", "ja": "Kyoko"}


def format_srt_time(sec: float) -> str:
    ms = max(0, round(sec * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def write_srt(cues: list, srt_path: str, offset: float = 0.0):
    with open(srt_path, "w", encoding="utf-8") as f:
        for n, c in enumerate(cues, 1):
            f.write(f"{n}\n{format_srt_time(c['start'] + offset)} --> {format_srt_time(c['end'] + offset)}\n{c['text']}\n\n")


def to_wav(source: str, out_wav: str) -> float:
    """48 kHz stereo, 16 bit. Returns the length in seconds."""
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", source, "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", out_wav], check=True)
    with wave.open(out_wav, "rb") as clip:
        return clip.getnframes() / clip.getframerate()


# ---------------------------------------------------------------------------
# The voice of this computer
# ---------------------------------------------------------------------------

def installed_voices() -> dict:
    """{voice name: language}, as `say` lists them: `Yuna                ko_KR    # 안녕하세요. ...`"""
    listing = subprocess.run(["say", "-v", "?"], check=True, capture_output=True, encoding="utf-8").stdout
    return dict(re.findall(r"^(.+?)\s+([a-z]{2,3})_\w+\s+#", listing, re.M))


def speak_local(text: str, out_wav: str, lang: str, voice: str = None) -> dict:
    if not shutil.which("say"):
        raise SystemExit("There is no local voice here: `say` comes with macOS only. Use a recording (--voice-file) instead.")
    voices = installed_voices()
    voice = voice or (LOCAL_VOICES.get(lang) if LOCAL_VOICES.get(lang) in voices else next((v for v, l in voices.items() if l == lang), None))
    if voice not in voices:  # `say` itself would go on with another voice
        known = ", ".join(v for v, l in voices.items() if l == lang) or "none"
        raise SystemExit(
            f'No local voice {f"""called "{voice}" """ if voice else ""}for "{lang}". Installed for this language: {known}. '
            "More can be added in System Settings > Accessibility > Spoken Content."
        )
    with tempfile.TemporaryDirectory() as tmp:
        script, aiff = os.path.join(tmp, "text.txt"), os.path.join(tmp, "voice.aiff")
        with open(script, "w", encoding="utf-8") as f:
            f.write(text)
        subprocess.run(["say", "-v", voice, "-o", aiff, "-f", script], check=True)
        duration = to_wav(aiff, out_wav)

    # `say` gives no times, so each sentence gets a share of the track by its length.
    sentences = [s.strip() for s in re.split(r"(?<=[.!?])\s+|(?<=[。！？])\s*", text) if s.strip()]
    share, at, cues = max(0.5, duration - 0.2) / sum(map(len, sentences)), 0.08, []
    for sentence in sentences:
        end = at + share * len(sentence)
        cues.append({"start": round(at, 3), "end": round(end - 0.04, 3), "text": sentence})
        at = end
    return {"engine": "macos-say", "voice": voice, "duration": round(duration, 3), "cues": cues}


# ---------------------------------------------------------------------------
# The online voice
# ---------------------------------------------------------------------------

async def stream_edge_tts(text: str, voice: str, rate: str, out_mp3: str) -> list:
    import edge_tts

    words = []
    with open(out_mp3, "wb") as audio:
        async for chunk in edge_tts.Communicate(text, voice=voice, rate=rate, boundary="WordBoundary").stream():
            if chunk["type"] == "audio":
                audio.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / 1e7
                words.append({"text": chunk["text"], "start": round(start, 3), "end": round(start + chunk["duration"] / 1e7, 3)})
    return words


def cues_from_words(words: list, text: str, max_words: int = 7) -> list:
    """Short captions with exact times. The service returns bare words, so spacing and punctuation come from the text."""
    at, starts = 0, []
    for word in words:
        found = text.find(word["text"], at)
        if found < 0:
            break
        starts.append(found)
        at = found + len(word["text"])
    if len(starts) == len(words):
        pieces = [text[a:b] for a, b in zip([0] + starts[1:], starts[1:] + [len(text)])]
    else:
        pieces = [word["text"] + " " for word in words]

    cues, first = [], 0
    for n, piece in enumerate(pieces):
        size = n - first + 1
        if n + 1 == len(pieces) or size >= max_words or (size >= 3 and re.search(r"[.!?,;:。！？，、]\s*$", piece)):
            start = words[first]["start"]
            caption = "".join(pieces[first : n + 1]).strip()
            cues.append({"start": start, "end": max(words[n]["end"], round(start + 0.45, 3)), "text": caption})
            first = n + 1
    return cues


def speak_online(text: str, out_wav: str, lang: str, voice: str = None, rate: str = "+0%") -> dict:
    voice = voice or ONLINE_VOICES.get(lang)
    if not voice:
        raise SystemExit(f'There is no default online voice for "{lang}". Name one with --voice-name; `edge-tts --list-voices` lists them.')
    with tempfile.TemporaryDirectory() as tmp:
        mp3 = os.path.join(tmp, "voice.mp3")
        for attempt in (1, 2):
            try:
                words = asyncio.run(stream_edge_tts(text, voice, rate, mp3))
                break
            except ImportError:
                raise SystemExit("The online voice needs one more package: python3 -m pip install edge-tts") from None
            except (TypeError, ValueError) as e:  # a malformed voice name or rate: trying again would not help
                raise SystemExit(f"The online voice did not accept the request. {e}") from None
            except Exception as e:  # a dropped connection or audio that was cut off
                if attempt == 2:
                    raise SystemExit(f"The online voice failed twice. {type(e).__name__}: {e}") from None
                time.sleep(2)
        duration = to_wav(mp3, out_wav)
    return {"engine": "edge-tts", "voice": voice, "duration": round(duration, 3), "cues": cues_from_words(words, text)}


# ---------------------------------------------------------------------------
# One text, or lines at their own times
# ---------------------------------------------------------------------------

def read_lines(path: str) -> list:
    with open(path, encoding="utf-8") as f:
        lines = json.load(f)
    if not isinstance(lines, list) or not lines:
        raise SystemExit("Narration lines must be a list of { at, text }")
    for n, line in enumerate(lines, 1):
        at, text = (line.get("at"), line.get("text")) if isinstance(line, dict) else (None, None)
        if not isinstance(at, (int, float)) or not 0 <= at < float("inf") or not isinstance(text, str) or not text.strip():
            raise SystemExit(f'Narration line {n} needs "at" (seconds, 0 or more) and "text"')
    lines = sorted(lines, key=lambda line: line["at"])
    for line, following in zip(lines, lines[1:]):
        if line["at"] == following["at"]:
            raise SystemExit(f'Two narration lines start at {line["at"]:g} s')
    return lines


def speak_lines(lines: list, out_wav: str, film_duration: float, speak) -> dict:
    """Speaks each line at its own time and joins them into one track. All times are seconds into that track."""
    if film_duration is not None and lines[-1]["at"] >= film_duration:
        raise SystemExit(f'The narration line at {lines[-1]["at"]:g} s starts after the film ends at {film_duration:g} s')
    rate, frame_bytes = 48000, 4  # what to_wav writes
    limits = [line["at"] for line in lines[1:]] + [film_duration]
    cues, too_long, part = [], [], None
    with tempfile.TemporaryDirectory() as tmp, wave.open(out_wav, "wb") as track:
        track.setparams((2, 2, rate, 0, "NONE", "not compressed"))
        written = 0
        for n, (line, limit) in enumerate(zip(lines, limits), 1):
            part_wav = os.path.join(tmp, f"{n}.wav")
            part = speak(line["text"].strip(), part_wav)
            spoken = part["cues"][-1]["end"] if part["cues"] else part["duration"]
            if limit is not None and line["at"] + spoken > limit:
                what = "the film ends" if n == len(lines) else "the next line starts"
                over = line["at"] + spoken - limit
                too_long.append(f'the line at {line["at"]:g} s ("{line["text"][:40]}") is {over:.2f} s too long, {what} at {limit:g} s')
            cues += [{**c, "start": round(c["start"] + line["at"], 3), "end": round(c["end"] + line["at"], 3)} for c in part["cues"]]
            with wave.open(part_wav, "rb") as clip:
                sound = clip.readframes(clip.getnframes())
            start = round(line["at"] * rate)
            if limit is not None:
                sound = sound[: (round(limit * rate) - start) * frame_bytes]  # only the quiet tail, when the line fits
            track.writeframes(bytes((start - written) * frame_bytes) + sound)
            written = start + len(sound) // frame_bytes
    if too_long:
        raise SystemExit("Narration does not fit: " + "; ".join(too_long))
    return {**part, "duration": round(written / rate, 3), "cues": cues}


def main():
    p = argparse.ArgumentParser(description="Read the narration aloud with the voice of this computer, and write its captions")
    p.add_argument("--text", help="One narration text")
    p.add_argument("--script-file", help="Text file with the narration")
    p.add_argument("--lines-file", help="JSON list of { at, text }: speak each line at its own time")
    p.add_argument("--film-duration", type=float, help="With --lines-file: the last line must end before this time")
    p.add_argument("--lang", default="en", help="Language of the text: ko, en, ja, zh or another code")
    p.add_argument("--voice", help="Voice name; the default depends on the language")
    p.add_argument("--online", action="store_true",
                   help="Use a neural voice from Microsoft's speech service. The narration text is sent to Microsoft, "
                        "so use it only after the user has agreed. Needs the edge-tts package")
    p.add_argument("--rate", default="+0%", help="Speed of the online voice, for example +5%%")
    p.add_argument("--out-wav", required=True, help="WAV file to write (48 kHz stereo)")
    p.add_argument("--out-srt", help="Captions file to write")
    p.add_argument("--srt-offset", type=float, default=0.0, help="Seconds before the voice starts in the film, added to the captions")
    args = p.parse_args()

    lang = args.lang.lower().split("-")[0]

    def speak(text, out_wav):
        if args.online:
            return speak_online(text, out_wav, lang, args.voice, args.rate)
        return speak_local(text, out_wav, lang, args.voice)

    if args.lines_file:
        voice = speak_lines(read_lines(args.lines_file), args.out_wav, args.film_duration, speak)
    else:
        text = args.text
        if args.script_file:
            with open(args.script_file, encoding="utf-8") as f:
                text = f.read()
        if not (text or "").strip():
            raise SystemExit("Give --text, --script-file or --lines-file")
        voice = speak(text.strip(), args.out_wav)
    if args.out_srt and voice["cues"]:
        write_srt(voice["cues"], args.out_srt, args.srt_offset)
    print(json.dumps({**voice, "cues": len(voice["cues"])}, ensure_ascii=False))


if __name__ == "__main__":
    main()
