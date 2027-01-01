# CONTROL_MOTOR/src/app/controller/filters.py
from __future__ import annotations
from collections import deque
from typing import Deque, Optional

def clamp(x, lo, hi):
    return lo if x < lo else hi if x > hi else x

class OmegaFilter:
    """
    Filtro de velocidad: Hampel (detector de outliers) + EMA suave.
    Si enabled == False, update(x) devuelve x tal cual (sin filtrar).
    """
    def __init__(self, enabled: bool = True, win: int = 7, k: float = 3.0, alpha: float = 0.2):
        self.enabled = bool(enabled)
        self.win = max(3, int(win) | 1)  # ventana impar mínima 3
        self.k = float(k)
        self.alpha = float(alpha)
        self._buf: Deque[float] = deque(maxlen=self.win)
        self._ema: Optional[float] = None

    def reset(self):
        self._buf.clear()
        self._ema = None

    def _median_abs_dev(self, xs):
        n = len(xs)
        if n == 0:
            return 0.0, 0.0
        s = sorted(xs)
        med = s[n // 2]
        devs = [abs(x - med) for x in xs]
        devs.sort()
        mad = devs[n // 2]
        return med, mad

    def update(self, x: float) -> float:
        x = float(x)
        if not self.enabled:
            # SIN FILTRO: pasa crudo
            self._ema = x
            if len(self._buf) < self._buf.maxlen:
                self._buf.append(x)
            else:
                # mantener buffer “vivo” por si se activa luego
                self._buf.append(x)
            return x

        # --- Hampel: clamp de outliers respecto al mediano ---
        self._buf.append(x)
        med, mad = self._median_abs_dev(self._buf)
        thr = self.k * (1.4826 * mad if mad > 0 else 0.0)
        if thr > 0.0:
            if x > med + thr: x = med + thr
            elif x < med - thr: x = med - thr

        # --- EMA ---
        if self._ema is None:
            self._ema = x
        else:
            self._ema = (1.0 - self.alpha) * self._ema + self.alpha * x
        return self._ema
