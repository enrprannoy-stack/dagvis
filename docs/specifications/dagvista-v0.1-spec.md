# DagVista v0.1.0 — Implementation Specification

## 1. Objective

Build a production-ready open-source Python library named `dagvista`.

DagVista converts dictionary-like structured data into a validated directed acyclic graph and exports that graph as Mermaid Markdown.

The first release should remain intentionally focused:

- input: dictionaries, mappings, or lists of dictionaries
- graph model: `networkx.DiGraph`
- output: Mermaid Markdown
- orientations: horizontal and vertical
- validation: automatic during graph construction
- public API: small, fluent, and easy to understand
- architecture: extensible enough to support future renderers, validators, styles, and templates

The library should be suitable for publication on GitHub and PyPI and should include tests, documentation, examples, CI/CD, packaging, and contributor guidance.

## 2. Product Scope

### 2.1 Included in v0.1.0

The release must support:

- top-level dictionary or mapping input
- top-level list-of-dictionaries input
- nested node collections through dot-separated paths
- list-shaped node collections
- dictionary-shaped node collections
- configurable node identifier extraction through `path_id`
- dictionary keys as node identifiers when `path_id` is omitted
- embedded upstream edge references
- automatic missing-edge handling
- duplicate-edge collapsing
- isolated nodes
- disconnected DAG components
- automatic validation during graph construction
- cycle detection using NetworkX
- stable topological Mermaid output
- horizontal Mermaid output by default
- vertical Mermaid output
- metadata comments in generated Markdown
- automatic overwrite of existing output files
- UTF-8 output
- clear domain-specific exceptions
- Python 3.10 through 3.13
- full package build and PyPI readiness

### 2.2 Explicitly excluded from v0.1.0

Do not implement:

- HTML visualization
- custom renderer registration
- renderer plugins
- custom styles
- custom templates
- Graphviz
- Cytoscape
- D3
- Airflow integration
- Databricks integration
- Dagster integration
- Prefect integration
- YAML loading
- direct Pydantic model support
- arbitrary object introspection
- separate edge collections
- outgoing `next` relationships
- multiple edge types
- multiple node collections
- callable path resolvers
- list indexes inside paths
- escaped dots in path syntax
- labels separate from node IDs
- public `render()` method
- public validator injection
- public `validate()` method
- PNG, SVG, or PDF export
- hosted application or GUI
- AI-based schema inference

These can be considered in later releases.

## 3. Public API

### 3.1 Main class

The package must expose:

```python
from dagvista import DagVista
```

### 3.2 Basic nested-list example

```python
data = {
    "pipeline": {
        "steps": [
            {"name": "extract", "depends_on": []},
            {"name": "transform", "depends_on": ["extract"]},
            {"name": "load", "depends_on": ["transform"]},
        ]
    }
}

dag = (
    DagVista(data)
    .nodes(path="pipeline.steps", path_id="name")
    .edges(path="depends_on")
)

dag.to_mermaid("pipeline.md")
```

### 3.3 Nested dictionary collection

```python
data = {
    "pipeline": {
        "steps": {
            "extract": {},
            "transform": {"depends_on": ["extract"]},
            "load": {"depends_on": ["transform"]},
        }
    }
}

dag = (
    DagVista(data)
    .nodes(path="pipeline.steps")
    .edges(path="depends_on")
)

dag.to_mermaid("pipeline.md")
```

### 3.4 Top-level list

```python
data = [
    {"name": "extract"},
    {"name": "transform", "depends_on": ["extract"]},
]

dag = (
    DagVista(data)
    .nodes(path_id="name")
    .edges(path="depends_on")
)
```

### 3.5 Top-level dictionary as node collection

```python
data = {
    "extract": {},
    "transform": {"depends_on": ["extract"]},
}

dag = (
    DagVista(data)
    .nodes()
    .edges(path="depends_on")
)
```

### 3.6 Dictionary collection with `path_id`

```python
data = {
    "steps": {
        "step_001": {"name": "extract"},
        "step_002": {"name": "transform", "depends_on": ["extract"]},
    }
}

dag = (
    DagVista(data)
    .nodes(path="steps", path_id="name")
    .edges(path="depends_on")
)
```

Here the canonical node identifiers are `extract` and `transform`, not `step_001` and `step_002`.

## 4. Public API Signatures

