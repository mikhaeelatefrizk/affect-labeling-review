# Troubleshooting the review

## Dependencies

Run `python --version` and `python -m pip check`. Use Python 3.11 and a fresh environment, then follow the [reproduction guide](reproducibility-guide.md). On Windows the Python commands work without Make. To avoid font-cache permissions problems, set `MPLCONFIGDIR` to a writable directory for direct figure generation.

## A generated file differs

Run `python scripts/reproduce.py verify` before rebuilding anything. Check the listed files, local changes, line endings and dependency versions. The verifier compares text bytes, including line endings. Inspect changes to the underlying data before accepting any regenerated values. Use `python scripts/reproduce.py build` only for an intentional update. Inspect rendered figures after changing data, fonts or plotting code.

## A screening row fails validation

The reconstruction must match the saved snapshot and curated identifiers. For a human log,
replace the example row and reviewer code. Check each [required field](../scripts/README.md#check-a-new-screening-pass)
and use a separate filename. If the validator reports “Coverage not checked”, add
`--corpus candidates.csv` with the file you screened. Check missing or repeated IDs,
changed titles and conflicting PMIDs or DOIs against that file. Preserve your decisions
even when the number of inclusions differs from the historical report.

## Optional PubMed retrieval fails

Offline verification does not need credentials. For live retrieval, provide `NCBI_EMAIL` through your environment and check connectivity. Failed, empty or incomplete responses do not replace the previous refresh. A capped sample uses a separate filename. Never share API keys, contact details or raw request URLs in logs.

## Reporting a problem

Open a [reproducibility issue](https://github.com/mikhaeelatefrizk/affect-labeling-review/issues) with the Git commit, operating system, interpreter version, command and a redacted error message.
