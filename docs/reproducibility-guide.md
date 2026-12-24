# Checking the review

Use a fresh checkout and Python 3.11. On Windows, activate a Python 3.11 virtual environment before using the commands below. The same Python commands work on Linux and macOS. To use Conda, run `conda env create -f environment.yml` from the repository root and activate `affect-labeling-review`.

```sh
python -m pip install -r requirements.txt
python -m pip check
python -B -m unittest discover -s tests -v
python scripts/reproduce.py verify
```

## What verification establishes

After installation the checks work offline. The verifier copies only source files and inputs into a temporary directory. It rebuilds the reference tables, screening log, numerical estimates, sensitivity tables, PRISMA counts, figures and quality report. It reads the manuscript when counting bibliography mentions.

- Seventeen CSV, text and Markdown outputs must match the saved versions exactly. Editing or deleting a saved table causes verification to fail even if you stage the change in Git.
- The [study weights](../meta-analysis/README.md#how-much-weight-does-each-study-carry) must reproduce the primary and both group estimates. Tests recalculate the weights from the saved effect sizes and variances independently of the model code, including the share from studies without a bias assessment.
- The [post hoc sensitivity table](../meta-analysis/README.md#check-the-assumptions) repeats the primary model alongside 15 alternative fits. The tests check which comparisons enter each fit, the paired variances and the resulting estimates and intervals.
- The [Tabibnia omission check](../meta-analysis/README.md#check-the-influence-of-the-unresolved-extraction) pairs all 16 fits with their five-study refits. Its reference comparison must agree with the earlier whole-study omission for the pooled estimate and confidence interval.
- The [screening audit](../data/screening/match_audit.csv) preserves both sides of each link. A test exchanges two real DOIs in a temporary copy and checks that a rebuild refuses the resulting title conflict even when the number of matches would stay constant.
- Both sets of four PNG and four PDF files undergo format checks. The verifier checks PNG integrity and minimum dimensions and PDF framing. Image appearance and PDF contents still need visual review.
- The [contrast table](../meta-analysis/contrast_sources.csv) must reproduce the links between the model inputs, publications, reconstructed matches and risk-of-bias rows. The tests compare coverage with both the effect sizes and the study omissions. Primary reports still require independent checking.
- Tests cover the underlying calculations, invalid input, the snapshot join, missing or stale outputs and mocked network failures. Missing original screening decisions cannot be recovered by running this code.

## Commands

| Python command | Make equivalent | Effect |
| --- | --- | --- |
| `python -I -B meta-analysis/check_intervals.py` | No packages required | Recompute the [interval table](../meta-analysis/README.md#check-the-arithmetic-offline) from the saved inputs. |
| `python -I -B meta-analysis/check_intervals.py --influence` | No packages required | Also verify all 216 [whole-study comparisons](../meta-analysis/README.md#check-whole-study-influence). |
| `python scripts/reproduce.py verify` | `make verify` also runs the tests | Check a clean build without updating the checkout. |
| `python scripts/reproduce.py build` | `make all` | Replace generated outputs once all generators and format checks succeed. |
| `python scripts/reproduce.py sha` | `make sha` | Print full SHA-256 digests. A digest alone does not attest to authorship. |
| `python scripts/validate_screening_log.py` | `make validate` | Check the template and reconstructed log with the saved input tables. |
| `python scripts/build_derived_corpus.py` | `make refresh` | Query PubMed explicitly and write a separate candidate snapshot. |

`make derive` rebuilds the reference tables and labels from the saved snapshot. `make quality` also validates the result and writes the quality report. `make clean` retains all saved files. Temporary build directories are removed automatically.

## A new search is a separate research step

For an optional live search, set `NCBI_EMAIL` to a contact address. An optional `NCBI_API_KEY` can be supplied through the environment. Never commit either value. Complete results go to `work/derived_corpus.csv`. A capped sample goes to `work/derived_corpus.sample.csv`. Incomplete batches fail before publication.

The archived PubMed retrieval reports 3,901 hits and stores 3,892 rows. No search is run by the offline commands. A new result needs its own provenance, review and explicit adoption before it could replace this snapshot.

See [troubleshooting](troubleshooting.md) and [data quality](../data/QUALITY_REPORT.md).
