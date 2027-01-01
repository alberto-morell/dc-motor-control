#CONTROL_MOTOR/src/gui/sections/networks_panel.py

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QGroupBox, QGridLayout, QLabel, QDoubleSpinBox,
    QPushButton, QHBoxLayout, QSizePolicy, QFrame
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

HINT = "#707070"
BORDER = "#BDBDBD"

def _lab(text, size_pt=None, bold=False, hint=False, align=None):
    lb = QLabel(text)
    f: QFont = lb.font()
    if size_pt is not None:
        f.setPointSizeF(size_pt)
    f.setBold(bold)
    lb.setFont(f)
    if hint:
        lb.setStyleSheet(f"color:{HINT};")
    if align is not None:
        lb.setAlignment(align)
    return lb

def _sb_dec3(minv, maxv, val, step=0.01, width=110):
    sb = QDoubleSpinBox()
    sb.setRange(minv, maxv)         # sin límites prácticos
    sb.setDecimals(3)
    sb.setSingleStep(step)
    sb.setValue(val)
    sb.setAlignment(Qt.AlignRight)
    sb.setButtonSymbols(QDoubleSpinBox.NoButtons)
    sb.setFixedWidth(width)
    return sb

class _Frac(QWidget):
    """Pequeño widget de fracción: (s+z)/(s+p) con línea horizontal."""
    def __init__(self, num_text: str, den_text: str, parent=None):
        super().__init__(parent)
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(2)

        self.num = QLabel(num_text); self.num.setAlignment(Qt.AlignCenter)
        self.den = QLabel(den_text); self.den.setAlignment(Qt.AlignCenter)

        # tipografía un poco más grande
        for w in (self.num, self.den):
            f = w.font(); f.setPointSizeF(max(11.0, f.pointSizeF()+1.5)); w.setFont(f)

        # línea de fracción
        line = QFrame(); line.setFrameShape(QFrame.HLine)
        line.setStyleSheet(f"color:{BORDER};")

        v.addWidget(self.num)
        v.addWidget(line)
        v.addWidget(self.den)

class NetworksPanel(QWidget):
    """
    Caja de 'Redes de adelanto y atraso':
        Título
        Fórmula: G(s) = Kc ·  (s+z)/(s+p)  en fracción real
        Fila:  Kc   p   z
               [ ] [ ] [ ]
        Botones: 'Realizar control con Redes'  y  'Parar'
    """
    startNetworksRequested = Signal()
    stopNetworksRequested  = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(8)

        grp = QGroupBox("Redes de adelanto y atraso")
        grid = QGridLayout(grp)
        grid.setContentsMargins(10, 25, 10, 10)
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(8)

        # Fórmula: "G(s) = Kc ·" + fracción (s+z)/(s+p)
        formula_row = QHBoxLayout()
        formula_row.setContentsMargins(0, 0, 0, 0)
        formula_row.setSpacing(8)

        left_txt = QLabel('G(s) = <i>K<sub>c</sub></i> ·')
        left_txt.setTextFormat(Qt.RichText)
        f = left_txt.font(); f.setPointSizeF(max(11.0, f.pointSizeF()+1.5)); left_txt.setFont(f)

        frac = _Frac("s + <i>z</i>", "s + <i>p</i>")  # usa HTML básico en etiquetas

        formula_row.addStretch(1)
        formula_row.addWidget(left_txt, 0, Qt.AlignVCenter)
        formula_row.addWidget(frac, 0, Qt.AlignVCenter)
        formula_row.addStretch(1)

        grid.addLayout(formula_row, 0, 0, 1, 3)

        # Etiquetas Kc, p, z
        grid.addWidget(_lab("Kc", bold=True), 1, 0)
        grid.addWidget(_lab("p",  bold=True), 1, 1)
        grid.addWidget(_lab("z",  bold=True), 1, 2)

        # Spinners
        self.kc = _sb_dec3(-1e9, 1e9, 0.80, width=100)
        self.p  = _sb_dec3(-1e9, 1e9, 0.80, step=0.01, width=100)
        self.z  = _sb_dec3(-1e9, 1e9, 0.80, step=0.01, width=100)

        grid.addWidget(self.kc, 2, 0)
        grid.addWidget(self.p,  2, 1)
        grid.addWidget(self.z,  2, 2)

        # Botones (mismo estilo/tamaño que en Ganancias)
        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 6, 0, 0)
        btn_row.setSpacing(8)

        self.btn_start_nets = QPushButton("Realizar control con Redes")
        self.btn_stop_nets  = QPushButton("Parar")
        self.btn_stop_nets.setEnabled(False)

        self.btn_start_nets.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.btn_stop_nets.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        for b in (self.btn_start_nets, self.btn_stop_nets):
            fb = b.font(); fb.setBold(True); fb.setPointSizeF(max(8.0, fb.pointSizeF()+2.0)); b.setFont(fb)

        btn_row.addWidget(self.btn_start_nets, 2)
        btn_row.addWidget(self.btn_stop_nets, 1)

        grid.addLayout(btn_row, 3, 0, 1, 3)

        # Señales
        self.btn_start_nets.clicked.connect(self.startNetworksRequested.emit)
        self.btn_stop_nets.clicked.connect(self.stopNetworksRequested.emit)

        root.addWidget(grp)

    # API
    def get_network_params(self):
        return float(self.kc.value()), float(self.p.value()), float(self.z.value())

    def set_running(self, running: bool):
        """Para que el controlador pueda sincronizar habilitado/disabled como en PID."""
        self.btn_start_nets.setEnabled(not running)
        self.btn_stop_nets.setEnabled(running)
        # si quieres bloquear inputs mientras corre:
        for w in (self.kc, self.p, self.z):
            w.setEnabled(not running)
