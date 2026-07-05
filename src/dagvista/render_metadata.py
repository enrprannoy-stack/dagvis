"""Render metadata models and factory."""

from dataclasses import dataclass
from datetime import datetime

import networkx as nx

from dagvista.clock import Clock, SystemClock
from dagvista.config import EdgeConfig, NodeConfig


@dataclass(frozen=True)
class RenderMetadata:
    """Metadata included in generated Markdown."""

    generator: str
    generator_version: str
    generated_at: datetime
    node_path: str | None
    edge_path: str
    node_count: int
    edge_count: int
    orientation: str


class RenderMetadataFactory:
    """Creates immutable render metadata."""

    def __init__(
        self,
        *,
        clock: Clock | None = None,
        generator: str = "DagVista",
        generator_version: str = "0.1.0",
    ) -> None:
        self._clock = clock or SystemClock()
        self._generator = generator
        self._generator_version = generator_version

    def create(
        self,
        *,
        graph: nx.DiGraph,
        node_config: NodeConfig,
        edge_config: EdgeConfig,
        orientation: str,
    ) -> RenderMetadata:
        """Create metadata for a graph render."""
        return RenderMetadata(
            generator=self._generator,
            generator_version=self._generator_version,
            generated_at=self._clock.now(),
            node_path=node_config.path,
            edge_path=edge_config.path,
            node_count=graph.number_of_nodes(),
            edge_count=graph.number_of_edges(),
            orientation=orientation,
        )
