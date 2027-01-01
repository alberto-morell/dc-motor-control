#CONTROL_MOTOR/src/gui/sections/vars_box.py

from PySide6.QtWidgets import QGroupBox, QWidget, QGridLayout, QLabel, QSpacerItem, QSizePolicy
from PySide6.QtGui import QFont
from PySide6.QtCore import Qt

def _lab(text, bold=False, size_pt=None):
    lb = QLabel(text)
    f: QFont = lb.font()
    if size_pt is not None: f.setPointSizeF(size_pt)
    f.setBold(bold)
    lb.setFont(f)
    return lb

class VarsBox(QGroupBox):
    """
    'Variables guardadas' sin líneas ni separadores. Margen inferior generoso.
    Muestra solo texto informativo: Entrada/Posición/Velocidad/Tiempo.
    """
    def __init__(self, parent: QWidget | None = None):
        super().__init__("Variables guardadas")
        lay = QGridLayout(self)
        lay.setContentsMargins(16, 25, 22, 32)  # margen inferior grande
        lay.setHorizontalSpacing(22)
        lay.setVerticalSpacing(12)

        self.lbl_entrada   = _lab("Entrada")
        self.lbl_posicion  = _lab("Posición")
        self.lbl_velocidad = _lab("Velocidad")
        self.lbl_tiempo    = _lab("Tiempo")

        lay.addWidget(self.lbl_entrada,   0, 0, alignment=Qt.AlignLeft)
        lay.addWidget(self.lbl_posicion,  0, 1, alignment=Qt.AlignLeft)
        lay.addWidget(self.lbl_velocidad, 1, 0, alignment=Qt.AlignLeft)
        lay.addWidget(self.lbl_tiempo,    1, 1, alignment=Qt.AlignLeft)

        # colchón inferior
        lay.addItem(QSpacerItem(0, 24, QSizePolicy.Minimum, QSizePolicy.Expanding), 2, 0, 1, 2)

    # API para que el controlador actualice los textos
    def set_saved_variables(self, entrada=None, posicion=None, velocidad=None, tiempo=None):
        if entrada   is not None: self.lbl_entrada.setText(f"Entrada: {entrada}")
        if posicion  is not None: self.lbl_posicion.setText(f"Posición: {posicion}")
        if velocidad is not None: self.lbl_velocidad.setText(f"Velocidad: {velocidad}")
        if tiempo    is not None: self.lbl_tiempo.setText(f"Tiempo: {tiempo}")
