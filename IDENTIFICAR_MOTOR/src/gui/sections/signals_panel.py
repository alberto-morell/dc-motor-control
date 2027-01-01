# IDENTIFICAR_MOTOR/src/gui/sections/signals_panel.py

from PySide6.QtWidgets import QWidget, QVBoxLayout, QGridLayout, QGroupBox, QRadioButton, QDoubleSpinBox
from PySide6.QtCore import Qt
from ..styles import lab, bar

def _sb_dec1(minv, maxv, val, step=0.1, width=90):
    sb = QDoubleSpinBox()
    sb.setRange(minv, maxv)
    sb.setDecimals(1)
    sb.setSingleStep(step)
    sb.setValue(val)
    sb.setAlignment(Qt.AlignRight)
    sb.setButtonSymbols(QDoubleSpinBox.NoButtons)
    sb.setFixedWidth(width)
    return sb

def _style_radio_big(rb: QRadioButton, base_inc_pts: float = 1.5):
    f = rb.font()
    f.setBold(True)
    f.setPointSizeF(max(8.0, f.pointSizeF() + base_inc_pts))
    rb.setFont(f)

class SignalsPanel(QWidget):
    """Columna izquierda: selector de señales y parámetros."""
    def __init__(self, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setSpacing(6)
        root.setContentsMargins(0,0,0,0)

        root.addWidget(lab("Señal de entrada para IDENTIFICACIÓN", bold=True, size_pt=11))
        root.addWidget(bar(2))

        box = QGroupBox("")
        lay = QVBoxLayout(box)
        lay.setContentsMargins(10,10,10,10)
        lay.setSpacing(6)

        self.sig_sine_radio = QRadioButton("Sinusoidal")
        self.sig_ramp_radio = QRadioButton("Rampa")
        self.sig_step_radio = QRadioButton("Escalón"); self.sig_step_radio.setChecked(True)
        for rb in (self.sig_sine_radio, self.sig_ramp_radio, self.sig_step_radio):
            _style_radio_big(rb)

        # Senoidal
        lay.addWidget(self.sig_sine_radio); lay.addWidget(bar(2))
        sine = QGridLayout(); sine.setContentsMargins(0,0,0,0); sine.setHorizontalSpacing(10)
        sine.addWidget(lab("Amplitud", size_pt=10), 0,0)
        self.sine_amp = _sb_dec1(0.0, 10000.0, 60.0); sine.addWidget(self.sine_amp, 0,1)
        sine.addWidget(lab("Frecuencia de la onda", size_pt=10), 1,0)
        self.sine_freq = _sb_dec1(0.0, 1000.0, 0.2, step=0.1); sine.addWidget(self.sine_freq, 1,1)
        sine.addWidget(lab("Duración del experimento (s)", size_pt=10), 2,0)
        self.sine_dur = _sb_dec1(0.0, 10000.0, 20.0); sine.addWidget(self.sine_dur, 2,1)
        lay.addLayout(sine)

        # Rampa
        lay.addWidget(self.sig_ramp_radio); lay.addWidget(bar(2))
        ramp = QGridLayout(); ramp.setContentsMargins(0,0,0,0)
        ramp.addWidget(lab("Duración (s)", size_pt=10), 0,0)
        self.ramp_dur = _sb_dec1(0.0, 10000.0, 20.0); ramp.addWidget(self.ramp_dur, 0,1)
        lay.addLayout(ramp)

        # Escalones
        lay.addWidget(self.sig_step_radio); lay.addWidget(bar(2))
        step = QGridLayout(); step.setContentsMargins(0,0,0,0); step.setHorizontalSpacing(10)
        step.addWidget(lab("Amplitud", bold=True, size_pt=10), 0,1)
        step.addWidget(lab("Duración (s)", bold=True, size_pt=10), 0,2)
        self.step_amp, self.step_dur = [], []
        defaults = [(15.0,20.0),(0.0,0.0),(0.0,0.0),(0.0,0.0)]
        for i in range(4):
            step.addWidget(lab(f"Escalón {i+1}", size_pt=10), i+1, 0)
            a = _sb_dec1(0.0, 10000.0, defaults[i][0])
            d = _sb_dec1(0.0, 10000.0, defaults[i][1])
            self.step_amp.append(a); self.step_dur.append(d)
            step.addWidget(a, i+1, 1); step.addWidget(d, i+1, 2)
        lay.addLayout(step)

        root.addWidget(box)

        # Señales: bloquear/activar según selección
        for rb in (self.sig_sine_radio, self.sig_ramp_radio, self.sig_step_radio):
            rb.toggled.connect(self._update_enable)
        self._update_enable()

    # API mínima
    def get_signal_type(self) -> str:
        if self.sig_sine_radio.isChecked(): return "senoidal"
        if self.sig_ramp_radio.isChecked(): return "rampa"
        return "escalon"

    def _update_enable(self):
        t = self.get_signal_type()
        for w in (self.sine_amp, self.sine_freq, self.sine_dur):
            w.setEnabled(t == "senoidal")
        self.ramp_dur.setEnabled(t == "rampa")
        for w in (self.step_amp + self.step_dur):
            w.setEnabled(t == "escalon")
