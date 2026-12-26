#!/usr/bin/env python3
"""
concept-film, explainer-video engine · core/audio/synth_audio.py
Every sound of a film, computed with NumPy and SciPy: 14 sound effects and 6 music beds, 48 kHz stereo. No sample files.
"""

import argparse
import json
import math
import os
import wave
import numpy as np
from scipy import signal

SR = 48000

SFX = (
    "whoosh", "pop", "click", "ui_click", "keystroke", "typewriter", "marker", "highlighter", "riser", "sub_drop",
    "impact", "stomp", "chime", "radar_ping", "paper_flip", "paper", "data_tick", "glitch", "shutter", "stamp",
)


def check_name(kind: str, name: str, known) -> str:
    """A misspelt name stops the build. It must not quietly become another sound."""
    name = str(name).lower().strip()
    if name not in known:
        raise SystemExit(f'There is no {kind} called "{name}". Choose from: {", ".join(known)}')
    return name


def soft_clip(x: np.ndarray, drive: float = 1.0) -> np.ndarray:
    return np.tanh(x * drive)


def adsr_env(n: int, attack: float, decay: float, sustain: float, release: float) -> np.ndarray:
    a = max(1, int(attack * SR))
    d = max(1, int(decay * SR))
    r = max(1, int(release * SR))
    s_len = max(0, n - a - d - r)
    if a + d + r > n:
        scale = n / float(a + d + r)
        a = max(1, int(a * scale))
        d = max(1, int(d * scale))
        r = max(1, n - a - d)
        s_len = 0
    env = np.concatenate([
        np.linspace(0.0, 1.0, a, endpoint=False),
        np.linspace(1.0, sustain, d, endpoint=False),
        np.full(s_len, sustain),
        np.linspace(sustain, 0.0, r, endpoint=True),
    ])
    if len(env) < n:
        env = np.pad(env, (0, n - len(env)))
    return env[:n]


def stereo_pan(mono: np.ndarray, pan: float = 0.0) -> np.ndarray:
    """Equal-power stereo panner (-1.0 left .. +1.0 right)."""
    angle = (np.clip(pan, -1.0, 1.0) + 1.0) * (math.pi / 4.0)
    left = mono * math.cos(angle)
    right = mono * math.sin(angle)
    return np.stack([left, right], axis=-1)


# ---------------------------------------------------------------------------
# Sound effects
# ---------------------------------------------------------------------------

