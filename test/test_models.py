"""Tests for the data models."""

import pytest
from pydantic import ValidationError

from etl_dag_viz.models import Step, Pipeline


class TestStep:
    """Test cases for the Step model."""
    
    def test_valid_step(self):
        """Test creating a valid step."""
        step = Step(
            id="test_step",
            stage="extract",
            module="extractors.test",
            method="test_method",
            input_params={"key": "value"},
            depends_on=["other_step"]
        )
        
        assert step.id == "test_step"
        assert step.stage == "extract"
        assert step.module == "extractors.test"
        assert step.method == "test_method"
        assert step.input_params == {"key": "value"}
        assert step.depends_on == ["other_step"]
    
    def test_step_defaults(self):
        """Test step with default values."""
        step = Step(
            id="test_step",
            stage="transform",
            module="transformers.test",
            method="test_method"
        )
        
        assert step.input_params == {}
        assert step.depends_on == []
    
    def test_invalid_stage(self):
        """Test that invalid stage raises ValidationError."""
        with pytest.raises(ValidationError):
            Step(
                id="test_step",
                stage="invalid_stage",
                module="test.module",
                method="test_method"
            )
    
    def test_all_stages(self):
        """Test that all valid stages work."""
        for stage in ["extract", "transform", "load"]:
            step = Step(
                id=f"test_{stage}",
                stage=stage,
                module="test.module",
                method="test_method"
            )
            assert step.stage == stage


class TestPipeline:
    """Test cases for the Pipeline model."""
    
    def test_valid_pipeline(self):
        """Test creating a valid pipeline."""
        steps = [
            Step(
                id="step1",
                stage="extract",
                module="extractors.test",
                method="test_method"
            ),
            Step(
                id="step2",
                stage="transform",
                module="transformers.test",
                method="test_method"
            )
        ]
        
        pipeline = Pipeline(app_name="test_pipeline", steps=steps)
        
        assert pipeline.app_name == "test_pipeline"
        assert len(pipeline.steps) == 2
        assert pipeline.steps[0].id == "step1"
        assert pipeline.steps[1].id == "step2"
    
    def test_empty_pipeline(self):
        """Test pipeline with no steps."""
        pipeline = Pipeline(app_name="empty_pipeline", steps=[])
        
        assert pipeline.app_name == "empty_pipeline"
        assert len(pipeline.steps) == 0

