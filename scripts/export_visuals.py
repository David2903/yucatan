#!/usr/bin/env python3
"""
Beyo Tech - HD Map Visual Exporter
==================================
Generates Instagram-ready map screenshots with Beyo Tech branding.

Usage:
    python scripts/export_visuals.py --layer beyo_investment_score --output exports/
"""

import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import argparse
import geopandas as gpd
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.offsetbox import OffsetImage, AnnotationBbox
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import io

from src.engine import YucatanAnalytics


# Beyo Tech Brand Colors
BEYO_COLORS = {
    'bg_dark': '#0F172A',       # Dark slate background
    'purple_dark': '#312E81',   # Low values
    'purple_mid': '#7C3AED',    # Mid values
    'purple_light': '#C4B5FD',  # High values
    'accent': '#F59E0B',        # Gold accent
    'text': '#E2E8F0',          # Light text
    'text_muted': '#94A3B8'     # Muted text
}

# Layer configurations - Using actual column names from engine.py
LAYER_CONFIG = {
    'beyo_investment_score': {
        'title': '💎 Zonas Joya de Yucatán',
        'subtitle': 'Beyo Investment Score',
        'cmap': 'Purples',
        'legend_label': 'Score 0-100'
    },
    'single_density': {
        'title': '💘 Mapa de Solteros',
        'subtitle': '% Población Soltera 12+',
        'cmap': 'RdPu',
        'legend_label': 'Porcentaje'
    },
    'purchasing_power': {
        'title': '💰 Poder Adquisitivo',
        'subtitle': '% Viviendas con Automóvil',
        'cmap': 'YlOrRd',
        'legend_label': 'Porcentaje'
    },
    'education_level': {
        'title': '🧠 Mapa de Educación',
        'subtitle': 'Grado Promedio de Escolaridad',
        'cmap': 'Blues',
        'legend_label': 'Años'
    },
    'connectivity_index': {
        'title': '🔌 Conectividad Digital',
        'subtitle': 'Índice PC + Internet + Celular',
        'cmap': 'Greens',
        'legend_label': 'Índice'
    },
    'economic_activity': {
        'title': '💼 Actividad Económica',
        'subtitle': '% Población Ocupada',
        'cmap': 'Oranges',
        'legend_label': 'Porcentaje'
    }
}


