# IDENTIFICAR_MOTOR/src/gui/components/options_panel.py
from PySide6.QtWidgets import QWidget, QVBoxLayout, QCheckBox, QLabel
from PySide6.QtCore import Qt, Signal

class OptionsPanel(QWidget):
    advancedRequested = Signal()  # <- señal para abrir la configuración avanzada

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(6)

        # Checks superiores
        self.chk_plot_vel = QCheckBox("Gráfica Velocidad / Tiempo")
        self.chk_plot_pos = QCheckBox("Gráfica Posición / Tiempo")
        lay.addWidget(self.chk_plot_vel)
        lay.addWidget(self.chk_plot_pos)

        # Check Scilab/Xcos (inferior)
        self.open_scilab_chk = QCheckBox("Abrir Scilab/Xcos para validar modelo")
        lay.addWidget(self.open_scilab_chk)

        # Texto “hipervínculo” -> clicable
        self.adv_label = QLabel('<a href="#">Configuración avanzada de la GUI</a>')
        self.adv_label.setStyleSheet("color:#1F2F8A;")
        self.adv_label.setTextFormat(Qt.RichText)
        self.adv_label.setTextInteractionFlags(Qt.TextBrowserInteraction)
        self.adv_label.setOpenExternalLinks(False)
        self.adv_label.linkActivated.connect(lambda _: self.advancedRequested.emit())
        self.adv_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        lay.addWidget(self.adv_label)

    # API
    def plot_velocity_requested(self) -> bool:
        return self.chk_plot_vel.isChecked()

    def plot_position_requested(self) -> bool:
        return self.chk_plot_pos.isChecked()

    def open_scilab_requested(self) -> bool:
        return self.open_scilab_chk.isChecked()
