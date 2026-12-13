"""Atlas de Yucatán y herramientas históricas de análisis."""

__version__ = "3.0.0"
__author__ = "Beyo Tech"

__all__ = [
    "load_atlas",
    "YucatanAnalytics",
    "SocioeconomicAnalyzer",
    "get_engine",
    "analyze_territory",
    "__version__"
]


def __getattr__(name):
    # El actualizador no necesita cargar scikit-learn ni el GeoParquet histórico.
    if name == "load_atlas":
        from .atlas import load_atlas
        return load_atlas
    if name in {"YucatanAnalytics", "get_engine"}:
        from . import engine
        return getattr(engine, name)
    if name in {"SocioeconomicAnalyzer", "analyze_territory"}:
        from . import analytics
        return getattr(analytics, name)
    raise AttributeError(name)
