"""Synthesised soundtrack: music bed + whoosh / pop / click effects. Pure numpy, no third-party samples,
so every video you render is free of music licensing issues."""
from __future__ import annotations

import pathlib
import wave

import numpy as np

SR = 44100

STYLES = {
    # bpm, chords (root frequencies in Hz), kick volume
    "warm": (96, [[220.0, 261.63, 329.63], [174.61, 220.0, 261.63], [196.0, 246.94, 293.66], [164.81, 207.65, 246.94]], .5),
    "energetic": (118, [[146.83, 220.0, 293.66], [130.81, 196.0, 261.63], [174.61, 220.0, 261.63], [196.0, 246.94, 293.66]], .7),
    "calm": (84, [[196.0, 246.94, 293.66], [164.81, 196.0, 246.94], [174.61, 220.0, 261.63], [196.0, 246.94, 329.63]], .35),
}


def _env(n, a=0.005, r=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / r)


def _lowpass(x, k):
    return np.convolve(x, np.ones(k) / k, mode="same")


def _save(folder: pathlib.Path, name: str, x):
    x = np.clip(x / (np.max(np.abs(x)) + 1e-9) * 0.9, -1, 1)
    st = np.stack([x, x], axis=1)
    with wave.open(str(folder / f"{name}.wav"), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((st * 32767).astype(np.int16).tobytes())


def generate(folder: pathlib.Path, duration: float, style: str = "warm", seed: int = 3) -> pathlib.Path:
    rng = np.random.default_rng(seed)
    out = folder / "audio"
    out.mkdir(exist_ok=True)

    n = int(SR * 0.25); t = np.arange(n) / SR
    f = 520 * np.exp(-t * 9) + 380
    _save(out, "pop", np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.002, 0.06) + 0.3 * np.sin(2 * np.pi * 1600 * t) * _env(n, 0.001, 0.02))
    n = int(SR * 0.7); t = np.arange(n) / SR
    noise = rng.standard_normal(n); w = np.zeros(n)
    for k, seg in enumerate(np.array_split(np.arange(n), 14)):
        w[seg] = _lowpass(noise, 2 + k * 3)[seg]
    _save(out, "whoosh", w * np.sin(np.pi * t / t[-1]) ** 2)
    n = int(SR * 0.08); t = np.arange(n) / SR
    _save(out, "click", (rng.standard_normal(n) * 0.5 + np.sin(2 * np.pi * 2400 * t)) * _env(n, 0.0005, 0.012))

    bpm, chords, kick = STYLES[style]
    dur = duration + 1
    N = int(SR * dur)
    beat = 60 / bpm
    bar = beat * 4
    mus = np.zeros(N)
    for i in range(int(dur / bar) + 1):
        a = int(i * bar * SR); b = min(N, int((i + 1) * bar * SR) + SR // 2)
        if a >= N:
            break
        s = np.arange(b - a) / SR
        e = np.minimum(1, s / 0.4) * np.exp(-s / 3.5)
        for fr in chords[i % 4]:
            mus[a:b] += 0.10 * e * (np.sin(2 * np.pi * fr * s) + 0.3 * np.sin(2 * np.pi * fr * 2.003 * s))
        mus[a:b] += 0.16 * e * np.sin(2 * np.pi * chords[i % 4][0] / 2 * s)
    for k in range(int(dur / beat)):
        a = int(k * beat * SR)
        if k * beat < 3.0:  # the hook starts without drums
            continue
        if k % 2 == 0:
            m = min(int(SR * 0.3), N - a); s = np.arange(m) / SR
            mus[a:a + m] += kick * np.sin(2 * np.pi * (55 + 90 * np.exp(-s * 30)) * s) * np.exp(-s / 0.12)
        m = int(SR * 0.05); h = rng.standard_normal(m) * np.exp(-np.arange(m) / SR / 0.012)
        j = a + int(beat * SR / 2)
        if j + m < N:
            mus[j:j + m] += 0.05 * (h - _lowpass(h, 6))
    _save(out, "music", _lowpass(mus, 3) * 0.8)
    return out
