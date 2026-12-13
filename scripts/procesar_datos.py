"""Reconstruye las capas estáticas de 2020 sin descargar ni modificar el DENUE."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.atlas import export_census
from src.config import MUNICIPALITIES_PATH, WEB_JSON_PATH


if __name__ == "__main__":
    export_census()
    for path in (MUNICIPALITIES_PATH, WEB_JSON_PATH):
        print(f"{path.name}: {path.stat().st_size / 1024:.0f} KiB")
