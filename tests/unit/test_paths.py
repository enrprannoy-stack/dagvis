import pytest

from dagvista.exceptions import PathResolutionError
from dagvista.paths.resolver import PathResolver


def test_resolve_root_path_returns_input() -> None:
    data = {"pipeline": {}}

    assert PathResolver().resolve(data, None) is data


def test_resolve_one_segment_path() -> None:
    assert PathResolver().resolve({"steps": []}, "steps") == []


def test_resolve_nested_path() -> None:
    data = {"pipeline": {"steps": [{"name": "extract"}]}}

    assert PathResolver().resolve(data, "pipeline.steps") == [{"name": "extract"}]


def test_resolve_nested_path_id() -> None:
    data = {"metadata": {"name": "extract"}}

    assert PathResolver().resolve(data, "metadata.name") == "extract"


def test_missing_path_reports_segment_and_prefix() -> None:
    with pytest.raises(PathResolutionError, match=r"Segment 'steps'.*'<root>'"):
        PathResolver().resolve({}, "steps")


def test_failing_intermediate_segment_reports_type() -> None:
    with pytest.raises(PathResolutionError, match="requires a mapping"):
        PathResolver().resolve({"pipeline": []}, "pipeline.steps")


def test_try_resolve_missing_leaf_reports_absent() -> None:
    found, value = PathResolver().try_resolve({"name": "extract"}, "depends_on")

    assert found is False
    assert value is None


def test_try_resolve_non_mapping_intermediate_still_fails() -> None:
    with pytest.raises(PathResolutionError):
        PathResolver().try_resolve({"metadata": "bad"}, "metadata.depends_on")


def test_dotted_keys_are_not_treated_as_literal_segments() -> None:
    with pytest.raises(PathResolutionError):
        PathResolver().resolve({"pipeline.steps": []}, "pipeline.steps")
