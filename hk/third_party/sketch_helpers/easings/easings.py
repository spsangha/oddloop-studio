"""Pure-Python Robert Penner easing functions (PyTweening / BSD-3-Clause)."""
from __future__ import annotations
import math


def _clamp(t: float) -> float:
    return 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)


def linear(t: float) -> float:
    return _clamp(t)


def ease_in_quad(t: float) -> float:
    t = _clamp(t)
    return t * t


def ease_out_quad(t: float) -> float:
    t = _clamp(t)
    return -t * (t - 2.0)


def ease_in_out_quad(t: float) -> float:
    t = _clamp(t) * 2.0
    if t < 1.0:
        return 0.5 * t * t
    t -= 1.0
    return -0.5 * (t * (t - 2.0) - 1.0)


def ease_out_cubic(t: float) -> float:
    t = _clamp(t) - 1.0
    return t * t * t + 1.0


def ease_in_out_cubic(t: float) -> float:
    t = _clamp(t) * 2.0
    if t < 1.0:
        return 0.5 * t * t * t
    t -= 2.0
    return 0.5 * (t * t * t + 2.0)


def ease_out_back(t: float, s: float = 1.70158) -> float:
    t = _clamp(t) - 1.0
    return t * t * ((s + 1.0) * t + s) + 1.0


def ease_out_elastic(t: float) -> float:
    t = _clamp(t)
    if t in (0.0, 1.0):
        return t
    return math.pow(2.0, -10.0 * t) * math.sin((t - 0.075) * (2.0 * math.pi) / 0.3) + 1.0
