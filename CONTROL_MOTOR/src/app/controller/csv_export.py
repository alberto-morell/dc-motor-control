# CONTROL_MOTOR/src/app/controller/csv_export.py
from __future__ import annotations
from pathlib import Path
from typing import Iterable

# Ruta robusta a la raíz MOTOR:
# .../MOTOR/CONTROL_MOTOR/src/app/controller/csv_export.py
# parents[0]=controller, [1]=app, [2]=src, [3]=CONTROL_MOTOR, [4]=MOTOR
MOTOR_ROOT = Path(__file__).resolve().parents[4]
CSV_OUT = MOTOR_ROOT / "data_experimento_scilab.csv"

def write_experiment_csv(entrada: Iterable[float],
                         posicion: Iterable[float],
                         velocidad: Iterable[float],
                         tiempo: Iterable[float]) -> Path:
    """
    Escribe un CSV con cabecera:
      Entrada,Posicion,Velocidad,Tiempo
    en MOTOR/data_experimento_scilab.csv
    """
    CSV_OUT.parent.mkdir(parents=True, exist_ok=True)
    # Asegura longitudes iguales
    rows = zip(entrada, posicion, velocidad, tiempo)
    with open(CSV_OUT, "w", encoding="utf-8") as f:
        f.write("Entrada,Posicion,Velocidad,Tiempo\n")
        for e, th, w, t in rows:
            f.write(f"{float(e):.9g},{float(th):.9g},{float(w):.9g},{float(t):.9g}\n")
    return CSV_OUT
