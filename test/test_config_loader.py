"""Tests for the config loader."""

import json
import pytest
from pathlib import Path
from tempfile import NamedTemporaryFile

from etl_dag_viz.config_loader import (
    load_pipeline_config,
    parse_pipeline,
    load_and_parse_pipeline
)
from etl_dag_viz.models import Pipeline, Step


class TestLoadPipelineConfig:
    """Test cases for loading pipeline configuration."""
    
    def test_load_valid_config(self):
        """Test loading a valid JSON configuration."""
        config_data = {
            "app_name": "test_pipeline",
            "extract": {},
            "transform": {},
            "load": {}
        }
        
        with NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(config_data, f)
            temp_path = Path(f.name)
        
        try:
            loaded = load_pipeline_config(temp_path)
            assert loaded == config_data
        finally:
            temp_path.unlink()
    
    def test_load_nonexistent_file(self):
        """Test loading a non-existent file raises FileNotFoundError."""
        with pytest.raises(FileNotFoundError):
            load_pipeline_config(Path("nonexistent.json"))
    
    def test_load_invalid_json(self):
        """Test loading invalid JSON raises JSONDecodeError."""
        with NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            f.write("invalid json {")
            temp_path = Path(f.name)
        
        try:
            with pytest.raises(json.JSONDecodeError):
                load_pipeline_config(temp_path)
        finally:
            temp_path.unlink()


class TestParsePipeline:
    """Test cases for parsing pipeline configuration."""
    
    def test_parse_simple_pipeline(self):
        """Test parsing a simple pipeline configuration."""
        config_data = {
            "app_name": "test_pipeline",
            "extract": {
                "step1": {
                    "module": "extractors.test",
                    "method": "test_method",
                    "input_params": {"key": "value"},
                    "depends_on": []
                }
            },
            "transform": {},
            "load": {}
        }
        
        pipeline = parse_pipeline(config_data)
        
        assert pipeline.app_name == "test_pipeline"
        assert len(pipeline.steps) == 1
        assert pipeline.steps[0].id == "step1"
        assert pipeline.steps[0].stage == "extract"
        assert pipeline.steps[0].module == "extractors.test"
        assert pipeline.steps[0].method == "test_method"
    
    def test_parse_pipeline_with_dependencies(self):
        """Test parsing a pipeline with dependencies."""
        config_data = {
            "app_name": "test_pipeline",
            "extract": {
                "step1": {
                    "module": "extractors.test",
                    "method": "test_method",
                    "input_params": {},
                    "depends_on": []
                }
            },
            "transform": {
                "step2": {
                    "module": "transformers.test",
                    "method": "test_method",
                    "input_params": {},
                    "depends_on": ["step1"]
                }
            },
            "load": {}
        }
        
        pipeline = parse_pipeline(config_data)
        
        assert len(pipeline.steps) == 2
        step2 = next(s for s in pipeline.steps if s.id == "step2")
        assert step2.depends_on == ["step1"]
    
    def test_parse_pipeline_all_stages(self):
        """Test parsing a pipeline with steps in all stages."""
        config_data = {
            "app_name": "test_pipeline",
            "extract": {
                "e1": {
                    "module": "extractors.test",
                    "method": "test",
                    "input_params": {},
                    "depends_on": []
                }
            },
            "transform": {
                "t1": {
                    "module": "transformers.test",
                    "method": "test",
                    "input_params": {},
                    "depends_on": []
                }
            },
            "load": {
                "l1": {
                    "module": "loaders.test",
                    "method": "test",
                    "input_params": {},
                    "depends_on": []
                }
            }
        }
        
        pipeline = parse_pipeline(config_data)
        
        assert len(pipeline.steps) == 3
        stages = {step.stage for step in pipeline.steps}
        assert stages == {"extract", "transform", "load"}
    
    def test_parse_pipeline_missing_stage(self):
        """Test parsing a pipeline with missing stage (should use empty dict)."""
        config_data = {
            "app_name": "test_pipeline",
            "extract": {},
            "transform": {}
            # load is missing
        }
        
        pipeline = parse_pipeline(config_data)
        
        # Should still parse successfully with empty load stage
        assert pipeline.app_name == "test_pipeline"
        assert len([s for s in pipeline.steps if s.stage == "load"]) == 0
    
    def test_parse_pipeline_invalid_stage_type(self):
        """Test parsing a pipeline with invalid stage type."""
        config_data = {
            "app_name": "test_pipeline",
            "extract": "not a dict",
            "transform": {},
            "load": {}
        }
        
        with pytest.raises(ValueError, match="Invalid structure for stage"):
            parse_pipeline(config_data)
    
    def test_parse_pipeline_invalid_step_type(self):
        """Test parsing a pipeline with invalid step type."""
        config_data = {
            "app_name": "test_pipeline",
            "extract": {
                "step1": "not a dict"
            },
            "transform": {},
            "load": {}
        }
        
        with pytest.raises(ValueError, match="Invalid step definition"):
            parse_pipeline(config_data)


class TestLoadAndParsePipeline:
    """Test cases for the convenience function."""
    
    def test_load_and_parse(self):
        """Test loading and parsing in one call."""
        config_data = {
            "app_name": "test_pipeline",
            "extract": {
                "step1": {
                    "module": "extractors.test",
                    "method": "test_method",
                    "input_params": {},
                    "depends_on": []
                }
            },
            "transform": {},
            "load": {}
        }
        
        with NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
            json.dump(config_data, f)
            temp_path = Path(f.name)
        
        try:
            pipeline = load_and_parse_pipeline(temp_path)
            
            assert isinstance(pipeline, Pipeline)
            assert pipeline.app_name == "test_pipeline"
            assert len(pipeline.steps) == 1
        finally:
            temp_path.unlink()

