# ADR 0002: Carry a shared context between agents

- Status: Accepted
- Date: 2026-08-16

## Context

Each handoff needs the original task, prior findings, artifacts, and handoff history. Passing only the latest message loses decisions and forces agents to repeat work.

## Decision

Store shared context, per-agent artifacts, and handoff history in the LangGraph state. Each agent receives a bounded textual representation of that state and appends a summary and artifact on completion.

## Consequences

- Agents can build on one another without direct agent-to-agent network calls.
- Context growth must be managed with summarization or durable artifact storage for large tasks.
- Shared context is a data boundary and must be redacted before entering a lower-trust agent.