```python
from pathlib import Path
from typing import Any, Mapping, Sequence


class DagVista:
    def __init__(
        self,
        data: Mapping[str, Any] | Sequence[Mapping[str, Any]],
    ) -> None:
        ...

    def nodes(
        self,
        *,
        path: str | None = None,
        path_id: str | None = None,
    ) -> "DagVista":
        ...

    def edges(
        self,
        *,
        path: str,
    ) -> "DagVista":
        ...

    def to_mermaid(
        self,
        destination: str | Path,
        *,
        orientation: str = "horizontal",
    ) -> Path:
        ...
```

## 5. API Rules

### 5.1 Method order

Required order:

```python
DagVista(data).nodes(...).edges(...)
```

Calling `edges()` before `nodes()` raises `InvalidCallOrderError`.

### 5.2 Reconfiguration

Each `DagVista` instance may configure nodes once and edges once.

Repeated `nodes()` or `edges()` calls raise `ConfigurationError` and instruct the user to create a new `DagVista` instance.

### 5.3 Input retention

Retain the original input data by reference.

Do not deep-copy the source data. Changes made before `to_mermaid()` is called must be reflected in the generated output.

Document this behavior.

### 5.4 Lazy graph construction

`nodes()` and `edges()` store configuration only.

Extraction, graph construction, and validation happen inside `to_mermaid()`.

Validate obvious argument errors immediately:

- empty path strings
- `edges()` before `nodes()`
- repeated configuration
- invalid orientation

### 5.5 Reusability

A configured instance must be reusable:

```python
dag.to_mermaid("horizontal.md")
dag.to_mermaid("vertical.md", orientation="vertical")
```

Each call rebuilds and revalidates the graph from the current input data.

## 6. Path Semantics

Use simple dot-separated dictionary paths only.

Examples:

```python
path="pipeline.steps"
path_id="metadata.name"
```

Support:

- nested mappings
- simple string segments separated by `.`
- `path=None` for top-level input

Do not support:

- list indexes such as `items[0]`
- bracket notation
- escaped dots
- keys containing literal dots
- wildcards
- JSONPath
- JMESPath

When resolution fails, raise `PathResolutionError` with:

- full path
- failing segment
- successfully resolved prefix where possible

## 7. Node Collection Semantics

### 7.1 Supported shapes

The resolved node collection may be:

- a list or sequence of mapping objects
- a mapping whose values are mapping objects

### 7.2 List-shaped collections

For lists:

- `path_id` is required
- every item must be a mapping
- `path_id` is resolved inside each item
- IDs must be supported scalar values
- IDs must be unique

### 7.3 Dictionary-shaped collections

For dictionaries:

- without `path_id`, dictionary keys become canonical node IDs
- with `path_id`, resolve it inside each dictionary value and use the resolved value
- every dictionary value must be a mapping

### 7.4 Canonical node IDs

`.nodes(...)` defines canonical node IDs.

All edge references must point to these canonical IDs.

Supported node-ID inputs:

- strings
- integers
- floats
- booleans

Normalize supported scalar IDs to strings internally.

Reject:

- mappings
- lists
- tuples
- sets
- arbitrary custom objects
- `None`

### 7.5 Metadata preservation

Store the complete original node mapping as NetworkX node metadata.

Recommended representation:

```python
graph.add_node(
    node_id,
    metadata=dict(original_node_mapping),
    source_order=index,
)
```

Do not mutate the original source mapping.

## 8. Edge Semantics

### 8.1 Embedded upstream references

For v0.1.0:

```python
.edges(path="depends_on")
```

means:

- inspect each node
- resolve `depends_on` relative to that node
- every reference is an upstream canonical node ID
- add an edge from that referenced node to the current node

Example:

```python
{"name": "transform", "depends_on": ["extract"]}
```

creates:

```python
graph.add_edge("extract", "transform")
```

### 8.2 Missing edge path

If the edge path is absent, treat the node as having no incoming edges.

This is valid and may represent a root or isolated node.

### 8.3 Edge value type

When present, the edge path must resolve to a list.

Valid:

```python
"depends_on": ["extract"]
"depends_on": []
```

Invalid:

```python
"depends_on": "extract"
```

Raise `InvalidEdgeValueError`.

### 8.4 Edge reference normalization

Normalize edge scalar values using the same rule as node IDs.

Every reference must resolve to an existing canonical node ID.

