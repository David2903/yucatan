import pandas as pd
import geopandas as gpd
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = BASE_DIR / 'data' / 'raw'
PROCESSED_DATA_DIR = BASE_DIR / 'data' / 'processed'

PROCESSED_DATA_DIR.mkdir(exist_ok=True)
print('[+] Inicio del dataset maestro')


shapefile_path = RAW_DATA_DIR / 'yucatan' / 'SECCION.shp'
gdf_secciones = gpd.read_file(shapefile_path)
print('[+] Archivos cargados')

params_path = RAW_DATA_DIR / "yucatan.xlsx"
df_params = pd.read_excel(params_path)

print(f"[+] Geometrías cargadas: {len(gdf_secciones)} polígonos.")
print(f"[+] Parámetros cargados: {df_params.shape[0]} filas, {df_params.shape[1]} columnas.")

# --- 3. LIMPIEZA Y ESTANDARIZACIÓN ---
print("[+] Limpiando y estandarizando datos...")

# a) Limpiar nombres de columnas del DataFrame de parámetros
#    Convertimos a minúsculas, sin espacios, para fácil acceso. 'POBTOT' -> 'pobtot'
df_params.columns = df_params.columns.str.lower().str.strip()

# b) Asegurar que las columnas clave para la unión sean del mismo tipo de dato
#    Un error común es intentar unir un número (64) con un texto ("64").
#    Convertimos ambas a enteros para una unión perfecta.
gdf_secciones['SECCION'] = pd.to_numeric(gdf_secciones['SECCION'], errors='coerce').astype('Int64')
df_params['seccion'] = pd.to_numeric(df_params['seccion'], errors='coerce').astype('Int64')

# c) Eliminar secciones nulas que pudieron resultar de la conversión
gdf_secciones.dropna(subset=['SECCION'], inplace=True)
df_params.dropna(subset=['seccion'], inplace=True)

# --- 4. UNIÓN DE DATOS (MERGE) ---
print("[+] Uniendo geometría con parámetros...")
master_gdf = gdf_secciones.merge(
    df_params,
    left_on='SECCION',   # Columna clave en el archivo de geometrías
    right_on='seccion', # Columna clave en el archivo de parámetros
    how='left'          # 'left' para mantener todas las geometrías, incluso si no tienen datos.
)

print(f"[+] Tamaño del GeoDataFrame maestro: {master_gdf.shape}")

# --- 5. GUARDAR EL RESULTADO ---
# Guardamos nuestro trabajo en un formato eficiente y moderno.
output_path = PROCESSED_DATA_DIR / "yucatan_secciones.geoparquet"
master_gdf.to_parquet(output_path)

print(f"[+] Dataset maestro guardado en: {output_path}")
