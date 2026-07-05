"""Immutable internal configuration models."""

from dataclasses import dataclass


@dataclass(frozen=True)
class NodeConfig:
    """Node extraction configuration."""

    path: str | None
    path_id: str | None


@dataclass(frozen=True)
class EdgeConfig:
    """Edge extraction configuration."""

    path: str
