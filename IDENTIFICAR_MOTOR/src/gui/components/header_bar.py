# IDENTIFICAR_MOTOR/src/gui/components/header_bar.py
from pathlib import Path
from PySide6.QtWidgets import QWidget, QLabel, QHBoxLayout, QToolButton
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtCore import Qt, QSize, Signal

ASSETS_DIR = Path(__file__).resolve().parents[1] / "assets"

class HeaderBar(QWidget):
    backPressed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self._ui_scale = "intermedio"
        self._upct_logo_pm_orig: QPixmap | None = self._load_logo_pm()

        lay = QHBoxLayout(self)
        lay.setSpacing(10)
        lay.setContentsMargins(0, 0, 0, 0)

        # Botón Back
        self.back_btn = QToolButton()
        self.back_btn.setToolTip("Volver")
        self.back_btn.setAutoRaise(True)
        self.back_btn.setCursor(Qt.PointingHandCursor)
        icon = self._load_back_icon()
        if icon:
            self.back_btn.setIcon(icon)
            self.back_btn.setText("")
        else:
            self.back_btn.setText("Volver")
        self.back_btn.setStyleSheet("QToolButton { padding: 4px; }")
        self.back_btn.clicked.connect(self.backPressed.emit)
        lay.addWidget(self.back_btn, 0, Qt.AlignLeft)

        # Logo UPCT
        self.upct_logo = QLabel()
        self.upct_logo.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.upct_logo, 0, Qt.AlignLeft)

        # Texto UPCT
        self.upct_text = QLabel("Área de ingeniería de \nsistemas y automática")
        f = self.upct_text.font(); f.setBold(True); f.setPointSizeF(12.0)
        self.upct_text.setFont(f)
        self.upct_text.setAlignment(Qt.AlignVCenter | Qt.AlignLeft)
        lay.addWidget(self.upct_text, 0, Qt.AlignLeft)

        # Título centrado
        lay.addStretch(1)
        self.title = QLabel("<b>Identificación y control en lazo abierto</b>")
        ft = self.title.font(); ft.setPointSizeF(14); ft.setBold(True); self.title.setFont(ft)
        self.title.setAlignment(Qt.AlignHCenter | Qt.AlignVCenter)
        lay.addWidget(self.title, 0, Qt.AlignHCenter)
        lay.addStretch(1)

        # tamaños iniciales
        self.set_scale("intermedio")

    def set_scale(self, mode: str):
        """Ajusta tamaños visuales (icono y logo) según modo."""
        self._ui_scale = mode
        icon_px = {"pequeno": 40, "intermedio": 48, "grande": 56}[mode]
        btn_px  = icon_px + 4

        self.back_btn.setIconSize(QSize(icon_px, icon_px))
        self.back_btn.setFixedSize(btn_px, btn_px)

        self.upct_logo.setFixedSize(btn_px, btn_px)
        if self._upct_logo_pm_orig:
            pm = self._upct_logo_pm_orig.scaled(
                icon_px, icon_px, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            self.upct_logo.setPixmap(pm)

    # utils
    def _load_back_icon(self) -> QIcon | None:
        for p in (ASSETS_DIR / "back.png", Path(__file__).parent / "back.png"):
            if p.exists():
                pm = QPixmap(str(p))
                if not pm.isNull():
                    return QIcon(pm)
        return None

    def _load_logo_pm(self) -> QPixmap | None:
        for p in (ASSETS_DIR / "UPCT_logo.png", Path(__file__).parent / "UPCT_logo.png"):
            if p.exists():
                pm = QPixmap(str(p))
                if not pm.isNull():
                    return pm
        return None
