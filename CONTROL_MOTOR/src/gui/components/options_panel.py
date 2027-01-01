# CONTROL_MOTOR/src/gui/components/options_panel.py

from PySide6.QtWidgets import QGroupBox, QVBoxLayout, QCheckBox, QLabel, QWidget
from PySide6.QtCore import Signal, Qt

class OptionsPanel(QGroupBox):
    advancedRequested = Signal()

    def __init__(self, parent: QWidget | None = None, open_scilab_default: bool = False, align_left_link: bool = True):
        super().__init__("Opciones")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(10, 25, 10, 10)
        lay.setSpacing(6)

        self.chk_open_scilab = QCheckBox("Abrir Scilab/Xcos para validar modelo")
        self.chk_open_scilab.setChecked(bool(open_scilab_default))

        # Textos actualizados
        self.chk_plot_vel = QCheckBox("Velocidad / Tiempo")
        self.chk_plot_vel.setChecked(True)

        self.chk_plot_pos = QCheckBox("Posición / Tiempo")
        self.chk_plot_pos.setChecked(False)

        self.link_adv = QLabel('<a href="#" style="color:#1a73e8; text-decoration:underline;">Configuración avanzada</a>')
        self.link_adv.setTextFormat(Qt.RichText)
        self.link_adv.setTextInteractionFlags(Qt.TextBrowserInteraction)
        self.link_adv.setOpenExternalLinks(False)
        self.link_adv.linkActivated.connect(lambda _url=None: self.advancedRequested.emit())

        lay.addWidget(self.chk_open_scilab)
        lay.addWidget(self.chk_plot_vel)
        lay.addWidget(self.chk_plot_pos)
        lay.addWidget(self.link_adv, 0, Qt.AlignLeft if align_left_link else Qt.AlignRight)

    def open_scilab_requested(self) -> bool:
        return self.chk_open_scilab.isChecked()

    def plot_velocity_requested(self) -> bool:
        return self.chk_plot_vel.isChecked()

    def plot_position_requested(self) -> bool:
        return self.chk_plot_pos.isChecked()
