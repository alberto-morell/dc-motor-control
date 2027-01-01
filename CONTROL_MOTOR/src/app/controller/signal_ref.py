# MOTOR/CONTROL_MOTOR/src/app/controller/signal_ref.py

from math import sin, pi
from typing import Any, Dict

# Compatibilidad con tu SignalConfig y con dict estilo {"kind":...,"duration":...,"params":{...}}
try:
    from CONTROL_MOTOR.src.app.signals_cfg import SignalConfig
except Exception:
    from ..signals_cfg import SignalConfig

def ref_at(sig_cfg: SignalConfig | Dict[str, Any], t: float) -> float:
    if isinstance(sig_cfg, dict):
        kind = str(sig_cfg.get("kind", "escalon")).lower()
        p = sig_cfg.get("params", {})
        if kind in ("seno", "senoidal"):
            A = float(p.get("A", p.get("amp", 1.0)))
            f = float(p.get("f", p.get("freq", 0.2)))
            return A * sin(2.0 * pi * f * t)
        if kind == "rampa":
            slope = float(p.get("slope", 1.0))
            return slope * t
        if kind == "escalon":
            steps = list(p.get("steps", []))
            acc = 0.0
            for a, d in steps:
                if t < acc + d:
                    return float(a)
                acc += d
            return float(steps[-1][0]) if steps else 0.0
        return 0.0
    # SignalConfig clásico
    try:
        return float(sig_cfg.ref_at(t))  # type: ignore[attr-defined]
    except Exception:
        return 0.0

def total_duration(sig_cfg: SignalConfig | Dict[str, Any], default: float = 20.0) -> float:
    if isinstance(sig_cfg, dict):
        try:
            return float(sig_cfg.get("duration", default))
        except Exception:
            return default
    try:
        return float(getattr(sig_cfg, "duration", default))
    except Exception:
        return default
