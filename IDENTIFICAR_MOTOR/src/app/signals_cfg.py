# IDENTIFICAR_MOTOR/src/app/signals_cfg.py
from math import pi, sin
from typing import Dict, List, Tuple, Any

def _src_for_signals(gui: Any):
    """
    Devuelve el objeto que contiene los widgets de señal.
    Preferimos gui.signals_panel si existe; si no, usamos gui (compatibilidad).
    """
    sp = getattr(gui, "signals_panel", None)
    return sp if sp is not None else gui

def read_signal_config(gui) -> Dict:
    """
    Lee la señal desde la GUI y devuelve:
    {
      'kind': 'senoidal'|'rampa'|'escalon',
      'duration': float,
      'params': dict(...)
    }
    """
    s = _src_for_signals(gui)

    # Tipo de señal
    if hasattr(s, "get_signal_type"):
        kind = s.get_signal_type()
    elif hasattr(gui, "get_signal_type"):
        kind = gui.get_signal_type()
    else:
        kind = "escalon"  # fallback seguro

    if kind == "senoidal":
        A = float(getattr(s, "sine_amp").value())    if hasattr(s, "sine_amp")  else 0.0
        f = float(getattr(s, "sine_freq").value())   if hasattr(s, "sine_freq") else 0.0
        dur = float(getattr(s, "sine_dur").value())  if hasattr(s, "sine_dur")  else 0.0
        return dict(kind=kind, duration=dur, params=dict(A=A, f=f))

    if kind == "rampa":
        dur = float(getattr(s, "ramp_dur").value()) if hasattr(s, "ramp_dur") else 0.0
        return dict(kind=kind, duration=dur, params=dict(slope=1.0))

    # Escalón
    steps: List[Tuple[float, float]] = []
    step_amp = getattr(s, "step_amp", None)
    step_dur = getattr(s, "step_dur", None)
    if step_amp is not None and step_dur is not None:
        for amp, dur in zip(step_amp, step_dur):
            a = float(amp.value())
            d = float(dur.value())
            if d > 0.0:
                steps.append((a, d))
    T = sum(d for _, d in steps) if steps else 0.0
    return dict(kind="escalon", duration=T, params=dict(steps=steps))

def ref_at(t: float, cfg: Dict) -> float:
    """Amplitud GUI evaluada en el tiempo t."""
    kind = cfg["kind"]; p = cfg["params"]
    if kind == "senoidal":
        return p["A"] * sin(2.0 * pi * p["f"] * t)
    if kind == "rampa":
        return p["slope"] * t
    # Escalón
    acc = 0.0
    for a, d in p["steps"]:
        if t < acc + d:
            return a
        acc += d
    return p["steps"][-1][0] if p["steps"] else 0.0
