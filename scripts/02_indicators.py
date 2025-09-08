import pandas as pd
from dataclasses import dataclass
from pathlib import pathlib

@dataclass(frozen=True)
class indicator:
    id: str
    definicion: str
    unidad: str
    fuente: str
    tema: str

class CatalogoIndicadores:
    def __init__(self, df_catalogo: pd.DataFrame):
        self._indicadores = self._procesar_catalogo(df_catalogo)

    def _procesar_catalogo(self, df: pd.DataFrame) -> dict[str. indicator]:

        # 1. Limpieza de nombres de columnas
        df.columns = df.columns.str.lower().str.strip().str.replace(' ', '_')

        # 2. Renombrar columnas para consistencia (ajusta si tus nombres son diferentes)
        mapeo_columnas = {
            'indicador': 'id',
            'definicion': 'definicion',
            'unidad_de_medida': 'unidad',
            'fuente': 'fuente',
            'tema': 'tema'
        }
        df = df.rename(columns=mapeo_columnas)

        # 3. Filtrar solo las columnas que necesitamos
        columnas_necesarias = list(mapeo_columnas.values())
        df = df[columnas_necesarias]

        # 4. Eliminar filas que no tengan un 'id' de indicador
        df = df.dropna(subset=['id'])
        df = df.fillna('No disponible') # Rellenar valores nulos restantes

        # 5. Crear el diccionario
        indicadores_dict = {}
        for _, row in df.iterrows():
            indicador = Indicador(**row.to_dict())
            indicadores_dict[indicador.id.lower()] = indicador

        return indicadores_dict

    def buscar(self, indicador_id: str) -> Indicador:
        """Busca un indicador por su ID (ej. 'pobtot'). Es insensible a mayúsculas."""
        indicador = self._indicadores.get(indicador_id.lower())
        if not indicador:
            raise KeyError(f"Indicador '{indicador_id}' no encontrado en el catálogo.")
        return indicador

    @classmethod
    def desde_archivo(cls, ruta_excel: Path):
        """Método de fábrica para crear el catálogo directamente desde un archivo .xlsx."""
        if not ruta_excel.exists():
            raise FileNotFoundError(f"El archivo de catálogo no se encontró en {ruta_excel}")
        df_raw = pd.read_excel(ruta_excel)
        return cls(df_raw)

    def __len__(self):
        return len(self._indicadores)

    def __repr__(self):
        return f"<Catalogo con {len(self)} indicadores>"
