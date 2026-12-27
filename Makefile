PYTHON ?= python
CONFIG ?= config/smoke.yaml
.PHONY: demo full test lint app api
demo:
	$(PYTHON) -m retainiq.cli demo --config $(CONFIG)
full:
	$(PYTHON) -m retainiq.cli demo --config config/default.yaml
test:
	$(PYTHON) -m pytest -q
lint:
	$(PYTHON) -m ruff check src app tests scripts
app:
	$(PYTHON) -m streamlit run app/Home.py
api:
	$(PYTHON) -m uvicorn retainiq.api.main:app --host 0.0.0.0 --port 8000
