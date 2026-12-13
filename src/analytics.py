"""
Yucatán Análisis - Advanced Analytics Module
=============================================
Machine learning and statistical analysis for socioeconomic clustering
and comparative analysis of electoral sections.

This module provides:
- K-Means clustering for socioeconomic profiling
- Section comparison with radar charts
- Outlier detection
- Correlation analysis
"""

import pandas as pd
import numpy as np
from typing import Dict, Any, List, Tuple, Optional
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import IsolationForest
import warnings

warnings.filterwarnings('ignore')


class SocioeconomicAnalyzer:
    """
    Advanced analytics for socioeconomic data analysis.
    
    Provides clustering, comparison, and anomaly detection
    for electoral sections.
    """
    
    # Features used for clustering
    CLUSTER_FEATURES = [
        'single_density',      # Demographics
        'purchasing_power',    # Economic
        'connectivity_index',  # Infrastructure
        'education_level',     # Education
        'economic_activity',   # Labor
        'housing_quality',     # Housing
        'densidad_pob'         # Urban/Rural
    ]
    
    # Profile names for clusters (assigned after analysis)
    PROFILE_NAMES = [
        'Zonas Premium',
        'Centros Urbanos Consolidados',
        'Áreas en Desarrollo',
        'Periferias Emergentes',
        'Comunidades Rurales'
    ]
    
    def __init__(self, gdf):
        """
        Initialize with a GeoDataFrame.
        
        Args:
            gdf: GeoDataFrame from YucatanAnalytics.load_data()
        """
        self.gdf = gdf
        self._cluster_model: Optional[KMeans] = None
        self._scaler: Optional[StandardScaler] = None
        self._cluster_labels: Optional[np.ndarray] = None
    
    def run_clustering(self, n_clusters: int = 5, random_state: int = 42) -> pd.DataFrame:
        """
        Perform K-Means clustering on socioeconomic features.
        
        Args:
            n_clusters: Number of clusters to create
            random_state: Random seed for reproducibility
            
        Returns:
            DataFrame with cluster assignments and profiles
        """
        # Get features that exist in the data
        available_features = [f for f in self.CLUSTER_FEATURES if f in self.gdf.columns]
        
        if len(available_features) < 3:
            raise ValueError(f"Insufficient features for clustering. Available: {available_features}")
        
        # Prepare feature matrix
        X = self.gdf[available_features].copy()
        
        # Handle missing values
        X = X.fillna(X.median())
        
        # Standardize features
        self._scaler = StandardScaler()
        X_scaled = self._scaler.fit_transform(X)
        
        # Perform K-Means clustering
        self._cluster_model = KMeans(
            n_clusters=n_clusters,
            random_state=random_state,
            n_init=10
        )
        self._cluster_labels = self._cluster_model.fit_predict(X_scaled)
        
        # Add cluster to GeoDataFrame
        self.gdf['cluster'] = self._cluster_labels
        
        # Assign profile names based on cluster characteristics
        self._assign_profile_names(available_features)
        
        return self.get_cluster_summary()
    
    def _assign_profile_names(self, features: List[str]) -> None:
        """Assign descriptive names to clusters based on their characteristics."""
        
        # Calculate cluster means for key indicators
        cluster_means = self.gdf.groupby('cluster')[features].mean()
        
        # Rank clusters by purchasing power (as proxy for development level)
        if 'purchasing_power' in features:
            rank_col = 'purchasing_power'
        elif 'education_level' in features:
            rank_col = 'education_level'
        else:
            rank_col = features[0]
        
        # Sort clusters by the ranking column
        sorted_clusters = cluster_means[rank_col].sort_values(ascending=False).index.tolist()
        
        # Map cluster numbers to profile names
        profile_map = {cluster: self.PROFILE_NAMES[i] for i, cluster in enumerate(sorted_clusters)}
        
        self.gdf['perfil_socioeconomico'] = self.gdf['cluster'].map(profile_map)
    
    def get_cluster_summary(self) -> pd.DataFrame:
        """
        Get summary statistics for each cluster.
        
        Returns:
            DataFrame with cluster profiles
        """
        if 'cluster' not in self.gdf.columns:
            self.run_clustering()
        
        available_features = [f for f in self.CLUSTER_FEATURES if f in self.gdf.columns]
        
        summary = self.gdf.groupby('perfil_socioeconomico').agg({
            **{f: ['mean', 'std'] for f in available_features if f in self.gdf.columns},
            'seccion_id': 'count'
        })
        
        # Flatten column names
        summary.columns = ['_'.join(col).strip() for col in summary.columns.values]
        summary = summary.rename(columns={'seccion_id_count': 'num_secciones'})
        
        return summary.round(2)
    
    def compare_sections(self, seccion_1: str, seccion_2: str) -> Dict[str, Any]:
        """
        Compare two electoral sections across all dimensions.
        
        Args:
            seccion_1: First section ID
            seccion_2: Second section ID
            
        Returns:
            Dictionary with comparison data for radar charts
        """
        # Normalize section IDs
        s1 = str(seccion_1).zfill(4)
        s2 = str(seccion_2).zfill(4)
        
        # Find sections
        mask1 = self.gdf['seccion_id'] == s1
        mask2 = self.gdf['seccion_id'] == s2
        
        if not mask1.any():
            mask1 = self.gdf['seccion'].astype(str) == str(int(s1))
        if not mask2.any():
            mask2 = self.gdf['seccion'].astype(str) == str(int(s2))
        
        if not mask1.any() or not mask2.any():
            return {'error': 'Una o ambas secciones no encontradas'}
        
        row1 = self.gdf[mask1].iloc[0]
        row2 = self.gdf[mask2].iloc[0]
        
        # Features to compare
        compare_features = [f for f in self.CLUSTER_FEATURES if f in self.gdf.columns]
        
        comparison = {
            'seccion_1': {
                'id': s1,
                'nombre': row1.get('nombre_zona', 'Sin nombre'),
                'valores': {}
            },
            'seccion_2': {
                'id': s2,
                'nombre': row2.get('nombre_zona', 'Sin nombre'),
                'valores': {}
            },
            'diferencias': {},
            'radar_data': {
                'labels': [],
                'section_1': [],
                'section_2': []
            }
        }
        
        # Get state averages for normalization
        state_means = self.gdf[compare_features].mean()
        state_stds = self.gdf[compare_features].std()
        
        for feature in compare_features:
            val1 = row1.get(feature, 0)
            val2 = row2.get(feature, 0)
            
            if pd.isna(val1): val1 = 0
            if pd.isna(val2): val2 = 0
            
            comparison['seccion_1']['valores'][feature] = round(float(val1), 2)
            comparison['seccion_2']['valores'][feature] = round(float(val2), 2)
            
            # Calculate percentage difference
            if val2 != 0:
                diff = ((val1 - val2) / val2) * 100
            else:
                diff = 0
            comparison['diferencias'][feature] = round(diff, 1)
            
            # Normalize for radar chart (0-100 scale relative to state)
            mean = state_means[feature]
            std = state_stds[feature] if state_stds[feature] > 0 else 1
            
            norm1 = min(100, max(0, 50 + ((val1 - mean) / std) * 15))
            norm2 = min(100, max(0, 50 + ((val2 - mean) / std) * 15))
            
            # Human-readable label
            label_map = {
                'single_density': 'Solteros',
                'purchasing_power': 'Poder Adq.',
                'connectivity_index': 'Conectividad',
                'education_level': 'Educación',
                'economic_activity': 'Empleo',
                'housing_quality': 'Vivienda',
                'densidad_pob': 'Densidad'
            }
            
            comparison['radar_data']['labels'].append(label_map.get(feature, feature))
            comparison['radar_data']['section_1'].append(round(norm1, 1))
            comparison['radar_data']['section_2'].append(round(norm2, 1))
        
        return comparison
    
    def detect_outliers(self, contamination: float = 0.05) -> pd.DataFrame:
        """
        Detect anomalous sections using Isolation Forest.
        
        Args:
            contamination: Expected proportion of outliers
            
        Returns:
            DataFrame with outlier sections and their anomaly scores
        """
        available_features = [f for f in self.CLUSTER_FEATURES if f in self.gdf.columns]
        
        X = self.gdf[available_features].fillna(self.gdf[available_features].median())
        
        # Fit Isolation Forest
        iso_forest = IsolationForest(
            contamination=contamination,
            random_state=42,
            n_estimators=100
        )
        
        predictions = iso_forest.fit_predict(X)
        scores = iso_forest.score_samples(X)
        
        self.gdf['is_outlier'] = predictions == -1
        self.gdf['anomaly_score'] = -scores  # Higher = more anomalous
        
        # Get outlier sections
        outliers = self.gdf[self.gdf['is_outlier']].copy()
        
        # Add interpretation
        outliers['interpretacion'] = outliers.apply(
            lambda row: self._interpret_outlier(row, available_features), 
            axis=1
        )
        
        return outliers[['seccion_id', 'nombre_zona', 'anomaly_score', 'interpretacion'] + available_features]
    
    def _interpret_outlier(self, row: pd.Series, features: List[str]) -> str:
        """Generate human-readable interpretation for an outlier."""
        means = self.gdf[features].mean()
        stds = self.gdf[features].std()
        
        extreme_features = []
        
        feature_names = {
            'single_density': 'solteros',
            'purchasing_power': 'poder adquisitivo',
            'connectivity_index': 'conectividad',
            'education_level': 'escolaridad',
            'economic_activity': 'empleo',
            'housing_quality': 'calidad vivienda',
            'densidad_pob': 'densidad'
        }
        
        for f in features:
            if pd.isna(row[f]):
                continue
            z_score = (row[f] - means[f]) / (stds[f] if stds[f] > 0 else 1)
            
            if abs(z_score) > 2:
                direction = 'muy alto' if z_score > 0 else 'muy bajo'
                extreme_features.append(f"{feature_names.get(f, f)} {direction}")
        
        if extreme_features:
            return "Destaca por: " + ", ".join(extreme_features[:3])
        return "Combinación inusual de indicadores"
    
    def get_correlation_matrix(self, features: Optional[List[str]] = None) -> pd.DataFrame:
        """
        Calculate correlation matrix for selected features.
        
        Args:
            features: List of features to include (defaults to CLUSTER_FEATURES)
            
        Returns:
            Correlation matrix DataFrame
        """
        if features is None:
            features = [f for f in self.CLUSTER_FEATURES if f in self.gdf.columns]
        
        return self.gdf[features].corr().round(3)
    
    def find_correlates(self, target: str, min_correlation: float = 0.3) -> List[Tuple[str, float]]:
        """
        Find features that correlate with a target variable.
        
        Args:
            target: Target variable name
            min_correlation: Minimum absolute correlation to include
            
        Returns:
            List of (feature, correlation) tuples sorted by absolute correlation
        """
        if target not in self.gdf.columns:
            return []
        
        numeric_cols = self.gdf.select_dtypes(include=[np.number]).columns
        correlations = []
        
        for col in numeric_cols:
            if col == target:
                continue
            corr = self.gdf[target].corr(self.gdf[col])
            if not pd.isna(corr) and abs(corr) >= min_correlation:
                correlations.append((col, round(corr, 3)))
        
        return sorted(correlations, key=lambda x: abs(x[1]), reverse=True)
    
    def generate_natural_language_insight(self, seccion_id: str) -> str:
        """
        Generate a human-readable insight for a section.
        
        Args:
            seccion_id: Section identifier
            
        Returns:
            Natural language description of the section
        """
        s_id = str(seccion_id).zfill(4)
        mask = self.gdf['seccion_id'] == s_id
        
        if not mask.any():
            mask = self.gdf['seccion'].astype(str) == str(int(s_id))
        
        if not mask.any():
            return f"Sección {seccion_id} no encontrada."
        
        row = self.gdf[mask].iloc[0]
        
        # Calculate percentiles for comparison
        insights = []
        
        # Connectivity
        if 'connectivity_index' in row.index and pd.notna(row['connectivity_index']):
            conn = row['connectivity_index']
            conn_pct = (self.gdf['connectivity_index'] <= conn).mean() * 100
            if conn_pct > 80:
                insights.append(f"🔌 Conectividad excepcional (supera al {conn_pct:.0f}% del estado)")
            elif conn_pct < 20:
                insights.append(f"📵 Conectividad limitada (solo {conn_pct:.0f}% del estado tiene menos)")
        
        # Education
        if 'education_level' in row.index and pd.notna(row['education_level']):
            edu = row['education_level']
            state_avg = self.gdf['education_level'].mean()
            diff = ((edu - state_avg) / state_avg) * 100
            if diff > 20:
                insights.append(f"🎓 Nivel educativo {diff:.0f}% por encima del promedio estatal")
            elif diff < -20:
                insights.append(f"📚 Nivel educativo {abs(diff):.0f}% por debajo del promedio")
        
        # Purchasing power
        if 'purchasing_power' in row.index and pd.notna(row['purchasing_power']):
            pp = row['purchasing_power']
            pp_pct = (self.gdf['purchasing_power'] <= pp).mean() * 100
            if pp_pct > 75:
                insights.append(f"💰 Alto poder adquisitivo (top {100-pp_pct:.0f}%)")
        
        # Profile
        if 'perfil_socioeconomico' in row.index:
            insights.append(f"📊 Perfil: {row['perfil_socioeconomico']}")
        
        zona = row.get('nombre_zona', 'Esta zona')
        
        if insights:
            return f"📍 {zona}: " + " | ".join(insights)
        return f"📍 {zona}: Comportamiento cercano al promedio estatal."
    
    # =========================================================================
    # BEYO TECH - COMMERCIAL INTELLIGENCE FUNCTIONS
    # =========================================================================
    
    def generate_social_media_hook(self, seccion_id: str) -> Dict[str, str]:
        """
        Generate provocative Instagram-ready captions for a section.
        
        Args:
            seccion_id: Section identifier
            
        Returns:
            Dictionary with 'caption', 'hashtags', and 'story_hook'
        """
        s_id = str(seccion_id).zfill(4)
        mask = self.gdf['seccion_id'] == s_id
        
        if not mask.any():
            mask = self.gdf['seccion'].astype(str) == str(int(s_id))
        
        if not mask.any():
            return {'error': f'Sección {seccion_id} no encontrada'}
        
        row = self.gdf[mask].iloc[0]
        zona = row.get('nombre_zona', 'Esta zona')[:30]
        
        # Calculate comparisons vs state average
        hooks = []
        fire_level = 0  # 0-5 scale for "viral potential"
        
        # Singles angle
        if 'single_density' in row.index and pd.notna(row['single_density']):
            singles = row['single_density']
            avg_singles = self.gdf['single_density'].mean()
            if singles > avg_singles * 1.15:
                diff = ((singles - avg_singles) / avg_singles) * 100
                hooks.append(f"💘 {diff:.0f}% más solteros que el promedio")
                fire_level += 1
        
        # Purchasing power angle
        if 'purchasing_power' in row.index and pd.notna(row['purchasing_power']):
            pp = row['purchasing_power']
            pp_pct = (self.gdf['purchasing_power'] <= pp).mean() * 100
            if pp_pct > 70:
                hooks.append(f"💰 Top {100-pp_pct:.0f}% en poder adquisitivo")
                fire_level += 2
        
        # Investment score angle
        if 'beyo_investment_score' in row.index and pd.notna(row['beyo_investment_score']):
            score = row['beyo_investment_score']
            tier = row.get('beyo_tier', '')
            if score > 60:
                hooks.append(f"💎 Score Beyo: {score:.0f}/100")
                fire_level += 2
        
        # Education angle
        if 'education_level' in row.index and pd.notna(row['education_level']):
            edu = row['education_level']
            if edu > 12:
                hooks.append(f"🎓 Escolaridad: {edu:.1f} años (nivel universitario)")
                fire_level += 1
        
        # Build the caption
        fire_emojis = ['', '🔥', '🔥🔥', '⚡️🔥', '⚡️🔥💥', '🚀⚡️🔥💥']
        fire = fire_emojis[min(fire_level, 5)]
        
        if hooks:
            main_hook = hooks[0]
            caption = f"¡{zona} está que arde! {fire}\n\n"
            caption += "\n".join([f"• {h}" for h in hooks[:3]])
            caption += "\n\n¿Inversión o estilo de vida? 🤔\n\nDatos históricos: INEGI 2010"
        else:
            caption = f"📍 {zona}: Una zona con potencial por descubrir. ¿La conoces?"
        
        # Hashtags
        hashtags = "#YucatanInmobiliario #MeridaRealEstate #InversionYucatan #BeyoTech #ZonasJoya #DatosReales"
        
        # Story hook (shorter, punchier)
        story_hook = f"🗺️ {zona}\n{hooks[0] if hooks else 'Descubre su potencial'}"
        
        return {
            'caption': caption,
            'hashtags': hashtags,
            'story_hook': story_hook,
            'fire_level': fire_level,
            'zona': zona
        }
    
    def identify_investment_gems(self, top_n: int = 10) -> pd.DataFrame:
        """
        Identify the top investment opportunities ("Zonas Joya") in Yucatán.
        
        This is the Lead Magnet for real estate companies.
        
        Args:
            top_n: Number of top sections to return
            
        Returns:
            DataFrame with top investment opportunities
        """
        if 'beyo_investment_score' not in self.gdf.columns:
            # Calculate if not present
            self.gdf['beyo_investment_score'] = 0
            
            if 'education_level' in self.gdf.columns:
                edu_norm = (self.gdf['education_level'] - self.gdf['education_level'].min()) / \
                           (self.gdf['education_level'].max() - self.gdf['education_level'].min()) * 100
                self.gdf['beyo_investment_score'] += edu_norm.fillna(0) * 0.4
            
            if 'purchasing_power' in self.gdf.columns:
                self.gdf['beyo_investment_score'] += self.gdf['purchasing_power'].fillna(0) * 0.3
            
            if 'connectivity_index' in self.gdf.columns:
                self.gdf['beyo_investment_score'] += self.gdf['connectivity_index'].fillna(0) * 0.3
        
        cols = ['seccion_id', 'nombre_zona', 'macro_zona', 'beyo_investment_score', 
                'beyo_tier', 'education_level', 'purchasing_power', 'pobtot']
        cols = [c for c in cols if c in self.gdf.columns]
        
        gems = (self.gdf[cols]
                .dropna(subset=['beyo_investment_score'])
                .nlargest(top_n, 'beyo_investment_score')
                .reset_index(drop=True))
        
        # Add ranking
        gems['rank'] = range(1, len(gems) + 1)
        gems['rank'] = gems['rank'].apply(lambda x: f"#{x} 💎" if x <= 3 else f"#{x}")
        
        return gems
    
    def get_growth_leaders(self, top_n: int = 10) -> pd.DataFrame:
        """
        Identify sections with highest growth in services/infrastructure.
        
        Lead Generator for immobiliaries: sections with high infrastructure
        but lower current prices (opportunity zones).
        
        Args:
            top_n: Number of sections to return
            
        Returns:
            DataFrame with growth leader sections
        """
        # Growth potential = High infrastructure potential + room to grow
        # We look for: high connectivity + high education but NOT top purchasing power
        
        growth_score = pd.Series(0, index=self.gdf.index, dtype=float)
        
        # Positive: High connectivity (infrastructure ready)
        if 'connectivity_index' in self.gdf.columns:
            conn_pct = self.gdf['connectivity_index'].rank(pct=True)
            growth_score += conn_pct * 30
        
        # Positive: Good education (demand driver)
        if 'education_level' in self.gdf.columns:
            edu_pct = self.gdf['education_level'].rank(pct=True)
            growth_score += edu_pct * 25
        
        # Positive: High housing quality (good fundamentals)
        if 'housing_quality' in self.gdf.columns:
            hq_pct = self.gdf['housing_quality'].rank(pct=True)
            growth_score += hq_pct * 20
        
        # Discount: Very high purchasing power (already expensive)
        if 'purchasing_power' in self.gdf.columns:
            pp_pct = self.gdf['purchasing_power'].rank(pct=True)
            # Penalize top 20% (too expensive) and bottom 20% (too risky)
            penalty = pp_pct.apply(lambda x: -15 if x > 0.8 else (-10 if x < 0.2 else 0))
            growth_score += penalty
        
        # Positive: Population density (market size)
        if 'densidad_pob' in self.gdf.columns:
            dens_pct = self.gdf['densidad_pob'].rank(pct=True)
            growth_score += dens_pct * 15
        
        self.gdf['growth_potential'] = growth_score
        
        cols = ['seccion_id', 'nombre_zona', 'macro_zona', 'growth_potential',
                'connectivity_index', 'education_level', 'purchasing_power', 'pobtot']
        cols = [c for c in cols if c in self.gdf.columns]
        
        leaders = (self.gdf[cols]
                   .dropna(subset=['growth_potential'])
                   .nlargest(top_n, 'growth_potential')
                   .reset_index(drop=True))
        
        # Add interpretation
        leaders['oportunidad'] = leaders.apply(
            lambda r: self._interpret_growth_opportunity(r), axis=1
        )
        
        return leaders
    
    def _interpret_growth_opportunity(self, row: pd.Series) -> str:
        """Generate opportunity description for a growth leader."""
        reasons = []
        
        if 'connectivity_index' in row.index and row.get('connectivity_index', 0) > 60:
            reasons.append("infraestructura digital lista")
        
        if 'education_level' in row.index and row.get('education_level', 0) > 10:
            reasons.append("alta escolaridad")
        
        if 'purchasing_power' in row.index:
            pp = row.get('purchasing_power', 0)
            if 30 < pp < 60:
                reasons.append("poder adquisitivo en desarrollo")
        
        if reasons:
            return f"✨ {', '.join(reasons).capitalize()}"
        return "🔍 Potencial por explorar"
    
    def generate_lead_magnet_report(self) -> Dict[str, Any]:
        """
        Generate a complete Lead Magnet report for immobiliaries.
        
        Returns:
            Dictionary with gems, growth leaders, and social hooks
        """
        report = {
            'titulo': '🗺️ Zonas Joya de Yucatán - Reporte Beyo Tech',
            'fecha': pd.Timestamp.now().strftime('%Y-%m-%d'),
            'resumen': {},
            'zonas_joya': None,
            'zonas_crecimiento': None,
            'social_hooks': []
        }
        
        # Get investment gems
        gems = self.identify_investment_gems(top_n=10)
        report['zonas_joya'] = gems.to_dict('records')
        
        # Get growth leaders
        growth = self.get_growth_leaders(top_n=10)
        report['zonas_crecimiento'] = growth.to_dict('records')
        
        # Summary stats
        if 'beyo_investment_score' in self.gdf.columns:
            report['resumen'] = {
                'total_secciones': len(self.gdf),
                'zonas_joya_count': (self.gdf['beyo_tier'] == '💎 Zona Joya').sum() if 'beyo_tier' in self.gdf.columns else 0,
                'score_promedio': round(self.gdf['beyo_investment_score'].mean(), 1),
                'score_maximo': round(self.gdf['beyo_investment_score'].max(), 1)
            }
        
        # Generate hooks for top 3 gems
        for _, row in gems.head(3).iterrows():
            hook = self.generate_social_media_hook(row['seccion_id'])
            if 'error' not in hook:
                report['social_hooks'].append(hook)
        
        return report


