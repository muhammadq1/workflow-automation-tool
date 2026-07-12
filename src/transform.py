"""Apply the configured filter + group-by + aggregation to a dataset.

Pure data logic, fully driven by a ReportSpec. No file or config concerns here,
which keeps it trivial to unit-test.
"""
from __future__ import annotations

import pandas as pd


def build_report_frame(df: pd.DataFrame, spec, exclude_statuses: list[str]) -> pd.DataFrame:
    work = df.copy()

    # Coerce the metric so aggregation is numeric and reliable.
    work[spec.metric] = pd.to_numeric(work[spec.metric], errors="coerce")

    # Global rule: drop excluded statuses (e.g. cancelled/refunded) if present.
    if exclude_statuses and "status" in work.columns:
        work = work[~work["status"].isin(exclude_statuses)]

    # Optional per-report filter.
    if spec.filter_column and spec.filter_value:
        work = work[work[spec.filter_column].astype(str) == spec.filter_value]

    grouped = (
        work.groupby(spec.group_by)[spec.metric]
        .agg(spec.aggregation)
        .reset_index()
    )
    grouped = grouped.rename(
        columns={spec.metric: f"{spec.aggregation}_{spec.metric}"}
    )
    grouped = grouped.sort_values(
        grouped.columns[-1], ascending=not spec.sort_desc
    ).reset_index(drop=True)
    return grouped
