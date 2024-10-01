# Release Impact Analyzer

Analyzes the blast radius of a release before deployment.

## Why I Built This

Every platform team I have worked with has had the same problem: engineers deploy a service and have no idea what downstream systems will break. A "small change" to `auth-service` quietly takes down the API gateway, the notification pipeline, and half the checkout flow. Post-mortems always end with "we didn't realize X depended on Y."

This tool makes the blast radius visible **before** you deploy.

## Problem Statement

Modern microservice architectures create implicit dependency chains that are difficult to reason about manually. When a team releases `user-service`, they need to know:

- Which services directly depend on it?
- Which services are transitively affected?
- What shared infrastructure (databases, caches, queues) is in the blast radius?
- Which Helm releases need monitoring during rollout?

Release Impact Analyzer answers all of these questions by walking a dependency graph defined in a simple YAML config.

## Architecture

```
dependency-map.yaml
        |
        v
  +-------------+       +-----------------+
  | ConfigLoader | ----> | DependencyGraph |
  +-------------+       +-----------------+
                                |
                                v
                       +-----------------+
                       | ImpactAnalyzer  |
                       +-----------------+
                                |
                                v
                       +-----------------+
                       |  ImpactReport   |
                       +-----------------+
                          /    |    \
                         v     v     v
                      JSON  Markdown  Summary
                                |
                                v
                        GitHub PR Comment
```

1. **ConfigLoader** reads `dependency-map.yaml` and validates it.
2. **DependencyGraph** builds an adjacency list and provides traversal methods (BFS).
3. **ImpactAnalyzer** takes a list of changed services, walks the graph, and categorizes impact.
4. **Formatters** render the `ImpactReport` as JSON, Markdown, or a one-line summary.
5. **GitHubClient** optionally posts the Markdown report as a PR comment.

## Usage

### CLI

```bash
# Analyze impact of changing auth-service
release-impact analyze --config dependency-map.yaml --changed-services auth-service

# Multiple services, Markdown output
release-impact analyze --config dependency-map.yaml \
  --changed-services auth-service,user-service \
  --output-format markdown

# Post result as a PR comment
release-impact analyze --config dependency-map.yaml \
  --changed-services user-service \
  --output-format markdown \
  --pr-comment 42

# Print the dependency graph
release-impact graph --config dependency-map.yaml

# Validate config
release-impact validate --config dependency-map.yaml
```

### As a Library

```python
from impact_analyzer.config import load_config
from impact_analyzer.analyzer import ImpactAnalyzer

config = load_config("dependency-map.yaml")
analyzer = ImpactAnalyzer(config)
report = analyzer.analyze(["auth-service"])

for svc in report.impacted_services:
    print(f"{svc.name} ({svc.impact_type})")
```

### GitHub Actions

The included workflow runs on every PR and comments with the impact report. See `.github/workflows/impact-analysis.yml`.

## Design Tradeoffs

| Decision | Why |
|---|---|
| **YAML config over runtime discovery** | Keeps the tool deterministic and reviewable in version control. Runtime service-mesh discovery would be more accurate but adds operational complexity and makes the tool non-portable. |
| **BFS over DFS for traversal** | BFS naturally produces results ordered by distance from the changed service, which maps well to "direct vs. transitive" impact categorization. |
| **Adjacency list over matrix** | Microservice graphs are sparse. Adjacency lists use O(V+E) space vs. O(V^2) for matrices. |
| **No weighted edges** | Kept the model simple. A future version could add criticality weights to edges to compute a risk score. |
| **Cycle detection as a warning, not an error** | Circular dependencies exist in real systems (A calls B, B calls A for different endpoints). The tool warns but still produces a report. |

## Installation

```bash
pip install -e .
```

## Development

```bash
make install
make test
make lint
```

## License

MIT
