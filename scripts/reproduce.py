"""Rebuild the saved review offline, without reading previously generated outputs."""
from __future__ import annotations

import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
STEPS = (
    "scripts/extract_included_list.py",
    "scripts/build_all_references.py",
    "scripts/build_derived_screening_log.py",
    "scripts/validate_screening_log.py",
    "meta-analysis/run_meta_analysis.py",
    "scripts/build_contrast_sources.py",
    "prisma/build_prisma.py",
    "supplementary/build_rob_figure.py",
    "scripts/build_quality_report.py",
)
INPUTS = (
    # Imported by the validator. This helper is not a standalone build step.
    "scripts/compare_screening.py",
    "references.bib",
    "manuscript/manuscript.md",
    "data/screening/derived_corpus.csv",
    "data/screening/screening_log.schema.json",
    "data/screening/screening_log.template.csv",
    "prisma/prisma_counts.csv",
    "supplementary/risk_of_bias.csv",
)
TABLES = (
    "data/screening/included_papers.csv",
    "data/screening/all_references.csv",
    "data/screening/derived_screening_log.csv",
    "data/screening/match_audit.csv",
    "meta-analysis/extracted_effect_sizes.csv",
    "meta-analysis/contrast_sources.csv",
    "meta-analysis/study_weights_v1.csv",
    "meta-analysis/leave_one_out.csv",
    "meta-analysis/leave_one_study_out.csv",
    "meta-analysis/assumption_sensitivity.csv",
    "meta-analysis/tabibnia_omission_v1.csv",
    "meta-analysis/estimator_intervals_v1.csv",
    "meta-analysis/study_influence_v1.csv",
    "meta-analysis/source_sensitivity_v1.csv",
    "meta-analysis/results_summary.txt",
    "prisma/prisma_counts.txt",
    "prisma/prisma_counts.derived.txt",
    "data/QUALITY_REPORT.md",
)
FIGURES = tuple(
    f"figures/{stem}.{extension}"
    for stem in ("forest_plot", "funnel_plot", "prisma_flow", "rob_summary")
    for extension in ("png", "pdf")
)


def render(source: Path, scratch: Path) -> None:
    for name in STEPS + INPUTS:
        path = scratch / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / name, path)
    (scratch / "figures").mkdir()
    env = dict(os.environ, MPLBACKEND="Agg", MPLCONFIGDIR=str(scratch / ".mpl"),
               PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1")
    for step in STEPS:
        subprocess.run([sys.executable, step], cwd=scratch, env=env, check=True)


def check_figure(path: Path) -> None:
    if path.suffix == ".png":
        with Image.open(path, formats=["PNG"]) as image:
            if min(image.size) < 300:
                raise ValueError(f"Unexpected image dimensions for {path}")
            image.verify()
    else:
        content = path.read_bytes()
        if not content.startswith(b"%PDF-") or not content.rstrip().endswith(b"%%EOF"):
            raise ValueError(f"Incomplete PDF: {path}")


def check_outputs(folder: Path) -> None:
    for name in TABLES:
        if not (folder / name).stat().st_size:
            raise ValueError(f"Empty output: {name}")
    for name in FIGURES:
        check_figure(folder / name)


def verify(source: Path, scratch: Path) -> None:
    changed = [name for name in TABLES if not (source / name).is_file()
               or (source / name).read_bytes() != (scratch / name).read_bytes()]
    if changed:
        raise ValueError("Missing or different generated files:\n  " + "\n  ".join(changed))
    # Graphics can differ across operating systems, Matplotlib backends and fonts.
    check_outputs(source)


def publish(source: Path, scratch: Path) -> None:
    # Only write known outputs, and only after every generator and check succeeded.
    for name in TABLES + FIGURES:
        target = source / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as tmp:
            staging = Path(tmp.name)
        try:
            shutil.copyfile(scratch / name, staging)
            staging.replace(target)
        finally:
            staging.unlink(missing_ok=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["verify", "build", "sha"])
    args = parser.parse_args()
    try:
        if args.action == "sha":
            for name in sorted(INPUTS + TABLES + FIGURES):
                print(hashlib.sha256((ROOT / name).read_bytes()).hexdigest(), name, sep="  ")
            return 0
        with tempfile.TemporaryDirectory() as temp:
            scratch = Path(temp)
            render(ROOT, scratch)
            check_outputs(scratch)
            if args.action == "build":
                publish(ROOT, scratch)
                print("Updated generated outputs from the saved inputs.")
            else:
                verify(ROOT, scratch)
                print(f"Matched {len(TABLES)} text outputs and checked {len(FIGURES)} figure files.")
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Reproduction failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
