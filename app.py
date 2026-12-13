"""Sirve el mismo atlas de public/ y revisa el DENUE en segundo plano."""

import logging
import os
from pathlib import Path
from threading import Thread

import streamlit as st
from streamlit.components.v1 import declare_component

st.set_page_config(page_title="Atlas Yucatán", layout="wide", initial_sidebar_state="collapsed")
st.html("""
<style>
  .stApp { background: #111a26; }
  [data-testid="stHeader"] { display: none; }
  .stMainBlockContainer { padding: 0; max-width: none; }
  iframe[title$="atlas_yucatan"] { display: block; height: 100dvh !important; }
</style>
""")
atlas = declare_component("atlas_yucatan", path=Path(__file__).resolve().parent / "public")
atlas(key="atlas")


def refresh():
    try:
        from src.denue import update
        update()
    except Exception:
        # El servidor puede estar sin red o montado en modo de solo lectura.
        logging.exception("No se actualizó el DENUE; se conserva el último corte válido.")


@st.cache_resource(ttl="1d")
def check_once_per_server():
    worker = Thread(target=refresh, name="denue", daemon=True)
    worker.start()
    return worker


@st.fragment(run_every="1d")
def schedule():
    if os.environ.get("ATLAS_ACTUALIZAR", "1") != "0":
        check_once_per_server()


schedule()
