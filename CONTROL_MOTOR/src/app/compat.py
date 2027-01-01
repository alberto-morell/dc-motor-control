#MOTOR/CONTROL_MOTOR/src/app/compat.py

"""
Compatibilidad de ganancias Kp, Ki, Kd para que los valores introducidos en la GUI
“se parezcan” a los de MATLAB cuando se usaba 0.18°/pulso (PPR_old≈2000) y Ts_old=0.20 s.

Se aplica SOLO si compat_enabled=True en la configuración compartida.
"""

from __future__ import annotations
from typing import Tuple, Any

try:
    from shared.src.config import get_config
except Exception:
    # fallback local si hiciera falta
    get_config = None  # type: ignore

def _cfg_get(key: str, default: Any) -> Any:
    if get_config is None:
        return default
    try:
        cfg = get_config()
        # soporta getters get_<key>() y snapshot dict
        getter = getattr(cfg, f"get_{key}", None)
        if callable(getter):
            return getter()
        snap = getattr(cfg, "snapshot", None)
        if callable(snap):
            d = snap()
            return d.get(key, default)
    except Exception:
        pass
    return default

def _compat_enabled() -> bool:
    return bool(_cfg_get("compat_enabled", False))

def _alpha_ppr() -> float:
    """
    α = PPR_old / PPR_new   (asumiendo antiguo 0.18°/pulso => π/1000 rad/pulso => PPR_old=2000)
    """
    ppr_old = float(_cfg_get("compat_ppr_old", 2000))
    ppr_new = float(_cfg_get("ppr", 510))
    if ppr_old <= 0: ppr_old = 2000.0
    if ppr_new <= 0: ppr_new = 510.0
    return ppr_old / ppr_new

def map_gui_to_internal(kp_gui: float, ki_gui: float, kd_gui: float, Ts_new: float) -> Tuple[float, float, float]:
    """
    Aplica el mapeo:
      Kp_int =  Kp_gui / α
      Ki_int = (Ki_gui / α) * (Ts_old / Ts_new)
      Kd_int = (Kd_gui / α) * (Ts_new / Ts_old)
    Si compat está desactivado, devuelve (kp_gui, ki_gui, kd_gui) tal cual.
    """
    if not _compat_enabled():
        return float(kp_gui), float(ki_gui), float(kd_gui)

    alpha  = float(_alpha_ppr())                # ≈ 2000/510
    Ts_old = float(_cfg_get("compat_ts_old", 0.20))
    Ts_new = max(1e-6, float(Ts_new))
    Ts_old = max(1e-6, Ts_old)

    kp_i = float(kp_gui) / alpha
    ki_i = (float(ki_gui) / alpha) * (Ts_old / Ts_new)
    kd_i = (float(kd_gui) / alpha) * (Ts_new / Ts_old)
    return kp_i, ki_i, kd_i
