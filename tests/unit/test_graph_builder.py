from pathlib import Path

import networkx as nx
import pytest

from dagvista.config import EdgeConfig, NodeConfig
from dagvista.exceptions import (
    CycleDetectedError,
    DuplicateNodeIdError,
    InvalidEdgeValueError,
    InvalidNodeCollectionError,
    InvalidNodeError,
    MissingNodeReferenceError,
)
from dagvista.graph.builder import GraphBuilder
from dagvista.validation.default import DefaultGraphValidator


def build_graph(
    data: object,
    *,
    path: str | None = None,
    path_id: str | None = None,
) -> nx.DiGraph:
    return GraphBuilder(
        data=data,  # type: ignore[arg-type]
        node_config=NodeConfig(path=path, path_id=path_id),
        edge_config=EdgeConfig(path="depends_on"),
    ).to_graph()


def test_top_level_list_nodes() -> None:
    graph = build_graph(
        [
            {"name": "extract"},
            {"name": "transform", "depends_on": ["extract"]},
        ],
        path_id="name",
    )

    assert list(graph.nodes) == ["extract", "transform"]
    assert list(graph.edges) == [("extract", "transform")]


def test_top_level_dictionary_nodes() -> None:
    graph = build_graph({"extract": {}, "transform": {"depends_on": ["extract"]}})

    assert list(graph.nodes) == ["extract", "transform"]
    assert graph.nodes["extract"]["metadata"] == {}


def test_nested_list_nodes() -> None:
    data = {"pipeline": {"steps": [{"name": "extract"}]}}

    graph = build_graph(data, path="pipeline.steps", path_id="name")

    assert list(graph.nodes) == ["extract"]


def test_nested_dictionary_nodes_with_path_id() -> None:
    data = {
        "steps": {
            "step_001": {"name": "extract"},
            "step_002": {"name": "transform", "depends_on": ["extract"]},
        }
    }

    graph = build_graph(data, path="steps", path_id="name")

    assert list(graph.nodes) == ["extract", "transform"]
    assert list(graph.edges) == [("extract", "transform")]


def test_scalar_normalization_for_nodes_and_edges() -> None:
    graph = build_graph(
        [
            {"id": 1},
            {"id": True, "depends_on": [1]},
        ],
        path_id="id",
    )

    assert list(graph.nodes) == ["1", "True"]
    assert list(graph.edges) == [("1", "True")]


def test_list_nodes_require_path_id() -> None:
    with pytest.raises(InvalidNodeCollectionError, match="require path_id"):
        build_graph([{"name": "extract"}])


@pytest.mark.parametrize("bad_id", [None, [], {}, object()])
def test_unsupported_node_id_types_fail(bad_id: object) -> None:
    with pytest.raises(InvalidNodeError):
        build_graph([{"id": bad_id}], path_id="id")


def test_duplicate_ids_fail() -> None:
    with pytest.raises(DuplicateNodeIdError):
        build_graph([{"name": "extract"}, {"name": "extract"}], path_id="name")


def test_non_mapping_list_item_fails() -> None:
    with pytest.raises(InvalidNodeError):
        build_graph(["extract"], path_id="name")


def test_non_mapping_dictionary_value_fails() -> None:
    with pytest.raises(InvalidNodeError):
        build_graph({"extract": "bad"})


def test_empty_collection_is_valid() -> None:
    graph = build_graph({})

    assert graph.number_of_nodes() == 0


def test_invalid_node_collection_type_fails() -> None:
    with pytest.raises(InvalidNodeCollectionError):
        build_graph(42)


def test_missing_edge_field_means_no_incoming_edges() -> None:
    graph = build_graph({"extract": {}, "transform": {}})

    assert graph.number_of_edges() == 0


def test_empty_dependency_list_is_valid() -> None:
    graph = build_graph({"extract": {"depends_on": []}})

    assert graph.number_of_edges() == 0


def test_duplicate_edges_collapse() -> None:
    graph = build_graph(
        {"extract": {}, "transform": {"depends_on": ["extract", "extract"]}}
    )

    assert list(graph.edges) == [("extract", "transform")]


def test_multiple_upstream_dependencies() -> None:
    graph = build_graph(
        {
            "extract_orders": {},
            "extract_customers": {},
            "transform": {"depends_on": ["extract_orders", "extract_customers"]},
        }
    )

    assert set(graph.edges) == {
        ("extract_orders", "transform"),
        ("extract_customers", "transform"),
    }


def test_invalid_edge_value_type_fails() -> None:
    with pytest.raises(InvalidEdgeValueError, match="must resolve to a list"):
        build_graph({"extract": {}, "transform": {"depends_on": "extract"}})


def test_unsupported_edge_reference_type_fails() -> None:
    with pytest.raises(InvalidEdgeValueError):
        build_graph({"extract": {}, "transform": {"depends_on": [{"id": "extract"}]}})


def test_unknown_reference_fails() -> None:
    with pytest.raises(MissingNodeReferenceError, match="Available node IDs"):
        build_graph({"transform": {"depends_on": ["extract"]}})


def test_self_reference_fails() -> None:
    with pytest.raises(CycleDetectedError, match="references itself"):
        build_graph({"transform": {"depends_on": ["transform"]}})


def test_two_node_cycle_fails() -> None:
    with pytest.raises(CycleDetectedError, match="Cycle:"):
        build_graph(
            {
                "extract": {"depends_on": ["transform"]},
                "transform": {"depends_on": ["extract"]},
            }
        )


def test_longer_cycle_fails() -> None:
    with pytest.raises(CycleDetectedError, match="extract -> transform"):
        build_graph(
            {
                "extract": {"depends_on": ["validate"]},
                "transform": {"depends_on": ["extract"]},
                "validate": {"depends_on": ["transform"]},
            }
        )


def test_disconnected_and_isolated_nodes_are_valid() -> None:
    graph = build_graph(
        {
            "extract": {},
            "transform": {"depends_on": ["extract"]},
            "standalone": {},
            "other": {},
        }
    )

    assert nx.is_directed_acyclic_graph(graph)
    assert "standalone" in graph.nodes
    assert "other" in graph.nodes


def test_validator_rejects_self_loop_in_final_graph() -> None:
    graph = nx.DiGraph()
    graph.add_node("a", source_order=0)
    graph.add_edge("a", "a")

    with pytest.raises(CycleDetectedError):
        DefaultGraphValidator().validate_graph(graph)


def test_examples_can_write_to_tmp_path(tmp_path: Path) -> None:
    graph = build_graph({"extract": {}})
    assert graph.number_of_nodes() == 1
    assert tmp_path.exists()
