# CONTROL_MOTOR/src/app/signals_cfg.py
from __future__ import annotations
from dataclasses import dataclass, field
from math import sin, pi
from typing import List, Tuple, Dict, Any, Union

@dataclass
class SignalConfig:
    """
    Configuración de referencia:
      kind: "escalon" | "senoidal" | "rampa"
      amp:  amplitud (para escalón o seno)
      freq: frecuencia (Hz) para seno
      steps: lista [(amplitud, dur_s), ...] para escalones múltiples
      duration: duración total estimada (s) — útil para cuenta atrás
      slope: pendiente para rampa (si la usas)
    """
    kind: str = "escalon"
    amp: float = 1.0
    freq: float = 0.5
    steps: List[Tuple[float, float]] = field(default_factory=list)
    duration: float = 10.0
    slope: float = 1.0

    def ref_at(self, t: float) -> float:
        k = (self.kind or "escalon").lower()
        if k in ("seno", "senoidal"):
            return float(self.amp) * sin(2.0 * pi * float(self.freq) * float(t))
        if k == "rampa":
            return float(self.slope) * float(t)
        # "escalon" (uno o múltiples)
        if self.steps:
            acc = 0.0
            for a, d in self.steps:
                if float(t) < acc + float(d):
                    return float(a)
                acc += float(d)
            return float(self.steps[-1][0])
        return float(self.amp)

# ------- Utilidades opcionales para compatibilidad -------

def ref_at(t: float, cfg: Union[SignalConfig, Dict[str, Any]]) -> float:
    """
    Compat: permite pasar un SignalConfig o un dict estilo:
      {"kind":"senoidal","duration":20.0,"params":{"A":60.0,"f":0.2}}
      {"kind":"rampa","duration":20.0,"params":{"slope":1.0}}
      {"kind":"escalon","duration":T,"params":{"steps":[(amp,dur), ...]}}
    """
    if isinstance(cfg, SignalConfig):
        return cfg.ref_at(t)

    # dict -> SignalConfig rápido
    kind = str(cfg.get("kind", "escalon")).lower()
    params = cfg.get("params", {}) if isinstance(cfg, dict) else {}
    if kind in ("seno", "senoidal"):
        sc = SignalConfig(kind="senoidal",
                          amp=float(params.get("A", params.get("amp", 1.0))),
                          freq=float(params.get("f", params.get("freq", 0.5))),
                          duration=float(cfg.get("duration", 10.0)))
        return sc.ref_at(t)
    if kind == "rampa":
        sc = SignalConfig(kind="rampa",
                          slope=float(params.get("slope", 1.0)),
                          duration=float(cfg.get("duration", 10.0)))
        return sc.ref_at(t)
    # escalón
    steps = params.get("steps", [])
    sc = SignalConfig(kind="escalon",
                      amp=float(params.get("amp", 1.0)),
                      steps=[(float(a), float(d)) for a, d in steps],
                      duration=float(cfg.get("duration", sum(d for _, d in steps) if steps else 0.0)))
    return sc.ref_at(t)

def from_gui_dict(d: Dict[str, Any]) -> SignalConfig:
    """
    Si tu GUI (SignalsPanel) devuelve un dict (get_signal_type/read_signal_config),
    conviértelo a SignalConfig.
    """
    kind = str(d.get("kind", "escalon")).lower()
    params = d.get("params", {})
    duration = float(d.get("duration", 0.0))
    if kind in ("seno", "senoidal"):
        return SignalConfig(kind="senoidal",
                            amp=float(params.get("A", params.get("amp", 1.0))),
                            freq=float(params.get("f", params.get("freq", 0.5))),
                            duration=duration)
    if kind == "rampa":
        return SignalConfig(kind="rampa",
                            slope=float(params.get("slope", 1.0)),
                            duration=duration)
    # escalón
    steps = params.get("steps", [])
    return SignalConfig(kind="escalon",
                        amp=float(params.get("amp", 1.0)),
                        steps=[(float(a), float(d)) for a, d in steps],
                        duration=duration)
