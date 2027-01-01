#CONTROL_MOTOR/src/gui/sections/signals_panel.py

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QGroupBox, QRadioButton, QGridLayout, QFrame,
    QDoubleSpinBox, QButtonGroup, QLabel
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

PURPLE = "#3B2C7C"

def _bar(h=2):
    b = QFrame(); b.setFixedHeight(h); b.setStyleSheet(f"background:{PURPLE}; border:none;"); return b

def _lab(text, bold=False, size_pt=None):
    lb = QLabel(text); f: QFont = lb.font()
    if size_pt is not None: f.setPointSizeF(size_pt)
    f.setBold(bold); lb.setFont(f); return lb

def _sb_dec1(minv, maxv, val, step=0.1, width=90):
    sb = QDoubleSpinBox()
    sb.setRange(minv, maxv); sb.setDecimals(1); sb.setSingleStep(step)
    sb.setValue(val); sb.setAlignment(Qt.AlignRight); sb.setButtonSymbols(QDoubleSpinBox.NoButtons)
    sb.setFixedWidth(width); return sb

def _style_radio_big(rb, inc=1.5):
    f = rb.font(); f.setBold(True); f.setPointSizeF(max(9.0, f.pointSizeF()+inc)); rb.setFont(f)

class SignalsPanel(QWidget):
    """
    Panel de señales: Seno / Rampa / Escalón con sus parámetros.
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self); root.setContentsMargins(0,0,0,0); root.setSpacing(6)

        grp = QGroupBox("")
        g = QVBoxLayout(grp); g.setContentsMargins(10,10,10,10); g.setSpacing(6)

        self.rb_sine = QRadioButton("Sinusoidal")
        self.rb_ramp = QRadioButton("Rampa")
        self.rb_step = QRadioButton("Escalón"); self.rb_step.setChecked(True)
        for rb in (self.rb_sine, self.rb_ramp, self.rb_step):
            _style_radio_big(rb)
        self.group = QButtonGroup(self); self.group.setExclusive(True)
        for rb in (self.rb_sine, self.rb_ramp, self.rb_step): self.group.addButton(rb)

        # Seno
        g.addWidget(self.rb_sine); g.addWidget(_bar(2))
        sine_grid = QGridLayout(); sine_grid.setContentsMargins(0,0,0,0); sine_grid.setHorizontalSpacing(10)
        sine_grid.addWidget(_lab("Amplitud", size_pt=10), 0,0)
        self.sine_amp = _sb_dec1(0.0, 10000.0, 60.0);  sine_grid.addWidget(self.sine_amp, 0,1)
        sine_grid.addWidget(_lab("Frecuencia de la onda", size_pt=10), 1,0)
        self.sine_freq = _sb_dec1(0.0, 1000.0, 0.2, step=0.1); sine_grid.addWidget(self.sine_freq, 1,1)
        sine_grid.addWidget(_lab("Duración del experimento (s)", size_pt=10), 2,0)
        self.sine_dur = _sb_dec1(0.0, 10000.0, 20.0); sine_grid.addWidget(self.sine_dur, 2,1)
        g.addLayout(sine_grid)

        # Rampa
        g.addWidget(self.rb_ramp); g.addWidget(_bar(2))
        ramp_grid = QGridLayout(); ramp_grid.setContentsMargins(0,0,0,0)
        ramp_grid.addWidget(_lab("Duración (s)", size_pt=10), 0,0)
        self.ramp_dur = _sb_dec1(0.0, 10000.0, 20.0); ramp_grid.addWidget(self.ramp_dur, 0,1)
        g.addLayout(ramp_grid)

        # Escalón (hasta 4)
        g.addWidget(self.rb_step); g.addWidget(_bar(2))
        step_grid = QGridLayout(); step_grid.setContentsMargins(0,0,0,0); step_grid.setHorizontalSpacing(10)
        step_grid.addWidget(_lab("Amplitud", bold=True, size_pt=10), 0,1)
        step_grid.addWidget(_lab("Duración (s)", bold=True, size_pt=10), 0,2)
        self.step_amp, self.step_dur = [], []
        defaults = [(15.0,20.0),(0.0,0.0),(0.0,0.0),(0.0,0.0)]
        for i in range(4):
            step_grid.addWidget(_lab(f"Escalón {i+1}", size_pt=10), i+1, 0)
            amp = _sb_dec1(0.0, 10000.0, defaults[i][0]); dur = _sb_dec1(0.0, 10000.0, defaults[i][1])
            self.step_amp.append(amp); self.step_dur.append(dur)
            step_grid.addWidget(amp, i+1, 1); step_grid.addWidget(dur, i+1, 2)
        g.addLayout(step_grid)

        root.addWidget(grp, 0, Qt.AlignTop)

    # === API: lo usa main/controller ===
    def get_signal_type(self) -> str:
        if self.rb_sine.isChecked(): return "senoidal"
        if self.rb_ramp.isChecked(): return "rampa"
        return "escalon"

    def read_signal_config(self) -> dict:
        kind = self.get_signal_type()
        if kind == "senoidal":
            return dict(kind=kind, duration=float(self.sine_dur.value()),
                        params=dict(A=float(self.sine_amp.value()), f=float(self.sine_freq.value())))
        if kind == "rampa":
            return dict(kind=kind, duration=float(self.ramp_dur.value()), params=dict(slope=1.0))
        # escalón
        steps = []
        for amp, dur in zip(self.step_amp, self.step_dur):
            a = float(amp.value()); d = float(dur.value())
            if d > 0.0: steps.append((a, d))
        T = sum(d for _, d in steps) if steps else 0.0
        return dict(kind=kind, duration=T, params=dict(steps=steps))
