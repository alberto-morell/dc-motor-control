# CONTROL_MOTOR/src/gui/main_window.py

from pathlib import Path
import sys
from PySide6.QtWidgets import (
    QWidget, QLabel, QPushButton, QDoubleSpinBox,
    QFrame, QVBoxLayout, QHBoxLayout, QGridLayout, QSizePolicy, QSpacerItem, QToolButton, QApplication
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

EXIT_BACK = 42

# === Acceso a shared/config (opcional) ===
PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
try:
    from shared.src.config import get_config
except Exception:
    def get_config(): return {}

# === Imports ABSOLUTOS de partes de la GUI ===
# Si tienes HeaderBar propio:
try:
    from CONTROL_MOTOR.src.gui.components.header_bar import HeaderBar   # opcional
    HAVE_HEADER = True
except Exception:
    HAVE_HEADER = False

from CONTROL_MOTOR.src.gui.sections.signals_panel import SignalsPanel
from CONTROL_MOTOR.src.gui.sections.control_panel import ControlPanel
from CONTROL_MOTOR.src.gui.sections.vars_box import VarsBox
from CONTROL_MOTOR.src.gui.sections.networks_panel import NetworksPanel
from CONTROL_MOTOR.src.gui.components.options_panel import OptionsPanel

PURPLE = "#3B2C7C"
BORDER = "#BDBDBD"
HINT   = "#707070"

def lab(text, bold=False, size_pt=None, color=None, align=None):
    lb = QLabel(text)
    f: QFont = lb.font()
    if size_pt is not None: f.setPointSizeF(size_pt)
    f.setBold(bold)
    lb.setFont(f)
    if color: lb.setStyleSheet(f"color:{color};")
    if align is not None: lb.setAlignment(align)
    return lb

def _pull(cfg, key: str, default=None):
    """Obtiene cfg[key] robusto para dict / atributos / getters get_*()."""
    # 1) dict-like
    try:
        return cfg.get(key, default)  # type: ignore[attr-defined]
    except Exception:
        pass
    # 2) atributo directo (no callable)
    try:
        val = getattr(cfg, key)
        if not callable(val):
            return val
    except Exception:
        pass
    # 3) getter get_<key>()
    try:
        getter = getattr(cfg, f"get_{key}")
        if callable(getter):
            return getter()
    except Exception:
        pass
    return default


class MainWindow(QWidget):
    backRequested = Signal()   # Señal pública para el botón Back

    def __init__(self):
        super().__init__()
        self.setWindowTitle("CONTROL MOTOR")
        self.setMinimumWidth(980)
        self._ui_scale = "intermedio"  # escala por defecto
        self._build()

    # Para conectar el botón BACK desde main.py
    def bind_back(self, slot):
        self.backRequested.connect(slot)

    def _build(self):
        cfg = get_config()
        init_Ts   = float(_pull(cfg, "Ts", 0.02))
        init_open = bool(_pull(cfg, "open_scilab_xcos", False))

        root = QVBoxLayout(self)
        root.setSpacing(10)
        root.setContentsMargins(10, 10, 10, 10)

        # ===== HEADER (BACK + título centrado) =====
        if HAVE_HEADER:
            self.header = HeaderBar(self, right_title="CONTROL MOTOR")

            # 1) Emitir señal interna por si alguien la usa
            try:
                self.header.backPressed.connect(self.backRequested.emit)
            except Exception:
                pass

            # 2) Garantizar que el botón BACK cierra con el código que espera el launcher
            try:
                self.header.backPressed.connect(lambda: QApplication.exit(EXIT_BACK))
            except Exception:
                pass

            root.addWidget(self.header)

        else:
            top_row = QHBoxLayout(); top_row.setContentsMargins(0,0,0,0); top_row.setSpacing(6)
            self.btn_back = QToolButton(self)
            self.btn_back.setText("←")
            self.btn_back.setToolTip("Volver")
            self.btn_back.setAutoRaise(True)  # sin recuadro
            self.btn_back.setFixedSize(40, 40)
            self.btn_back.clicked.connect(self.backRequested.emit)

            title = lab("CONTROL MOTOR", bold=True, size_pt=16, align=Qt.AlignCenter)

            left_box  = QHBoxLayout(); left_box.addWidget(self.btn_back); left_box.addStretch(1)
            right_box = QHBoxLayout(); right_box.addStretch(1)

            top_row.addLayout(left_box, 1)
            top_row.addWidget(title, 2)
            top_row.addLayout(right_box, 1)

            row_wrap = QVBoxLayout()
            row_wrap.addLayout(top_row)
            root.addLayout(row_wrap)

        # Separador
        sep = QFrame(); sep.setFrameShape(QFrame.HLine); sep.setStyleSheet(f"color:{BORDER}")
        root.addWidget(sep)

        # ===== Fila Ts =====
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0); top.setSpacing(6)
        top.addItem(QSpacerItem(0, 0, QSizePolicy.Expanding, QSizePolicy.Minimum))
        top.addWidget(lab("Periodo de muestreo (seg.):"))
        self.ts = QDoubleSpinBox()
        self.ts.setDecimals(3); self.ts.setSingleStep(0.01); self.ts.setRange(0.001, 1.000)
        self.ts.setValue(init_Ts); self.ts.setAlignment(Qt.AlignRight); self.ts.setFixedWidth(100)
        top.addWidget(self.ts)
        top.addWidget(lab("(mín 0,01)", size_pt=9, color=HINT))
        root.addLayout(top)

        # ===== Body: 2 columnas =====
        body = QGridLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setHorizontalSpacing(16)
        body.setVerticalSpacing(10)

        # IZQ: Señal de referencia
        left = QVBoxLayout(); left.setContentsMargins(0, 0, 0, 0); left.setSpacing(6)
        left.addWidget(lab("Señal de referencia", bold=True, size_pt=11))
        self.signals_panel = SignalsPanel(self)
        left.addWidget(self.signals_panel, 0, Qt.AlignTop)
        body.addLayout(left, 0, 0, alignment=Qt.AlignTop)

        # DCHA: Control + Vars + Redes
        right_grid = QGridLayout()
        right_grid.setContentsMargins(0, 0, 0, 0)
        right_grid.setHorizontalSpacing(14)
        right_grid.setVerticalSpacing(10)

        self.control_panel   = ControlPanel(self)     # Kp,Ki,Kd + Start/Stop PID
        self.vars_box        = VarsBox(self)          # Entrada/Posición/Velocidad/Tiempo
        self.networks_panel  = NetworksPanel(self)    # Redes + Start/Stop Redes

        right_grid.addWidget(lab("Tipo de Control", bold=True, size_pt=11), 0, 0, alignment=Qt.AlignTop)
        right_grid.addWidget(self.control_panel,   1, 0, alignment=Qt.AlignTop)
        right_grid.addWidget(self.vars_box,        1, 1, alignment=Qt.AlignTop)
        right_grid.addWidget(self.networks_panel,  2, 0, 1, 1, alignment=Qt.AlignTop)

        body.addLayout(right_grid, 0, 1, alignment=Qt.AlignTop)
        root.addLayout(body)

        # ===== Opciones + Estado a la derecha =====
        options_row = QHBoxLayout()
        options_row.setContentsMargins(0, 0, 0, 0); options_row.setSpacing(12)

        self.options = OptionsPanel(self, open_scilab_default=bool(init_open), align_left_link=True)
        self.options.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)

        status_col = QVBoxLayout()
        status_col.setContentsMargins(0, 0, 0, 0); status_col.setSpacing(4)

        self.remaining_label = lab("Tiempo restante experimento: ... seg", size_pt=10, align=Qt.AlignRight)
        self.remaining_label.setStyleSheet("background: rgba(0,0,0,0.05); padding:4px;")
        self.vel_label = lab("Velocidad: ω = ... rad/seg", size_pt=10, align=Qt.AlignRight)
        self.pos_label = lab("Posición: θ = ... rads",    size_pt=10, align=Qt.AlignRight)

        status_col.addWidget(self.remaining_label, 0, Qt.AlignRight)
        status_col.addWidget(self.vel_label,       0, Qt.AlignRight)
        status_col.addWidget(self.pos_label,       0, Qt.AlignRight)

        options_row.addWidget(self.options, 3)   # 60%
        options_row.addLayout(status_col, 2)     # 40%

        root.addLayout(options_row)

        # ===== Estilos =====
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
            QPushButton:hover {{ border-color: {PURPLE}; }}
            QPushButton:enabled {{ background: #EFEFEF; }}
            QPushButton:disabled {{ background: #E0E0E0; color: #9A9A9A; }}
            QDoubleSpinBox {{ padding: 2px 6px; }}
        """)

        # Exponer botones para main.py
        self.start_button          = self.control_panel.start_button
        self.stop_button           = self.control_panel.stop_button
        self.start_networks_button = self.networks_panel.btn_start_nets
        self.stop_networks_button  = self.networks_panel.btn_stop_nets

        # Escala inicial
        self.set_scale("intermedio")

    # ===== API usada fuera =====
    def get_signal_type(self) -> str: return self.signals_panel.get_signal_type()
    def read_signal_config(self) -> dict: return self.signals_panel.read_signal_config()
    def get_mode(self) -> str: return self.control_panel.get_mode()
    def get_controller_type(self) -> str: return self.control_panel.get_controller_type()
    def get_gains(self): return self.control_panel.get_gains()
    def open_scilab_requested(self) -> bool: return self.options.open_scilab_requested()
    def plot_velocity_requested(self) -> bool: return self.options.plot_velocity_requested()
    def plot_position_requested(self) -> bool: return self.options.plot_position_requested()
    def set_saved_variables(self, entrada=None, posicion=None, velocidad=None, tiempo=None):
        self.vars_box.set_saved_variables(entrada, posicion, velocidad, tiempo)
    def set_running(self, running: bool):
        for w in self.findChildren(QDoubleSpinBox): w.setEnabled(not running)
        self.start_button.setEnabled(not running); self.stop_button.setEnabled(running)
        try: self.networks_panel.set_running(running)
        except Exception: pass
    def set_status(self, txt: str): self.remaining_label.setText(txt)
    def set_omega(self, w: float):  self.vel_label.setText(f"Velocidad: ω = {w:0.2f} rad/seg")
    def set_position(self, th: float): self.pos_label.setText(f"Posición: θ = {th:0.2f} rads")
    def set_remaining(self, seconds_left: float):
        self.remaining_label.setText(f"Tiempo restante experimento: {int(max(0, seconds_left))} seg")

    # ===== Escalado UI =====
    def set_scale(self, mode: str):
        self._apply_scale(mode)

    def _apply_scale(self, mode: str):
        add_pt = {"pequeno": 0.0, "intermedio": 2.0, "grande": 4.0}.get(mode, 0.0)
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