def synth_sfx(kind: str, seed: int = 42, pan: float = 0.0) -> np.ndarray:
    rng = np.random.default_rng(seed)
    k = check_name("sound effect", kind, SFX)

    if k == "whoosh":
        dur = 0.36
        n = int(dur * SR)
        noise = rng.standard_normal(n)
        b, a = signal.butter(3, [220 / (SR / 2), 2600 / (SR / 2)], btype="band")
        swept = signal.lfilter(b, a, noise)
        t = np.linspace(0, 1, n)
        env = np.sin(np.pi * t) ** 1.8
        # Subtle stereo motion
        left = swept * env * np.linspace(1.0, 0.45, n)
        right = swept * env * np.linspace(0.45, 1.0, n)
        return np.stack([left, right], axis=-1) * 0.34

    if k == "pop":
        dur = 0.11
        n = int(dur * SR)
        t = np.arange(n) / SR
        freq = 160 + 460 * np.exp(-t * 42)
        phase = 2 * np.pi * np.cumsum(freq) / SR
        sig = np.sin(phase) * np.exp(-t * 32)
        return stereo_pan(sig * 0.42, pan)

    if k in ("click", "ui_click"):
        dur = 0.045
        n = int(dur * SR)
        t = np.arange(n) / SR
        sig = (np.sin(2 * np.pi * 1850 * t) * 0.65 + np.sin(2 * np.pi * 3400 * t) * 0.35) * np.exp(-t * 130)
        return stereo_pan(sig * 0.35, pan)

    if k in ("keystroke", "typewriter"):
        dur = 0.055
        n = int(dur * SR)
        t = np.arange(n) / SR
        burst = rng.standard_normal(n) * np.exp(-t * 170)
        b, a = signal.butter(2, [900 / (SR / 2), 5500 / (SR / 2)], btype="band")
        sig = signal.lfilter(b, a, burst) + np.sin(2 * np.pi * 920 * t) * np.exp(-t * 140) * 0.3
        return stereo_pan(sig * 0.32, pan)

    if k in ("marker", "highlighter"):
        dur = 0.28
        n = int(dur * SR)
        t = np.linspace(0, 1, n)
        noise = rng.standard_normal(n)
        b, a = signal.butter(2, [1600 / (SR / 2), 6200 / (SR / 2)], btype="band")
        felt = signal.lfilter(b, a, noise) * (np.sin(np.pi * t) ** 0.7)
        return stereo_pan(felt * 0.18, pan)

    if k == "riser":
        dur = 0.85
        n = int(dur * SR)
        t = np.linspace(0, 1, n)
        freq = 140 * (4.2 ** (t ** 1.7))
        phase = 2 * np.pi * np.cumsum(freq) / SR
        noise = rng.standard_normal(n)
        b, a = signal.butter(2, [400 / (SR / 2), 4500 / (SR / 2)], btype="band")
        shimmer = signal.lfilter(b, a, noise) * (t ** 2.2) * 0.35
        sig = (np.sin(phase) * 0.55 + shimmer) * (t ** 1.6) * np.linspace(1.0, 0.0, n) ** 0.12
        return stereo_pan(sig * 0.32, pan)

    if k in ("sub_drop", "impact", "stomp"):
        dur = 0.58
        n = int(dur * SR)
        t = np.arange(n) / SR
        freq = 44 + 125 * np.exp(-t * 19)
        phase = 2 * np.pi * np.cumsum(freq) / SR
        punch = rng.standard_normal(n) * np.exp(-t * 85) * 0.25
        sig = soft_clip(np.sin(phase) * np.exp(-t * 6.2) + punch, 1.35)
        return stereo_pan(sig * 0.48, pan)

    if k == "chime":
        dur = 0.65
        n = int(dur * SR)
        t = np.arange(n) / SR
        sig = (
            np.sin(2 * np.pi * 880 * t) * 0.55
            + np.sin(2 * np.pi * 1318.5 * t) * 0.30
            + np.sin(2 * np.pi * 1760 * t) * 0.15
        ) * np.exp(-t * 5.8)
        return stereo_pan(sig * 0.30, pan)

    if k == "radar_ping":
        dur = 0.52
        n = int(dur * SR)
        t = np.arange(n) / SR
        sig = np.sin(2 * np.pi * 1480 * t) * np.exp(-t * 7.5) * (1 - np.exp(-t * 250))
        return stereo_pan(sig * 0.28, pan)

    if k in ("paper_flip", "paper"):
        dur = 0.19
        n = int(dur * SR)
        t = np.linspace(0, 1, n)
        noise = rng.standard_normal(n)
        b, a = signal.butter(2, [1200 / (SR / 2), 7500 / (SR / 2)], btype="band")
        crisp = signal.lfilter(b, a, noise) * np.exp(-((t - 0.22) ** 2) / 0.035)
        return stereo_pan(crisp * 0.26, pan)

    if k == "data_tick":
        dur = 0.032
        n = int(dur * SR)
        t = np.arange(n) / SR
        sig = np.sin(2 * np.pi * 2450 * t) * np.exp(-t * 210)
        return stereo_pan(sig * 0.22, pan)

    if k == "glitch":
        dur = 0.14
        n = int(dur * SR)
        t = np.arange(n) / SR
        sq = np.sign(np.sin(2 * np.pi * (320 + 900 * ((t * 37) % 1)) * t))
        sig = sq * np.exp(-t * 18)
        return stereo_pan(sig * 0.20, pan)

    if k == "shutter":
        dur = 0.12
        n = int(dur * SR)
        t = np.arange(n) / SR
        c1 = rng.standard_normal(n) * np.exp(-t * 160)
        c2 = np.roll(rng.standard_normal(n) * np.exp(-t * 180), int(0.042 * SR))
        c2[: int(0.042 * SR)] = 0
        return stereo_pan((c1 + c2) * 0.25, pan)

    # stamp
    dur = 0.26
    n = int(dur * SR)
    t = np.arange(n) / SR
    thud = np.sin(2 * np.pi * (65 + 180 * np.exp(-t * 38)) * t) * np.exp(-t * 16)
    snap = rng.standard_normal(n) * np.exp(-t * 95) * 0.45
    return stereo_pan(soft_clip(thud + snap, 1.4) * 0.42, pan)


# ---------------------------------------------------------------------------
# Music beds
# ---------------------------------------------------------------------------

