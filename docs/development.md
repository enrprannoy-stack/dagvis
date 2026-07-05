# Development

## Architecture

DagVista keeps extraction, validation, rendering, and writing separate.

- `DagVista` stores configuration and coordinates rendering.
- `GraphBuilder` resolves paths, extracts nodes and edge references, and builds
  a `networkx.DiGraph`.
- `DefaultGraphValidator` validates source references and final DAG semantics.
- `MermaidRenderer` receives only a validated graph and render metadata.
- `RenderMetadataFactory` creates timestamped metadata through a clock
  abstraction.
- `FileWriter` writes UTF-8 output and wraps OS errors.

## GraphBuilder Lifecycle

1. Resolve the node collection.
2. Extract canonical node IDs.
3. Extract pending upstream edge references.
4. Validate duplicates and references.
5. Add all nodes to NetworkX.
6. Add edges.
7. Validate the final directed acyclic graph.

## Extension Guidance

Future renderers and validators should build on the validated `networkx.DiGraph`
boundary. DagVista v0.1.0 does not expose renderer registration, validator
injection, templates, styles, YAML loading, or Pydantic adapters.

## Local Checks

```bash
ruff check .
ruff format --check .
mypy src
pytest
python -m build
python -m twine check dist/*
mkdocs build
```
