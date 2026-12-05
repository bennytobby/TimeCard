PYTHON ?= python3
VENV := .venv

.PHONY: check test screenshots clean

$(VENV)/bin/python: pyproject.toml
	$(PYTHON) -m venv $(VENV)
	$(VENV)/bin/python -m pip install --quiet --upgrade pip
	$(VENV)/bin/python -m pip install --quiet -e .
	touch $@

# Same as CI: unit tests, then a real CLI run against a throwaway data folder.
check: $(VENV)/bin/python
	$(VENV)/bin/python -m unittest discover -s tests -v
	$(VENV)/bin/python -m compileall -q src tests
	TIMECARD_HOME=$$(mktemp -d) sh -c '$(VENV)/bin/timecard --version && $(VENV)/bin/timecard start Smoke && $(VENV)/bin/timecard stop && $(VENV)/bin/timecard summary'

test: check

# Regenerate docs/terminal.svg and docs/chart.png from real CLI output.
screenshots: $(VENV)/bin/python
	$(VENV)/bin/python scripts/screenshots.py

clean:
	rm -rf $(VENV) build dist src/*.egg-info
