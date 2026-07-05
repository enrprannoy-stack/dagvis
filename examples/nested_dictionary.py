from dagvista import DagVista

data = {
    "pipeline": {
        "steps": {
            "extract": {},
            "transform": {"depends_on": ["extract"]},
            "load": {"depends_on": ["transform"]},
        }
    }
}

DagVista(data).nodes(path="pipeline.steps").edges(path="depends_on").to_mermaid(
    "examples/pipeline-dictionary.md"
)
