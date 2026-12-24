"""Deterministically synthesize the 13 M3 placeholder SFX WAVs.

No external downloads, MIX extraction, paid assets, randomness, or timestamps.
Re-running this script produces byte-identical WAVs and audio_manifest.json.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import struct
import sys
import wave
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent
ROOT = TOOLS_DIR.parent
AUDIO_DIR = ROOT / "src" / "desktop" / "assets" / "audio"
MANIFEST_PATH = AUDIO_DIR / "audio_manifest.json"

SAMPLE_RATE = 22050
CHANNELS = 1
BITS_PER_SAMPLE = 16
PROVENANCE = "generated:m3_sfx_v1"

SFX_IDS = (
    "ui_click",
    "build_start",
    "build_complete",
    "unit_ready",
    "rifle_shot",
    "rocket_shot",
    "cannon_shot",
    "explosion_small",
    "explosion_large",
    "ore_unload",
    "victory",
    "defeat",
    "error",
)


def build_samples(sfx_id: str) -> list[float]:
    """Return normalized [-1, 1] mono samples for one deterministic cue."""
    if sfx_id == "ui_click":
        return _tone(0.06, [(880.0, 0.7), (1320.0, 0.3)], decay=42.0)
    if sfx_id == "build_start":
        return _sweep(0.16, 180.0, 360.0, decay=12.0)
    if sfx_id == "build_complete":
        return _chord(0.32, (440.0, 554.37, 659.25), decay=8.0)
    if sfx_id == "unit_ready":
        return _chord(0.22, (523.25, 783.99), decay=11.0)
    if sfx_id == "rifle_shot":
        return _noise_burst(0.09, decay=36.0, tone=(220.0, 0.35))
    if sfx_id == "rocket_shot":
        return _sweep(0.28, 520.0, 110.0, decay=10.0) + _noise_burst(0.28, decay=12.0)
    if sfx_id == "cannon_shot":
        return _sweep(0.32, 150.0, 45.0, decay=9.0) + _noise_burst(0.32, decay=10.0)
    if sfx_id == "explosion_small":
        return _noise_burst(0.26, decay=13.0, tone=(90.0, 0.3))
    if sfx_id == "explosion_large":
        return _noise_burst(0.55, decay=6.0, tone=(62.0, 0.42))
    if sfx_id == "ore_unload":
        return _sweep(0.18, 320.0, 640.0, decay=14.0) + _noise_burst(0.18, decay=22.0, gain=0.25)
    if sfx_id == "victory":
        return _chord(0.65, (523.25, 659.25, 783.99, 1046.5), decay=3.5)
    if sfx_id == "defeat":
        return _chord(0.62, (392.0, 329.63, 261.63), decay=4.2)
    if sfx_id == "error":
        return _tone(0.18, [(196.0, 0.6), (185.0, 0.4)], decay=16.0)
    raise ValueError(f"Unknown SFX id: {sfx_id}")


def _envelope(index: int, total: int, decay: float) -> float:
    attack = min(1.0, index / max(1.0, total * 0.04))
    return attack * math.exp(-decay * index / max(1, total))


def _tone(duration: float, partials: list[tuple[float, float]], decay: float) -> list[float]:
    total = int(round(duration * SAMPLE_RATE))
    samples: list[float] = []
    for i in range(total):
        t = i / SAMPLE_RATE
        value = sum(amp * math.sin(2.0 * math.pi * freq * t) for freq, amp in partials)
        samples.append(_clamp(value * _envelope(i, total, decay)))
    return samples


def _sweep(duration: float, start_hz: float, end_hz: float, decay: float) -> list[float]:
    total = int(round(duration * SAMPLE_RATE))
    phase = 0.0
    samples: list[float] = []
    for i in range(total):
        progress = i / max(1, total - 1)
        freq = start_hz + (end_hz - start_hz) * progress
        phase += 2.0 * math.pi * freq / SAMPLE_RATE
        samples.append(_clamp(0.72 * math.sin(phase) * _envelope(i, total, decay)))
    return samples


def _chord(duration: float, freqs: tuple[float, ...], decay: float) -> list[float]:
    total = int(round(duration * SAMPLE_RATE))
    gain = 0.6 / len(freqs)
    samples: list[float] = []
    for i in range(total):
        t = i / SAMPLE_RATE
        value = sum(math.sin(2.0 * math.pi * freq * t) for freq in freqs) * gain
        samples.append(_clamp(value * _envelope(i, total, decay)))
    return samples


def _noise_burst(
    duration: float,
    decay: float,
    tone: tuple[float, float] | None = None,
    gain: float = 0.55,
) -> list[float]:
    """Deterministic LCG noise; no Python random or time is used."""
    total = int(round(duration * SAMPLE_RATE))
    state = 0x5A17C0DE
    samples: list[float] = []
    for i in range(total):
        state = (1664525 * state + 1013904223) & 0xFFFFFFFF
        noise = (state / 0xFFFFFFFF) * 2.0 - 1.0
        value = noise * gain
        if tone is not None:
            freq, amount = tone
            value += amount * math.sin(2.0 * math.pi * freq * i / SAMPLE_RATE)
        samples.append(_clamp(value * _envelope(i, total, decay)))
    return samples


def _clamp(value: float) -> float:
    return max(-1.0, min(1.0, value))


def encode_wav(samples: list[float]) -> bytes:
    pcm = b"".join(struct.pack("<h", int(round(sample * 32767.0))) for sample in samples)
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as handle:
        handle.setnchannels(CHANNELS)
        handle.setsampwidth(BITS_PER_SAMPLE // 8)
        handle.setframerate(SAMPLE_RATE)
        handle.writeframes(pcm)
    return buffer.getvalue()


def build_plan() -> tuple[dict[str, bytes], dict]:
    wavs: dict[str, bytes] = {}
    entries: dict[str, dict] = {}
    for sfx_id in SFX_IDS:
        samples = build_samples(sfx_id)
        data = encode_wav(samples)
        wavs[sfx_id] = data
        entries[sfx_id] = {
            "sfx_id": sfx_id,
            "res_path": f"res://assets/audio/{sfx_id}.wav",
            "file": f"{sfx_id}.wav",
            "format": "pcm_s16le",
            "sample_rate": SAMPLE_RATE,
            "channels": CHANNELS,
            "bits_per_sample": BITS_PER_SAMPLE,
            "duration_ms": int(round(len(samples) * 1000 / SAMPLE_RATE)),
            "bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
        }

    manifest = {
        "schema_version": 1,
        "provenance": PROVENANCE,
        "format": "pcm_s16le",
        "sample_rate": SAMPLE_RATE,
        "channels": CHANNELS,
        "bits_per_sample": BITS_PER_SAMPLE,
        "sfx_count": len(entries),
        "sfx": entries,
    }
    return wavs, manifest


def sync(wavs: dict[str, bytes], manifest: dict) -> None:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    expected = {f"{sfx_id}.wav" for sfx_id in SFX_IDS} | {"audio_manifest.json"}
    for child in AUDIO_DIR.iterdir():
        if child.is_file() and child.name not in expected and not child.name.endswith(".import"):
            child.unlink()
    for sfx_id, data in wavs.items():
        (AUDIO_DIR / f"{sfx_id}.wav").write_bytes(data)
    manifest_text = json.dumps(manifest, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    MANIFEST_PATH.write_text(manifest_text, encoding="utf-8")


def check(wavs: dict[str, bytes], manifest: dict) -> list[str]:
    errors: list[str] = []
    if not AUDIO_DIR.is_dir():
        return ["src/desktop/assets/audio directory is missing"]
    expected = {f"{sfx_id}.wav" for sfx_id in SFX_IDS} | {"audio_manifest.json"}
    actual = {
        child.name
        for child in AUDIO_DIR.iterdir()
        if child.is_file() and not child.name.endswith(".import")
    }
    if actual != expected:
        errors.append(f"audio directory mismatch: expected {sorted(expected)}, got {sorted(actual)}")
    for sfx_id, data in wavs.items():
        path = AUDIO_DIR / f"{sfx_id}.wav"
        if path.is_file() and path.read_bytes() != data:
            errors.append(f"SFX WAV differs from generated output: {path}")
    expected_manifest = json.dumps(manifest, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    if not MANIFEST_PATH.is_file():
        errors.append("src/desktop/assets/audio/audio_manifest.json is missing")
    elif MANIFEST_PATH.read_text(encoding="utf-8") != expected_manifest:
        errors.append("src/desktop/assets/audio/audio_manifest.json is stale or differs from generated manifest")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify outputs without writing")
    args = parser.parse_args(argv)

    wavs, manifest = build_plan()
    if args.check:
        errors = check(wavs, manifest)
        if errors:
            for error in errors:
                print(f"M3_SFX_ERROR: {error}", file=sys.stderr)
            return 1
        print(f"M3_SFX_OK sfx={manifest['sfx_count']} provenance={PROVENANCE}")
        return 0

    sync(wavs, manifest)
    print(f"M3_SFX_WRITTEN sfx={manifest['sfx_count']} root={ROOT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
