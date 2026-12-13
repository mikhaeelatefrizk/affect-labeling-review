"""Refresh PubMed candidates using the query in the unregistered protocol.

This optional network step cannot reconstruct the original five-database
screening process. It leaves the checked-in snapshot untouched. Complete
refreshes go to work/derived_corpus.csv and capped samples to
work/derived_corpus.sample.csv. Both require all requested PMIDs.

Usage:
    python scripts/build_derived_corpus.py [--max N] [--batch N] [--retries N]

Environment:
    NCBI_EMAIL          Required. Contact e-mail sent with every E-utilities
                        request, as NCBI's usage policy asks. The script
                        refuses to start if it is unset or empty.
    NCBI_API_KEY        Optional. Higher rate limits with a key (10 req/s
                        vs. 3 req/s). Get one free at
                        https://www.ncbi.nlm.nih.gov/account/.
"""

from __future__ import annotations

import argparse
import csv
import os
import re
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

import requests

REPO_ROOT = Path(__file__).resolve().parent.parent
FIELDS = ("record_id", "pmid", "doi", "title", "abstract", "year", "authors",
          "journal", "source_database")

# Query from prereg/PROSPERO_preregistration.md §7. No year restriction.
PUBMED_QUERY = (
    '("affect labeling" OR "affect labelling" OR "putting feelings into words" '
    'OR "emotion naming" OR "emotion labeling" OR "emotion labelling" '
    'OR "verbalizing emotion" OR "verbal labeling") '
    'AND '
    '("emotion regulation" OR "amygdala" OR "ventrolateral prefrontal" '
    'OR "skin conductance" OR "heart rate" OR "heart rate variability" '
    'OR "respiratory sinus arrhythmia" OR "late positive potential" '
    'OR "exposure therapy" OR "anxiety")'
)

ESEARCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
EFETCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"

TOOL_NAME = "affect-labeling-review"
TOOL_VERSION = "1.1.0"


class RefreshError(Exception):
    """A message safe to display without URLs, credentials or response bodies."""


def request(url: str, params: dict, retries: int) -> requests.Response:
    """Keep credentials in the form body. Retry only transient failures."""
    for attempt in range(retries + 1):
        wait = 2 ** attempt
        try:
            response = requests.post(url, data=params, timeout=(10, 120), allow_redirects=False)
        except (requests.Timeout, requests.ConnectionError):
            reason = "connection failed or timed out"
        except requests.RequestException:
            raise RefreshError("request failed") from None
        else:
            if response.status_code == 200:
                return response
            reason = f"HTTP {response.status_code}"
            if response.status_code not in (408, 429, 500, 502, 503, 504):
                raise RefreshError(reason)
            after = response.headers.get("Retry-After", "")
            if after:
                if not re.fullmatch(r"[0-9]{1,3}", after) or int(after) > 60:
                    raise RefreshError(f"{reason}, retry later")
                wait = max(wait, int(after))
        if attempt == retries:
            raise RefreshError(f"{reason} after {attempt + 1} attempt(s)")
        print(f"Retrying in {wait}s ({reason}).", file=sys.stderr)
        time.sleep(wait)


def esearch(params: dict, limit: int, retries: int) -> tuple[int, str, str, list[str]]:
    response = request(ESEARCH_URL, dict(params, term=PUBMED_QUERY, retmax=limit,
                                        usehistory="y", retmode="json"), retries)
    try:
        data = response.json()["esearchresult"]
        if data.get("error") or data.get("errorlist"):
            raise RefreshError("PubMed reported a search error")
        count = str(data["count"])
        if not count.isascii() or not count.isdecimal() or int(count) == 0:
            raise RefreshError("empty or invalid search count")
        total = int(count)
        history, key, ids = data["webenv"], data["querykey"], data["idlist"]
        if not all(isinstance(x, str) and x.strip() for x in (history, key)):
            raise RefreshError("missing PubMed history identifiers")
        if (not isinstance(ids, list) or len(ids) != min(total, limit)
                or not all(isinstance(x, str) and re.fullmatch(r"[1-9][0-9]*", x) for x in ids)
                or len(set(ids)) != len(ids)):
            raise RefreshError("search returned incomplete, duplicate or invalid PMIDs")
    except (KeyError, TypeError, ValueError, AttributeError):
        raise RefreshError("invalid search response") from None
    return total, history, key, ids


