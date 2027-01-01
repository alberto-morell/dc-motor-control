# MOTOR/shared/src/advanced_config.py

import os

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QGridLayout, QLabel, QComboBox,
    QLineEdit, QPushButton, QFileDialog, QHBoxLayout, QSpinBox,
    QTableWidget, QTableWidgetItem, QCheckBox, QDoubleSpinBox
)
from PySide6.QtCore import Qt, Signal

try:
    from shared.src.config import get_config
except Exception:
    from config import get_config

REQUIRED_PASSWORD = os.environ.get("MOTOR_CONFIG_PASSWORD", "admin")

class AdvancedConfigDialog(QDialog):
    applied = Signal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Configuración avanzada")
        self.setModal(False)
        self.setMinimumWidth(700)

        self.cfg = get_config()

        # ====== Layout raíz ======
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(10)

        # ====== Contraseña ======
        pwd_grid = QGridLayout(); pwd_grid.setHorizontalSpacing(10); pwd_grid.setVerticalSpacing(6)
        pwd_grid.addWidget(QLabel("<b>Contraseña</b>"), 0, 0, Qt.AlignRight)
        self.ed_pwd = QLineEdit(); self.ed_pwd.setEchoMode(QLineEdit.Password)
        self.ed_pwd.setPlaceholderText("Introduce la contraseña para editar la configuración…")
        pwd_grid.addWidget(self.ed_pwd, 0, 1)
        self.pwd_hint = QLabel("Configuración bloqueada. Introduce la contraseña para desbloquear.")
        self.pwd_hint.setStyleSheet("color:#9E2A2B;")
        pwd_grid.addWidget(self.pwd_hint, 1, 0, 1, 2)
        root.addLayout(pwd_grid)

        # ====== Opciones generales ======
        grid = QGridLayout(); grid.setHorizontalSpacing(10); grid.setVerticalSpacing(8)

        # Escala UI
        grid.addWidget(QLabel("Tamaño de fuente"), 0, 0, Qt.AlignRight)
        self.scale_combo = QComboBox(); self.scale_combo.addItems(["Pequeño", "Intermedio", "Grande"])
        grid.addWidget(self.scale_combo, 0, 1)

        # Path Scilab
        grid.addWidget(QLabel("Path ejecutable de Scilab"), 1, 0, Qt.AlignRight)
        scilab_row = QHBoxLayout()
        self.ed_scilab = QLineEdit()
        self.btn_browse = QPushButton("Buscar…"); self.btn_browse.clicked.connect(self._browse_scilab)
        scilab_row.addWidget(self.ed_scilab, 1); scilab_row.addWidget(self.btn_browse, 0)
        grid.addLayout(scilab_row, 1, 1)

        # Puerto Arduino
        grid.addWidget(QLabel('Puerto Arduino (ej: "COM7")'), 2, 0, Qt.AlignRight)
        self.ed_port = QLineEdit(); grid.addWidget(self.ed_port, 2, 1)

        # PPR
        grid.addWidget(QLabel("Pulsos por rotación (PPR)"), 3, 0, Qt.AlignRight)
        self.sp_ppr = QSpinBox(); self.sp_ppr.setRange(1, 1_000_000); self.sp_ppr.setSingleStep(1)
        grid.addWidget(self.sp_ppr, 3, 1)

        # Ruta Xcos
        grid.addWidget(QLabel('Ruta diagrama Xcos (.xcos)'), 4, 0, Qt.AlignRight)
        xcos_row = QHBoxLayout()
        self.ed_xcos = QLineEdit()
        self.btn_browse_xcos = QPushButton("Buscar…"); self.btn_browse_xcos.clicked.connect(self._browse_xcos)
        xcos_row.addWidget(self.ed_xcos, 1); xcos_row.addWidget(self.btn_browse_xcos, 0)
        grid.addLayout(xcos_row, 4, 1)

        self.setLayout(root)
        root.addLayout(grid)

        # ====== Filtro de ruido ======
        self.chk_filter = QCheckBox("Filtro de ruido sobre ω (Hampel + EMA)")
        self.chk_filter.setToolTip("Suaviza la velocidad con Hampel+EMA (θ no se filtra). Desactívalo para ver señal cruda.")
        root.addWidget(self.chk_filter)

        # ====== Modo compatibilidad (K GUI ~ MATLAB 0.18°/pulso) ======
        self.chk_compat = QCheckBox("Modo compatibilidad de K (PPR_old≈2000; Ts_old configurable)")
        self.chk_compat.setToolTip(
            "Re-etiqueta Kp, Ki, Kd para que sus valores GUI recuerden a MATLAB con 0.18°/pulso.\n"
            "Internamente se usan unidades reales (rad, PPR actual)."
        )
        root.addWidget(self.chk_compat)

        compat_row = QHBoxLayout()
        self.sp_ppr_old = QSpinBox(); self.sp_ppr_old.setRange(1, 1_000_000); self.sp_ppr_old.setSingleStep(1)
        self.sp_ppr_old.setPrefix("PPR_old = "); self.sp_ppr_old.setValue(2000)
        self.ed_ts_old = QDoubleSpinBox(); self.ed_ts_old.setRange(0.001, 1.000); self.ed_ts_old.setDecimals(3); self.ed_ts_old.setSingleStep(0.01)
        self.ed_ts_old.setPrefix("  Ts_old = "); self.ed_ts_old.setValue(0.20)
        compat_row.addWidget(self.sp_ppr_old, 0)
        compat_row.addWidget(self.ed_ts_old, 0)
        compat_row.addStretch(1)
        root.addLayout(compat_row)

        # ====== LUT ω→PWM (positiva) ======
        root.addWidget(QLabel("<b>LUT ω→PWM (positiva)</b>"))
        lut_row = QHBoxLayout()
        self.tbl_lut = QTableWidget(0, 2)
        self.tbl_lut.setHorizontalHeaderLabels(["ω (rad/s)", "PWM"])
        self.tbl_lut.horizontalHeader().setStretchLastSection(True)
        self.tbl_lut.setAlternatingRowColors(True)
        lut_row.addWidget(self.tbl_lut, 1)

        side = QVBoxLayout()
        self.btn_add = QPushButton("Añadir fila")
        self.btn_del = QPushButton("Eliminar fila")
        self.btn_reset = QPushButton("Restablecer")
        side.addWidget(self.btn_add); side.addWidget(self.btn_del); side.addStretch(1); side.addWidget(self.btn_reset)
        lut_row.addLayout(side, 0)
        root.addLayout(lut_row)

        # ====== Botones ======
        btn_row = QHBoxLayout(); btn_row.addStretch(1)
        self.btn_apply = QPushButton("Aplicar")
        self.btn_save_close = QPushButton("Guardar y cerrar")
        self.btn_cancel = QPushButton("Cancelar")
        btn_row.addWidget(self.btn_apply); btn_row.addWidget(self.btn_save_close); btn_row.addWidget(self.btn_cancel)
        root.addLayout(btn_row)

        # Conexiones
        self.btn_add.clicked.connect(self._lut_add_row)
        self.btn_del.clicked.connect(self._lut_del_row)
        self.btn_reset.clicked.connect(self._lut_reset)
        self.btn_apply.clicked.connect(self._apply)
        self.btn_save_close.clicked.connect(self._save_and_close)
        self.btn_cancel.clicked.connect(self.reject)
        self.ed_pwd.textChanged.connect(self._check_password)

        # Carga de datos y bloqueo inicial
        self._load_from_cfg()
        self._load_lut_from_cfg()
        self._set_locked(True)

    # ====== Password ======
    def _check_password(self, txt: str):
        ok = (txt == REQUIRED_PASSWORD)
        self._set_locked(not ok)
        if ok:
            self.pwd_hint.setText("✔ Desbloqueado. Ya puedes modificar la configuración.")
            self.pwd_hint.setStyleSheet("color:#1B5E20;")
        else:
            self.pwd_hint.setText("Configuración bloqueada. Introduce la contraseña para desbloquear.")
            self.pwd_hint.setStyleSheet("color:#9E2A2B;")

    def _set_locked(self, locked: bool):
        widgets = (
            self.scale_combo, self.ed_scilab, self.btn_browse, self.ed_port, self.sp_ppr,
            self.tbl_lut, self.btn_add, self.btn_del, self.btn_reset,
            self.btn_apply, self.btn_save_close, self.ed_xcos, self.btn_browse_xcos,
            self.chk_filter, self.chk_compat, self.sp_ppr_old, self.ed_ts_old
        )
        for w in widgets:
            w.setEnabled(not locked)
        self.btn_cancel.setEnabled(True)

    # ====== General ======
    def _browse_scilab(self):
        path, _ = QFileDialog.getOpenFileName(self, "Selecciona el ejecutable de Scilab", "",
                                              "Ejecutables (*.exe);;Todos (*.*)")
        if path: self.ed_scilab.setText(path)

    def _browse_xcos(self):
        path, _ = QFileDialog.getOpenFileName(self, "Selecciona diagrama Xcos", "",
                                              "Diagramas Xcos (*.xcos);;Todos (*.*)")
        if path: self.ed_xcos.setText(path)

    def _load_from_cfg(self):
        scale = self.cfg.get_scale()
        idx = {"pequeno": 0, "intermedio": 1, "grande": 2}.get(scale, 1)
        self.scale_combo.setCurrentIndex(idx)
        self.ed_scilab.setText(self.cfg.get_scilab_path())
        self.ed_port.setText(self.cfg.get_arduino_port())
        self.sp_ppr.setValue(self.cfg.get_ppr())
        try:
            self.ed_xcos.setText(self.cfg.get_xcos_path())
        except Exception:
            self.ed_xcos.setText("")
        # filtro
        try:
            self.chk_filter.setChecked(self.cfg.get_filter_enabled())
        except Exception:
            self.chk_filter.setChecked(True)
        # compat
        self.chk_compat.setChecked(self.cfg.get_compat_enabled())
        self.sp_ppr_old.setValue(self.cfg.get_compat_ppr_old())
        self.ed_ts_old.setValue(self.cfg.get_compat_ts_old())

    # ====== LUT helpers ======
    def _load_lut_from_cfg(self):
        lut = self.cfg.get_lut_pos()
        self.tbl_lut.setRowCount(0)
        for w, pwm in lut:
            self._lut_append_row(w, pwm)

    def _lut_append_row(self, w: float = 0.0, pwm: int = 0):
        r = self.tbl_lut.rowCount()
        self.tbl_lut.insertRow(r)
        it_w = QTableWidgetItem(f"{float(w):.3f}"); it_w.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        it_p = QTableWidgetItem(str(int(pwm)));      it_p.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.tbl_lut.setItem(r, 0, it_w); self.tbl_lut.setItem(r, 1, it_p)

    def _lut_add_row(self):
        self._lut_append_row(0.0, 0)

    def _lut_del_row(self):
        r = self.tbl_lut.currentRow()
        if r >= 0:
            self.tbl_lut.removeRow(r)

    def _lut_reset(self):
        self.cfg.set_lut_pos([])
        self._load_lut_from_cfg()

    def _collect_lut(self) -> list[tuple[float, int]]:
        rows = self.tbl_lut.rowCount()
        pairs: list[tuple[float, int]] = []
        for r in range(rows):
            w_item = self.tbl_lut.item(r, 0)
            p_item = self.tbl_lut.item(r, 1)
            if not w_item or not p_item:
                continue
            try:
                w = float(str(w_item.text()).replace(",", "."))
                pwm = int(str(p_item.text()))
                if w < 0:  # solo positiva; negativa se deriva
                    w = abs(w); pwm = abs(pwm)
                pairs.append((w, pwm))
            except Exception:
                pass
        pairs = sorted(pairs, key=lambda p: p[0])
        cleaned = []
        seen = set()
        for w, pwm in pairs:
            if w in seen:
                continue
            seen.add(w)
            cleaned.append((w, pwm))
        if len(cleaned) < 2:
            cleaned = [(0.0, 0), (10.0, 50)]
        return cleaned

    # ====== Acciones ======
    def _apply(self):
        data = {
            "scale": ["pequeno", "intermedio", "grande"][self.scale_combo.currentIndex()],
            "scilab_path": self.ed_scilab.text().strip(),
            "xcos_path": self.ed_xcos.text().strip(),
            "arduino_port": self.ed_port.text().strip(),
            "ppr": int(self.sp_ppr.value()),
            "lut_pos": self._collect_lut(),
            "filter_enabled": self.chk_filter.isChecked(),
            # compat
            "compat_enabled": self.chk_compat.isChecked(),
            "compat_ppr_old": int(self.sp_ppr_old.value()),
            "compat_ts_old":  float(self.ed_ts_old.value()),
        }
        self.cfg.apply_bulk(data)
        self.applied.emit(data)

    def _save_and_close(self):
        self._apply()
        self.accept()
