"""Working with real audio: beat and drop detection for your own music, transcription for captions,
and optional text-to-speech for a voice-over. Pure numpy for the analysis; the rest uses optional packages."""
from __future__ import annotations

import json
import pathlib
import subprocess

import numpy as np

SR = 22050


def decode(path: pathlib.Path, sr: int = SR) -> np.ndarray:
    """Any audio file to mono float32 at `sr` (via ffmpeg)."""
    from .render import ffmpeg
    raw = subprocess.run([ffmpeg(), "-loglevel", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(sr), "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def _frames(x, n=2048, hop=512):
    pad = np.concatenate([x, np.zeros(n)])
    count = max(1, (len(x) - n) // hop + 1)
    idx = np.arange(n)[None, :] + hop * np.arange(count)[:, None]
    return pad[idx] * np.hanning(n)[None, :]


def analyse(path: pathlib.Path) -> dict:
    """Tempo, where the first beat is, and where the music drops (the biggest jump in energy)."""
    x = decode(path)
    hop = 512
    fr = hop / SR
    spec = np.abs(np.fft.rfft(_frames(x, 2048, hop), axis=1))
    logs = np.log1p(spec * 10)
    flux = np.maximum(0, np.diff(logs, axis=0)).sum(axis=1)
    flux = np.concatenate([[0], flux])
    flux = flux - np.convolve(flux, np.ones(16) / 16, mode="same")
    flux = np.maximum(flux, 0)
    flux /= flux.max() + 1e-9

    # tempo: autocorrelation of the onset curve, with a gentle preference around 120 BPM
    ac = np.correlate(flux, flux, mode="full")[len(flux) - 1:]
    best, bpm = -1, 120.0
    for cand in np.arange(70, 181, .5):
        lag = 60 / cand / fr
        k = int(round(lag))
        if k + 1 >= len(ac):
            continue
        score = (ac[k] + .5 * ac[min(len(ac) - 1, 2 * k)]) * np.exp(-.5 * (np.log2(cand / 120) / .9) ** 2)
        if score > best:
            best, bpm = score, float(cand)
    # frame k describes the sound around its centre
    t = np.arange(len(flux)) * fr + 1024 / SR

    def grid_score(b):
        per = 60 / b
        best_s, best_ph = -1, 0.0
        for ph in np.linspace(0, per, 40, endpoint=False):
            grid = np.arange(ph, t[-1], per)
            idx = np.clip(((grid - 1024 / SR) / fr).round().astype(int), 0, len(flux) - 1)
            sc = flux[idx].sum() / max(1, len(grid))
            if sc > best_s:
                best_s, best_ph = sc, float(ph)
        return best_s, best_ph

    # refine the tempo and find the phase: the grid that hits the most onsets
    best_s, beat0 = -1, 0.0
    for b in np.arange(bpm * .96, bpm * 1.04, .1):
        sc, ph = grid_score(b)
        if sc > best_s:
            best_s, bpm, beat0 = sc, float(b), ph
    period = 60 / bpm

    # drop: the beat where the next bar is much louder (low end weighs most) than the two bars before it
    bar = period * 4
    low = spec[:, : int(150 / (SR / 2048)) + 1].sum(axis=1)
    rms = np.sqrt((spec ** 2).sum(axis=1))
    level = low / (low.max() + 1e-9) + .3 * rms / (rms.max() + 1e-9)

    def energy(a, b):
        i, j = int(max(0, a) / fr), int(b / fr)
        return level[i:j].mean() if j > i else 0

    drop, jump = None, 0
    for s0 in np.arange(beat0, t[-1] - bar, period):
        if s0 < max(4, bar * 2):
            continue
        r = energy(s0, s0 + bar) / max(1e-9, energy(s0 - bar * 2, s0))
        if r > jump:
            jump, drop = r, float(s0)
    if drop is not None:
        # bars blur the exact beat: settle on the beat with the sharpest jump right at it
        drop = max((c for c in (drop - period, drop, drop + period) if c > period),
                   key=lambda c: energy(c, c + period) / max(1e-9, energy(c - period, c)))
    return {"bpm": round(bpm, 2), "beat0": round(beat0, 3), "drop": round(drop, 3) if drop and jump > 1.25 else None,
            "duration": round(len(x) / SR, 2)}


def music_start(analysis: dict, video_drop: float | None) -> float:
    """Where to start the song so its drop lands on the video's drop (and its beats on the video's beats)."""
    period = 60 / analysis["bpm"]
    if video_drop is not None and analysis.get("drop") is not None:
        start = analysis["drop"] - video_drop
        while start < 0:
            start += period * 4
        return round(start, 3)
    return round(analysis["beat0"], 3)


# ---------- captions ----------
def transcribe(path: pathlib.Path, language: str | None = None, model: str = "base") -> list[dict]:
    """Word-level timings with faster-whisper (pip install faster-whisper; the model downloads on first use)."""
    try:
        from faster_whisper import WhisperModel
    except ImportError as e:
        raise SystemExit("Captions from audio need faster-whisper:  pip install faster-whisper") from e
    segments, _ = WhisperModel(model, device="cpu", compute_type="int8").transcribe(str(path), language=language, word_timestamps=True)
    return words_from_segments(segments)


def words_from_segments(segments) -> list[dict]:
    out = []
    for seg in segments:
        for w in getattr(seg, "words", None) or []:
            word = w.word.strip()
            if word:
                out.append({"w": word, "t": round(float(w.start), 3), "e": round(float(w.end), 3)})
    return out


# ---------- voice-over ----------
def speak(lines: list, out: pathlib.Path, voice: str = "ef_dora", lang: str = "e", speed: float = 1.0) -> list[dict]:
    """Turns [[second, "text"], …] into one voice track with Kokoro (pip install kokoro soundfile).
    Returns word timings (spread over each line) so captions follow the voice."""
    try:
        from kokoro import KPipeline
    except ImportError as e:
        raise SystemExit("A synthetic voice-over needs Kokoro:  pip install kokoro soundfile  (or record your own voice.mp3)") from e
    import wave
    sr = 24000
    pipe = KPipeline(lang_code=lang)
    clips = []
    for at, text in lines:
        audio = np.concatenate([np.asarray(a, dtype=np.float32) for _, _, a in pipe(text, voice=voice, speed=speed)])
        clips.append((float(at), text, audio))
    end = max(at + len(a) / sr for at, _, a in clips) + .5
    track = np.zeros(int(end * sr), dtype=np.float32)
    words = []
    for at, text, a in clips:
        i = int(at * sr); track[i:i + len(a)] += a
        words += spread(text, at, at + len(a) / sr)
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((np.clip(track, -1, 1) * 32767).astype(np.int16).tobytes())
    return words


def spread(text: str, start: float, end: float) -> list[dict]:
    """Word timings for a line when only its start and end are known (longer words take longer)."""
    ws = text.split()
    if not ws:
        return []
    weights = np.array([len(w) + 2 for w in ws], dtype=float)
    edges = start + np.concatenate([[0], np.cumsum(weights)]) / weights.sum() * (end - start)
    return [{"w": w, "t": round(float(edges[i]), 3), "e": round(float(edges[i + 1]), 3)} for i, w in enumerate(ws)]


def save_words(words: list[dict], path: pathlib.Path):
    path.write_text(json.dumps(words, ensure_ascii=False, indent=1), encoding="utf-8")
