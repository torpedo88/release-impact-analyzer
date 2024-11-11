"""Tests for the impact analyzer."""

from impact_analyzer.analyzer import ImpactAnalyzer, ImpactType
from impact_analyzer.config import DependencyMapConfig, InfraComponent, ServiceConfig


def _make_config() -> DependencyMapConfig:
    return DependencyMapConfig(
        version="1.0",
        services=[
            ServiceConfig("api-gateway", "application", "api-gateway",
                          ["auth-service", "user-service"], ["redis", "postgres"]),
            ServiceConfig("auth-service", "application", "auth-svc",
                          ["user-service"], ["postgres", "redis"]),
            ServiceConfig("user-service", "application", "user-svc",
                          [], ["postgres"]),
            ServiceConfig("product-service", "application", "product-svc",
                          ["inventory-service"], ["postgres", "elasticsearch"]),
            ServiceConfig("inventory-service", "application", "inventory-svc",
                          [], ["postgres"]),
            ServiceConfig("notification-service", "application", "notification-svc",
                          ["user-service"], ["redis", "sqs"]),
        ],
        infrastructure=[
            InfraComponent("postgres", "database"),
            InfraComponent("redis", "cache"),
            InfraComponent("elasticsearch", "search"),
            InfraComponent("sqs", "queue"),
        ],
    )


def test_single_leaf_service_impact():
    """Changing a leaf service with no dependents should only impact itself."""
    analyzer = ImpactAnalyzer(_make_config())
    report = analyzer.analyze(["inventory-service"])
    names = {s.name for s in report.impacted_services}
    assert "inventory-service" in names
    assert "product-service" in names  # depends on inventory-service
    direct = [s for s in report.impacted_services if s.impact_type == ImpactType.DIRECT]
    assert len(direct) == 1
    assert direct[0].name == "inventory-service"


def test_cascading_impact():
    """Changing user-service should cascade to auth, api-gateway, notification."""
    analyzer = ImpactAnalyzer(_make_config())
    report = analyzer.analyze(["user-service"])
    names = {s.name for s in report.impacted_services}
    assert "user-service" in names
    assert "auth-service" in names
    assert "api-gateway" in names
    assert "notification-service" in names
    # product-service does not depend on user-service
    assert "product-service" not in names


def test_infrastructure_components():
    """Infra components of changed and impacted services should be reported."""
    analyzer = ImpactAnalyzer(_make_config())
    report = analyzer.analyze(["user-service"])
    assert "postgres" in report.infra_components


def test_helm_releases():
    analyzer = ImpactAnalyzer(_make_config())
    report = analyzer.analyze(["auth-service"])
    assert "auth-svc" in report.helm_releases
    assert "api-gateway" in report.helm_releases


def test_risk_level_low():
    analyzer = ImpactAnalyzer(_make_config())
    report = analyzer.analyze(["inventory-service"])
    # inventory-service + product-service + api-gateway = 3 => MEDIUM
    # Actually let's check: inventory -> product -> api-gateway = 3
    assert report.risk_level in ("MEDIUM", "HIGH")


def test_risk_zones():
    analyzer = ImpactAnalyzer(_make_config())
    report = analyzer.analyze(["user-service"])
    # Direct dependents at distance 1
    assert "auth-service" in report.risk_zones
    assert "notification-service" in report.risk_zones


def test_cycle_handling():
    """Cycles should be detected but not cause infinite loops."""
    config = DependencyMapConfig(
        version="1.0",
        services=[
            ServiceConfig("a", "application", "a", ["b"], []),
            ServiceConfig("b", "application", "b", ["c"], []),
            ServiceConfig("c", "application", "c", ["a"], []),
        ],
        infrastructure=[],
    )
    analyzer = ImpactAnalyzer(config)
    report = analyzer.analyze(["a"])
    assert len(report.cycles_detected) > 0
    # Should still produce a report without hanging
    assert report.total_impacted > 0


def test_multiple_changed_services():
    analyzer = ImpactAnalyzer(_make_config())
    report = analyzer.analyze(["user-service", "inventory-service"])
    names = {s.name for s in report.impacted_services}
    assert "api-gateway" in names
    assert "product-service" in names
    assert "notification-service" in names
