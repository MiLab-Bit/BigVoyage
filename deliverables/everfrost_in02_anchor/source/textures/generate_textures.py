#!/usr/bin/env python3
"""Generate seamless PBR texture sets for Yongdong / Frost Iron King.

All textures are procedural and authored for this task.  Output:
  godot/assets/textures/<name>_basecolor.png (sRGB)
  godot/assets/textures/<name>_normal.png    (OpenGL, linear)
  godot/assets/textures/<name>_roughness.png (linear)
  godot/assets/textures/<name>_metallic.png  (linear, where useful)
"""
from __future__ import annotations

import math
import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "godot" / "assets" / "textures"
OUT.mkdir(parents=True, exist_ok=True)


def fbm(size: int, octaves: int = 5, base_freq: float = 4.0,
        persistence: float = 0.55, seed: int = 0,
        stretch: tuple[float, float] = (1.0, 1.0)) -> np.ndarray:
    """Periodic fBm filtered noise in [0,1]."""
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(size)[:, None] * size / max(stretch[1], 1e-6)
    fx = np.fft.fftfreq(size)[None, :] * size / max(stretch[0], 1e-6)
    k = np.sqrt(fx * fx + fy * fy)
    acc = np.zeros((size, size), dtype=np.float64)
    amp = 1.0
    norm = 0.0
    for o in range(octaves):
        freq = base_freq * (2.0 ** o)
        # band-ish low pass, zero at DC to avoid a constant offset
        filt = (k / freq) ** 1.6 * np.exp(-(k / freq) ** 2.0)
        white = rng.normal(size=(size, size))
        spec = np.fft.fft2(white) * filt
        layer = np.real(np.fft.ifft2(spec))
        # normalize each octave robustly
        lo, hi = np.percentile(layer, [1, 99])
        if hi - lo > 1e-8:
            layer = np.clip((layer - lo) / (hi - lo), 0, 1)
        acc += layer * amp
        norm += amp
        amp *= persistence
    acc /= max(norm, 1e-6)
    lo, hi = np.percentile(acc, [0.5, 99.5])
    return np.clip((acc - lo) / max(hi - lo, 1e-6), 0, 1)


def smoothstep(e0: float, e1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - e0) / max(e1 - e0, 1e-6), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def height_to_normal(height: np.ndarray, strength: float = 3.0) -> np.ndarray:
    h = height.astype(np.float64)
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * strength
    dy = (np.roll(h, -1, axis=0) - np.roll(h, 1, axis=0)) * strength
    nz = np.ones_like(h)
    length = np.sqrt(dx * dx + dy * dy + nz * nz)
    nx, ny, nz = -dx / length, -dy / length, nz / length
    rgb = np.stack([nx * 0.5 + 0.5, ny * 0.5 + 0.5, nz * 0.5 + 0.5], axis=-1)
    return (np.clip(rgb, 0, 1) * 255).astype(np.uint8)


def save_set(name: str, base: np.ndarray, height: np.ndarray, rough: np.ndarray,
             metallic: np.ndarray | None = None, normal_strength: float = 3.0,
             emission: np.ndarray | None = None) -> None:
    """base: HxWx3 float 0..1; height/rough: HxW float 0..1."""
    base_u8 = (np.clip(base, 0, 1) * 255).astype(np.uint8)
    Image.fromarray(base_u8, "RGB").save(OUT / f"{name}_basecolor.png")
    Image.fromarray(height_to_normal(height, normal_strength), "RGB").save(
        OUT / f"{name}_normal.png")
    rough_u8 = (np.clip(rough, 0, 1) * 255).astype(np.uint8)
    Image.fromarray(np.stack([rough_u8] * 3, axis=-1), "RGB").save(
        OUT / f"{name}_roughness.png")
    if metallic is not None:
        m = (np.clip(metallic, 0, 1) * 255).astype(np.uint8)
        Image.fromarray(np.stack([m] * 3, axis=-1), "RGB").save(
            OUT / f"{name}_metallic.png")
    if emission is not None:
        e = (np.clip(emission, 0, 1) * 255).astype(np.uint8)
        Image.fromarray(e, "RGB").save(OUT / f"{name}_emission.png")
    print(f"  wrote {name}")


