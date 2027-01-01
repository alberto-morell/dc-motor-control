from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QRadioButton,
    QPushButton, QWidget, QCheckBox
)
from PySide6.QtCore import Signal

class AdvancedConfigDialog(QDialog):
    """
    Configuración Avanzada (local):
      - Escala UI
      - Filtro de velocidad (EMA/Hampel) -> filter_enabled
      - Compatibilidad de ganancias (PPR/Ts) -> compat_enabled
    Emite 'applied' con snapshot:
      {'scale': 'pequeno'|'intermedio'|'grande',
       'filter_enabled': bool,
       'compat_enabled': bool}
    """
    applied = Signal(dict)

    def __init__(self, parent: QWidget | None = None, init_filter=True, init_compat=False):
        super().__init__(parent)
        self.setWindowTitle("Configuración avanzada")
        lay = QVBoxLayout(self)

        # Escala
        lay.addWidget(QLabel("Tamaño de la interfaz"))
        row = QHBoxLayout()
        self.rb_small = QRadioButton("Pequeño")
        self.rb_mid   = QRadioButton("Intermedio")
        self.rb_large = QRadioButton("Grande")
        self.rb_mid.setChecked(True)
        row.addWidget(self.rb_small); row.addWidget(self.rb_mid); row.addWidget(self.rb_large)
        lay.addLayout(row)

        # Toggles
        self.chk_filter = QCheckBox("Filtrar velocidad (EMA/Hampel)")
        self.chk_filter.setChecked(bool(init_filter))
        self.chk_compat = QCheckBox("Compatibilidad de ganancias (PPR/Ts mapping)")
        self.chk_compat.setChecked(bool(init_compat))
        lay.addWidget(self.chk_filter)
        lay.addWidget(self.chk_compat)

        # Botones
        btns = QHBoxLayout()
        ok = QPushButton("Aplicar"); cancel = QPushButton("Cerrar")
        btns.addWidget(ok); btns.addWidget(cancel)
        lay.addLayout(btns)

        ok.clicked.connect(self._apply_and_close)
        cancel.clicked.connect(self.close)

    def _apply_and_close(self):
        if self.rb_large.isChecked(): scale = "grande"
        elif self.rb_small.isChecked(): scale = "pequeno"
        else: scale = "intermedio"
        snap = {
            "scale": scale,
            "filter_enabled": self.chk_filter.isChecked(),
            "compat_enabled": self.chk_compat.isChecked(),
        }
        self.applied.emit(snap)
        self.close()
