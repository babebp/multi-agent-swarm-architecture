# ADR 0003: Bound autonomous routing with a maximum step count

- Status: Accepted
- Date: 2026-08-16

## Context

Autonomous handoff creates a useful reviewer-to-coder loop, but a malformed model decision can cause an infinite loop or unbounded cost.

## Decision

The runtime allows at most eight agent steps per request. Invalid handoff targets route to finish, and reaching the limit returns accumulated work for human review.

## Consequences

- Cost and latency have an explicit upper bound.
- A complex task may finish with an incomplete artifact and require a follow-up run.
- Production deployments should add per-agent timeouts, budgets, cancellation, and policy validation.
