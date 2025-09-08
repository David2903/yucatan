# 🗺️ Análisis Socioeconómico y Geoespacial de Yucatán

Este proyecto es un análisis detallado de la estructura socioeconómica del estado de Yucatán, México, a nivel de sección electoral, utilizando datos del censo. El objetivo es identificar y visualizar patrones geográficos a través de una serie de análisis, desde la exploración inicial hasta la segmentación por medio de Machine Learning (K-Means).

---

## 🚀 Estructura del Proyecto

El análisis está dividido en una serie de notebooks secuenciales que cuentan una historia:

1.  **`01_Exploracion_Inicial.ipynb`**: Carga de datos, limpieza básica y una primera visualización del estado.
2.  **`02_Analisis_Tematico.ipynb`**: Cálculo de indicadores derivados (densidades, porcentajes) para un análisis más profundo.
3.  **`03_Segmentacion.ipynb`**: Aplicación de un modelo de K-Means para descubrir "zonas socioeconómicas" de forma automática, respetando el contexto de la Zona Metropolitana de Mérida vs. el Interior del Estado.

## 📊 Fuentes de Datos

* **Datos Estadísticos:** INEGI, Censo de Población y Vivienda 2010.
* **Datos Geoespaciales:** Shapefile del marco geoestadístico del INEGI.
* **Estructura Geográfica:** Archivos `info.json` con la relación de municipios, cabeceras y distritos.

## ⚙️ Cómo Ejecutar este Proyecto

Para replicar este análisis, sigue estos pasos:

1.  **Clona el repositorio:**
    ```bash
    git clone [URL_DE_TU_REPOSITORIO]
    cd analisis_yucatan
    ```
2.  **Instala las dependencias:**
    ```bash
    pip install -r requirements.txt
    ```
3.  **Ejecuta los notebooks:** Abre la carpeta en Jupyter Lab o Jupyter Notebook y ejecuta los cuadernos en orden numérico.
