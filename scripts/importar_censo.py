"""Normaliza los CSV de «Detalle» de ECGE 2020 y los totales oficiales del ITER."""

import argparse
import csv
import io
import re
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

import pandas as pd

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
ITER_URL = (
    "https://www.inegi.org.mx/contenidos/programas/ccpv/2020/"
    "datosabiertos/iter/iter_31_cpv2020_csv.zip"
)
INDICATORS = [
    "POBTOT", "P_12YMAS", "P12YM_SOLT", "PEA", "POCUPADA", "GRAPROES",
    "VIVPARH_CV", "VPH_INTER", "VPH_PC", "VPH_CEL", "VPH_AUTOM",
]


def section_values(path: Path) -> dict[int, float]:
    # La exportación agrega comas vacías al final de cada renglón y una nota al pie.
    values = {}
    with path.open(encoding="utf-8-sig", newline="") as file:
        rows = csv.reader(file)
        if next(rows)[:4] != ["Estrato", "Clave Geográfica", "Nombre", "Valor"]:
            raise ValueError(f"Encabezado no reconocido: {path}")
        for row in rows:
            if not row or not row[0] or row[0].startswith("Fuente:"):
                continue
            _, key, section, value = row[:4]
            # Clave ECGE: entidad + distrito federal + sección (no municipio).
            if not re.fullmatch(r"31\d{6}", key) or key[4:] != section or int(section) in values:
                raise ValueError(f"Clave inválida o repetida en {path}: {key}")
            values[int(section)] = float(value)
    return values


def decimal_degrees(value: str) -> float:
    degrees, minutes, seconds = map(float, re.findall(r"\d+(?:\.\d+)?", value))
    return round((degrees + minutes / 60 + seconds / 3600) * (-1 if "W" in value else 1), 5)


def municipality_totals() -> pd.DataFrame:
    with urlopen(ITER_URL, timeout=45) as response, ZipFile(io.BytesIO(response.read())) as archive:
        with archive.open("iter_31_cpv2020/conjunto_de_datos/conjunto_de_datos_iter_31CSV20.csv") as file:
            data = pd.read_csv(file, encoding="utf-8-sig", dtype=str)
    # LOC=0000: totales publicados, incluido el estatal (MUN=000). No sumar localidades.
    totals = data.loc[data.LOC == "0000", ["MUN", "NOM_MUN", *INDICATORS]].set_index("MUN")
    totals.loc["000", "NOM_MUN"] = "Yucatán"
    for code in INDICATORS:
        totals[code] = pd.to_numeric(totals[code])
    seats = data[data.LOC == "0001"].set_index("MUN")
    totals["LAT"] = seats.LATITUD.map(decimal_degrees)
    totals["LON"] = seats.LONGITUD.map(decimal_degrees)
    return totals


def import_census(files: dict[str, Path]) -> None:
    sections = pd.DataFrame({code: section_values(files[code]) for code in INDICATORS}).sort_index()
    municipalities = municipality_totals()
    if len(sections) != 1122 or sections.isna().any().any() or len(municipalities) != 107:
        raise ValueError("Cobertura incompleta del Censo 2020")
    for code in INDICATORS:
        if code == "GRAPROES":
            sections[code] = sections[code].round(2)
            continue
        total = municipalities.loc["000", code]
        if sections[code].sum() != total or municipalities.loc["001":, code].sum() != total:
            raise ValueError(f"{code} no coincide con el total estatal del ITER")
        sections[code] = sections[code].astype(int)
    sections.to_csv(RAW / "censo_2020_secciones.csv", index_label="SECCION")
    municipalities.to_csv(RAW / "censo_2020_municipios.csv", index_label="MUN")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("carpeta", type=Path, help="Un CSV por indicador: POBTOT.csv, VPH_PC.csv, …")
    folder = parser.parse_args().carpeta
    import_census({code: folder / f"{code}.csv" for code in INDICATORS})
