from datetime import datetime, timezone
from pathlib import Path

import networkx as nx
import pytest

from dagvista.clock import SystemClock
from dagvista.config import EdgeConfig, NodeConfig
from dagvista.exceptions import FileWriteError
from dagvista.io.writer import FileWriter
from dagvista.render_metadata import RenderMetadataFactory


class FixedClock:
    def now(self) -> datetime:
        return datetime(2026, 7, 5, 15, 10, tzinfo=timezone.utc)


def test_metadata_factory_uses_fixed_clock_and_root_path() -> None:
    graph = nx.DiGraph()
    graph.add_node("extract")

    metadata = RenderMetadataFactory(clock=FixedClock()).create(
        graph=graph,
        node_config=NodeConfig(path=None, path_id=None),
        edge_config=EdgeConfig(path="depends_on"),
        orientation="horizontal",
    )

    assert metadata.generated_at.isoformat() == "2026-07-05T15:10:00+00:00"
    assert metadata.node_path is None
    assert metadata.edge_path == "depends_on"
    assert metadata.node_count == 1
    assert metadata.edge_count == 0
    assert metadata.orientation == "horizontal"
    assert metadata.generator_version == "0.1.0"


def test_system_clock_returns_timezone_aware_datetime() -> None:
    assert SystemClock().now().tzinfo is not None


def test_file_writer_creates_parent_overwrites_and_returns_path(tmp_path: Path) -> None:
    destination = tmp_path / "nested" / "out.md"

    result = FileWriter().write("first\n", destination)
    FileWriter().write("second\n", destination)

    assert result == destination
    assert destination.read_text(encoding="utf-8") == "second\n"


def test_file_writer_writes_utf8(tmp_path: Path) -> None:
    destination = tmp_path / "utf8.md"

    FileWriter().write('```mermaid\nflowchart LR\n    dv_0["cafe"]\n```\n', destination)

    assert destination.read_text(encoding="utf-8").endswith("```\n")


def test_file_writer_wraps_os_errors(tmp_path: Path) -> None:
    with pytest.raises(FileWriteError) as exc_info:
        FileWriter().write("content", tmp_path)

    assert isinstance(exc_info.value.__cause__, OSError)
