"""Synthesised soundtrack: an arranged music track + sound effects. Pure numpy, no third-party samples,
so every video you render is free of music licensing issues.

The track follows the video: it starts filtered, builds with a riser, drops when the video says so
(`"drop": true` on a scene), and winds down for the last scene. With `"bpm"` in the script the cuts land
on the beat."""
from __future__ import annotations

import pathlib
import wave

import numpy as np

SR = 44100

# MIDI roots and chord quality (0 = major, 1 = minor) for each bar of the loop
STYLES = {
    "energetic": {"bpm": 122, "prog": [(45, 1), (41, 0), (48, 0), (43, 0)], "drums": "full", "bright": 1.0},
    "warm": {"bpm": 98, "prog": [(48, 0), (43, 0), (45, 1), (41, 0)], "drums": "soft", "bright": .7},
    "calm": {"bpm": 84, "prog": [(41, 0), (48, 0), (50, 1), (46, 0)], "drums": "none", "bright": .5},
}


def hz(m):
    return 440.0 * 2 ** ((np.asarray(m, dtype=float) - 69) / 12)


def chord(root, minor):
    third = 3 if minor else 4
    return [root, root + third, root + 7]


# ---------- DSP helpers ----------
def _fir(x, h):
    n = len(x) + len(h) - 1
    size = 1 << (n - 1).bit_length()
    y = np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(h, size), size)[:n]
    k = (len(h) - 1) // 2
    return y[k:k + len(x)]


def lowpass(x, fc, taps=129):
    fc = min(fc, SR / 2 - 100) / SR
    n = np.arange(taps) - (taps - 1) / 2
    h = 2 * fc * np.sinc(2 * fc * n) * np.blackman(taps)
    return _fir(x, h / h.sum())


def highpass(x, fc):
    return x - lowpass(x, fc)


def saw(f, n, phase=0.0):
    p = (phase + f * np.arange(n) / SR) % 1.0
    return 2 * p - 1


def _env(n, a=0.005, r=0.2):
    t = np.arange(n) / SR
    return np.minimum(1, t / a) * np.exp(-t / r)


def _add(buf, start, x):
    a = int(start * SR)
    if a >= len(buf) or a + len(x) <= 0:
        return
    if a < 0:
        x, a = x[-a:], 0
    b = min(len(buf), a + len(x))
    buf[a:b] += x[:b - a]


def _save(folder: pathlib.Path, name: str, x, peak=0.9):
    x = np.asarray(x, dtype=float)
    if x.ndim == 1:
        x = np.stack([x, x], axis=1)
    x = x / (np.max(np.abs(x)) + 1e-9) * peak
    with wave.open(str(folder / f"{name}.wav"), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


# ---------- instruments ----------
def kick(rng):
    n = int(SR * .45); t = np.arange(n) / SR
    f = 46 + 120 * np.exp(-t * 28)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / .26)
    click = rng.standard_normal(n) * np.exp(-t / .003) * .35
    return np.tanh(1.6 * (body + click))


def clap(rng):
    n = int(SR * .3); t = np.arange(n) / SR
    noise = highpass(lowpass(rng.standard_normal(n), 3800), 900)
    env = sum(np.where(t >= d, np.exp(-(t - d) / (.012 if d < .02 else .13)), 0) for d in (0, .011, .022))
    return noise * env * .8 + np.sin(2 * np.pi * 190 * t) * np.exp(-t / .03) * .25


def hat(rng, decay=.028):
    n = int(SR * max(.06, decay * 6)); t = np.arange(n) / SR
    return highpass(rng.standard_normal(n), 7000) * np.exp(-t / decay)


def pluck(f, n, bright):
    t = np.arange(n) / SR
    x = saw(f, n) * .6 + np.sin(2 * np.pi * f * t) * .5
    return lowpass(x * np.exp(-t / .14), 2200 + 2400 * bright) * np.minimum(1, t / .002)


