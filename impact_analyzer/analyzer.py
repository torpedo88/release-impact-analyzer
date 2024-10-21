"""Core impact analysis engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from impact_analyzer.config import DependencyMapConfig
from impact_analyzer.graph import DependencyGraph


class ImpactType(str, Enum):
    DIRECT = "direct"
    DOWNSTREAM = "downstream"
    INFRASTRUCTURE = "infrastructure"


@dataclass(frozen=True)
class ImpactedService:
    name: str
    impact_type: ImpactType
    distance: int
    helm_release: str


@dataclass(frozen=True)
class ImpactReport:
    changed_services: list[str]
    impacted_services: list[ImpactedService]
    risk_zones: list[str]
    helm_releases: list[str]
    infra_components: list[str]
    cycles_detected: list[list[str]]

    @property
    def total_impacted(self) -> int:
        return len(self.impacted_services)

    @property
    def risk_level(self) -> str:
        count = self.total_impacted
        if count <= 1:
            return "LOW"
        if count <= 3:
            return "MEDIUM"
        return "HIGH"


class ImpactAnalyzer:
    """Analyzes the blast radius of changed services."""

    def __init__(self, config: DependencyMapConfig) -> None:
        self.config = config
        self.graph = self._build_graph()

    def _build_graph(self) -> DependencyGraph:
        graph = DependencyGraph()
        for svc in self.config.services:
            graph.add_service(svc.name)
            for dep in svc.depends_on:
                graph.add_dependency(svc.name, dep)
        return graph

    def analyze(self, changed_services: list[str]) -> ImpactReport:
        """Compute impact report for the given changed services."""
        changed_set = set(changed_services)
        distances = self.graph.get_all_impacted(changed_set)
        cycles = self.graph.detect_cycles()

        impacted: list[ImpactedService] = []
        helm_releases: set[str] = set()
        infra_set: set[str] = set()
        risk_zones: set[str] = set()

        for svc_name, dist in sorted(distances.items(), key=lambda x: (x[1], x[0])):
            svc_config = self.config.get_service(svc_name)
            if svc_config is None:
                continue

            if svc_name in changed_set:
                impact_type = ImpactType.DIRECT
            else:
                impact_type = ImpactType.DOWNSTREAM

            helm_releases.add(svc_config.helm_release)
            infra_set.update(svc_config.infrastructure)

            impacted.append(
                ImpactedService(
                    name=svc_name,
                    impact_type=impact_type,
                    distance=dist,
                    helm_release=svc_config.helm_release,
                )
            )

            if dist <= 1 and svc_name not in changed_set:
                risk_zones.add(svc_name)

        # Add infrastructure-level impacts for changed services
        for svc_name in changed_services:
            svc_config = self.config.get_service(svc_name)
            if svc_config:
                infra_set.update(svc_config.infrastructure)

        return ImpactReport(
            changed_services=changed_services,
            impacted_services=impacted,
            risk_zones=sorted(risk_zones),
            helm_releases=sorted(helm_releases),
            infra_components=sorted(infra_set),
            cycles_detected=cycles,
        )
