"""Simple dot-separated mapping path resolution."""

from collections.abc import Mapping
from typing import Any

from dagvista.exceptions import PathResolutionError


class PathResolver:
    """Resolve simple dot-separated paths through nested mappings."""

    def resolve(self, data: Any, path: str | None) -> Any:
        """Resolve *path* from *data*.

        ``None`` returns the input unchanged. Empty strings are rejected by API
        configuration validation before resolution.
        """
        if path is None:
            return data

        current = data
        prefix: list[str] = []
        for segment in path.split("."):
            if not isinstance(current, Mapping):
                resolved = ".".join(prefix) if prefix else "<root>"
                raise PathResolutionError(
                    f"Could not resolve path '{path}'. Segment '{segment}' "
                    f"requires a mapping after '{resolved}', but received "
                    f"'{type(current).__name__}'."
                )
            if segment not in current:
                resolved = ".".join(prefix) if prefix else "<root>"
                raise PathResolutionError(
                    f"Could not resolve path '{path}'. Segment '{segment}' "
                    f"was not found after '{resolved}'."
                )
            current = current[segment]
            prefix.append(segment)
        return current

    def try_resolve(self, data: Any, path: str) -> tuple[bool, Any]:
        """Resolve an optional node-relative path.

        Missing fields mean no edge references in v0.1. Other resolution
        failures, such as traversing into a non-mapping intermediate value,
        remain errors.
        """
        try:
            return True, self.resolve(data, path)
        except PathResolutionError:
            if _is_missing_leaf(data, path):
                return False, None
            raise


def _is_missing_leaf(data: Any, path: str) -> bool:
    segments = path.split(".")
    current = data
    for segment in segments[:-1]:
        if not isinstance(current, Mapping) or segment not in current:
            return False
        current = current[segment]
    return isinstance(current, Mapping) and segments[-1] not in current
