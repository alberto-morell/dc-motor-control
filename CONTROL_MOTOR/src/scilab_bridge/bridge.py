# CONTROL_MOTOR/src/scilab_bridge/bridge.py

import os
import subprocess
from pathlib import Path

# ====== CONFIG COMPARTIDA (shared/src/config.py) ======
try:
    from shared.src.config import get_config
except Exception:
    # Fallback por si se ejecuta fuera de paquete
    import sys
    ROOT = Path(__file__).resolve().parents[3]   # .../MOTOR
    SHARED_SRC = ROOT / "shared" / "src"
    if str(SHARED_SRC) not in sys.path:
        sys.path.insert(0, str(SHARED_SRC))
    from config import get_config   # type: ignore

from shared.src import paths

_cfg = get_config()

# ====== RUTA BASE DEL PROYECTO PARA SCILAB/XCOS ======
def _configured_xcos() -> str:
    """Xcos path from the settings, ignored if the file no longer exists."""
    xcos_path = _cfg.get_xcos_path()
    return xcos_path if xcos_path and Path(xcos_path).is_file() else ""


def _get_project_base() -> str:
    """
    La 'carpeta base' se toma como la carpeta donde está el diagrama Xcos
    configurado en la GUI avanzada. Así, al cambiar la ruta del .xcos,
    automáticamente cambian también las rutas de los CSV y del .sce.
    """
    xcos_path = _configured_xcos()
    if xcos_path:
        return str(Path(xcos_path).resolve().parent)
    return str(paths.project_root())


PROY_BASE = _get_project_base()

# ====== RUTAS DERIVADAS (en la carpeta base) ======
CSV_PATH  = os.path.join(PROY_BASE, "salida_scilab.csv")
SCE_PATH  = os.path.join(PROY_BASE, "importa_csv.sce")
XCOS_PATH = _configured_xcos() or os.path.join(PROY_BASE, "Validar_modelo.xcos")

LAUNCH_SCILAB = True  # si luego quieres desactivar apertura automática


# ====== LOCALIZAR EJECUTABLE DE SCILAB ======
def find_scilab_exe():
    """Localiza Scilab, empezando por la ruta de la configuración avanzada."""
    return paths.find_scilab_exe(_cfg.get_scilab_path())


# ====== EXPORTAR CSV PARA SCILAB ======
def export_salida_csv(csv_path, t_hist, theta_hist, omega_hist, mode):
    """
    CSV minimal sin cabecera para Scilab:
      Col 1 = señal medida (θ si position, ω si velocity)
      Col 2 = tiempo (s)

    El controlador puede pasar csv_path=None; en ese caso usamos CSV_PATH
    derivado de la ruta base.
    """
    if not csv_path:
        csv_path = CSV_PATH

    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    with open(csv_path, "w", encoding="utf-8") as f:
        if mode == "position":
            for t, th in zip(t_hist, theta_hist):
                f.write(f"{th:.6f},{t:.6f}\n")
        else:
            for t, w in zip(t_hist, omega_hist):
                f.write(f"{w:.6f},{t:.6f}\n")


