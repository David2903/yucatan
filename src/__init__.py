"""
Yucatán Análisis v2.0
=====================
A professional geospatial data science platform for socioeconomic 
analysis of Yucatán, Mexico.

Developed by Beyo Tech - Territorial Intelligence

Modules:
    engine: Core data loading and viral index calculations
    analytics: ML-powered clustering, comparison, and lead generation

Example:
    >>> from src import YucatanAnalytics, SocioeconomicAnalyzer
    >>> engine = YucatanAnalytics()
    >>> gdf = engine.load_data()
    >>> analyzer = SocioeconomicAnalyzer(gdf)
"""

__version__ = "2.0.0"
__author__ = "Beyo Tech"

from .engine import YucatanAnalytics, get_engine
from .analytics import SocioeconomicAnalyzer, analyze_territory

__all__ = [
    "YucatanAnalytics",
    "SocioeconomicAnalyzer", 
    "get_engine",
    "analyze_territory",
    "__version__"
]
