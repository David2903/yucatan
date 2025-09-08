import geopaandaas as gpd
import matplotlib.pyplot as plt
from src.indicators import CatalogoIndicadores

def plot_mapa_coropletico(
    gdf: gpd.GeoDataFrame,
    columna: str,
    catalogo: CatalogoIndicadores,
    titulo: str = None,
    cmap: str = 'viridis'
):
    """
    Genera un mapa coroplético inteligente y auto-etiquetado.

    Args:
        gdf (gpd.GeoDataFrame): El GeoDataFrame con los datos y la geometría.
        columna (str): El nombre de la columna a visualizar (ej. 'pobtot').
        catalogo (CatalogoIndicadores): El objeto catálogo para obtener metadatos.
        titulo (str, optional): Título personalizado. Si es None, se genera automáticamente.
        cmap (str, optional): El mapa de colores a usar.
    """
    try:
        # 1. Usar el catálogo para obtener la definición del indicador
        info_indicador = catalogo.buscar(columna)
        titulo_mapa = titulo if titulo else info_indicador.definicion
        etiqueta_leyenda = info_indicador.unidad
    except KeyError as e:
        # Si el indicador no está en el catálogo, usamos valores por defecto
        print(f"Advertencia: {e}. Se usarán etiquetas genéricas.")
        titulo_mapa = titulo if titulo else f"Mapa de '{columna}'"
        etiqueta_leyenda = "Valor"

    # 2. Crear la figura y los ejes para el mapa
    fig, ax = plt.subplots(1, 1, figsize=(12, 12))

    # 3. Ploteo del mapa
    gdf.plot(
        column=columna,
        ax=ax,
        legend=True,
        cmap=cmap,
        legend_kwds={
            'label': etiqueta_leyenda,
            'orientation': "horizontal"
        }
    )

    # 4. Estética y limpieza del mapa
    ax.set_title(titulo_mapa, fontdict={'fontsize': '16', 'fontweight': '3'})
    ax.set_axis_off()

    # 5. Mostrar el mapa
    plt.show()
