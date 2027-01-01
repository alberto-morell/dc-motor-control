# CONTROL_MOTOR/src/app/controller/scilab_io.py

# Puente con scilab_bridge si está disponible
_SCILAB = {}
try:
    # Import absoluto (cuando ejecutas como paquete)
    from CONTROL_MOTOR.src.scilab_bridge.bridge import (
        export_salida_csv, write_scilab_script, launch_scilab_with_sce,
        CSV_PATH, SCE_PATH, XCOS_PATH
    )
    _SCILAB = dict(
        export=export_salida_csv,
        write=write_scilab_script,
        launch=launch_scilab_with_sce,
        csv=CSV_PATH, sce=SCE_PATH, xcos=XCOS_PATH
    )
except Exception:
    try:
        # Import relativo: controller -> app -> src -> scilab_bridge
        from ...scilab_bridge.bridge import (
            export_salida_csv, write_scilab_script, launch_scilab_with_sce,
            CSV_PATH, SCE_PATH, XCOS_PATH
        )
        _SCILAB = dict(
            export=export_salida_csv,
            write=write_scilab_script,
            launch=launch_scilab_with_sce,
            csv=CSV_PATH, sce=SCE_PATH, xcos=XCOS_PATH
        )
    except Exception:
        _SCILAB = {}

from ..modes import ControlMode

def export_and_maybe_launch(cfg, t_hist, th_hist, w_hist, mode: ControlMode):
    """Exporta CSV y lanza Scilab/Xcos si está habilitado."""
    if not _SCILAB:
        return
    try:
        mode_name = "posicion" if mode is ControlMode.POSICION else "velocidad"
        _SCILAB["export"](_SCILAB["csv"], t_hist, th_hist, w_hist, mode_name)
        _SCILAB["write"](_SCILAB["sce"], _SCILAB["csv"], _SCILAB["xcos"])
        if getattr(cfg, "open_scilab_xcos", False):
            _SCILAB["launch"](_SCILAB["sce"])
    except Exception:
        # Silencioso: si algo falla aquí, no bloqueamos el control
        pass