def create_beyo_logo_text(size: int = 100) -> Image.Image:
    """Create a simple text-based Beyo Tech logo."""
    img = Image.new('RGBA', (size * 3, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    
    # Try to use a nice font, fallback to default
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size // 2)
    except:
        font = ImageFont.load_default()
    
    # Draw logo text
    draw.text((10, size // 4), "BEYO", fill='#7C3AED', font=font)
    draw.text((size + 30, size // 4), "TECH", fill='#C4B5FD', font=font)
    
    return img


def export_map_hd(
    layer: str = 'beyo_investment_score',
    output_dir: str = 'exports',
    dpi: int = 300,
    add_logo: bool = True,
    figsize: tuple = (16, 12)
) -> Path:
    """
    Export a high-resolution map visualization.
    
    Args:
        layer: Data layer to visualize
        output_dir: Output directory
        dpi: Image DPI (300 for print, 150 for web)
        add_logo: Whether to add Beyo Tech branding
        figsize: Figure size in inches
        
    Returns:
        Path to exported image
    """
    print(f"🎨 Generando mapa HD: {layer}")
    
    # Load data
    engine = YucatanAnalytics()
    gdf = engine.load_data()
    
    # Get layer config
    config = LAYER_CONFIG.get(layer, {
        'title': f'📊 {layer}',
        'subtitle': 'Análisis Territorial',
        'cmap': 'Purples',
        'legend_label': 'Valor'
    })
    
    # Check if layer exists, try alternatives
    if layer not in gdf.columns:
        # Try common mappings
        alt_map = {
            'beyo_investment_score': 'pct_autos',
            'single_density': 'pct_solteros',
            'education_level': 'escolaridad'
        }
        if layer in alt_map and alt_map[layer] in gdf.columns:
            layer = alt_map[layer]
        else:
            available = [c for c in gdf.columns if gdf[c].dtype in ['float64', 'int64']][:5]
            print(f"⚠️ Capa '{layer}' no encontrada. Disponibles: {available}")
            return None
    
    # Create figure with dark background
    fig, ax = plt.subplots(1, 1, figsize=figsize, facecolor=BEYO_COLORS['bg_dark'])
    ax.set_facecolor(BEYO_COLORS['bg_dark'])
    
    # Plot the map
    gdf.plot(
        column=layer,
        ax=ax,
        cmap=config['cmap'],
        edgecolor=BEYO_COLORS['purple_mid'],
        linewidth=0.3,
        legend=True,
        legend_kwds={
            'label': config['legend_label'],
            'orientation': 'horizontal',
            'shrink': 0.6,
            'pad': 0.02
        },
        missing_kwds={'color': BEYO_COLORS['purple_dark']}
    )
    
    # Remove axes
    ax.set_axis_off()
    
    # Add title
    fig.suptitle(
        config['title'],
        fontsize=24,
        fontweight='bold',
        color=BEYO_COLORS['purple_light'],
        y=0.95
    )
    
    # Add subtitle
    ax.set_title(
        config['subtitle'],
        fontsize=14,
        color=BEYO_COLORS['text_muted'],
        pad=10
    )
    
    # Style the colorbar
    cbar = fig.axes[-1] if len(fig.axes) > 1 else None
    if cbar:
        cbar.tick_params(colors=BEYO_COLORS['text'], labelsize=10)
        cbar.set_xlabel(config['legend_label'], color=BEYO_COLORS['text'], fontsize=11)
    
    # Add branding text
    if add_logo:
        fig.text(
            0.98, 0.02,
            'BEYO TECH | Inteligencia Territorial',
            ha='right',
            va='bottom',
            fontsize=12,
            color=BEYO_COLORS['purple_mid'],
            fontweight='bold',
            transform=fig.transFigure
        )
        
        fig.text(
            0.02, 0.02,
            'Datos históricos: INEGI 2010',
            ha='left',
            va='bottom',
            fontsize=10,
            color=BEYO_COLORS['text_muted'],
            transform=fig.transFigure
        )
    
    # Create output directory
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Save image
    filename = f"beyo_{layer}_{dpi}dpi.png"
    filepath = output_path / filename
    
    plt.savefig(
        filepath,
        dpi=dpi,
        bbox_inches='tight',
        facecolor=BEYO_COLORS['bg_dark'],
        edgecolor='none',
        pad_inches=0.3
    )
    plt.close()
    
    print(f"✅ Exportado: {filepath}")
    print(f"   Tamaño: {filepath.stat().st_size / 1024 / 1024:.1f} MB")
    
    return filepath


def export_instagram_carousel(layers: list = None, output_dir: str = 'exports/instagram'):
    """
    Export a set of maps optimized for Instagram carousel (1080x1080).
    
    Args:
        layers: List of layers to export
        output_dir: Output directory
    """
    if layers is None:
        layers = ['beyo_investment_score', 'pct_solteros', 'pct_autos', 'escolaridad']
    
    print(f"\n📱 Generando carrusel de Instagram ({len(layers)} imágenes)")
    
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    exported = []
    
    for i, layer in enumerate(layers, 1):
        # Square format for Instagram
        filepath = export_map_hd(
            layer=layer,
            output_dir=output_dir,
            dpi=150,  # Good for web
            figsize=(10, 10),  # Square
            add_logo=True
        )
        if filepath:
            exported.append(filepath)
            print(f"   [{i}/{len(layers)}] ✓ {layer}")
    
    print(f"\n🎉 Carrusel listo: {len(exported)} imágenes en {output_path}")
    return exported


def export_story_format(layer: str = 'beyo_investment_score', output_dir: str = 'exports/stories'):
    """
    Export a map in Instagram Story format (1080x1920).
    
    Args:
        layer: Layer to visualize
        output_dir: Output directory
    """
    print(f"\n📲 Generando formato Story: {layer}")
    
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    # Vertical format for stories
    filepath = export_map_hd(
        layer=layer,
        output_dir=output_dir,
        dpi=150,
        figsize=(9, 16),  # 9:16 aspect ratio
        add_logo=True
    )
    
    return filepath


def main():
    parser = argparse.ArgumentParser(description='Beyo Tech HD Map Exporter')
    parser.add_argument('--layer', type=str, default='beyo_investment_score',
                        help='Layer to visualize (default: beyo_investment_score)')
    parser.add_argument('--output', type=str, default='exports',
                        help='Output directory (default: exports)')
    parser.add_argument('--dpi', type=int, default=300,
                        help='Image DPI (default: 300)')
    parser.add_argument('--instagram', action='store_true',
                        help='Export Instagram carousel')
    parser.add_argument('--story', action='store_true',
                        help='Export Story format')
    parser.add_argument('--all', action='store_true',
                        help='Export all formats')
    
    args = parser.parse_args()
    
    print("\n" + "=" * 50)
    print("🎨 BEYO TECH - HD Map Exporter")
    print("=" * 50)
    
    if args.all or args.instagram:
        export_instagram_carousel(output_dir=f"{args.output}/instagram")
    
    if args.all or args.story:
        export_story_format(layer=args.layer, output_dir=f"{args.output}/stories")
    
    if not args.instagram and not args.story:
        export_map_hd(
            layer=args.layer,
            output_dir=args.output,
            dpi=args.dpi
        )
    
    print("\n✨ ¡Exportación completada!")


if __name__ == '__main__':
    main()