Unknown references raise `MissingNodeReferenceError`.

### 8.5 Duplicate edges

Duplicate references are tolerated and collapsed.

```python
"depends_on": ["extract", "extract"]
```

produces one edge.

### 8.6 Self-reference

Self-reference is invalid because it creates a cycle of length one.

Raise `CycleDetectedError` with a clear self-loop message.

### 8.7 Disconnected components

Disconnected DAG components are valid.

### 8.8 Isolated nodes

Nodes with no incoming or outgoing edges must still be rendered.

## 9. Fault-Tolerance Policy

Normalize or accept:

- missing edge fields
- empty node collections
- empty edge lists
- duplicate edge references
- disconnected components
- isolated nodes
- existing output files

Raise errors for:

- invalid top-level input type
- unresolved required paths
- unsupported node collection type
- non-mapping node values
- missing `path_id` for lists
- unsupported node-ID type
- duplicate canonical IDs
- non-list edge values
- unknown references
- self-loops
- multi-node cycles
- unsupported Mermaid label content
- file-writing failures

Fault tolerance must not mean accepting ambiguous graph semantics.

## 10. Internal Graph Model

Use `networkx.DiGraph` as the canonical internal graph model.

Do not create a second canonical graph dataclass.

Use NetworkX for:

- graph storage
- cycle detection
- DAG validation
- topological ordering
- future graph analysis

### 10.1 Build order

The builder must:

1. resolve the node collection
2. extract all nodes
3. determine canonical node IDs
4. detect duplicate IDs
5. build a valid-ID index
6. extract pending edge references
7. validate edge types
8. validate all references
9. add all nodes to `networkx.DiGraph`
10. add edges
11. invoke graph-level validation
12. return only a valid DAG

Do not add edges before all nodes are known, because NetworkX would otherwise create phantom nodes.

## 11. GraphBuilder Contract

Implement an internal `GraphBuilder`.

Suggested shape:

```python
class GraphBuilder:
    def __init__(
        self,
        *,
        data: Mapping[str, Any] | Sequence[Mapping[str, Any]],
        node_config: NodeConfig,
        edge_config: EdgeConfig,
        validator: GraphValidator | None = None,
        path_resolver: PathResolver | None = None,
    ) -> None:
        ...

    def to_graph(self) -> nx.DiGraph:
        ...
```

`to_graph()` is atomic:

- success returns a validated `nx.DiGraph`
- failure raises a DagVista-specific exception
- callers never receive a partially valid graph

Do not expose builder or validator injection publicly in v0.1.0.

## 12. Validation Architecture

Validation lives in a separate internal module, but `GraphBuilder.to_graph()` invokes it automatically.

### 12.1 Validator protocol

```python
from typing import Protocol
import networkx as nx


class GraphValidator(Protocol):
    def validate_source(
        self,
        *,
        nodes: list[ExtractedNode],
        edges: list[PendingEdge],
    ) -> None:
        ...

    def validate_graph(self, graph: nx.DiGraph) -> None:
        ...
```

Exact internal models may vary, but retain the separation between source validation and graph validation.

### 12.2 Default validator

Implement `DefaultGraphValidator`.

Validate source structure:

- supported node collection type
- mapping node values
- required `path_id`
- valid canonical IDs
- duplicate IDs
- valid edge-list values
- valid edge reference types
- existing references

Validate graph semantics:

- directed graph
- no self-loops
- acyclic graph
- meaningful cycle reporting

### 12.3 Extensibility

The design must allow future validators such as:

- `MaxNodeCountValidator`
- `MetadataSchemaValidator`
- organization-specific validators

Do not expose them publicly in v0.1.0.

## 13. Stable Topological Ordering

Generated Mermaid output must use stable topological order.

Rules:

- upstream nodes before downstream nodes
- source insertion order as the tie-breaker
- deterministic output across runs except timestamp

Store a `source_order` node attribute.

Do not alphabetically reorder nodes unless source order is alphabetical.

Emit edges deterministically based on the final node order.

## 14. Mermaid Output

### 14.1 Public method

```python
dag.to_mermaid(
    destination,
    orientation="horizontal",
)
```

### 14.2 Orientation

Supported:

```python
"horizontal"
"vertical"
```

Mapping:

```text
horizontal -> LR
vertical   -> TD
```

Default is horizontal.

### 14.3 Internal Mermaid IDs

