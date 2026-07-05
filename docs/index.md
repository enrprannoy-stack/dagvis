# DagVista

DagVista maps dictionary-like structured data into validated DAGs and exports
Mermaid Markdown.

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

DagVista(data).nodes(path="pipeline.steps", path_id="name").edges(
    path="depends_on"
).to_mermaid("pipeline.md")
```

The first release intentionally supports only dictionary-like inputs,
`networkx.DiGraph`, and Mermaid Markdown output.
