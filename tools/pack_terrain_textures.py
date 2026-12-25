#!/usr/bin/env python3
"""Download CC0 ground PBR textures from Poly Haven and pack them for Terrain3D.

Terrain3D expects two RGBA PNGs per texture set (see its demo assets.tres):
  * <name>_alb_ht.png  : RGB = albedo (sRGB), A = height / displacement
  * <name>_nrm_rgh.png : RGB = OpenGL tangent normal (+Y), A = roughness

All source textures are CC0 1.0 (https://polyhaven.com/license). Raw downloads
are cached under .workbuddy/tmp/ by default so they never enter the repository.

Usage (Windows, Pillow + numpy required):
    D:/Python/python.exe tools/pack_terrain_textures.py
    D:/Python/python.exe tools/pack_terrain_textures.py --size 1024 --source-res 1k
    D:/Python/python.exe tools/pack_terrain_textures.py --only grass --force

Optional arguments:
    --size INT         Output width/height in pixels (default: 1024)
    --source-res STR   Poly Haven source resolution (default: 1k; e.g. 2k)
    --out DIR          Output directory (default: src/desktop/assets/terrain/textures)
    --cache DIR        Raw download cache (default: .workbuddy/tmp/terrain_textures_raw)
    --only NAME,...    Only process these purpose names
    --force            Re-download / re-pack even when cached outputs exist
    --manifest PATH    Write a JSON manifest with source metadata and output hashes
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parent.parent
API_BASE = "https://api.polyhaven.com"
USER_AGENT = "RedAlert-Terrain-Asset-Pipeline/1.0 (CC0 texture downloader)"

# purpose -> Poly Haven asset ID (verified via https://api.polyhaven.com/assets?t=textures)
ASSETS = [
    {"purpose": "grass",    "asset_id": "grass_ground"},
    {"purpose": "dirt",     "asset_id": "brown_mud_leaves_01"},
    {"purpose": "gravel",   "asset_id": "gravel_ground_01"},
    {"purpose": "road",     "asset_id": "gravel_road"},
    {"purpose": "rock",     "asset_id": "cliff_side"},
    {"purpose": "sand_mud", "asset_id": "mud_forest"},
]

# Poly Haven map name -> short suffix used in cached raw filenames
MAPS = {
    "Diffuse": "diff",
    "nor_gl": "nor_gl",
    "Rough": "rough",
    "Displacement": "disp",
}


def http_bytes(url: str, retries: int = 3) -> bytes:
    last_error = None
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=90) as resp:
                data = resp.read()
            if not data:
                raise RuntimeError(f"empty response from {url}")
            return data
        except (urllib.error.URLError, OSError, RuntimeError) as exc:
            last_error = exc
            print(f"  [retry {attempt}/{retries}] {url}: {exc}", file=sys.stderr)
            time.sleep(1.5 * attempt)
    raise RuntimeError(f"failed to fetch {url}: {last_error}")


def get_json(url: str) -> dict:
    return json.loads(http_bytes(url).decode("utf-8"))


def download_if_needed(url: str, dest: Path, force: bool = False) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0 and not force:
        return dest
    print(f"  downloading {dest.name} ...")
    tmp = dest.with_suffix(dest.suffix + ".part")
    tmp.write_bytes(http_bytes(url))
    tmp.replace(dest)
    return dest


def load_rgb(path: Path, size: int) -> np.ndarray:
    with Image.open(path) as im:
        im = im.convert("RGB")
        if im.size != (size, size):
            im = im.resize((size, size), Image.Resampling.LANCZOS)
        return np.asarray(im, dtype=np.uint8)


def load_gray(path: Path, size: int) -> np.ndarray:
    """Load a grayscale map (8-bit or 16-bit PNG) normalized to uint8 0..255."""
    with Image.open(path) as im:
        mode = im.mode
        if mode in ("I;16", "I;16L", "I;16B", "I"):
            arr = np.asarray(im, dtype=np.float32)
            max_val = float(arr.max()) if arr.size else 1.0
            scale = 65535.0 if max_val > 255.0 else 255.0
            arr = np.clip(arr / scale * 255.0, 0, 255).astype(np.uint8)
            gray = Image.fromarray(arr, mode="L")
        else:
            gray = im.convert("L")
        if gray.size != (size, size):
            gray = gray.resize((size, size), Image.Resampling.LANCZOS)
        return np.asarray(gray, dtype=np.uint8)


def normalize_normal(rgb: np.ndarray) -> np.ndarray:
    """Re-normalize an OpenGL (+Y) tangent-space normal map to unit length."""
    n = rgb.astype(np.float32) / 127.5 - 1.0
    length = np.linalg.norm(n, axis=2, keepdims=True)
    n = n / np.maximum(length, 1e-6)
    return np.clip(np.round((n + 1.0) * 127.5), 0, 255).astype(np.uint8)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pack_one(spec: dict, args: argparse.Namespace) -> dict:
    asset_id = spec["asset_id"]
    purpose = spec["purpose"]
    print(f"[{purpose}] Poly Haven '{asset_id}'")

    files = get_json(f"{API_BASE}/files/{asset_id}")
    info = get_json(f"{API_BASE}/info/{asset_id}")
    res = args.source_res

    raw_dir = args.cache / asset_id
    raw_dir.mkdir(parents=True, exist_ok=True)
    (raw_dir / "info.json").write_text(
        json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    paths: dict[str, Path] = {}
    source_urls: dict[str, str] = {}
    original_sizes: dict[str, list[int]] = {}
    for map_name, suffix in MAPS.items():
        entry = files.get(map_name, {}).get(res, {}).get("png")
        if not entry or not entry.get("url"):
            raise RuntimeError(f"missing {map_name} png at {res} for '{asset_id}'")
        url = entry["url"]
        dest = raw_dir / f"{asset_id}_{suffix}_{res}.png"
        download_if_needed(url, dest, args.force)
        if dest.stat().st_size == 0:
            raise RuntimeError(f"empty download: {dest}")
        with Image.open(dest) as probe:
            probe.verify()
        with Image.open(dest) as probe:
            original_sizes[map_name] = [probe.width, probe.height]
        paths[map_name] = dest
        source_urls[map_name] = url

    size = args.size
    albedo = load_rgb(paths["Diffuse"], size)
    height = load_gray(paths["Displacement"], size)
    normal = normalize_normal(load_rgb(paths["nor_gl"], size))
    rough = load_gray(paths["Rough"], size)

    alb_ht = np.dstack((albedo, height))
    nrm_rgh = np.dstack((normal, rough))
    args.out.mkdir(parents=True, exist_ok=True)

    out_records = []
    for filename, array in (
        (f"{purpose}_alb_ht.png", alb_ht),
        (f"{purpose}_nrm_rgh.png", nrm_rgh),
    ):
        out_path = args.out / filename
        Image.fromarray(array, mode="RGBA").save(out_path, format="PNG", optimize=True)
        with Image.open(out_path) as check:
            assert check.mode == "RGBA" and check.size == (size, size), out_path
        alpha = array[..., 3]
        assert int(alpha.min()) != int(alpha.max()), f"flat alpha channel: {out_path}"
        out_records.append({
            "file": filename,
            "bytes": out_path.stat().st_size,
            "sha256": sha256(out_path),
        })
        print(f"  wrote {filename} ({out_path.stat().st_size / 1024:.0f} KiB)")

    return {
        "purpose": purpose,
        "asset_id": asset_id,
        "name": info.get("name", ""),
        "site": "Poly Haven",
        "asset_url": f"https://polyhaven.com/a/{asset_id}",
        "authors": info.get("authors", {}),
        "license": "CC0 1.0 Universal (https://polyhaven.com/license)",
        "source_resolution": res,
        "original_sizes": original_sizes,
        "packed_size": [size, size],
        "channel_layout": {
            "alb_ht": "RGB=Diffuse (sRGB), A=Displacement/Height",
            "nrm_rgh": "RGB=Normal (OpenGL +Y), A=Roughness",
        },
        "source_urls": source_urls,
        "outputs": out_records,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=1024)
    parser.add_argument("--source-res", default="1k")
    parser.add_argument("--out", type=Path, default=REPO_ROOT / "src/desktop/assets/terrain/textures")
    parser.add_argument("--cache", type=Path, default=REPO_ROOT / ".workbuddy/tmp/terrain_textures_raw")
    parser.add_argument("--only", default="", help="comma-separated purpose names")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--manifest", type=Path, default=None)
    args = parser.parse_args()

    only = {s.strip() for s in args.only.split(",") if s.strip()}
    specs = [s for s in ASSETS if not only or s["purpose"] in only]
    if not specs:
        parser.error(f"no matching purposes; available: {[s['purpose'] for s in ASSETS]}")

    manifest = []
    for spec in specs:
        manifest.append(pack_one(spec, args))

    if args.manifest:
        args.manifest.parent.mkdir(parents=True, exist_ok=True)
        args.manifest.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"Done: {len(manifest)} texture sets, {len(manifest) * 2} PNGs in {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
