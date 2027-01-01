# CONTROL_MOTOR/src/control/pid_controller.py
class PID:
    """PID con anti-windup sencillo y Ki desactivable (Ki=0 => no integra)."""
    def __init__(self, kp=1.2, ki=0.015, kd=0.0, u_min=-127.0, u_max=127.0):
        self.kp = float(kp); self.ki = float(ki); self.kd = float(kd)
        self.u_min = float(u_min); self.u_max = float(u_max)
        self.reset()

    def reset(self):
        self._e_prev = 0.0
        self._int = 0.0
        self._first = True

    def step(self, ref: float, meas: float, dt: float) -> float:
        e = float(ref) - float(meas)
        de = 0.0 if self._first else (e - self._e_prev) / max(dt, 1e-6)
        self._first = False

        # Integral sólo si Ki>0
        int_next = self._int + e * dt if self.ki > 0.0 else self._int

        # Intento de control
        u_unsat = self.kp * e + self.ki * int_next + self.kd * de

        # Saturación
        u = max(self.u_min, min(self.u_max, u_unsat))

        # Anti-windup: confirma integral sólo si procede y Ki>0
        if self.ki > 0.0:
            will_saturate = (u_unsat != u)
            if (not will_saturate) or (will_saturate and
               ((u == self.u_max and e < 0) or (u == self.u_min and e > 0))):
                self._int = int_next

        self._e_prev = e
        return u
