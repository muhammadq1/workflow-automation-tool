"""Load and validate the Excel configuration workbook.

Turns the three config sheets (Settings, Sources, Reports) into plain Python
objects the engine can use. Every report definition is validated here so a
misconfigured row fails loudly with a clear message instead of halfway through
a run.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

VALID_AGGREGATIONS = {"sum", "mean", "count", "min", "max"}
VALID_SOURCE_TYPES = {"csv", "api"}


class ConfigError(Exception):
    """Raised when the configuration workbook is invalid."""


@dataclass
class Source:
    name: str
    type: str
    path_or_url: str


@dataclass
class ReportSpec:
    report_name: str
    source: str
    group_by: str
    metric: str
    aggregation: str
    output_file: str
    filter_column: str = ""
    filter_value: str = ""
    sort_desc: bool = True


@dataclass
class Config:
    settings: dict
    sources: dict[str, Source]
    reports: list[ReportSpec] = field(default_factory=list)

    @property
    def input_dir(self) -> str:
        return self.settings.get("input_dir", "data/sample")

    @property
    def output_dir(self) -> str:
        return self.settings.get("output_dir", "output")

    @property
    def exclude_statuses(self) -> list[str]:
        raw = self.settings.get("exclude_statuses", "")
        return [s.strip() for s in str(raw).split(",") if s.strip()]


def _yes(val) -> bool:
    return str(val).strip().lower() in {"yes", "true", "1", "y"}


def load_config(config_path: Path) -> Config:
    if not config_path.exists():
        raise ConfigError(f"config workbook not found: {config_path}")

    sheets = pd.read_excel(config_path, sheet_name=None, dtype=str)
    for required in ("Settings", "Sources", "Reports"):
        if required not in sheets:
            raise ConfigError(f"config is missing required sheet: '{required}'")

    settings = {
        str(r["setting"]).strip(): str(r["value"]).strip()
        for _, r in sheets["Settings"].fillna("").iterrows()
        if str(r["setting"]).strip()
    }

    sources: dict[str, Source] = {}
    for _, r in sheets["Sources"].fillna("").iterrows():
        name = str(r["source"]).strip()
        if not name:
            continue
        stype = str(r["type"]).strip().lower()
        if stype not in VALID_SOURCE_TYPES:
            raise ConfigError(
                f"source '{name}' has invalid type '{stype}' "
                f"(expected one of {sorted(VALID_SOURCE_TYPES)})"
            )
        sources[name] = Source(name, stype, str(r["path_or_url"]).strip())

    reports: list[ReportSpec] = []
    for i, r in sheets["Reports"].fillna("").iterrows():
        name = str(r["report_name"]).strip()
        if not name:
            continue
        spec = ReportSpec(
            report_name=name,
            source=str(r["source"]).strip(),
            filter_column=str(r["filter_column"]).strip(),
            filter_value=str(r["filter_value"]).strip(),
            group_by=str(r["group_by"]).strip(),
            metric=str(r["metric"]).strip(),
            aggregation=str(r["aggregation"]).strip().lower(),
            sort_desc=_yes(r["sort_desc"]),
            output_file=str(r["output_file"]).strip(),
        )
        _validate_report(spec, sources, row=i + 2)
        reports.append(spec)

    if not reports:
        raise ConfigError("no report definitions found in the 'Reports' sheet")

    return Config(settings=settings, sources=sources, reports=reports)


def _validate_report(spec: ReportSpec, sources: dict, row: int) -> None:
    where = f"Reports row {row} ('{spec.report_name}')"
    if spec.source not in sources:
        raise ConfigError(f"{where}: unknown source '{spec.source}'")
    if not spec.group_by:
        raise ConfigError(f"{where}: group_by is required")
    if not spec.metric:
        raise ConfigError(f"{where}: metric is required")
    if spec.aggregation not in VALID_AGGREGATIONS:
        raise ConfigError(
            f"{where}: invalid aggregation '{spec.aggregation}' "
            f"(expected one of {sorted(VALID_AGGREGATIONS)})"
        )
    if not spec.output_file:
        raise ConfigError(f"{where}: output_file is required")
