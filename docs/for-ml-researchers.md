# For ML researchers — building SLR screening models on this corpus

This guide is for someone who wants to *train and evaluate* an AI-assisted screening model using the open dataset. It assumes familiarity with binary classification and standard NLP transformer pipelines (BERT/SciBERT/PubMedBERT-class models).

The README has a brief orientation section; this document is the deep dive.

---

## What you have access to

| File | Rows | Use |
|---|---:|---|
| [`data/screening/derived_corpus.csv`](../data/screening/derived_corpus.csv) | 3,892 | Candidate corpus: title + abstract + DOI + year + journal for every record retrieved from PubMed using the written Boolean query. |
| [`data/screening/included_papers.csv`](../data/screening/included_papers.csv) | 22 | Canonical-identifiable inclusions, with `subset` tagging (psychophys / neuro / behav / clinical / prior-MA). |
| [`data/screening/derived_screening_log.csv`](../data/screening/derived_screening_log.csv) | 3,892 | The corpus joined against the included list, with `decision` ∈ {`include`, `unknown`}. **This is the file you train on.** |
| [`data/screening/screening_log.schema.json`](../data/screening/screening_log.schema.json) | — | JSON Schema 2020-12 for the screening log. |
| [`prereg/PROSPERO_preregistration.md`](../prereg/PROSPERO_preregistration.md) | — | The eligibility criteria — the natural-language definition of "include" that your model is trying to learn. |
| [`data/exclusion_reason_codebook.md`](../data/exclusion_reason_codebook.md) | — | The 6 full-text exclusion reasons + 4 broader title/abstract reasons used in the original review. Suitable as a multi-class extension target. |
| [Match audit](../data/screening/match_audit.csv) | 22 | Review the original fields and [flags](../data/screening/README.md#check-a-link) before using a match for evaluation. Keep linkage fields out of model features. |
| [Quality report](../data/QUALITY_REPORT.md) | — | Historical counts, snapshot coverage, flagged matches, year and journal distributions and class balance. |

---

## What can be measured

The 3,892 saved records contain **14 identified matches** (13 DOI and one title match) and **3,878 unlabelled rows**. This is positive-unlabelled data. The fraction of eligible papers among the unlabelled rows is unknown. The historical PRISMA total and this later PubMed retrieval have different scopes and units.

## Suggested evaluation protocol

1. Keep the source snapshot and the exact search window with your experiment. Split by paper or study before fitting any text representation. Group duplicate identifiers and related reports to prevent leakage.
2. Use title and abstract as candidate features. Remove matching notes, keys, decisions, subset labels and identifiers from model inputs. A model can otherwise reproduce the matching rule without learning eligibility.
3. Start with a simple keyword ranking. Compare it to a TF-IDF or positive-unlabelled ranking using the same held-out papers. If any identified positives were used for training, exclude them from evaluation.
4. Report how many held-out known matches appear in the first *k* results and the denominator. With 14 matches in total, each record matters. The retrieved fraction of known matches alone cannot establish review-wide recall or precision.
5. For an independent evaluation, sample across ranks, record sampling probabilities, obtain blinded eligibility decisions and adjudicate disagreements. Account for the sampling design when estimating performance. Keep newly collected decisions separate from the reconstruction.

## Augmenting beyond what's published

A new search, a second reviewer and additional source-backed links can expand coverage. Record provenance and preserve uncertain matches as unresolved. See [extending the corpus](extending-the-corpus.md) and the [quality report](../data/QUALITY_REPORT.md).

## Citation

If your thesis / paper uses this dataset, please cite:

> Wahba, M. A. R. (2026). *Putting feelings into words: A systematic review and meta-analysis of affect labelling* (v1.0.0). Zenodo. https://doi.org/10.5281/zenodo.20109595

`CITATION.cff` is machine-readable for Zotero / Mendeley / EndNote.

## License recap

Data files are CC-BY-4.0. You can use them in any project (research, teaching, ML training, commercial), with attribution.

---

## Open questions / extensions where contributions are most welcome

- **Independent screening.** A single new reviewer can supply labels for records they assess. Measuring human agreement needs two independent decision logs for the same records. See the [screening guide](extending-the-corpus.md) before treating any labels as a reference set.
- **A CLEF-eHealth-style benchmark wrapping.** Wrapping this dataset in the CLEF eHealth TAR (Technologically Assisted Reviews) format would make it directly comparable to other published SLR benchmarks (CLEF 2017–2019, SYNERGY).
- **Multi-class extension.** Most current SLR ML benchmarks frame screening as binary (include/exclude). With the [`exclusion_reason_codebook.md`](../data/exclusion_reason_codebook.md), this corpus could support a more useful multi-class formulation (which exclusion reason).

If you build any of the above on this corpus and publish, please open an issue so we can link your work back from the README.

---

*This guide is part of the open-research package archived at Zenodo DOI [10.5281/zenodo.20109595](https://doi.org/10.5281/zenodo.20109595). Last updated for v1.1.1 (September 2026).*
