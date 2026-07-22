# Contributing

## Development workflow

1. Create a branch for the change.
2. Keep changes focused and covered by tests.
3. Run the test suite before opening a pull request.

## Local checks

```bash
uv run pytest
```

When the tooling dependencies are available:

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src
```
