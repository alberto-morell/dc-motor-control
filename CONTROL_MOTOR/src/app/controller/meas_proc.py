# CONTROL_MOTOR/src/app/controller/meas_proc.py
from __future__ import annotations
from typing import Optional

try:
    from CONTROL_MOTOR.src.app.units import counts_to_rad
except Exception:
    from ..units import counts_to_rad

from .filters import OmegaFilter

class MeasState:
    """
    Estado de medidas (θ, ω) + filtro de ω.
    PPR FIJO (set_ppr_effective) y ω desde dp/dt_ms.
    """
    def __init__(self, ppr_effective: float = 510.0, filter_enabled: bool = True):
        self._theta: float = 0.0
        self._omega: float = 0.0
        self._ppr: float = float(ppr_effective)
        self._filt = OmegaFilter(enabled=bool(filter_enabled), win=7, k=3.0, alpha=0.2)

    def set_filter_enabled(self, enabled: bool):
        self._filt.enabled = bool(enabled)

    def set_ppr_effective(self, ppr: float):
        self._ppr = float(ppr)

    def reset(self):
        self._theta = 0.0
        self._omega = 0.0
        self._filt.reset()

    def update_from_dp(self, dp: int, dt_ms: float):
        dtheta = counts_to_rad(int(dp), int(max(1.0, self._ppr)))
        self._theta += dtheta
        if dt_ms and dt_ms > 0.0:
            omega_raw = dtheta / (dt_ms * 1e-3)
            self._omega = omega_raw if not self._filt.enabled else self._filt.update(omega_raw)

    def update_from_omega(self, omega_raw: float):
        self._omega = float(omega_raw) if not self._filt.enabled else self._filt.update(float(omega_raw))

    @property
    def theta(self) -> float:
        return self._theta

    @property
    def omega(self) -> float:
        return self._omega
