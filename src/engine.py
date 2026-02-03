"""
Yucatán Análisis - Core Data Engine
====================================
High-performance geospatial data engine for socioeconomic analysis of Yucatán.

This module provides:
- Optimized loading of GeoParquet and GeoJSON files
- Semantic metadata lookup from data dictionary
- Viral index calculations (connectivity, purchasing power, etc.)
- District profile extraction
"""

import pandas as pd
import geopandas as gpd
from pathlib import Path
from typing import Optional, Dict, Any, List
from functools import lru_cache
import warnings

warnings.filterwarnings('ignore')


class YucatanAnalytics:
    """
    Core analytics engine for Yucatán socioeconomic data.
    
    Provides lazy loading, metadata lookup, and viral index calculations
    for geospatial analysis of electoral sections.
    
    Attributes:
        base_dir: Project root directory
        _gdf: Cached GeoDataFrame with all data
        _metadata_df: Cached metadata dictionary
    """
    
    # Dimension classifications for indicators
    DIMENSIONS = {
        'humana': ['pobtot', 'pobmas', 'pobfem', 'p12ym_solt', 'p_12ymas', 'p_15ymas', 
                   'p_18ymas', 'p_60ymas', 'prom_hnv', 'rel_h_m'],
        'infraestructura': ['vph_autom', 'vph_pc', 'vph_inter', 'vph_cel', 'vph_telef',
                            'vph_tv', 'vph_refri', 'vph_lavad', 'vph_c_elec', 'vph_aguadv',
                            'vph_drenaj', 'vph_c_serv', 'tvivpar', 'vivpar_hab'],
        'capital_intelectual': ['graproes', 'p15ym_an', 'p15ym_se', 'p15pri_co', 
                                'p15sec_co', 'p18ym_pb', 'p8a14an'],
        'vulnerabilidad': ['pdesocup', 'pcon_lim', 'psinder', 'vph_s_elec', 
                          'vph_nodren', 'vph_snbien', 'p15ym_an']
    }
    
    # Color palettes for different visualizations
    PALETTES = {
        'bk_homes': ['#312E81', '#4C1D95', '#6D28D9', '#7C3AED', '#8B5CF6', '#A78BFA', '#C4B5FD'],
        'magma': ['#000004', '#3B0F70', '#8C2981', '#DE4968', '#FE9F6D', '#FCFDBF'],
        'viridis': ['#440154', '#414487', '#2A788E', '#22A884', '#7AD151', '#FDE725'],
        'inferno': ['#000004', '#420A68', '#932667', '#DD513A', '#FCA50A', '#FCFFA4']
    }
    
    def __init__(self, base_dir: Optional[Path] = None):
        """
        Initialize the analytics engine.
        
        Args:
            base_dir: Project root directory. Defaults to parent of src/
        """
        self.base_dir = base_dir or Path(__file__).resolve().parent.parent
        self._gdf: Optional[gpd.GeoDataFrame] = None
        self._metadata_df: Optional[pd.DataFrame] = None
        self._geojson_gdf: Optional[gpd.GeoDataFrame] = None
        
    @property
    def data_dir(self) -> Path:
        """Path to data directory."""
        return self.base_dir / 'data'
    
    @property
    def raw_dir(self) -> Path:
        """Path to raw data directory."""
        return self.data_dir / 'raw'
    
    @property
    def processed_dir(self) -> Path:
        """Path to processed data directory."""
        return self.data_dir / 'processed'
    
    def load_data(self, force_reload: bool = False) -> gpd.GeoDataFrame:
        """
        Load the master GeoDataFrame with all socioeconomic data.
        
        Uses lazy loading - data is only loaded on first access.
        CRS is automatically converted to EPSG:4326 for web compatibility.
        
        Args:
            force_reload: If True, reload data even if cached
            
        Returns:
            GeoDataFrame with geometry and all indicators
        """
        if self._gdf is not None and not force_reload:
            return self._gdf
        
        print("🔄 Cargando datos geoespaciales...")
        
        parquet_path = self.processed_dir / 'atlas_socioeconomico_final.geoparquet'
        self._gdf = gpd.read_parquet(parquet_path)
        
        # Normalize column names to lowercase
        self._gdf.columns = self._gdf.columns.str.lower()
        
        # Remove duplicate columns (SECCION vs seccion after lowercase)
        self._gdf = self._gdf.loc[:, ~self._gdf.columns.duplicated()]
        
        # Ensure CRS is WGS84 for web mapping
        if self._gdf.crs and self._gdf.crs != "EPSG:4326":
            self._gdf = self._gdf.to_crs("EPSG:4326")
        
        # Standardize section ID as string with padding
        self._gdf['seccion_id'] = self._gdf['seccion'].astype(str).str.zfill(4)
        
        # Calculate viral indices
        self._calculate_viral_indices()
        
        print(f"✅ Datos cargados: {len(self._gdf)} secciones, {len(self._gdf.columns)} columnas")
        
        return self._gdf
    
    def _calculate_viral_indices(self) -> None:
        """Calculate composite indices for viral analysis."""
        gdf = self._gdf
        
        # Safe division helper
        def safe_div(a, b, default=0):
            return (a / b.replace(0, 1)).fillna(default)
        
        # 💘 Single Density: % of 12+ population that is single
        if 'p12ym_solt' in gdf.columns and 'p_12ymas' in gdf.columns:
            gdf['single_density'] = safe_div(gdf['p12ym_solt'], gdf['p_12ymas']) * 100
        
        # 💰 Purchasing Power: % of homes with automobile
        if 'vph_autom' in gdf.columns and 'tvivpar' in gdf.columns:
            gdf['purchasing_power'] = safe_div(gdf['vph_autom'], gdf['tvivpar']) * 100
        
        # 🔌 Connectivity Index: Average of PC, Internet, Cellphone penetration
        connectivity_cols = ['vph_pc', 'vph_inter', 'vph_cel']
        if all(c in gdf.columns for c in connectivity_cols) and 'tvivpar' in gdf.columns:
            conn_scores = []
            for col in connectivity_cols:
                conn_scores.append(safe_div(gdf[col], gdf['tvivpar']) * 100)
            gdf['connectivity_index'] = sum(conn_scores) / len(conn_scores)
        
        # 💼 Economic Activity: % of population that is employed
        if 'pocupada' in gdf.columns and 'pobtot' in gdf.columns:
            gdf['economic_activity'] = safe_div(gdf['pocupada'], gdf['pobtot']) * 100
        
        # 📉 Vulnerability Index: Combination of unemployment and lack of services
        if 'pdesocup' in gdf.columns and 'pea' in gdf.columns:
            gdf['unemployment_rate'] = safe_div(gdf['pdesocup'], gdf['pea']) * 100
        
        # 🎓 Education Level: Already have graproes (average years of schooling)
        if 'graproes' in gdf.columns:
            gdf['education_level'] = gdf['graproes']
        
        # 🏠 Housing Quality Index
        quality_cols = ['vph_c_elec', 'vph_aguadv', 'vph_drenaj']
        if all(c in gdf.columns for c in quality_cols) and 'tvivpar' in gdf.columns:
            quality_scores = []
            for col in quality_cols:
                quality_scores.append(safe_div(gdf[col], gdf['tvivpar']) * 100)
            gdf['housing_quality'] = sum(quality_scores) / len(quality_scores)
        
        # 💎 BEYO INVESTMENT SCORE: Zonas Joya para inversión inmobiliaria
        # Combina: Educación (GRAPROES) + Tecnología (VPH_PC) + Poder Adquisitivo (VPH_AUTOM)
        beyo_components = []
        
        # Componente 1: Educación normalizada (0-100)
        if 'graproes' in gdf.columns:
            edu_normalized = (gdf['graproes'] - gdf['graproes'].min()) / (gdf['graproes'].max() - gdf['graproes'].min()) * 100
            beyo_components.append(edu_normalized.fillna(0))
        
        # Componente 2: Tecnología (% viviendas con PC)
        if 'vph_pc' in gdf.columns and 'tvivpar' in gdf.columns:
            tech_pct = safe_div(gdf['vph_pc'], gdf['tvivpar']) * 100
            beyo_components.append(tech_pct)
        
        # Componente 3: Poder Adquisitivo (% viviendas con auto)
        if 'vph_autom' in gdf.columns and 'tvivpar' in gdf.columns:
            auto_pct = safe_div(gdf['vph_autom'], gdf['tvivpar']) * 100
            beyo_components.append(auto_pct)
        
        if len(beyo_components) >= 2:
            # Weighted average: Education 40%, Tech 30%, Purchasing 30%
            weights = [0.4, 0.3, 0.3][:len(beyo_components)]
            gdf['beyo_investment_score'] = sum(w * c for w, c in zip(weights, beyo_components))
            
            # Classify into investment tiers
            gdf['beyo_tier'] = pd.cut(
                gdf['beyo_investment_score'],
                bins=[0, 25, 50, 75, 100],
                labels=['🔴 Emergente', '🟡 Crecimiento', '🟢 Consolidada', '💎 Zona Joya']
            )
    
    def load_metadata(self, force_reload: bool = False) -> pd.DataFrame:
        """
        Load the data dictionary with indicator definitions.
        
        Args:
            force_reload: If True, reload even if cached
            
        Returns:
            DataFrame with indicator metadata
        """
        if self._metadata_df is not None and not force_reload:
            return self._metadata_df
        
        info_path = self.raw_dir / 'info.xlsx'
        self._metadata_df = pd.read_excel(info_path)
        
        # Normalize column names
        self._metadata_df.columns = self._metadata_df.columns.str.lower().str.strip()
        
        # Create lookup key from mnemónico (lowercase for matching)
        if 'mnemónico' in self._metadata_df.columns:
            self._metadata_df['code'] = self._metadata_df['mnemónico'].str.lower().str.strip()
        elif 'indicador' in self._metadata_df.columns:
            self._metadata_df['code'] = self._metadata_df['indicador'].str.lower().str.strip()
        
        return self._metadata_df
    
    @lru_cache(maxsize=256)
    def get_metadata(self, indicator_code: str) -> Dict[str, Any]:
        """
        Get human-readable metadata for an indicator code.
        
        Args:
            indicator_code: The column name/mnemonic (e.g., 'pobtot', 'graproes')
            
        Returns:
            Dictionary with 'name', 'definition', 'unit', and 'source'
        """
        self.load_metadata()
        df = self._metadata_df
        
        code_lower = indicator_code.lower().strip()
        
        # Try exact match on mnemónico or indicador
        match = df[df['code'] == code_lower]
        
        if match.empty:
            # Try partial match on indicador column
            mask = df['indicador'].str.lower().str.contains(code_lower, na=False)
            match = df[mask]
        
        if not match.empty:
            row = match.iloc[0]
            return {
                'name': row.get('indicador', indicator_code),
                'definition': row.get('definicion', 'Sin definición disponible'),
                'unit': row.get('unidad_de_medida', 'Unidades'),
                'source': row.get('fuente', 'INEGI'),
                'theme': row.get('tema', 'General')
            }
        
        # Return default for custom/calculated columns
        custom_indicators = {
            'single_density': {
                'name': 'Densidad de Solteros',
                'definition': 'Porcentaje de población de 12+ años que es soltera',
                'unit': 'Porcentaje',
                'source': 'Calculado',
                'theme': 'Demográfico'
            },
            'purchasing_power': {
                'name': 'Poder Adquisitivo',
                'definition': 'Porcentaje de viviendas con automóvil',
                'unit': 'Porcentaje',
                'source': 'Calculado',
                'theme': 'Económico'
            },
            'connectivity_index': {
                'name': 'Índice de Conectividad',
                'definition': 'Promedio de penetración de PC, Internet y Celular',
                'unit': 'Índice (0-100)',
                'source': 'Calculado',
                'theme': 'Infraestructura'
            },
            'economic_activity': {
                'name': 'Actividad Económica',
                'definition': 'Porcentaje de población ocupada',
                'unit': 'Porcentaje',
                'source': 'Calculado',
                'theme': 'Económico'
            },
            'education_level': {
                'name': 'Nivel Educativo',
                'definition': 'Grado promedio de escolaridad',
                'unit': 'Años',
                'source': 'INEGI',
                'theme': 'Educación'
            }
        }
        
        return custom_indicators.get(code_lower, {
            'name': indicator_code,
            'definition': f'Indicador: {indicator_code}',
            'unit': 'Unidades',
            'source': 'Datos',
            'theme': 'General'
        })
    
    def get_district_profile(self, seccion_id: str) -> Dict[str, Any]:
        """
        Get a comprehensive profile for a specific electoral section.
        
        Args:
            seccion_id: Section identifier (will be padded to 4 digits)
            
        Returns:
            Dictionary with all dimension scores and metadata
        """
        self.load_data()
        
        # Normalize section ID
        seccion_id = str(seccion_id).zfill(4)
        
        # Find the section
        mask = self._gdf['seccion_id'] == seccion_id
        if not mask.any():
            # Try without padding
            mask = self._gdf['seccion'].astype(str) == str(int(seccion_id))
        
        if not mask.any():
            return {'error': f'Sección {seccion_id} no encontrada'}
        
        row = self._gdf[mask].iloc[0]
        
        profile = {
            'seccion_id': seccion_id,
            'nombre_zona': row.get('nombre_zona', 'Sin nombre'),
            'macro_zona': row.get('macro_zona', 'Sin clasificar'),
            'poblacion_total': row.get('pobtot', 0),
            'dimensiones': {}
        }
        
        # Calculate dimension scores
        for dimension, indicators in self.DIMENSIONS.items():
            values = {}
            for ind in indicators:
                if ind in row.index and pd.notna(row[ind]):
                    values[ind] = {
                        'value': float(row[ind]),
                        'metadata': self.get_metadata(ind)
                    }
            profile['dimensiones'][dimension] = values
        
        # Add viral indices
        profile['indices_virales'] = {}
        viral_cols = ['single_density', 'purchasing_power', 'connectivity_index', 
                      'economic_activity', 'education_level', 'housing_quality']
        for col in viral_cols:
            if col in row.index and pd.notna(row[col]):
                profile['indices_virales'][col] = {
                    'value': round(float(row[col]), 2),
                    'metadata': self.get_metadata(col)
                }
        
        return profile
    
    def get_viral_stories(self) -> List[Dict[str, Any]]:
        """
        Get predefined viral story configurations for the dashboard.
        
        Returns:
            List of story configurations with name, description, and indicator
        """
        return [
            {
                'id': 'singles',
                'name': '💘 ¿Dónde están los solteros?',
                'description': 'Mapa de densidad de población soltera por sección',
                'indicator': 'single_density',
                'palette': 'bk_homes',
                'emoji': '💘'
            },
            {
                'id': 'money',
                'name': '💰 ¿Dónde está el dinero?',
                'description': 'Poder adquisitivo basado en automóviles por vivienda',
                'indicator': 'purchasing_power',
                'palette': 'bk_homes',
                'emoji': '💰'
            },
            {
                'id': 'connected',
                'name': '🔌 ¿Zonas conectadas?',
                'description': 'Índice de conectividad digital (Internet, PC, Celular)',
                'indicator': 'connectivity_index',
                'palette': 'viridis',
                'emoji': '🔌'
            },
            {
                'id': 'brains',
                'name': '🧠 ¿Dónde están los cerebros?',
                'description': 'Grado promedio de escolaridad por zona',
                'indicator': 'education_level',
                'palette': 'magma',
                'emoji': '🧠'
            },
            {
                'id': 'workers',
                'name': '💼 Zona Godín',
                'description': 'Porcentaje de población económicamente activa',
                'indicator': 'economic_activity',
                'palette': 'inferno',
                'emoji': '💼'
            }
        ]
    
    def filter_by_municipio(self, municipio: str) -> gpd.GeoDataFrame:
        """
        Filter data by municipality name.
        
        Args:
            municipio: Municipality name (partial match supported)
            
        Returns:
            Filtered GeoDataFrame
        """
        self.load_data()
        
        # Check if we have municipio column
        mun_cols = [c for c in self._gdf.columns if 'mun' in c.lower() or 'macro' in c.lower()]
        
        if not mun_cols:
            return self._gdf
        
        mun_col = mun_cols[0]
        mask = self._gdf[mun_col].str.lower().str.contains(municipio.lower(), na=False)
        
        return self._gdf[mask]
    
    def get_top_sections(self, indicator: str, n: int = 10, ascending: bool = False) -> pd.DataFrame:
        """
        Get top N sections for a given indicator.
        
        Args:
            indicator: Column name to rank by
            n: Number of results
            ascending: If True, get bottom N instead
            
        Returns:
            DataFrame with top sections
        """
        self.load_data()
        
        if indicator not in self._gdf.columns:
            return pd.DataFrame()
        
        cols = ['seccion_id', 'nombre_zona', 'macro_zona', indicator]
        cols = [c for c in cols if c in self._gdf.columns]
        
        return (self._gdf[cols]
                .dropna(subset=[indicator])
                .sort_values(indicator, ascending=ascending)
                .head(n)
                .reset_index(drop=True))
    
    def export_for_web(self, output_path: Optional[Path] = None, 
                       simplify_tolerance: float = 0.001) -> Path:
        """
        Export optimized GeoJSON for web visualization.
        
        Args:
            output_path: Output file path
            simplify_tolerance: Geometry simplification tolerance
            
        Returns:
            Path to exported file
        """
        self.load_data()
        
        output_path = output_path or (self.base_dir / 'public' / 'data' / 'yucatan_viral.json')
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Select columns for web
        web_cols = [
            'seccion_id', 'nombre_zona', 'macro_zona', 'pobtot', 'densidad_pob',
            'single_density', 'purchasing_power', 'connectivity_index',
            'economic_activity', 'education_level', 'housing_quality',
            'geometry'
        ]
        web_cols = [c for c in web_cols if c in self._gdf.columns]
        
        gdf_web = self._gdf[web_cols].copy()
        
        # Round numeric columns
        for col in gdf_web.select_dtypes(include=['float64', 'float32']).columns:
            gdf_web[col] = gdf_web[col].round(2)
        
        # Simplify geometries
        gdf_web['geometry'] = gdf_web['geometry'].simplify(
            tolerance=simplify_tolerance, 
            preserve_topology=True
        )
        
        gdf_web.to_file(output_path, driver='GeoJSON')
        
        file_size = output_path.stat().st_size / (1024 * 1024)
        print(f"✅ Exportado: {output_path} ({file_size:.2f} MB)")
        
        return output_path


# Convenience function for quick access
def get_engine(base_dir: Optional[Path] = None) -> YucatanAnalytics:
    """Get a configured YucatanAnalytics instance."""
    return YucatanAnalytics(base_dir)


if __name__ == '__main__':
    # Demo usage
    engine = YucatanAnalytics()
    gdf = engine.load_data()
    
    print("\n📊 Índices Virales Disponibles:")
    print("-" * 40)
    for story in engine.get_viral_stories():
        print(f"  {story['emoji']} {story['name']}")
    
    print("\n🔍 Perfil de Sección de Ejemplo:")
    profile = engine.get_district_profile('254')
    print(f"  Zona: {profile.get('nombre_zona')}")
    print(f"  Población: {profile.get('poblacion_total'):,.0f}")
