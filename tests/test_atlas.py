import json
import unittest

import pandas as pd

from src import load_atlas
from src.atlas import census_layers, percentage
from src.config import DENUE_PATH, MUNICIPALITIES_PATH, WEB_JSON_PATH
from src.denue import SECTORS


class AtlasTest(unittest.TestCase):
    def test_percentage_distinguishes_zero_and_unknown(self):
        values = percentage(pd.Series([0, 2, 3, None]), pd.Series([2, 0, 4, 1]))
        self.assertEqual(values[0], 0)
        self.assertTrue(pd.isna(values[1]))
        self.assertEqual(values[2], 75)
        self.assertTrue(pd.isna(values[3]))

    def test_official_totals_and_geographic_levels(self):
        municipal, local, state = census_layers()
        self.assertEqual((len(municipal), len(local)), (106, 1122))
        self.assertEqual(state["pobtot"], 2_320_898)
        self.assertEqual(state["con_internet"], 339_142)
        self.assertEqual(state["pct_internet"], 51.63)
        self.assertEqual(municipal.loc["050", "pobtot"], 995_129)
        self.assertEqual(municipal.loc["013", "nombre_municipio"], "Conkal")
        self.assertEqual(local.loc["0254", "pobtot"], 17_022)
        # Estas claves no estaban en el Excel de 2010 y figuraban con ceros en el GeoParquet.
        self.assertEqual(local.loc["1130":"1133", "pobtot"].tolist(), [1958, 5, 16, 1290])
        self.assertEqual((local.pct_internet == 0).sum(), 8)
        for frame in (municipal, local):
            self.assertEqual(frame.pobtot.sum(), state["pobtot"])
            self.assertTrue(frame.filter(like="pct_").apply(lambda col: col.between(0, 100)).all().all())

    def test_published_snapshots_match_map_and_totals(self):
        data = json.loads(DENUE_PATH.read_text())
        self.assertGreater(data["actual"]["fecha"], data["anterior"]["fecha"])
        for level, path in [("municipios", MUNICIPALITIES_PATH), ("secciones", WEB_JSON_PATH)]:
            layer = json.loads(path.read_text())
            self.assertEqual(layer["censo"], 2020)
            ids = [feature["id"] for feature in layer["features"]]
            self.assertEqual(len(ids), len(set(ids)))
            self.assertEqual(sum(f["properties"]["pobtot"] for f in layer["features"]), 2_320_898)
            for release in data.values():
                counts = release[level]
                self.assertEqual(set(ids), set(counts))
                for row in counts.values():
                    self.assertEqual(row["total"], sum(row[k] for k in SECTORS))
                    self.assertTrue(all(type(v) is int and v >= 0 for v in row.values()))
                missing = release["sin_seccion"] if level == "secciones" else 0
                total = sum(row["total"] for row in counts.values())
                self.assertGreater(total, 100_000)
                self.assertEqual(total + missing, release["estatal"]["total"])
                self.assertLess(missing, total * 0.01)
                if level == "municipios":
                    for sector in SECTORS:
                        self.assertEqual(sum(row[sector] for row in counts.values()), release["estatal"][sector])

    def test_python_access(self):
        frame = load_atlas("secciones")
        self.assertEqual(frame.crs.to_epsg(), 4326)
        self.assertFalse(frame.total.isna().any())
        self.assertTrue(frame.cambio.eq(frame.total - frame.anterior).all())
        with self.assertRaises(ValueError):
            load_atlas("inexistente")
