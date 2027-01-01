# IDENTIFICAR_MOTOR/src/app/constants.py

from pathlib import Path

from shared.src.config import DEFAULT_SERIAL_PORT

BAUD          = 250000
PWM_MAX       = 120
DEFAULT_PORT  = DEFAULT_SERIAL_PORT
PPR_EFFECTIVE = 510.0
CSV_OUT_PATH  = "salida_identificacion.csv"

CAL_ANCHORS = [
    (15.0,  6.6),
    (25.0, 18.0),
    (35.0, 30.5),
]

# LUTs iniciales ω(rad/s) -> PWM (valor por defecto; los ajustaremos después)
# Puedes afinarlas luego; de momento son razonables y saturan bien.
LUT_OMEGA2PWM_POS = [
    (0.0,   0),
    (10.0,  11),
    (20.0, 19),
    (30.0, 26),
    (40.0, 33),
]

LUT_OMEGA2PWM_NEG = [(-w, -pwm) for (w, pwm) in LUT_OMEGA2PWM_POS]


# ===== Conversiones "puente" para telemetría ligera =====
from math import pi
TWO_PI = 2.0 * pi

def dtheta_from_dp(dp: int, ppr: float = PPR_EFFECTIVE) -> float:
    """Δθ [rad] a partir de cuentas del encoder (dp)."""
    return (TWO_PI / float(ppr)) * float(dp)

def omega_from_dp_dt(dp: int, dt_ms: float, ppr: float = PPR_EFFECTIVE) -> float:
    """ω [rad/s] a partir de dp y dt en milisegundos."""
    if dt_ms <= 0:
        return 0.0
    return (TWO_PI / float(ppr)) * (float(dp) / (dt_ms * 1e-3))
