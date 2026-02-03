"""
Yucatán Análisis - Optimized Cyberpunk Dashboard
================================================
High-performance Streamlit dashboard with aggressive caching and lazy loading.
Run with: streamlit run app.py
"""

import streamlit as st
import pandas as pd
import numpy as np
import folium
from folium import GeoJson
from streamlit_folium import st_folium
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import json
import sys

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.engine import YucatanAnalytics

# ============================================================================
# PAGE CONFIG
# ============================================================================

st.set_page_config(
    page_title="Yucatán Análisis",
    page_icon="🗺️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Minimal CSS for dark theme
st.markdown("""
<style>
    .stApp { background: linear-gradient(135deg, #0F172A 0%, #1E1B4B 100%); }
    [data-testid="stSidebar"] { background: rgba(15, 23, 42, 0.95); border-right: 1px solid rgba(124, 58, 237, 0.3); }
    h1, h2, h3 { color: #C4B5FD !important; }
    [data-testid="stMetricValue"] { color: #C4B5FD; font-size: 1.8rem; }
    [data-testid="stMetricLabel"] { color: #94A3B8; }
    .stMarkdown { color: #E2E8F0; }
    #MainMenu, footer { visibility: hidden; }
</style>
""", unsafe_allow_html=True)

# ============================================================================
# CACHED DATA LOADING - Optimized for speed
# ============================================================================

@st.cache_resource(ttl=3600)
def load_engine():
    """Load engine once per session."""
    return YucatanAnalytics()

@st.cache_data(ttl=3600)
def get_simplified_geojson() -> dict:
    """Get pre-simplified GeoJSON for fast rendering."""
    json_path = Path(__file__).parent / 'public' / 'data' / 'yucatan_viral.json'
    if json_path.exists():
        with open(json_path) as f:
            return json.load(f)
    # Fallback: generate from engine
    engine = load_engine()
    gdf = engine.load_data()
    cols = ['seccion_id', 'nombre_zona', 'pobtot', 'single_density', 
            'purchasing_power', 'connectivity_index', 'education_level', 
            'economic_activity', 'geometry']
    cols = [c for c in cols if c in gdf.columns]
    gdf_simple = gdf[cols].copy()
    gdf_simple['geometry'] = gdf_simple['geometry'].simplify(0.002)
    return json.loads(gdf_simple.to_json())

@st.cache_data(ttl=3600)
def get_stats(_geojson: dict, indicator: str) -> tuple:
    """Calculate stats for an indicator."""
    values = [f['properties'].get(indicator, 0) for f in _geojson['features']]
    values = [v for v in values if v and not pd.isna(v)]
    if not values:
        return 0, 0, 0, 0
    return round(np.mean(values), 1), round(max(values), 1), round(min(values), 1), round(np.std(values), 1)

@st.cache_data(ttl=3600)
def get_top_10(_geojson: dict, indicator: str) -> pd.DataFrame:
    """Get top 10 sections for indicator."""
    data = []
    for f in _geojson['features']:
        props = f['properties']
        val = props.get(indicator)
        if val and not pd.isna(val):
            data.append({
                'zona': props.get('nombre_zona', f"Sección {props.get('seccion_id', '?')}")[:25],
                'valor': round(val, 1)
            })
    df = pd.DataFrame(data).nlargest(10, 'valor')
    return df

# ============================================================================
# STORY CONFIGURATIONS
# ============================================================================

STORIES = {
    '💘 Solteros': {'indicator': 'pct_solteros', 'desc': 'Densidad de población soltera'},
    '💰 Dinero': {'indicator': 'pct_autos', 'desc': 'Poder adquisitivo (autos)'},
    '📍 Densidad': {'indicator': 'densidad_pob', 'desc': 'Densidad poblacional'},
    '🧠 Educación': {'indicator': 'escolaridad', 'desc': 'Grado de escolaridad'},
    '💼 Empleo': {'indicator': 'pct_ocupados', 'desc': 'Población ocupada'}
}

# ============================================================================
# SIDEBAR
# ============================================================================

with st.sidebar:
    st.markdown("## 🗺️ Yucatán Análisis")
    st.caption("Mapas Virales de Yucatán")
    st.divider()
    
    selected_story = st.radio("📖 Historia:", list(STORIES.keys()), index=0)
    story = STORIES[selected_story]
    
    st.divider()
    st.caption(f"📊 {story['desc']}")

# ============================================================================
# MAIN CONTENT
# ============================================================================

# Load data
geojson = get_simplified_geojson()
indicator = story['indicator']

# Header
st.markdown(f"# {selected_story}")
st.caption(story['desc'])

# Metrics
avg, mx, mn, std = get_stats(geojson, indicator)
c1, c2, c3, c4 = st.columns(4)
c1.metric("Promedio", f"{avg}")
c2.metric("Máximo", f"{mx}")
c3.metric("Mínimo", f"{mn}")
c4.metric("Desv. Est.", f"{std}")

st.divider()

# Map and Chart
col_map, col_chart = st.columns([3, 1])

with col_map:
    st.markdown("### 🗺️ Mapa")
    
    # Create lightweight map
    m = folium.Map(
        location=[20.97, -89.62],
        zoom_start=10,
        tiles='CartoDB dark_matter',
        prefer_canvas=True
    )
    
    # Color scale
    def get_color(val, mn_v, mx_v):
        if not val or pd.isna(val) or mx_v == mn_v:
            return '#312E81'
        n = (val - mn_v) / (mx_v - mn_v)
        if n < 0.5:
            t = n * 2
            return f'#{int(49+(124-49)*t):02x}{int(46+(58-46)*t):02x}{int(129+(237-129)*t):02x}'
        else:
            t = (n - 0.5) * 2
            return f'#{int(124+(196-124)*t):02x}{int(58+(181-58)*t):02x}{int(237+(253-237)*t):02x}'
    
    # Style function
    def style_fn(feature):
        val = feature['properties'].get(indicator, 0)
        return {
            'fillColor': get_color(val, mn, mx),
            'color': '#7C3AED',
            'weight': 0.3,
            'fillOpacity': 0.7
        }
    
    # Add layer
    GeoJson(
        geojson,
        style_function=style_fn,
        tooltip=folium.GeoJsonTooltip(
            fields=['nombre_zona', indicator],
            aliases=['📍 Zona:', '📊 Valor:'],
            sticky=True
        )
    ).add_to(m)
    
    st_folium(m, height=450, width=None, returned_objects=[])

with col_chart:
    st.markdown("### 🏆 Top 10")
    df = get_top_10(geojson, indicator)
    
    if not df.empty:
        fig = px.bar(
            df, y='zona', x='valor', orientation='h',
            color='valor', color_continuous_scale=['#312E81', '#7C3AED', '#C4B5FD']
        )
        fig.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font_color='#E2E8F0',
            showlegend=False,
            height=400,
            margin=dict(l=0, r=0, t=0, b=0),
            yaxis=dict(title='', tickfont=dict(size=10)),
            xaxis=dict(title='', gridcolor='rgba(124,58,237,0.2)')
        )
        st.plotly_chart(fig, use_container_width=True)

# Footer
st.divider()
st.caption("🗺️ Yucatán Análisis | Datos: INEGI 2020")
