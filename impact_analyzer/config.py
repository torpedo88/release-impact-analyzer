"""Configuration loader for dependency-map.yaml."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class InfraComponent:
    name: str
    type: str


@dataclass(frozen=True)
class ServiceConfig:
    name: str
    type: str
    helm_release: str
    depends_on: list[str] = field(default_factory=list)
    infrastructure: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class DependencyMapConfig:
    version: str
    services: list[ServiceConfig]
    infrastructure: list[InfraComponent]

    def get_service(self, name: str) -> ServiceConfig | None:
        for svc in self.services:
            if svc.name == name:
                return svc
        return None

    def service_names(self) -> set[str]:
        return {svc.name for svc in self.services}

    def infra_names(self) -> set[str]:
        return {ic.name for ic in self.infrastructure}


class ConfigValidationError(Exception):
    """Raised when the dependency map config is invalid."""


def load_config(path: str | Path) -> DependencyMapConfig:
    """Load and parse a dependency-map.yaml file."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    with open(path) as f:
        raw: dict[str, Any] = yaml.safe_load(f)

    return _parse_config(raw)


def _parse_config(raw: dict[str, Any]) -> DependencyMapConfig:
    if not isinstance(raw, dict):
        raise ConfigValidationError("Config must be a YAML mapping")

    version = str(raw.get("version", "1.0"))

    infra_components: list[InfraComponent] = []
    for item in raw.get("infrastructure", []):
        infra_components.append(InfraComponent(name=item["name"], type=item["type"]))

    services: list[ServiceConfig] = []
    for item in raw.get("services", []):
        services.append(
            ServiceConfig(
                name=item["name"],
                type=item.get("type", "application"),
                helm_release=item.get("helm_release", item["name"]),
                depends_on=list(item.get("depends_on", [])),
                infrastructure=list(item.get("infrastructure", [])),
            )
        )

    return DependencyMapConfig(
        version=version,
        services=services,
        infrastructure=infra_components,
    )


def validate_config(config: DependencyMapConfig) -> list[str]:
    """Return a list of validation errors. Empty list means valid."""
    errors: list[str] = []
    known_services = config.service_names()
    known_infra = config.infra_names()

    for svc in config.services:
        for dep in svc.depends_on:
            if dep not in known_services:
                errors.append(
                    f"Service '{svc.name}' depends on unknown service '{dep}'"
                )
        for infra in svc.infrastructure:
            if infra not in known_infra:
                errors.append(
                    f"Service '{svc.name}' references unknown infrastructure '{infra}'"
                )

    # Check for duplicate service names
    seen: set[str] = set()
    for svc in config.services:
        if svc.name in seen:
            errors.append(f"Duplicate service name: '{svc.name}'")
        seen.add(svc.name)

    return errors
