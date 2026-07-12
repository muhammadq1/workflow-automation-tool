# AI-Assisted Workflow Automation Tool

A configuration-driven reporting tool that replaces a repetitive, manual,
multi-step reporting process with a single automated run. Report parameters —
what to filter, group, aggregate, and where to save — are controlled from an
**Excel configuration file**, so the workflow changes without touching a line of
source code.

> **Status:** Fully runnable locally against the included synthetic sample data.
> No API keys required. The API source adapter is optional and off by default.

## Why it exists

Producing recurring business reports by hand means repeating the same filter →
pivot → sort → format → save steps for every report, every week. That is slow,
inconsistent, and easy to get wrong. This tool encodes the process once and
drives it from config. See [`docs/workflow_map.md`](docs/workflow_map.md) for the
full mapping of inputs, outputs, dependencies, and failure points that the design
is built on.

## How it works

```
config/report_config.xlsx        data/sample/orders.csv
        │                                │
        ▼                                ▼
   config_loader ──► sources ──► validate ──► transform ──► report_builder ──► output/*.xlsx
        └──────────────────── run.py (orchestrator) ───────────────────────┘
```

For each report defined in the config, the tool loads the source, validates it,
applies the configured filter/group/aggregation, and writes a formatted Excel
report — all in one command.

## The Excel config (`config/report_config.xlsx`)

Three sheets control everything:

**Settings** — global parameters.

| setting | value |
|---------|-------|
| input_dir | data/sample |
| output_dir | output |
| exclude_statuses | cancelled,refunded |

**Sources** — where each dataset comes from (`csv` or `api`).

| source | type | path_or_url |
|--------|------|-------------|
| orders | csv | orders.csv |

**Reports** — one row = one report. Add a row, get a new report. No code change.

| report_name | source | filter_column | filter_value | group_by | metric | aggregation | sort_desc | output_file |
|-------------|--------|---------------|--------------|----------|--------|-------------|-----------|-------------|
| Revenue by Location | orders | | | location | revenue | sum | yes | revenue_by_location.xlsx |
| Units by Category (Downtown) | orders | location | Downtown | category | units | sum | yes | downtown_units_by_category.xlsx |

## How to run

```bash
python -m pip install -r requirements.txt

# (optional) regenerate the starter config workbook
python tools/make_config.py

# run the full reporting workflow
python src/run.py

# fail loudly on any error (for scheduled/automated use)
python src/run.py --strict
```

Reports are written to `output/`. A run log is printed showing every source
loaded, every data warning, and every report built.

## Validation & error handling

The tool is built to fail loud, not silent:

- **Config errors** — missing sheets, unknown sources, invalid aggregations, or a report referencing a column that doesn't exist are reported with the exact row.
- **Input errors** — missing files or wrong extensions skip that report with a clear message.
- **Data warnings** — non-numeric or negative metrics, unparseable dates, duplicate/null keys are logged for review.
- **`--strict`** — turns accumulated errors into a non-zero exit code so a scheduler can alert on failure.

## Tests

```bash
python -m pytest -q          # or: python tests/test_workflow.py
```

Covers the group/filter/aggregate logic, status exclusion, sort order, and the
validation checks, plus a config-load smoke test.

## Project structure

```
workflow-automation-tool/
├── README.md
├── requirements.txt
├── config/
│   └── report_config.xlsx     # the control file (edit this to change reports)
├── tools/
│   └── make_config.py         # regenerates the starter config workbook
├── src/
│   ├── config_loader.py       # load + validate the Excel config
│   ├── sources.py             # csv / api data adapters
│   ├── validate.py            # input & record-consistency checks
│   ├── transform.py           # filter + group-by + aggregate
│   ├── report_builder.py      # write formatted Excel reports
│   └── run.py                 # orchestrator / entry point
├── data/sample/
│   └── orders.csv             # synthetic sample data
├── docs/
│   └── workflow_map.md        # inputs, outputs, dependencies, failure points
├── tests/
│   └── test_workflow.py
└── output/                    # generated reports (gitignored)
```

## Design notes

- **Config over code.** New reports and sources are Excel edits, not deployments.
- **Separation of concerns.** Data logic (`transform`) is decoupled from I/O (`sources`, `report_builder`) so each is independently testable.
- **Fail loud.** Every failure point identified in the workflow map has explicit handling.
