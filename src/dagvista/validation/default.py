"""Default DagVista graph validator."""

import networkx as nx

from dagvista.exceptions import (
    CycleDetectedError,
    DuplicateNodeIdError,
    MissingNodeReferenceError,
)
from dagvista.graph.models import ExtractedNode, PendingEdge


class DefaultGraphValidator:
    """Default source and graph validator for v0.1."""

    def validate_source(
        self,
        *,
        nodes: list[ExtractedNode],
        edges: list[PendingEdge],
    ) -> None:
        """Validate duplicate IDs and edge references."""
        seen: set[str] = set()
        for node in nodes:
            if node.node_id in seen:
                raise DuplicateNodeIdError(
                    f"Duplicate canonical node ID '{node.node_id}' found. "
                    "Canonical node IDs must be unique."
                )
            seen.add(node.node_id)

        for edge in edges:
            if edge.upstream_id not in seen:
                available = _format_available_ids(seen)
                raise MissingNodeReferenceError(
                    f"Node '{edge.downstream_id}' references unknown node "
                    f"'{edge.upstream_id}'. Available node IDs: {available}."
                )

    def validate_graph(self, graph: nx.DiGraph) -> None:
        """Validate that the graph is directed and acyclic."""
        if not graph.is_directed():
            raise CycleDetectedError("DagVista requires a directed graph.")

        self_loops = list(nx.selfloop_edges(graph))
        if self_loops:
            node_id, _ = self_loops[0]
            raise CycleDetectedError(
                f"Node '{node_id}' references itself.\nA DAG cannot contain self-loops."
            )

        try:
            cycle = nx.find_cycle(graph, orientation="original")
        except nx.NetworkXNoCycle:
            return

        cycle_nodes = [str(edge[0]) for edge in cycle]
        if cycle:
            cycle_nodes.append(str(cycle[0][0]))
        raise CycleDetectedError(
            "The graph contains a cycle and cannot be rendered as a DAG.\n\n"
            f"Cycle:\n{' -> '.join(cycle_nodes)}"
        )


def _format_available_ids(ids: set[str], *, limit: int = 10) -> str:
    ordered = sorted(ids)
    if len(ordered) <= limit:
        return repr(ordered)
    visible = ordered[:limit]
    return f"{visible!r} ... and {len(ordered) - limit} more"