Do not use user node IDs as Mermaid syntax IDs.

Generate safe IDs:

```text
dv_0
dv_1
dv_2
```

Use the canonical node ID as visible label.

```mermaid
dv_0["extract customer"]
dv_1["transform customer"]
dv_0 --> dv_1
```

### 14.4 Label safety

Support ordinary scalar labels and common punctuation:

- spaces
- hyphens
- underscores
- dots
- colons
- slashes

Perform simple, well-tested escaping.

If unsupported Mermaid content cannot be handled reliably, raise `RenderError`.

Do not build a general Mermaid parser.

### 14.5 Empty DAG output

An empty collection is valid.

Generate:

```markdown
<!-- metadata -->

```mermaid
flowchart LR
```
```

### 14.6 Output structure

Generated files contain:

1. metadata HTML comment
2. Mermaid fenced block
3. exactly one trailing newline

Example:

```markdown
<!--
Generated by: DagVista 0.1.0
Generated at: 2026-07-05T15:10:00+02:00
Node path: pipeline.steps
Edge path: depends_on
Nodes: 3
Edges: 2
Orientation: horizontal
-->

```mermaid
flowchart LR
    dv_0["extract"]
    dv_1["transform"]
    dv_2["load"]

    dv_0 --> dv_1
    dv_1 --> dv_2
```
```

## 15. Mermaid Renderer Contract

```python
class MermaidRenderer:
    def render(
        self,
        graph: nx.DiGraph,
        *,
        orientation: str,
        metadata: RenderMetadata,
    ) -> str:
        ...
```

Responsibilities:

- map orientation
- compute stable node sequence
- generate safe internal IDs
- render node declarations
- render edges
- render metadata
- render empty graphs
- return a string

The renderer must not:

- inspect original input data directly
- resolve paths
- validate cycles
- write files
- mutate the graph
- know fluent API details

## 16. Render Metadata

Use an immutable model:

```python
@dataclass(frozen=True)
class RenderMetadata:
    generator: str
    generator_version: str
    generated_at: datetime
    node_path: str | None
    edge_path: str
    node_count: int
    edge_count: int
    orientation: str
```

Metadata must include:

- generator name
- version
- ISO 8601 timestamp with timezone
- node path
- edge path
- node count
- edge count
- orientation

For top-level collections, use:

```text
Node path: <root>
```

Create a reusable `RenderMetadataFactory`.

## 17. Clock Abstraction

Do not call `datetime.now()` directly inside rendering logic.

Use:

```python
class Clock(Protocol):
    def now(self) -> datetime:
        ...
```

Default:

```python
class SystemClock:
    def now(self) -> datetime:
        return datetime.now().astimezone()
```

Tests must be able to inject a fixed clock internally.

Do not expose clock injection publicly in v0.1.0.

## 18. File Writing

Implement:

```python
class FileWriter:
    def write(self, content: str, destination: Path) -> Path:
        ...
```

Rules:

- create missing parent directories
- overwrite existing files
- write UTF-8
- deterministic newline handling
- return destination path
- wrap OS errors in `FileWriteError`
- preserve original exception as cause

## 19. Configuration Models

Use immutable internal models:

```python
@dataclass(frozen=True)
class NodeConfig:
    path: str | None
    path_id: str | None


@dataclass(frozen=True)
class EdgeConfig:
    path: str
```

Do not expose them from the package root.

## 20. Exception Hierarchy

All package exceptions inherit from:

```python
class DagVistaError(Exception):
    """Base exception for all DagVista errors."""
```

Recommended hierarchy:

```text
DagVistaError
├── ConfigurationError
│   ├── InvalidCallOrderError
│   └── InvalidPathConfigurationError
├── PathResolutionError
├── GraphBuildError
│   ├── InvalidNodeCollectionError
│   ├── InvalidNodeError
│   ├── DuplicateNodeIdError
│   ├── InvalidEdgeValueError
│   └── MissingNodeReferenceError
├── CycleDetectedError
├── RenderError
└── FileWriteError
```

Keep exceptions in `src/dagvista/exceptions.py`.

Errors should identify, when relevant:

- failing method
- failing path
- failing segment
- node ID
- node index or dictionary key
- expected type
- actual type
- corrective action

Examples:

```text
InvalidEdgeValueError:
Edge path 'depends_on' for node 'transform' must resolve to a list.
Received 'str'.
```

