# IDENTIFICAR_MOTOR/src/app/controller.py

import time, csv
from typing import Optional, Dict, Any
from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QMessageBox

from .constants import (
    BAUD, PWM_MAX, DEFAULT_PORT, PPR_EFFECTIVE, CSV_OUT_PATH,
    CAL_ANCHORS, LUT_OMEGA2PWM_POS, LUT_OMEGA2PWM_NEG
)
from .calib import clamp, calibrate_cmd, pwm_for_target_omega
from .signals_cfg import read_signal_config, ref_at
from .plotting import plot_velocity_and_ref, plot_position

# ===== Módulos que viven en IDENTIFICAR_MOTOR/src (no en app/) =====
try:
    # Modo “paquete”: importado como IDENTIFICAR_MOTOR.src.app.controller
    from IDENTIFICAR_MOTOR.src.omega_filters import OmegaFilter
    from IDENTIFICAR_MOTOR.src.serial_comm import MotorSerial
    from IDENTIFICAR_MOTOR.src.scilab_bridge import (
        export_salida_csv,
        export_data_experimento_csv,
        write_scilab_script,
        launch_scilab_with_sce,
        CSV_PATH, DATA_EXP_PATH, SCE_PATH, XCOS_PATH, LAUNCH_SCILAB,
    )
except ImportError:
    # Modo “script”: ejecutando main.py desde IDENTIFICAR_MOTOR/src
    from omega_filters import OmegaFilter
    from serial_comm import MotorSerial
    from scilab_bridge import (
        export_salida_csv,
        export_data_experimento_csv,
        write_scilab_script,
        launch_scilab_with_sce,
        CSV_PATH, DATA_EXP_PATH, SCE_PATH, XCOS_PATH, LAUNCH_SCILAB,
    )

