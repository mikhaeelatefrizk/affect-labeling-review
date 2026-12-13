"""Exercise the optional PubMed refresh entirely offline."""

from contextlib import redirect_stderr, redirect_stdout
import csv
from io import StringIO
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import requests

from scripts import build_derived_corpus as corpus


def response(body, status=200):
    result = requests.Response()
    result.status_code = status
    result._content = body if isinstance(body, bytes) else json.dumps(body).encode()
    return result


def search(ids, count=None):
    return response({"esearchresult": {
        "count": str(len(ids) if count is None else count),
        "webenv": "history", "querykey": "1", "idlist": ids,
    }})


def fetch(*ids):
    articles = "".join(f"""
        <PubmedArticle><MedlineCitation><PMID>{pmid}</PMID><Article>
        <Journal><JournalIssue><PubDate><MedlineDate>Spring 2024</MedlineDate>
        </PubDate></JournalIssue><Title>Journal</Title></Journal>
        <ArticleTitle>Test <i>paper</i> {pmid}</ArticleTitle>
        <Abstract><AbstractText Label="Method">Read &amp; check.</AbstractText></Abstract>
        <AuthorList><Author><CollectiveName>Team</CollectiveName></Author></AuthorList>
        </Article></MedlineCitation><PubmedData><ArticleIdList>
        <ArticleId IdType="doi">10.1234/test.{pmid}</ArticleId></ArticleIdList>
        </PubmedData></PubmedArticle>""" for pmid in ids)
    return response(f"<PubmedArticleSet>{articles}</PubmedArticleSet>".encode())


class RefreshTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name).resolve()
        self.snapshot = root / "data/screening/derived_corpus.csv"
        self.snapshot.parent.mkdir(parents=True)
        self.snapshot.write_bytes(b"snapshot")
        self.target = root / "work/derived_corpus.csv"
        self.target.parent.mkdir()
        self.target.write_bytes(b"previous")
        self.sample = self.target.with_name("derived_corpus.sample.csv")
        self.start_patch(patch.object(corpus, "REPO_ROOT", root))
        self.start_patch(patch.dict("os.environ", NCBI_EMAIL="contact@example.invalid",
                                    NCBI_API_KEY="fake-api-key"))
        # Block all unmocked requests even if the transport is refactored.
        self.start_patch(patch("requests.sessions.Session.request", side_effect=AssertionError("network")))
        self.post = self.start_patch(patch.object(corpus.requests, "post"))
        self.sleep = self.start_patch(patch.object(corpus.time, "sleep"))

    def start_patch(self, patcher):
        result = patcher.start()
        self.addCleanup(patcher.stop)
        return result

    def invoke(self, replies, *args, code=0):
        self.post.reset_mock()
        self.post.side_effect = replies
        log = StringIO()
        with redirect_stdout(log), redirect_stderr(log):
            try:
                status = corpus.main(["build_derived_corpus.py", *args])
            except SystemExit as exc:
                status = exc.code
        self.assertEqual(status, code, log.getvalue())
        self.assertEqual(self.snapshot.read_bytes(), b"snapshot")
        if code:
            self.assertEqual(self.target.read_bytes(), b"previous")
            self.assertEqual(list(self.target.parent.iterdir()), [self.target])
        self.assertNotIn("contact@example.invalid", log.getvalue())
        self.assertNotIn("fake-api-key", log.getvalue())
        return log.getvalue()

    def test_complete_paginated_refresh_with_provenance(self):
        self.invoke([search(["1", "2", "3"]), fetch("1", "2"), fetch("3")], "--batch", "2")
        raw = self.target.read_text(encoding="utf-8")
        self.assertIn("PubMed reported 3 matching records; fetched 3.", raw)
        self.assertIn(corpus.PUBMED_QUERY, raw)
        self.assertNotIn("fake-api-key", raw)
        self.assertNotIn("contact@example.invalid", raw)
        rows = list(csv.DictReader(line for line in raw.splitlines() if not line.startswith("#")))
        self.assertEqual([r["record_id"] for r in rows], ["pub-1", "pub-2", "pub-3"])
        self.assertEqual(rows[0]["title"], "Test paper 1")
        self.assertEqual(rows[0]["abstract"], "Method: Read & check.")
        self.assertEqual(rows[0]["year"], "2024")
        self.assertEqual(rows[0]["authors"], "Team")
        self.assertEqual(rows[0]["doi"], "10.1234/test.1")
        calls = self.post.call_args_list
        self.assertEqual([call.kwargs["data"]["retmax"] for call in calls[1:]], [2, 1])
        self.assertEqual([call.kwargs["data"]["retstart"] for call in calls[1:]], [0, 2])
        for call in calls:
            self.assertFalse(call.kwargs["allow_redirects"])
            self.assertNotIn("?", call.args[0])
            self.assertEqual(call.kwargs["data"]["api_key"], "fake-api-key")
            self.assertEqual(call.kwargs["data"]["email"], "contact@example.invalid")

    def test_book_entry_is_retained(self):
        book = response(b"""<PubmedArticleSet><PubmedBookArticle><BookDocument>
            <PMID>22</PMID><Book><BookTitle>Book</BookTitle></Book>
            <ArticleTitle>Chapter</ArticleTitle></BookDocument>
            </PubmedBookArticle></PubmedArticleSet>""")
        self.invoke([search(["22"]), book])
        self.assertIn("pub-22,22,,Chapter,", self.target.read_text(encoding="utf-8"))

    def test_capped_sample_cannot_replace_full_refresh(self):
        self.invoke([search(["1"], 30), fetch("1")], "--max", "1")
        self.assertEqual(self.target.read_bytes(), b"previous")
        self.assertIn("pub-1,1,", self.sample.read_text(encoding="utf-8"))

    def test_incomplete_duplicate_malformed_or_wrong_ids_keep_previous_refresh(self):
        batches = [
            [search([])], [search(["1", "1"])], [search(["1"], 2)],
            [response(b"invalid")], [response({"esearchresult": {"error": "fake-api-key"}})],
            [search(["1"]), response(b"<broken")],
            [search(["1"]), response(b"<PubmedArticleSet><ERROR/></PubmedArticleSet>")],
            [search(["1"]), fetch()], [search(["1"]), fetch("2")],
            [search(["1"]), fetch("1", "2")],
            [search(["1", "2"]), fetch("1"), fetch("1")],
            [search(["1", "2"]), fetch("1"), fetch()],
            [search(["1"]), fetch("")],
            [search(["1"]), response(b"""<PubmedArticleSet><PubmedArticle><MedlineCitation>
                <PMID>1</PMID><Article/></MedlineCitation></PubmedArticle></PubmedArticleSet>""")],
        ]
        for i, replies in enumerate(batches):
            with self.subTest(i=i):
                self.invoke(replies, "--batch", "1", code=2)

    def test_retries_are_bounded_and_do_not_print_credentials(self):
        leak = requests.Timeout("contact@example.invalid&api_key=fake-api-key")
        self.invoke([leak, leak, leak], "--retries", "2", code=2)
        self.assertEqual(self.post.call_count, 3)
        self.invoke([search(["1"]), leak], "--retries", "0", code=2)
        self.assertEqual(self.post.call_count, 2)
        for status in (301, 401, 403):
            self.invoke([response(b"fake-api-key", status)], code=2)
            self.assertEqual(self.post.call_count, 1)
        limited = response(b"contact@example.invalid", 429)
        limited.headers["Retry-After"] = "4"
        self.invoke([limited, search(["1"]), response(b"unavailable", 503), fetch("1")])
        self.sleep.assert_any_call(4)
        self.assertEqual(self.post.call_count, 4)

    def test_bad_limits_and_missing_email_never_start_network(self):
        for option, value in (("--max", "0"), ("--max", "10001"), ("--batch", "-1"),
                              ("--batch", "10001"), ("--retries", "-1"), ("--retries", "6")):
            with self.subTest(option=option, value=value):
                self.invoke([], option, value, code=2)
                self.post.assert_not_called()
        with patch.dict("os.environ", NCBI_EMAIL="  "):
            self.invoke([], code=2)
            self.post.assert_not_called()

    def test_replace_error_does_not_truncate_or_leave_partial_file(self):
        with patch.object(Path, "replace", side_effect=PermissionError("fake-api-key")):
            self.invoke([search(["1"]), fetch("1")], code=2)


if __name__ == "__main__":
    unittest.main()
