"""Tests for the FastAPI application."""

import pytest
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from fastapi.testclient import TestClient

from etl_dag_viz.app import create_app


@pytest.fixture
def sample_config_file():
    """Create a temporary config file for testing."""
    config_data = {
        "app_name": "test_pipeline",
        "extract": {
            "read_source_1": {
                "module": "extractors.file_reader",
                "method": "read_csv_batch",
                "input_params": {
                    "source_path": "s3://bucket/raw/data/",
                    "file_pattern": "*.csv"
                },
                "depends_on": []
            },
            "validate_schema_1": {
                "module": "extractors.schema_validator",
                "method": "validate",
                "input_params": {
                    "schema_path": "configs/schemas/source_schema.json"
                },
                "depends_on": ["read_source_1"]
            }
        },
        "transform": {
            "clean_data_1": {
                "module": "transformers.cleaning",
                "method": "clean_records",
                "input_params": {
                    "drop_null_threshold": 0.3,
                    "rename_columns": True
                },
                "depends_on": ["validate_schema_1"]
            }
        },
        "load": {
            "write_target_1": {
                "module": "loaders.target_writer",
                "method": "write",
                "input_params": {
                    "mode": "overwrite"
                },
                "depends_on": ["clean_data_1"]
            }
        }
    }
    
    with NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(config_data, f)
        temp_path = Path(f.name)
    
    yield temp_path
    
    # Cleanup
    if temp_path.exists():
        temp_path.unlink()


@pytest.fixture
def client(sample_config_file):
    """Create a test client for the FastAPI app."""
    app = create_app(sample_config_file)
    return TestClient(app)


class TestAppEndpoints:
    """Test cases for API endpoints."""
    
    def test_index_endpoint(self, client):
        """Test the index endpoint returns HTML."""
        response = client.get("/")
        
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]
        assert "test_pipeline" in response.text
        assert "ETL DAG Visualizer" in response.text or "dag" in response.text.lower()
    
    def test_api_dag_endpoint(self, client):
        """Test the /api/dag endpoint returns correct JSON."""
        response = client.get("/api/dag")
        
        assert response.status_code == 200
        assert response.headers["content-type"] == "application/json"
        
        data = response.json()
        
        assert "app_name" in data
        assert data["app_name"] == "test_pipeline"
        assert "steps" in data
        assert isinstance(data["steps"], list)
        assert len(data["steps"]) == 4
        
        # Check step structure
        step = data["steps"][0]
        assert "id" in step
        assert "stage" in step
        assert "module" in step
        assert "method" in step
        assert "input_params" in step
        assert "depends_on" in step
    
    def test_api_dag_steps_ordering(self, client):
        """Test that steps are properly ordered."""
        response = client.get("/api/dag")
        data = response.json()
        
        steps = data["steps"]
        
        # Check that we have steps from all stages
        stages = {step["stage"] for step in steps}
        assert stages == {"extract", "transform", "load"}
        
        # Check dependencies
        step_dict = {step["id"]: step for step in steps}
        assert "read_source_1" in step_dict
        assert "validate_schema_1" in step_dict
        assert step_dict["validate_schema_1"]["depends_on"] == ["read_source_1"]
    
    def test_api_dag_step_details(self, client):
        """Test that step details are complete."""
        response = client.get("/api/dag")
        data = response.json()
        
        step = next(s for s in data["steps"] if s["id"] == "read_source_1")
        
        assert step["stage"] == "extract"
        assert step["module"] == "extractors.file_reader"
        assert step["method"] == "read_csv_batch"
        assert "source_path" in step["input_params"]
        assert step["input_params"]["source_path"] == "s3://bucket/raw/data/"


class TestAppCreation:
    """Test cases for app creation."""
    
    def test_create_app_with_valid_config(self, sample_config_file):
        """Test creating app with valid config."""
        app = create_app(sample_config_file)
        
        assert app is not None
        assert app.title == "ETL DAG Visualizer"
    
    def test_create_app_with_invalid_config(self):
        """Test creating app with invalid config raises error."""
        invalid_path = Path("nonexistent_config.json")
        
        with pytest.raises(RuntimeError, match="Failed to load pipeline configuration"):
            create_app(invalid_path)

