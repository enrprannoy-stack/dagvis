# DagVista

DagVista is a small declarative Python library for mapping dictionary-like
structured data into validated DAGs and exporting them as Mermaid Markdown.

Define where your nodes and edges live. DagVista builds, validates, and renders
the DAG.

## Project Status

DagVista v0.1.0 is an initial focused release. It supports dictionary-like data,
NetworkX DAG validation, and Mermaid Markdown output.

## Installation

```bash
pip install dagvista
```

## Five-Minute Example

```python
from dagvista import DagVista

data = {
    "pipeline": {
        "steps": [
            {"name": "extract", "depends_on": []},
            {"name": "transform", "depends_on": ["extract"]},
            {"name": "load", "depends_on": ["transform"]},
        ]
    }
}

dag = (
    DagVista(data)
    .nodes(path="pipeline.steps", path_id="name")
    .edges(path="depends_on")
)

dag.to_mermaid("pipeline.md")
```

Generated Mermaid:

```mermaid
flowchart LR
    dv_0["extract"]
    dv_1["transform"]
    dv_2["load"]

    dv_0 --> dv_1
    dv_1 --> dv_2
```

## List Input

```python
data = [
    {"name": "extract"},
    {"name": "transform", "depends_on": ["extract"]},
]

DagVista(data).nodes(path_id="name").edges(path="depends_on").to_mermaid("list.md")
```

## Dictionary Input

```python
data = {
    "extract": {},
    "transform": {"depends_on": ["extract"]},
}

DagVista(data).nodes().edges(path="depends_on").to_mermaid("dict.md")
```

Dictionary keys become node IDs unless `path_id` is provided.

## Horizontal And Vertical Output

Horizontal is the default:

```python
dag.to_mermaid("pipeline.md")
```

Vertical output uses Mermaid `TD` orientation:

```python
dag.to_mermaid("pipeline-vertical.md", orientation="vertical")
```

## Behavior Summary

- Node collections may be top-level or nested through dot-separated paths.
- List-shaped collections require `path_id`.
- Dictionary-shaped collections use keys as node IDs unless `path_id` is set.
- Edges are embedded upstream references, for example `depends_on`.
- Missing edge fields mean no incoming edges.
- Duplicate edge references collapse.
- Isolated nodes and disconnected DAG components render.
- Graph construction and validation happen lazily in `to_mermaid()`.
- Existing output files are overwritten with UTF-8 Markdown.

## Error Example

```python
data = {"transform": {"depends_on": ["extract"]}}

DagVista(data).nodes().edges(path="depends_on").to_mermaid("bad.md")
```

This raises `MissingNodeReferenceError` because `extract` is not a configured
canonical node ID.

## Supported Python Versions

DagVista supports Python 3.10, 3.11, 3.12, and 3.13.

## Design Philosophy

DagVista keeps the public API narrow and the internals separated:

- `DagVista` handles fluent configuration.
- `GraphBuilder` extracts and validates graph data.
- NetworkX is the canonical graph model.
- `MermaidRenderer` renders only validated graphs.
- `FileWriter` handles filesystem output.

## Roadmap

Future releases may consider HTML renderers, renderer registration, templates,
style providers, custom validators, YAML adapters, and Pydantic adapters. These
APIs are intentionally not exposed in v0.1.0.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

DagVista is distributed under the MIT License.

## Development Commands

```bash
ruff check .
ruff format --check .
mypy src
pytest
python -m build
python -m twine check dist/*
mkdocs build
```
