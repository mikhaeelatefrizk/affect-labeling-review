"""Reconstruct positive-unlabelled screening labels from the local PubMed snapshot.

Run: python scripts/build_derived_screening_log.py

A case-insensitive DOI match takes priority unless the title tokens point
exactly to a different included paper. When a DOI is missing from
either record, a unique title-token Jaccard match >= 0.85 is also accepted.
PMIDs identify corpus records; included_papers.csv does not supply PMIDs.
An unmatched record is unknown. The original exclusions cannot be inferred.
"""

from __future__ import annotations

import csv
import re
import sys
from datetime import datetime
from itertools import chain
from pathlib import Path
from tempfile import NamedTemporaryFile

if __package__:
    from .extract_included_list import INCLUDED
else:  # Direct execution from the command line
    from extract_included_list import INCLUDED

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data" / "screening"
CORPUS_CSV = DATA_DIR / "derived_corpus.csv"
INCLUDED_CSV = DATA_DIR / "included_papers.csv"
OUT_CSV = DATA_DIR / "derived_screening_log.csv"

CORPUS_FIELDS = (
    "record_id", "source_database", "pmid", "doi", "title", "abstract",
    "year", "authors", "journal",
)
INCLUDED_FIELDS = (
    "record_id", "bibtex_key", "subset", "title", "authors", "year", "journal",
    "doi", "source_in_repo",
)
LOG_FIELDS = CORPUS_FIELDS + (
    "decision", "decision_stage", "exclusion_reason", "synthesis_subset",
    "screener_id", "screening_date", "notes",
)
Row = dict[str, str]


def read_table(
    path: Path, required: tuple[str, ...], optional: tuple[str, ...] = ()
) -> tuple[list[tuple[int, Row]], list[str]]:
    """Read a nonempty CSV, preserving physical line numbers and leading comments."""
    comments = []
    rows = []
    seen = {key: set() for key in ("record_id", "pmid", "bibtex_key")}
    with path.open(encoding="utf-8-sig", newline="") as fh:
        first = fh.readline()
        while first.startswith("#"):
            comments.append(first.rstrip("\r\n"))
            first = fh.readline()
        reader = csv.reader(chain([first], fh), strict=True)
        try:
            header = next(reader)
            if len(set(header)) != len(header):
                raise ValueError(f"{path}: duplicate CSV column names")
            missing = set(required) - set(header)
            unknown = set(header) - set(required + optional)
            if missing or unknown:
                raise ValueError(
                    f"{path}: invalid header, missing {sorted(missing)}, unexpected {sorted(unknown)}"
                )
            for values in reader:
                line = len(comments) + reader.line_num
                if len(values) != len(header):
                    raise ValueError(
                        f"{path}:{line}: expected {len(header)} fields, got {len(values)}"
                    )
                row = dict(zip(header, values))
                for name, ids in seen.items():
                    value = row.get(name, "")
                    if not value:
                        continue
                    if value != value.strip():
                        raise ValueError(f"{path}:{line}: whitespace around {name}")
                    if value in ids:
                        raise ValueError(f"{path}:{line}: duplicate {name} {value!r}")
                    ids.add(value)
                rows.append((line, row))
        except csv.Error as exc:
            raise ValueError(f"{path}:{len(comments) + reader.line_num}: {exc}") from exc
    if not rows:
        raise ValueError(f"{path}: no data rows")
    return rows, comments


def title_tokens(title: str) -> set[str]:
    """Match the tokenization of the published snapshot."""
    stop = {
        "the", "and", "for", "with", "from", "are", "was", "were", "been",
        "being", "this", "that", "these", "those", "its", "into", "during",
        "between", "within",
    }
    return set(re.findall(r"[a-z]{3,}", title.lower())) - stop


def jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def check_reference(row: Row, path: Path, line: int) -> None:
    if not row["title"].strip():
        raise ValueError(f"{path}:{line}: empty title")
    if row["doi"] and not re.fullmatch(r"10\.[0-9]{4,9}/\S+", row["doi"]):
        raise ValueError(f"{path}:{line}: invalid DOI {row['doi']!r}")
    if row["year"] and not (
        re.fullmatch(r"[0-9]{4}", row["year"]) and 1800 <= int(row["year"]) <= 2100
    ):
        raise ValueError(f"{path}:{line}: invalid year {row['year']!r}")


def read_included(path: Path) -> list[Row]:
    records, _ = read_table(path, INCLUDED_FIELDS)
    expected = {key: subset for key, subset, _ in INCLUDED}
    dois = set()
    for line, row in records:
        check_reference(row, path, line)
        key = row["bibtex_key"]
        if not key or row["record_id"] != f"canonical-{key}":
            raise ValueError(f"{path}:{line}: invalid record_id or bibtex_key")
        if expected.pop(key, None) != row["subset"]:
            raise ValueError(f"{path}:{line}: unknown key or wrong subset for {key!r}")
        doi = row["doi"].lower()
        if doi and doi in dois:
            raise ValueError(f"{path}:{line}: duplicate included DOI {doi!r}")
        dois.add(doi)
    if expected:
        raise ValueError(f"{path}: missing included papers {sorted(expected)}")
    return [row for _, row in records]


