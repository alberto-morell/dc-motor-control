#IDENTIFICAR_MOTOR/src/app/calib.py

from typing import List, Tuple

def clamp(x, lo, hi):
    return lo if x < lo else hi if x > hi else x

def _interp(x, x0, y0, x1, y1):
    return y0 + (y1 - y0) * ((x - x0) / (x1 - x0))

def calibrate_cmd(u_gui: float, anchors: List[Tuple[float, float]]) -> float:
    anchors = sorted(anchors, key=lambda p: p[0])
    if len(anchors) < 2:
        return u_gui
    if u_gui <= anchors[0][0]:
        (x0,y0),(x1,y1)=anchors[0],anchors[1]; return _interp(u_gui,x0,y0,x1,y1)
    if u_gui >= anchors[-1][0]:
        (x0,y0),(x1,y1)=anchors[-2],anchors[-1]; return _interp(u_gui,x0,y0,x1,y1)
    for (x0,y0),(x1,y1) in zip(anchors[:-1], anchors[1:]):
        if x0 <= u_gui <= x1: return _interp(u_gui,x0,y0,x1,y1)
    return u_gui

def pwm_for_target_omega(omega_target: float, lut_pos: list[tuple[float,int]], lut_neg: list[tuple[float,int]]) -> int:
    """
    Devuelve el PWM (entero) que produce, en lazo abierto, una velocidad cercana a omega_target.
    Interpolación lineal por tramos sobre LUT monótona; maneja signo separando POS/NEG.
    """
    if omega_target == 0.0:
        return 0

    lut = lut_pos if omega_target > 0 else lut_neg
    w = abs(omega_target)

    # Ordenamos por la componente ω
    lut = sorted(lut, key=lambda p: p[0])
    # Bordes
    if w <= lut[0][0]:
        (x0,y0),(x1,y1) = lut[0], lut[1]
        val = _interp(w, x0, y0, x1, y1)
        return int(round(val))
    if w >= lut[-1][0]:
        (x0,y0),(x1,y1) = lut[-2], lut[-1]
        val = _interp(w, x0, y0, x1, y1)
        return int(round(val))

    # Interior
    for (x0,y0),(x1,y1) in zip(lut[:-1], lut[1:]):
        if x0 <= w <= x1:
            val = _interp(w, x0, y0, x1, y1)
            return int(round(val))

    return 0
