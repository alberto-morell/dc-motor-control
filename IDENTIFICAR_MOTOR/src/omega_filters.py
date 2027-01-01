#  IDENTIFICAR_MOTOR/src/omega_filters.py

"""omega_filters.py — Filtros de ruido para ω (rad/s) a partir de DP;DT

Uso rápido (online, dentro de tu controller):
--------------------------------------------
from omega_filters import OmegaFilter

filt = OmegaFilter(ppr=510.0, window_n=5, tau_ema=0.20, hampel_win=9, hampel_k=3.5)
# en cada tick, con dp (int) y dt_ms (float):
out = filt.update(dp, dt_ms)
omega_raw   = out["omega_raw"]     # ω = 2π/PPR * (dp/dt) (ventana N → robusto)
omega_rob   = out["omega_robust"]  # tras Hampel (outliers recortados)
omega_ema   = out["omega_ema"]     # tras EMA (suavizado para visualizar)
theta_accum = out["theta"]         # θ acumulada (rad), usando dp crudo

Uso rápido (offline, para un CSV ya guardado):
---------------------------------------------
from omega_filters import filtered_series_from_dpdt
omega_raw, omega_rob, omega_ema, theta = filtered_series_from_dpdt(
    dp_list, dt_ms_list, ppr=510.0, window_n=5, tau_ema=0.20, hampel_win=9, hampel_k=3.5
)

Principios:
- θ se integra SIEMPRE con dp crudo → no se sesga la posición.
- ω_raw se estima con una ventana (Σdp / Σdt) para reducir dientes.
- Hampel detecta y recorta outliers (espigas) locales.
- EMA produce una señal agradable para GUI e informes, sin retardo excesivo.
"""

from collections import deque
from math import pi
from typing import Deque, Dict, Iterable, List, Tuple

TWO_PI = 2.0 * pi

def dtheta_from_dp(dp: int, ppr: float) -> float:
    return (TWO_PI / float(ppr)) * float(dp)

def omega_from_dp_dt(dp_sum: float, dt_ms_sum: float, ppr: float) -> float:
    if dt_ms_sum <= 0:
        return 0.0
    return (TWO_PI / float(ppr)) * (float(dp_sum) / (dt_ms_sum * 1e-3))

class OmegaFilter:
    """Filtro online para ω con:
    - Diferenciación en ventana (N): ω = 2π/PPR * (Σdp / Σdt)
    - Hampel local para outliers
    - EMA para visualización
    Integra además θ a partir de dp (sin filtrar).
    """
    def __init__(self, ppr: float = 510.0, window_n: int = 5,
                 tau_ema: float = 0.20, hampel_win: int = 9, hampel_k: float = 3.5):
        assert window_n >= 1, "window_n debe ser >= 1"
        assert hampel_win >= 1 and hampel_win % 2 == 1, "hampel_win impar >=1"
        self.ppr = float(ppr)
        self.N = int(window_n)
        self.tau = float(tau_ema)
        self.hw = int(hampel_win)
        self.hk = float(hampel_k)

        self.buf_dp: Deque[int] = deque(maxlen=self.N)
        self.buf_dt: Deque[float] = deque(maxlen=self.N)
        self.buf_omega: Deque[float] = deque(maxlen=self.hw)

        self.theta = 0.0
        self.omega_ema = 0.0
        self.prev_alpha = None  # cachea alpha para dt constante (opcional)
        self.prev_dt = None

    def _alpha(self, dt_s: float) -> float:
        # EMA: alpha = dt / (tau + dt)
        if dt_s <= 0:
            return 1.0
        if self.prev_dt is not None and abs(dt_s - self.prev_dt) < 1e-9 and self.prev_alpha is not None:
            return self.prev_alpha
        a = dt_s / (self.tau + dt_s) if self.tau > 0 else 1.0
        self.prev_dt = dt_s
        self.prev_alpha = a
        return a

    @staticmethod
    def _median(vals):
        arr = list(vals)
        if not arr:
            return 0.0
        arr_sorted = sorted(arr)
        m = len(arr_sorted) // 2
        if len(arr_sorted) % 2:
            return arr_sorted[m]
        return 0.5 * (arr_sorted[m-1] + arr_sorted[m])

    def _hampel(self, x: float) -> float:
        """Devuelve x recortado si es outlier negativo fuerte (bache).
        (Usamos MAD robusto sobre ventana buf_omega)."""
        self.buf_omega.append(x)
        if len(self.buf_omega) < 3:
            return x
        med = self._median(self.buf_omega)
        mad = self._median(abs(v - med) for v in self.buf_omega) + 1e-12
        # Solo recortamos baches negativos (spikes hacia abajo); si quieres bidireccional, usa abs.
        thr_neg = med - self.hk * mad
        if x < thr_neg:
            return med
        return x

    def update(self, dp: int, dt_ms: float) -> Dict[str, float]:
        # θ con dp crudo
        self.theta += dtheta_from_dp(dp, self.ppr)

        # ω por ventana (robusta al ruido instantáneo)
        self.buf_dp.append(int(dp))
        self.buf_dt.append(float(dt_ms if dt_ms > 0 else 0.0))
        sum_dp = sum(self.buf_dp)
        sum_dt = sum(self.buf_dt)
        omega_raw = omega_from_dp_dt(sum_dp, sum_dt, self.ppr) if sum_dt > 0 else 0.0

        # Hampel (recorta espigas negativas)
        omega_rob = self._hampel(omega_raw)

        # EMA (suavizado visual)
        dt_s = (dt_ms * 1e-3) if dt_ms > 0 else 0.0
        a = self._alpha(dt_s)
        self.omega_ema = self.omega_ema + a * (omega_rob - self.omega_ema) if len(self.buf_omega) > 1 else omega_rob

        return {
            "omega_raw": omega_raw,
            "omega_robust": omega_rob,
            "omega_ema": self.omega_ema,
            "theta": self.theta,
        }

