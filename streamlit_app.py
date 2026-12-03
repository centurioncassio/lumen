"""Streamlit entry point: `uv run streamlit run streamlit_app.py`."""

from pathlib import Path

from dotenv import load_dotenv

from lumen.dashboard.app import render
from lumen.release.fetch import ensure_database
from lumen.settings import duckdb_path

load_dotenv(Path(".env"))
ensure_database(duckdb_path())  # demo deploy: fetch the pinned marts release if missing

render()
