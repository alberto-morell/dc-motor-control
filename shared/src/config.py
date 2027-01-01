# MOTOR/shared/src/config.py

from PySide6.QtCore import QObject, Signal, QSettings
import json

ORG = "UPCT"
APP = "PyMotor"
DEFAULT_SERIAL_PORT = "COM50"

_DEFAULT_LUT_POS = [(0.0, 0), (10.0, 11), (15.0, 17), (20.0, 20), (30.0, 28)]

# Compatibilidad K (re-etiquetar Kp, Ki, Kd para que “se parezcan” a MATLAB PPR=2000 y Ts_old=0.20)
_DEFAULT_COMPAT_ENABLED = False
_DEFAULT_COMPAT_PPR_OLD = 2000
_DEFAULT_COMPAT_TS_OLD  = 0.20  # s

class ConfigManager(QObject):
    settingsChanged = Signal(dict)

    def __init__(self):
        super().__init__()
        self._settings = QSettings(ORG, APP)

    # -------- GETTERS básicos --------
    def get_scale(self) -> str:
        return self._settings.value("ui/scale", "intermedio")

    def get_scilab_path(self) -> str:
        return self._settings.value("scilab/path", "", str)

    def get_xcos_path(self) -> str:
        return self._settings.value("scilab/xcos_path", "", str)

    def get_arduino_port(self) -> str:
        return self._settings.value("arduino/port", DEFAULT_SERIAL_PORT, str)

    def get_ppr(self) -> int:
        return int(self._settings.value("motor/ppr", 510))

    def get_filter_enabled(self) -> bool:
        return bool(self._settings.value("filter/enabled", True, bool))

    # -------- LUT ω→PWM --------
    def get_lut_pos(self) -> list[tuple[float, int]]:
        raw = self._settings.value("lut/omega2pwm_pos", "", str)
        if not raw:
            return list(_DEFAULT_LUT_POS)
        try:
            lst = json.loads(raw)
            norm = []
            for w, pwm in lst:
                norm.append((float(w), int(pwm)))
            norm.sort(key=lambda p: p[0])
            return norm
        except Exception:
            return list(_DEFAULT_LUT_POS)

    def set_lut_pos(self, items: list[tuple[float, int]]):
        uniq = {}
        for w, pwm in items:
            w = float(w); pwm = int(pwm)
            if w < 0:
                w = abs(w); pwm = abs(pwm)
            uniq[w] = pwm
        pairs = sorted(((w, uniq[w]) for w in uniq.keys()), key=lambda p: p[0])
        self._settings.setValue("lut/omega2pwm_pos", json.dumps(pairs))
        self._settings.sync()
        self.settingsChanged.emit(self.snapshot())

    def get_lut_neg(self) -> list[tuple[float, int]]:
        return [(-w, -pwm) for (w, pwm) in self.get_lut_pos()]

    # -------- SETTERS básicos --------
    def set_scale(self, mode: str):
        self._settings.setValue("ui/scale", mode); self._settings.sync()
        self.settingsChanged.emit(self.snapshot())

    def set_scilab_path(self, path: str):
        self._settings.setValue("scilab/path", path); self._settings.sync()
        self.settingsChanged.emit(self.snapshot())

    def set_xcos_path(self, path: str):
        self._settings.setValue("scilab/xcos_path", path); self._settings.sync()
        self.settingsChanged.emit(self.snapshot())

    def set_arduino_port(self, port: str):
        self._settings.setValue("arduino/port", port); self._settings.sync()
        self.settingsChanged.emit(self.snapshot())

    def set_ppr(self, ppr: int):
        self._settings.setValue("motor/ppr", int(ppr)); self._settings.sync()
        self.settingsChanged.emit(self.snapshot())

    def set_filter_enabled(self, enabled: bool):
        self._settings.setValue("filter/enabled", bool(enabled)); self._settings.sync()
        self.settingsChanged.emit(self.snapshot())

    # -------- Compatibilidad K (nuevo) --------
    def get_compat_enabled(self) -> bool:
        return bool(self._settings.value("compat/enabled", _DEFAULT_COMPAT_ENABLED, bool))

    def set_compat_enabled(self, enabled: bool):
        self._settings.setValue("compat/enabled", bool(enabled)); self._settings.sync()
        self.settingsChanged.emit(self.snapshot())

    def get_compat_ppr_old(self) -> int:
        return int(self._settings.value("compat/ppr_old", _DEFAULT_COMPAT_PPR_OLD))

    def set_compat_ppr_old(self, ppr_old: int):
        self._settings.setValue("compat/ppr_old", int(ppr_old)); self._settings.sync()
        self.settingsChanged.emit(self.snapshot())

    def get_compat_ts_old(self) -> float:
        return float(self._settings.value("compat/ts_old", _DEFAULT_COMPAT_TS_OLD))

    def set_compat_ts_old(self, ts_old: float):
        self._settings.setValue("compat/ts_old", float(ts_old)); self._settings.sync()
        self.settingsChanged.emit(self.snapshot())

    # -------- Bulk --------
    def apply_bulk(self, data: dict):
        if "scale" in data:           self._settings.setValue("ui/scale", data["scale"])
        if "scilab_path" in data:     self._settings.setValue("scilab/path", data["scilab_path"])
        if "xcos_path" in data:       self._settings.setValue("scilab/xcos_path", data["xcos_path"])
        if "arduino_port" in data:    self._settings.setValue("arduino/port", data["arduino_port"])
        if "ppr" in data:             self._settings.setValue("motor/ppr", int(data["ppr"]))
        if "lut_pos" in data:         self._settings.setValue("lut/omega2pwm_pos", json.dumps(data["lut_pos"]))
        if "filter_enabled" in data:  self._settings.setValue("filter/enabled", bool(data["filter_enabled"]))
        # Compat
        if "compat_enabled" in data:  self._settings.setValue("compat/enabled", bool(data["compat_enabled"]))
        if "compat_ppr_old" in data: self._settings.setValue("compat/ppr_old", int(data["compat_ppr_old"]))
        if "compat_ts_old" in data:  self._settings.setValue("compat/ts_old", float(data["compat_ts_old"]))
        self._settings.sync()
        self.settingsChanged.emit(self.snapshot())

    def snapshot(self) -> dict:
        return {
            "scale": self.get_scale(),
            "scilab_path": self.get_scilab_path(),
            "xcos_path": self.get_xcos_path(),
            "arduino_port": self.get_arduino_port(),
            "ppr": self.get_ppr(),
            "lut_pos": self.get_lut_pos(),
            "filter_enabled": self.get_filter_enabled(),
            # Compat
            "compat_enabled": self.get_compat_enabled(),
            "compat_ppr_old": self.get_compat_ppr_old(),
            "compat_ts_old":  self.get_compat_ts_old(),
        }

# --- Singleton ---
_cfg_singleton: 'ConfigManager | None' = None
def get_config() -> 'ConfigManager':
    global _cfg_singleton
    if _cfg_singleton is None:
        _cfg_singleton = ConfigManager()
    return _cfg_singleton
