# IDENTIFICAR_MOTOR/src/scilab_bridge.py

import os, subprocess
from pathlib import Path

from shared.src.paths import find_scilab_exe, project_root

# === Raíz del proyecto ===
# Estructura:
# MOTOR/
#   Validar_modelo.xcos
#   importa_csv.sce           (se genera aquí)
#   salida_scilab.csv         (se genera aquí)
#   data_experimento_scilab.csv (se genera aquí)
#   IDENTIFICAR_MOTOR/
#     src/
#       scilab_bridge.py  <-- este archivo
#   CONTROL_MOTOR/ (opcional)

PROJECT_ROOT = project_root()  # -> MOTOR/

# Archivos en MOTOR/
CSV_PATH       = str(PROJECT_ROOT / "salida_scilab.csv")              # 2 cols [y,t] o [t,y] sin cabecera
DATA_EXP_PATH  = str(PROJECT_ROOT / "data_experimento_scilab.csv")    # 4 cols [entrada,pos,vel,tiempo] sin cabecera
SCE_PATH       = str(PROJECT_ROOT / "importa_csv.sce")
XCOS_PATH      = str(PROJECT_ROOT / "Validar_modelo.xcos")            # <- AQUÍ, en MOTOR\

LAUNCH_SCILAB      = True
REUSE_EXISTING_SCE = False   # pon True cuando ya no quieras que se regenere el .sce

# ---------- Exportadores CSV (sin cabecera, coma, punto decimal) ----------
def export_salida_csv(csv_path, t_hist, theta_hist, omega_hist, mode):
    """
    CSV minimal sin cabecera:
      Col 1 = y (θ si mode='position', ω si mode='velocity')
      Col 2 = t (s)
    """
    Path(csv_path).parent.mkdir(parents=True, exist_ok=True)
    with open(csv_path, "w", encoding="utf-8") as f:
        if mode == "position":
            for t, th in zip(t_hist, theta_hist):
                f.write(f"{th:.6f},{t:.6f}\n")
        else:
            for t, w in zip(t_hist, omega_hist):
                f.write(f"{w:.6f},{t:.6f}\n")

def export_data_experimento_csv(csv_path, entrada, posicion, velocidad, tiempo):
    """
    CSV minimal sin cabecera:
      columnas: entrada, posicion, velocidad, tiempo
    """
    Path(csv_path).parent.mkdir(parents=True, exist_ok=True)
    n = min(len(entrada), len(posicion), len(velocidad), len(tiempo))
    with open(csv_path, "w", encoding="utf-8") as f:
        for i in range(n):
            f.write(f"{float(entrada[i]):.6f},{float(posicion[i]):.6f},{float(velocidad[i]):.6f},{float(tiempo[i]):.6f}\n")

# ---------- Generación del .sce ----------
def write_scilab_script(sce_path, csv_path, xcos_path, data_exp_path=None):
    """
    Genera 'importa_csv.sce' si REUSE_EXISTING_SCE=False o si no existe.
    """
    if REUSE_EXISTING_SCE and Path(sce_path).is_file():
        return

    if data_exp_path is None:
        data_exp_path = DATA_EXP_PATH

    def esc(p: str) -> str:
        return (p or "").replace("\\", "\\\\")

    content = f"""// ================== importa_csv.sce ==================
// Carga CSV(s) y prepara variables para Xcos (todo en MOTOR/).
// - Salida: [t, y] (desde CSV 2 cols sin cabecera; detecta si está [y,t])
// - S: struct con .time y .values
// - data_experimento: [entrada, posicion, velocidad, tiempo] (si existe CSV de 4 cols)
// =====================================================

clear; clc;

file_csv     = "{esc(csv_path)}";
xcos_path    = "{esc(xcos_path)}";
data_exp_csv = "{esc(data_exp_path)}";

// --- Comprobar que existe el CSV principal ---
if fileinfo(file_csv) == [] then
  mprintf("ERROR: No existe el archivo CSV:\\n  %s\\n", file_csv);
  abort;
end

// --- Lectura del CSV principal ---
try
  X = csvRead(file_csv, ",", ".");
catch
  mprintf("ERROR leyendo CSV principal: %s\\n", lasterror());
  abort;
end

if size(X,2) <> 2 then
  mprintf("ERROR: El CSV principal debe tener exactamente 2 columnas.\\n");
  mprintf("Columnas leídas: %d\\n", size(X,2));
  abort;
end

// --- Detectar columna de tiempo (más incrementos positivos) ---
c1_inc = sum(diff(X(:,1)) > 0);
c2_inc = sum(diff(X(:,2)) > 0);

if c2_inc > c1_inc then
  Salida = [X(:,2), X(:,1)]; // [t, y]
else
  Salida = [X(:,1), X(:,2)]; // [t, y]
end

// --- Corregir tiempos no estrictamente crecientes ---
dt = diff(Salida(:,1));
bad = find(dt <= 0);
if size(bad, "*") > 0 then
  for k = 1:size(bad, "*")
    Salida(bad(k)+1, 1) = Salida(bad(k), 1) + max(1e-12, %eps);
  end
  mprintf("Aviso: Se han corregido %d puntos con t no creciente.\\n", size(bad, "*"));
end

// --- Estructura para FROMWSB ---
S = struct("time",  Salida(:,1), ...
           "values",Salida(:,2));

// --- (Opcional) Cargar data_experimento si existe ---
if data_exp_csv <> "" & fileinfo(data_exp_csv) <> [] then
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
else
  mprintf("[INFO] No se ha encontrado CSV de data_experimento en:\\n  %s\\n", data_exp_csv);
end

// --- Gráfica de verificación (Salida) ---
clf();
plot(Salida(:,1), Salida(:,2));
xlabel("t (s)");
ylabel("y (θ o ω)");
title("Verificación de Salida [t,y] (MOTOR)");
xgrid(1);

// --- Abrir Xcos ---
if fileinfo(xcos_path) <> [] then
  try
    xcos(xcos_path);
  catch
    mprintf("No se pudo abrir Xcos: %s\\n", lasterror());
  end
else
  mprintf("[INFO] No se encontró el diagrama Xcos en:\\n  %s\\n", xcos_path);
end

// =====================================================
"""
    Path(sce_path).write_text(content, encoding="utf-8")

def launch_scilab_with_sce(sce_path, exe_path=None):
    """
    Lanza Scilab ejecutando el .sce con -f (ejecuta el script).
    exe_path: ruta opcional al ejecutable de Scilab (la de Config Avanzada).
    """
    # 1) Usar exe_path si viene de Config Avanzada y existe
    if exe_path and Path(exe_path).is_file():
        try:
            subprocess.Popen([exe_path, "-f", sce_path], shell=False)
            return True
        except Exception:
            pass

    # 2) Búsqueda heurística
    exe = find_scilab_exe()
    if exe:
        try:
            subprocess.Popen([exe, "-f", sce_path], shell=False)
            return True
        except Exception:
            return False

    # 3) Fallback por asociación
    try:
        os.startfile(sce_path)  # type: ignore[attr-defined]
        return True
    except Exception:
        return False
