"""Data source adapters.

Abstracts *where* data comes from so the rest of the engine doesn't care.
Two adapters are supported:
  - csv: read a local file from the configured input directory
  - api: GET a JSON array from a REST endpoint (optional; needs network)

Adding a new source type means adding one function here, nothing else changes.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from config_loader import Source


class SourceError(Exception):
    pass


def load_source(source: Source, input_dir: Path) -> pd.DataFrame:
    if source.type == "csv":
        return _load_csv(source, input_dir)
    if source.type == "api":
        return _load_api(source)
    raise SourceError(f"unsupported source type: {source.type}")


def _load_csv(source: Source, input_dir: Path) -> pd.DataFrame:
    path = input_dir / source.path_or_url
    if not path.exists():
        raise SourceError(f"input file not found for source '{source.name}': {path}")
    if path.suffix.lower() != ".csv":
        raise SourceError(
            f"source '{source.name}' expects a .csv file but got '{path.name}'"
        )
    return pd.read_csv(path)


def _load_api(source: Source) -> pd.DataFrame:
    # Imported lazily so the tool runs with no network for the common CSV case.
    import requests

    try:
        resp = requests.get(source.path_or_url, timeout=20)
        resp.raise_for_status()
    except requests.RequestException as exc:  # noqa: BLE001
        raise SourceError(f"API source '{source.name}' failed: {exc}") from exc
    payload = resp.json()
    records = payload.get("data", payload) if isinstance(payload, dict) else payload
    return pd.DataFrame(records)
