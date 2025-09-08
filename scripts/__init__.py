# src/__init__.py

# Importamos las clases y funciones más importantes para que sean fáciles de acceder.
from .indicators import Indicador, CatalogoIndicadores
from .mapping import plot_mapa_coropletico

# Definimos qué se importa cuando alguien hace 'from src import *'
__all__ = [
    "Indicador",
    "CatalogoIndicadores",
    "plot_mapa_coropletico",
]
