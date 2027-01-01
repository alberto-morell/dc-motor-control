# CONTROL_MOTOR/src/app/controller/runtime.py

from __future__ import annotations
import time
from typing import Optional, Dict, Any, List
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QMessageBox

from shared.src.config import DEFAULT_SERIAL_PORT

# ---------- Imports tolerantes ----------
try:
    from CONTROL_MOTOR.src.hw.serial_comm import MotorSerial
except Exception:
    from ...hw.serial_comm import MotorSerial

try:
    from CONTROL_MOTOR.src.control.pid_controller import PID as PID_CLASS
except Exception:
    from ...control.pid_controller import PID as PID_CLASS

try:
    from CONTROL_MOTOR.src.app.modes import ControlMode
except Exception:
    from ..modes import ControlMode

try:
    from CONTROL_MOTOR.src.app.signals_cfg import SignalConfig, ref_at as ref_at_any
except Exception:
    from ..signals_cfg import SignalConfig, ref_at as ref_at_any

try:
    from CONTROL_MOTOR.src.app.units import counts_to_rad
except Exception:
    from ..units import counts_to_rad

# (Opcional) puente de gráficos: usa tus funciones plot_velocity/plot_position
try:
    from CONTROL_MOTOR.src.app.controller.plotting_bridge import plot_on_stop
except Exception:
    try:
        from .plotting_bridge import plot_on_stop
    except Exception:
        plot_on_stop = None  # no plotting if not available

# ---- Scilab bridge (opcional / tolerante) ----
_sc_export      = None
_sc_write       = None
_sc_launch      = None
_SC_CSV_PATH    = None
_SC_SCE_PATH    = None
_SC_XCOS_PATH   = None
_SC_LAUNCH_FLAG = False

try:
    # Variante "normal" cuando se usa el paquete CONTROL_MOTOR
    from CONTROL_MOTOR.src.scilab_bridge.bridge import (
        export_salida_csv as _sc_export,
        write_scilab_script as _sc_write,
        launch_scilab_with_sce as _sc_launch,
        CSV_PATH as _SC_CSV_PATH,
        SCE_PATH as _SC_SCE_PATH,
        XCOS_PATH as _SC_XCOS_PATH,
        LAUNCH_SCILAB as _SC_LAUNCH_FLAG,
    )
except Exception:
    try:
        # Variante relativa (por si se ejecuta como script dentro del paquete)
        from ...scilab_bridge.bridge import (
            export_salida_csv as _sc_export,
            write_scilab_script as _sc_write,
            launch_scilab_with_sce as _sc_launch,
            CSV_PATH as _SC_CSV_PATH,
            SCE_PATH as _SC_SCE_PATH,
            XCOS_PATH as _SC_XCOS_PATH,
            LAUNCH_SCILAB as _SC_LAUNCH_FLAG,
        )
    except Exception:
        # Sin puente Scilab disponible
        _sc_export = _sc_write = _sc_launch = None
        _SC_CSV_PATH = _SC_SCE_PATH = _SC_XCOS_PATH = None
        _SC_LAUNCH_FLAG = False


def _cfg_pull(cfg, key: str, default=None):
    """Lee cfg.key, cfg.get_<key>() o cfg['key'] indistintamente."""
    try:
        return cfg.get(key, default)  # type: ignore[attr-defined]
    except Exception:
        pass
    try:
        val = getattr(cfg, key)
        if not callable(val):
            return val
    except Exception:
        pass
    try:
        getter = getattr(cfg, f"get_{key}")
        if callable(getter):
            return getter()
    except Exception:
        pass
    return default

