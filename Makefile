.PHONY: install demo test lint clean

install:
	pip install -e ".[dev]"

demo:
	claims generate
	claims run

test:
	pytest

lint:
	ruff check .
	ruff format --check .

clean:
	rm -rf data dbt/target dbt/logs
