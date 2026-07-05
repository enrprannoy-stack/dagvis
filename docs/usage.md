# Usage

## Supported Inputs

DagVista accepts a top-level mapping or a sequence of mappings. Node collections
may be nested with simple dot-separated paths such as `pipeline.steps`.

List-shaped collections require `path_id`:

```python
DagVista(data).nodes(path="pipeline.steps", path_id="name")
```

Dictionary-shaped collections use dictionary keys as canonical node IDs unless
`path_id` is provided:

```python
DagVista(data).nodes(path="steps")
```

## Path Syntax

Paths are simple mapping segments separated by dots. DagVista does not support
list indexes, bracket notation, wildcards, escaped dots, JSONPath, or JMESPath.

## Edges

Edges are embedded upstream references inside each node:

```python
{"name": "transform", "depends_on": ["extract"]}
```

This creates an edge from `extract` to `transform`. Missing edge fields mean the
node has no incoming edges.

## Validation

DagVista validates during `to_mermaid()`. It rejects duplicate node IDs, unknown
references, invalid edge values, self-loops, and cycles.

## Orientations

`orientation="horizontal"` renders Mermaid `LR` and is the default.
`orientation="vertical"` renders Mermaid `TD`.

## Metadata And Overwrite Behavior

Generated files include a metadata HTML comment, a Mermaid fenced block, and one
trailing newline. Parent directories are created and existing files are
overwritten with UTF-8 content.