# ---- Puerto Arduino con alias explícitos ----
def _pull_port(cfg, default: str = DEFAULT_SERIAL_PORT) -> str:
    """
    Orden de prioridad de obtención del puerto serie Arduino:
      1) Puerto guardado en el ConfigManager compartido (shared/src/config.py)
      2) Campos/atributos del cfg que se pasa al controlador
      3) Valor por defecto (DEFAULT_SERIAL_PORT)
    """
    # 1) Intentar SIEMPRE leer del ConfigManager global
    try:
        from shared.src.config import get_config as _get_cfg   # mismo que usa AdvancedConfigDialog
        cm = _get_cfg()
        p = cm.get_arduino_port()
        if isinstance(p, str) and p:
            return p
    except Exception:
        pass

    # 2) Si por lo que sea no funciona lo anterior, usamos el cfg que nos pasen
    if cfg is not None:
        for name in ("get_arduino_port", "arduino_port", "get_port"):
            try:
                attr = getattr(cfg, name)
                if callable(attr):
                    p = attr()
                    if isinstance(p, str) and p:
                        return p
            except Exception:
                pass
            # también prueba como clave dict/atributo
            try:
                p = cfg.get("arduino_port")  # type: ignore[attr-defined]
                if isinstance(p, str) and p:
                    return p
            except Exception:
                pass
            try:
                p = getattr(cfg, "arduino_port")
                if isinstance(p, str) and p:
                    return p
            except Exception:
                pass

        # Fallback genérico: "port" en el cfg
        try:
            p = _cfg_pull(cfg, "port", None)
            if isinstance(p, str) and p:
                return p
        except Exception:
            pass

    # 3) Último recurso: valor por defecto
    return default


def _pull_ppr(cfg, default=510) -> int:
    try:
        return int(getattr(cfg, "get_ppr")())
    except Exception:
        pass
    v = _cfg_pull(cfg, "ppr", default)
    try:
        return int(v)
    except Exception:
        return int(default)


