from pathlib import Path

import pytest

from dagvista import DagVista
from dagvista.exceptions import CycleDetectedError, MissingNodeReferenceError


def render(tmp_path: Path, data: object, **node_kwargs: object) -> str:
    path = (
        DagVista(data)  # type: ignore[arg-type]
        .nodes(**node_kwargs)  # type: ignore[arg-type]
        .edges(path="depends_on")
        .to_mermaid(tmp_path / "out.md")
    )
    return path.read_text(encoding="utf-8")


def test_nested_list_to_horizontal_mermaid(tmp_path: Path) -> None:
    data = {
        "pipeline": {
            "steps": [
                {"name": "extract", "depends_on": []},
                {"name": "transform", "depends_on": ["extract"]},
                {"name": "load", "depends_on": ["transform"]},
            ]
        }
    }

    text = render(tmp_path, data, path="pipeline.steps", path_id="name")

    assert "flowchart LR" in text
    assert "Nodes: 3" in text
    assert "Edges: 2" in text
    assert "dv_0 --> dv_1" in text
    assert "dv_1 --> dv_2" in text


def test_nested_list_to_vertical_mermaid(tmp_path: Path) -> None:
    data = {"pipeline": {"steps": [{"name": "extract"}]}}

    path = (
        DagVista(data)
        .nodes(path="pipeline.steps", path_id="name")
        .edges(path="depends_on")
        .to_mermaid(tmp_path / "vertical.md", orientation="vertical")
    )

    assert "flowchart TD" in path.read_text(encoding="utf-8")


def test_nested_dictionary(tmp_path: Path) -> None:
    data = {
        "pipeline": {
            "steps": {
                "extract": {},
                "transform": {"depends_on": ["extract"]},
            }
        }
    }

    text = render(tmp_path, data, path="pipeline.steps")

    assert 'dv_0["extract"]' in text
    assert "dv_0 --> dv_1" in text


def test_top_level_list(tmp_path: Path) -> None:
    text = render(
        tmp_path,
        [{"name": "extract"}, {"name": "transform", "depends_on": ["extract"]}],
        path_id="name",
    )

    assert "extract" in text
    assert "transform" in text


def test_top_level_dictionary(tmp_path: Path) -> None:
    text = render(tmp_path, {"extract": {}, "transform": {"depends_on": ["extract"]}})

    assert "Node path: <root>" in text


def test_dictionary_with_path_id(tmp_path: Path) -> None:
    data = {
        "steps": {
            "step_001": {"name": "extract"},
            "step_002": {"name": "transform", "depends_on": ["extract"]},
        }
    }

    text = render(tmp_path, data, path="steps", path_id="name")

    assert "step_001" not in text
    assert 'dv_0["extract"]' in text


def test_disconnected_dag(tmp_path: Path) -> None:
    text = render(
        tmp_path,
        {
            "extract": {},
            "transform": {"depends_on": ["extract"]},
            "other_extract": {},
            "other_transform": {"depends_on": ["other_extract"]},
        },
    )

    assert text.count(" --> ") == 2


def test_empty_dag(tmp_path: Path) -> None:
    text = render(tmp_path, {})

    assert "Nodes: 0" in text
    assert "flowchart LR\n```" in text


def test_invalid_reference(tmp_path: Path) -> None:
    with pytest.raises(MissingNodeReferenceError):
        render(tmp_path, {"transform": {"depends_on": ["extract"]}})


def test_cycle(tmp_path: Path) -> None:
    with pytest.raises(CycleDetectedError):
        render(
            tmp_path,
            {
                "extract": {"depends_on": ["transform"]},
                "transform": {"depends_on": ["extract"]},
            },
        )
