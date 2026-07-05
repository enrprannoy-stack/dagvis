"""Domain-specific exceptions for DagVista."""


class DagVistaError(Exception):
    """Base exception for all DagVista errors."""


class ConfigurationError(DagVistaError):
    """Raised when the fluent API is configured incorrectly."""


class InvalidCallOrderError(ConfigurationError):
    """Raised when methods are called in an invalid order."""


class InvalidPathConfigurationError(ConfigurationError):
    """Raised when a configured path is invalid."""


class PathResolutionError(DagVistaError):
    """Raised when a configured path cannot be resolved."""


class GraphBuildError(DagVistaError):
    """Raised when source data cannot be converted into a graph."""


class InvalidNodeCollectionError(GraphBuildError):
    """Raised when the resolved node collection has an unsupported shape."""


class InvalidNodeError(GraphBuildError):
    """Raised when a node item or node ID is invalid."""


class DuplicateNodeIdError(GraphBuildError):
    """Raised when two source nodes resolve to the same canonical ID."""


class InvalidEdgeValueError(GraphBuildError):
    """Raised when an edge field is present but invalid."""


class MissingNodeReferenceError(GraphBuildError):
    """Raised when an edge references an unknown canonical node ID."""


class CycleDetectedError(DagVistaError):
    """Raised when the graph contains a cycle."""


class RenderError(DagVistaError):
    """Raised when Mermaid Markdown cannot be rendered safely."""


class FileWriteError(DagVistaError):
    """Raised when output cannot be written to disk."""
