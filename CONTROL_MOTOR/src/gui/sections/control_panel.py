#CONTROL_MOTOR/src/gui/sections/control_panel.py

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QGroupBox, QRadioButton, QGridLayout, QDoubleSpinBox,
    QLabel, QHBoxLayout, QPushButton, QSizePolicy
)
from PySide6.QtGui import QFont
from PySide6.QtCore import Qt, Signal

HINT = "#707070"

def _lab(text, size_pt=None, hint=False, bold=False, align=None):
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
    sb.setRange(minv, maxv)      # práctico “sin límites”
    sb.setDecimals(3)
    sb.setSingleStep(step)
    sb.setValue(val)
    sb.setAlignment(Qt.AlignRight)
    sb.setButtonSymbols(QDoubleSpinBox.NoButtons)
    sb.setFixedWidth(width)
    return sb

def _style_radio_big(rb, inc=1.2):
    f = rb.font()
    f.setBold(True)
    f.setPointSizeF(max(9.0, f.pointSizeF()+inc))
    rb.setFont(f)

class ControlPanel(QWidget):
    """
    Posición/Velocidad + 'Ganancias del controlador' (2 filas):
        Kp      Ki      Kd
        [ ]     [ ]     [ ]

    Botones 'Realizar CONTROL PID' y 'Parar' DENTRO del grupo de ganancias,
    justo debajo de las cajas, ocupando el ancho de esa caja.
    """
    startRequested = Signal()
    stopRequested  = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(8)

        # ----- Modo (sin título "Modo") -----
        grp_mode = QGroupBox("")
        lm = QVBoxLayout(grp_mode)
        lm.setContentsMargins(10, 10, 10, 8)
        lm.setSpacing(4)

        self.rb_pos = QRadioButton("Control Posición (θ)")
        self.rb_vel = QRadioButton("Control Velocidad (ω)")
        self.rb_vel.setChecked(True)
        for rb in (self.rb_pos, self.rb_vel):
            _style_radio_big(rb, inc=1.0)

        lm.addWidget(self.rb_pos)
        lm.addWidget(self.rb_vel)
        root.addWidget(grp_mode)

        # ----- Ganancias (con botones dentro) -----
        grp_g = QGroupBox("Ganancias del controlador")
        gg = QGridLayout(grp_g)
        gg.setContentsMargins(10, 25, 10, 10)
        gg.setHorizontalSpacing(12)
        gg.setVerticalSpacing(6)

        # Fila 0: etiquetas
        gg.addWidget(_lab("Kp", bold=True), 0, 0)
        gg.addWidget(_lab("Ki", bold=True), 0, 1)
        gg.addWidget(_lab("Kd", bold=True), 0, 2)

        # Fila 1: cajas
        self.kp = _sb_dec3(-1e9, 1e9, 0.80, width=100)
        self.ki = _sb_dec3(-1e9, 1e9, 0.70, step=0.01, width=100)
        self.kd = _sb_dec3(-1e9, 1e9, 0.40, step=0.01, width=100)
        gg.addWidget(self.kp, 1, 0)
        gg.addWidget(self.ki, 1, 1)
        gg.addWidget(self.kd, 1, 2)

        # Fila 2: botones (ocupan el ancho del grupo)
        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(0, 6, 0, 0)
        btn_row.setSpacing(8)

        self.start_button = QPushButton("Realizar Control PID")
        self.stop_button  = QPushButton("Parar")
        self.stop_button.setEnabled(False)

        # Tamaño proporcional al ancho del grupo
        self.start_button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.stop_button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        # Tipografía
        for b in (self.start_button, self.stop_button):
            fb = b.font()
            fb.setBold(True)
            fb.setPointSizeF(max(8.0, fb.pointSizeF()+2.0))
            b.setFont(fb)

        btn_row.addWidget(self.start_button, 2)  # más grande
        btn_row.addWidget(self.stop_button, 1)

        # Inserta la fila de botones en la celda que ocupa las 3 columnas
        gg.addLayout(btn_row, 2, 0, 1, 3)

        # Conexiones propias
        self.start_button.clicked.connect(self.startRequested.emit)
        self.stop_button.clicked.connect(self.stopRequested.emit)

        root.addWidget(grp_g)

    # === API ===
    def get_mode(self) -> str:
        return "velocidad" if self.rb_vel.isChecked() else "posicion"

    def get_controller_type(self) -> str:
        return "PID"  # compatibilidad

    def get_gains(self):
        return float(self.kp.value()), float(self.ki.value()), float(self.kd.value())
