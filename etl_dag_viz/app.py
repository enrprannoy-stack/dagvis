"""FastAPI application for serving the ETL DAG visualizer."""

from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from .config_loader import load_and_parse_pipeline
from .models import Pipeline


def create_app(config_path: str | Path) -> FastAPI:
    """
    Create and configure the FastAPI application.
    
    Args:
        config_path: Path to the JSON configuration file
        
    Returns:
        Configured FastAPI application instance
    """
    app = FastAPI(
        title="ETL DAG Visualizer",
        description="Visualize declarative ETL pipeline configurations",
        version="0.1.0"
    )
    
    # Load the pipeline configuration
    try:
        pipeline = load_and_parse_pipeline(config_path)
    except Exception as e:
        raise RuntimeError(f"Failed to load pipeline configuration: {e}")
    
    # Mount static files directory
    static_dir = Path(__file__).parent / "static"
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=static_dir), name="static")
    
    @app.get("/", response_class=HTMLResponse)
    async def index():
        """Serve the main visualization page."""
        template_path = Path(__file__).parent / "templates" / "index.html"
        if not template_path.exists():
            raise HTTPException(status_code=500, detail="Template file not found")
        
        with open(template_path, 'r', encoding='utf-8') as f:
            html_content = f.read()
        
        # Inject app_name into the template
        html_content = html_content.replace("{{APP_NAME}}", pipeline.app_name)
        
        return HTMLResponse(content=html_content)
    
    @app.get("/api/dag")
    async def get_dag() -> dict:
        """
        API endpoint that returns the DAG structure as JSON.
        
        Returns:
            Dictionary containing app_name and steps list
        """
        return {
            "app_name": pipeline.app_name,
            "steps": [step.model_dump() for step in pipeline.steps]
        }
    
    return app


def main():
    """Main entry point for running the development server."""
    import uvicorn
    
    # Default to example_dag.json in the src directory
    default_config = Path(__file__).parent.parent / "src" / "example_dag.json"
    
    if not default_config.exists():
        print(f"Warning: Default config not found at {default_config}")
        print("Please provide a valid config path.")
        return
    
    app = create_app(default_config)
    
    # Run on port 8000 (FastAPI default)
    print(f"Starting ETL DAG Visualizer...")
    print(f"Open http://localhost:8000 in your browser")
    uvicorn.run(app, host="0.0.0.0", port=8000)


if __name__ == "__main__":
    main()

