import sys
from PySide6.QtWidgets import QApplication

BACK_EXIT_CODE = 42  # por si quieres volver al launcher en el futuro

# === Config compartida: get_config (+ fallback AppConfig si no existe en shared) ===
try:
    from shared.src.config import get_config, AppConfig
except Exception:
    try:
        from shared.src.config import get_config  # type: ignore
    except Exception as e:
        raise ImportError(f"No se pudo importar get_config desde shared.src.config: {e}")

    class AppConfig(dict):
        @property
        def port(self): return self.get("port", DEFAULT_SERIAL_PORT)
        @property
        def baud(self): return int(self.get("baud", 250000))
        @property
        def Ts(self):   return float(self.get("Ts", 0.02))
        @property
        def pwm_max(self): return int(self.get("pwm_max", 200))
        @property
        def open_scilab_xcos(self): return bool(self.get("open_scilab_xcos", False))
        @property
        def mode(self): return self.get("mode", "velocidad")
        @property
        def ppr_effective(self): return int(self.get("ppr_effective", 510))

# === Imports del propio paquete (ABSOLUTOS) ===
from shared.src.config import DEFAULT_SERIAL_PORT
from CONTROL_MOTOR.src.gui.main_window import MainWindow
try:
    from shared.src.advanced_config import AdvancedConfigDialog  # preferido (compartido)
except Exception:
    from CONTROL_MOTOR.src.gui.advanced_dialog import AdvancedConfigDialog  # fallback local

from CONTROL_MOTOR.src.app.controller.runtime import Controller


def _as_app_config(x) -> AppConfig:
    """
    Normaliza lo que devuelva get_config() (ConfigManager, dict, objeto con atributos/getters)
    a un AppConfig (dict-like) con las claves que usamos.
    """
    if isinstance(x, AppConfig):
        return x

    # 1) Si ya es dict-like (tiene .items())
    try:
        _ = x.items()  # puede lanzar
        return AppConfig(dict(x))
    except Exception:
        pass

    # 2) Si expone to_dict()/as_dict()/data
    for attr in ("to_dict", "as_dict"):
        try:
            fn = getattr(x, attr)
            if callable(fn):
                return AppConfig(dict(fn()))
        except Exception:
            pass
    try:
        data = getattr(x, "data")
        if isinstance(data, dict):
            return AppConfig(dict(data))
    except Exception:
        pass

    # 3) Construcción por atributos o getters get_<clave>()
    keys = ("port", "baud", "Ts", "pwm_max", "open_scilab_xcos", "mode", "ppr_effective")
    out = {}
    for k in keys:
        # getter tipo mapping
        try:
            v = x.get(k)  # type: ignore[attr-defined]
            if v is not None:
                out[k] = v
                continue
        except Exception:
            pass
        # atributo directo
        try:
            v = getattr(x, k)
            if not callable(v):
                out[k] = v
                continue
        except Exception:
            pass
        # getter get_<k>()
        try:
            g = getattr(x, f"get_{k}")
            if callable(g):
                v = g()
                if v is not None:
                    out[k] = v
                    continue
        except Exception:
            pass

    # valores por defecto si faltara alguno
    out.setdefault("port", DEFAULT_SERIAL_PORT)
    out.setdefault("baud", 250000)
    out.setdefault("Ts", 0.02)
    out.setdefault("pwm_max", 200)
    out.setdefault("open_scilab_xcos", False)
    out.setdefault("mode", "velocidad")
    out.setdefault("ppr_effective", 510)

    return AppConfig(out)


