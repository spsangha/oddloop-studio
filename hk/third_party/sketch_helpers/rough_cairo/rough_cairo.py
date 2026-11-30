"""Headless Python Cairo rough-style sketchy lines & diagonal hachure helper (MIT)."""
from __future__ import annotations
import math
import random


def rough_line(ctx, x1: float, y1: float, x2: float, y2: float, roughness: float = 1.4, seed: int = 7) -> None:
    rng = random.Random(seed)
    length = math.hypot(x2 - x1, y2 - y1)
    jitter = min(roughness * 1.6, max(0.4, length * 0.015))
    for _ in range(2):
        mx = (x1 + x2) * 0.5 + rng.uniform(-jitter, jitter)
        my = (y1 + y2) * 0.5 + rng.uniform(-jitter, jitter)
        ctx.move_to(x1 + rng.uniform(-jitter * 0.6, jitter * 0.6), y1 + rng.uniform(-jitter * 0.6, jitter * 0.6))
        ctx.curve_to(mx, my, mx + rng.uniform(-jitter, jitter), my + rng.uniform(-jitter, jitter),
                     x2 + rng.uniform(-jitter * 0.6, jitter * 0.6), y2 + rng.uniform(-jitter * 0.6, jitter * 0.6))
        ctx.stroke()


def rough_hachure_rect(
    ctx, x: float, y: float, w: float, h: float,
    fill_rgba=(0.94, 0.85, 0.62, 0.55),
    stroke_rgba=(0.18, 0.16, 0.14, 0.9),
    gap: float = 8.0,
    angle_deg: float = -41.0,
    roughness: float = 1.2,
    seed: int = 42,
) -> None:
    """Draw a hand-sketched rectangle with diagonal hachure fill on a PyCairo Context."""
    ctx.save()
    ctx.rectangle(x, y, w, h)
    ctx.clip()
    ctx.set_source_rgba(*fill_rgba)
    ctx.set_line_width(1.6)
    rad = math.radians(angle_deg)
    dx, dy = math.cos(rad), math.sin(rad)
    diag = math.hypot(w, h)
    cx, cy = x + w * 0.5, y + h * 0.5
    nx, ny = -dy, dx
    n_lines = int(diag / max(gap, 2.0)) + 2
    for i in range(-n_lines, n_lines + 1):
        ox, oy = cx + nx * (i * gap), cy + ny * (i * gap)
        rough_line(ctx, ox - dx * diag, oy - dy * diag, ox + dx * diag, oy + dy * diag, roughness=roughness * 0.7, seed=seed + i)
    ctx.restore()

    ctx.save()
    ctx.set_source_rgba(*stroke_rgba)
    ctx.set_line_width(2.0)
    rough_line(ctx, x, y, x + w, y, roughness, seed + 101)
    rough_line(ctx, x + w, y, x + w, y + h, roughness, seed + 102)
    rough_line(ctx, x + w, y + h, x, y + h, roughness, seed + 103)
    rough_line(ctx, x, y + h, x, y, roughness, seed + 104)
    ctx.restore()
