"""Detect circular dependencies and calculate a valid task execution order."""

import argparse
import heapq
import json
import sys
from pathlib import Path


def normalize(graph):
    """Validate the graph and include tasks referenced only as dependencies."""
    if not isinstance(graph, dict):
        raise ValueError("Expected an object mapping tasks to dependency lists.")
    result = {}
    for task, dependencies in graph.items():
        if not isinstance(task, str) or not task.strip():
            raise ValueError("Task names must be nonempty strings.")
        if not isinstance(dependencies, list):
            raise ValueError(f"Dependencies of {task!r} must be a list.")
        if any(not isinstance(d, str) or not d.strip() for d in dependencies):
            raise ValueError("Dependency names must be nonempty strings.")
        result.setdefault(task, set()).update(dependencies)
        for dependency in dependencies:
            result.setdefault(dependency, set())
    return result


def find_cycle(graph, remaining):
    """Iterative DFS returns a concrete closed path, not just blocked tasks."""
    visited = set()
    for root in sorted(remaining):
        if root in visited:
            continue
        path = [root]
        active = {root: 0}
        stack = [(root, iter(sorted(graph[root] & remaining)))]
        while stack:
            node, children = stack[-1]
            child = next(children, None)
            if child is None:
                stack.pop()
                path.pop()
                active.pop(node)
                visited.add(node)
            elif child in active:
                return path[active[child]:] + [child]
            elif child not in visited:
                active[child] = len(path)
                path.append(child)
                stack.append((child, iter(sorted(graph[child] & remaining))))
    return []


def analyze(graph):
    """Kahn's algorithm, using a heap to make execution order reproducible."""
    dependencies = normalize(graph)
    dependents = {task: set() for task in dependencies}
    indegree = {task: len(required) for task, required in dependencies.items()}
    for task, required in dependencies.items():
        for prerequisite in required:
            dependents[prerequisite].add(task)

    available = [task for task, degree in indegree.items() if degree == 0]
    heapq.heapify(available)
    order = []
    while available:
        task = heapq.heappop(available)
        order.append(task)
        for dependent in dependents[task]:
            indegree[dependent] -= 1
            if indegree[dependent] == 0:
                heapq.heappush(available, dependent)

    remaining = set(dependencies) - set(order)
    return {
        "valid": not remaining,
        "execution_order": order,
        "blocked_tasks": sorted(remaining),
        "cycle": find_cycle(dependencies, remaining) if remaining else [],
    }


def self_test():
    valid = analyze({"deploy": ["test"], "test": ["build"], "build": ["fetch"]})
    assert valid["execution_order"] == ["fetch", "build", "test", "deploy"]
    assert valid["valid"]
    invalid = analyze({"a": ["b"], "b": ["c"], "c": ["a"], "other": []})
    assert not invalid["valid"]
    assert invalid["cycle"] == ["a", "b", "c", "a"]
    assert invalid["execution_order"] == ["other"]
    assert analyze({"x": ["x"]})["cycle"] == ["x", "x"]
    assert analyze({"x": ["y", "y"], "y": []})["execution_order"] == ["y", "x"]
    assert analyze({})["valid"]
    assert analyze({"blocked": ["a"], "a": ["a"]})["cycle"] == ["a", "a"]
    # Long chains do not depend on Python's recursion limit.
    graph = {str(i): [str(i - 1)] for i in range(1, 2000)}
    assert len(analyze(graph)["execution_order"]) == 2000
    print("All self-tests passed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", nargs="?", type=Path, help="JSON dependency map")
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()

    if args.self_test:
        self_test()
        return 0

    try:
        if args.demo:
            graph = {
                "deploy": ["test"],
                "test": ["build"],
                "build": ["fetch"],
            }
        elif args.file:
            graph = json.loads(args.file.read_text(encoding="utf-8"))
        else:
            parser.error("Provide a JSON file or use --demo.")
        result = analyze(graph)
        print(json.dumps(result, indent=2))
        return 0 if result["valid"] else 1
    except (OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