```text
MissingNodeReferenceError:
Node 'transform' references unknown node 'extract_customer'.
Available node IDs: ['extract_orders', 'transform'].
```

Truncate large ID lists.

Cycle example:

```text
CycleDetectedError:
The graph contains a cycle and cannot be rendered as a DAG.

Cycle:
extract -> transform -> validate -> extract
```

Self-loop example:

```text
CycleDetectedError:
Node 'transform' references itself.
A DAG cannot contain self-loops.
```

Unexpected programming errors should not be converted into vague package errors.

## 21. Repository Structure

Use `src/` layout.

```text
dagvista/
├── src/
│   └── dagvista/
│       ├── __init__.py
│       ├── api.py
│       ├── config.py
│       ├── exceptions.py
│       ├── clock.py
│       ├── render_metadata.py
│       ├── graph/
│       │   ├── __init__.py
│       │   └── builder.py
│       ├── validation/
│       │   ├── __init__.py
│       │   ├── protocols.py
│       │   └── default.py
│       ├── paths/
│       │   ├── __init__.py
│       │   └── resolver.py
│       ├── renderers/
│       │   ├── __init__.py
│       │   └── mermaid.py
│       └── io/
│           ├── __init__.py
│           └── writer.py
├── tests/
│   ├── unit/
│   ├── integration/
│   ├── fixtures/
│   └── snapshots/
├── examples/
├── docs/
├── .github/
│   ├── workflows/
│   ├── ISSUE_TEMPLATE/
│   └── pull_request_template.md
├── pyproject.toml
├── README.md
├── CONTRIBUTING.md
├── CODE_OF_CONDUCT.md
├── SECURITY.md
├── SUPPORT.md
├── CHANGELOG.md
├── LICENSE
├── mkdocs.yml
├── .gitignore
└── .pre-commit-config.yaml
```

Avoid unnecessary empty abstraction layers.

## 22. Package Root Exports

`src/dagvista/__init__.py` should expose only the stable public API:

```python
from dagvista.api import DagVista
from dagvista.exceptions import DagVistaError

__all__ = ["DagVista", "DagVistaError"]
```

Provide:

```python
__version__ = "0.1.0"
```

Use one authoritative version source if practical.

## 23. Python Support

Require:

```toml
requires-python = ">=3.10"
```

Test on:

- Python 3.10
- Python 3.11
- Python 3.12
- Python 3.13

## 24. Dependencies

### 24.1 Runtime

Required:

- `networkx`

Keep runtime dependencies minimal.

Do not add Pydantic, PyYAML, Jinja2, Rich, Click, Typer, or pandas.

### 24.2 Development

Use:

- pytest
- pytest-cov
- mypy
- Ruff
- build
- twine
- pre-commit
- MkDocs
- MkDocs Material
- mkdocstrings if used

## 25. Build and Packaging

Use:

- `pyproject.toml`
- Hatchling
- `src/` layout

```toml
[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"
```

Metadata must include:

- name `dagvista`
- version `0.1.0`
- description
- README
- MIT license
- Python classifiers
- project URLs
- keywords
- NetworkX dependency
- development/documentation extras

These commands must pass:

```bash
python -m build
python -m twine check dist/*
```

## 26. Development Toolchain

Use:

- Ruff for linting and formatting
- mypy for type checking
- pytest for tests
- pytest-cov for coverage
- pre-commit
- Hatchling

Required commands:

```bash
ruff check .
ruff format --check .
mypy src
pytest
python -m build
python -m twine check dist/*
```

## 27. Testing Strategy

Minimum coverage threshold: 90%.

### 27.1 API tests

Cover:

- valid fluent API
- `edges()` before `nodes()`
- repeated `nodes()`
- repeated `edges()`
- empty paths
- invalid orientation
- reusable instance
- source mutation before rendering

### 27.2 Path resolver tests

Cover:

- top-level path
- one-segment path
- nested path
- nested `path_id`
- missing path
- failing intermediate segment
- empty path
- non-mapping intermediate value
- unsupported dotted keys

### 27.3 Node extraction tests

Cover:

- top-level list
- top-level dictionary
- nested list
- nested dictionary
- dictionary keys as IDs
- dictionary values with `path_id`
- scalar normalization
- missing `path_id` for list
- unsupported ID types
- duplicate IDs
- non-mapping list item
- non-mapping dictionary value
- empty collection

