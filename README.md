# Swarm — Autonomous Handoff Multi-Agent Architecture

An open-source reference architecture for a production-minded multi-agent system using the **Swarm / Autonomous Handoff** pattern.

The agents share a working context but do not sit behind a central router. Each agent owns its expertise and decides which agent should receive the work next. A bounded LangGraph state machine makes those autonomous handoffs observable and prevents an accidental infinite loop.

## Architecture

```mermaid
flowchart LR
    browser[Next.js UI] --> proxy[Server-side API proxy]
    proxy --> swarm[Swarm Runtime\nLangGraph]
    swarm --> researcher[Researcher]
    researcher -->|handoff| architect[Architect]
    architect -->|handoff| coder[Coder]
    coder -->|handoff| reviewer[Reviewer]
    reviewer -->|revise| coder
    reviewer -->|approved| done[Synthesized Build Plan]
    researcher --> mcp[MCP retrieval]
    mcp --> qdrant[(Qdrant)]
    swarm --> gateway[LiteLLM Gateway]
    gateway --> provider[LLM provider API]
    swarm -. traces .-> langfuse[Langfuse]
```

The key property is the handoff decision. The runtime records every `from → to` transition and shares the accumulated research, design, implementation plan, and review findings with the next agent.

## Example use case

The demo treats a request to build a REST API as a collaborative engineering task:

| Agent | Owns | Typical handoff |
| --- | --- | --- |
| Researcher | requirements, constraints, relevant runbooks | Architect |
| Architect | API shape, boundaries, data flow, risks | Coder |
| Coder | implementation plan, modules, tests, edge cases | Reviewer |
| Reviewer | correctness, security, missing requirements | Coder or finish |

The reviewer can hand work back to the coder when the implementation plan has a gap. That loop is intentional: the next agent is chosen from the current result, not from a hard-coded linear pipeline.

## Shared context and handoff contract

Every agent returns the same decision shape:

```json
{
  "summary": "The API needs idempotent POST semantics and request tracing.",
  "artifact": "Add an API contract, persistence boundary, and integration tests.",
  "handoff_to": "coder",
  "confidence": 0.88
}
```

The runtime appends the decision to shared context and emits a handoff record. `MAX_STEPS` is a runtime guardrail. If an agent keeps handing work around, the graph stops and returns the accumulated context for human review.

## Stack

| Layer | Choice | Responsibility |
| --- | --- | --- |
| UI | Next.js | task submission and handoff timeline |
| Agent runtime | LangGraph + FastAPI | shared state, autonomous routing, guardrails |
| Agents | role-specific prompts | research, design, coding, review |
| Retrieval | MCP + Qdrant | runbook and architecture evidence |
| AI gateway | LiteLLM | model access and policy boundary |
| Observability | Langfuse | traces, sessions, and handoff metadata |

Model access is behind the gateway so the handoff contract is independent from a particular provider.

## Security boundaries

- The browser calls only the Next.js server-side proxy.
- The proxy authenticates to the Swarm Runtime with a service token.
- Agent capabilities are role-scoped by code and prompt; agents do not receive arbitrary tools.
- The v1 workflow is analysis-only and does not mutate external systems.
- The graph has a maximum step count and returns uncertainty instead of looping forever.
- Replace demo bearer tokens with workload identity, JWT validation, or mTLS before production use.

## Run locally

```bash
cp .env.example .env
# Put a real provider key in .env before submitting a task.
docker compose up -d --build
docker compose exec mcp python ingest.py
```

Open [http://localhost:3000](http://localhost:3000) and try:

```text
Build a REST API for managing idempotent payment intents with audit logs.
```

The UI shows the handoff timeline and each agent's accumulated artifact. Langfuse traces are enabled when its keys are present.

To run beside another local stack:

```bash
WEB_PORT=3001 LITELLM_PORT=4001 docker compose up -d --build
```

## Repository map

```text
apps/web/              Next.js UI and server-side proxy
services/swarm/        shared-context agents and handoff graph
services/mcp-qdrant/   MCP retrieval server and ingestion job
gateway/               LiteLLM model gateway configuration
docs/adr/              architecture decision records
docs/runbooks/         synthetic engineering corpus for the demo
```

## Production hardening path

1. persist graph checkpoints in a durable store;
2. add per-agent budgets, timeouts, cancellation, and retry policy;
3. validate handoff decisions against authorization and allowed transitions;
4. add evaluation datasets for handoff quality and reviewer-loop behavior;
5. add PII redaction and policy enforcement before sharing context across agents;
6. isolate tools and data sources according to their classification.

The decisions behind this repository are recorded in [docs/adr](./docs/adr).