class IdentifyController:
    """
    Controlador de IDENTIFICACIÓN (lazo abierto):
    - Serie a BAUD, CMD por LUT o anclajes (según variante)
    - ω por DP;DT con ventana + Hampel + EMA (si filtro ON)
    - θ se integra SIEMPRE con dp crudo (sin sesgo)
    - Exporta CSV (ω cruda y filtrada) y lanza Scilab si procede
    """
    def __init__(self, gui, cfg_manager=None):
        self.gui = gui
        self.cfg = cfg_manager
        self.timer = QTimer()
        self.timer_connected = False

        # Estado
        self.running = False
        self.t0 = 0.0
        self.ser: Optional[MotorSerial] = None

        # Medidas
        self.omega = 0.0
        self.omega_filt = 0.0
        self.theta = 0.0

        # Históricos
        self.t_hist: list[float] = []
        self.u_hist: list[int] = []
        self.a_hist: list[float] = []
        self.w_hist: list[float] = []
        self.wf_hist: list[float] = []
        self.theta_hist: list[float] = []

        # Config experimento
        self.sig_cfg: Optional[Dict[str, Any]] = None
        self.Texp = 0.0
        self.Ts = 0.20
        self.ppr_effective = PPR_EFFECTIVE

        # Mode: open-loop control uses the LUT, identification sends raw PWM
        self.use_lut: bool = True

        # Filtro
        self.filter_enabled = True
        self.ofilt: Optional[OmegaFilter] = None

        # Variables de salida
        self.Salida = ([], [])
        self.data_experimento = ([], [], [], [])

        # CSV extra
        self.export_filtered = True

    # ---------- Ciclo de vida ----------
    def start(self):
        if self.running:
            return

        # Puerto
        port = DEFAULT_PORT
        try:
            if self.cfg is not None:
                port = self.cfg.get_arduino_port() or port
        except Exception:
            pass

        # PPR
        try:
            if self.cfg is not None:
                self.ppr_effective = float(self.cfg.get_ppr() or self.ppr_effective)
        except Exception:
            pass

        # Modalidad (botones de arriba)
        try:
            if hasattr(self.gui, "use_lut_selected"):
                self.use_lut = bool(self.gui.use_lut_selected())
            elif hasattr(self.gui, "get_ident_variant"):
                _, self.use_lut = self.gui.get_ident_variant()
        except Exception:
            self.use_lut = True

        # Filtro desde config avanzada
        try:
            self.filter_enabled = bool(self.cfg.get_filter_enabled()) if self.cfg else True
        except Exception:
            self.filter_enabled = True

        # Serie
        try:
            self.ser = MotorSerial(port, BAUD)
            self.ser.open()
        except Exception as e:
            QMessageBox.critical(self.gui, "Error", f"No se pudo abrir el puerto serie:\n{e}")
            return

        # Ts
        try:
            self.Ts = float(self.gui.Ts_input.value())
        except Exception:
            self.Ts = 0.20

        # Señal y duración
        self.sig_cfg = read_signal_config(self.gui)
        self.Texp = max(0.0, float(self.sig_cfg["duration"])) or 0.0
        if self.Texp <= 0.0:
            QMessageBox.warning(self.gui, "Aviso", "La duración del experimento es 0 s. Ajusta la señal.")
            self._safe_close_serial()
            return

        # Sincronía con firmware
        try:
            self.ser.write_line("ZERO")
            self.ser.write_line(f"FREQ:{int(self.Ts * 1000)}")
        except Exception:
            pass

        # Reset históricos y estados
        self.t_hist.clear(); self.u_hist.clear(); self.a_hist.clear()
        self.w_hist.clear(); self.wf_hist.clear(); self.theta_hist.clear()
        self.omega = 0.0; self.omega_filt = 0.0; self.theta = 0.0

        # Filtro (si ON)
        self.ofilt = OmegaFilter(
            ppr=self.ppr_effective, window_n=5, tau_ema=0.20, hampel_win=9, hampel_k=3.5
        ) if self.filter_enabled else None

        # Arranque
        self.t0 = time.time()
        self.running = True
        self.gui.set_running(True)
        modo_txt = "LUT" if self.use_lut else "sin LUT"
        filt_txt = "Filtro ON" if self.filter_enabled else "Filtro OFF"
        self.gui.set_status(
            f"Iniciando IDENTIFICACIÓN ({modo_txt}, {filt_txt}) | Ts={self.Ts:.2f}s | PWM±{PWM_MAX} | PPR={self.ppr_effective:.0f}"
        )

        # Timer Qt
        self.timer.stop()
        self.timer.setTimerType(Qt.PreciseTimer)
        self.timer.setInterval(int(self.Ts * 1000))
        if not self.timer_connected:
            try:
                self.timer.timeout.connect(self._on_tick)
            except TypeError:
                pass
            self.timer_connected = True
        self.timer.start()

    def stop(self):
        if not self.running:
            return

        # Parar motor
        try:
            self._send_cmd(0)
            time.sleep(0.05)
        except Exception:
            pass

        # Timer + serie
        self.timer.stop()
        self._safe_close_serial()
        self.running = False

        # Variables de salida
        velocidad = list(self.w_hist)        # ω cruda
        tiempo    = list(self.t_hist)
        entrada   = list(self.a_hist)
        posicion  = list(self.theta_hist)

        self.Salida = (velocidad, tiempo)
        self.data_experimento = (entrada, posicion, velocidad, tiempo)

        # Refrescar panel "Variables guardadas"
        try:
            self.gui.set_saved_variables(
                entrada=entrada, posicion=posicion, velocidad=velocidad, tiempo=tiempo
            )
        except Exception:
            pass

        # UI
        try:
            self.gui.set_running(False)
            self.gui.set_status("Parado.")
        except Exception:
            pass

        # Gráficas (muestra filtrada si hay)
        if self.t_hist:
            if getattr(self.gui, "plot_velocity_requested", lambda: True)():
                plot_velocity_and_ref(
                    self.t_hist,
                    self.wf_hist if self.wf_hist else self.w_hist,
                    self.a_hist,
                    kind=(self.sig_cfg.get("kind") if self.sig_cfg else None),
                    t_pad=0.001, pre_view=0.10,
                    title="Velocidad (ω) medida / Amplitud de entrada"
                )
            if getattr(self.gui, "plot_position_requested", lambda: False)():
                if self.theta_hist:
                    plot_position(self.t_hist, self.theta_hist, title="Posición medida")

        # CSV principal (incluye ω cruda y ω filtrada)
        try:
            with open(CSV_OUT_PATH, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f, delimiter=';')
                if self.export_filtered and self.wf_hist:
                    w.writerow(["t_s", "omega_rad_s", "omega_filt_rad_s", "amplitud_objetivo", "cmd_pwm_enviado"])
                    for t_i, w_i, wf_i, a_i, u_i in zip(self.t_hist, self.w_hist, self.wf_hist, self.a_hist, self.u_hist):
                        w.writerow([f"{t_i:.6f}", f"{w_i:.6f}", f"{wf_i:.6f}", f"{a_i:.6f}", int(u_i)])
                else:
                    w.writerow(["t_s", "omega_rad_s", "amplitud_objetivo", "cmd_pwm_enviado"])
                    for t_i, w_i, a_i, u_i in zip(self.t_hist, self.w_hist, self.a_hist, self.u_hist):
                        w.writerow([f"{t_i:.6f}", f"{w_i:.6f}", f"{a_i:.6f}", int(u_i)])
        except Exception as e:
            QMessageBox.warning(self.gui, "Exportación CSV", f"No se pudo escribir {CSV_OUT_PATH}:\n{e}")

        # CSV data_experimento (ω cruda)
        try:
            DATA_EXP_CSV = "data_experimento.csv"
            with open(DATA_EXP_CSV, "w", newline="", encoding="utf-8") as f2:
                w2 = csv.writer(f2, delimiter=';')
                w2.writerow(["entrada", "posicion_rad", "velocidad_rad_s", "tiempo_s"])
                for a_i, th_i, w_i, t_i in zip(entrada, posicion, velocidad, tiempo):
                    w2.writerow([f"{a_i:.6f}", f"{th_i:.6f}", f"{w_i:.6f}", f"{t_i:.6f}"])
        except Exception as e:
            QMessageBox.warning(self.gui, "Exportación CSV", f"No se pudo escribir data_experimento.csv:\n{e}")

        # Exportar para Scilab/Xcos (ω cruda)
        try:
            if getattr(self.gui, "open_scilab_requested", lambda: False)():
                empty_theta = [0.0] * len(self.t_hist)
                export_salida_csv(CSV_PATH, self.t_hist, empty_theta, self.w_hist, "velocity")
                export_data_experimento_csv(DATA_EXP_PATH, entrada, posicion, velocidad, tiempo)

                exe_cfg  = ""
                xcos_cfg = ""
                try: exe_cfg  = str(self.gui.get_scilab_path() or "").strip()
                except Exception: pass
                try: xcos_cfg = str(self.gui.get_xcos_path() or "").strip()
                except Exception: pass

                write_scilab_script(SCE_PATH, CSV_PATH, xcos_cfg, DATA_EXP_PATH)

                if LAUNCH_SCILAB:
                    ok = launch_scilab_with_sce(SCE_PATH, exe_path=exe_cfg if exe_cfg else None)
                    if not ok:
                        QMessageBox.information(
                            self.gui, "Scilab",
                            "CSVs exportados y script generado.\n"
                            "No se pudo abrir Scilab automáticamente.\n"
                            "Abre 'importa_csv.sce' con doble click."
                        )
        except Exception as e:
            QMessageBox.warning(self.gui, "Scilab/Xcos",
                                f"Falló la exportación o el inicio de Scilab.\nDetalle: {e}")

    def shutdown(self) -> None:
        """Stop the motor when the application exits. No export, no plots."""
        self.timer.stop()
        if not self.ser:
            return
        self._send_cmd(0)
        time.sleep(0.05)
        self._safe_close_serial()
        self.running = False

    # ---------- Internos ----------
    def _safe_close_serial(self):
        if self.ser:
            try: self.ser.close()
            except Exception: pass
        self.ser = None

    def _send_cmd(self, u_pwm_int: int):
        if self.ser:
            self.ser.write_line(f"CMD:{int(u_pwm_int)}")

    def _on_tick(self):
        now = time.time()
        t = now - self.t0

        # Cuenta atrás / fin
        if hasattr(self.gui, "set_remaining"):
            self.gui.set_remaining(self.Texp - t)
        if t >= self.Texp:
            self.stop()
            return

        # Lectura serie
        s = self.ser.get_latest() if self.ser else None
        if s is not None:
            try:
                dp = int(s.get("dp", 0))
                dt_ms = float(s.get("dt_ms", s.get("dt", 0.0)) or 0.0)
                if dt_ms <= 0:
                    dt_ms = self.Ts * 1000.0

                if self.ofilt is not None:
                    out = self.ofilt.update(dp, dt_ms)
                    self.theta = out["theta"]
                    self.omega = out["omega_raw"]
                    self.omega_filt = out["omega_ema"]
                else:
                    # crudo
                    self.theta += (2.0*3.14159265359 / self.ppr_effective) * dp
                    self.omega = (2.0*3.14159265359 / self.ppr_effective) * (dp / (dt_ms * 1e-3))
                    self.omega_filt = self.omega
            except Exception:
                pass

        # Referencia en t
        ref_amp = ref_at(t, self.sig_cfg)

        # Decisión de control
        if self.use_lut:
            try:
                lut_pos = self.cfg.get_lut_pos() if self.cfg else None
                lut_neg = [(-w, -p) for (w, p) in lut_pos] if lut_pos else None
            except Exception:
                lut_pos = None; lut_neg = None

            if not lut_pos or len(lut_pos) < 2:
                lut_pos, lut_neg = LUT_OMEGA2PWM_POS, LUT_OMEGA2PWM_NEG

            target_omega = ref_amp
            u_send = pwm_for_target_omega(target_omega, lut_pos, lut_neg)
            u_send = int(round(clamp(u_send, -PWM_MAX, PWM_MAX)))
        else:
            # Identification mode: the signal is the PWM command
            # ref_amp ahora se interpreta como "PWM deseado"
            u_send = int(round(clamp(ref_amp, -PWM_MAX, PWM_MAX)))

        # Enviar PWM
        self._send_cmd(u_send)

        # Registro + UI
        self.t_hist.append(t)
        self.a_hist.append(ref_amp)
        self.u_hist.append(u_send)
        self.w_hist.append(self.omega)           # cruda
        self.wf_hist.append(self.omega_filt)     # filtrada o cruda si OFF
        self.theta_hist.append(self.theta)

        if hasattr(self.gui, "set_omega"):
            self.gui.set_omega(self.omega_filt)  # Mostrar ω filtrada (suave)
