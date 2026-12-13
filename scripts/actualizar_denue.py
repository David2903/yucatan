"""Consulta el DENUE de Yucatán y reemplaza el corte local solo si cambió."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.config import DENUE_PATH
from src.denue import update


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--anterior", help="Mes de referencia AAAA-MM, solo si no existe denue.json")
    changed = update(previous_month=parser.parse_args().anterior)
    data = json.loads(DENUE_PATH.read_text(encoding="utf-8"))
    print("DENUE actualizado" if changed else "DENUE sin cambios")
    for key, snapshot in data.items():
        print(f"{key}: {snapshot['fecha']}, {snapshot['estatal']['total']:,} establecimientos, "
              f"{snapshot['sin_seccion']} sin sección")