def analyze_territory(gdf, n_clusters: int = 5) -> Tuple[SocioeconomicAnalyzer, pd.DataFrame]:
    """
    Convenience function to run full territorial analysis.
    
    Args:
        gdf: GeoDataFrame from YucatanAnalytics
        n_clusters: Number of clusters for profiling
        
    Returns:
        Tuple of (analyzer instance, cluster summary)
    """
    analyzer = SocioeconomicAnalyzer(gdf)
    summary = analyzer.run_clustering(n_clusters=n_clusters)
    return analyzer, summary


if __name__ == '__main__':
    # Demo
    from engine import YucatanAnalytics
    
    engine = YucatanAnalytics()
    gdf = engine.load_data()
    
    analyzer = SocioeconomicAnalyzer(gdf)
    
    print("\n🔬 Ejecutando clustering...")
    summary = analyzer.run_clustering()
    print(summary)
    
    print("\n🎯 Detectando outliers...")
    outliers = analyzer.detect_outliers()
    print(f"   Encontrados: {len(outliers)} secciones anómalas")
    
    print("\n📊 Comparando secciones 254 vs 258...")
    comparison = analyzer.compare_sections('254', '258')
    print(f"   {comparison['seccion_1']['nombre']} vs {comparison['seccion_2']['nombre']}")
