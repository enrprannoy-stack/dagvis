"""Data models for the ETL DAG structure."""

from typing import Literal
from pydantic import BaseModel, Field


class Step(BaseModel):
    """Represents a single step in the ETL pipeline."""
    
    id: str = Field(..., description="Unique identifier for the step")
    stage: Literal["extract", "transform", "load"] = Field(..., description="Stage of the pipeline")
    module: str = Field(..., description="Python module containing the step logic")
    method: str = Field(..., description="Method name to call within the module")
    input_params: dict = Field(default_factory=dict, description="Input parameters for the step")
    depends_on: list[str] = Field(default_factory=list, description="List of step IDs this step depends on")
    
    class Config:
        json_schema_extra = {
            "example": {
                "id": "read_source_1",
                "stage": "extract",
                "module": "extractors.file_reader",
                "method": "read_csv_batch",
                "input_params": {"source_path": "s3://bucket/raw/data/"},
                "depends_on": []
            }
        }


class Pipeline(BaseModel):
    """Represents the complete ETL pipeline configuration."""
    
    app_name: str = Field(..., description="Name of the application/pipeline")
    steps: list[Step] = Field(..., description="List of all steps in the pipeline")
    
    class Config:
        json_schema_extra = {
            "example": {
                "app_name": "customer_onboarding_pipeline",
                "steps": []
            }
        }

