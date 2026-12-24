"""Validate the checked-in screening logs without network access.

Usage:
    python scripts/validate_screening_log.py
    python scripts/validate_screening_log.py decisions.csv
    python scripts/validate_screening_log.py --corpus candidates.csv decisions.csv

The default targets are the example template and the PubMed reconstruction.
Each derived row must reproduce the offline corpus-to-includes join. New
human decisions have their own denominator. A row check alone cannot prove
coverage, and historical totals mix papers and contrasts.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker
from jsonschema.exceptions import SchemaError

if __package__:
    from . import build_derived_screening_log as builder
    from . import compare_screening as comparison
else:
    import build_derived_screening_log as builder
    import compare_screening as comparison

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


def load_candidates(path: Path) -> dict[str, builder.Row]:
    """A candidate list identifies the records to screen, without decisions."""
    rows, _ = builder.read_table(path, ("record_id", "title"), builder.CORPUS_FIELDS)
    for line, row in rows:
        if not re.fullmatch(r"[A-Za-z0-9_:-]+", row["record_id"]) or not comparison.has_content(row["title"]):
            raise ValueError(f"{path}:{line}: invalid candidate record_id or missing title")
        if row.get("pmid") and not re.fullmatch(r"[1-9][0-9]*", row["pmid"]):
            raise ValueError(f"{path}:{line}: invalid candidate PMID")
        if row.get("doi") and not comparison.valid_doi(row["doi"]):
            raise ValueError(f"{path}:{line}: invalid candidate DOI")
    return {row["record_id"]: row for _, row in rows}


def hand_issues(row: builder.Row, line: int, expected: dict[str, builder.Row] | None) -> list[str]:
    issues = []
    if row["decision"] not in {"include", "exclude"}:
        issues.append(f"line {line}: hand log requires a final include or exclude decision")
    for field in ("decision_stage", "screening_date"):
        if not row.get(field, "").strip():
            issues.append(f"line {line}: hand log requires {field}")
    if not comparison.human_reviewer_key(row.get("screener_id", "")):
        issues.append(f"line {line}: hand log requires a visible human screener_id")
    if not comparison.has_content(row["title"]):
        issues.append(f"line {line}: missing title")
    if row.get("exclusion_reason") == "other" and not comparison.has_content(row.get("notes", "")):
        issues.append(f"line {line}: explain the other reason in notes")
    if row.get("doi") and not comparison.valid_doi(row["doi"]):
        issues.append(f"line {line}: invalid DOI")

    if expected is not None:
        ref = expected.pop(row["record_id"], None)
        if ref is None:
            issues.append(f"line {line}: record_id absent from the candidate list")
        else:
            if row["title"] != ref["title"]:
                issues.append(f"line {line}: title differs from the candidate list")
            for key in ("pmid", "doi"):
                if row.get(key) and ref.get(key) and row[key].lower() != ref[key].lower():
                    issues.append(f"line {line}: {key} differs from the candidate list")
    return issues


def validate_file(
    path: Path, schema: dict, *, candidates: dict[str, builder.Row] | None = None
) -> tuple[int, int, list[str], Counter]:
    """Check structure, fields, identity and the decision attached to each record."""
    errors = []
    counts = Counter()
    valid = 0
    derived = path.name == builder.OUT_CSV.name
    template = path.resolve() == TEMPLATE
    expected = candidates.copy() if candidates is not None else None
    if candidates is not None and (derived or template):
        return 0, 0, ["--corpus requires a separate human decision log"], counts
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
            issues.extend(hand_issues(row, line, expected))

        if issues:
            errors.extend(issues)
            continue
        valid += 1
        counts[row["decision"]] += 1
        if row["decision"] == "include" and row.get("synthesis_subset"):
            counts[f"subset:{row['synthesis_subset']}"] += 1
        if not derived and not template:
            counts[f"stage:{row['decision_stage']}"] += 1
            if row["decision"] == "exclude":
                counts[f"reason:{row['exclusion_reason']}"] += 1

    if expected:
        errors.append(f"{len(expected)} missing corpus records, beginning with {next(iter(expected))}")
    return len(records), valid, errors, counts


def reconcile_with_prisma(
    counts: dict[str, int], canonical: dict[str, int], path: Path
) -> list[str]:
    """Keep the historical upper-bound check specific to the reconstruction."""
    if path.name != builder.OUT_CSV.name:
        return []
    errors = []
    if counts.get("include", 0) == 0:
        errors.append("The reconstruction matched no included papers")

    for key, limit in canonical.items():
        if key == "total":
            metric = "include"
        elif key.startswith("subset_"):
            metric = "subset:" + key.removeprefix("subset_")
        else:
            continue
        actual = counts.get(metric, 0)
        if actual > limit:
            errors.append(f"{metric} count is {actual}, PRISMA reports {limit}")
    return errors


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--corpus", type=Path, help="Require exact coverage of this candidate CSV by each human log")
    parser.add_argument("logs", nargs="*", type=Path, help="One CSV per human screening pass")
    args = parser.parse_args(argv[1:])
    targets = [path.resolve() for path in args.logs] or DEFAULT_TARGETS
    try:
        schema = load_schema()
        if args.corpus and not args.logs:
            raise ValueError("--corpus requires at least one human decision log")
        candidates = load_candidates(args.corpus) if args.corpus else None
        canonical = {}
        if any(path.name == builder.OUT_CSV.name for path in targets):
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

    total_errors = 0
    for target in targets:
        print(f"\n=== {target.name} ===")
        rows, valid, errors, counts = validate_file(target, schema, candidates=candidates)
        if target.name == builder.OUT_CSV.name:
            print("PubMed reconstruction. Unmatched records remain unknown.")
            errors.extend(reconcile_with_prisma(counts, canonical, target))
        elif target == TEMPLATE:
            print("Example only.")
        else:
            print("Human screening. Historical PRISMA totals mix papers and contrasts and are not targets.")
            if candidates is None:
                print("Coverage not checked. Use --corpus with a candidate CSV to verify coverage.")
            elif not errors:
                print(f"Coverage verified for {len(candidates)} candidate IDs and titles in the supplied CSV.")
            else:
                print("Candidate coverage not verified.")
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
