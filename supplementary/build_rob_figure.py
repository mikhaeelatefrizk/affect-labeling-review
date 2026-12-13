"""Plot primary studies from supplementary/risk_of_bias.csv without recoding judgments."""

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

from matplotlib.figure import Figure
from matplotlib.patches import Circle

ROB_CSV = Path(__file__).with_name("risk_of_bias.csv")
FIGURES_DIR = Path(__file__).resolve().parent.parent / "figures"
RATING_FIELDS = ("domain_1", "domain_2", "domain_3", "domain_4", "domain_5", "overall")
CODES = {"Low": "L", "Some concerns": "S", "Moderate": "M",
         "High": "H", "N/A": "-", "Not assessed": "N"}
DESIGN_LABELS = {
    "RCT": "RCT",
    "Single-arm trial": "NRSI",
    "Non-randomised within-subject experiment": "NRSI",
    "Within-subjects fMRI": "fMRI",
    "Within-subjects fMRI/SCR": "fMRI",
    "fMRI within-subjects": "fMRI",
    "Between-subjects behavioral": "Beh",
    "Within-subjects behavioral": "Beh",
}
NARRATIVE_DESIGNS = {"Coordinate-based meta-analysis", "MKDA meta-analysis", "PPI meta-analysis"}
Study = tuple[str, str, list[str], str]


def load_studies(path: Path) -> list[Study]:
    """Validate the full table and retain primary rows in the source order."""
    studies: list[Study] = []
    seen: set[str] = set()
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh, strict=True)
        expected = ["study", "design", *RATING_FIELDS, "key_concerns"]
        if sorted(reader.fieldnames or []) != sorted(expected):
            raise ValueError(f"{path}: expected columns {', '.join(expected)}")
        for row in reader:
            where = f"{path}:{reader.line_num}"
            if None in row or None in row.values():
                raise ValueError(f"{where}: malformed risk-of-bias row")
            name = row["study"].strip()
            if not name or name in seen:
                raise ValueError(f"{where}: missing or duplicate study {name!r}")
            seen.add(name)
            for field in RATING_FIELDS:
                if row[field] not in CODES:
                    raise ValueError(f"{where}: invalid {field} rating {row[field]!r}")
            design = row["design"]
            if design in NARRATIVE_DESIGNS:
                continue
            if design not in DESIGN_LABELS:
                raise ValueError(f"{where}: unknown study design {design!r}")

            # Preserve the short labels and order of the manuscript figure.
            match = re.fullmatch(r"([^, ]+).*? \((\d{4})\)(?: (.+))?", name)
            if not match:
                raise ValueError(f"{where}: cannot abbreviate study {name!r}")
            surname, year, suffix = match.groups()
            label = f"{surname} {year}"
            if suffix and suffix != "DCM":
                label += f" ({suffix})"
            abbreviation = "DCM" if suffix == "DCM" else DESIGN_LABELS[design]
            *domains, overall = (CODES[row[field]] for field in RATING_FIELDS)
            studies.append((label, abbreviation, domains, overall))
    if not studies:
        raise ValueError(f"{path}: no primary studies")
    return studies


domains = ["D1\nRandomization /\nselection",
           "D2\nDeviations /\nintended",
           "D3\nMissing\noutcome data",
           "D4\nOutcome\nmeasurement",
           "D5\nSelective\nreporting",
           "Overall"]

color = {"L": "#2ca02c", "S": "#ffcc00", "M": "#ff9900",
         "H": "#d62728", "-": "#bbbbbb", "N": "#7f7f7f"}
symbol = {"L": "+", "S": "-", "M": "-", "H": "x", "-": "?", "N": "?"}

def render_figure(studies: list[Study], outdir: Path) -> None:
    """Render the same primary-study ratings to PNG and PDF."""
    fig = Figure(figsize=(12, 8))
    ax = fig.subplots()
    ax.set_xlim(0, len(domains) + 4.5)
    # Extra row at the bottom for the two-line legend.
    ax.set_ylim(0, len(studies) + 2.9)
    ax.invert_yaxis()
    ax.axis("off")

    col_offset = 4.0
    for j, dom in enumerate(domains):
        ax.text(j + col_offset, 0.5, dom, ha="center", va="center",
                fontsize=8, weight="bold")

    for i, (name, design, doms, overall) in enumerate(studies):
        ax.text(0.05, i + 1.5, f"{name} [{design}]",
                ha="left", va="center", fontsize=9)
        for j, d in enumerate(doms + [overall]):
            c = Circle((j + col_offset, i + 1.5), 0.32, facecolor=color[d],
                       edgecolor="black", linewidth=0.7)
            ax.add_patch(c)
            ax.text(j + col_offset, i + 1.5, symbol[d], ha="center", va="center",
                    fontsize=10, color="black" if d != "H" else "white", weight="bold")

    legend_y = len(studies) + 1.65
    legend_items = [("L", "Low risk"), ("S", "Some concerns"),
                    ("M", "Moderate"), ("H", "High risk"), ("-", "Not applicable"),
                    ("N", "Not assessed")]
    # Six entries in two rows of three so nothing runs past the right edge.
    for k, (code, lab) in enumerate(legend_items):
        cx = col_offset + (k % 3) * 2.2
        cy = legend_y + (k // 3) * 0.7
        c = Circle((cx, cy), 0.22, facecolor=color[code],
                   edgecolor="black", linewidth=0.7)
        ax.add_patch(c)
        ax.text(cx + 0.35, cy, lab, va="center", fontsize=8)

    ax.set_title("Risk of bias assessment (RoB 2 / ROBINS-I / NRSI synthesis)",
              fontsize=11, weight="bold")

    outdir.mkdir(exist_ok=True)
    fig.savefig(outdir / "rob_summary.png", dpi=200, bbox_inches="tight")
    fig.savefig(outdir / "rob_summary.pdf", bbox_inches="tight", metadata={"CreationDate": None})


def main() -> int:
    try:
        studies = load_studies(ROB_CSV)
    except (OSError, ValueError, csv.Error) as error:
        sys.stderr.write(f"FAIL: {error}\n")
        return 1
    render_figure(studies, FIGURES_DIR)
    print(f"[OK] RoB summary figure written for {len(studies)} primary studies.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
