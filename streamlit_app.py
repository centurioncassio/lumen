"""Streamlit entry point: `uv run streamlit run streamlit_app.py`."""

import contextlib
import os
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from streamlit.errors import StreamlitSecretNotFoundError

from lumen.dashboard.app import render
from lumen.release.fetch import ensure_database
from lumen.settings import duckdb_path, export_secrets

load_dotenv(Path(".env"))
# Streamlit Cloud: secrets set in the app. Locally there is no secrets.toml; .env applies.
with contextlib.suppress(StreamlitSecretNotFoundError):
    export_secrets(dict(st.secrets), os.environ)
ensure_database(duckdb_path())  # demo deploy: fetch the pinned marts release if missing

render()
