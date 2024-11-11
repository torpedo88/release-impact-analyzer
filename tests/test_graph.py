"""Tests for the dependency graph."""

from impact_analyzer.graph import DependencyGraph


def _build_sample_graph() -> DependencyGraph:
    g = DependencyGraph()
    g.add_dependency("api-gateway", "auth-service")
    g.add_dependency("api-gateway", "user-service")
    g.add_dependency("auth-service", "user-service")
    g.add_dependency("notification-service", "user-service")
    return g


def test_add_service():
    g = DependencyGraph()
    g.add_service("foo")
    assert "foo" in g.services


def test_downstream():
    g = _build_sample_graph()
    downstream = g.get_downstream("user-service")
    assert "auth-service" in downstream
    assert "api-gateway" in downstream
    assert "notification-service" in downstream


def test_upstream():
    g = _build_sample_graph()
    upstream = g.get_upstream("api-gateway")
    assert "auth-service" in upstream
    assert "user-service" in upstream


def test_get_all_impacted_bfs():
    g = _build_sample_graph()
    distances = g.get_all_impacted({"user-service"})
    assert distances["user-service"] == 0
    assert distances["auth-service"] == 1
    assert distances["api-gateway"] == 1  # directly depends on user-service
    assert distances["notification-service"] == 1


def test_get_all_impacted_transitive():
    g = DependencyGraph()
    g.add_dependency("a", "b")
    g.add_dependency("b", "c")
    g.add_dependency("c", "d")
    distances = g.get_all_impacted({"d"})
    assert distances == {"d": 0, "c": 1, "b": 2, "a": 3}


def test_cycle_detection():
    g = DependencyGraph()
    g.add_dependency("a", "b")
    g.add_dependency("b", "c")
    g.add_dependency("c", "a")
    cycles = g.detect_cycles()
    assert len(cycles) > 0


def test_no_cycles():
    g = _build_sample_graph()
    cycles = g.detect_cycles()
    assert len(cycles) == 0


def test_ascii_rendering():
    g = _build_sample_graph()
    output = g.to_ascii()
    assert "user-service" in output
    assert "api-gateway" in output


def test_isolated_service():
    g = DependencyGraph()
    g.add_service("lonely")
    distances = g.get_all_impacted({"lonely"})
    assert distances == {"lonely": 0}
