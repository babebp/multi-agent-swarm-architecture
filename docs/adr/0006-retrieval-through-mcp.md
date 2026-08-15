# ADR 0006: Keep retrieval as an MCP capability

- Status: Accepted
- Date: 2026-08-16

## Context

The researcher needs runbook evidence, but retrieval should remain separate from the handoff logic.

## Decision

Expose Qdrant search as the `search_docs` MCP tool. The swarm runtime consumes it during the research step, and the corpus is ingested locally with fast embeddings.

## Consequences

- Retrieval can be reused by other agent architectures.
- The corpus and collection need isolation when data classification requires it.