def main():
    app = QApplication(sys.argv)

    cfg_raw = get_config()      # puede ser ConfigManager / dict / AppConfig
    cfg     = _as_app_config(cfg_raw)

    gui = MainWindow()
    ctrl = Controller(cfg, gui=gui)

    # ---- PID ----
    def on_start_pid():
        # Snapshot desde GUI
        overrides = {}
        if hasattr(gui, "ts"):
            overrides["Ts"] = float(gui.ts.value())
        if hasattr(gui, "open_scilab_requested"):
            overrides["open_scilab_xcos"] = bool(gui.open_scilab_requested())
        if hasattr(gui, "get_mode"):
            overrides["mode"] = gui.get_mode()

        # Señal de referencia
        if hasattr(gui, "read_signal_config"):
            ctrl.set_signal_config(gui.read_signal_config())
        elif hasattr(gui, "get_signal_config"):
            ctrl.set_signal_config(gui.get_signal_config())

        # Ganancias PID
        if hasattr(gui, "get_gains"):
            kp, ki, kd = gui.get_gains()
            ctrl.set_gains(kp, ki, kd)

        # Aplica overrides y arranca PID
        new_cfg = AppConfig(dict(cfg))
        new_cfg.update(overrides)
        ctrl.reconfigure(new_cfg)
        ctrl.start(kind="pid")
        if hasattr(gui, "set_running"): gui.set_running(True)
        if hasattr(gui, "networks_panel"):
            try: gui.networks_panel.set_running(False)
            except Exception: pass

    # ---- Redes (Kc, p, z) ----
    def on_start_networks():
        # 1) Lee Kc,p,z de la GUI
        if hasattr(gui, "networks_panel") and hasattr(gui.networks_panel, "get_network_params"):
            try:
                Kc, p, z = gui.networks_panel.get_network_params()
                ctrl.set_network_params(Kc, p, z)
            except Exception:
                pass

        # 2) Snapshot de overrides comunes (Ts, open_scilab_xcos, mode)
        overrides = {}
        if hasattr(gui, "ts"):
            overrides["Ts"] = float(gui.ts.value())
        if hasattr(gui, "open_scilab_requested"):
            overrides["open_scilab_xcos"] = bool(gui.open_scilab_requested())
        if hasattr(gui, "get_mode"):
            overrides["mode"] = gui.get_mode()

        # Señal de referencia
        if hasattr(gui, "read_signal_config"):
            ctrl.set_signal_config(gui.read_signal_config())
        elif hasattr(gui, "get_signal_config"):
            ctrl.set_signal_config(gui.get_signal_config())

        # 3) Reconfigurar con overrides y arrancar EN MODO REDES
        new_cfg = AppConfig(dict(cfg))
        new_cfg.update(overrides)
        ctrl.reconfigure(new_cfg)
        ctrl.start(kind="networks")     # <<<< no llamamos PID
        ctrl.switch_to_networks()

        if hasattr(gui, "set_running"): gui.set_running(True)
        if hasattr(gui, "networks_panel"):
            try: gui.networks_panel.set_running(True)
            except Exception: pass

    def on_stop():
        ctrl.stop()
        if hasattr(gui, "set_running"): gui.set_running(False)
        if hasattr(gui, "networks_panel"):
            try: gui.networks_panel.set_running(False)
            except Exception: pass

    def _open_adv():
        dlg = AdvancedConfigDialog(gui)  # parent = gui
        if hasattr(dlg, "applied"):
            def _on_applied(snap: dict):
                scale = snap.get("scale")
                if scale and hasattr(gui, "set_scale"):
                    gui.set_scale(scale)
            dlg.applied.connect(_on_applied)
        dlg.exec()

    # Conexiones GUI
    if hasattr(gui, "start_button"):
        gui.start_button.clicked.connect(on_start_pid)
    if hasattr(gui, "stop_button"):
        gui.stop_button.clicked.connect(on_stop)
    if hasattr(gui, "start_networks_button"):
        gui.start_networks_button.clicked.connect(on_start_networks)
    if hasattr(gui, "stop_networks_button"):
        gui.stop_networks_button.clicked.connect(on_stop)
    if hasattr(gui, "options") and hasattr(gui.options, "advancedRequested"):
        gui.options.advancedRequested.connect(_open_adv)

    # Closing the window or going back must not leave the motor running.
    app.aboutToQuit.connect(ctrl.shutdown)

    gui.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
