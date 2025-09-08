# src/indicators.py (Versión Final Verificada)

import pandas as pd
from dataclasses import dataclass
from pathlib import Path

@dataclass(frozen=True)
class Indicador:
    id: str
    definicion: str
    unidad: str
    fuente: str
    tema: str

class CatalogoIndicadores:
    def __init__(self, df_catalogo: pd.DataFrame):
        self._indicadores = self._procesar_catalogo(df_catalogo)

    def _procesar_catalogo(self, df: pd.DataFrame) -> dict[str, Indicador]:
        df.columns = df.columns.str.lower().str.strip().str.replace(' ', '_')

        mapeo = {
            'indicador': 'id', 'definicion': 'definicion',
            'unidad_de_medida': 'unidad', 'fuente': 'fuente', 'tema': 'tema'
        }
        df = df.rename(columns=mapeo)

        columnas_necesarias = list(mapeo.values())
        df = df.loc[:, df.columns.isin(columnas_necesarias)]
        df = df.dropna(subset=['id']).fillna('No disponible')

        indicadores_dict = {}
        for _, row in df.iterrows():
            row_dict = row.to_dict()
            if len(row_dict) == len(Indicador.__annotations__):
                indicador = Indicador(**row_dict)
                indicadores_dict[indicador.id.lower()] = indicador
        return indicadores_dict

    def buscar(self, indicador_id: str) -> Indicador:
        indicador = self._indicadores.get(indicador_id.lower())
        if not indicador:
            raise KeyError(f"Indicador '{indicador_id}' no encontrado.")
        return indicador

    @classmethod
    def desde_archivo(cls, ruta_excel: Path):
        if not ruta_excel.exists():
            raise FileNotFoundError(f"Archivo de catálogo no encontrado en {ruta_excel}")
        return cls(pd.read_excel(ruta_excel))

    def __len__(self):
        return len(self._indicadores)

    def __repr__(self):
        return f"<Catalogo con {len(self)} indicadores>"