def hash2(x: np.ndarray, y: np.ndarray, seed: int) -> np.ndarray:
    n = (x.astype(np.int64) * 374761393 + y.astype(np.int64) * 668265263
         + seed * 1442695041) & 0xFFFFFFFF
    n = (n ^ (n >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0


def make_ice_bricks(size: int = 1024) -> None:
    yy, xx = np.mgrid[0:size, 0:size]
    row_h, brick_w = 128, 256
    row = yy // row_h
    offset = (row % 2) * (brick_w // 2)
    lx = (xx + offset) % brick_w
    ly = yy % row_h
    edge = np.minimum(np.minimum(lx, brick_w - 1 - lx),
                      np.minimum(ly, row_h - 1 - ly))
    gap, bevel = 5.0, 22.0
    face = smoothstep(gap, gap + bevel, edge)
    brick_id = (xx + offset) // brick_w
    bh = hash2(brick_id, row, 11)
    bh2 = hash2(brick_id, row, 29)

    n = fbm(size, 5, 5, 0.55, 3)
    n2 = fbm(size, 4, 19, 0.5, 4)
    # frost settles on upper lips and in mortar
    lip = (1.0 - smoothstep(gap + bevel * 0.4, gap + bevel * 1.8, ly))
    frost = np.clip(lip * 0.55 + smoothstep(0.58, 0.8, n) * 0.45, 0, 1)
    frost *= (0.35 + 0.65 * face)

    mortar_col = np.array([0.145, 0.19, 0.225])
    ice_col = np.array([0.47, 0.59, 0.66])
    var = (bh[..., None] - 0.5) * 0.16 + (n[..., None] - 0.5) * 0.10
    base_ice = np.clip(ice_col + var + (n2[..., None] - 0.5) * 0.05, 0, 1)
    base = mortar_col[None, None, :] * (1 - face[..., None]) + base_ice * face[..., None]
    frost_col = np.array([0.80, 0.88, 0.92])
    base = base * (1 - frost[..., None] * 0.72) + frost_col[None, None, :] * frost[..., None] * 0.72

    # dark hairline cracks
    crack_noise = fbm(size, 4, 9, 0.6, 8)
    crack = (1.0 - smoothstep(0.004, 0.018, np.abs(crack_noise - 0.5)))
    crack *= face * smoothstep(0.35, 0.7, n2)
    base *= (1 - crack[..., None] * 0.55)

    height = 0.10 + 0.72 * face + 0.10 * n * face - 0.18 * crack
    rough = 0.30 + 0.30 * (1 - face) + 0.38 * frost + 0.08 * n
    metallic = np.full((size, size), 0.06)
    save_set("ice_bricks", base, height, rough, metallic, 4.2)


def make_cold_iron(size: int = 1024) -> None:
    yy, xx = np.mgrid[0:size, 0:size]
    plate_h, plate_w = 256, 512
    row = yy // plate_h
    offset = (row % 2) * (plate_w // 2)
    lx = (xx + offset) % plate_w
    ly = yy % plate_h
    edge = np.minimum(np.minimum(lx, plate_w - 1 - lx),
                      np.minimum(ly, plate_h - 1 - ly))
    gap, bevel = 4.0, 14.0
    face = smoothstep(gap, gap + bevel, edge)
    plate_id = (xx + offset) // plate_w
    ph = hash2(plate_id, row, 71)

    # rivets near plate corners
    rivet_d = np.full((size, size), 100.0)
    for rx, ry in [(30, 30), (plate_w - 30, 30), (30, plate_h - 30),
                   (plate_w - 30, plate_h - 30)]:
        # distance in wrapped local space (positions are inside each tile)
        dx = np.abs(((lx - rx + plate_w / 2) % plate_w) - plate_w / 2)
        dy = np.abs(((ly - ry + plate_h / 2) % plate_h) - plate_h / 2)
        rivet_d = np.minimum(rivet_d, np.sqrt(dx * dx + dy * dy))
    rivet = 1.0 - smoothstep(5.0, 12.0, rivet_d)

    n = fbm(size, 5, 7, 0.55, 12)
    scratch_noise = fbm(size, 4, 24, 0.5, 13, stretch=(0.25, 4.0))
    scratches = smoothstep(0.62, 0.78, scratch_noise) * smoothstep(0.55, 0.8, n)
    frost = smoothstep(0.60, 0.82, fbm(size, 4, 4, 0.6, 15))
    frost *= 0.25 + 0.75 * (1.0 - smoothstep(0.0, 0.25, ly / plate_h))

    dark = np.array([0.10, 0.13, 0.16])
    iron = np.array([0.40, 0.47, 0.53])
    var = (ph[..., None] - 0.5) * 0.12 + (n[..., None] - 0.5) * 0.13
    base_iron = np.clip(iron + var, 0, 1)
    base = dark[None, None, :] * (1 - face[..., None]) + base_iron * face[..., None]
    base += scratches[..., None] * np.array([0.22, 0.25, 0.27])
    base = base * (1 - frost[..., None] * 0.55) + np.array([0.72, 0.81, 0.86]) * frost[..., None] * 0.55

    height = 0.12 + 0.62 * face + 0.30 * rivet - 0.10 * scratches + 0.04 * n
    rough = 0.34 + 0.22 * (1 - face) + 0.28 * frost + 0.10 * scratches
    metallic = np.clip(0.88 - 0.30 * frost - 0.15 * (1 - face), 0, 1)
    save_set("cold_iron", base, height, rough, metallic, 3.6)



def make_armor_plates(size: int = 1024) -> None:
    """Lamellar cold-iron: overlapping rows of small plates, rivets, frost."""
    yy, xx = np.mgrid[0:size, 0:size]
    row_h, plate_w = 128, 128
    row = yy // row_h
    ly = yy % row_h
    offset = (row % 2) * (plate_w // 2)
    lx = (xx + offset) % plate_w
    plate_id = (xx + offset) // plate_w
    ph = hash2(plate_id, row, 91)

    h_gap = smoothstep(8, 22, ly)
    bottom = 1.0 - smoothstep(row_h - 18, row_h - 3, ly)
    side = np.minimum(lx, plate_w - 1 - lx)
    v_gap = smoothstep(3, 10, side)
    face = np.clip(h_gap * v_gap * (0.35 + 0.65 * (1 - bottom)), 0, 1)

    top_lip = 1.0 - smoothstep(4, 18, ly)
    ridge = 1.0 - smoothstep(0.0, 10.0, np.abs(lx - plate_w / 2))

    rivet_d = np.full((size, size), 99.0)
    for rx, ry in ((16, 20), (plate_w - 16, 20)):
        dx = np.abs(((lx - rx + plate_w / 2) % plate_w) - plate_w / 2)
        dy = np.abs(((ly - ry + row_h / 2) % row_h) - row_h / 2)
        rivet_d = np.minimum(rivet_d, np.sqrt(dx * dx + dy * dy))
    rivet = 1.0 - smoothstep(4.0, 9.0, rivet_d)

    n = fbm(size, 5, 8, 0.55, 92)
    scratch = smoothstep(0.60, 0.78,
                         fbm(size, 4, 26, 0.5, 93, stretch=(0.25, 3.5)))
    frost = smoothstep(0.63, 0.84, fbm(size, 4, 4, 0.6, 94))
    frost *= (0.25 + 0.75 * top_lip) * (0.35 + 0.65 * face)

    dark = np.array([0.115, 0.15, 0.18])
    iron = np.array([0.50, 0.59, 0.67])
    var = (ph[..., None] - 0.5) * 0.16 + (n[..., None] - 0.5) * 0.12
    base_iron = np.clip(iron + var, 0, 1)
    base = dark[None, None, :] * (1 - face[..., None]) + base_iron * face[..., None]
    base += top_lip[..., None] * np.array([0.18, 0.21, 0.23]) * 0.55
    base += ridge[..., None] * np.array([0.07, 0.09, 0.10])
    base += scratch[..., None] * np.array([0.25, 0.29, 0.32])
    base = base * (1 - frost[..., None] * 0.60) + np.array([0.74, 0.83, 0.88]) * frost[..., None] * 0.60

    height = (0.10 + 0.58 * face + 0.24 * top_lip + 0.28 * rivet
              + 0.08 * ridge - 0.10 * scratch + 0.035 * n)
    rough = 0.34 + 0.22 * (1 - face) + 0.28 * frost + 0.08 * scratch
    metallic = np.clip(0.68 - 0.26 * frost - 0.14 * (1 - face), 0, 1)
    save_set("armor_plates", base, height, rough, metallic, 3.4)


def make_snow(size: int = 1024) -> None:
    n = fbm(size, 5, 3, 0.6, 21)
    wind = fbm(size, 4, 10, 0.5, 22, stretch=(0.35, 3.0))
    fine = fbm(size, 3, 45, 0.5, 23)
    ripples = np.sin((np.mgrid[0:size, 0:size][0] * 0.11
                      + wind * 18.0)) * 0.5 + 0.5
    height = 0.45 * n + 0.30 * wind + 0.08 * fine + 0.06 * ripples
    base_col = np.array([0.78, 0.85, 0.90])
    shade = (n - 0.5)[..., None] * 0.10 + (wind - 0.5)[..., None] * 0.05
    base = np.clip(base_col[None, None, :] + shade, 0, 1)
    sparkle = smoothstep(0.82, 0.95, fine) * 0.35
    base += sparkle[..., None]
    rough = np.full((size, size), 0.88) + 0.08 * (1 - n)
    save_set("snow", base, height, rough, np.zeros((size, size)), 1.4)


def make_glacier_ice(size: int = 1024) -> None:
    n = fbm(size, 5, 4, 0.55, 31)
    n2 = fbm(size, 4, 14, 0.55, 32)
    # Voronoi-ish crack network via ridged noise
    ridged = 1.0 - np.abs(n2 - 0.5) * 2.0
    cracks = 1.0 - smoothstep(0.90, 0.985, ridged)
    cracks *= smoothstep(0.35, 0.65, n)
    bubbles = smoothstep(0.78, 0.9, fbm(size, 3, 55, 0.5, 33))

    deep = np.array([0.16, 0.36, 0.46])
    pale = np.array([0.62, 0.82, 0.88])
    t = np.clip(0.35 + 0.55 * n + 0.15 * n2, 0, 1)
    base = deep[None, None, :] * (1 - t[..., None]) + pale[None, None, :] * t[..., None]
    base = base * (1 - cracks[..., None] * 0.75)
    base += bubbles[..., None] * 0.22
    height = 0.55 + 0.18 * n - 0.32 * cracks + 0.05 * bubbles
    rough = 0.16 + 0.18 * n + 0.20 * cracks + 0.05 * bubbles
    metallic = np.full((size, size), 0.03)
    save_set("glacier_ice", base, height, rough, metallic, 2.8)



def make_harbor_ice(size: int = 1024) -> None:
    """Smoother frozen harbour ice: pale, broad floes, subtle cracks."""
    n = fbm(size, 5, 4, 0.55, 101)
    n2 = fbm(size, 4, 15, 0.55, 102)
    ridged = 1.0 - np.abs(n2 - 0.5) * 2.0
    cracks = 1.0 - smoothstep(0.945, 0.992, ridged)
    cracks *= smoothstep(0.38, 0.7, n)
    snow_patch = smoothstep(0.62, 0.8, fbm(size, 4, 3, 0.6, 103))

    deep = np.array([0.30, 0.50, 0.60])
    pale = np.array([0.67, 0.82, 0.88])
    t = np.clip(0.30 + 0.62 * n + 0.10 * n2, 0, 1)
    base = deep[None, None, :] * (1 - t[..., None]) + pale[None, None, :] * t[..., None]
    base *= (1 - cracks[..., None] * 0.35)
    frost = np.clip(snow_patch * 0.55, 0, 0.65)
    base = base * (1 - frost[..., None]) + np.array([0.82, 0.90, 0.94]) * frost[..., None]

    height = 0.55 + 0.16 * n - 0.20 * cracks + 0.08 * snow_patch
    rough = 0.34 + 0.16 * n + 0.22 * cracks + 0.28 * snow_patch
    metallic = np.full((size, size), 0.01)
    save_set("harbor_ice", base, height, rough, metallic, 1.5)


def make_paving(size: int = 1024) -> None:
    yy, xx = np.mgrid[0:size, 0:size]
    slab_h, slab_w = 256, 256
    row = yy // slab_h
    offset = (row % 2) * 128
    lx = (xx + offset) % slab_w
    ly = yy % slab_h
    edge = np.minimum(np.minimum(lx, slab_w - 1 - lx),
                      np.minimum(ly, slab_h - 1 - ly))
    face = smoothstep(5, 26, edge)
    sid = (xx + offset) // slab_w
    sh = hash2(sid, row, 41)
    n = fbm(size, 5, 6, 0.55, 42)
    frost = smoothstep(0.57, 0.8, fbm(size, 4, 3, 0.6, 43)) * 0.6

    dark = np.array([0.12, 0.16, 0.19])
    stone = np.array([0.31, 0.39, 0.44])
    var = (sh[..., None] - 0.5) * 0.13 + (n[..., None] - 0.5) * 0.10
    base = dark[None, None, :] * (1 - face[..., None]) + np.clip(stone + var, 0, 1) * face[..., None]
    base = base * (1 - frost[..., None] * 0.6) + np.array([0.74, 0.82, 0.87]) * frost[..., None] * 0.6
    crack_noise = fbm(size, 4, 11, 0.6, 44)
    crack = (1 - smoothstep(0.003, 0.014, np.abs(crack_noise - 0.5))) * face
    base *= 1 - crack[..., None] * 0.5
    height = 0.12 + 0.68 * face + 0.06 * n - 0.12 * crack
    rough = 0.62 + 0.20 * (1 - face) + 0.18 * frost
    metallic = np.full((size, size), 0.03)
    save_set("paving_stone", base, height, rough, metallic, 3.0)


def make_wood(size: int = 1024) -> None:
    yy, xx = np.mgrid[0:size, 0:size]
    plank_w = 128
    plank = xx // plank_w
    lx = xx % plank_w
    edge = np.minimum(lx, plank_w - 1 - lx)
    gap = 1.0 - smoothstep(2, 7, edge)
    grain = fbm(size, 5, 9, 0.55, 51, stretch=(5.0, 0.35))
    fine = fbm(size, 3, 35, 0.5, 52, stretch=(9.0, 0.2))
    ph = hash2(plank, np.zeros_like(plank), 53)
    base_col = np.array([0.20, 0.185, 0.17])
    var = (grain[..., None] - 0.5) * 0.16 + (ph[..., None] - 0.5) * 0.07
    base = np.clip(base_col[None, None, :] + var, 0, 1)
    base *= 1 - gap[..., None] * 0.7
    frost = smoothstep(0.62, 0.82, fbm(size, 4, 4, 0.6, 54)) * 0.45
    base = base * (1 - frost[..., None]) + np.array([0.72, 0.80, 0.84]) * frost[..., None]
    height = 0.55 + 0.22 * grain + 0.08 * fine - 0.45 * gap
    rough = 0.78 + 0.12 * grain - 0.25 * frost
    save_set("frozen_wood", base, height, rough, np.zeros((size, size)), 2.4)


def draw_wrapped_line(draw: ImageDraw.ImageDraw, size: int, pts, fill, width: int = 1):
    for ox in (-size, 0, size):
        for oy in (-size, 0, size):
            shifted = [(x + ox, y + oy) for x, y in pts]
            draw.line(shifted, fill=fill, width=width)


def make_banner(size: int = 512) -> None:
    # Vertical banner cloth, unique UV, no tiling.
    img = Image.new("RGB", (size, size), (28, 43, 51))
    draw = ImageDraw.Draw(img)
    rng = np.random.default_rng(61)
    arr = np.asarray(img).astype(np.float32) / 255
    n = fbm(size, 4, 6, 0.6, 61)
    arr += (n[..., None] - 0.5) * 0.10
    # woven vertical bands
    xx = np.arange(size)[None, :]
    weave = ((xx % 4) < 2) * 0.025
    arr += weave[..., None]
    # frost near bottom and edges
    yy = np.arange(size)[:, None]
    edge_dist = np.minimum(xx, size - 1 - xx)
    frost = np.clip((1 - smoothstep(0, 45, edge_dist)) * 0.5
                    + smoothstep(size * 0.62, size, yy) * 0.55
                    * smoothstep(0.45, 0.7, n), 0, 0.8)
    arr = arr * (1 - frost[..., None]) + np.array([0.72, 0.81, 0.86]) * frost[..., None]
    img = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))
    draw = ImageDraw.Draw(img)
    # faded geometric oath sigil: square + diamond + vertical strokes
    col = (142, 164, 173)
    cx = size // 2
    draw.rectangle([cx - 92, 150, cx + 92, 334], outline=col, width=8)
    draw.polygon([(cx, 178), (cx + 62, 242), (cx, 306), (cx - 62, 242)], outline=col, width=7)
    for i in range(5):
        x = cx - 60 + i * 30
        draw.line([(x, 360), (x + 8, 402), (x - 4, 438)], fill=col, width=5)
    # tears / worn holes near the bottom
    for _ in range(9):
        x = int(rng.integers(40, size - 40))
        y = int(rng.integers(size - 120, size - 10))
        r = int(rng.integers(5, 20))
        draw.polygon([(x, y), (x + r, y + r * 2), (x - r // 2, y + r)],
                     fill=(17, 27, 33))
    img.save(OUT / "banner_basecolor.png")
    h = fbm(size, 4, 20, 0.5, 62) * 0.2 + weave
    Image.fromarray(height_to_normal(h, 1.2)).save(OUT / "banner_normal.png")
    rough = np.full((size, size), 0.92)
    r = (rough * 255).astype(np.uint8)
    Image.fromarray(np.stack([r] * 3, axis=-1)).save(OUT / "banner_roughness.png")
    print("  wrote banner")


def make_oath_band(w: int = 1024, h: int = 128) -> None:
    img = Image.new("RGB", (w, h), (44, 57, 66))
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(71)
    # repeated angular pseudo-runes: six strokes per oath unit
    unit = 64
    for x0 in range(0, w, unit):
        for k in range(6):
            x = x0 + 8 + k * 8
            y = 36 + int(rng.integers(-4, 5))
            d.line([(x, y), (x, y + 44)], fill=(18, 26, 31), width=3)
            if k % 2 == 0:
                d.line([(x, y + 8), (x + 6, y + 18), (x, y + 28)],
                       fill=(20, 29, 34), width=2)
            else:
                d.line([(x, y + 12), (x - 5, y + 22), (x, y + 32)],
                       fill=(20, 29, 34), width=2)
    # frost specks
    arr = np.asarray(img).astype(np.float32) / 255
    n = fbm(128, 4, 8, 0.55, 72)
    n = np.resize(n, (h, w)) if n.shape != (h, w) else n
    frost = smoothstep(0.62, 0.85, n) * 0.35
    arr = arr * (1 - frost[..., None]) + np.array([0.7, 0.8, 0.85]) * frost[..., None]
    Image.fromarray((arr * 255).astype(np.uint8)).save(OUT / "oath_band_basecolor.png")
    Image.fromarray(height_to_normal(n * 0.3, 1.5)).resize((w, h)).save(
        OUT / "oath_band_normal.png")
    print("  wrote oath_band")


def make_rune_ring(size: int = 2048) -> None:
    cx = cy = size / 2
    img = Image.new("RGB", (size, size), (23, 33, 40))
    d = ImageDraw.Draw(img)
    em = Image.new("RGB", (size, size), (0, 0, 0))
    de = ImageDraw.Draw(em)

    def ring(r, color, width, emit=False):
        box = [cx - r, cy - r, cx + r, cy + r]
        d.ellipse(box, outline=color, width=width)
        if emit:
            de.ellipse(box, outline=(116, 211, 230), width=max(3, width // 2))

    ring(980, (73, 91, 101), 10)
    ring(930, (38, 52, 61), 26)
    ring(880, (95, 115, 124), 4, True)
    ring(700, (60, 78, 88), 6)
    ring(660, (105, 131, 140), 3, True)
    ring(470, (54, 70, 80), 5)
    ring(430, (100, 124, 134), 3, True)
    ring(250, (64, 84, 94), 8)

    # radial segments in the outer band
    rng = np.random.default_rng(81)
    for i in range(72):
        a = i * 2 * math.pi / 72
        r0, r1 = 710, 870
        p0 = (cx + math.cos(a) * r0, cy + math.sin(a) * r0)
        p1 = (cx + math.cos(a) * r1, cy + math.sin(a) * r1)
        col = (82, 103, 113) if i % 3 else (112, 138, 146)
        d.line([p0, p1], fill=col, width=4)
        if i % 6 == 0:
            de.line([p0, p1], fill=(70, 160, 180), width=3)

    # angular runes around the middle ring
    glyph_count = 48
    for i in range(glyph_count):
        a = i * 2 * math.pi / glyph_count
        r = 565
        gx, gy = cx + math.cos(a) * r, cy + math.sin(a) * r
        # local tangent/radial basis
        tx, ty = -math.sin(a), math.cos(a)
        rx, ry = math.cos(a), math.sin(a)

        def pt(u, v):
            return (gx + tx * u + rx * v, gy + ty * u + ry * v)

        strokes = []
        h = 46
        w = 22
        kind = i % 6
        if kind == 0:
            strokes = [[(-w / 2, -h / 2), (-w / 2, h / 2)],
                       [(-w / 2, 0), (w / 2, -h / 3)],
                       [(-w / 2, 0), (w / 2, h / 3)]]
        elif kind == 1:
            strokes = [[(0, -h / 2), (0, h / 2)],
                       [(-w / 2, -h / 6), (0, h / 4), (w / 2, -h / 6)]]
        elif kind == 2:
            strokes = [[(-w / 2, -h / 2), (w / 2, h / 2)],
                       [(w / 2, -h / 2), (-w / 2, h / 2)]]
        elif kind == 3:
            strokes = [[(-w / 2, -h / 2), (w / 2, -h / 2), (0, h / 2)],
                       [(-w / 2, h / 2), (w / 2, h / 2)]]
        elif kind == 4:
            strokes = [[(-w / 2, -h / 2), (-w / 2, h / 2), (w / 2, h / 2)],
                       [(w / 2, -h / 2), (w / 2, 0)]]
        else:
            strokes = [[(0, -h / 2), (-w / 2, h / 2), (w / 2, h / 2), (0, -h / 2)]]
        for s in strokes:
            d.line([pt(u, v) for u, v in s], fill=(128, 151, 159), width=5)
            de.line([pt(u, v) for u, v in s], fill=(126, 226, 244), width=4)

    # frost / wear overlay
    arr = np.asarray(img).astype(np.float32) / 255
    small = fbm(512, 5, 5, 0.6, 82)
    n = np.asarray(Image.fromarray((small * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC)).astype(np.float32) / 255
    frost = smoothstep(0.60, 0.82, n)[..., None] * 0.45
    arr = arr * (1 - frost) + np.array([0.74, 0.83, 0.88]) * frost
    Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8)).save(
        OUT / "rune_ring_basecolor.png")
    em_arr = np.asarray(em).astype(np.float32) / 255
    # bloom-ish broad glow in emission map
    glow = np.asarray(em.filter(ImageFilter.GaussianBlur(10))).astype(np.float32) / 255
    em_arr = np.clip(em_arr + glow * 0.55, 0, 1)
    Image.fromarray((em_arr * 255).astype(np.uint8)).save(
        OUT / "rune_ring_emission.png")
    Image.fromarray(height_to_normal(n * 0.25, 1.6)).save(
        OUT / "rune_ring_normal.png")
    rough = np.full((size, size), 0.55)
    r = (rough * 255).astype(np.uint8)
    Image.fromarray(np.stack([r] * 3, axis=-1)).save(OUT / "rune_ring_roughness.png")
    print("  wrote rune_ring")


def main() -> None:
    print(f"Generating textures into {OUT}")
    make_ice_bricks()
    make_cold_iron()
    make_armor_plates()
    make_snow()
    make_glacier_ice()
    make_harbor_ice()
    make_paving()
    make_wood()
    make_banner()
    make_oath_band()
    make_rune_ring()
    print("Done.")


if __name__ == "__main__":
    main()
