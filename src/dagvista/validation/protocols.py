"""Validation protocols."""

from typing import Protocol

import networkx as nx

from dagvista.graph.models import ExtractedNode, PendingEdge


class GraphValidator(Protocol):
    """Validates extracted graph source and final NetworkX graph."""

    def validate_source(
        self,
        *,
        nodes: list[ExtractedNode],
        edges: list[PendingEdge],
    ) -> None:
        """Validate extracted nodes and edge references."""
        ...

    def validate_graph(self, graph: nx.DiGraph) -> None:
        """Validate final graph semantics."""
        ...
