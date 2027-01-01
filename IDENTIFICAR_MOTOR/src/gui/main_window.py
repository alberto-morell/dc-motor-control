# IDENTIFICAR_MOTOR/src/gui/main_window.py
from pathlib import Path
import sys

# === Imports de "shared" sin warnings del editor ===
# 1) Añadimos la RAÍZ del proyecto (no shared/src) para poder usar imports de paquete:
PROJECT_ROOT = Path(__file__).resolve().parents[3]  # .../PROYECTO_RAIZ
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# 2) Intento #1 (preferido): imports de paquete -> el editor los resuelve bien
try:
    from shared.src.config import get_config
    from shared.src.advanced_config import AdvancedConfigDialog
except Exception:
    # 3) Fallback a prueba de bombas si por cualquier motivo falla lo anterior:
    SHARED_SRC = PROJECT_ROOT / "shared" / "src"
    if str(SHARED_SRC) not in sys.path:
        sys.path.insert(0, str(SHARED_SRC))
    from config import get_config           # import plano (funciona en ejecución)
    from advanced_config import AdvancedConfigDialog

# --- a partir de aquí, tus imports PySide6 y locales ---
from PySide6.QtWidgets import (
    QWidget, QLabel, QHBoxLayout, QVBoxLayout, QGridLayout,
    QDoubleSpinBox, QPushButton, QCheckBox, QFrame, QRadioButton,
    QSizePolicy, QApplication, QSpacerItem, QButtonGroup
)
from PySide6.QtCore import Qt

from .styles import lab, BORDER, HINT
from .sections.signals_panel import SignalsPanel
from .sections.vars_box import VarsBox
from .components.header_bar import HeaderBar
from .components.options_panel import OptionsPanel


