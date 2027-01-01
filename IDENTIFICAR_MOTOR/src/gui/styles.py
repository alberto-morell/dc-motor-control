# IDENTIFICAR_MOTOR/src/gui/styles.py

from PySide6.QtWidgets import QLabel, QFrame
from PySide6.QtGui import QFont

PURPLE = "#3B2C7C"
BORDER = "#BDBDBD"
HINT   = "#707070"

def bar(height=2):
    """Barra separadora (solo la usamos en la columna IZQ)."""
    b = QFrame()
    b.setFixedHeight(height)
    b.setStyleSheet(f"background:{PURPLE}; border-radius:1px;")
    return b

def lab(text: str, bold=False, size_pt=None, color=None, align=None):
    lb = QLabel(text)
    f: QFont = lb.font()
    if size_pt is not None:
        f.setPointSizeF(size_pt)
    f.setBold(bold)
    lb.setFont(f)
    if color:
        lb.setStyleSheet(f"color:{color};")
    if align is not None:
        lb.setAlignment(align)
    return lb