### 27.4 Edge extraction tests

Cover:

- normal dependency
- missing edge field
- empty dependency list
- duplicate collapse
- multiple upstream dependencies
- invalid edge type
- unknown reference
- scalar normalization
- self-reference

### 27.5 Graph validation tests

Cover:

- valid DAG
- empty DAG
- isolated nodes
- disconnected components
- self-loop
- two-node cycle
- longer cycle
- cycle message

### 27.6 Ordering tests

Cover:

- chain
- branching
- merging
- source-order tie-breaker
- deterministic repeated render
- upstream-before-downstream

### 27.7 Mermaid renderer tests

Cover:

- horizontal `LR`
- vertical `TD`
- safe internal IDs
- canonical labels
- ordinary punctuation
- unsupported label failure
- empty graph
- isolated nodes
- disconnected components
- deterministic spacing
- exactly one trailing newline

### 27.8 Metadata tests

Cover:

- fixed clock
- ISO 8601 timestamp with timezone
- root path representation
- node count
- edge count
- orientation
- version
- deterministic formatting

### 27.9 File writer tests

Cover:

- new file
- parent directory creation
- overwrite
- UTF-8
- returned path
- OS failure wrapping

### 27.10 Integration tests

Cover complete flows:

- nested list to horizontal Mermaid
- nested list to vertical Mermaid
- nested dictionary
- top-level list
- top-level dictionary
- dictionary with `path_id`
- disconnected DAG
- empty DAG
- invalid reference
- cycle

### 27.11 Snapshot tests

Snapshot Mermaid output using a fixed clock.

README examples must be executable or directly tested.

## 28. Documentation

Use MkDocs Material.

### 28.1 README

Include:

1. project name and positioning
2. project status
3. installation
4. five-minute example
5. list input example
6. dictionary input example
7. horizontal and vertical output
8. generated Mermaid example
9. behavior summary
10. error example
11. supported Python versions
12. design philosophy
13. roadmap
14. contributing link
15. license
16. development commands

Suggested positioning:

> DagVista is a small declarative Python library for mapping dictionary-like structured data into validated DAGs and exporting them as Mermaid Markdown.

Suggested tagline:

> Define where your nodes and edges live. DagVista builds, validates, and renders the DAG.

### 28.2 User documentation

Document:

- installation
- supported inputs
- path syntax
- canonical node IDs
- edge semantics
- root-node behavior
- validation
- orientations
- metadata
- errors
- overwrite behavior

### 28.3 Developer documentation

Document:

- architecture
- GraphBuilder lifecycle
- validator protocol
- NetworkX model
- renderer boundary
- metadata factory
- file writer
- exceptions
- adding future renderers
- adding validators
- why the public API is narrow

### 28.4 Extension guidance

Explain future support for:

- HTML renderer
- renderer registry
- custom templates
- style providers
- custom validators
- YAML/Pydantic adapters

Do not expose incomplete APIs now.

## 29. Open-Source Repository Files

Create:

- MIT `LICENSE`
- `CONTRIBUTING.md`
- `CODE_OF_CONDUCT.md`
- `SECURITY.md`
- `SUPPORT.md`
- `CHANGELOG.md`
- bug report template
- feature request template
- pull-request template

`CHANGELOG.md` should begin with:

```markdown
## [0.1.0] - Unreleased
```

## 30. CI/CD

Use GitHub Actions.

### 30.1 CI workflow

Trigger on pushes to main and pull requests.

Run:

- Ruff lint
- Ruff format check
- mypy
- pytest with coverage
- Python matrix 3.10–3.13
- package build
- twine check

A sensible split:

- lint and mypy on one Python version
- tests on all versions
- build and twine on one version

### 30.2 Publishing workflow

Use PyPI Trusted Publishing.

Trigger only on version tags such as:

```text
v0.1.0
```

Workflow should:

1. depend on successful CI or rerun critical checks
2. build distributions
3. run twine check
4. publish through trusted publishing
5. optionally create a GitHub Release

Do not store a long-lived PyPI token.

## 31. Versioning

Use Semantic Versioning.

Initial version:

```text
0.1.0
```

Keep a changelog and document breaking changes carefully before 1.0.0.

## 32. Code Quality Requirements

The code must:

