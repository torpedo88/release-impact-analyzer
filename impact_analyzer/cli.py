"""CLI interface using Click."""

from __future__ import annotations

import sys

import click

from impact_analyzer.analyzer import ImpactAnalyzer
from impact_analyzer.config import load_config, validate_config
from impact_analyzer.formatters import get_formatter
from impact_analyzer.github_client import GitHubClient


@click.group()
def cli() -> None:
    """Release Impact Analyzer - understand your blast radius before deploying."""


@cli.command()
@click.option(
    "--config",
    "config_path",
    required=True,
    type=click.Path(exists=True),
    help="Path to dependency-map.yaml",
)
@click.option(
    "--changed-services",
    required=True,
    type=str,
    help="Comma-separated list of changed service names",
)
@click.option(
    "--output-format",
    type=click.Choice(["json", "markdown", "summary"]),
    default="summary",
    help="Output format",
)
@click.option(
    "--pr-comment",
    type=int,
    default=None,
    help="Post result as a comment on this PR number",
)
def analyze(
    config_path: str,
    changed_services: str,
    output_format: str,
    pr_comment: int | None,
) -> None:
    """Analyze the blast radius of changed services."""
    config = load_config(config_path)
    errors = validate_config(config)
    if errors:
        for err in errors:
            click.echo(f"Config error: {err}", err=True)
        sys.exit(1)

    services = [s.strip() for s in changed_services.split(",") if s.strip()]
    if not services:
        click.echo("No services specified.", err=True)
        sys.exit(1)

    analyzer = ImpactAnalyzer(config)
    report = analyzer.analyze(services)

    formatter = get_formatter(output_format)
    output = formatter.format(report)
    click.echo(output)

    if pr_comment is not None:
        md_output = get_formatter("markdown").format(report)
        try:
            client = GitHubClient.from_env()
            client.post_pr_comment(pr_comment, md_output)
            click.echo(f"Posted impact report to PR #{pr_comment}")
        except EnvironmentError as exc:
            click.echo(f"Skipping PR comment: {exc}", err=True)


@cli.command()
@click.option(
    "--config",
    "config_path",
    required=True,
    type=click.Path(exists=True),
    help="Path to dependency-map.yaml",
)
def graph(config_path: str) -> None:
    """Print the dependency graph as ASCII."""
    config = load_config(config_path)
    analyzer = ImpactAnalyzer(config)
    click.echo(analyzer.graph.to_ascii())


@cli.command()
@click.option(
    "--config",
    "config_path",
    required=True,
    type=click.Path(exists=True),
    help="Path to dependency-map.yaml",
)
def validate(config_path: str) -> None:
    """Validate the dependency map config."""
    config = load_config(config_path)
    errors = validate_config(config)
    if errors:
        for err in errors:
            click.echo(f"ERROR: {err}", err=True)
        sys.exit(1)
    else:
        click.echo(f"Config is valid. {len(config.services)} services, "
                    f"{len(config.infrastructure)} infrastructure components.")


def main() -> None:
    cli()


if __name__ == "__main__":
    main()
