# IDENTIFICAR_MOTOR/src/gui/sections/vars_box.py

from PySide6.QtWidgets import QWidget, QVBoxLayout, QGridLayout, QFrame
from PySide6.QtCore import Qt
from ..styles import lab, HINT

class VarsBox(QWidget):
    """Columna derecha: UN único recuadro gris que engloba todo (sin bordes internos)."""
    def __init__(self, parent=None):
        super().__init__(parent)
        root = QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        root.setSpacing(0)

        box = QFrame(); box.setObjectName("varsBox")
        box_l = QVBoxLayout(box)
        box_l.setContentsMargins(12,10,12,10)
        box_l.setSpacing(10)

        # Estilos: borde SOLO en #varsBox; dentro nada de bordes/líneas
        box.setStyleSheet("""
            #varsBox { background: #F3F3F3; border: 2px solid #BDBDBD; border-radius: 10px; }
            #varsBox QLabel, #varsBox QFrame, #varsBox QGroupBox { background: transparent; border: none; }
        """)

        box_l.addWidget(lab("Variables guardadas", bold=True, size_pt=11), 0, Qt.AlignLeft)

        # 2x2 etiquetas, sin negrita y sin líneas
        grid = QGridLayout()
        grid.setContentsMargins(0,0,0,0)
        grid.setHorizontalSpacing(40)
        grid.setVerticalSpacing(6)
        grid.addWidget(lab("Entrada",  size_pt=10), 0, 0, alignment=Qt.AlignLeft)
        grid.addWidget(lab("Posición", size_pt=10), 0, 1, alignment=Qt.AlignLeft)
        grid.addWidget(lab("Velocidad",size_pt=10), 1, 0, alignment=Qt.AlignLeft)
        grid.addWidget(lab("Tiempo",   size_pt=10), 1, 1, alignment=Qt.AlignLeft)
        box_l.addLayout(grid)

        # Línea de convenio (tamaño normal)
        self.preview = lab("data_experimento = (entrada, posicion, velocidad, tiempo)",
                           size_pt=10, color=HINT, align=Qt.AlignLeft)
        box_l.addWidget(self.preview)

        root.addWidget(box)

        # Etiquetas ocultas solo para compatibilidad con set_saved_variables
        self._val_entrada   = lab("", size_pt=10); self._val_entrada.hide()
        self._val_posicion  = lab("", size_pt=10); self._val_posicion.hide()
        self._val_velocidad = lab("", size_pt=10); self._val_velocidad.hide()
        self._val_tiempo    = lab("", size_pt=10); self._val_tiempo.hide()

    # API de compatibilidad (por si tu main.py actualiza resúmenes internos)
    def set_saved_variables(self, entrada=None, posicion=None, velocidad=None, tiempo=None):
        if entrada  is not None: self._val_entrada.setText(str(entrada))
        if posicion is not None: self._val_posicion.setText(str(posicion))
        if velocidad is not None: self._val_velocidad.setText(str(velocidad))
        if tiempo   is not None: self._val_tiempo.setText(str(tiempo))