# Códigos de salida coordinados con el LAUNCHER
EXIT_BACK = 42
EXIT_HARD_CLOSE = 99


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("IDENTIFICAR MOTOR")
        self.setMinimumWidth(820)

        # Config compartida
        self.cfg = get_config()
        self._ui_scale = self.cfg.get_scale()
        self._scilab_path = self.cfg.get_scilab_path()
        self._xcos_path = self.cfg.get_xcos_path()
        self._arduino_port = self.cfg.get_arduino_port()
        self._ppr = self.cfg.get_ppr()
        self.cfg.settingsChanged.connect(self._on_settings_changed)

        root = QVBoxLayout(self)
        root.setSpacing(8)
        root.setContentsMargins(8, 8, 8, 8)

        # ===== Header (componente) =====
        self.header = HeaderBar(self)
        self.header.backPressed.connect(lambda: QApplication.exit(EXIT_BACK))
        root.addWidget(self.header)

        # Separador
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setStyleSheet(f"color:{BORDER}")
        root.addWidget(line)

        # ===== Botonera de modalidad (arriba, grande) =====
        mode_row = QHBoxLayout()
        mode_row.setContentsMargins(0, 0, 0, 0)
        mode_row.setSpacing(10)

        self.btn_open_loop = QPushButton("Lazo control abierto")
        self.btn_identification = QPushButton("Identificación")

        # Hacerlos "toggle" y exclusivos
        for b in (self.btn_open_loop, self.btn_identification):
            b.setCheckable(True)
            f = b.font()
            f.setBold(True)
            f.setPointSizeF(max(10.0, f.pointSizeF() + 3.0))
            b.setFont(f)
            b.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            b.setToolTip("Selecciona la modalidad de identificación")

        # Exclusividad mediante QButtonGroup
        self.mode_group = QButtonGroup(self)
        self.mode_group.setExclusive(True)
        self.mode_group.addButton(self.btn_open_loop, 1)  # id=1 -> usa LUT
        self.mode_group.addButton(self.btn_identification, 0) # id=0 -> sin LUT

        # Default mode: open-loop control (uses the LUT)
        self.btn_open_loop.setChecked(True)

        mode_row.addWidget(self.btn_open_loop)
        mode_row.addWidget(self.btn_identification)
        root.addLayout(mode_row)

        # ===== Ts =====
        ts_row = QHBoxLayout()
        ts_row.setContentsMargins(0, 0, 0, 0)
        ts_row.addStretch(1)
        ts_row.addWidget(QLabel("Periodo de muestreo (seg.):"))
        self.Ts_input = QDoubleSpinBox()
        self.Ts_input.setRange(0.01, 1.00)
        self.Ts_input.setDecimals(2)
        self.Ts_input.setSingleStep(0.01)
        self.Ts_input.setValue(0.02)
        self.Ts_input.setAlignment(Qt.AlignRight)
        self.Ts_input.setFixedWidth(80)
        ts_row.addWidget(self.Ts_input)
        ts_row.addWidget(lab("(mín 0,02)", size_pt=9, color=HINT))
        root.addLayout(ts_row)

        # ===== Body (2 columnas) =====
        body = QGridLayout()
        body.setHorizontalSpacing(16)
        body.setVerticalSpacing(8)
        body.setContentsMargins(0, 0, 0, 0)

        # IZQ: señales
        self.signals_panel = SignalsPanel(self)
        body.addWidget(self.signals_panel, 0, 0, alignment=Qt.AlignTop)

        # DCHA: Vars + spacer + OptionsPanel
        right_col = QVBoxLayout()
        right_col.setContentsMargins(0, 0, 0, 0)
        right_col.setSpacing(10)

        self.vars_box = VarsBox(self)
        right_col.addWidget(self.vars_box, 0, Qt.AlignTop)

        # Empuja opciones hacia abajo
        right_col.addItem(QSpacerItem(0, 0, QSizePolicy.Minimum, QSizePolicy.Expanding))

        self.options = OptionsPanel(self)
        self.options.advancedRequested.connect(self._open_advanced_config)
        right_col.addWidget(self.options, 0, Qt.AlignBottom)

        body.addLayout(right_col, 0, 1, alignment=Qt.AlignTop)
        root.addLayout(body)

        # ===== Botones =====
        btn_row = QHBoxLayout()
        self.start_button = QPushButton("REALIZAR IDENTIFICACIÓN")
        self.stop_button = QPushButton("Parar")
        self.stop_button.setEnabled(False)

        for b in (self.start_button, self.stop_button):
            fb = b.font()
            fb.setBold(True)
            fb.setPointSizeF(max(8.0, fb.pointSizeF() + 2.0))
            b.setFont(fb)

        self.start_button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        btn_row.addWidget(self.start_button, 3)
        btn_row.addWidget(self.stop_button, 1)
        root.addLayout(btn_row)

        # ===== Estado =====
        status = QGridLayout()
        self.remaining_label = lab("Tiempo restante experimento: ... seg", size_pt=10)
        self.remaining_label.setStyleSheet("background: rgba(0,0,0,0.05); padding:4px;")
        self.vel_label = lab("Velocidad: ω = ... rad/seg", size_pt=10)
        status.addWidget(self.remaining_label, 0, 0, 1, 2)
        status.addWidget(self.vel_label, 0, 2)
        root.addLayout(status)

        # Estilos globales
        self.setStyleSheet(f"""
            QGroupBox {{
                border: 2px solid {BORDER};
                border-radius: 8px;
                margin: 0px;
                padding: 0px;
            }}
            QPushButton {{
                padding: 10px 14px;
                border: 2px solid {BORDER};
                border-radius: 6px;
            }}
            /* Estados para la botonera de modalidad */
            QPushButton:checked {{
                background: #DAD6F2; /* leve highlight morado */
                border-color: #3B2C7C;
            }}
            QPushButton:hover {{ border-color: #3B2C7C; }}
            QPushButton:enabled {{ background: #EFEFEF; }}
            QPushButton:disabled {{ background: #E0E0E0; color: #9A9A9A; }}
            QDoubleSpinBox, QSpinBox, QLineEdit {{ padding: 2px 6px; }}
            QToolButton {{ padding: 4px; }}
        """)

        # === aplicar escala inicial desde config compartida ===
        self._apply_scale(self._ui_scale)
        self.header.set_scale(self._ui_scale)

        # Diálogo avanzado (se crea on-demand)
        self._adv_dialog: AdvancedConfigDialog | None = None

    # ===== API que usa tu main.py =====
    def get_signal_type(self) -> str:
        return self.signals_panel.get_signal_type()

    def open_scilab_requested(self) -> bool:
        return self.options.open_scilab_requested()

    def plot_velocity_requested(self) -> bool:
        return self.options.plot_velocity_requested()

    def plot_position_requested(self) -> bool:
        return self.options.plot_position_requested()

    def get_scilab_path(self) -> str:
        return self._scilab_path

    def get_xcos_path(self) -> str:
        return self._xcos_path

    def get_arduino_port(self) -> str:
        return self._arduino_port

    def get_ppr(self) -> int:
        return self._ppr

    # === Saber qué modalidad está seleccionada ===
    def use_lut_selected(self) -> bool:
        """True when open-loop control (LUT) is selected."""
        return self.mode_group.checkedId() == 1

    def get_ident_variant(self) -> tuple[str, bool]:
        """
        Devuelve (nombre_visible, usa_lut).
        nombre_visible: 'Lazo control abierto' | 'Ganancia del sistema'
        """
        if self.use_lut_selected():
            return ("Lazo control abierto", True)
        else:
            return ("Ganancia del sistema", False)

    def set_saved_variables(self, entrada=None, posicion=None, velocidad=None, tiempo=None):
        self.vars_box.set_saved_variables(entrada, posicion, velocidad, tiempo)

    def set_running(self, running: bool):
        for w in self.findChildren(QDoubleSpinBox):
            w.setEnabled(not running)
        for w in self.findChildren(QRadioButton):
            w.setEnabled(not running)
        # Los checks se pueden seguir cambiando durante ejecución si lo deseas
        self.start_button.setEnabled(not running)
        self.stop_button.setEnabled(running)
        # Bloquea también la selección de modalidad mientras corre
        for b in (self.btn_open_loop, self.btn_identification):
            b.setEnabled(not running)

    def set_status(self, txt: str):
        self.remaining_label.setText(txt)

    def set_omega(self, w: float):
        self.vel_label.setText(f"Velocidad: ω = {w:0.2f} rad/seg")

    def set_remaining(self, seconds_left: float):
        self.remaining_label.setText(f"Tiempo restante experimento: {int(max(0, seconds_left))} seg")

    # ===== Cierre (coordinado con launcher) =====
    def closeEvent(self, event):
        QApplication.exit(EXIT_HARD_CLOSE)
        event.accept()

    # ===== Configuración avanzada =====
    def _open_advanced_config(self):
        if self._adv_dialog is None:
            self._adv_dialog = AdvancedConfigDialog(self)
            # opcional: reaccionar inmediatamente al aplicar (aunque settingsChanged ya nos avisa)
            self._adv_dialog.applied.connect(lambda _: None)
        self._adv_dialog.show()
        self._adv_dialog.raise_()
        self._adv_dialog.activateWindow()

    def _on_settings_changed(self, snap: dict):
        """Se llama cuando cambia cualquier ajuste desde el ConfigManager compartido."""
        self._ui_scale = snap.get("scale", self._ui_scale)
        self._scilab_path = snap.get("scilab_path", self._scilab_path)
        self._xcos_path = snap.get("xcos_path", self._xcos_path)
        self._arduino_port = snap.get("arduino_port", self._arduino_port)
        self._ppr = snap.get("ppr", self._ppr)

        self._apply_scale(self._ui_scale)
        self.header.set_scale(self._ui_scale)

    # ===== Escalado UI =====
    def _apply_scale(self, mode: str):
        self._ui_scale = mode
        add_pt = {"pequeno": 0.0, "intermedio": 2.0, "grande": 4.0}[mode]

        for w in self.findChildren(QWidget):
            f = w.font()
            base = w.property("_base_pt")
            current = f.pointSizeF()
            if base is None or base <= 0:
                base = current if current > 0 else 10.0
                w.setProperty("_base_pt", base)
            if base > 0:
                f.setPointSizeF(base + add_pt)
                w.setFont(f)
