"""Dependency graph with traversal, cycle detection, and ASCII visualization."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field


@dataclass
class DependencyGraph:
    """Directed graph using adjacency lists.

    An edge from A -> B means "A depends on B".
    Downstream of B therefore includes A.
    """

    _forward: dict[str, set[str]] = field(default_factory=dict)  # service -> its dependencies
    _reverse: dict[str, set[str]] = field(default_factory=dict)  # service -> services that depend on it

    def add_service(self, name: str) -> None:
        self._forward.setdefault(name, set())
        self._reverse.setdefault(name, set())

    def add_dependency(self, service: str, depends_on: str) -> None:
        """Record that *service* depends on *depends_on*."""
        self.add_service(service)
        self.add_service(depends_on)
        self._forward[service].add(depends_on)
        self._reverse[depends_on].add(service)

    @property
    def services(self) -> set[str]:
        return set(self._forward.keys())

    def get_dependencies(self, service: str) -> set[str]:
        """Return direct dependencies of *service*."""
        return set(self._forward.get(service, set()))

    def get_downstream(self, service: str) -> set[str]:
        """Return services that directly depend on *service*."""
        return set(self._reverse.get(service, set()))

    def get_upstream(self, service: str) -> set[str]:
        """Return services that *service* directly depends on."""
        return set(self._forward.get(service, set()))

    def get_all_impacted(self, changed: set[str]) -> dict[str, int]:
        """BFS from *changed* through reverse edges.

        Returns a dict mapping each impacted service to its distance
        (number of hops) from the nearest changed service.
        Distance 0 means the service itself was changed.
        """
        distances: dict[str, int] = {}
        queue: deque[tuple[str, int]] = deque()

        for svc in changed:
            if svc in self._reverse or svc in self._forward:
                distances[svc] = 0
                queue.append((svc, 0))

        while queue:
            current, dist = queue.popleft()
            for dependent in self._reverse.get(current, set()):
                if dependent not in distances:
                    distances[dependent] = dist + 1
                    queue.append((dependent, dist + 1))

        return distances

    def detect_cycles(self) -> list[list[str]]:
        """Return a list of cycles found in the graph."""
        cycles: list[list[str]] = []
        visited: set[str] = set()
        rec_stack: set[str] = set()

        def _dfs(node: str, path: list[str]) -> None:
            visited.add(node)
            rec_stack.add(node)
            path.append(node)

            for neighbor in self._forward.get(node, set()):
                if neighbor not in visited:
                    _dfs(neighbor, path)
                elif neighbor in rec_stack:
                    cycle_start = path.index(neighbor)
                    cycles.append(path[cycle_start:] + [neighbor])

            path.pop()
            rec_stack.discard(node)

        for svc in sorted(self._forward):
            if svc not in visited:
                _dfs(svc, [])

        return cycles

    def to_ascii(self) -> str:
        """Render the graph as an ASCII tree from root nodes."""
        roots = [s for s in sorted(self._forward) if not self._reverse.get(s)]
        if not roots:
            roots = sorted(self._forward.keys())[:1]

        lines: list[str] = []
        visited: set[str] = set()

        def _render(node: str, prefix: str, is_last: bool) -> None:
            connector = "`-- " if is_last else "|-- "
            lines.append(f"{prefix}{connector}{node}")
            if node in visited:
                lines.append(f"{prefix}{'    ' if is_last else '|   '}(cycle)")
                return
            visited.add(node)

            children = sorted(self._reverse.get(node, set()))
            for i, child in enumerate(children):
                child_is_last = i == len(children) - 1
                child_prefix = prefix + ("    " if is_last else "|   ")
                _render(child, child_prefix, child_is_last)

        for i, root in enumerate(roots):
            if i > 0:
                lines.append("")
            lines.append(root)
            children = sorted(self._reverse.get(root, set()))
            for j, child in enumerate(children):
                _render(child, "", j == len(children) - 1)

        return "\n".join(lines)
