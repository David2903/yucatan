# 🗺️ Yucatán Análisis v2.0

<div align="center">

**Plataforma de Inteligencia Territorial para Yucatán**

[![Python](https://img.shields.io/badge/Python-3.9+-3776AB?logo=python&logoColor=white)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Beyo Tech](https://img.shields.io/badge/Beyo_Tech-Intelligence-7C3AED)](https://beyotech.com)

*Transformando datos del INEGI en insights accionables para inversión inmobiliaria y análisis urbano.*

</div>

---

## 🚀 Quick Start

```bash
# Clonar repositorio
git clone https://github.com/beyotech/yucatan-analisis.git
cd yucatan-analisis

# Instalar dependencias
pip install -r requirements.txt

# Opción 1: Dashboard Interactivo
streamlit run app.py

# Opción 2: Visor Web Estático (más rápido)
python -m http.server 8080
# Abrir: http://localhost:8080/index.html
```

---

## 📊 Características Principales

| Módulo | Descripción | Archivo |
|--------|-------------|---------|
| **Engine** | Carga optimizada + Índices Virales | `src/engine.py` |
| **Analytics** | Clustering K-Means + Lead Generation | `src/analytics.py` |
| **Dashboard** | UI Cyberpunk con mapas Folium | `app.py` |
| **Export** | Mapas HD para Instagram | `scripts/export_visuals.py` |

---

## 💎 Beyo Investment Score

Índice propietario que identifica **"Zonas Joya"** para inversión:

```
Score = (Educación × 0.4) + (Tecnología × 0.3) + (Poder Adquisitivo × 0.3)
```

| Tier | Score | Interpretación |
|------|-------|----------------|
| 🔴 Emergente | 0-25 | Zonas en desarrollo inicial |
| 🟡 Crecimiento | 25-50 | Oportunidades de valor en crecimiento |
| 🟢 Consolidada | 50-75 | Mercado estable, baja volatilidad |
| 💎 Zona Joya | 75-100 | Premium, alto retorno potencial |

---

## 🏗️ Arquitectura

```
yucatan-analisis/
├── app.py                 # Dashboard Streamlit
├── index.html             # Visor web standalone
├── src/
│   ├── __init__.py        # Package exports
│   ├── engine.py          # Core data engine
│   └── analytics.py       # ML & lead generation
├── scripts/
│   ├── procesar_datos.py  # ETL pipeline
│   └── export_visuals.py  # HD map exporter
├── data/
│   ├── raw/               # Datos originales INEGI
│   └── processed/         # GeoParquet optimizado
├── public/data/           # JSON para web
└── notebooks/             # Análisis exploratorio
```

---

## 🔧 API Reference

### Engine

```python
from src import YucatanAnalytics

engine = YucatanAnalytics()
gdf = engine.load_data()  # 1,122 secciones, 221 columnas

# Perfil de una sección
profile = engine.get_district_profile("254")

# Top 10 por indicador
top = engine.get_top_sections("beyo_investment_score", n=10)
```

### Analytics

```python
from src import SocioeconomicAnalyzer

analyzer = SocioeconomicAnalyzer(gdf)

# Clustering socioeconómico
summary = analyzer.run_clustering(n_clusters=5)

# Content Automator (Instagram)
hook = analyzer.generate_social_media_hook("254")
print(hook['caption'])  # "¡Zona que arde! 🔥..."

# Lead Magnet para inmobiliarias
report = analyzer.generate_lead_magnet_report()
```

---

## 📈 Indicadores Disponibles

| Emoji | Indicador | Variable | Descripción |
|-------|-----------|----------|-------------|
| 💘 | Solteros | `single_density` | % población 12+ soltera |
| 💰 | Dinero | `purchasing_power` | % viviendas con auto |
| 🔌 | Conectados | `connectivity_index` | Promedio PC/Internet/Cel |
| 🧠 | Educación | `education_level` | Grado promedio escolaridad |
| 💼 | Empleo | `economic_activity` | % población ocupada |
| 💎 | Inversión | `beyo_investment_score` | Score compuesto Beyo Tech |

---

## 🎨 Paleta de Colores

```css
--bg-dark: #0F172A;
--purple-dark: #312E81;
--purple-mid: #7C3AED;
--purple-light: #C4B5FD;
--accent: #F59E0B;
```

---

## 📦 Dependencias Principales

```
geopandas>=0.14.0
pandas>=2.0.0
scikit-learn>=1.3.0
streamlit>=1.28.0
folium>=0.15.0
plotly>=5.18.0
```

---

## 🤝 Contribuir

1. Fork el repositorio
2. Crea tu branch (`git checkout -b feature/nueva-funcionalidad`)
3. Commit tus cambios (`git commit -m 'Add: nueva funcionalidad'`)
4. Push al branch (`git push origin feature/nueva-funcionalidad`)
5. Abre un Pull Request

---

## 📜 Licencia

MIT License - Libre para uso comercial y personal.

---

<div align="center">

**Desarrollado con 💜 por [Beyo Tech](https://beyotech.com)**

*Inteligencia Territorial para el Sureste Mexicano*

</div>
