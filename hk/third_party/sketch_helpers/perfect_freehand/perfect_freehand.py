"""Headless Python port of steveruizok/perfect-freehand (MIT) for Python Cairo."""
from __future__ import annotations
import math
from typing import Sequence

Point = tuple[float, float]


def _dist(a: Point, b: Point) -> float:
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _lerp(a: Point, b: Point, t: float) -> Point:
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def _unit_vec(a: Point, b: Point) -> Point:
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy) or 1e-6
    return (dx / d, dy / d)


def _perp(v: Point) -> Point:
    return (-v[1], v[0])


def get_stroke_outline(
    points: Sequence[Point],
    size: float = 10.0,
    thinning: float = 0.55,
    smoothing: float = 0.5,
    streamline: float = 0.45,
    taper_start: float = 28.0,
    taper_end: float = 36.0,
) -> list[Point]:
    """Return closed polygon outline points for a tapered ink/marker stroke."""
    if len(points) < 2:
        return list(points)

    # 1. Streamline (exponential moving average)
    t = 0.15 + (1.0 - streamline) * 0.85
    pts: list[Point] = [tuple(points[0])]
    for p in points[1:]:
        pts.append(_lerp(pts[-1], tuple(p), t))
    if _dist(pts[-1], tuple(points[-1])) > 1e-3:
        pts.append(tuple(points[-1]))

    # 2. Cumulative lengths & simulated pressure from velocity
    cum_len = [0.0]
    pressures = [0.25]
    for i in range(1, len(pts)):
        d = _dist(pts[i - 1], pts[i])
        cum_len.append(cum_len[-1] + d)
        sp = min(1.0, d / max(size, 1.0))
        rp = min(1.0, 1.0 - sp)
        pressures.append(pressures[-1] + (rp - pressures[-1]) * min(1.0, sp * 0.275 + 0.15))
    total_len = cum_len[-1] or 1.0

    # 3. Left & right offset rails with start/end taper
    left_pts: list[Point] = []
    right_pts: list[Point] = []
    for i, p in enumerate(pts):
        if i == 0:
            v = _unit_vec(pts[0], pts[1])
        elif i == len(pts) - 1:
            v = _unit_vec(pts[-2], pts[-1])
        else:
            v1 = _unit_vec(pts[i - 1], p)
            v2 = _unit_vec(p, pts[i + 1])
            v = _unit_vec((0.0, 0.0), (v1[0] + v2[0], v1[1] + v2[1]))

        pr = pressures[i]
        radius = size * (0.5 - thinning * (0.5 - pr))
        ts = min(1.0, cum_len[i] / taper_start) if taper_start > 0 else 1.0
        te = min(1.0, (total_len - cum_len[i]) / taper_end) if taper_end > 0 else 1.0
        r = max(0.35, radius * min(ts, te))

        n = _perp(v)
        left_pts.append((p[0] + n[0] * r, p[1] + n[1] * r))
        right_pts.append((p[0] - n[0] * r, p[1] - n[1] * r))

    # 4. Rounded end cap
    end_cap: list[Point] = []
    last_p = pts[-1]
    end_dir = _unit_vec(pts[-2], pts[-1])
    end_r = max(0.5, _dist(left_pts[-1], right_pts[-1]) * 0.5)
    base_ang = math.atan2(end_dir[1], end_dir[0])
    for step in range(1, 6):
        ang = base_ang + math.pi * 0.5 - (math.pi * step / 6.0)
        end_cap.append((last_p[0] + math.cos(ang) * end_r, last_p[1] + math.sin(ang) * end_r))

    return left_pts + end_cap + list(reversed(right_pts))


def draw_freehand_stroke(ctx, points: Sequence[Point], rgba=(0.82, 0.24, 0.16, 1.0), **kwargs) -> None:
    """Fill a tapered freehand stroke outline on a PyCairo Context."""
    outline = get_stroke_outline(points, **kwargs)
    if len(outline) < 3:
        return
    ctx.save()
    ctx.set_source_rgba(*rgba)
    ctx.move_to(*outline[0])
    for i in range(1, len(outline)):
        p0 = outline[i - 1]
        p1 = outline[i]
        mid = ((p0[0] + p1[0]) * 0.5, (p0[1] + p1[1]) * 0.5)
        ctx.curve_to(p0[0], p0[1], p0[0], p0[1], mid[0], mid[1])
    ctx.close_path()
    ctx.fill()
    ctx.restore()
