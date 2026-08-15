# ADR 0001: Use autonomous handoff for collaborative engineering work

- Status: Accepted
- Date: 2026-08-16

## Context

Research, architecture, implementation planning, and review require different kinds of reasoning. A fixed supervisor can become a routing bottleneck, while a completely free-form swarm is difficult to inspect and contain.

## Decision

Use role-specific agents that return an explicit `handoff_to` decision. The next agent is selected from the current result and receives the accumulated shared context. The runtime records every handoff and enforces a maximum step count.

## Consequences

- Agents can hand work back when review finds a concrete gap.
- The handoff graph is autonomous but still observable and bounded.
- Context size, repeated loops, and ambiguous ownership require operational controls.
