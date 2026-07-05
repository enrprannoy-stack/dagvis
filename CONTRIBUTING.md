# Contributing

Thanks for helping improve DagVista.

## Development Setup

```bash
python -m venv .venv
python -m pip install -e ".[dev,docs]"
pre-commit install
```

## Required Checks

```bash
ruff check .
ruff format --check .
mypy src
pytest
python -m build
python -m twine check dist/*
mkdocs build
```

Keep changes within the v0.1 specification unless a future specification
explicitly expands scope.
