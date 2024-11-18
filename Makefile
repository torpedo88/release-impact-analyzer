.PHONY: install test lint typecheck clean

install:
	pip install -e ".[dev]"

test:
	pytest tests/ -v

lint:
	ruff check impact_analyzer/ tests/

typecheck:
	mypy impact_analyzer/

clean:
	rm -rf build/ dist/ *.egg-info __pycache__ .pytest_cache .mypy_cache