CHORD_PROGRESSIONS = {
    "editorial_pulse": [[220.0, 261.63, 329.63, 392.0], [174.61, 220.0, 261.63, 349.23], [196.0, 246.94, 293.66, 392.0], [164.81, 196.0, 246.94, 329.63]],
    "minimal_pad": [[130.81, 196.0, 246.94, 293.66], [110.0, 164.81, 220.0, 261.63]],
    "cyber_grid": [[110.0, 164.81, 220.0, 246.94], [87.31, 130.81, 174.61, 220.0], [98.0, 146.83, 196.0, 246.94]],
    "docu_drone": [[73.42, 110.0, 146.83, 220.0], [65.41, 98.0, 146.83, 196.0]],
    "bento_warm": [[261.63, 329.63, 392.0, 493.88], [220.0, 261.63, 329.63, 392.0], [174.61, 220.0, 261.63, 329.63], [196.0, 246.94, 293.66, 392.0]],
    "finance_drive": [[146.83, 220.0, 293.66, 349.23], [130.81, 196.0, 261.63, 329.63], [116.54, 174.61, 233.08, 293.66], [130.81, 196.0, 261.63, 329.63]],
}


def synth_bgm(style: str, duration: float, seed: int = 7) -> np.ndarray:
    total_n = max(1, int(duration * SR))
    chords = CHORD_PROGRESSIONS[check_name("music bed", style, CHORD_PROGRESSIONS)]
    bar_dur = 3.2 if style not in ("minimal_pad", "docu_drone") else 4.8
    bar_n = int(bar_dur * SR)
    num_bars = math.ceil(total_n / bar_n) + 1

    left = np.zeros(num_bars * bar_n, dtype=np.float64)
    right = np.zeros(num_bars * bar_n, dtype=np.float64)

    for b_idx in range(num_bars):
        chord = chords[b_idx % len(chords)]
        start = b_idx * bar_n
        t = np.arange(bar_n) / SR
        env = adsr_env(bar_n, 0.45, 0.4, 0.78, 0.55)

        pad_l = np.zeros(bar_n)
        pad_r = np.zeros(bar_n)
        for i, freq in enumerate(chord):
            detune = 1.0025 if i % 2 == 0 else 0.9975
            pad_l += np.sin(2 * np.pi * freq * t) * (0.28 / len(chord))
            pad_r += np.sin(2 * np.pi * (freq * detune) * t + 0.35) * (0.28 / len(chord))

        # Subtle rhythmic pulse for active explainer styles
        if style in ("editorial_pulse", "cyber_grid", "finance_drive", "bento_warm"):
            step_dur = bar_dur / 8.0
            for s_idx in range(8):
                st = int(s_idx * step_dur * SR)
                plen = min(int(step_dur * 0.85 * SR), bar_n - st)
                if plen <= 0:
                    continue
                pt = np.arange(plen) / SR
                arp_f = chord[s_idx % len(chord)] * 2.0
                pluck = np.sin(2 * np.pi * arp_f * pt) * np.exp(-pt * 9.5) * 0.085
                if s_idx % 2 == 0:
                    pad_l[st : st + plen] += pluck
                    pad_r[st : st + plen] += pluck * 0.6
                else:
                    pad_l[st : st + plen] += pluck * 0.6
                    pad_r[st : st + plen] += pluck

        left[start : start + bar_n] += pad_l * env
        right[start : start + bar_n] += pad_r * env

    # Keeps the bed below the range where a voice is understood
    b, a = signal.butter(2, 2200 / (SR / 2), btype="low")
    left = signal.lfilter(b, a, left[:total_n])
    right = signal.lfilter(b, a, right[:total_n])

    # Smooth fade-in and fade-out
    fade_in = min(int(0.6 * SR), total_n // 4)
    fade_out = min(int(1.1 * SR), total_n // 3)
    if fade_in > 1:
        ramp = np.linspace(0.0, 1.0, fade_in)
        left[:fade_in] *= ramp
        right[:fade_in] *= ramp
    if fade_out > 1:
        ramp = np.linspace(1.0, 0.0, fade_out)
        left[-fade_out:] *= ramp
        right[-fade_out:] *= ramp

    return np.stack([left, right], axis=-1) * 0.45


def write_wav_stereo(path: str, audio: np.ndarray):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    clipped = np.clip(audio, -0.99, 0.99)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def main():
    parser = argparse.ArgumentParser(description="Write one sound effect or music bed as a WAV file, to listen to it")
    parser.add_argument("--sfx", help=", ".join(SFX))
    parser.add_argument("--bgm", help=", ".join(CHORD_PROGRESSIONS))
    parser.add_argument("--duration", type=float, default=12.0, help="Length of the music bed in seconds")
    parser.add_argument("--out", required=True, help="WAV file to write")
    args = parser.parse_args()

    if args.sfx:
        audio = synth_sfx(args.sfx)
    elif args.bgm:
        audio = synth_bgm(args.bgm, args.duration)
    else:
        raise SystemExit("Give --sfx or --bgm")

    write_wav_stereo(args.out, audio)
    print(json.dumps({"ok": True, "out": args.out, "frames": len(audio), "sr": SR}))


if __name__ == "__main__":
    main()