def parse_articles(xml_bytes: bytes) -> list[dict[str, str]]:
    try:
        root = ET.fromstring(xml_bytes)
    except (ET.ParseError, LookupError, ValueError):
        raise RefreshError("invalid XML response") from None
    if root.tag != "PubmedArticleSet" or root.find(".//ERROR") is not None:
        raise RefreshError("unexpected PubMed response")
    rows = []
    for record in root:
        if record.tag == "PubmedArticle":
            citation = record.find("MedlineCitation")
            article = record.find("MedlineCitation/Article")
            id_path = "PubmedData/ArticleIdList/ArticleId"
        elif record.tag == "PubmedBookArticle":
            citation = article = record.find("BookDocument")
            id_path = "PubmedBookData/ArticleIdList/ArticleId"
        else:
            raise RefreshError("unsupported PubMed record type")
        if citation is None or article is None:
            raise RefreshError("incomplete PubMed record")
        pmid = citation.findtext("PMID", "").strip()
        title_el = article.find("ArticleTitle")
        if title_el is None:
            title_el = article.find("Book/BookTitle")
        title = "".join(title_el.itertext()).strip() if title_el is not None else ""
        if not re.fullmatch(r"[1-9][0-9]*", pmid) or not title:
            raise RefreshError("missing or invalid PMID or title")

        # Abstract — concatenate all AbstractText elements (label + text)
        abstract_parts = []
        for abs_el in article.findall("Abstract/AbstractText"):
            label = abs_el.get("Label")
            text = "".join(abs_el.itertext()).strip()
            if label:
                abstract_parts.append(f"{label}: {text}")
            else:
                abstract_parts.append(text)
        abstract = " ".join(abstract_parts)

        # Authors
        author_list = []
        for au in article.findall("AuthorList/Author"):
            last = au.findtext("LastName") or au.findtext("CollectiveName") or ""
            initials = au.findtext("Initials") or ""
            if last:
                author_list.append(f"{last}{(' ' + initials) if initials else ''}")
        authors = "; ".join(author_list)

        # Journal
        journal = article.findtext("Journal/Title") or article.findtext("Book/BookTitle") or ""

        # Year (prefer ArticleDate, fall back to PubDate)
        year = ""
        for path in (".//ArticleDate/Year", ".//PubDate/Year"):
            y = article.findtext(path)
            if y:
                year = y
                break
        if not year:
            medline_date = article.findtext(".//PubDate/MedlineDate") or ""
            if medline_date:
                # e.g. "2007 Jan-Feb"
                match = re.search(r"\b[0-9]{4}\b", medline_date)
                year = match.group() if match else ""
        if year and not (re.fullmatch(r"[0-9]{4}", year) and 1800 <= int(year) <= 2100):
            raise RefreshError("invalid publication year")

        # DOI
        doi = ""
        for ai in record.findall(id_path) + article.findall("ArticleIdList/ArticleId"):
            if ai.get("IdType") == "doi" and ai.text:
                doi = ai.text.strip()
                break
        if doi and not re.fullmatch(r"10\.[0-9]{4,9}/\S+", doi):
            raise RefreshError("invalid DOI")

        rows.append({
            "record_id": f"pub-{pmid}",
            "pmid": pmid,
            "doi": doi,
            "title": title,
            "abstract": abstract,
            "year": year,
            "authors": authors,
            "journal": journal,
            "source_database": "pubmed",
        })
    return rows