class Controller:
    """
    Runtime robusto:
      - Puerto: usa get_arduino_port()/arduino_port antes que 'port'.
      - BAUD por defecto 250000 (tu sketch).
      - pwm_max=200, deadband=20, JOG al arrancar (CMD:120 300 ms).
      - PPR (por defecto 510).
      - Filtro ω solo si toggle activo.
      - Soporta PID y Redes adelanto/atraso.
    """

    def __init__(self, cfg, gui=None):
        self.cfg = cfg
        self.gui = gui

        self.ser: Optional[MotorSerial] = None
        self.timer = QTimer()
        Ts = float(_cfg_pull(self.cfg, "Ts", 0.02))
        self.timer.setInterval(int(1000 * Ts))
        self.timer.timeout.connect(self._tick)

        self._t0 = 0.0
        self._last_tick = 0.0
        self._theta = 0.0
        self._omega = 0.0

        # Historicos para graficar / exportar
        self._t_hist: List[float] = []
        self._u_hist: List[int] = []
        self._w_hist: List[float] = []
        self._th_hist: List[float] = []
        self._ref_hist: List[float] = []

        # Señal
        self._sig_cfg: SignalConfig | Dict[str, Any] = SignalConfig(kind="escalon", amp=15.0, duration=20.0)
        self._Texp = 20.0

        self._mode = ControlMode.from_str(str(_cfg_pull(self.cfg, "mode", "velocidad")))
        self._ppr_effective = _pull_ppr(self.cfg, 510)

        self._pwm_max = int(_cfg_pull(self.cfg, "pwm_max", 200))
        self._deadband = int(_cfg_pull(self.cfg, "deadband", 20))

        self._filter_enabled = bool(_cfg_pull(self.cfg, "filter_enabled", True))
        self._ema_alpha = 0.25
        self._w_ema = 0.0
        self._ema_init = False

        # PID
        Ts_pid = Ts
        self._pid = PID_CLASS(kp=5.0, ki=0.5, kd=0.0, u_min=-self._pwm_max, u_max=self._pwm_max)
        for attr in ("set_Ts", "Ts"):
            try:
                if attr == "set_Ts":
                    getattr(self._pid, attr)(Ts_pid)  # type: ignore[misc]
                else:
                    setattr(self._pid, attr, Ts_pid)
            except Exception:
                pass

        # Redes (adelanto/atraso)
        self._use_networks = False
        self._net = {"Kc": 1.0, "p": 0.0, "z": 0.0}
        self._u_prev_net = 0.0
        self._e_prev_net = 0.0

        # Otros
        self._jog_on_start = bool(_cfg_pull(self.cfg, "jog_on_start", True))
        self._jog_value = int(_cfg_pull(self.cfg, "jog_value", 120))
        self._jog_time_s = float(_cfg_pull(self.cfg, "jog_time_s", 0.30))

    def reconfigure(self, new_cfg):
        self.cfg = new_cfg
        Ts = float(_cfg_pull(self.cfg, "Ts", 0.02))
        self.timer.setInterval(int(1000 * Ts))
        for attr in ("set_Ts", "Ts"):
            try:
                if attr == "set_Ts":
                    getattr(self._pid, attr)(Ts)  # type: ignore[misc]
                else:
                    setattr(self._pid, attr, Ts)
            except Exception:
                pass
        self._ppr_effective = _pull_ppr(self.cfg, self._ppr_effective)
        self._pwm_max = int(_cfg_pull(self.cfg, "pwm_max", self._pwm_max))
        self._deadband = int(_cfg_pull(self.cfg, "deadband", self._deadband))
        self._filter_enabled = bool(_cfg_pull(self.cfg, "filter_enabled", self._filter_enabled))
        self._jog_on_start = bool(_cfg_pull(self.cfg, "jog_on_start", self._jog_on_start))
        self._jog_value = int(_cfg_pull(self.cfg, "jog_value", self._jog_value))
        self._jog_time_s = float(_cfg_pull(self.cfg, "jog_time_s", self._jog_time_s))

    def set_gains(self, kp: float, ki: float, kd: float):
        if hasattr(self._pid, "kp"): self._pid.kp = float(kp)
        if hasattr(self._pid, "ki"): self._pid.ki = float(ki)
        if hasattr(self._pid, "kd"): self._pid.kd = float(kd)

    def set_signal_config(self, sig_cfg: Dict[str, Any] | SignalConfig):
        self._sig_cfg = sig_cfg
        try:
            if isinstance(sig_cfg, dict):
                self._Texp = float(sig_cfg.get("duration", self._Texp))
            else:
                self._Texp = float(getattr(sig_cfg, "duration", self._Texp))
        except Exception:
            pass

    def set_network_params(self, Kc: float, p: float, z: float):
        self._net = {"Kc": float(Kc), "p": float(p), "z": float(z)}

    def switch_to_networks(self):
        self._use_networks = True

    def _reset_networks_state(self):
        self._u_prev_net = 0.0
        self._e_prev_net = 0.0

    def _net_step(self, r: float, y: float) -> float:
        """
        u[k] = (1 - p*Ts)*u[k-1] + Kc*( e[k] - (1 - z*Ts)*e[k-1] )
        """
        try:
            Ts = float(_cfg_pull(self.cfg, "Ts", 0.02))
        except Exception:
            Ts = 0.02

        Kc = float(self._net.get("Kc", 1.0))
        p  = float(self._net.get("p", 0.0))
        z  = float(self._net.get("z", 0.0))

        e = float(r) - float(y)
        u = (1.0 - p * Ts) * self._u_prev_net + Kc * (e - (1.0 - z * Ts) * self._e_prev_net)

        self._u_prev_net = u
        self._e_prev_net = e
        return float(u)

    def start(self, kind: str = "pid"):
        self._use_networks = (kind == "networks")

        Ts = float(_cfg_pull(self.cfg, "Ts", 0.02))
        self.timer.setInterval(int(1000 * Ts))
        self._ppr_effective = _pull_ppr(self.cfg, self._ppr_effective)
        self._pwm_max = int(_cfg_pull(self.cfg, "pwm_max", self._pwm_max))
        self._deadband = int(_cfg_pull(self.cfg, "deadband", self._deadband))
        self._filter_enabled = bool(_cfg_pull(self.cfg, "filter_enabled", self._filter_enabled))

        port = _pull_port(self.cfg)
        baud = int(_cfg_pull(self.cfg, "baud", 250000))
        try:
            self.ser = MotorSerial(port, baud)
            self.ser.open()
            print(f"[SER] OPEN OK: {port} @ {baud}")
        except Exception as e:
            QMessageBox.critical(self.gui or None, "Puerto serie", f"No se pudo abrir {port}@{baud}:\n{e}")
            return

        self._theta = 0.0
        self._omega = 0.0
        self._w_ema = 0.0
        self._ema_init = False
        self._t_hist.clear(); self._u_hist.clear()
        self._w_hist.clear(); self._th_hist.clear(); self._ref_hist.clear()

        try: self._pid.reset()
        except Exception: pass
        self._reset_networks_state()

        try:
            self._write_line("ZERO")
            freq_ms = int(max(1, round(Ts * 1000.0)))
            self._write_line(f"FREQ:{freq_ms}")
            self._write_line("READ")
            print("[SER] INIT cmds enviados: ZERO, FREQ, READ")
        except Exception:
            pass

        if self._jog_on_start:
            try:
                jog = int(max(-self._pwm_max, min(self._pwm_max, self._jog_value)))
                self._write_line(f"CMD:{jog}")
                time.sleep(max(0.05, min(1.0, self._jog_time_s)))
                self._write_line("CMD:0")
            except Exception:
                pass

        self._t0 = time.time()
        self._last_tick = self._t0

        if hasattr(self.gui, "set_running"): self.gui.set_running(True)
        if hasattr(self.gui, "set_status"):
            self.gui.set_status(
                f"Iniciando | Puerto={port} @ {baud} | Ts={Ts:.3f}s | PWM±{self._pwm_max} | PPR={self._ppr_effective}"
            )

        self.timer.start()

    def stop(self):
        self.timer.stop()
        try:
            self._write_line("CMD:0")
            time.sleep(0.05)
        except Exception:
            pass

        if self.ser:
            try: self.ser.close()
            except Exception: pass
            self.ser = None

        if hasattr(self.gui, "set_running"): self.gui.set_running(False)
        if hasattr(self.gui, "set_status"):  self.gui.set_status("Parado.")

        # Export + abrir Scilab (si puente presente)
        try:
            if _sc_export and _SC_CSV_PATH:
                # 1) Exportar CSV [y, t] según modo
                mode_str = "position" if self._mode is ControlMode.POSICION else "velocity"
                _sc_export(_SC_CSV_PATH, self._t_hist, self._th_hist, self._w_hist, mode_str)

                # 2) Generar/actualizar script .sce
                if _sc_write and _SC_SCE_PATH and _SC_XCOS_PATH:
                    _sc_write(_SC_SCE_PATH, _SC_CSV_PATH, _SC_XCOS_PATH)

                # 3) Decidir si hay que abrir Scilab/Xcos
                should_open = False
                try:
                    # Preferir lo que diga la GUI (checkbox)
                    if self.gui and hasattr(self.gui, "open_scilab_requested"):
                        should_open = bool(self.gui.open_scilab_requested())
                    else:
                        # Fallback a la configuración
                        should_open = bool(_cfg_pull(self.cfg, "open_scilab_xcos", False))
                except Exception:
                    should_open = bool(_cfg_pull(self.cfg, "open_scilab_xcos", False))

                # 4) Lanzar Scilab si procede
                if should_open and _sc_launch and _SC_SCE_PATH:
                    _sc_launch(_SC_SCE_PATH)
        except Exception as e:
            print(f"[SCILAB] Error al exportar o lanzar Scilab: {e}")

        # Gráficas locales si existen funciones y el usuario lo pidió
        try:
            if plot_on_stop and hasattr(self.gui, "plot_velocity_requested"):
                plot_on_stop(self.gui, self._t_hist, self._th_hist, self._w_hist, self._ref_hist, self._mode)
        except Exception:
            pass

    def shutdown(self) -> None:
        """Stop the motor when the application exits. No export, no plots."""
        self.timer.stop()
        if not self.ser:
            return
        self.ser.write_line("CMD:0")
        time.sleep(0.05)
        self.ser.close()
        self.ser = None

    # ===== Internas =====
    def _write_line(self, s: str):
        if self.ser:
            self.ser.write_line(s)

    def _read_latest(self):
        if not self.ser:
            return None
        return self.ser.get_latest()

    def _ref_at(self, t: float) -> float:
        try:
            if isinstance(self._sig_cfg, dict):
                return float(ref_at_any(t, self._sig_cfg))
            if isinstance(self._sig_cfg, SignalConfig):
                return float(self._sig_cfg.ref_at(t))
        except Exception:
            pass
        return 0.0

    def _apply_filter_omega(self, w_raw: float) -> float:
        if not self._filter_enabled:
            return float(w_raw)
        if not self._ema_init:
            self._w_ema = float(w_raw); self._ema_init = True
            return self._w_ema
        a = float(self._ema_alpha)
        self._w_ema = (1.0 - a) * self._w_ema + a * float(w_raw)
        return self._w_ema

    def _measure_update(self, rec: Dict[str, Any]):
        if "dp" in rec:
            dp = int(rec["dp"])
            dtheta = counts_to_rad(dp, int(self._ppr_effective))
            self._theta += dtheta
            dt_ms = float(rec.get("dt_ms") or 0.0)
            if dt_ms > 0.0:
                w_raw = dtheta / (dt_ms * 1e-3)
                self._omega = self._apply_filter_omega(w_raw)
        elif "w_rad_s" in rec and rec["w_rad_s"] is not None:
            self._omega = self._apply_filter_omega(float(rec["w_rad_s"]))

    def _pid_step(self, r: float, y: float, dt_ctrl: float) -> float:
        try:
            return float(self._pid.step(float(r), float(y), float(dt_ctrl)))
        except TypeError:
            return float(self._pid.step(float(r), float(y)))

    def _send_cmd(self, u: float):
        umax = int(self._pwm_max)
        val = int(round(max(-umax, min(umax, float(u)))))
        if self._deadband > 0 and val != 0 and abs(val) < self._deadband:
            val = self._deadband if val > 0 else -self._deadband
        try:
            self._write_line(f"CMD:{val}")
        except Exception:
            pass
        return val

    def _tick(self):
        now = time.time()
        t = now - self._t0

        if hasattr(self.gui, "set_remaining"):
            try:
                self.gui.set_remaining(self._Texp - t)
            except Exception:
                pass
        if t >= self._Texp:
            self.stop()
            return

        try:
            if hasattr(self.gui, "get_mode"):
                self._mode = ControlMode.from_str(self.gui.get_mode())
        except Exception:
            pass

        rec = self._read_latest()
        if rec:
            self._measure_update(rec)

        ref = self._ref_at(t)
        if self._mode is ControlMode.POSICION:
            meas = self._theta
        elif self._mode is ControlMode.VELOCIDAD:
            meas = self._omega
        else:
            meas = 0.0

        dt_ctrl = max(1e-3, now - self._last_tick)

        if self._mode is ControlMode.PWM_DIRECTO:
            u = ref
        elif self._use_networks:
            # Redes (adelanto/atraso)
            u = self._net_step(ref, meas)
        else:
            # PID normal
            u = self._pid_step(ref, meas, dt_ctrl)

        u_sent = self._send_cmd(u)

        # Log corto de depuración (opcional)
        try:
            rx = getattr(self.ser, "last_line", "")
        except Exception:
            rx = ""
        print(f"[CTRL] t={t:6.3f}  mode={self._mode.value:>9}  ref={ref:7.3f}  meas={meas:8.3f}  u={u:8.3f}  CMD={u_sent:4d}  RX:'{rx}'")

        # Historicos
        self._t_hist.append(t)
        self._u_hist.append(u_sent)
        self._w_hist.append(self._omega)
        self._th_hist.append(self._theta)
        self._ref_hist.append(ref)
        self._last_tick = now

        if hasattr(self.gui, "set_omega"):
            try: self.gui.set_omega(self._omega)
            except Exception: pass
        if hasattr(self.gui, "set_position"):
            try: self.gui.set_position(self._theta)
            except Exception: pass
