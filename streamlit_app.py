"""Streamlit entry point: `uv run streamlit run streamlit_app.py`."""

from pathlib import Path

from dotenv import load_dotenv

from lumen.dashboard.app import render

load_dotenv(Path(".env"))

render()
