"""UTF-8 file writing for rendered output."""

from pathlib import Path

from dagvista.exceptions import FileWriteError


class FileWriter:
    """Write rendered content to disk."""

    def write(self, content: str, destination: Path) -> Path:
        """Write content as UTF-8, creating parents and overwriting files."""
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            destination.write_text(content, encoding="utf-8", newline="\n")
        except OSError as exc:
            raise FileWriteError(
                f"Could not write DagVista output to '{destination}'. "
                f"Original error: {exc}"
            ) from exc
        return destination
