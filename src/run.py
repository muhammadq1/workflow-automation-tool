"""Orchestrator / entry point for the AI-assisted workflow automation tool.

Replaces a repetitive, manual, multi-step reporting process with a single
config-driven run:

    load config -> for each report: load source -> validate -> transform -> write

Add or change reports by editing config/report_config.xlsx. No code changes.

Usage:
    python src/run.py
    python src/run.py --config path/to/report_config.xlsx --strict
"""
from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path

import config_loader
import sources as src_mod
import validate as validators
import transform
import report_builder

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "config" / "report_config.xlsx"


def log(msg: str) -> None:
    print(f"{datetime.now().isoformat(timespec='seconds')}  {msg}")


def run(config_path: Path, strict: bool) -> int:
    cfg = config_loader.load_config(config_path)
    input_dir = ROOT / cfg.input_dir
    output_dir = ROOT / cfg.output_dir
    log(f"loaded config: {len(cfg.reports)} report(s), "
        f"{len(cfg.sources)} source(s)")

    # Load + validate every source once, caching frames.
    frames: dict[str, "object"] = {}
    had_errors = False
    for name, source in cfg.sources.items():
        try:
            df = src_mod.load_source(source, input_dir)
        except src_mod.SourceError as exc:
            log(f"SOURCE ERROR: {exc}")
            had_errors = True
            continue
        issues = validators.validate_dataset(df, name)
        for issue in issues:
            log(f"DATA WARNING: {issue}")
        frames[name] = df
        log(f"source '{name}': loaded {len(df)} rows"
            + (f", {len(issues)} data warning(s)" if issues else ", clean"))

    if strict and had_errors:
        log("strict mode: aborting due to source errors")
        return 1

    built = 0
    for spec in cfg.reports:
        if spec.source not in frames:
            log(f"SKIP '{spec.report_name}': source '{spec.source}' unavailable")
            had_errors = True
            continue
        df = frames[spec.source]
        field_issues = validators.report_field_check(df, spec)
        if field_issues:
            for issue in field_issues:
                log(f"CONFIG ERROR: {issue}")
            had_errors = True
            continue
        frame = transform.build_report_frame(df, spec, cfg.exclude_statuses)
        out_path = report_builder.write_report(frame, spec, output_dir)
        log(f"built '{spec.report_name}' -> {out_path.relative_to(ROOT)} "
            f"({len(frame)} rows)")
        built += 1

    log(f"done: {built}/{len(cfg.reports)} report(s) generated")
    return 1 if (strict and had_errors) else 0


def main() -> None:
    p = argparse.ArgumentParser(description="Config-driven reporting automation tool")
    p.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    p.add_argument("--strict", action="store_true",
                   help="exit non-zero if any source/report error occurs")
    args = p.parse_args()
    try:
        code = run(args.config, args.strict)
    except config_loader.ConfigError as exc:
        log(f"CONFIG ERROR: {exc}")
        code = 2
    sys.exit(code)


if __name__ == "__main__":
    main()
