# MOTOR/LAUNCHER/src/launcher.py

import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication, QWidget, QVBoxLayout, QLabel, QPushButton
from PySide6.QtCore import Qt, QProcess

# ==== DETECCIÓN MODO DESARROLLO / MODO EXE ====

IS_FROZEN = getattr(sys, "frozen", False)

def get_root() -> Path:
    """
    Raíz del proyecto (MOTOR/) en desarrollo.
    En modo congelado, ROOT será la carpeta donde está MOTOR.exe.
    """
    if IS_FROZEN:
        return Path(sys.executable).resolve().parent
    else:
        # .../MOTOR/
        return Path(__file__).resolve().parents[2]

ROOT = get_root()

# En desarrollo, aseguramos que MOTOR/ está en sys.path (para poder hacer imports de paquete)
if not IS_FROZEN:
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))

EXIT_BACK = 42


# ========= CLASE LAUNCHER (PANTALLA DE SELECCIÓN) =========

class Launcher(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Selecciona modo")
        self.setMinimumWidth(420)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 14, 14, 14)
        lay.setSpacing(16)

        title = QLabel("<b>Selecciona modo</b>")
        f = title.font()
        f.setPointSizeF(16)
        f.setBold(True)
        title.setFont(f)
        title.setAlignment(Qt.AlignHCenter | Qt.AlignVCenter)
        lay.addWidget(title)

        self.btn_ident = QPushButton("Identificar motor")
        fi = self.btn_ident.font()
        fi.setPointSizeF(max(10.0, fi.pointSizeF() + 2.0))
        fi.setBold(True)
        self.btn_ident.setFont(fi)
        self.btn_ident.setMinimumHeight(48)
        lay.addWidget(self.btn_ident)

        self.btn_ctrl = QPushButton("Control motor")
        fc = self.btn_ctrl.font()
        fc.setPointSizeF(max(10.0, fc.pointSizeF() + 2.0))
        fc.setBold(True)
        self.btn_ctrl.setFont(fc)
        self.btn_ctrl.setMinimumHeight(48)
        lay.addWidget(self.btn_ctrl)

        self.setStyleSheet("""
            QPushButton {
                padding: 10px 14px;
                border: 2px solid #BDBDBD;
                border-radius: 8px;
                background: #EFEFEF;
            }
            QPushButton:hover { border-color: #3B2C7C; }
        """)

        self.proc: QProcess | None = None

        # Botones → lanzan nueva instancia del mismo programa con flags distintos
        self.btn_ident.clicked.connect(self.launch_ident)
        self.btn_ctrl.clicked.connect(self.launch_ctrl)

    # ---------- lanzar NUEVO PROCESO de este mismo programa ----------
    def _start_child(self, extra_args: list[str]) -> bool:
        """
        Lanza otra instancia del mismo programa:
          - En desarrollo: python launcher.py --algo
          - Congelado:     MOTOR.exe --algo
        """
        if self.proc is not None:
            try:
                self.proc.kill()
            except Exception:
                pass
            self.proc = None

        self.proc = QProcess(self)

        if IS_FROZEN:
            # En exe: el programa es MOTOR.exe
            self.proc.setProgram(sys.executable)
            args = extra_args[:]               # por ejemplo ["--ident"]
        else:
            # En desarrollo: python launcher.py --ident / --ctrl
            launcher_py = Path(__file__).resolve()
            self.proc.setProgram(sys.executable)
            args = [str(launcher_py)] + extra_args

        self.proc.setArguments(args)
        self.proc.setWorkingDirectory(str(ROOT))
        self.proc.setProcessChannelMode(QProcess.MergedChannels)
        self.proc.readyReadStandardOutput.connect(
            lambda: print(
                self.proc.readAllStandardOutput().data().decode(errors="ignore"),
                end=""
            )
        )
        self.proc.finished.connect(self._on_child_finished)
        self.proc.errorOccurred.connect(lambda e: print(f"[LAUNCHER] Error subproceso: {e}"))

        self.hide()
        self.proc.start()
        if not self.proc.waitForStarted(2000):
            print(f"[LAUNCHER] No pudo iniciar: {args}")
            self.show()
            return False
        return True

    def _on_child_finished(self, code: int, status):
        if code == EXIT_BACK:
            # El hijo ha salido con "volver al launcher"
            self.show()
        else:
            # Cualquier otro código → cerramos todo
            QApplication.instance().quit()
        self.proc = None

    # ---------- Botones ----------
    def launch_ident(self):
        self._start_child(["--ident"])

    def launch_ctrl(self):
        self._start_child(["--ctrl"])


# ========= ENTRADAS PRINCIPALES =========

def main_launcher():
    """Arranca solo la ventana de selección."""
    app = QApplication(sys.argv)
    w = Launcher()
    w.show()
    sys.exit(app.exec())

def main_ident():
    """Arranca IDENTIFICAR_MOTOR en este proceso."""
    from IDENTIFICAR_MOTOR.src.main import main as ident_main
    ident_main()

def main_ctrl():
    """Arranca CONTROL_MOTOR en este proceso."""
    from CONTROL_MOTOR.src.main import main as ctrl_main
    ctrl_main()


# Truco para que PyInstaller detecte estos módulos como dependencias
if False:  # pragma: no cover
    from IDENTIFICAR_MOTOR.src import main as _i
    from CONTROL_MOTOR.src import main as _c


if __name__ == "__main__":
    # Despachador según argumentos:
    if "--ident" in sys.argv:
        main_ident()
    elif "--ctrl" in sys.argv:
        main_ctrl()
    else:
        main_launcher()
