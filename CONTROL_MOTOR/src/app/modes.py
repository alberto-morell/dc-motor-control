# CONTROL_MOTOR/src/app/modes.py
from enum import Enum

class ControlMode(str, Enum):
    VELOCIDAD   = "velocidad"
    POSICION    = "posicion"
    PWM_DIRECTO = "pwm_directo"  # mando directo: CMD = PWM con clamp

    @classmethod
    def from_str(cls, s: str) -> "ControlMode":
        """Convierte cualquier string a un modo válido; por defecto VELOCIDAD."""
        if not isinstance(s, str):
            return cls.VELOCIDAD
        s = s.strip().lower()
        if s in ("vel", "velocidad"):   return cls.VELOCIDAD
        if s in ("pos", "posicion"):    return cls.POSICION
        if s in ("pwm", "pwm_directo"): return cls.PWM_DIRECTO
        return cls.VELOCIDAD