def snapshot_date(comments: list[str]) -> str:
    """Use a stable date even when the join is rebuilt on a different day."""
    for comment in comments:
        if comment.startswith("# Generated by scripts/build_derived_corpus.py "):
            timestamp = comment.rsplit(" on ", 1)[-1]
            return datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S UTC.").date().isoformat()
    raise ValueError("Missing dated build_derived_corpus.py provenance in PubMed snapshot")


def derive(corpus: Path, included: Path) -> tuple[list[Row], list[str]]:
    """Build one label per PMID without network access or writes."""
    rows, preamble, _ = derive_with_matches(corpus, included)
    return rows, preamble


def derive_with_matches(
    corpus: Path, included: Path
) -> tuple[list[Row], list[str], dict[str, tuple[str, str]]]:
    """Also return PMID and strategy by bibliography key without parsing prose."""
    papers = read_included(included)
    by_doi = {paper["doi"].lower(): paper for paper in papers if paper["doi"]}
    titles = [(title_tokens(paper["title"]), paper) for paper in papers]
    records, comments = read_table(corpus, CORPUS_FIELDS)
    date = snapshot_date(comments)
    for comment in comments:
        fetched = re.search(r"fetched ([0-9]+)\.", comment)
        if fetched and int(fetched.group(1)) != len(records):
            raise ValueError(f"{corpus}: fetched count differs from the number of rows")
    output = []
    matched = {}
    doi_count = 0
    for line, row in records:
        check_reference(row, corpus, line)
        if row["source_database"] != "pubmed" or not re.fullmatch(r"[1-9][0-9]*", row["pmid"]):
            raise ValueError(f"{corpus}:{line}: expected a PubMed record with a valid PMID")
        if row["record_id"] != f"pub-{row['pmid']}":
            raise ValueError(f"{corpus}:{line}: record_id does not match PMID")

        doi = row["doi"].lower()
        match = by_doi.get(doi)
        if match:
            # A swapped pair of DOIs preserves counts and uniqueness. If the
            # title identifies another included paper, refuse to guess which
            # field is wrong. Ordinary wording differences remain auditable.
            tokens = title_tokens(row["title"])
            if tokens and tokens != title_tokens(match["title"]):
                conflicts = [p["bibtex_key"] for title, p in titles if title == tokens]
                if conflicts:
                    raise ValueError(
                        f"{corpus}:{line}: DOI and title point to different papers "
                        f"for PMID {row['pmid']}: {match['bibtex_key']} vs {conflicts}"
                    )
            strategy = "doi_exact"
            doi_count += 1
        else:
            # A similar title cannot override conflicting, nonempty DOIs.
            tokens = title_tokens(row["title"])
            candidates = [
                (score, paper)
                for title, paper in titles
                if not (doi and paper["doi"]) and (score := jaccard(tokens, title)) >= 0.85
            ]
            if len(candidates) > 1:
                raise ValueError(f"{corpus}:{line}: ambiguous title match for {row['record_id']}")
            if candidates:
                score, match = candidates[0]
                strategy = f"title_jaccard_{score:.2f}"

        if match:
            key = match["bibtex_key"]
            # A DOI can occur on distinct PMIDs. Never count one paper twice.
            if key in matched:
                raise ValueError(f"{corpus}:{line}: multiple PubMed records match {key!r}")
            matched[key] = (row["pmid"], strategy)
            notes = f"Derived: matched canonical include via {strategy} (bibtex_key={key})"
        else:
            notes = ("No match in canonical-identifiable include list. "
                     "May be a true exclude or an unidentified canonical include.")
        output.append({
            **row,
            "decision": "include" if match else "unknown",
            "decision_stage": "combined",
            "exclusion_reason": "",
            "synthesis_subset": match["subset"] if match else "",
            "screener_id": "derived_pubmed_2026",
            "screening_date": date,
            "notes": notes,
        })

    preamble = [
        "# Generated by scripts/build_derived_screening_log.py v1.1.0 (offline join).",
        f"# Corpus: {len(output)} records (from data/screening/derived_corpus.csv).",
        f"# Canonical-identifiable includes: {len(papers)} (from data/screening/included_papers.csv).",
        f"# Match results: {doi_count} by DOI, {len(matched) - doi_count} by title-fuzzy, "
        f"{len(output) - len(matched)} unknown.",
        f"# Distinct canonical-includes matched: {len(matched)}/{len(papers)}.",
        "# Labeling is positive-unlabeled (PU). Unknown records have no exclusion decision.",
        "# screening_date is the UTC corpus snapshot date, not a human screening date.",
        *(f"# (corpus provenance) {line.lstrip('# ')}" for line in comments),
    ]
    return output, preamble, matched


def write_log(path: Path, rows: list[Row], preamble: list[str]) -> None:
    """Replace the output only after the complete CSV has been written."""
    tmp = NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="", dir=path.parent, delete=False
    )
    staging = Path(tmp.name)
    try:
        with tmp:
            tmp.write("\n".join(preamble) + "\n")
            writer = csv.DictWriter(tmp, fieldnames=LOG_FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        staging.replace(path)
    finally:
        staging.unlink(missing_ok=True)


def main() -> int:
    try:
        rows, preamble = derive(CORPUS_CSV, INCLUDED_CSV)
        write_log(OUT_CSV, rows, preamble)
    except (ValueError, OSError, csv.Error) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    print(f"[OK] Wrote {OUT_CSV}")
    for line in preamble[1:5]:
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
