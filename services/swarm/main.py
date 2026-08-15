"""Shared-context Swarm runtime with autonomous agent handoffs."""

import json
import os
from contextlib import asynccontextmanager
from typing import TypedDict
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from handoff import AgentDecision, content_to_text, parse_decision

MAX_STEPS = 8
AGENTS = ("researcher", "architect", "coder", "reviewer")

AGENT_PROMPTS = {
    "researcher": "You investigate requirements, constraints, relevant runbooks, security concerns, and unknowns. Decide when enough research exists and hand off to the architect.",
    "architect": "You turn the research into a concrete API design: resources, contracts, data flow, boundaries, failure modes, and observability. Hand off to the coder when the design is actionable.",
    "coder": "You turn the design into an implementation plan with modules, interfaces, tests, migrations, and edge cases. Hand off to the reviewer when the plan is reviewable.",
    "reviewer": "You review the accumulated work for correctness, security, operational readiness, and missing requirements. Hand back to the coder when a concrete gap needs revision; finish when the plan is ready.",
}


class SwarmState(TypedDict, total=False):
    task: str
    session_id: str
    current_agent: str
    next_agent: str
    steps: int
    shared_context: str
    artifacts: dict[str, dict[str, object]]
    handoffs: list[dict[str, str]]
    final_answer: str


runtime: dict[str, object] = {}
callbacks: list[object] = []
if os.environ.get("LANGFUSE_PUBLIC_KEY"):
    from langfuse.langchain import CallbackHandler

    callbacks.append(CallbackHandler())


def build_prompt(agent: str, state: SwarmState, retrieved: str = "") -> str:
    context = state.get("shared_context", "")
    artifacts = json.dumps(state.get("artifacts", {}), ensure_ascii=False, default=str)
    handoffs = json.dumps(state.get("handoffs", []), ensure_ascii=False)
    return f"""You are the {agent.title()} agent in a shared-context engineering swarm.

Role: {AGENT_PROMPTS[agent]}

Original task:
{state['task']}

Shared context from previous agents:
{context or '(empty — you are first)'}

Artifacts by agent:
{artifacts}

Handoff history:
{handoffs}

New retrieved evidence:
{retrieved or '(none)'}

Return only valid JSON with exactly these fields:
{{
  "summary": "what you concluded",
  "artifact": "the useful design or implementation artifact",
  "handoff_to": "researcher|architect|coder|reviewer|finish",
  "confidence": 0.0
}}
"""


async def run_agent(agent: str, state: SwarmState) -> dict[str, object]:
    retrieved = ""
    if agent == "researcher" and runtime.get("search_tool") is not None:
        try:
            results = await runtime["search_tool"].ainvoke({"query": state["task"], "limit": 4})
            retrieved = content_to_text(results)
        except Exception as error:
            retrieved = f"retrieval unavailable: {type(error).__name__}"

    llm: ChatOpenAI = runtime["llm"]  # type: ignore[assignment]
    try:
        response = await llm.ainvoke([
            ("system", "You are a disciplined agent in an autonomous handoff workflow. Never claim to have executed external changes."),
            ("human", build_prompt(agent, state, retrieved)),
        ])
        decision = parse_decision(response.content, agent)
    except Exception as error:
        decision = AgentDecision(
            summary=f"{agent.title()} could not reach the model: {type(error).__name__}.",
            artifact="Model output unavailable; preserve the context for human review.",
            handoff_to="finish",
            confidence=0,
        )

    steps = state.get("steps", 0) + 1
    next_agent = decision.handoff_to
    if steps >= MAX_STEPS:
        next_agent = "finish"

    artifacts = dict(state.get("artifacts", {}))
    artifacts[agent] = {
        "summary": decision.summary,
        "artifact": decision.artifact,
        "confidence": decision.confidence,
    }
    handoffs = list(state.get("handoffs", []))
    if next_agent != "finish":
        handoffs.append({"from": agent, "to": next_agent, "reason": decision.summary})

    shared_context = (
        f"{state.get('shared_context', '')}\n\n[{agent}] {decision.summary}\nArtifact: {decision.artifact}"
    ).strip()
    return {
        "current_agent": agent,
        "next_agent": next_agent,
        "steps": steps,
        "shared_context": shared_context,
        "artifacts": artifacts,
        "handoffs": handoffs,
        "final_answer": decision.summary if next_agent == "finish" else "",
    }


def route(state: SwarmState) -> str:
    next_agent = state.get("next_agent", "finish")
    return next_agent if next_agent in (*AGENTS, "finish") else "finish"


def create_graph():
    graph = StateGraph(SwarmState)
    for agent in AGENTS:
        graph.add_node(agent, lambda state, agent=agent: run_agent(agent, state))
    graph.add_edge(START, "researcher")
    for agent in AGENTS:
        graph.add_conditional_edges(agent, route, {**{name: name for name in AGENTS}, "finish": END})
    return graph.compile(checkpointer=MemorySaver())


@asynccontextmanager
async def lifespan(app: FastAPI):
    runtime["llm"] = ChatOpenAI(
        model=os.environ.get("LLM_MODEL", "chat"),
        api_key=os.environ.get("LITELLM_API_KEY", ""),
        base_url=os.environ.get("LITELLM_BASE_URL", "http://litellm:4000"),
    )
    mcp = MultiServerMCPClient({
        "runbooks": {
            "transport": "streamable_http",
            "url": os.environ.get("MCP_URL", "http://mcp:8080/mcp"),
            "headers": {"Authorization": f"Bearer {os.environ.get('MCP_AUTH_TOKEN', '')}"},
        }
    })
    tools = await mcp.get_tools()
    runtime["search_tool"] = next((tool for tool in tools if tool.name == "search_docs"), None)
    runtime["graph"] = create_graph()
    yield


app = FastAPI(lifespan=lifespan)
AUTH_TOKEN = os.environ.get("SWARM_AUTH_TOKEN", "")


class BuildRequest(BaseModel):
    task: str = Field(min_length=10, max_length=8000)
    session_id: str = Field(default="default", min_length=1, max_length=200)


@app.post("/build")
async def build(request: Request, req: BuildRequest):
    if not AUTH_TOKEN or request.headers.get("authorization") != f"Bearer {AUTH_TOKEN}":
        return JSONResponse({"error": "unauthorized"}, status_code=401)
    try:
        result = await runtime["graph"].ainvoke(
            {"task": req.task, "session_id": req.session_id, "steps": 0, "shared_context": "", "artifacts": {}, "handoffs": []},
            config={"configurable": {"thread_id": req.session_id}, "callbacks": callbacks, "metadata": {"langfuse_session_id": req.session_id}},
        )
    except Exception as error:
        return JSONResponse({"error": f"{type(error).__name__}: {error}"}, status_code=502)
    return {"reply": result.get("final_answer") or result.get("shared_context", ""), "handoffs": result.get("handoffs", []), "artifacts": [{"agent": agent, **artifact} for agent, artifact in result.get("artifacts", {}).items()], "steps": result.get("steps", 0)}


@app.get("/health")
async def health():
    return {"ok": True, "service": "swarm", "max_steps": MAX_STEPS}