# ====== GENERACIÓN DEL SCRIPT .SCE ======
def write_scilab_script(sce_path: str | None = None,
                        csv_path: str | None = None,
                        xcos_path: str | None = None):
    """
    Genera 'importa_csv.sce'.

    Firma compatible con el controlador:
      - Si el runtime llama _sc_write() sin argumentos, usamos los
        valores por defecto (SCE_PATH, CSV_PATH, XCOS_PATH).
      - Si se pasan rutas a mano, también se respetan.
    """
    if sce_path is None:
        sce_path = SCE_PATH
    if csv_path is None:
        csv_path = CSV_PATH
    if xcos_path is None:
        xcos_path = XCOS_PATH

    data_exp_path = str(Path(sce_path).parent / "data_experimento_scilab.csv")

    data_exp_esc = data_exp_path.replace("\\", "\\\\")
    csv_esc  = csv_path.replace("\\", "\\\\")
    xcos_esc = xcos_path.replace("\\", "\\\\")
    content = f"""// ================== importa_csv.sce ==================
// Auto-generado para cargar CSV y preparar variable Salida para Xcos.
// Deja Salida como [t, y] y, además, crea S.time / S.values.
// =====================================================

clear; clc;

file_csv = "{csv_esc}";
xcos_path = "{xcos_esc}";
data_exp_csv = "{data_exp_esc}";

// --- Comprobar que existe el CSV ---
if fileinfo(file_csv) == [] then
  mprintf("ERROR: No existe el archivo CSV:\\n  %s\\n", file_csv);
  abort;
end

// --- Lectura del CSV (separador coma, decimal punto) ---
try
  X = csvRead(file_csv, ",", ".");
catch
  mprintf("ERROR leyendo CSV: %s\\n", lasterror());
  abort;
end

// --- Validaciones básicas ---
if size(X,2) <> 2 then
  mprintf("ERROR: El CSV debe tener exactamente 2 columnas.\\n");
  mprintf("Columnas leídas: %d\\n", size(X,2));
  abort;
end

// --- Detectar automáticamente qué columna es tiempo ---
// Criterio: la columna con más incrementos positivos es la de tiempo.
c1_inc = sum(diff(X(:,1)) > 0);
c2_inc = sum(diff(X(:,2)) > 0);

if c2_inc > c1_inc then
  // X es [y, t] -> reordenamos a [t, y]
  Salida = [X(:,2), X(:,1)];
else
  // X ya está como [t, y]
  Salida = [X(:,1), X(:,2)];
end

// --- Asegurar tiempos estrictamente crecientes ---
dt = diff(Salida(:,1));
bad = find(dt <= 0);
if size(bad, "*") > 0 then
  for k = 1:size(bad, "*")
    Salida(bad(k)+1, 1) = Salida(bad(k), 1) + max(1e-12, %eps);
  end
  mprintf("Aviso: Se han corregido %d puntos no-estrictamente crecientes en t.\\n", size(bad, "*"));
end

// --- Estructura para FROMWSB (si prefieres estructura) ---
S = struct("time",  Salida(:,1), ...
           "values",Salida(:,2));

// --- (Opcional) data_experimento de identificación, si existe ---
if fileinfo(data_exp_csv) <> [] then
  try
    DE = csvRead(data_exp_csv, ",", ".");
    if size(DE,2) == 4 then
      data_experimento = DE; // [entrada, posicion, velocidad, tiempo]
      entrada  = data_experimento(:,1);
      posicion = data_experimento(:,2);
      velocidad= data_experimento(:,3);
      tiempo   = data_experimento(:,4);
      mprintf("OK: data_experimento cargado (%d filas).\\n", size(DE,1));
    else
      mprintf("[WARN] data_experimento no tiene 4 columnas (tiene %d).\\n", size(DE,2));
    end
  catch
    mprintf("[WARN] Error leyendo data_experimento: %s\\n", lasterror());
  end
end

// --- Parámetros útiles para Setup ---
Tfin = max(Salida(:,1));
dT   = diff(Salida(:,1));
if isempty(dT) then
  Ts = 0.0;
else
  Ts = median(dT);
end

mprintf("OK: CSV cargado.\\n");
mprintf("  N = %d muestras, Tfin = %.6f s, Ts ≈ %.6f s\\n", size(Salida,1), Tfin, Ts);

mprintf("\\nBloque From Workspace:\\n");
mprintf("  Variable name = Salida   (o S si usas estructura)\\n");
mprintf("  Interpolation = 1, Zero crossing = 0, Output at end = 1\\n");
mprintf("Setup de simulación:\\n");
mprintf("  Tiempo final = Tfin (%.6f)\\n", Tfin);
mprintf("  Maximum step size ≈ Ts (%.6f)\\n\\n", Ts);

// --- Gráfica de verificación ---
clf();
plot(Salida(:,1), Salida(:,2));
xlabel("t (s)");
ylabel("y (θ o ω)");
title("Verificación de Salida [t,y] desde CSV");
xgrid(1);

// --- Abrir Xcos si existe el diagrama ---
if fileinfo(xcos_path) <> [] then
  try
    xcos(xcos_path);
  catch
    mprintf("No se pudo abrir Xcos: %s\\n", lasterror());
  end
else
  mprintf("No se encontró el diagrama Xcos en:\\n  %s\\n", xcos_path);
end

// =====================================================
"""
    with open(sce_path, "w", encoding="utf-8") as f:
        f.write(content)


# ====== LANZAR SCILAB CON EL .SCE ======
def launch_scilab_with_sce(sce_path: str | None = None):
    """
    Lanza Scilab ejecutando el .sce con -f.
    Si el runtime llama _sc_launch() sin argumentos, usamos SCE_PATH.
    """
    if sce_path is None:
        sce_path = SCE_PATH

    exe = find_scilab_exe()
    if exe:
        try:
            subprocess.Popen([exe, "-f", sce_path], shell=False)
            return True
        except Exception:
            return False

    # Fallback por asociación (no garantiza ejecución automática)
    try:
        os.startfile(sce_path)  # type: ignore[attr-defined]
        return True
    except Exception:
        return False
