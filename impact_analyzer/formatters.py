"""Output formatters for ImpactReport."""

from __future__ import annotations

import json
from dataclasses import asdict
from typing import Protocol

from impact_analyzer.analyzer import ImpactReport, ImpactType


class Formatter(Protocol):
    def format(self, report: ImpactReport) -> str: ...


class JsonFormatter:
    def format(self, report: ImpactReport) -> str:
        data = asdict(report)
        data["risk_level"] = report.risk_level
        data["total_impacted"] = report.total_impacted
        return json.dumps(data, indent=2)


class MarkdownFormatter:
    def format(self, report: ImpactReport) -> str:
        lines: list[str] = []
        risk_emoji = {"LOW": "🟢", "MEDIUM": "🟡", "HIGH": "🔴"}.get(
            report.risk_level, "⚪"
        )

        lines.append(f"# Release Impact Report {risk_emoji}")
        lines.append("")
        lines.append(
            f"**Risk Level:** {report.risk_level} | "
            f"**Changed:** {', '.join(report.changed_services)} | "
            f"**Total Impacted:** {report.total_impacted}"
        )
        lines.append("")

        # Visual impact map
        lines.append("## Impact Map")
        lines.append("")
        lines.append("```")
        for svc in report.impacted_services:
            if svc.impact_type == ImpactType.DIRECT:
                marker = "[CHANGED]"
            else:
                marker = f"[dist={svc.distance}]"
            indent = "  " * svc.distance
            lines.append(f"{indent}{marker} {svc.name} (helm: {svc.helm_release})")
        lines.append("```")
        lines.append("")

        # Impacted services table
        lines.append("## Impacted Services")
        lines.append("")
        lines.append("| Service | Impact | Distance | Helm Release |")
        lines.append("|---------|--------|----------|--------------|")
        for svc in report.impacted_services:
            lines.append(
                f"| {svc.name} | {svc.impact_type.value} | {svc.distance} | `{svc.helm_release}` |"
            )
        lines.append("")

        # Risk zones
        if report.risk_zones:
            lines.append("## Risk Zones")
            lines.append("")
            lines.append(
                "These services are direct dependents and should be monitored closely:"
            )
            lines.append("")
            for zone in report.risk_zones:
                lines.append(f"- {zone}")
            lines.append("")

        # Helm releases
        lines.append("## Helm Releases to Monitor")
        lines.append("")
        for hr in report.helm_releases:
            lines.append(f"- `{hr}`")
        lines.append("")

        # Infrastructure
        if report.infra_components:
            lines.append("## Infrastructure in Blast Radius")
            lines.append("")
            for ic in report.infra_components:
                lines.append(f"- {ic}")
            lines.append("")

        # Cycles
        if report.cycles_detected:
            lines.append("## Warnings")
            lines.append("")
            lines.append("Circular dependencies detected:")
            lines.append("")
            for cycle in report.cycles_detected:
                lines.append(f"- {' -> '.join(cycle)}")
            lines.append("")

        return "\n".join(lines)


class SummaryFormatter:
    def format(self, report: ImpactReport) -> str:
        return (
            f"[{report.risk_level}] Changing {', '.join(report.changed_services)} "
            f"impacts {report.total_impacted} service(s). "
            f"Helm releases: {', '.join(report.helm_releases)}. "
            f"Infrastructure: {', '.join(report.infra_components) or 'none'}."
        )


def get_formatter(name: str) -> Formatter:
    formatters: dict[str, Formatter] = {
        "json": JsonFormatter(),
        "markdown": MarkdownFormatter(),
        "summary": SummaryFormatter(),
    }
    if name not in formatters:
        raise ValueError(f"Unknown format: {name}. Choose from: {list(formatters)}")
    return formatters[name]
