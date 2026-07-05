from pathlib import Path

import pytest

from dagvista import DagVista, DagVistaError
from dagvista.exceptions import (
    ConfigurationError,
    InvalidCallOrderError,
    InvalidNodeCollectionError,
    InvalidPathConfigurationError,
)


def test_package_root_exports_only_stable_api() -> None:
    import dagvista

    assert dagvista.__all__ == ["DagVista", "DagVistaError"]
    assert dagvista.__version__ == "0.1.0"
    assert DagVistaError.__name__ == "DagVistaError"


def test_valid_fluent_api_writes_file(tmp_path: Path) -> None:
    data = {
        "pipeline": {
            "steps": [
                {"name": "extract", "depends_on": []},
                {"name": "transform", "depends_on": ["extract"]},
            ]
        }
    }

    result = (
        DagVista(data)
        .nodes(path="pipeline.steps", path_id="name")
        .edges(path="depends_on")
        .to_mermaid(tmp_path / "pipeline.md")
    )

    assert result == tmp_path / "pipeline.md"
    assert 'dv_0["extract"]' in result.read_text(encoding="utf-8")


def test_edges_before_nodes_fails() -> None:
    with pytest.raises(InvalidCallOrderError):
        DagVista({"extract": {}}).edges(path="depends_on")


def test_repeated_nodes_fails() -> None:
    dag = DagVista({"extract": {}}).nodes()

    with pytest.raises(ConfigurationError, match="new DagVista instance"):
        dag.nodes()


def test_repeated_edges_fails() -> None:
    dag = DagVista({"extract": {}}).nodes().edges(path="depends_on")

    with pytest.raises(ConfigurationError, match="new DagVista instance"):
        dag.edges(path="depends_on")


@pytest.mark.parametrize("path", ["", ".name", "name.", "items[0]", "*"])
def test_empty_or_unsupported_paths_fail(path: str) -> None:
    with pytest.raises(InvalidPathConfigurationError):
        DagVista({"extract": {}}).nodes(path=path)


def test_invalid_orientation_fails(tmp_path: Path) -> None:
    dag = DagVista({"extract": {}}).nodes().edges(path="depends_on")

    with pytest.raises(InvalidPathConfigurationError):
        dag.to_mermaid(tmp_path / "out.md", orientation="diagonal")


def test_to_mermaid_before_configuration_fails(tmp_path: Path) -> None:
    with pytest.raises(InvalidCallOrderError):
        DagVista({"extract": {}}).to_mermaid(tmp_path / "out.md")


def test_source_mutation_before_render_is_reflected(tmp_path: Path) -> None:
    data = {"extract": {}, "transform": {}}
    dag = DagVista(data).nodes().edges(path="depends_on")
    data["transform"]["depends_on"] = ["extract"]

    output = dag.to_mermaid(tmp_path / "out.md").read_text(encoding="utf-8")

    assert "dv_0 --> dv_1" in output


def test_instance_is_reusable_and_rebuilds(tmp_path: Path) -> None:
    data = {"extract": {}, "transform": {"depends_on": ["extract"]}}
    dag = DagVista(data).nodes().edges(path="depends_on")

    horizontal = dag.to_mermaid(tmp_path / "horizontal.md")
    data["load"] = {"depends_on": ["transform"]}
    vertical = dag.to_mermaid(tmp_path / "vertical.md", orientation="vertical")

    assert "flowchart LR" in horizontal.read_text(encoding="utf-8")
    vertical_text = vertical.read_text(encoding="utf-8")
    assert "flowchart TD" in vertical_text
    assert 'dv_2["load"]' in vertical_text


def test_invalid_top_level_input_type_fails() -> None:
    with pytest.raises(InvalidNodeCollectionError):
        DagVista("not a mapping")
