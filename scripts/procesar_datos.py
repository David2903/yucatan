#!/usr/bin/env python3
"""
Yucatán Análisis - Procesador de Datos Virales
Genera un GeoJSON optimizado con capas temáticas para mapas interactivos.
"""

import geopandas as gpd
import json
from pathlib import Path

# Configuración de rutas
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / 'data'
OUTPUT_DIR = BASE_DIR / 'public' / 'data'
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

print("🚀 Yucatán Análisis - Procesador de Datos Virales")
print("=" * 50)

# --- 1. CARGAR DATOS ---
print("\n📂 Cargando datos...")

# Cargar el GeoParquet (ya tiene geometría + datos socioeconómicos)
parquet_path = DATA_DIR / 'processed' / 'atlas_socioeconomico_final.geoparquet'
gdf = gpd.read_parquet(parquet_path)
print(f"   ✅ Parquet cargado: {len(gdf)} secciones, {len(gdf.columns)} columnas")

# --- 2. CALCULAR CAPAS VIRALES ---
print("\n🧮 Calculando capas virales...")

# Convertir a minúsculas para consistencia
gdf.columns = gdf.columns.str.lower()

# Eliminar columnas duplicadas DESPUÉS de convertir a minúsculas (SECCION -> seccion duplicado)
gdf = gdf.loc[:, ~gdf.columns.duplicated()]

# 💘 Zona de Solteros: % de población 12+ años que es soltera
gdf['pct_solteros'] = (gdf['p12ym_solt'] / gdf['p_12ymas'].replace(0, 1)) * 100

# 💰 Zona de Poder (Autos): % de viviendas con automóvil
gdf['pct_autos'] = (gdf['vph_autom'] / gdf['tvivpar'].replace(0, 1)) * 100

# 🧠 Zona de Cerebros: Grado promedio de escolaridad (ya está calculado)
gdf['escolaridad'] = gdf['graproes']

# 💼 Zona Godín: % de población ocupada
gdf['pct_ocupados'] = (gdf['pocupada'] / gdf['pobtot'].replace(0, 1)) * 100

print("   ✅ 💘 Zona de Solteros calculada")
print("   ✅ 💰 Zona de Poder (Autos) calculada")
print("   ✅ 🧠 Zona de Cerebros calculada")
print("   ✅ 💼 Zona Godín calculada")

# --- 3. SELECCIONAR COLUMNAS PARA EXPORTACIÓN ---
print("\n🧹 Limpiando y optimizando...")

columns_to_keep = [
    'seccion',           # ID único
    'nombre_zona',       # Nombre descriptivo
    'macro_zona',        # Clasificación macro
    'pobtot',            # Población total
    'densidad_pob',      # Densidad poblacional
    # Capas virales calculadas
    'pct_solteros',
    'pct_autos',
    'escolaridad',
    'pct_ocupados',
    # Geometría (siempre se mantiene automáticamente)
    'geometry'
]

# Filtrar solo columnas existentes
columns_to_keep = [c for c in columns_to_keep if c in gdf.columns]
gdf_clean = gdf[columns_to_keep].copy()

# Redondear valores para reducir tamaño
for col in ['pct_solteros', 'pct_autos', 'escolaridad', 'pct_ocupados', 'densidad_pob']:
    if col in gdf_clean.columns:
        gdf_clean[col] = gdf_clean[col].round(2)

# Simplificar geometrías para reducir tamaño (tolerance en grados ~100m)
gdf_clean['geometry'] = gdf_clean['geometry'].simplify(tolerance=0.001, preserve_topology=True)

print(f"   ✅ Reducido a {len(gdf_clean.columns)} columnas")

# --- 4. REPROJECTAR A WGS84 (EPSG:4326) ---
print("\n🌍 Reproyectando a WGS84...")
if gdf_clean.crs and gdf_clean.crs != "EPSG:4326":
    gdf_clean = gdf_clean.to_crs("EPSG:4326")
print(f"   ✅ CRS: {gdf_clean.crs}")

# --- 5. EXPORTAR A GEOJSON ---
print("\n💾 Exportando GeoJSON optimizado...")

output_path = OUTPUT_DIR / 'yucatan_viral.json'
gdf_clean.to_file(output_path, driver='GeoJSON')

# Verificar tamaño
file_size = output_path.stat().st_size / (1024 * 1024)
print(f"   ✅ Archivo guardado: {output_path}")
print(f"   📦 Tamaño: {file_size:.2f} MB")

# --- 6. ESTADÍSTICAS FINALES ---
print("\n📊 Estadísticas de las Capas Virales:")
print("-" * 50)
stats_cols = ['pct_solteros', 'pct_autos', 'escolaridad', 'pct_ocupados']
for col in stats_cols:
    if col in gdf_clean.columns:
        print(f"   {col}: min={gdf_clean[col].min():.1f}, max={gdf_clean[col].max():.1f}, mean={gdf_clean[col].mean():.1f}")

print("\n✨ ¡Procesamiento completado con éxito!")
print(f"   Archivo listo para el visor web: {output_path}")
