"""Build validated NetworkX graphs from dictionary-like input."""

from collections.abc import Mapping, Sequence
from typing import Any

import networkx as nx

from dagvista.config import EdgeConfig, NodeConfig
from dagvista.exceptions import (
    CycleDetectedError,
    InvalidEdgeValueError,
    InvalidNodeCollectionError,
    InvalidNodeError,
)
from dagvista.graph.models import ExtractedNode, PendingEdge
from dagvista.paths.resolver import PathResolver
from dagvista.validation.default import DefaultGraphValidator
from dagvista.validation.protocols import GraphValidator

ScalarId = str | int | float | bool


class GraphBuilder:
    """Build a validated ``networkx.DiGraph`` from DagVista configuration."""

    def __init__(
        self,
        *,
        data: Mapping[str, Any] | Sequence[Mapping[str, Any]],
        node_config: NodeConfig,
        edge_config: EdgeConfig,
        validator: GraphValidator | None = None,
        path_resolver: PathResolver | None = None,
    ) -> None:
        self._data = data
        self._node_config = node_config
        self._edge_config = edge_config
        self._validator = validator or DefaultGraphValidator()
        self._path_resolver = path_resolver or PathResolver()

    def to_graph(self) -> nx.DiGraph:
        """Return a fully validated graph or raise a DagVista exception."""
        collection = self._path_resolver.resolve(self._data, self._node_config.path)
        source_nodes = self._extract_nodes(collection)
        pending_edges = self._extract_edges(source_nodes)
        self._validator.validate_source(nodes=source_nodes, edges=pending_edges)

        graph = nx.DiGraph()
        for node in source_nodes:
            graph.add_node(
                node.node_id,
                metadata=dict(node.mapping),
                source_order=node.source_order,
            )
        for edge in pending_edges:
            graph.add_edge(edge.upstream_id, edge.downstream_id)

        self._validator.validate_graph(graph)
        return graph

    def _extract_nodes(self, collection: Any) -> list[ExtractedNode]:
        if isinstance(collection, Mapping):
            return self._extract_mapping_nodes(collection)

        if _is_supported_sequence(collection):
            return self._extract_sequence_nodes(collection)

        raise InvalidNodeCollectionError(
            "Node collection must resolve to a mapping of mapping values or "
            f"a sequence of mappings. Received '{type(collection).__name__}'."
        )

    def _extract_sequence_nodes(self, collection: Sequence[Any]) -> list[ExtractedNode]:
        if self._node_config.path_id is None:
            raise InvalidNodeCollectionError(
                "List-shaped node collections require path_id. Configure "
                "nodes(path_id='...') or use a dictionary-shaped collection."
            )

        nodes: list[ExtractedNode] = []
        for index, item in enumerate(collection):
            if not isinstance(item, Mapping):
                raise InvalidNodeError(
                    f"Node at index {index} must be a mapping. Received "
                    f"'{type(item).__name__}'."
                )
            raw_id = self._path_resolver.resolve(item, self._node_config.path_id)
            nodes.append(
                ExtractedNode(
                    node_id=_normalize_id(raw_id, context=f"node at index {index}"),
                    mapping=item,
                    source_order=index,
                    source_label=f"index {index}",
                )
            )
        return nodes

    def _extract_mapping_nodes(
        self, collection: Mapping[Any, Any]
    ) -> list[ExtractedNode]:
        nodes: list[ExtractedNode] = []
        for index, (key, value) in enumerate(collection.items()):
            if not isinstance(value, Mapping):
                raise InvalidNodeError(
                    f"Node value for key '{key}' must be a mapping. Received "
                    f"'{type(value).__name__}'."
                )
            raw_id = (
                self._path_resolver.resolve(value, self._node_config.path_id)
                if self._node_config.path_id is not None
                else key
            )
            nodes.append(
                ExtractedNode(
                    node_id=_normalize_id(raw_id, context=f"node key '{key}'"),
                    mapping=value,
                    source_order=index,
                    source_label=f"key '{key}'",
                )
            )
        return nodes

    def _extract_edges(self, nodes: list[ExtractedNode]) -> list[PendingEdge]:
        edges: list[PendingEdge] = []
        seen_pairs: set[tuple[str, str]] = set()
        for node in nodes:
            found, raw_references = self._path_resolver.try_resolve(
                node.mapping,
                self._edge_config.path,
            )
            if not found:
                continue
            if not isinstance(raw_references, list):
                raise InvalidEdgeValueError(
                    f"Edge path '{self._edge_config.path}' for node "
                    f"'{node.node_id}' must resolve to a list. Received "
                    f"'{type(raw_references).__name__}'."
                )

            for reference in raw_references:
                upstream_id = _normalize_id(
                    reference,
                    context=(
                        f"edge reference at path '{self._edge_config.path}' "
                        f"for node '{node.node_id}'"
                    ),
                    exception_type=InvalidEdgeValueError,
                )
                if upstream_id == node.node_id:
                    raise CycleDetectedError(
                        f"Node '{node.node_id}' references itself.\n"
                        "A DAG cannot contain self-loops."
                    )
                pair = (upstream_id, node.node_id)
                if pair not in seen_pairs:
                    edges.append(
                        PendingEdge(
                            upstream_id=upstream_id,
                            downstream_id=node.node_id,
                            downstream_source_label=node.source_label,
                        )
                    )
                    seen_pairs.add(pair)
        return edges


def _is_supported_sequence(value: Any) -> bool:
    return isinstance(value, Sequence) and not isinstance(
        value,
        str | bytes | bytearray,
    )


def _normalize_id(
    value: Any,
    *,
    context: str,
    exception_type: type[Exception] = InvalidNodeError,
) -> str:
    if isinstance(value, str | int | float | bool):
        return str(value)
    raise exception_type(
        f"Unsupported ID value for {context}. Expected string, integer, float, "
        f"or boolean. Received '{type(value).__name__}'."
    )
