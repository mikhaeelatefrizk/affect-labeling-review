PY ?= python
.PHONY: help install all analysis prisma rob figures references derive screening-log quality validate verify sha clean test refresh

help:
	@echo "install   Install requirements into the selected Python environment"
	@echo "verify    Test and check the saved outputs in isolation"
	@echo "all       Regenerate offline from the saved inputs"
	@echo "refresh   Query PubMed separately under work/ (requires NCBI_EMAIL)"
	@echo "sha       Print SHA-256 hashes of inputs and outputs"

install:
	$(PY) -m pip install -r requirements.txt

all:
	$(PY) scripts/reproduce.py build

test:
	$(PY) -B -m unittest discover -s tests

verify: test
	$(PY) scripts/reproduce.py verify

sha:
	$(PY) scripts/reproduce.py sha

refresh:
	$(PY) scripts/build_derived_corpus.py

analysis:
	$(PY) meta-analysis/run_meta_analysis.py

prisma:
	$(PY) prisma/build_prisma.py

rob:
	$(PY) supplementary/build_rob_figure.py

figures: analysis prisma rob

references:
	$(PY) scripts/extract_included_list.py
	$(PY) scripts/build_all_references.py

derive screening-log: references
	$(PY) scripts/build_derived_screening_log.py

quality: derive
	$(PY) scripts/validate_screening_log.py
	$(PY) scripts/build_quality_report.py

validate:
	$(PY) scripts/validate_screening_log.py

clean:
	@echo "Temporary builds clean themselves up. Saved inputs and results are retained."
