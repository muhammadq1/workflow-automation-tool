"""Input validation and record-consistency checks.

Runs before any report is built so bad or inconsistent data is caught up front
rather than producing a silently wrong report. Problems are returned as a list
of human-readable issues; the caller decides whether to warn or stop.
"""
from __future__ import annotations

import pandas as pd


REQUIRED_COLUMNS = ["order_id", "date", "location", "revenue", "units", "status"]


def validate_dataset(df: pd.DataFrame, source_name: str) -> list[str]:
    issues: list[str] = []

    # Structural check: required columns present.
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        issues.append(f"[{source_name}] missing required columns: {missing}")
        return issues  # can't check further without the columns

    # Type / format checks.
    bad_dates = pd.to_datetime(df["date"], errors="coerce").isna().sum()
    if bad_dates:
        issues.append(f"[{source_name}] {bad_dates} row(s) with unparseable dates")

    for numeric in ("revenue", "units"):
        coerced = pd.to_numeric(df[numeric], errors="coerce")
        bad = coerced.isna().sum()
        if bad:
            issues.append(f"[{source_name}] {bad} non-numeric value(s) in '{numeric}'")
        if (coerced < 0).any():
            issues.append(f"[{source_name}] negative value(s) in '{numeric}'")

    # Consistency check: duplicate order IDs.
    dupes = int(df["order_id"].duplicated().sum())
    if dupes:
        issues.append(f"[{source_name}] {dupes} duplicate order_id(s)")

    # Consistency check: null keys.
    null_keys = int(df["order_id"].isna().sum() + df["location"].isna().sum())
    if null_keys:
        issues.append(f"[{source_name}] {null_keys} row(s) with null order_id/location")

    return issues


def report_field_check(df: pd.DataFrame, spec) -> list[str]:
    """Confirm the columns a report references actually exist in the data."""
    issues = []
    needed = [c for c in [spec.group_by, spec.metric, spec.filter_column] if c]
    for col in needed:
        if col not in df.columns:
            issues.append(
                f"report '{spec.report_name}' references missing column '{col}'"
            )
    return issues
