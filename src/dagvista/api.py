"""Public DagVista fluent API."""

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from dagvista.config import EdgeConfig, NodeConfig
from dagvista.exceptions import (
    ConfigurationError,
    InvalidCallOrderError,
    InvalidNodeCollectionError,
    InvalidPathConfigurationError,
)
from dagvista.graph.builder import GraphBuilder
from dagvista.io.writer import FileWriter
from dagvista.render_metadata import RenderMetadataFactory
from dagvista.renderers.mermaid import MermaidRenderer

_VALID_ORIENTATIONS = {"horizontal", "vertical"}


class DagVista:
    """Map dictionary-like structured data into a validated DAG.

    The original input object is retained by reference. DagVista rebuilds and
    revalidates the graph each time :meth:`to_mermaid` is called, so mutations
    made before rendering are reflected in the output.
    """

    def __init__(
        self,
        data: Mapping[str, Any] | Sequence[Mapping[str, Any]],
    ) -> None:
        """Store source data by reference."""
        if not isinstance(data, Mapping) and not _is_supported_sequence(data):
            raise InvalidNodeCollectionError(
                "DagVista data must be a mapping or a sequence of mappings. "
                f"Received '{type(data).__name__}'."
            )
        self._data = data
        self._node_config: NodeConfig | None = None
        self._edge_config: EdgeConfig | None = None
        self._renderer = MermaidRenderer()
        self._writer = FileWriter()
        self._metadata_factory = RenderMetadataFactory()

    def nodes(
        self,
        *,
        path: str | None = None,
        path_id: str | None = None,
    ) -> "DagVista":
        """Configure where nodes live and how canonical IDs are extracted."""
        if self._node_config is not None:
            raise ConfigurationError(
                "nodes() may only be called once. Create a new DagVista "
                "instance to use different node configuration."
            )
        _validate_optional_path(path, method="nodes", argument="path")
        _validate_optional_path(path_id, method="nodes", argument="path_id")
        self._node_config = NodeConfig(path=path, path_id=path_id)
        return self

    def edges(
        self,
        *,
        path: str,
    ) -> "DagVista":
        """Configure the node-relative upstream edge-reference path."""
        if self._node_config is None:
            raise InvalidCallOrderError(
                "edges() must be called after nodes(). Required order: "
                "DagVista(data).nodes(...).edges(...)."
            )
        if self._edge_config is not None:
            raise ConfigurationError(
                "edges() may only be called once. Create a new DagVista "
                "instance to use different edge configuration."
            )
        _validate_required_path(path, method="edges", argument="path")
        self._edge_config = EdgeConfig(path=path)
        return self

    def to_mermaid(
        self,
        destination: str | Path,
        *,
        orientation: str = "horizontal",
    ) -> Path:
        """Build, validate, render, and write Mermaid Markdown."""
        if orientation not in _VALID_ORIENTATIONS:
            raise InvalidPathConfigurationError(
                "orientation must be 'horizontal' or 'vertical'. "
                f"Received '{orientation}'."
            )
        if self._node_config is None or self._edge_config is None:
            raise InvalidCallOrderError(
                "to_mermaid() requires nodes() and edges() configuration first. "
                "Required order: DagVista(data).nodes(...).edges(...).to_mermaid(...)."
            )

        graph = GraphBuilder(
            data=self._data,
            node_config=self._node_config,
            edge_config=self._edge_config,
        ).to_graph()
        metadata = self._metadata_factory.create(
            graph=graph,
            node_config=self._node_config,
            edge_config=self._edge_config,
            orientation=orientation,
        )
        content = self._renderer.render(
            graph,
            orientation=orientation,
            metadata=metadata,
        )
        return self._writer.write(content, Path(destination))


def _validate_optional_path(
    value: str | None,
    *,
    method: str,
    argument: str,
) -> None:
    if value is not None:
        _validate_required_path(value, method=method, argument=argument)


def _validate_required_path(value: str, *, method: str, argument: str) -> None:
    if not isinstance(value, str) or value == "":
        raise InvalidPathConfigurationError(
            f"{method}() argument '{argument}' must be a non-empty string."
        )
    if any(segment == "" for segment in value.split(".")):
        raise InvalidPathConfigurationError(
            f"{method}() argument '{argument}' must use non-empty dot-separated "
            f"segments. Received '{value}'."
        )
    unsupported_markers = ("[", "]", "*")
    if any(marker in value for marker in unsupported_markers):
        raise InvalidPathConfigurationError(
            f"{method}() argument '{argument}' must use simple dot-separated "
            "mapping paths only."
        )


def _is_supported_sequence(value: Any) -> bool:
    return isinstance(value, Sequence) and not isinstance(
        value,
        str | bytes | bytearray,
    )
