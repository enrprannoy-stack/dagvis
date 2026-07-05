from datetime import datetime, timezone

import networkx as nx
import pytest

from dagvista.exceptions import RenderError
from dagvista.render_metadata import RenderMetadata
from dagvista.renderers.mermaid import MermaidRenderer


def metadata(orientation: str = "horizontal") -> RenderMetadata:
    return RenderMetadata(
        generator="DagVista",
        generator_version="0.1.0",
        generated_at=datetime(2026, 7, 5, 15, 10, tzinfo=timezone.utc),
        node_path=None,
        edge_path="depends_on",
        node_count=0,
        edge_count=0,
        orientation=orientation,
    )


def graph_with_edges() -> nx.DiGraph:
    graph = nx.DiGraph()
    graph.add_node("extract customer", source_order=0)
    graph.add_node("transform_customer", source_order=1)
    graph.add_node("load.customer/v1", source_order=2)
    graph.add_edge("extract customer", "transform_customer")
    graph.add_edge("transform_customer", "load.customer/v1")
    return graph


def test_horizontal_output_uses_lr() -> None:
    text = MermaidRenderer().render(
        graph_with_edges(),
        orientation="horizontal",
        metadata=metadata(),
    )

    assert "flowchart LR" in text


def test_vertical_output_uses_td() -> None:
    text = MermaidRenderer().render(
        graph_with_edges(),
        orientation="vertical",
        metadata=metadata("vertical"),
    )

    assert "flowchart TD" in text


def test_safe_internal_ids_and_canonical_labels() -> None:
    text = MermaidRenderer().render(
        graph_with_edges(),
        orientation="horizontal",
        metadata=metadata(),
    )

    assert 'dv_0["extract customer"]' in text
    assert 'dv_1["transform_customer"]' in text
    assert 'dv_2["load.customer/v1"]' in text
    assert "extract customer -->" not in text


def test_quotes_and_backslashes_are_escaped() -> None:
    graph = nx.DiGraph()
    graph.add_node('extract "orders" \\ raw', source_order=0)

    text = MermaidRenderer().render(
        graph,
        orientation="horizontal",
        metadata=metadata(),
    )

    assert 'dv_0["extract \\"orders\\" \\\\ raw"]' in text


def test_unsupported_label_failure() -> None:
    graph = nx.DiGraph()
    graph.add_node("bad\nlabel", source_order=0)

    with pytest.raises(RenderError):
        MermaidRenderer().render(graph, orientation="horizontal", metadata=metadata())


def test_empty_graph_output() -> None:
    text = MermaidRenderer().render(
        nx.DiGraph(),
        orientation="horizontal",
        metadata=metadata(),
    )

    assert text.endswith("```\n")
    assert "flowchart LR\n```" in text


def test_isolated_nodes_and_disconnected_components_render() -> None:
    graph = nx.DiGraph()
    graph.add_node("a", source_order=0)
    graph.add_node("b", source_order=1)
    graph.add_node("c", source_order=2)
    graph.add_edge("a", "b")

    text = MermaidRenderer().render(
        graph,
        orientation="horizontal",
        metadata=metadata(),
    )

    assert 'dv_2["c"]' in text
    assert "dv_0 --> dv_1" in text


def test_deterministic_spacing_and_one_trailing_newline() -> None:
    text = MermaidRenderer().render(
        graph_with_edges(),
        orientation="horizontal",
        metadata=metadata(),
    )

    assert "\n\n    dv_0 --> dv_1" in text
    assert text.endswith("\n")
    assert not text.endswith("\n\n")


def test_source_order_tie_breaker_and_upstream_before_downstream() -> None:
    graph = nx.DiGraph()
    graph.add_node("root_b", source_order=1)
    graph.add_node("root_a", source_order=0)
    graph.add_node("merge", source_order=2)
    graph.add_edge("root_b", "merge")
    graph.add_edge("root_a", "merge")

    text = MermaidRenderer().render(
        graph,
        orientation="horizontal",
        metadata=metadata(),
    )

    assert text.index('dv_0["root_a"]') < text.index('dv_1["root_b"]')
    assert text.index('dv_2["merge"]') < text.index("dv_0 --> dv_2")


def test_invalid_renderer_orientation_fails() -> None:
    with pytest.raises(RenderError):
        MermaidRenderer().render(nx.DiGraph(), orientation="bad", metadata=metadata())
