# Architecture

## Overview

Release Impact Analyzer is a static analysis tool that computes the blast radius of a service change by walking a dependency graph defined in YAML.

## Components

### ConfigLoader (`config.py`)

Parses `dependency-map.yaml` into typed dataclasses. Validates referential integrity: every `depends_on` entry must reference a known service, every `infrastructure` entry must reference a known infra component.

### DependencyGraph (`graph.py`)

A directed graph stored as two adjacency lists (forward and reverse). Forward edges go from a service to its dependencies. Reverse edges go from a dependency to the services that depend on it.

Key methods:
- `get_all_impacted(changed)` - BFS over reverse edges starting from the changed set. Returns a distance map.
- `detect_cycles()` - DFS-based cycle detection using a recursion stack.
- `to_ascii()` - Renders the graph as a tree from root nodes (services with no dependents).

### ImpactAnalyzer (`analyzer.py`)

Orchestrates the analysis:
1. Builds a `DependencyGraph` from config.
2. Runs BFS to find all impacted services and their distances.
3. Categorizes each impacted service as `direct` (distance 0) or `downstream` (distance > 0).
4. Collects Helm releases and infrastructure components in the blast radius.
5. Identifies risk zones (direct dependents at distance 1).

### Formatters (`formatters.py`)

Three output formats:
- **JSON** - Machine-readable, includes all fields plus computed `risk_level`.
- **Markdown** - Human-readable with an impact map, table, and sections for risk zones, Helm releases, and infrastructure.
- **Summary** - Single-line summary for CI logs.

### GitHubClient (`github_client.py`)

Posts or updates a PR comment using the GitHub API. Uses a hidden HTML marker (`<!-- release-impact-analyzer -->`) to identify its own comments for idempotent updates.

## Data Flow

```
dependency-map.yaml --> ConfigLoader --> DependencyMapConfig
                                              |
                                              v
CLI (changed services) -------> ImpactAnalyzer
                                     |
                                     v
                               ImpactReport
                                /    |    \
                             JSON  Markdown  Summary
                                     |
                               GitHubClient (optional)
```

## Design Decisions

### BFS over DFS

BFS naturally produces distance-ordered results. Distance maps directly to impact severity: distance 1 is a direct dependent, distance 2 is a transitive dependent, and so on. DFS would require post-processing to compute distances.

### Two adjacency lists

Storing both forward (service -> dependencies) and reverse (dependency -> dependents) edges avoids rebuilding the reverse map on every query. The memory overhead is negligible for typical microservice graphs (tens to low hundreds of nodes).

### Cycle tolerance

Real microservice graphs sometimes have cycles (A calls B for auth, B calls A for user data). The analyzer detects cycles and reports them as warnings but does not abort. BFS naturally handles cycles via its visited set.
