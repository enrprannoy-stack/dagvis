"""Load and parse ETL pipeline configuration from JSON files."""

import json
from pathlib import Path
from typing import Dict, Any

from .models import Pipeline, Step


def load_pipeline_config(config_path: str | Path) -> Dict[str, Any]:
    """
    Load the raw JSON configuration from a file.
    
    Args:
        config_path: Path to the JSON configuration file
        
    Returns:
        Dictionary containing the parsed JSON configuration
        
    Raises:
        FileNotFoundError: If the config file doesn't exist
        json.JSONDecodeError: If the file contains invalid JSON
    """
    config_path = Path(config_path)
    if not config_path.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")
    
    with open(config_path, 'r', encoding='utf-8') as f:
        return json.load(f)


def parse_pipeline(config_data: Dict[str, Any]) -> Pipeline:
    """
    Parse raw configuration data into a Pipeline model.
    
    Args:
        config_data: Raw dictionary from JSON configuration
        
    Returns:
        Pipeline model with all steps properly structured
        
    Raises:
        ValueError: If the configuration structure is invalid
    """
    app_name = config_data.get("app_name", "unnamed_pipeline")
    steps: list[Step] = []
    
    # Process each stage
    for stage in ["extract", "transform", "load"]:
        stage_data = config_data.get(stage, {})
        if not isinstance(stage_data, dict):
            raise ValueError(f"Invalid structure for stage '{stage}': expected dict, got {type(stage_data)}")
        
        # Process each step in the stage
        for step_id, step_def in stage_data.items():
            if not isinstance(step_def, dict):
                raise ValueError(f"Invalid step definition for '{step_id}': expected dict, got {type(step_def)}")
            
            step = Step(
                id=step_id,
                stage=stage,
                module=step_def.get("module", ""),
                method=step_def.get("method", ""),
                input_params=step_def.get("input_params", {}),
                depends_on=step_def.get("depends_on", [])
            )
            steps.append(step)
    
    return Pipeline(app_name=app_name, steps=steps)


def load_and_parse_pipeline(config_path: str | Path) -> Pipeline:
    """
    Convenience function to load and parse a pipeline configuration.
    
    Args:
        config_path: Path to the JSON configuration file
        
    Returns:
        Pipeline model with all steps properly structured
    """
    config_data = load_pipeline_config(config_path)
    return parse_pipeline(config_data)

