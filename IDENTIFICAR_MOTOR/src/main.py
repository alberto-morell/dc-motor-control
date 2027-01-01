# IDENTIFICAR_MOTOR/src/main.py
import sys
from pathlib import Path
from PySide6.QtWidgets import QApplication

# === Código de salida para volver al launcher ===
EXIT_BACK = 42

# === Asegura que el proyecto raíz (MOTOR/) está en sys.path para 'shared' ===
PROJECT_ROOT = Path(__file__).resolve().parents[2]  # .../MOTOR
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# === Config compartida (por paquete) ===
try:
    from shared.src.config import get_config
except Exception:
    # Fallback a import plano si alguien ejecuta fuera de paquete
    sys.path.insert(0, str(PROJECT_ROOT / "shared" / "src"))
    from config import get_config  # type: ignore

# === IMPORTS **ABSOLUTOS** DEL PROPIO PAQUETE ===
# Muy importante: ya no uses `from gui...`, sino el nombre completo del paquete
from IDENTIFICAR_MOTOR.src.gui.main_window import MainWindow
from IDENTIFICAR_MOTOR.src.app.controller import IdentifyController

def main():
    app = QApplication(sys.argv)

    gui = MainWindow()
    cfg = get_config()

    # Controlador
    ctrl = IdentifyController(gui, cfg_manager=cfg)
    gui.start_button.clicked.connect(ctrl.start)
    gui.stop_button.clicked.connect(ctrl.stop)

    # Soporte botón "Back" si la GUI expone una señal 'backPressed' (como en tu HeaderBar)
    # Al pulsar, salimos con EXIT_BACK para que el launcher nos re-muestre.
    if hasattr(gui, "header") and hasattr(gui.header, "backPressed"):
        try:
            gui.header.backPressed.connect(lambda: QApplication.exit(EXIT_BACK))
        except Exception:
            pass

    # Closing the window or going back must not leave the motor running.
    app.aboutToQuit.connect(ctrl.shutdown)

    gui.show()
    sys.exit(app.exec())

if __name__ == "__main__":
    main()
