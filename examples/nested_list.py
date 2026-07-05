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
).to_mermaid("examples/pipeline.md")
