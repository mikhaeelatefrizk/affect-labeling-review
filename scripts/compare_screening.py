"""Compare two human screening logs against the same candidate CSV, offline.

The decision table counts comparable records at the requested stage. This
does not resolve differences, establish independence or recover past votes.
"""

import argparse
import csv
from collections import Counter, defaultdict
from datetime import date
import hashlib
import io
import json
import os
from pathlib import Path
import re
import sys
import unicodedata


# This file is portable without dependencies. Tests check these vocabularies
# against data/screening/screening_log.schema.json.
CITATION = {"record_id", "title", "source_database", "pmid", "doi", "year", "authors", "journal", "abstract"}
DECISIONS = {"decision", "decision_stage", "screener_id", "screening_date"}
OPTIONAL = {"exclusion_reason", "synthesis_subset", "notes"}
STAGES = ("title_abstract", "full_text", "combined")
SUBSETS = {"psychophysiology_meta_analysis", "neuroimaging_neurostim", "behavioral_self_report",
           "clinical_patient_populations", "prior_meta_analyses"}
REASONS = {"off_topic", "no_al_manipulation", "no_phys_neural_outcome", "review_without_primary_data",
           "non_english", "duplicate_sample", "insufficient_data_for_extraction", "wrong_population",
           "wrong_design", "other"}
DATABASES = {"pubmed", "psycinfo", "web_of_science", "scopus", "cochrane_central", "clinicaltrials_gov",
             "osf_registries", "psyarxiv", "biorxiv", "citation_tracking", "other"}
VOTES = ("include", "exclude")


class Invalid(Exception):
    """Public diagnostics only. Do not echo personal paths or free text."""


def check(condition, message):
    if not condition:
        raise Invalid(message)


def invisible(char):
    """Formatting controls, blank fillers and selectors with no glyph of their own."""
    return (unicodedata.category(char) in {"Cc", "Cf"}
            or char in "\u034f\u115f\u1160\u2800\u3164\uffa0"
            or "\u180b" <= char <= "\u180f" or "\ufe00" <= char <= "\ufe0f"
            or "\U000e0100" <= char <= "\U000e01ef")


def has_content(value):
    """Ignore standalone combining marks without stripping marks from real words."""
    return any(unicodedata.category(c)[0] in "LNPS" and not invisible(c) for c in value)


def human_reviewer_key(value):
    """Compare codes only. Never rewrite a log, or echo its reviewer identifiers."""
    # A direction mark copied with an Arabic code must not create a second
    # reviewer. Strip controls before composition, preserving word boundaries.
    visible = "".join(c for c in value if c.isspace() or not invisible(c))
    code = " ".join(unicodedata.normalize("NFKC", visible).casefold().split())
    if not has_content(code) or code in {"derived_pubmed_2026", "manuscript_extract_2026"}:
        return ""
    return code


def valid_doi(value):
    # Reject ambiguous identifiers rather than silently renaming a citation.
    return (bool(re.fullmatch(r"10\.[0-9]{4,9}/\S+", value))
            and has_content(value.partition("/")[2]) and not any(map(invisible, value)))


def reviewer_code(row, where):
    code = human_reviewer_key(row["screener_id"])
    check(code, where + "use a visible human reviewer code, not a template or reconstruction")
    check(row["decision_stage"] in STAGES, where + "invalid stage")
    check(row["decision"] in VOTES, where + "expected a final include or exclude decision")
    stamp = row["screening_date"]
    try:
        check(date.fromisoformat(stamp).isoformat() == stamp, where + "expected YYYY-MM-DD")
    except ValueError:
        raise Invalid(where + "invalid screening date") from None
    subset, reason = row.get("synthesis_subset"), row.get("exclusion_reason")
    if row["decision"] == "include":
        check(subset in SUBSETS and not reason, where + "include requires only a synthesis subset")
    else:
        check(reason in REASONS and not subset, where + "exclude requires only an exclusion reason")
        if reason == "other":
            check(has_content(row.get("notes", "")), where + "explain the other reason in notes")
    return code


def read_table(path, label):
    human = label != "corpus"
    required = {"record_id", "title"} | (DECISIONS if human else set())
    allowed = CITATION | (DECISIONS | OPTIONAL if human else set())
    check(path.is_file(), label + " must be a regular CSV file")
    raw = path.read_bytes()
    text = io.StringIO(raw.decode("utf-8-sig"), newline="")
    offset = 0
    while True:
        start = text.tell()
        if not text.readline().startswith("#"):
            text.seek(start)
            break
        offset += 1
    reader = csv.reader(text, strict=True)
    header = next(reader, [])
    check(required <= set(header) <= allowed and len(set(header)) == len(header),
          label + " has missing, repeated or unexpected columns")
    rows, pmids, codes = {}, set(), set()
    for values in reader:
        where = f"{label} line {offset + reader.line_num}: "
        check(len(values) == len(header), where + "incorrect field count")
        row = dict(zip(header, values))
        key = row["record_id"]
        check(re.fullmatch(r"[A-Za-z0-9_:-]+", key) and key not in rows, where + "invalid or repeated record_id")
        check(has_content(row["title"]), where + "missing title")
        if row.get("source_database"):
            check(row["source_database"] in DATABASES, where + "unknown source_database")
        if row.get("pmid"):
            check(re.fullmatch(r"[1-9][0-9]*", row["pmid"]) and row["pmid"] not in pmids,
                  where + "invalid or repeated PMID")
            pmids.add(row["pmid"])
        if row.get("doi"):
            check(valid_doi(row["doi"]), where + "invalid DOI")
            row["doi"] = row["doi"].lower()
        if row.get("year"):
            check(re.fullmatch(r"[0-9]{4}", row["year"]) and 1800 <= int(row["year"]) <= 2100,
                  where + "invalid publication year")
        if human:
            codes.add(reviewer_code(row, where))
            check(len(codes) == 1, where + "multiple reviewer codes in one log")
        rows[key] = row
    check(rows, label + " has no records")
    return rows, next(iter(codes), None), hashlib.sha256(raw).hexdigest()


