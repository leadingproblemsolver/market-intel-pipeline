PYTHON ?= python
.PHONY: install test smoke validate clean
install:
	$(PYTHON) -m pip install -e ".[dev]"
test:
	PYTHONPATH=src $(PYTHON) -m pytest -q
smoke:
	$(PYTHON) scripts/smoke_test.py
validate: test smoke
clean:
	rm -rf build dist .pytest_cache .ruff_cache
	find . -type d -name __pycache__ -prune -exec rm -rf {} +
