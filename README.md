# ETL DAG Visualizer

A Python-first DAG visualizer for declarative ETL pipeline configurations. This tool provides a modern, interactive web interface to visualize ETL pipelines with their dependencies, stages, and step details.

## Features

- **Three-Stage Visualization**: Clear lanes for Extract, Transform, and Load stages
- **Interactive Nodes**: Draggable nodes with smooth snap-back animation
- **Dependency Visualization**: Visual edges showing dependencies between steps
- **Step Details**: Click any node to view detailed information in a side panel
- **Modern UI**: Engineer-friendly dark theme with clean, minimal design
- **Python-First**: Structured as a Python package for easy integration

## Installation

### From Source

```bash
# Clone the repository
git clone <repository-url>
cd dagvis

# Install the package
pip install -e .

# Or install with development dependencies
pip install -e ".[dev]"
```

### Dependencies

The package requires:
- Python 3.8+
- FastAPI
- Uvicorn
- Pydantic

## Usage

### Basic Usage

Run the visualizer with the default example configuration:

```bash
python -m etl_dag_viz
```

This will:
1. Load the configuration from `src/example_dag.json`
2. Start a FastAPI server on `http://localhost:8000`
3. Open your browser to view the visualization

### Using a Custom Configuration

You can also use the package programmatically:

```python
from pathlib import Path
from etl_dag_viz.app import create_app
import uvicorn

# Create app with custom config
app = create_app(Path("path/to/your/pipeline.json"))

# Run the server
uvicorn.run(app, host="0.0.0.0", port=8000)
```

### Configuration File Format

The pipeline configuration is a JSON file with the following structure:

```json
{
  "app_name": "your_pipeline_name",
  "extract": {
    "step_id": {
      "module": "extractors.module_name",
      "method": "method_name",
      "input_params": {
        "param1": "value1"
      },
      "depends_on": ["other_step_id"]
    }
  },
  "transform": {
    "step_id": {
      "module": "transformers.module_name",
      "method": "method_name",
      "input_params": {},
      "depends_on": ["extract_step_id"]
    }
  },
  "load": {
    "step_id": {
      "module": "loaders.module_name",
      "method": "method_name",
      "input_params": {},
      "depends_on": ["transform_step_id"]
    }
  }
}
```

**Fields:**
- `app_name`: Name of the pipeline (displayed in the header)
- `extract`, `transform`, `load`: Stage objects containing step definitions
- Each step has:
  - `module`: Python module path
  - `method`: Method name to call
  - `input_params`: Dictionary of input parameters
  - `depends_on`: List of step IDs this step depends on (can reference steps from any stage)

## Project Structure

```
dagvis/
├── etl_dag_viz/           # Main package
│   ├── __init__.py
│   ├── models.py          # Pydantic models for Pipeline and Step
│   ├── config_loader.py   # JSON loading and parsing logic
│   ├── app.py             # FastAPI application
│   ├── templates/         # HTML templates
│   │   └── index.html
│   └── static/            # Static assets
│       ├── css/
│       │   └── style.css
│       └── js/
│           └── dagRenderer.js
├── src/
│   └── example_dag.json   # Example pipeline configuration
├── test/                  # Test suite
│   ├── test_models.py
│   ├── test_config_loader.py
│   └── test_app.py
├── pyproject.toml         # Package configuration
└── README.md
```

## Development

### Running Tests

```bash
# Install development dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Run tests with coverage
pytest --cov=etl_dag_viz --cov-report=html
```

### Code Structure

- **models.py**: Defines `Step` and `Pipeline` Pydantic models
- **config_loader.py**: Handles loading and parsing JSON configurations
- **app.py**: FastAPI application with endpoints for serving the UI and API
- **dagRenderer.js**: Frontend JavaScript for rendering the DAG visualization
- **style.css**: Modern styling with dark theme

## API Endpoints

- `GET /`: Serves the main visualization page
- `GET /api/dag`: Returns the pipeline structure as JSON

## Features in Detail

### Interactive Nodes

- **Drag**: Click and drag any node to explore the layout
- **Snap-back**: Nodes automatically animate back to their original position when released
- **Click**: Click a node to view detailed information in the side panel

### Visualization

- **Lanes**: Three horizontal lanes for Extract (blue), Transform (green), and Load (orange)
- **Edges**: Curved arrows showing dependencies between steps
- **Layout**: Automatic vertical stacking of nodes within each lane

### Detail Panel

The side panel shows:
- Step ID
- Stage
- Module path
- Method name
- Dependencies list
- Input parameters (formatted JSON)

## Extending

The package is designed to be extensible:

1. **Add new stages**: Modify `models.py` to add new stage types
2. **Custom styling**: Edit `static/css/style.css`
3. **Enhanced visualization**: Extend `static/js/dagRenderer.js`
4. **Additional endpoints**: Add new routes in `app.py`

## License

MIT License

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.
