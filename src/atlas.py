"""Cartografía e indicadores del atlas. No mezcla el GeoParquet histórico con 2020."""

import json
from pathlib import Path

import geopandas as gpd
import pandas as pd

from .config import DENUE_PATH, MUNICIPALITIES_PATH, RAW_DIR, SECTIONS_PATH, WEB_JSON_PATH


def section_boundaries() -> gpd.GeoDataFrame:
    """Polígonos originales en metros, sin simplificar, para áreas y cruces espaciales."""
    frame = gpd.read_file(SECTIONS_PATH, columns=["MUNICIPIO", "SECCION"])
    frame.columns = frame.columns.str.lower()
    frame["seccion_id"] = frame.seccion.astype(str).str.zfill(4)
    frame["municipio_id"] = frame.municipio.astype(str).str.zfill(3)
    if (len(frame) != 1122 or not frame.seccion_id.is_unique
            or frame.municipio_id.nunique() != 106 or not frame.crs.is_projected
            or not frame.is_valid.all() or not frame.geometry.is_valid_coverage()):
        raise ValueError("Cartografía incompleta o inválida")
    return frame.drop(columns="municipio").set_index("seccion_id").sort_index()


def percentage(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    """Un cero observado es válido; sin base no hay porcentaje."""
    return (numerator * 100 / denominator.where(denominator > 0)).round(2)


def indicators(census: pd.DataFrame) -> pd.DataFrame:
    result = census[["POBTOT", "VIVPARH_CV", "VPH_INTER", "GRAPROES"]].rename(
        columns={"POBTOT": "pobtot", "VIVPARH_CV": "viviendas", "VPH_INTER": "con_internet",
                 "GRAPROES": "escolaridad"}
    )
    for name, column in {"internet": "VPH_INTER", "pc": "VPH_PC", "celular": "VPH_CEL",
                         "autos": "VPH_AUTOM"}.items():
        result[f"pct_{name}"] = percentage(census[column], census.VIVPARH_CV)
    result["pct_solteros"] = percentage(census.P12YM_SOLT, census.P_12YMAS)
    result["pct_ocupados"] = percentage(census.POCUPADA, census.PEA)
    result["pct_pea"] = percentage(census.PEA, census.P_12YMAS)
    if result.filter(like="pct_").gt(100).any().any() or result.lt(0).any().any():
        raise ValueError("Indicador censal fuera de rango")
    return result


def census_layers():
    """Los totales administrativos del ITER no son una suma de secciones electorales."""
    shapes = section_boundaries()
    municipalities = pd.read_csv(RAW_DIR / "censo_2020_municipios.csv", dtype={"MUN": str}).set_index("MUN")
    sections = pd.read_csv(RAW_DIR / "censo_2020_secciones.csv", dtype={"SECCION": str})
    sections.index = sections.SECCION.str.zfill(4)
    if (not sections.index.sort_values().equals(shapes.index)
            or not municipalities.index.is_unique
            or set(municipalities.index) != {"000", *shapes.municipio_id}
            or sections.isna().any().any() or municipalities.drop("000").isna().any().any()):
        raise ValueError("Las claves censales no coinciden con la cartografía")
    for column in sections.columns.difference(["SECCION", "GRAPROES"]):
        total = municipalities.loc["000", column]
        if total != sections[column].sum() or total != municipalities.drop("000")[column].sum():
            raise ValueError(f"Totales censales inconsistentes: {column}")

    municipal = shapes[["municipio_id", "geometry"]].dissolve("municipio_id", method="coverage")
    municipal = municipal.join(indicators(municipalities)).join(
        municipalities[["NOM_MUN", "LAT", "LON"]].rename(
            columns={"NOM_MUN": "nombre_municipio", "LAT": "lat", "LON": "lon"}
        )
    )
    municipal["municipio_id"] = municipal.index
    local = shapes.join(indicators(sections))
    local["seccion_id"] = local.index
    local["nombre_municipio"] = local.municipio_id.map(municipal.nombre_municipio)
    local["nombre_zona"] = local.nombre_municipio + " · " + local.seccion_id
    for frame in (municipal, local):
        frame["densidad_pob"] = (frame.pobtot * 1_000_000 / frame.area).round(2)
    state = indicators(municipalities.loc[["000"]]).to_dict("records")[0]
    state["densidad_pob"] = round(state["pobtot"] * 1_000_000 / municipal.area.sum(), 2)
    return municipal, local, state


def write_layer(path: Path, frame: gpd.GeoDataFrame, tolerance_m: int, **metadata):
    """Simplifica bordes compartidos como una sola cobertura; una línea por territorio."""
    web = frame.set_geometry(frame.geometry.simplify_coverage(tolerance_m)).to_crs(4326)
    web.geometry = web.geometry.set_precision(0.000001)
    if not web.is_valid.all() or web.is_empty.any():
        raise ValueError("La simplificación produjo geometrías inválidas")
    header = {"type": "FeatureCollection", "censo": 2020, **metadata}
    features = (json.dumps(f, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
                for f in web.iterfeatures())
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(header, ensure_ascii=False)[:-1] + ', "features": [\n'
                    + ",\n".join(features) + "\n]}\n", encoding="utf-8")


def export_census():
    municipal, local, state = census_layers()
    write_layer(MUNICIPALITIES_PATH, municipal, 65, estatal=state)
    write_layer(WEB_JSON_PATH, local, 8)


def load_atlas(nivel: str = "municipios") -> gpd.GeoDataFrame:
    """GeoDataFrame en WGS84 con el censo y las dos ediciones del DENUE del visor."""
    if nivel not in {"municipios", "secciones"}:
        raise ValueError("El nivel debe ser municipios o secciones")
    municipal, local, _ = census_layers()
    frame = (municipal if nivel == "municipios" else local).to_crs(4326)
    data = json.loads(DENUE_PATH.read_text(encoding="utf-8"))
    current, prior = data["actual"], data["anterior"]
    frame = frame.join(pd.DataFrame.from_dict(current[nivel], orient="index"), validate="1:1")
    frame["anterior"] = pd.Series({k: v["total"] for k, v in prior[nivel].items()})
    frame["cambio"] = frame.total - frame.anterior
    frame.attrs.update(censo=2020, denue=current["fecha"], anterior=prior["fecha"])
    return frame
