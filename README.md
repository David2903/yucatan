# Atlas Yucatán

Explora **106 municipios y 1,122 secciones electorales** con el Directorio Estadístico
Nacional de Unidades Económicas (DENUE) y el Censo de Población y Vivienda 2020 del
INEGI. El directorio se actualiza cuando cambia la publicación oficial. Las cifras
censales conservan su año de referencia.

## Abrir el mapa

Desde la raíz del repositorio, sin instalar paquetes ni configurar claves:

```bash
python3 -m http.server 8080 --bind 127.0.0.1 --directory public
```

Abre [el atlas local](http://127.0.0.1:8080/). Usa HTTP, no `file://`: el navegador
carga módulos y datos JSON. Para alojarlo como sitio estático basta servir `public/`.
La cartografía regional, la fuente, los iconos y Leaflet están incluidos. Las calles
de [OpenStreetMap](https://www.openstreetmap.org/copyright) se solicitan al acercar
el mapa; el atlas sigue funcionando si no cargan.

- Pulsa `/` y busca `Merida` o `0254`. Elige **Ver secciones** para acotar el mapa al municipio.
- Selecciona uno de los 20 indicadores. El mapa, las cifras, el ranking y la tabla usan el mismo indicador. En la web puedes copiar la URL, por ejemplo [internet en la sección 0254](http://127.0.0.1:8080/#nivel=secciones&zona=0254&indicador=pct_internet).
- **Comparar** muestra dos territorios y la diferencia A − B. Desde una ficha sugiere otro con un número de viviendas similar para los indicadores de vivienda, o población similar para los demás. Puedes cambiar ambos. Las diferencias entre porcentajes se muestran en puntos porcentuales.
- **Exportar CSV** descarga la selección del mapa o, desde **Tabla**, todas las filas filtradas en el orden elegido. Incluye las fechas de las fuentes. Importa las claves como texto para mantener los ceros iniciales.

## Actualización automática

1. [GitHub Actions](.github/workflows/denue.yml) consulta el [ZIP estatal del DENUE](https://www.inegi.org.mx/contenidos/masiva/denue/denue_31_csv.zip) los lunes a las **06:17 (Ciudad de México)**. También se puede lanzar desde **Actions → Actualizar DENUE de Yucatán → Run workflow** en la rama predeterminada. Requiere que el flujo esté en esa rama, Actions esté habilitado y el bot pueda escribir en ella. GitHub puede desactivar la programación tras 60 días sin actividad en repositorios públicos.
2. El [actualizador](src/denue.py) procesa el ZIP en memoria. Verifica formato, fecha, identificadores únicos, cobertura de los 106 municipios, códigos SCIAN y coordenadas. Rechaza cortes anteriores, menos de 100,000 registros, caídas superiores al 10 % o más del 1 % sin sección asignable. Solo reemplaza [denue.json](public/data/denue.json) tras validar el corte y solo hace commit si cambia y pasa las pruebas. Una corrección del mismo mes no desplaza la edición de referencia.
3. El visor abre la copia incluida y revisa la publicada cada 30 minutos mientras está visible, o al volver si ya corresponde. Un sitio estático **HTTPS** también revisa al abrir la copia de `main` indicada por el meta `atlas-denue` en [public/index.html](public/index.html). Así recibe los datos sin redesplegar. En un fork, cambia ese valor a tu JSON público con CORS o déjalo vacío para consultar solo el archivo del propio servidor. En **HTTP local y Streamlit** se consulta `public/data/denue.json` del servidor.

Pulsa la fecha del DENUE para ver ambos cortes y **Revisar datos publicados**. Esta
acción consulta el agregado, no descarga el directorio completo del INEGI. Si falla,
se conservan los datos en pantalla. Si al abrir no hay directorio válido, el Censo
sigue disponible. Comprobar semanalmente no significa que el INEGI publique cada semana.

### Streamlit y actualización por consola

Con Python 3.12, desde la raíz:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

Streamlit sirve el mismo visor. En el primer acceso y cada 24 horas con sesiones
activas comprueba el DENUE en segundo plano, una vez por proceso. Solo actualiza
su copia local. Usa `ATLAS_ACTUALIZAR=0 streamlit run app.py` en entornos sin red
o sin permiso de escritura.

Para actualizar una copia local sin Streamlit ni GitHub Actions:

```bash
python -m pip install -r requirements-data.txt
python scripts/actualizar_denue.py
```

El repositorio ya incluye dos ediciones. Solo al iniciar **sin** `denue.json` hay que
añadir `--anterior AAAA-MM` con un mes publicado anterior al vigente, por ejemplo
[`2026-05`](https://www.inegi.org.mx/contenidos/masiva/denue/2026_05/denue_31_0526_csv.zip).

## Cómo interpretar los datos

- **DENUE.** Se publican conteos, no datos de contacto. El cambio es la diferencia entre ediciones, no el número de aperturas. Por ejemplo, el 25 de noviembre de 2026 hubo 146,448 registros frente a 146,384 el 20 de mayo de 2026 (+64). El municipio viene de `CVE_MUN`; la sección se asigna por coordenadas, una sola vez por registro. Los 34 puntos fuera de los polígonos en noviembre cuentan para el municipio y el estado, no para una sección. Las sumas por sección pueden diferir del total municipal.
- **Actividad económica.** Los dos primeros dígitos del SCIAN agrupan comercio (43, 46), manufacturas (31–33), alojamiento y alimentos (72), salud y asistencia social (62), educación (61), servicios profesionales (54) y otros sectores.
- **Censo 2020.** El [ITER de Yucatán](https://www.inegi.org.mx/contenidos/programas/ccpv/2020/datosabiertos/iter/iter_31_cpv2020_csv.zip) aporta los totales oficiales estatal y municipales, además de las coordenadas de cabeceras. Las secciones proceden de las [Estadísticas Censales a Escalas Geoelectorales](https://gaia.inegi.org.mx/mdm6/?layers=cgeoelectorales). Ambos niveles suman 2,320,898 personas. No son proyecciones a la fecha del DENUE.
- **Denominadores.** El equipamiento usa las 656,907 viviendas particulares habitadas con características (`VIVPARH_CV`): 339,142 con internet, un 51.63 %. No se intercambian las bases `VIVPAR_HAB` (633,198) y `TVIVPARHAB` (658,085), que cubren universos diferentes. Participación económica y soltería se calculan sobre personas de 12 años o más; ocupación, sobre la PEA. Cero y dato ausente se distinguen.
- **Geografía.** Se usan los [polígonos electorales del repositorio](data/raw/yucatan/SECCION.shp), no una delimitación municipal actualizada. Los cruces y áreas se calculan antes de simplificar bordes compartidos para la web. La clave de ocho dígitos de la exportación censal contiene entidad (31), distrito federal y sección, **no** municipio. Quintana Roo (060) es un municipio de Yucatán y corresponde a la sección 0765.

### Reproducir las capas

`python scripts/procesar_datos.py` reconstruye `municipios.json` y `yucatan_viral.json`
desde los CSV de `data/raw/` y el shapefile local, sin conexión y sin tocar el DENUE.
`python scripts/contexto_mapa.py` regenera opcionalmente el fondo de [Natural Earth](https://www.naturalearthdata.com/).

Para auditar la importación de 2020, en Mapa Digital selecciona Yucatán y **secciones**.
Exporta el CSV de **Detalle** por indicador: la descarga global no proporciona el
tabulado completo, los enlaces son temporales y la interfaz no permite multiselección.
Los diccionarios son PDF por categoría; el de situación conyugal devolvía 404 durante
la importación. Las etiquetas se cotejaron con el ITER y se comprobaron todos los
totales aditivos. Guarda los CSV con los nombres siguientes, uno por código:

```text
POBTOT.csv  P_12YMAS.csv  P12YM_SOLT.csv  PEA.csv  POCUPADA.csv  GRAPROES.csv
VIVPARH_CV.csv  VPH_INTER.csv  VPH_PC.csv  VPH_CEL.csv  VPH_AUTOM.csv
```

`python scripts/importar_censo.py /ruta/a/los/csv` descarga el ITER y normaliza esos
archivos. Después ejecuta `python scripts/procesar_datos.py`. Un censo nuevo requiere
revisar variables, denominadores, claves y cartografía antes de sustituir la serie.

## Uso desde Python

```python
from src import load_atlas

municipios = load_atlas("municipios")  # GeoDataFrame en WGS84
print(municipios.attrs)               # censo, denue, anterior
print(municipios.nlargest(5, "total")[["nombre_municipio", "total", "cambio"]])
secciones = load_atlas("secciones")
print(secciones.loc["0254", ["pobtot", "viviendas", "pct_internet"]])
```

Los notebooks, `YucatanAnalytics` y `SocioeconomicAnalyzer` conservan el GeoParquet
histórico del **Censo 2010**. Sus índices exploratorios no son predicciones de inversión.
`export_for_web()` escribe por defecto en `exports/secciones_2010.json`, separado del visor.

No uses el GeoParquet histórico para sumar la población estatal: el cruce original
omitió las secciones 0733, 0751 y 0823 (320 personas) y rellenó con ceros las 1130–1133,
ausentes en el Excel de 2010. La capa de 2020 tiene datos propios para las 1,122 secciones.

## Pruebas

Con el entorno Python activo y Node.js 22:

```bash
python -m unittest discover -s tests -v
npm ci
npm test
npx playwright install chromium
ATLAS_STREAMLIT=1 npm run test:e2e
```

Playwright inicia los servidores locales o reutiliza los existentes. Para usar Chrome
instalado omite la descarga de Chromium y define `CHROMIUM_PATH` con la ruta del
ejecutable. `npm run vendor` reconstruye [los recursos web y sus licencias](public/vendor/).
[La integración continua](.github/workflows/atlas.yml) comprueba que se reproducen
los archivos publicados y prueba la actualización sin depender de la red del INEGI.