def vote(row):
    """Keep only controlled vocabulary in the issue list."""
    if not row:
        return None
    return {field: row[field] for field in ("decision_stage", "decision", "synthesis_subset", "exclusion_reason")
            if row.get(field)}


def compare(corpus, log_a, log_b, stage):
    check(stage in STAGES, "unknown comparison stage")
    refs, _, hc = read_table(corpus, "corpus")
    a, code_a, ha = read_table(log_a, "A")
    b, code_b, hb = read_table(log_b, "B")
    check(code_a != code_b, "A and B require distinct reviewer codes")

    # Reuse of an identifier is not proof of duplicate publication. Never
    # merge distinct records. A PMID reassigned across files is ambiguous.
    owners = defaultdict(set)
    for table in (refs, a, b):
        for key, row in table.items():
            for field in ("pmid", "doi"):
                if row.get(field):
                    owners[field, row[field]].add(key)
    shared = defaultdict(set)
    for (field, _), keys in owners.items():
        if len(keys) > 1:
            shared[field].update(keys)

    matrix = {left: {right: 0 for right in VOTES} for left in VOTES}
    issues, tally = [], Counter()
    extras = (a.keys() | b.keys()) - refs.keys()
    for key in [*refs, *sorted(extras)]:
        left, right = a.get(key), b.get(key)
        flags = []
        if key not in refs:
            flags.append("outside_corpus")
        else:
            for name, row in (("a", left), ("b", right)):
                if not row:
                    flags.append("missing_" + name)
                elif row["decision_stage"] != stage:
                    flags.append("wrong_stage_" + name)
            for field in ("title", "year", "pmid", "doi", "authors", "journal", "abstract"):
                supplied = {r[field] for r in (refs[key], left, right) if r and r.get(field)}
                if len(supplied) > 1:
                    flags.append("conflicting_" + field)
            if key in shared["pmid"]:
                flags.append("reassigned_pmid")
        comparable = not flags
        if comparable:
            first, second = left["decision"], right["decision"]
            matrix[first][second] += 1
            if first != second:
                flags.append("different_decisions")
            elif first == "include":
                if left["synthesis_subset"] != right["synthesis_subset"]:
                    flags.append("different_subsets")
            elif left["exclusion_reason"] != right["exclusion_reason"]:
                flags.append("different_reasons")
            elif left["exclusion_reason"] == "other" and left["notes"] != right["notes"]:
                flags.append("different_other_notes")
        if key in shared["doi"]:
            flags.append("shared_doi")
        if flags:
            tally.update(flags)
            issues.append({"record_id": key, "comparable": comparable, "flags": flags,
                           "a": vote(left), "b": vote(right)})
    paired = sum(sum(row.values()) for row in matrix.values())
    return {
        "format": "screening-comparison-v1", "stage": stage,
        "sha256": {"corpus": hc, "a": ha, "b": hb},
        "coverage": {"candidates": len(refs), "rows_a": len(a), "rows_b": len(b), "comparable": paired,
                     "not_comparable": len(refs) - paired, "outside_corpus": len(extras)},
        "complete_coverage": paired == len(refs) and not extras,
        "decisions_a_by_b": matrix,
        "same_decision": sum(matrix[v][v] for v in VOTES),
        "flag_counts": dict(sorted(tally.items())), "review": issues,
        "scope": "Record-level counts only. Different codes cannot establish independent review. "
                 "A shared DOI is a warning. Flags can overlap. No decisions were resolved.",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--corpus", type=Path, required=True, help="Candidate CSV with record_id and title")
    parser.add_argument("--stage", choices=STAGES, required=True)
    parser.add_argument("a", type=Path, help="First reviewer CSV")
    parser.add_argument("b", type=Path, help="Second reviewer CSV")
    parser.add_argument("--output", type=Path, help="Save a private JSON report including flagged record IDs")
    args = parser.parse_args(argv)
    try:
        report = compare(args.corpus, args.a, args.b, args.stage)
        if args.output:
            raw = (json.dumps(report, indent=2) + "\n").encode()
            fd = os.open(args.output, os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0), 0o600)
            with os.fdopen(fd, "wb") as out:
                out.write(raw)
    except Invalid as exc:
        parser.error(str(exc))
    except FileExistsError:
        parser.error("output already exists. Choose a new file")
    except (OSError, UnicodeError, csv.Error):
        parser.error("check UTF-8 CSV formatting, readable inputs and a writable destination")
    coverage = report["coverage"]
    print(f"Stage {args.stage}. Comparable candidates {coverage['comparable']} of {coverage['candidates']}. "
          f"Outside the corpus: {coverage['outside_corpus']}.")
    if not coverage["comparable"]:
        print("No comparable decisions.")
    else:
        print("A by B        B include   B exclude")
        for vote_a, pair in report["decisions_a_by_b"].items():
            print(f"A {vote_a:7s} {pair['include']:12d}{pair['exclude']:12d}")
        print(f"Same decision: {report['same_decision']} of {coverage['comparable']}.")
    print(f"Records to review: {len(report['review'])}.")
    for flag, count in report["flag_counts"].items():
        print(f"  {flag}: {count}")
    print(report["scope"])
    return 0 if report["complete_coverage"] else 1


if __name__ == "__main__":
    sys.exit(main())
