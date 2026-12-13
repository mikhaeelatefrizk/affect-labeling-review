"""Validate the checked-in screening logs without network access.

Usage:
    python scripts/validate_screening_log.py
    python scripts/validate_screening_log.py path/to/completed_hand_log.csv

The default targets are the example template and the PubMed reconstruction.
Each derived row must reproduce the offline corpus-to-includes join. Only
completed hand logs are checked for exact PRISMA inclusion and subset totals.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import SchemaError

if __package__:
    from . import build_derived_screening_log as builder
else:
    import build_derived_screening_log as builder

SCHEMA_PATH = builder.DATA_DIR / "screening_log.schema.json"
PRISMA_CSV = builder.REPO_ROOT / "prisma" / "prisma_counts.csv"
TEMPLATE = builder.DATA_DIR / "screening_log.template.csv"
DEFAULT_TARGETS = [TEMPLATE, builder.OUT_CSV]


def load_schema() -> dict:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return schema


def load_canonical_counts() -> dict[str, int]:
    rows, _ = builder.read_table(PRISMA_CSV, ("stage", "sub_stage", "count", "description"))
    counts = {}
    for line, row in rows:
        key = row["sub_stage"]
        if not key or key in counts or not re.fullmatch(r"[0-9]+", row["count"]):
            raise ValueError(f"{PRISMA_CSV}:{line}: invalid or duplicate count for {key!r}")
        counts[key] = int(row["count"])
    return counts


def validate_row(row: builder.Row, validator: Draft202012Validator, lineno: int) -> list[str]:
    """Map CSV strings to the types used by the published JSON Schema."""
    data = {key: value for key, value in row.items() if value != ""}
    if re.fullmatch(r"[0-9]{4}", data.get("year", "")):
        data["year"] = int(data["year"])
    errors = []
    for err in validator.iter_errors(data):
        field = ".".join(map(str, err.path)) or "row"
        errors.append(f"line {lineno}: {field}: {err.message}")
    return errors


def validate_file(path: Path, schema: dict) -> tuple[int, int, list[str], Counter]:
    """Check structure, fields, identity and the decision attached to each record."""
    errors = []
    counts = Counter()
    valid = 0
    derived = path.name == builder.OUT_CSV.name
    template = path.resolve() == TEMPLATE
    expected = {}
    try:
        if derived:
            records, _ = builder.read_table(path, builder.LOG_FIELDS)
            rebuilt, _ = builder.derive(builder.CORPUS_CSV, builder.INCLUDED_CSV)
            expected = {row["record_id"]: row for row in rebuilt}
        else:
            records, _ = builder.read_table(
                path, tuple(schema["required"]), tuple(schema["properties"])
            )
    except (ValueError, OSError) as exc:
        return 0, 0, [str(exc)], counts

    if template and len(records) != 1:
        errors.append("Template must contain exactly one example record")

    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    for line, row in records:
        issues = validate_row(row, validator, line)
        if derived:
            reference = expected.pop(row["record_id"], None)
            if reference is None:
                issues.append(f"line {line}: record_id {row['record_id']!r} absent from corpus")
            else:
                changed = [key for key in builder.LOG_FIELDS if row[key] != reference[key]]
                if changed:
                    issues.append(
                        f"line {line}: {row['record_id']} differs from offline join "
                        f"in {', '.join(changed)}"
                    )
        elif not template:
            if row["decision"] not in {"include", "exclude"}:
                issues.append(f"line {line}: hand log requires a final include or exclude decision")
            if row.get("screener_id") == "derived_pubmed_2026":
                issues.append(f"line {line}: derived records do not belong in a hand log")

        if issues:
            errors.extend(issues)
        else:
            valid += 1
        counts[row["decision"]] += 1
        if row["decision"] == "include" and row.get("synthesis_subset"):
            counts[f"subset:{row['synthesis_subset']}"] += 1

    if expected:
        errors.append(f"{len(expected)} missing corpus records, beginning with {next(iter(expected))}")
    return len(records), valid, errors, counts


def reconcile_with_prisma(
    counts: dict[str, int], canonical: dict[str, int], path: Path
) -> list[str]:
    """A reconstruction covers only part of the identifiable positive set."""
    if path.resolve() == TEMPLATE:
        return []
    derived = path.name == builder.OUT_CSV.name
    errors = []
    if derived and counts.get("include", 0) == 0:
        errors.append("The reconstruction matched no included papers")

    for key, limit in canonical.items():
        if key == "total":
            metric = "include"
        elif key.startswith("subset_"):
            metric = "subset:" + key.removeprefix("subset_")
        else:
            continue
        actual = counts.get(metric, 0)
        if actual > limit or (not derived and actual != limit):
            errors.append(f"{metric} count is {actual}, PRISMA reports {limit}")
    return errors


def main(argv: list[str]) -> int:
    try:
        schema = load_schema()
        canonical = load_canonical_counts()
        subsets = schema["properties"]["synthesis_subset"]["enum"]
        keys = {f"subset_{name}" for name in subsets if name}
        if {k for k in canonical if k.startswith("subset_")} != keys:
            raise ValueError("PRISMA subsets differ from the screening schema")
        if sum(canonical[k] for k in keys) != canonical.get("total"):
            raise ValueError("PRISMA subset counts do not sum to the inclusion total")
    except (OSError, ValueError, KeyError, SchemaError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1

    targets = [Path(arg).resolve() for arg in argv[1:]] or DEFAULT_TARGETS
    total_errors = 0
    for target in targets:
        print(f"\n=== {target.name} ===")
        rows, valid, errors, counts = validate_file(target, schema)
        if rows:
            errors.extend(reconcile_with_prisma(counts, canonical, target))
        print(f"rows: {rows}, valid: {valid}")
        for key, count in sorted(counts.items()):
            print(f"  {key}: {count}")
        for error in errors[:20]:
            print(f"  - {error}")
        if len(errors) > 20:
            print(f"  ... and {len(errors) - 20} more")
        total_errors += len(errors)

    if total_errors:
        print(f"FAIL: {total_errors} error(s).")
        return 1
    print("OK: all checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
