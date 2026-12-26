#!/usr/bin/env python3
"""
concept-film, explainer-video engine · core/audio/mix.py
Mixes the sound of a film to one WAV of exactly the film's length:
1. The sound effects, each at its event's time (`[{t, sfx, gain, pan}]`).
2. The music bed, 9 dB quieter while somebody speaks.
3. The voice, if there is one, brought to one level first: a quiet recording is as clear as a loud one.
4. Loudness -14 LUFS with peaks under -1.5 dBTP, the level large video sites play at.
"""

import argparse
import json
import os
import re
import subprocess
import tempfile
import wave
import numpy as np
from scipy.ndimage import uniform_filter1d
from synth_audio import SR, synth_bgm, synth_sfx, write_wav_stereo

VOICE_LUFS = -18.0  # level of every voice before it meets the music; the macOS voices are close to it


def read_wav_stereo(path: str) -> np.ndarray:
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        norm_wav = tf.name
    try:
        subprocess.run([
            "ffmpeg", "-y", "-i", path, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", norm_wav
        ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with wave.open(norm_wav, "rb") as wf:
            raw = wf.readframes(wf.getnframes())
            arr = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
            return arr.reshape(-1, 2)
    finally:
        if os.path.exists(norm_wav):
            os.unlink(norm_wav)


def compute_ducking_envelope(voice: np.ndarray, total_n: int, duck_db: float = -9.0) -> np.ndarray:
    if voice is None:
        return np.ones(total_n)
    level = uniform_filter1d(np.max(np.abs(voice), axis=1), int(0.12 * SR), mode="constant")
    active = uniform_filter1d((level > 0.015).astype(np.float64), int(0.22 * SR), mode="constant")
    return 1.0 - np.clip(active * 1.25, 0.0, 1.0) * (1.0 - 10.0 ** (duck_db / 20.0))


def loudness(path: str) -> float:
    """Integrated loudness in LUFS, measured by FFmpeg (EBU R128). Silence is about -70."""
    log = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128", "-f", "null", "-"],
        check=True, capture_output=True, text=True,
    ).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+|-?inf) LUFS", log)[-1])


def bring_to(target: float, premix: str, out_wav: str):
    """
    Raises the whole mix by one gain, so the balance stays, and holds back only the peaks. The limiter runs at 192 kHz
    because peaks between two samples count too. Limiting costs a little loudness, which the next rounds give back.
    """
    gain = target - loudness(premix)
    for _ in range(4):
        limiter = "alimiter=limit=0.8:attack=3:release=120:level=disabled"
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-i", premix, "-af", f"volume={gain:.2f}dB,aresample={SR * 4},{limiter}",
            "-ar", str(SR), "-ac", "2", out_wav,
        ], check=True)
        missing = target - loudness(out_wav)
        if abs(missing) < 0.3:
            break
        gain += missing


def mix_film(
    duration: float,
    out_wav: str,
    bgm_style: str = "editorial_pulse",
    bgm_gain: float = 0.28,
    events: list = None,
    voice_path: str = None,
    voice_offset: float = 0.25,
) -> dict:
    total_n = max(round(duration * SR), 1)
    mix = np.zeros((total_n, 2), dtype=np.float64)

    voice = None
    if voice_path:
        level = loudness(voice_path)
        if level < -65:
            raise SystemExit("The voice file is silent.")
        clip = read_wav_stereo(voice_path) * 10.0 ** ((VOICE_LUFS - level) / 20.0)
        spoken = np.flatnonzero(np.max(np.abs(clip), axis=1) > 0.01)
        voice_end = voice_offset + spoken[-1] / SR
        if voice_end > duration:
            raise SystemExit(
                f"The voice ends at {voice_end:.1f} s, but the film ends at {duration:g} s. "
                "Shorten the text, start the voice earlier or make the film longer."
            )
        voice = np.zeros_like(mix)
        v_start = round(voice_offset * SR)
        clip = clip[: total_n - v_start]
        voice[v_start : v_start + len(clip)] = clip
        mix += voice * 0.95

    if bgm_style != "none":
        bgm = synth_bgm(bgm_style, duration)[:total_n] * bgm_gain
        mix[: len(bgm)] += bgm * compute_ducking_envelope(voice, total_n, duck_db=-9.0)[: len(bgm), None]

    for idx, ev in enumerate(events or []):
        name, st = ev.get("sfx") or ev.get("type"), round(float(ev.get("t", 0.0)) * SR)
        if not name:
            raise SystemExit(f'The event at {ev.get("t", 0)} s has no "sfx".')
        if not 0 <= st < total_n:
            raise SystemExit(f'The "{name}" event at {ev["t"]} s is outside the film (0 to {duration:g} s).')
        clip = synth_sfx(name, seed=100 + idx * 17, pan=float(ev.get("pan", 0.0))) * float(ev.get("gain", 0.72))
        clip = clip[: total_n - st]
        mix[st : st + len(clip)] += clip

    peak = float(np.max(np.abs(mix)))
    if peak > 0.96:
        mix *= 0.92 / peak

    os.makedirs(os.path.dirname(os.path.abspath(out_wav)), exist_ok=True)
    if peak == 0:
        write_wav_stereo(out_wav, mix)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            premix = os.path.join(tmp, "premix.wav")
            write_wav_stereo(premix, mix)
            bring_to(-14.0, premix, out_wav)

    return {
        "ok": True,
        "duration": round(duration, 3),
        "bgm": bgm_style,
        "bgmGain": bgm_gain,
        "sfxCount": len(events or []),
        "hasVoice": voice is not None,
        "out": out_wav,
    }


def main():
    p = argparse.ArgumentParser(description="Mix the voice, the music bed and the sound effects to a -14 LUFS WAV")
    p.add_argument("--duration", type=float, required=True, help="Length of the film in seconds")
    p.add_argument("--bgm", default="editorial_pulse", help="Music bed, or none")
    p.add_argument("--bgm-gain", type=float, default=0.28, help="How loud the music bed is under the effects, 0.28 when left out")
    p.add_argument("--events-json", default=None, help="JSON file or inline JSON array of [{t, sfx, gain, pan}]")
    p.add_argument("--voice", default=None, help="Voice recording, any format FFmpeg reads")
    p.add_argument("--voice-offset", type=float, default=0.25, help="Seconds before the voice starts")
    p.add_argument("--out", required=True, help="WAV file to write")
    args = p.parse_args()
    if args.voice_offset < 0:
        p.error("--voice-offset must be 0 or more")

    events = []
    if args.events_json:
        if os.path.exists(args.events_json):
            with open(args.events_json, "r", encoding="utf-8") as f:
                events = json.load(f)
        else:
            events = json.loads(args.events_json)

    res = mix_film(
        duration=args.duration,
        out_wav=args.out,
        bgm_style=args.bgm,
        bgm_gain=args.bgm_gain,
        events=events,
        voice_path=args.voice,
        voice_offset=args.voice_offset,
    )
    print(json.dumps(res))


if __name__ == "__main__":
    main()
