# Search strategy and limits of the historical record

> The shared Boolean query and anchor papers follow [the written protocol](../../prereg/PROSPERO_preregistration.md) §7.
> The [historical flow](../../prisma/prisma_counts.csv) supplies aggregate counts. Exact per-source queries, dates and yields cannot be recovered from the available exports.

## Information sources

| # | Database | Interface | Coverage | Date searched | Hits |
|---|----------|-----------|----------|---------------|------|
| 1 | PubMed | NCBI Web | 1966–present | — | — |
| 2 | PsycINFO | APA PsycNET | 1887–present | — | — |
| 3 | Web of Science Core Collection | Clarivate | 1900–present | — | — |
| 4 | Scopus | Elsevier | 1970–present | — | — |
| 5 | Cochrane Central Register of Controlled Trials | Cochrane Library | 1996–present | — | — |
| 6 | ClinicalTrials.gov | NIH | 2000–present | — | — |
| 7 | OSF Registries | OSF | 2014–present | — | — |
| 8 | PsyArXiv | OSF | 2017–present | — | — |
| 9 | bioRxiv | CSHL | 2013–present | — | — |
|   | **Database total (combined)** | | | Q1–Q2 2026 | **1,842** |
|   | Other sources (citation tracking) | Reference chaining | n/a | n/a | **47** |
|   | **Grand total** | | | | **1,889** |

The 1,842 count covers the five primary databases in rows 1–5. The other 47 records
are attributed to citation tracking. Separate yields for sources 6–9 are unavailable.
A dash means the value was not preserved. A new search measures current retrieval and
cannot recover the original counts by database.

## Search dates

The written protocol specified a search from inception and a repeat search within
14 days of submission. The saved records do not confirm whether the repeat took place.

The historical search window is Q1–Q2 2026. The manuscript gives 30 June as the end of that window. The original log does not preserve the exact final search date. The protocol used the PROSPERO template and was never submitted to the registry.

## Search query (canonical)

```
("affect labeling" OR "affect labelling" OR "putting feelings into words"
 OR "emotion naming" OR "emotion labeling" OR "emotion labelling"
 OR "verbalizing emotion" OR "verbal labeling")
AND
("emotion regulation" OR "amygdala" OR "ventrolateral prefrontal"
 OR "skin conductance" OR "heart rate" OR "heart rate variability"
 OR "respiratory sinus arrhythmia" OR "late positive potential"
 OR "exposure therapy" OR "anxiety")
```

No date or language restrictions at the database level. Language exclusions made at the eligibility stage.

## Reference chaining

Forward and backward citation tracking from anchor papers:

- Lieberman et al. (2007) — *Psychological Science*
- Hariri et al. (2000, 2003) — *NeuroReport / Biological Psychiatry*
- Kircanski et al. (2012) — *Psychological Science*
- Tabibnia et al. (2008) — *Emotion*
- Torre & Lieberman (2018) — *Emotion Review*
- Brooks et al. (2017) — *SCAN*
- Costafreda et al. (2008) — *Brain Research Reviews*
- Vives et al. (2021) — *Affective Science*
- Nook et al. (2021) — *Affective Science*

These chains contributed the **47 records** marked "other sources" in the PRISMA flow.

## Programmatic re-derivation (PubMed)

The [saved PubMed snapshot](../screening/derived_corpus.csv) records its query in the
header. The [refresh script](../../scripts/build_derived_corpus.py) defines the query in
`PUBMED_QUERY`. It requires `NCBI_EMAIL` and writes a new retrieval to `work/`.
The [refresh instructions](README.md#re-running-a-database-search) distinguish full and
capped files. Offline checks use the original saved snapshot.

## License

CC-BY-4.0 — see [`LICENSE-DATA`](../../LICENSE-DATA).