# ===== Offline helpers =====
def filtered_series_from_dpdt(dp_list, dt_ms_list,
                              ppr: float = 510.0, window_n: int = 5,
                              tau_ema: float = 0.20, hampel_win: int = 9, hampel_k: float = 3.5):
    """Devuelve (omega_raw[], omega_robust[], omega_ema[], theta[])."""
    filt = OmegaFilter(ppr=ppr, window_n=window_n, tau_ema=tau_ema,
                       hampel_win=hampel_win, hampel_k=hampel_k)
    w_raw = []
    w_rob = []
    w_ema = []
    th    = []
    for dp, dt in zip(dp_list, dt_ms_list):
        out = filt.update(int(dp), float(dt))
        w_raw.append(out["omega_raw"])
        w_rob.append(out["omega_robust"])
        w_ema.append(out["omega_ema"])
        th.append(out["theta"])
    return w_raw, w_rob, w_ema, th

def filter_existing_w_series(t, w,
                             tau_ema: float = 0.20, hampel_win: int = 9, hampel_k: float = 3.5):
    """Aplica Hampel+EMA a una serie de ω ya calculada.
    Devuelve (omega_robust[], omega_ema[]).
    """
    from collections import deque
    t_list = list(t)
    w_list = list(w)
    buf = deque(maxlen=hampel_win)
    def median(vals):
        arr = sorted(vals)
        m = len(arr) // 2
        return arr[m] if len(arr) % 2 else 0.5 * (arr[m-1] + arr[m])
    w_rob = []
    w_ema = []
    last_ema = 0.0
    for i, (ti, wi) in enumerate(zip(t_list, w_list)):
        buf.append(wi)
        if len(buf) >= 3:
            med = median(buf)
            mad = median([abs(v - med) for v in buf]) + 1e-12
            thr_neg = med - hampel_k * mad
            wcl = med if wi < thr_neg else wi
        else:
            wcl = wi
        w_rob.append(wcl)
        if i == 0:
            last_ema = wcl
        dt_s = (t_list[i] - t_list[i-1]) if i > 0 else 0.0
        a = dt_s / (tau_ema + dt_s) if tau_ema > 0 and dt_s > 0 else 1.0
        last_ema = last_ema + a * (wcl - last_ema)
        w_ema.append(last_ema)
    return w_rob, w_ema
