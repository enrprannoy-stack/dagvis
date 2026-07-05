"""Internal graph extraction models."""

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ExtractedNode:
    """A source node with its canonical DagVista ID."""

    node_id: str
    mapping: Mapping[str, Any]
    source_order: int
    source_label: str


@dataclass(frozen=True)
class PendingEdge:
    """A node-relative upstream reference before graph insertion."""

    upstream_id: str
    downstream_id: str
    downstream_source_label: str
