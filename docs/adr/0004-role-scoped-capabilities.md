# ADR 0004: Keep agent capabilities role-scoped

- Status: Accepted
- Date: 2026-08-16

## Context

Agents in a swarm should not all have the same authority. Research requires evidence retrieval; coding and review require reasoning over artifacts but no production mutation in this reference implementation.

## Decision

Expose MCP retrieval to the researcher and keep the workflow analysis-only. The role prompt and code define the allowed transition targets. External write actions are intentionally absent.

## Consequences

- A compromised or confused agent has a smaller blast radius.
- Adding implementation or deployment tools later requires a separate authorization decision.
