"""
Yucatán Análisis v2.0 - Configuration
======================================
Centralized configuration for paths, colors, and constants.
Edit this file to customize the platform behavior.
"""

from pathlib import Path

# =============================================================================
# PATHS
# =============================================================================

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
PUBLIC_DIR = BASE_DIR / "public" / "data"
EXPORTS_DIR = BASE_DIR / "exports"

# Data Files
PARQUET_PATH = PROCESSED_DIR / "atlas_socioeconomico_final.geoparquet"
GEOJSON_PATH = RAW_DIR / "seccion.json"
METADATA_PATH = RAW_DIR / "info.xlsx"
WEB_JSON_PATH = PUBLIC_DIR / "yucatan_viral.json"
MUNICIPALITIES_PATH = PUBLIC_DIR / "municipios.json"
DENUE_PATH = PUBLIC_DIR / "denue.json"
SECTIONS_PATH = RAW_DIR / "yucatan" / "SECCION.shp"

# =============================================================================
# BRAND COLORS (Beyo Tech)
# =============================================================================

COLORS = {
    "bg_dark": "#0F172A",
    "bg_gradient": "#1E1B4B",
    "purple_dark": "#312E81",
    "purple_mid": "#7C3AED",
    "purple_light": "#C4B5FD",
    "accent_gold": "#F59E0B",
    "text_primary": "#E2E8F0",
    "text_muted": "#94A3B8",
    "success": "#10B981",
    "warning": "#F59E0B",
    "error": "#EF4444",
}

PALETTES = {
    "beyo_gradient": ["#312E81", "#4C1D95", "#6D28D9", "#7C3AED", "#8B5CF6", "#A78BFA", "#C4B5FD"],
    "magma": ["#000004", "#3B0F70", "#8C2981", "#DE4968", "#FE9F6D", "#FCFDBF"],
    "viridis": ["#440154", "#414487", "#2A788E", "#22A884", "#7AD151", "#FDE725"],
}

# =============================================================================
# BEYO INVESTMENT SCORE WEIGHTS
# =============================================================================

BEYO_SCORE_WEIGHTS = {
    "education": 0.40,
    "technology": 0.30,
    "purchasing_power": 0.30,
}

BEYO_TIERS = {
    "Emergente": (0, 25, "🔴"),
    "Crecimiento": (25, 50, "🟡"),
    "Consolidada": (50, 75, "🟢"),
    "Zona Joya": (75, 100, "💎"),
}

# =============================================================================
# VIRAL STORIES CONFIGURATION
# =============================================================================

VIRAL_STORIES = [
    {
        "id": "singles",
        "name": "💘 ¿Dónde están los solteros?",
        "description": "Densidad de población soltera por sección",
        "indicator": "single_density",
        "palette": "beyo_gradient",
    },
    {
        "id": "money",
        "name": "💰 ¿Dónde está el dinero?",
        "description": "Poder adquisitivo (viviendas con automóvil)",
        "indicator": "purchasing_power",
        "palette": "beyo_gradient",
    },
    {
        "id": "connected",
        "name": "🔌 ¿Zonas conectadas?",
        "description": "Índice de conectividad digital",
        "indicator": "connectivity_index",
        "palette": "viridis",
    },
    {
        "id": "brains",
        "name": "🧠 ¿Dónde están los cerebros?",
        "description": "Grado promedio de escolaridad",
        "indicator": "education_level",
        "palette": "magma",
    },
    {
        "id": "investment",
        "name": "💎 Zonas Joya",
        "description": "Beyo Investment Score (índice compuesto)",
        "indicator": "beyo_investment_score",
        "palette": "beyo_gradient",
    },
]

# =============================================================================
# CLUSTERING CONFIGURATION
# =============================================================================

CLUSTER_FEATURES = [
    "single_density",
    "purchasing_power",
    "connectivity_index",
    "education_level",
    "economic_activity",
    "housing_quality",
]

CLUSTER_PROFILES = [
    "Zonas Premium",
    "Centros Urbanos Consolidados",
    "Áreas en Desarrollo",
    "Periferias Emergentes",
    "Comunidades Rurales",
]

# =============================================================================
# MAP SETTINGS
# =============================================================================

MAP_CENTER = [20.97, -89.62]  # Mérida, Yucatán
MAP_ZOOM = 10
MAP_TILES = "CartoDB dark_matter"

# =============================================================================
# SOCIAL MEDIA SETTINGS
# =============================================================================

HASHTAGS = "#YucatanInmobiliario #MeridaRealEstate #InversionYucatan #BeyoTech #ZonasJoya #DatosReales"

FIRE_EMOJIS = ["", "🔥", "🔥🔥", "⚡️🔥", "⚡️🔥💥", "🚀⚡️🔥💥"]
