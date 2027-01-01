# app/units.py — utilidades físicas y PPR dinámico (implementación final)
from math import pi
from typing import Union

Number = Union[int, float]

def counts_to_rad(dp: Number, ppr_effective: Number) -> float:
    """Conversión incremental: dθ = 2π * dp / PPR."""
    return (2.0 * pi * float(dp)) / max(1.0, float(ppr_effective))

def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t

def ppr_for_kp_position(kp: float) -> float:
    """
    Curva PPR en modo POSICIÓN (tal y como la tienes en tu main.py):
      Kp ∈ [0, 0.5]   -> 1550
      Kp ∈ (0.5, 2)   -> interpola 1550 -> 875
      Kp = 2          -> 875
      Kp ∈ (2, 20)    -> interpola 875  -> 1200
      Kp ≥ 20         -> 1200
    """
    if kp <= 0.5:
        return 1550.0
    if kp < 2.0:
        t = (kp - 0.5) / (2.0 - 0.5)
        return lerp(1550.0, 875.0, t)
    if kp == 2.0:
        return 875.0
    if kp < 20.0:
        t = (kp - 2.0) / (20.0 - 2.0)
        return lerp(875.0, 1200.0, t)
    return 1200.0
