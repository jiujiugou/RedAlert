#!/usr/bin/env python3
"""Parser for original Red Alert 2 / Yuri's Revenge `.map` files.

Decodes the INI sections used by the OpenRA RA2 importer:
  - [IsoMapPack5]      -> LZO1X compressed terrain tiles / heights
  - [OverlayPack]      -> LCW (Format80) compressed overlay / resource type
  - [OverlayDataPack]  -> LCW compressed resource density
  - [Terrain]/[Waypoints]/[Structures]/[Units]/[Infantry] -> map cell actors

Coordinate mapping matches OpenRA's ImportRA2MapCommand and the resulting
OpenRA map.bin grid: width = Size.w, height = 2 * Size.h, stored [x][y].
"""
from __future__ import annotations

import base64
import io
import struct
from collections import Counter
from pathlib import Path


def _read_len(src: io.BytesIO, val: int, mask: int) -> int:
    length = val & mask
    if length:
        return length
    while True:
        b = src.read(1)[0]
        if b:
            break
        length += 255
    return length + mask + b


def lzo_decompress(src: bytes, out_len: int) -> bytes:
    """Minimal pure-python LZO1X decompressor (used by [IsoMapPack5])."""
    s = io.BytesIO(src)
    dst = bytearray()
    val = s.read(1)[0]
    if val == 17 and len(src) >= 5:
        s.read(1)
        val = s.read(1)[0]
    state = 0
    if val > 17:
        state = val - 17
        dst += s.read(state)
        val = s.read(1)[0]

    while True:
        if val > 15:
            if val > 63:
                length = (val >> 5) - 1
                dist = (s.read(1)[0] << 3) + ((val >> 2) & 7) + 1
            elif val > 31:
                length = _read_len(s, val, 31)
                val = s.read(1)[0]
                dist = (s.read(1)[0] << 6) + (val >> 2) + 1
            else:
                length = _read_len(s, val, 7)
                dist = (1 << 14) + ((val & 8) << 11)
                val = s.read(1)[0]
                dist += (s.read(1)[0] << 6) + (val >> 2)
                if dist == (1 << 14):
                    break
        elif not state:
            length = _read_len(s, val, 15)
            dst += s.read(length + 3)
            val = s.read(1)[0]
            if val > 15:
                continue
            length = 1
            dist = (1 << 11) + (s.read(1)[0] << 2) + (val >> 2) + 1
        else:
            length = 0
            dist = (s.read(1)[0] << 2) + (val >> 2) + 1

        if dist > len(dst):
            raise ValueError(f"LZO invalid back-reference {dist} > {len(dst)}")
        match_len = length + 2
        if match_len <= dist:
            start = len(dst) - dist
            dst += dst[start:start + match_len]
        else:
            chunk = dst[-dist:]
            dst += chunk * (match_len // dist) + chunk[:match_len % dist]
        state = length = val & 3
        dst += s.read(length)
        if len(dst) >= out_len:
            break
        val = s.read(1)[0]
    return bytes(dst)


def lcw_decompress(src: bytes) -> bytes:
    """OpenRA LCWCompression.DecodeInto (Format80), one chunk at a time."""
    dst = bytearray()
    off = 0
    n = len(src)

    def read() -> int:
        nonlocal off
        if off >= n:
            raise ValueError("LCW truncated")
        b = src[off]
        off += 1
        return b

    def read_word() -> int:
        lo = read()
        hi = read()
        return lo | (hi << 8)

    while True:
        i = read()
        if (i & 0x80) == 0:
            second = read()
            count = ((i & 0x70) >> 4) + 3
            rpos = ((i & 0x0F) << 8) + second
            src_index = len(dst) - rpos
            if rpos <= 0 or src_index < 0:
                raise ValueError(f"LCW invalid relative copy rpos={rpos} at {len(dst)}")
            if rpos == 1:
                dst += bytes([dst[-1]]) * count
            else:
                for k in range(count):
                    dst.append(dst[src_index + k])
        elif (i & 0x40) == 0:
            count = i & 0x3F
            if count == 0:
                break
            dst += src[off:off + count]
            off += count
        else:
            count3 = i & 0x3F
            if count3 == 0x3E:
                count = read_word()
                color = read()
                dst += bytes([color]) * count
            else:
                count = read_word() if count3 == 0x3F else count3 + 3
                src_index = read_word()
                if src_index >= len(dst):
                    raise ValueError(f"LCW invalid absolute copy {src_index} >= {len(dst)}")
                for k in range(count):
                    dst.append(dst[src_index + k])
    return bytes(dst)


def _unpack_lzo_pack(encoded: bytes) -> bytes:
    out = bytearray()
    off = 0
    while off + 4 <= len(encoded):
        clen, dlen = struct.unpack_from("<HH", encoded, off)
        off += 4
        if clen == 0 and dlen == 0:
            break
        chunk = encoded[off:off + clen]
        off += clen
        if not chunk:
            break
        out += lzo_decompress(chunk, dlen)
    return bytes(out)


def _unpack_lcw_pack(encoded: bytes) -> bytes:
    out = bytearray(1 << 18)
    off = 0
    dest_off = 0
    while dest_off < len(out):
        if off + 4 > len(encoded):
            break
        slen, dlen = struct.unpack_from("<HH", encoded, off)
        off += 4
        if slen == 0 and dlen == 0:
            break
        chunk = encoded[off:off + slen]
        off += slen
        decoded = lcw_decompress(chunk)
        copy_len = min(dlen, len(decoded), len(out) - dest_off)
        out[dest_off:dest_off + copy_len] = decoded[:copy_len]
        dest_off += dlen
    return bytes(out)


def parse_ini_sections(text: str) -> dict[str, dict[str, str]]:
    sections: dict[str, dict[str, str]] = {}
    cur = None
    for raw in text.splitlines():
        line = raw.strip("\ufeff\r")
        stripped = line.strip()
        if stripped.startswith("[") and "]" in stripped:
            cur = stripped[1:stripped.index("]")]
            sections.setdefault(cur, {})
        elif cur is not None and "=" in line and not stripped.startswith(";"):
            k, v = line.split("=", 1)
            sections[cur][k.strip()] = v.strip()
    return sections


def _section_blob(section: dict[str, str]) -> bytes:
    b64 = "".join(section[k] for k in sorted(section, key=lambda x: int(x)))
    return base64.b64decode(b64)


def map_cell_from_iso(rx: int, ry: int, full_w: int) -> tuple[int, int]:
    """Convert RA2 isometric (rx, ry) to OpenRA map cell MPos (U, V)."""
    dx = rx - ry + full_w - 1
    dy = rx + ry - full_w - 1
    u = int(dx / 2)  # C# truncation toward zero
    return u, dy


def parse_ra2_map(path: Path, tileset: dict[int, dict]) -> dict:
    text = path.read_text(encoding="latin-1")
    sections = parse_ini_sections(text)
    map_sec = sections.get("Map", {})
    basic = sections.get("Basic", {})

    size = [int(v) for v in map_sec["Size"].split(",")]
    full_w, full_h = size[2], size[3]
    local = [int(v) for v in map_sec.get("LocalSize", f"0,0,{full_w},{full_h}").split(",")]
    grid_w, grid_h = full_w, 2 * full_h

    # ---- terrain / heights
    iso_blob = _section_blob(sections["IsoMapPack5"])
    cells = (2 * full_w - 1) * full_h
    expect_len = cells * 11 + 4
    iso = _unpack_lzo_pack(iso_blob)
    if len(iso) < cells * 11:
        raise ValueError(f"{path.name}: IsoMapPack5 too short {len(iso)} < {cells * 11}")

    tiles = [[0] * grid_h for _ in range(grid_w)]
    subs = [[0] * grid_h for _ in range(grid_w)]
    levels = [[0] * grid_h for _ in range(grid_w)]
    unknown_tiles = Counter()

    for k in range(cells):
        rx, ry, tilenum, _z1, subtile, z, _ice = struct.unpack_from("<HHHhBBB", iso, k * 11)
        u, v = map_cell_from_iso(rx, ry, full_w)
        if not (0 <= u < grid_w and 0 <= v < grid_h):
            continue
        if tilenum == 0xFFFF or tilenum not in tileset:
            if tilenum != 0xFFFF:
                unknown_tiles[(tilenum, subtile)] += 1
            tilenum, subtile = 0, 0
        elif subtile not in tileset[tilenum]["tiles"]:
            unknown_tiles[(tilenum, subtile)] += 1
            subtile = 0
            if subtile not in tileset[tilenum]["tiles"]:
                tilenum = 0
        tiles[u][v] = tilenum
        subs[u][v] = subtile
        levels[u][v] = z

    # ---- overlay / resources
    resource = [[0] * grid_h for _ in range(grid_w)]
    overlay_blob = _section_blob(sections["OverlayPack"]) if "OverlayPack" in sections else b""
    overlay_data_blob = _section_blob(sections["OverlayDataPack"]) if "OverlayDataPack" in sections else b""
    overlay = _unpack_lcw_pack(overlay_blob) if overlay_blob else bytes(1 << 18)
    overlay_data = _unpack_lcw_pack(overlay_data_blob) if overlay_data_blob else bytes(1 << 18)
    overlay_counts = Counter()

    for y in range(full_h):
        for x in range(2 * full_w - 2, -1, -1):
            dx = x
            dy = y * 2 + (x % 2)
            u = dx // 2
            v = dy
            rx = (dx + dy) // 2 + 1
            ry = dy - rx + full_w + 1
            idx = rx + 512 * ry
            if 0 <= idx < len(overlay):
                otype = overlay[idx]
                if otype != 0xFF:
                    overlay_counts[otype] += 1
                    if otype in (0x01, 0x02) and 0 <= u < grid_w and 0 <= v < grid_h:
                        resource[u][v] = 1 if otype == 0x01 else 2

    # ---- actors
    actors: list[tuple[str, int, int]] = []  # (name, map cell U, V)
    terrain_actors: list[tuple[str, int, int]] = []

    def add_iso_pos(name: str, pos: int, target: list):
        ry = pos // 1000
        rx = pos - ry * 1000
        u, v = map_cell_from_iso(rx, ry, full_w)
        target.append((name.lower(), u, v))

    for key, val in sections.get("Terrain", {}).items():
        try:
            add_iso_pos(val, int(key), terrain_actors)
        except ValueError:
            pass

    spawns: list[tuple[str, int, int]] = []
    waypoints: list[tuple[int, int, int]] = []
    for key, val in sections.get("Waypoints", {}).items():
        try:
            u, v = map_cell_from_iso(int(val) % 1000, int(val) // 1000, full_w)
        except ValueError:
            continue
        try:
            wp = int(key)
        except ValueError:
            wp = -1
        waypoints.append((wp, u, v))
        if 0 <= wp <= 7:
            spawns.append((f"wp{wp}", u, v))

    specials: list[tuple[str, int, int]] = []
    special_types = {"caoild", "caoutp", "caairp", "cahosp"}
    for sec_name in ("Structures", "Units", "Infantry"):
        for key, val in sections.get(sec_name, {}).items():
            parts = [p.strip() for p in val.split(",")]
            if len(parts) < 5:
                continue
            name = parts[1].lower()
            try:
                rx, ry = int(parts[3]), int(parts[4])
            except ValueError:
                continue
            u, v = map_cell_from_iso(rx, ry, full_w)
            if name in special_types:
                specials.append((name, u, v))
            actors.append((name, u, v))

    return {
        "path": str(path),
        "theater": map_sec.get("Theater", "TEMPERATE").upper(),
        "basic": basic,
        "full_w": full_w,
        "full_h": full_h,
        "grid_w": grid_w,
        "grid_h": grid_h,
        "local": local,
        "tiles": tiles,
        "subs": subs,
        "levels": levels,
        "resource": resource,
        "terrain_actors": terrain_actors,
        "spawns": spawns,
        "waypoints": waypoints,
        "specials": specials,
        "actors": actors,
        "overlay_counts": overlay_counts,
        "unknown_tiles": unknown_tiles,
        "source_path": path,
    }


def tile_surface(parsed: dict, tileset: dict[int, dict], classify_surface) -> list[list[int]]:
    w, h = parsed["grid_w"], parsed["grid_h"]
    tiles, subs = parsed["tiles"], parsed["subs"]
    surface = [[0] * h for _ in range(w)]
    unknown = Counter()
    for x in range(w):
        for y in range(h):
            t, s = tiles[x][y], subs[x][y]
            tp = tileset.get(t)
            tt = tp["tiles"].get(s) if tp else None
            if tp is None or tt is None:
                unknown[(t, s)] += 1
                terrain = ""
                cats: list[str] = []
            else:
                terrain = tt.get("terrain", "")
                cats = tp.get("cats", [])
            surface[x][y] = classify_surface(terrain, cats)
    parsed["unknown_surfaces"] = unknown
    return surface