def write_refresh(rows: list[dict[str, str]], total: int) -> Path:
    """Atomically replace only the relevant working copy after validation."""
    folder = REPO_ROOT / "work"
    if folder.resolve() != folder:
        raise RefreshError("work directory must not redirect to another directory")
    filename = "derived_corpus.csv" if len(rows) == total else "derived_corpus.sample.csv"
    target = folder / filename
    folder.mkdir(exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    with tempfile.NamedTemporaryFile(
        dir=folder, mode="w", encoding="utf-8", newline="", delete=False
    ) as output:
        temp = Path(output.name)
        try:
            output.write(f"# Generated by scripts/build_derived_corpus.py v{TOOL_VERSION} on {timestamp}.\n")
            output.write(f"# PubMed reported {total} matching records; fetched {len(rows)}.\n")
            output.write("# PubMed-only refresh. The original PRISMA flow covered five databases.\n")
            output.write(f"# Query: {PUBMED_QUERY}\n")
            writer = csv.DictWriter(output, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
            output.flush()
            os.fsync(output.fileno())
            output.close()  # Windows requires the handle to close before replacement.
            temp.replace(target)
        finally:
            output.close()
            temp.unlink(missing_ok=True)
    return target


def refresh(args: argparse.Namespace, email: str) -> int:
    params = dict(db="pubmed", tool=TOOL_NAME, email=email)
    if args.api_key:
        params["api_key"] = args.api_key
    total, history, key, ids = esearch(params, args.max, args.retries)
    print(f"PubMed reported {total} matching records. Requesting {len(ids)}.")
    rows = []
    seen = set()
    for start in range(0, len(ids), args.batch):
        # Space out requests, including the first fetch following the search.
        time.sleep(0.12 if args.api_key else 0.34)
        size = min(args.batch, len(ids) - start)
        response = request(EFETCH_URL, dict(params, WebEnv=history, query_key=key,
                                             retstart=start, retmax=size, retmode="xml",
                                             rettype="abstract"), args.retries)
        batch = parse_articles(response.content)
        pmids = {row["pmid"] for row in batch}
        if len(batch) != size or len(pmids) != size or seen.intersection(pmids):
            raise RefreshError(f"short, oversized or duplicate batch at offset {start}")
        seen.update(pmids)
        rows.extend(batch)
        print(f"Fetched {len(rows)}/{len(ids)}.", flush=True)
    if not rows or seen != set(ids):
        raise RefreshError("retrieved PMIDs do not match search results")
    path = write_refresh(rows, total)
    print(f"[OK] Wrote {path.relative_to(REPO_ROOT)} ({len(rows)} of {total} records).")
    return 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Refresh PubMed candidates in work/.", allow_abbrev=False)
    parser.add_argument("--max", type=int, default=10000,
                        help="Record cap (1-10000). Capped samples go to derived_corpus.sample.csv.")
    parser.add_argument("--batch", type=int, default=200, help="EFetch batch size (1-10000).")
    parser.add_argument("--retries", type=int, default=2, help="Transient retries per request (0-5).")
    parser.add_argument("--api-key", default=os.environ.get("NCBI_API_KEY"),
                        help="Prefer NCBI_API_KEY to keep keys out of shell history.")
    args = parser.parse_args(argv[1:])
    if not (1 <= args.max <= 10000 and 1 <= args.batch <= 10000 and 0 <= args.retries <= 5):
        parser.error("--max and --batch must be 1-10000 and --retries must be 0-5")
    email = os.environ.get("NCBI_EMAIL", "").strip()
    if not email:
        parser.error("set NCBI_EMAIL to the contact address to send with each request")
    try:
        return refresh(args, email)
    except RefreshError as exc:
        print(f"FAIL: {exc}. No refresh saved.", file=sys.stderr)
    except OSError:
        print("FAIL: could not write the refresh in work/.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
