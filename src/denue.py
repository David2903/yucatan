"""Dos ediciones del DENUE, agregadas sin publicar ningún registro individual."""

import io
import json
import re
import time
from datetime import date, datetime
from http.client import IncompleteRead
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import URLError
from urllib.request import urlopen
from zipfile import ZipFile

import geopandas as gpd
import pandas as pd

from .atlas import section_boundaries
from .config import DENUE_PATH

BASE = "https://www.inegi.org.mx/contenidos/masiva/denue"
CURRENT_URL = f"{BASE}/denue_31_csv.zip"
MAX_ZIP = 32 * 1024**2
MIN_ESTABLISHMENTS = 100_000
COLUMNS = {"id", "cve_ent", "cve_mun", "codigo_act", "longitud", "latitud"}
SCIAN = {
    "43": "comercio", "46": "comercio",
    "31": "manufacturas", "32": "manufacturas", "33": "manufacturas",
    "72": "alojamiento_comida", "62": "salud", "61": "educacion",
    "54": "profesionales",
}
SECTORS = [*dict.fromkeys(SCIAN.values()), "otros"]


def download(url: str) -> bytes:
    for attempt in range(3):
        try:
            with urlopen(url, timeout=45) as response:
                data = response.read(MAX_ZIP + 1)
                if len(data) > MAX_ZIP:
                    raise ValueError("El archivo supera el límite de descarga")
                return data
        except (URLError, TimeoutError, ConnectionError, IncompleteRead):
            if attempt == 2:
                raise
            time.sleep(2 ** attempt)


def read_archive(data: bytes) -> tuple[str, pd.DataFrame]:
    # El portal puede devolver una página HTML con HTTP 200. No extraer el ZIP al disco.
    with ZipFile(io.BytesIO(data)) as archive:
        csv = archive.getinfo("conjunto_de_datos/denue_inegi_31_.csv")
        metadata = archive.getinfo("metadatos/metadatos_denue.txt")
        if csv.file_size > 200 * 1024**2 or metadata.file_size > 64 * 1024:
            raise ValueError("Tamaño de archivo DENUE inesperado")
        text = archive.read(metadata).decode("utf-8-sig")
        match = re.search(r"^Temporal:\s*(\d{4}-\d{2}-\d{2})\s*$", text, re.MULTILINE)
        if not match or date.fromisoformat(match[1]) > date.today():
            raise ValueError("Fecha de referencia DENUE ausente o inválida")
        with archive.open(csv) as file:
            # INEGI cambió los encabezados de minúsculas a mayúsculas en noviembre de 2026.
            df = pd.read_csv(file, encoding="latin-1", dtype=str, na_filter=False,
                             usecols=lambda col: col.lower() in COLUMNS)
    df.columns = df.columns.str.lower()
    if set(df.columns) != COLUMNS:
        raise ValueError("El CSV del DENUE cambió de estructura")
    df["cve_mun"] = df.cve_mun.str.zfill(3)
    if (not df.id.is_unique or not df.id.str.fullmatch(r"\d+").all()
            or not df.cve_ent.eq("31").all() or not df.codigo_act.str.fullmatch(r"\d{6}").all()):
        raise ValueError("Identificadores repetidos, otra entidad o SCIAN inválido")
    df["longitud"] = pd.to_numeric(df.longitud)
    df["latitud"] = pd.to_numeric(df.latitud)
    # Hay coordenadas válidas fuera del estado incluso en los datos oficiales.
    # Conservan su clave municipal, pero no se les inventa una sección cercana.
    if not (df.longitud.between(-180, 180) & df.latitud.between(-90, 90)).all():
        raise ValueError("Coordenadas geográficas inválidas")
    return match[1], df


def counts(frame: pd.DataFrame, key: str, ids) -> pd.DataFrame:
    # Incluir las secciones sin establecimientos con conteos cero, no como datos ausentes.
    table = pd.crosstab(frame[key], frame.sector).reindex(index=ids, columns=SECTORS, fill_value=0)
    table["total"] = table.sum(axis=1)
    return table


def aggregate(data: bytes, shapes: gpd.GeoDataFrame) -> dict:
    edition, df = read_archive(data)
    municipalities = sorted(shapes.municipio_id.unique())
    if set(df.cve_mun) != set(municipalities) or len(df) < MIN_ESTABLISHMENTS:
        raise ValueError("El directorio no cubre el estado completo")
    df["sector"] = df.codigo_act.str[:2].map(SCIAN).fillna("otros")
    municipal = counts(df, "cve_mun", municipalities)

    # En los límites, elegir la menor clave para no contar dos veces el mismo ID.
    points = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.longitud, df.latitud), crs=4326)
    joined = points.sjoin(shapes[["geometry"]].to_crs(4326), how="inner", predicate="intersects")
    joined = joined.sort_values("seccion_id").drop_duplicates("id")
    missing = len(df) - len(joined)
    if missing > len(df) * 0.01:
        raise ValueError("Menos del 99 % de los establecimientos coincide con una sección")
    local = counts(joined, "seccion_id", shapes.index)
    return {
        "fecha": edition,
        "sin_seccion": missing,
        "estatal": municipal.sum().to_dict(),
        "municipios": municipal.to_dict("index"),
        "secciones": local.to_dict("index"),
    }


def update(path: Path = DENUE_PATH, *, previous_month: str | None = None) -> bool:
    """No rotar la referencia por una corrección del mismo mes ni retroceder de edición."""
    shapes = section_boundaries()
    current = aggregate(download(CURRENT_URL), shapes)
    if path.exists():
        saved = json.loads(path.read_text(encoding="utf-8"))
        last = saved["actual"]
        if current == last:
            return False
        if current["fecha"] < last["fecha"] or current["estatal"]["total"] < 0.9 * last["estatal"]["total"]:
            raise ValueError("El corte descargado es anterior o perdió más de 10 % de los registros")
        previous = last if current["fecha"][:7] != last["fecha"][:7] else saved["anterior"]
    elif previous_month:
        reference = datetime.strptime(previous_month, "%Y-%m")
        url = f"{BASE}/{reference:%Y_%m}/denue_31_{reference:%m%y}_csv.zip"
        previous = aggregate(download(url), shapes)
        if previous["fecha"][:7] != previous_month:
            raise ValueError("El archivo histórico no corresponde al mes indicado")
    else:
        raise ValueError("Sin histórico: indica --anterior AAAA-MM para la primera carga")

    if (previous["fecha"][:7] >= current["fecha"][:7]
            or previous["secciones"].keys() != current["secciones"].keys()
            or previous["municipios"].keys() != current["municipios"].keys()):
        raise ValueError("Los dos cortes no son comparables")
    payload = json.dumps({"actual": current, "anterior": previous}, allow_nan=False, indent=1)
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as staging:
        temp = Path(staging) / path.name
        temp.write_text(payload + "\n", encoding="utf-8")
        temp.replace(path)
    return True
