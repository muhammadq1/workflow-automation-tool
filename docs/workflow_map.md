# Workflow Map

Before writing any code, the manual reporting process this tool replaces was
mapped end to end — inputs, outputs, dependencies, and failure points. This is
that map, and it doubles as the spec the engine implements.

## The manual process being replaced

Previously, producing the weekly location reports meant repeating these steps by
hand for every report:

1. Open the raw orders export.
2. Filter out cancelled/refunded orders.
3. Filter to the relevant location or channel.
4. Build a pivot (group by, sum/mean a metric).
5. Sort, format, and save each result as its own workbook.

Slow, error-prone, and inconsistent between runs. The tool collapses all of it
into one config-driven run.

## Inputs

| Input | Form | Source of truth |
|-------|------|-----------------|
| Raw dataset | CSV (or JSON via API adapter) | `data/sample/orders.csv` |
| Report definitions | Excel workbook | `config/report_config.xlsx` |
| Global settings | Excel `Settings` sheet | input/output dirs, excluded statuses |

## Outputs

| Output | Form | Location |
|--------|------|----------|
| One formatted report per definition | `.xlsx` | `output/` |
| Run log | stdout | console |

## Dependencies

```
config_loader ──► sources ──► validate ──► transform ──► report_builder
      ▲                                                        
      └──────────────── run.py (orchestrator) ────────────────┘
```

- `run.py` depends on all modules.
- `sources` depends on `config_loader` (Source objects).
- `transform` and `report_builder` depend only on a DataFrame + ReportSpec (easy to test in isolation).

## Failure points and how they're handled

| Failure point | Handling |
|---------------|----------|
| Config workbook missing / missing sheet | `ConfigError` with the sheet name |
| Invalid aggregation or source type | `ConfigError` naming the offending row |
| Input file missing or wrong extension | `SourceError`, report skipped |
| Non-numeric / negative metric values | Data warning logged; metric coerced |
| Unparseable dates | Data warning logged |
| Duplicate / null keys | Data warning logged |
| Report references a column not in data | `CONFIG ERROR`, that report skipped |
| API source unreachable | `SourceError`, report skipped |

`--strict` turns accumulated errors into a non-zero exit code so the tool can be
wired into an automated schedule that alerts on failure.

## Extending it

- **New report:** add a row to the `Reports` sheet. No code change.
- **New data source:** add a row to `Sources`; for a new *type*, add one function in `sources.py`.
- **New output format:** change `report_builder.py` only.
