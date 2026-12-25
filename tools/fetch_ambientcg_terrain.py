"""Download ambientCG CC0 ground PBR materials and pack them for Terrain3D.

Usage:
    D:/Python/python.exe tools/fetch_ambientcg_terrain.py

Output (1024x1024 RGBA PNG, Terrain3D convention):
    *_alb_ht.png   RGB = Albedo (sRGB), A = Displacement/Height (linear)
    *_nrm_rgh.png  RGB = NormalGL (OpenGL +Y), A = Roughness (linear)

Source: https://ambientcg.com/ (all assets CC0 1.0 Universal).
Requires Pillow + numpy. Raw zips are cached in .workbuddy/tmp/terrain_textures_raw/.
"""

from __future__ import annotations

import io
import json
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "src" / "desktop" / "assets" / "terrain" / "textures"
CACHE_DIR = ROOT / ".workbuddy" / "tmp" / "terrain_textures_raw"

ASSETS = [
    ("Ground030", "ac_ground030"),
    ("Rock030", "ac_rock030"),
]


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "RedAlert/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)


def fetch_bytes(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "RedAlert/1.0"})
    with urllib.request.urlopen(req, timeout=120) as resp:
        return resp.read()


def find_member(names: list[str], token: str) -> str:
    for name in names:
        low = name.lower()
        if token in low and low.endswith((".png", ".jpg", ".jpeg")):
            return name
    raise RuntimeError(f"missing member for {token!r} in {names}")


def load_gray(path_or_bytes, size: int = 1024) -> np.ndarray:
    with Image.open(path_or_bytes) as im:
        im = im.convert("L").resize((size, size), Image.Resampling.LANCZOS)
        return np.asarray(im, dtype=np.uint8)


def load_rgb(path_or_bytes, size: int = 1024) -> np.ndarray:
    with Image.open(path_or_bytes) as im:
        im = im.convert("RGB").resize((size, size), Image.Resampling.LANCZOS)
        return np.asarray(im, dtype=np.uint8)


def pack(asset_id: str, prefix: str) -> None:
    url = f"https://ambientcg.com/api/v2/full_json?id={asset_id}&include=downloadData"
    data = fetch_json(url)
    assert data["numberOfResults"] == 1, f"asset not found: {asset_id}"
    downloads = data["foundAssets"][0]["downloadFolders"]["default"][
        "downloadFiletypeCategories"
    ]["zip"]["downloads"]
    zip_entry = next((d for d in downloads if d["attribute"] == "1K-PNG"), None)
    if zip_entry is None:
        zip_entry = next(d for d in downloads if d["attribute"] == "1K-JPG")
    zip_url = zip_entry["fullDownloadPath"]

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache = CACHE_DIR / zip_entry["fileName"]
    if not cache.exists() or cache.stat().st_size != zip_entry["size"]:
        print(f"downloading {zip_url}", flush=True)
        cache.write_bytes(fetch_bytes(zip_url))
    assert cache.stat().st_size == zip_entry["size"], f"size mismatch: {cache}"

    with zipfile.ZipFile(cache) as zf:
        names = zf.namelist()
        color = load_rgb(io.BytesIO(zf.read(find_member(names, "_color"))))
        disp = load_gray(io.BytesIO(zf.read(find_member(names, "_displacement"))))
        nrm = load_rgb(io.BytesIO(zf.read(find_member(names, "_normalgl"))))
        rough = load_gray(io.BytesIO(zf.read(find_member(names, "_roughness"))))

    # Renormalize normal vector after resize so RGB stays unit length.
    n = nrm.astype(np.float32) / 255.0 * 2.0 - 1.0
    n /= np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 1e-6)
    nrm = np.clip((n * 0.5 + 0.5) * 255.0, 0, 255).astype(np.uint8)

    alb_ht = np.dstack([color, disp])
    nrm_rgh = np.dstack([nrm, rough])

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    p1 = OUT_DIR / f"{prefix}_alb_ht.png"
    p2 = OUT_DIR / f"{prefix}_nrm_rgh.png"
    Image.fromarray(alb_ht, "RGBA").save(p1, optimize=True)
    Image.fromarray(nrm_rgh, "RGBA").save(p2, optimize=True)
    print(
        f"OK {asset_id} -> {p1.name} ({p1.stat().st_size} B), "
        f"{p2.name} ({p2.stat().st_size} B)",
        flush=True,
    )


def main() -> None:
    for asset_id, prefix in ASSETS:
        pack(asset_id, prefix)


if __name__ == "__main__":
    main()
