"""Trace pooled contrasts and their random-effects weights to the recorded sources."""

from __future__ import annotations

import csv
import math
import runpy
from collections import Counter
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

if __package__:
    from . import build_derived_screening_log as screening
else:
    import build_derived_screening_log as screening

ROOT = Path(__file__).resolve().parents[1]
# The bias table has no bibliography key. Require an exact, reviewed label
# for each study instead of guessing by surname, row position or year.
BIAS_LABELS = {
    "kircanski2012": "Kircanski et al. (2012)",
    "tabibnia2008": "Tabibnia et al. (2008) Exp 2",
    "niles2015": "Niles et al. (2015)",
    "plaisted2022": "Plaisted, Waite, & Creswell (2022)",
    "fitzpatrick2019": "Fitzpatrick et al. (2019)",
    "matejka2013": "Matejka et al. (2013)",
}
BIAS_FIELDS = (
    "study",
    "design",
    "domain_1",
    "domain_2",
    "domain_3",
    "domain_4",
    "domain_5",
    "overall",
    "key_concerns",
)
FIELDS = (
    "study",
    "study_id",
    "contrasts_in_study",
    "title",
    "year",
    "doi",
    "snapshot_date",
    "snapshot_pmid",
    "snapshot_match",
    "bias_study",
    "bias_overall",
)
Row = dict[str, str]
WEIGHT_FIELDS = (
    "fit",
    "study_id",
    "contrasts_in_study",
    "bias_overall",
    "snapshot_match",
    "tau2",
    "random_weight",
    "weight_percent",
    "g_contribution",
)


def sources(root: Path, *, contrasts: list[dict[str, Any]] | None = None) -> list[Row]:
    """Join using the same study IDs and match decisions as the offline build."""
    data = root / "data/screening"
    included = data / "included_papers.csv"
    papers = {p["bibtex_key"]: p for p in screening.read_included(included)}
    log, _, matches = screening.derive_with_matches(
        data / "derived_corpus.csv", included
    )
    ratings, _ = screening.read_table(
        root / "supplementary/risk_of_bias.csv", BIAS_FIELDS
    )
    if contrasts is None:
        contrasts = runpy.run_path(str(root / "meta-analysis/run_meta_analysis.py"))[
            "studies"
        ]
    return link_contrasts(
        contrasts,
        papers,
        [r for _, r in ratings],
        matches,
        log[0]["screening_date"],
    )


def link_contrasts(
    contrasts: list[dict[str, Any]],
    papers: dict[str, Row],
    ratings: list[Row],
    matches: dict[str, tuple[str, str]],
    date: str,
) -> list[Row]:
    bias = {r["study"]: r["overall"] for r in ratings}
    if len(bias) != len(ratings):
        raise ValueError("Duplicate study label in the risk-of-bias table")
    counts = Counter(c["study_id"] for c in contrasts)
    if not counts or len({c["study"] for c in contrasts}) != len(contrasts):
        raise ValueError("Missing or duplicate contrasts")
    if set(counts) != set(BIAS_LABELS) or len(set(BIAS_LABELS.values())) != len(counts):
        raise ValueError("Review the one-to-one study and bias label mapping")

    rows = []
    for contrast in contrasts:
        key = contrast["study_id"]
        paper = papers.get(key)
        if (
            not paper
            or paper["subset"] != "psychophysiology_meta_analysis"
            or paper["year"] != str(contrast["year"])
        ):
            raise ValueError(f"Missing or inconsistent publication for {key}")
        label = BIAS_LABELS[key]
        if not bias.get(label, "").strip():
            raise ValueError(f"Missing risk-of-bias rating for {key}")
        pmid, strategy = matches.get(key, ("", "unmatched"))
        rows.append(
            {
                "study": contrast["study"],
                "study_id": key,
                "contrasts_in_study": str(counts[key]),
                "title": paper["title"],
                "year": paper["year"],
                "doi": paper["doi"],
                "snapshot_date": date,
                "snapshot_pmid": pmid,
                "snapshot_match": strategy,
                "bias_study": label,
                "bias_overall": bias[label],
            }
        )
    return rows


