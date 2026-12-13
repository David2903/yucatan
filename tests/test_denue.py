import io
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import BadZipFile, ZipFile

import geopandas as gpd
from shapely import box

from src import denue


def archive(date="2025-05-20", rows=None, lower=False):
    header = "ID,CVE_ENT,CVE_MUN,CODIGO_ACT,LONGITUD,LATITUD,IGNORADO"
    if lower:
        header = header.lower()
    csv = header + "\r\n" + "\r\n".join(rows or [
        "1,31,001,461110,-89,20.5,no publicar",
        "2,31,002,722511,-88.5,20.5,no publicar",
    ])
    buffer = io.BytesIO()
    with ZipFile(buffer, "w") as file:
        file.writestr("conjunto_de_datos/denue_inegi_31_.csv", csv)
        file.writestr("metadatos/metadatos_denue.txt", f"Temporal: {date}\r\n")
    return buffer.getvalue()


class UpdateTest(unittest.TestCase):
    def setUp(self):
        self.shapes = gpd.GeoDataFrame({
            "seccion_id": ["0001", "0002", "0003"],
            "municipio_id": ["001", "002", "002"],
            "geometry": [box(-90, 20, -89, 21), box(-89, 20, -88, 21), box(-88, 20, -87, 21)],
        }, crs=4326).set_index("seccion_id")
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "denue.json"
        self.enterContext(patch.object(denue, "MIN_ESTABLISHMENTS", 2))
        self.enterContext(patch.object(denue, "section_boundaries", return_value=self.shapes))
        self.download = self.enterContext(patch.object(denue, "download"))

    def bootstrap(self):
        self.download.side_effect = [archive(), archive("2024-11-01", lower=True)]
        self.assertTrue(denue.update(self.path, previous_month="2024-11"))
        self.download.side_effect = None

    def test_boundary_points_counted_once_and_only_aggregates_published(self):
        data = denue.aggregate(archive(), self.shapes)
        self.assertEqual(data["estatal"]["total"], 2)
        self.assertEqual(data["secciones"]["0001"]["comercio"], 1)
        self.assertEqual(data["secciones"]["0002"]["alojamiento_comida"], 1)
        self.assertEqual(data["secciones"]["0003"]["total"], 0)
        self.assertNotIn("no publicar", json.dumps(data))

    def test_no_rewrite_and_rotation_only_for_new_editions(self):
        self.bootstrap()
        stat = self.path.stat()
        self.download.return_value = archive(lower=True)
        self.assertFalse(denue.update(self.path))
        self.assertEqual(stat.st_mtime_ns, self.path.stat().st_mtime_ns)
        self.download.return_value = archive("2025-05-22")
        self.assertTrue(denue.update(self.path))
        self.assertEqual(json.loads(self.path.read_text())["anterior"]["fecha"], "2024-11-01")
        self.download.return_value = archive("2025-11-26")
        self.assertTrue(denue.update(self.path))
        saved = json.loads(self.path.read_text())
        self.assertEqual(saved["anterior"]["fecha"], "2025-05-22")
        self.assertEqual(saved["actual"]["fecha"], "2025-11-26")

    def test_invalid_download_never_replaces_last_working_copy(self):
        self.bootstrap()
        before = self.path.read_bytes()
        first = "1,31,001,461110,-89,20.5,"
        for bad in [
            b"<html>Error</html>", archive("sin fecha"), archive("2024-05-20"),
            archive(rows=[first]), archive(rows=[first, first]),
            archive(rows=[first, "2,32,002,722511,-88,20,"]),
            archive(rows=[first, "2,31,002,722511,-87,10,"]),
        ]:
            self.download.return_value = bad
            with self.assertRaises((ValueError, BadZipFile)):
                denue.update(self.path)
            self.assertEqual(before, self.path.read_bytes())
        self.download.side_effect = TimeoutError
        with self.assertRaises(TimeoutError):
            denue.update(self.path)
        self.assertEqual(before, self.path.read_bytes())
