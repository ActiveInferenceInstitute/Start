PY=uv run python

.PHONY: help setup test lint format clone

help:
	@echo "Targets: setup, test, lint, format, clone URL=... DEST=... BRANCH=..."
	@echo "Also: clone-cognitive, clone-rxinfer, clone-activeinference, clone-pymdp"

setup:
	uv sync --all-extras --dev

test:
	uv run pytest -q --maxfail=1 --disable-warnings

lint:
	uv run ruff check ..

format:
	uv run black ..

clone:
	uv run start-clone --url "$(URL)" --dest "$(DEST)" $(if $(BRANCH),--branch $(BRANCH),) --shallow

clone-cognitive:
	uv run start-clone --url https://github.com/ActiveInferenceInstitute/cognitive --dest _clones/cognitive --shallow

clone-rxinfer:
	uv run start-clone --url https://github.com/ActiveInferenceInstitute/ActiveInferenceImplementations --dest _clones/rxinfer --branch main --shallow

clone-activeinference:
	uv run start-clone --url https://github.com/ActiveInferenceInstitute/ActInf_RxInfer --dest _clones/activeinference --branch main --shallow

clone-pymdp:
	uv run start-clone --url https://github.com/ActiveInferenceInstitute/pymdp --dest _clones/pymdp --branch master --shallow
