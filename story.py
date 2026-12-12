"""FlowAhead demo story: guest, organizer and city coordinator on one live map.

Run: uv run streamlit run story.py
The same page without a server: open story.html (python storypage.py rebuilds it).
"""

from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components

import storypage

st.set_page_config(page_title="FlowAhead: demo story", page_icon="🚦", layout="wide",
                   initial_sidebar_state="collapsed")
st.markdown(
    """<style>
    .block-container {padding: 0 !important; max-width: 100% !important;}
    header[data-testid="stHeader"], footer, [data-testid="stToolbar"] {display: none !important;}
    [data-testid="stAppViewContainer"] {background: #070b14;}
    iframe {display: block; height: 100vh !important; width: 100vw !important;}
    [data-testid="stVerticalBlock"] {gap: 0 !important;}
    [data-testid="stElementContainer"]:has(style) {display: none !important;}
    [data-testid="stMain"], .stApp {overflow: hidden !important;}
    </style>""",
    unsafe_allow_html=True,
)
components.html(storypage.build_html(), height=900, scrolling=False)