- use clear type hints
- include docstrings for public API
- avoid unnecessary inheritance
- avoid premature abstractions
- keep functions focused
- avoid print statements
- avoid global mutable state
- avoid source mutation
- use immutable config models
- preserve exception causes
- produce deterministic output
- remain contributor-friendly

## 33. Logging

Do not print.

If logging is used:

```python
logger = logging.getLogger(__name__)
```

Keep it quiet by default.

Logging is optional for v0.1.0.

## 34. Future Extensibility Constraints

Design for future renderers without implementing them now:

```text
Validated networkx.DiGraph
    ├── MermaidRenderer
    ├── HtmlRenderer
    ├── CytoscapeRenderer
    ├── D3Renderer
    └── CustomTemplateRenderer
```

Future custom-template use case:

- developers create HTML or JavaScript templates
- templates may be generated with GenAI tools
- templates receive a documented graph representation
- templates may be injected or registered at runtime
- core extraction and validation stay unchanged

Prepare for this by:

- isolating Mermaid in a renderer class
- passing only a validated graph to renderers
- keeping metadata renderer-neutral
- separating file writing
- keeping Mermaid logic out of `DagVista`
- keeping extraction logic out of renderers

## 35. Acceptance Criteria

### 35.1 Functional

- all documented input shapes work
- required errors are clear
- valid DAG forms render correctly
- duplicate edges collapse
- isolated nodes render
- disconnected components render
- empty DAG renders
- self-loops fail
- cycles fail
- missing references fail
- output is stable and topological
- horizontal is default
- vertical works
- output overwrites
- parent directories are created

### 35.2 Quality

- at least 90% coverage
- tests pass on Python 3.10–3.13
- Ruff passes
- mypy passes
- build passes
- twine check passes
- README examples are tested
- documentation is consistent
- runtime dependencies remain minimal

### 35.3 Open-source readiness

- MIT license
- contributing guide
- code of conduct
- security policy
- support policy
- issue templates
- PR template
- CI workflow
- publishing workflow
- complete package metadata
- initialized changelog
- docs build successfully

## 36. Implementation Sequence

Implement in this order:

1. repository scaffolding
2. package metadata and tooling
3. exception hierarchy
4. configuration models
5. path resolver
6. internal extracted-node and pending-edge models
7. validator protocol and default validator
8. GraphBuilder
9. render metadata and clock
10. Mermaid renderer
11. file writer
12. DagVista API
13. unit tests
14. integration tests
15. examples
16. README
17. MkDocs documentation
18. repository templates
19. CI workflow
20. publishing workflow
21. build validation
22. final quality review

Do not implement everything in one monolithic file.

## 37. Implementation-Agent Instructions

You are implementing the complete DagVista v0.1.0 library from this specification.

Before coding:

1. summarize the architecture
2. identify contradictions
3. choose the simplest compliant design
4. do not add out-of-scope features
5. preserve the public API exactly unless technically impossible
6. document any deviation

During implementation:

- write production-quality code
- write tests alongside modules
- keep the package runnable at intermediate stages
- use meaningful commit-sized changes in Git
- do not leave TODO-only implementations
- do not invent unrequested abstractions
- prefer composition over inheritance
- use NetworkX as canonical model
- isolate Mermaid generation
- preserve future renderer and validator extension seams

Before completion:

1. run Ruff
2. run mypy
3. run pytest
4. verify at least 90% coverage
5. run examples
6. build package
7. run twine check
8. build documentation
9. verify README examples
10. inspect generated Mermaid output
11. report remaining limitations honestly

Final delivery must include:

- complete source code
- tests
- documentation
- packaging configuration
- GitHub workflows
- sample Mermaid output
- architecture summary
- local development commands
- build and release commands

## 38. Reference Behavior Summary

```python
dag = (
    DagVista(data)
    .nodes(path="pipeline.steps", path_id="name")
    .edges(path="depends_on")
)

dag.to_mermaid("pipeline.md")
```

Meaning:

1. locate nodes at `pipeline.steps`
2. use `name` as canonical node ID
3. preserve full node mappings as metadata
4. read `depends_on`
5. treat missing `depends_on` as no incoming edge
6. point each dependency to the current node
7. collapse duplicate edges
8. reject missing references
9. reject cycles
10. use stable topological order
11. render horizontally by default
12. include metadata
13. overwrite output
14. return the output `Path`

This is the foundation of DagVista v0.1.0.
