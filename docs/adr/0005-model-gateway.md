# ADR 0005: Route model access through one gateway

- Status: Accepted
- Date: 2026-08-16

## Context

All agents need model access, but provider credentials and routing policy should not be duplicated in the runtime.

## Decision

Use LiteLLM as the internal OpenAI-compatible gateway. The swarm runtime holds only a gateway key and uses a stable model name.

## Consequences

- Provider credentials, routing, and budgets have one boundary.
- The gateway is a shared dependency that needs its own health and capacity monitoring.
