"""Fondo regional sin teselas remotas: Natural Earth 1:10m, dominio público."""

import io
import json
from pathlib import Path
from urllib.request import urlopen

import geopandas as gpd
import shapely

EXTENT = (-96, 15, -81, 27)
DESTINATION = Path(__file__).resolve().parents[1] / "public" / "data" / "contexto.json"


def layer(name, kind="cultural"):
    url = f"https://naturalearth.s3.amazonaws.com/10m_{kind}/ne_10m_{name}.zip"
    with urlopen(url, timeout=60) as response:
        return gpd.read_file(io.BytesIO(response.read()), bbox=EXTENT)


def feature(name, frame):
    shapes = frame.geometry.intersection(shapely.box(*EXTENT))
    geometry = shapes.union_all().simplify(0.0015)
    return {
        "type": "Feature",
        "properties": {"tipo": name},
        "geometry": json.loads(shapely.to_geojson(shapely.set_precision(geometry, 0.0001))),
    }


if __name__ == "__main__":
    limits = layer("admin_1_states_provinces_lines")
    roads = layer("roads")
    features = [
        feature("tierra", layer("land", "physical")),
        feature("limites", limits[(limits.NAME_L != "Yucatán") & (limits.NAME_R != "Yucatán")]),
        feature("caminos", roads[roads["type"].isin(["Major Highway", "Secondary Highway"])]),
    ]
    context = {"type": "FeatureCollection", "features": features}
    DESTINATION.write_text(json.dumps(context, separators=(",", ":")) + "\n", encoding="utf-8")