def study_weights(model: dict[str, Any], links: list[Row]) -> list[Row]:
    """Attribute the three existing fits without pooling a study's rows first."""
    df = model["effect_sizes"](model["studies"])
    expected = {key: 3 if key == "kircanski2012" else 1 for key in BIAS_LABELS}
    if Counter(df.study_id) != expected:
        raise ValueError("Review the study coverage for the v1 weight audit")
    by_label = {row["study"]: row for row in links}
    if len(by_label) != len(links) or set(by_label) != set(df.study):
        raise ValueError("Missing, unexpected or duplicate contrast links")
    by_id = {}
    for effect in df.itertuples():
        key = effect.study_id
        link = by_label[effect.study]
        if (
            link["study_id"] != key
            or link["year"] != str(effect.year)
            or link["contrasts_in_study"] != str(expected[key])
            or link["bias_study"] != BIAS_LABELS[key]
            or not link["bias_overall"].strip()
            or not link["snapshot_match"].strip()
        ):
            raise ValueError(f"Inconsistent source link for {effect.study}")
        metadata = {field: value for field, value in link.items() if field != "study"}
        if by_id.setdefault(key, metadata) != metadata:
            raise ValueError(f"Conflicting source records for {key}")

    rows = []
    ucla = df.lab.eq("UCLA")
    for name, subset in (
        ("primary", df),
        ("UCLA", df[ucla]),
        ("other_labs", df[~ucla]),
    ):
        fit = model["random_effects"](subset.g, subset.var_g)
        tau2 = fit["tau2"]
        if not math.isfinite(tau2) or tau2 < 0:
            raise ValueError(f"Invalid between-effect variance for {name}")
        weights = 1 / (subset.var_g + tau2)
        if not all(math.isfinite(w) and w > 0 for w in weights):
            raise ValueError(f"Invalid random-effects weights for {name}")
        total = math.fsum(weights)
        contributions = []
        for key, group in subset.groupby("study_id", sort=True):
            group_weights = weights.loc[group.index]
            weight = math.fsum(group_weights)
            contribution = math.fsum(group_weights * group.g) / total
            contributions.append(contribution)
            rows.append(
                dict(
                    fit=name,
                    study_id=key,
                    contrasts_in_study=str(len(group)),
                    bias_overall=by_id[key]["bias_overall"],
                    snapshot_match=by_id[key]["snapshot_match"],
                    tau2=f"{tau2:.12g}",
                    random_weight=f"{weight:.12g}",
                    weight_percent=f"{100 * weight / total:.12g}",
                    g_contribution=f"{contribution:.12g}",
                )
            )
        if not math.isclose(
            math.fsum(contributions), fit["g"], abs_tol=1e-12, rel_tol=1e-12
        ):
            raise ValueError(f"Study contributions do not reconstruct {name}")
    return rows


def write_table(target: Path, fields: tuple[str, ...], rows: list[Row]) -> None:
    tmp = NamedTemporaryFile(
        mode="w", encoding="utf-8", newline="", dir=target.parent, delete=False
    )
    staging = Path(tmp.name)
    try:
        with tmp:
            writer = csv.DictWriter(tmp, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        staging.replace(target)
    finally:
        staging.unlink(missing_ok=True)


def main() -> None:
    folder = ROOT / "meta-analysis"
    model = runpy.run_path(str(folder / "run_meta_analysis.py"))
    links = sources(ROOT, contrasts=model["studies"])
    weights = study_weights(model, links)
    write_table(folder / "contrast_sources.csv", FIELDS, links)
    write_table(folder / "study_weights_v1.csv", WEIGHT_FIELDS, weights)
    print(
        f"[OK] Linked {len(links)} contrasts and audited {len(weights)} study weights."
    )


if __name__ == "__main__":
    main()
