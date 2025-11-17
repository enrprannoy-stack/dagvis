"""Simple script to generate a standalone HTML file from a DAG JSON configuration."""

import json
from pathlib import Path


def read_file_content(file_path: Path) -> str:
    """Read file content."""
    with open(file_path, 'r', encoding='utf-8') as f:
        return f.read()


def generate_standalone_html(config_path: Path, output_path: Path = None) -> None:
    """
    Generate a standalone HTML file from a DAG JSON configuration.
    
    Args:
        config_path: Path to the JSON configuration file
        output_path: Path where to save the HTML file (default: same name as config with .html extension)
    """
    # Load and parse the config
    with open(config_path, 'r', encoding='utf-8') as f:
        config_data = json.load(f)
    
    # Parse the pipeline structure
    app_name = config_data.get("app_name", "unnamed_pipeline")
    steps = []
    
    for stage in ["extract", "transform", "load"]:
        stage_data = config_data.get(stage, {})
        for step_id, step_def in stage_data.items():
            step = {
                "id": step_id,
                "stage": stage,
                "module": step_def.get("module", ""),
                "method": step_def.get("method", ""),
                "input_params": step_def.get("input_params", {}),
                "depends_on": step_def.get("depends_on", [])
            }
            steps.append(step)
    
    # Read CSS and JS files
    css_path = Path(__file__).parent / "etl_dag_viz" / "static" / "css" / "style.css"
    js_path = Path(__file__).parent / "etl_dag_viz" / "static" / "js" / "dagRenderer.js"
    
    css_content = read_file_content(css_path)
    js_content = read_file_content(js_path)
    
    # Modify JS to use embedded data instead of fetching from API
    import re
    # Replace the fetch call with embedded data using regex
    js_content_modified = re.sub(
        r"// Fetch DAG data from API.*?dagData = await response\.json\(\);",
        "// Use embedded DAG data\n        dagData = window.embeddedDagData;",
        js_content,
        flags=re.DOTALL
    )
    
    # Generate HTML
    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ETL DAG Visualizer - {app_name}</title>
    <style>
{css_content}
    </style>
</head>
<body>
    <div class="container">
        <header class="header">
            <h1 class="app-name">{app_name}</h1>
            <p class="subtitle">Declarative ETL DAG</p>
        </header>
        
        <div class="visualization-container">
            <svg id="dag-svg" class="dag-svg"></svg>
        </div>
        
        <div id="detail-panel" class="detail-panel hidden">
            <div class="detail-header">
                <h2>Step Details</h2>
                <button id="close-detail" class="close-btn" aria-label="Close">×</button>
            </div>
            <div id="detail-content" class="detail-content"></div>
        </div>
    </div>
    
    <script>
        // Embed DAG data
        window.embeddedDagData = {json.dumps({"app_name": app_name, "steps": steps}, indent=8)};
    </script>
    <script>
{js_content_modified}
    </script>
</body>
</html>"""
    
    # Determine output path
    if output_path is None:
        output_path = config_path.parent / f"{config_path.stem}.html"
    
    # Write HTML file
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(html)
    
    print(f"✅ Generated standalone HTML file: {output_path}")
    print(f"   Open it in your browser to view the DAG visualization!")


if __name__ == "__main__":
    # Default to example_dag.json
    config_file = Path("src/example_dag.json")
    
    if not config_file.exists():
        print(f"Error: Config file not found at {config_file}")
        print("Usage: python generate_html.py [path/to/config.json]")
        exit(1)
    
    generate_standalone_html(config_file)

