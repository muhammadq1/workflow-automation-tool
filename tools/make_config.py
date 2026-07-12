"""Generate the Excel configuration workbook that drives the reporting tool.

The whole point of the tool is that analysts control reports from this workbook,
not from code. This generator just produces a sensible starting config so the
repo runs out of the box; edit report_config.xlsx directly to change behavior.

Run:  python tools/make_config.py
"""
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "config" / "report_config.xlsx"

HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(bold=True, color="FFFFFF")


def _style_header(ws, ncols):
    for c in range(1, ncols + 1):
        cell = ws.cell(row=1, column=c)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT


def _autosize(ws):
    for col in ws.columns:
        width = max((len(str(c.value)) for c in col if c.value is not None), default=10)
        ws.column_dimensions[col[0].column_letter].width = min(width + 3, 45)


def build():
    wb = Workbook()

    # --- Settings sheet: global parameters --------------------------------
    ws = wb.active
    ws.title = "Settings"
    ws.append(["setting", "value"])
    ws.append(["input_dir", "data/sample"])
    ws.append(["output_dir", "output"])
    ws.append(["exclude_statuses", "cancelled,refunded"])
    _style_header(ws, 2)
    _autosize(ws)

    # --- Sources sheet: where each dataset comes from ---------------------
    ws2 = wb.create_sheet("Sources")
    ws2.append(["source", "type", "path_or_url"])
    ws2.append(["orders", "csv", "orders.csv"])
    # Example API source (disabled by default; type 'api' would activate it):
    ws2.append(["orders_api_example", "csv", "orders.csv"])
    _style_header(ws2, 3)
    _autosize(ws2)

    # --- Reports sheet: one row = one report, fully config-driven ---------
    ws3 = wb.create_sheet("Reports")
    headers = [
        "report_name", "source", "filter_column", "filter_value",
        "group_by", "metric", "aggregation", "sort_desc", "output_file",
    ]
    ws3.append(headers)
    rows = [
        ["Revenue by Location", "orders", "", "", "location", "revenue", "sum", "yes", "revenue_by_location.xlsx"],
        ["Units by Category (Downtown)", "orders", "location", "Downtown", "category", "units", "sum", "yes", "downtown_units_by_category.xlsx"],
        ["Revenue by Channel", "orders", "", "", "channel", "revenue", "sum", "yes", "revenue_by_channel.xlsx"],
        ["Avg Order Value by Location", "orders", "", "", "location", "revenue", "mean", "yes", "aov_by_location.xlsx"],
    ]
    for r in rows:
        ws3.append(r)
    _style_header(ws3, len(headers))
    _autosize(ws3)

    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    wb.save(CONFIG_PATH)
    print(f"wrote {CONFIG_PATH.relative_to(ROOT)} with "
          f"{len(rows)} report definitions")


if __name__ == "__main__":
    build()
