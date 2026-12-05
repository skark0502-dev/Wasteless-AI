from base64 import b64encode
import sqlite3

import streamlit as st

from src.config import ROOT, PROVENANCE, DB
from src.database import Database
from src.predict import load_model
from src.views import dashboard, data_entry, forecast_page, insights, reports, settings


@st.cache_resource
def initialize(path):
    db = Database(path)
    db.initialize()
    return db


st.set_page_config(page_title="WasteLess AI", page_icon="🌿", layout="wide")
st.html(f"<style>{(ROOT / 'assets/styles.css').read_text()}</style>")
try:
    db = initialize(DB)
except (ValueError, sqlite3.Error) as error:
    st.error(f"Database setup failed. {error}")
    st.stop()

pages = {
    "Overview": dashboard, "Meal records": data_entry, "AI forecast": forecast_page,
    "Impact reports": reports, "Model insights": insights, "Settings & about": settings,
}
with st.sidebar:
    logo = b64encode((ROOT / "assets/logo.svg").read_bytes()).decode("ascii")
    st.html(f'<div class="wl-brand"><img src="data:image/svg+xml;base64,{logo}" alt="">WasteLess AI</div>')
    orgs = {i: (name, kind) for i, name, kind in db.organizations()}
    org = st.selectbox("Organization", tuple(orgs), format_func=lambda i: orgs[i][0])
    selected = st.radio("Navigation", tuple(pages), key="page", label_visibility="collapsed")
    st.divider()
    st.caption(PROVENANCE if org == 1 else "Local workspace. Records are isolated by organization.")

context = {"db": db, "org": org, "organization": orgs[org], "records": db.records(org),
           "settings": db.settings(org), "model": st.cache_resource(load_model)()}
pages[selected](context)
