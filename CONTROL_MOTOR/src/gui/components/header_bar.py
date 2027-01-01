# CONTROL_MOTOR/src/gui/components/header_bar.py

from pathlib import Path
from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel, QToolButton, QSizePolicy
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QIcon, QPixmap, QFont

BORDER = "#BDBDBD"

class HeaderBar(QWidget):
    backPressed = Signal()

    def __init__(self, parent=None, right_title: str = "CONTROL MOTOR"):
        super().__init__(parent)
        self._assets_dir = Path(__file__).resolve().parents[1] / "assets"

        root = QHBoxLayout(self)
        root.setContentsMargins(6, 6, 6, 6)
        root.setSpacing(10)

        # === IZQUIERDA: BACK (solo icono) + LOGO + TEXTO ===
        # BACK: imagen únicamente
        self.back_btn = QToolButton(self)
        self.back_btn.setIcon(self._load_icon("back.png"))
        self.back_btn.setIconSize(QSize(40, 40))          # ↓ antes 64
        self.back_btn.setAutoRaise(True)
        self.back_btn.setToolButtonStyle(Qt.ToolButtonIconOnly)
        self.back_btn.setCursor(Qt.PointingHandCursor)
        self.back_btn.setStyleSheet("QToolButton { border: 0; background: transparent; padding: 0; }")
        self.back_btn.clicked.connect(self.backPressed.emit)
        root.addWidget(self.back_btn, 0, Qt.AlignVCenter)

        # LOGO:
        self.logo = QLabel(self)
        pm = self._load_pixmap("logo_uni.png")
        if pm and not pm.isNull():
            self.logo.setPixmap(pm.scaledToHeight(40, Qt.SmoothTransformation))  # ↓ antes 72
        else:
            self.logo.setFixedSize(40, 40)
            self.logo.setStyleSheet(f"border:2px solid {BORDER}; border-radius:20px; background:#FFFFFF;")
        root.addWidget(self.logo, 0, Qt.AlignVCenter)

        # Texto “Área de …”
        self.area_lbl = QLabel("Área de ingeniería de\nsistemas y automática", self)
        f: QFont = self.area_lbl.font()
        f.setBold(True); f.setPointSizeF(max(11.0, f.pointSizeF()+1.5))
        self.area_lbl.setFont(f)
        root.addWidget(self.area_lbl, 0, Qt.AlignVCenter)

        # === CENTRO: TÍTULO CENTRADO ===
        root.addStretch(1)
        self.right_title = QLabel(right_title, self)
        fr: QFont = self.right_title.font()
        fr.setBold(True); fr.setPointSizeF(max(12.0, fr.pointSizeF()+2.5))
        self.right_title.setFont(fr)
        self.right_title.setAlignment(Qt.AlignCenter)
        self.right_title.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        root.addWidget(self.right_title, 1)
        root.addStretch(1)

        self.setStyleSheet("background: #F3F3F3; border: 0px;")

    # Helpers de recursos
    def _load_icon(self, name: str) -> QIcon:
        p = self._assets_dir / name
        return QIcon(str(p)) if p.exists() else QIcon()

    def _load_pixmap(self, name: str) -> QPixmap | None:
        p = self._assets_dir / name
        return QPixmap(str(p)) if p.exists() else None
