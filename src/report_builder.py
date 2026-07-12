"""Write a report DataFrame to a formatted Excel file.

Kept separate from the data logic so the output format can change (styling,
extra sheets, charts) without touching how numbers are computed.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
HEADER_FONT = Font(bold=True, color="FFFFFF")
TITLE_FONT = Font(bold=True, size=14)


def write_report(frame: pd.DataFrame, spec, output_dir: Path) -> Path:
    output_dir.mkdir(parents=True, exist_ok=True)
    out_path = output_dir / spec.output_file

    with pd.ExcelWriter(out_path, engine="openpyxl") as xl:
        frame.to_excel(xl, index=False, sheet_name="Report", startrow=2)
        ws = xl.sheets["Report"]

        ws["A1"] = spec.report_name
        ws["A1"].font = TITLE_FONT

        # Style the header row (row 3 because of the title + startrow).
        for c in range(1, frame.shape[1] + 1):
            cell = ws.cell(row=3, column=c)
            cell.fill = HEADER_FILL
            cell.font = HEADER_FONT
            cell.alignment = Alignment(horizontal="center")

        # Auto-size columns.
        for c in range(1, frame.shape[1] + 1):
            letter = get_column_letter(c)
            values = [str(frame.columns[c - 1])] + [
                str(v) for v in frame.iloc[:, c - 1].tolist()
            ]
            ws.column_dimensions[letter].width = min(max(len(v) for v in values) + 4, 40)

    return out_path
