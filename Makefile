.PHONY: setup lint test generate eval check

setup:
	uv sync --locked

lint:
	uv run ruff check .
	uv run ruff format --check .

test:
	uv run pytest -q

generate:
	uv run python -m vsdraft.generate

eval:
	uv run python -m vsdraft.evaluate

check: lint test eval