# ---------- the track ----------
def music(duration, style="energetic", bpm=None, drop=None, end=None, seed=3):
    cfg = STYLES.get(style, STYLES["energetic"])
    rng = np.random.default_rng(seed)
    bpm = float(bpm or cfg["bpm"])
    beat = 60 / bpm; bar = beat * 4
    dur = duration + 1.2
    N = int(SR * dur)
    has_drums = cfg["drums"] != "none"
    if drop is None:
        drop = bar * 2 if has_drums and duration > bar * 5 else 0.0
    drop = round(drop / beat) * beat
    end = end if end and end > drop + bar else duration + 10
    end = round(end / beat) * beat
    t = np.arange(N) / SR
    L = np.zeros(N); R = np.zeros(N)
    nbars = int(dur / bar) + 1

    # sidechain: everything ducks a little under each kick after the drop
    duck = np.ones(N)
    if has_drums:
        for k in range(int(dur / beat) + 1):
            tk = k * beat
            if drop <= tk < end:
                a = int(tk * SR); m = min(N - a, int(SR * beat))
                if m > 0:
                    duck[a:a + m] = np.minimum(duck[a:a + m], 1 - .55 * np.exp(-np.arange(m) / SR / .11))

    # pad: two detuned saws per note, wide stereo, opens up at the drop
    padL = np.zeros(N); padR = np.zeros(N)
    for i in range(nbars):
        a = i * bar
        if a >= dur:
            break
        root, minor = cfg["prog"][i % len(cfg["prog"])]
        n = int(SR * (bar + .35)); s = np.arange(n) / SR
        env = np.minimum(1, s / .25) * np.where(s > bar, np.exp(-(s - bar) / .12), 1)
        for m in chord(root + 12, minor) + [root + 24]:
            f = float(hz(m))
            padL_note = saw(f * 1.004, n, .1) + saw(f * .997, n, .6)
            padR_note = saw(f * .996, n, .3) + saw(f * 1.003, n, .8)
            _add(padL, a, padL_note * env); _add(padR, a, padR_note * env)
    dark = (lowpass(padL, 700), lowpass(padR, 700))
    open_ = (lowpass(padL, 600 + 1800 * cfg["bright"]), lowpass(padR, 600 + 1800 * cfg["bright"]))
    mix = np.clip((t - (drop - bar)) / max(bar, 1e-3), 0, 1) * (t < end)
    L += .085 * (dark[0] * (1 - mix) + open_[0] * mix) * duck
    R += .085 * (dark[1] * (1 - mix) + open_[1] * mix) * duck

    # arpeggio: 8ths before the drop, 16ths after, ping-ponging left and right
    order = [0, 1, 2, 3, 2, 1, 3, 1]
    step = beat / 2
    k = 0
    while k * step / 2 < min(dur, end + bar):
        tk = k * step / 2
        sixteenth = tk >= drop
        if not sixteenth and k % 2:
            k += 1; continue
        root, minor = cfg["prog"][int(tk / bar) % len(cfg["prog"])]
        notes = chord(root + 24, minor) + [root + 36]
        f = float(hz(notes[order[k % 8]]))
        x = pluck(f, int(SR * .3), cfg["bright"]) * (.07 if sixteenth else .05) * (1 if k % 4 == 0 else .75)
        pan = .35 if k % 2 else -.35
        if tk < end:
            _add(L, tk, x * (1 - pan)); _add(R, tk, x * (1 + pan))
        k += 1

    # bass: 8th notes on the root after the drop, plus a sub
    if has_drums:
        bass = np.zeros(N)
        for k in range(int(dur / step) + 1):
            tk = k * step
            if not (drop <= tk < end):
                continue
            root, _ = cfg["prog"][int(tk / bar) % len(cfg["prog"])]
            f = float(hz(root - 12)); n = int(SR * step * .92); s = np.arange(n) / SR
            env = np.minimum(1, s / .004) * np.exp(-s / .22)
            _add(bass, tk, (saw(f, n) * .5 + np.sin(2 * np.pi * f / 2 * s) * .9) * env)
        bass = lowpass(bass, 520) * duck * .3
        L += bass; R += bass

    # drums
    if has_drums:
        K, C, H, O = kick(rng), clap(rng), hat(rng), hat(rng, .12)
        full = cfg["drums"] == "full"
        for k in range(int(dur / (beat / 4)) + 1):
            tk = k * beat / 4
            if tk >= end:
                break
            on_beat, eighth = k % 4 == 0, k % 2 == 0
            if tk >= drop:
                if on_beat and (full or (k // 4) % 2 == 0):
                    _add(L, tk, K * .55); _add(R, tk, K * .55)
                if on_beat and (k // 4) % 2 == 1:
                    _add(L, tk, C * .2); _add(R, tk, C * .2)
                if full and not eighth:
                    v = .05 if k % 4 == 2 else .028
                    _add(L, tk, H * v * .8); _add(R, tk, H * v * 1.2)
                if k % 4 == 2:
                    _add(L, tk, O * .028); _add(R, tk, O * .028)
            elif tk >= bar and k % 4 == 2:
                _add(L, tk, H * .03); _add(R, tk, H * .03)

        # riser into the drop, a short silence, then an impact
        if drop >= bar:
            ra = max(0, drop - bar * 2) if drop >= bar * 2 else drop - bar
            n = int(SR * (drop - ra)); s = np.arange(n) / SR; p = s / max(s[-1], 1e-3)
            noise = rng.standard_normal(n)
            sweep = np.zeros(n)
            for j, seg in enumerate(np.array_split(np.arange(n), 16)):
                sweep[seg] = lowpass(noise, 400 + j * 700)[seg]
            tone = np.sin(2 * np.pi * np.cumsum(220 + 900 * p ** 2) / SR)
            riser = (sweep * .5 + tone * .12) * p ** 2 * (s < (drop - ra) - beat / 4)
            _add(L, ra, riser * .35); _add(R, ra, riser * .35)
            gap = (t > drop - beat / 4) & (t < drop)
            L[gap] *= .15; R[gap] *= .15
        for at, big in ((drop, 1.0), (end if end < duration else None, .8)):
            if at is None or at <= 0:
                continue
            n = int(SR * 2.2); s = np.arange(n) / SR
            boom = np.sin(2 * np.pi * np.cumsum(32 + 50 * np.exp(-s * 6)) / SR) * np.exp(-s / .9)
            crash = highpass(rng.standard_normal(n), 3000) * np.exp(-s / 1.1) * .25
            _add(L, at, (boom * .5 + crash) * big * .55); _add(R, at, (boom * .5 + crash * .9) * big * .55)

    # master: gentle glue + fades
    st = np.stack([L, R], axis=1)
    st /= np.max(np.abs(st)) + 1e-9
    st = np.tanh(st * 1.6) / np.tanh(1.6)
    fade = np.minimum(1, t / .05) * np.clip((dur - t) / 1.0, 0, 1)
    return st * fade[:, None], {"bpm": bpm, "drop": drop, "end": end}


def effects(out: pathlib.Path, rng):
    n = int(SR * 0.25); t = np.arange(n) / SR
    f = 520 * np.exp(-t * 9) + 380
    _save(out, "pop", np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.002, 0.06) + 0.3 * np.sin(2 * np.pi * 1600 * t) * _env(n, 0.001, 0.02))
    n = int(SR * 0.7); t = np.arange(n) / SR
    noise = rng.standard_normal(n); w = np.zeros(n)
    for k, seg in enumerate(np.array_split(np.arange(n), 14)):
        w[seg] = lowpass(noise, 300 + k * 600)[seg]
    _save(out, "whoosh", w * np.sin(np.pi * t / t[-1]) ** 2)
    n = int(SR * 0.08); t = np.arange(n) / SR
    _save(out, "click", (rng.standard_normal(n) * 0.5 + np.sin(2 * np.pi * 2400 * t)) * _env(n, 0.0005, 0.012))
    # hit: a punchy low boom with a transient, for cuts and words that slam in
    n = int(SR * .6); t = np.arange(n) / SR
    boom = np.sin(2 * np.pi * np.cumsum(42 + 130 * np.exp(-t * 22)) / SR) * np.exp(-t / .22)
    snap_ = lowpass(rng.standard_normal(n), 4000) * np.exp(-t / .018)
    _save(out, "hit", np.tanh(1.8 * (boom + snap_ * .6)), .95)
    # swish: short, bright air for whips and slides
    n = int(SR * .32); t = np.arange(n) / SR; p = t / t[-1]
    air = highpass(rng.standard_normal(n), 1500)
    _save(out, "swish", lowpass(air, 9000) * np.sin(np.pi * p ** .6) ** 3)


def generate(folder: pathlib.Path, duration: float, style: str = "warm", seed: int = 3,
             bpm: float | None = None, drop: float | None = None, end: float | None = None) -> pathlib.Path:
    rng = np.random.default_rng(seed)
    out = folder / "audio"
    out.mkdir(exist_ok=True)
    effects(out, rng)
    track, _ = music(duration, style, bpm, drop, end, seed)
    _save(out, "music", track, .89)
    return out
