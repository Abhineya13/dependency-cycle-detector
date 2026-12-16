# Dependency Cycle Detector

A compact Python tool for finding circular dependencies in task workflows, build pipelines or software modules.

- Uses Kahn's topological sorting algorithm to produce a deterministic execution order.
- Reports blocked tasks and a concrete cycle when no complete order exists.
- Uses iterative depth-first search, so deep dependency chains do not require recursive calls.
- Requires only Python 3.8+.

## Usage

```bash
python dependency_detector.py --demo
python dependency_detector.py --self-test
python dependency_detector.py dependencies.json
```

Example `dependencies.json`:

```json
{
  "deploy": ["test"],
  "test": ["build"],
  "build": ["fetch"]
}
```

Each key depends on the tasks in its list. Referenced-but-undeclared tasks are treated as having no prerequisites. The valid order is fetch, build, test, deploy.

If the graph has a cycle, the program shows any executable tasks, all blocked tasks and one concrete cycle in dependency direction. It does not enumerate every possible cycle.

Exit codes: 0 = valid graph, 1 = circular dependencies, 2 = input error.
