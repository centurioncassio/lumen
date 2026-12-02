"""Download of the Olist dataset from Kaggle (credentials via KAGGLE_API_TOKEN in `.env`)."""

from pathlib import Path

import kagglehub

from lumen.ingestion.sources import KAGGLE_HANDLE


def download_olist(destination: Path) -> None:
    kagglehub.dataset_download(KAGGLE_HANDLE, output_dir=str(destination), force_download=True)
