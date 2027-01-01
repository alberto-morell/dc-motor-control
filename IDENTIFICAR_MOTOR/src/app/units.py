# IDENTIFICAR_MOTOR/src/app/units.py

from math import pi
def counts_to_rad(dp: int, ppr_effective: float) -> float:
    return (2.0 * pi / float(ppr_effective)) * float(dp)
