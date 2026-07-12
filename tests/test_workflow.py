"""Tests for the config-driven reporting engine.

Run with:  python -m pytest -q   (or)   python tests/test_workflow.py
Focus on the pure logic (transform + validation) plus a full smoke run.
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import config_loader   # noqa: E402
import transform       # noqa: E402
import validate        # noqa: E402


def _sample_df():
    return pd.DataFrame(
        {
            "order_id": [1, 2, 3, 4],
            "date": ["2026-02-01", "2026-02-01", "2026-02-02", "2026-02-02"],
            "location": ["Downtown", "Midtown", "Downtown", "Midtown"],
            "revenue": [100.0, 50.0, 200.0, 25.0],
            "units": [2, 1, 4, 1],
            "status": ["completed", "cancelled", "completed", "completed"],
        }
    )


def _spec(**kw):
    base = dict(
        report_name="t", source="orders", group_by="location",
        metric="revenue", aggregation="sum", output_file="t.xlsx",
    )
    base.update(kw)
    return config_loader.ReportSpec(**base)


def test_groupby_sum_excludes_statuses():
    df = _sample_df()
    frame = transform.build_report_frame(df, _spec(), exclude_statuses=["cancelled"])
    downtown = frame.loc[frame["location"] == "Downtown", "sum_revenue"].iloc[0]
    midtown = frame.loc[frame["location"] == "Midtown", "sum_revenue"].iloc[0]
    assert downtown == 300.0          # 100 + 200
    assert midtown == 25.0            # cancelled 50 excluded


def test_filter_applied():
    df = _sample_df()
    frame = transform.build_report_frame(
        df, _spec(filter_column="location", filter_value="Downtown"),
        exclude_statuses=[],
    )
    assert list(frame["location"]) == ["Downtown"]


def test_sort_desc():
    df = _sample_df()
    frame = transform.build_report_frame(df, _spec(), exclude_statuses=[])
    assert frame["sum_revenue"].is_monotonic_decreasing


def test_missing_column_detected():
    df = _sample_df().drop(columns=["revenue"])
    issues = validate.validate_dataset(df, "orders")
    assert any("missing required columns" in i for i in issues)


def test_report_field_check_flags_bad_column():
    df = _sample_df()
    issues = validate.report_field_check(df, _spec(group_by="nonexistent"))
    assert any("nonexistent" in i for i in issues)


def test_config_loads():
    cfg = config_loader.load_config(ROOT / "config" / "report_config.xlsx")
    assert len(cfg.reports) >= 1
    assert "orders" in cfg.sources


if __name__ == "__main__":
    failures = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS {name}")
            except AssertionError as e:
                failures += 1
                print(f"FAIL {name}: {e}")
    sys.exit(1 if failures else 0)
