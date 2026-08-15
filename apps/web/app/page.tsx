"use client";

import { useRef, useState } from "react";

type Handoff = { from: string; to: string; reason: string };
type Artifact = { agent: string; summary: string; artifact: string; confidence: number };
type Run = { role: "user" | "assistant"; text: string; handoffs?: Handoff[]; artifacts?: Artifact[] };

const example = "Build a REST API for managing idempotent payment intents with audit logs.";

export default function Home() {
  const [runs, setRuns] = useState<Run[]>([]);
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const sessionId = useRef(typeof crypto !== "undefined" ? crypto.randomUUID() : "default");

  async function submit(value = input) {
    const task = value.trim();
    if (!task || busy) return;
    setInput("");
    setRuns((items) => [...items, { role: "user", text: task }]);
    setBusy(true);
    try {
      const response = await fetch("/api/build", {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ task, session_id: sessionId.current }),
      });
      const data = await response.json();
      setRuns((items) => [
        ...items,
        {
          role: "assistant",
          text: data.reply ?? data.error ?? "The swarm could not complete the task.",
          handoffs: data.handoffs,
          artifacts: data.artifacts,
        },
      ]);
    } catch (error) {
      setRuns((items) => [...items, { role: "assistant", text: `Request failed: ${String(error)}` }]);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main style={{ maxWidth: 900, margin: "0 auto", padding: "48px 24px 24px", minHeight: "100vh", display: "flex", flexDirection: "column" }}>
      <div style={{ color: "#63d6c3", fontSize: 12, letterSpacing: 2, fontWeight: 700 }}>MULTI-AGENT REFERENCE ARCHITECTURE</div>
      <h1 style={{ fontSize: 38, margin: "12px 0 8px", letterSpacing: -1 }}>Swarm</h1>
      <p style={{ color: "#a7b0c2", fontSize: 16, lineHeight: 1.6, maxWidth: 760 }}>
        Researcher, Architect, Coder, and Reviewer autonomously hand a shared engineering task to the next specialist.
      </p>

      <button onClick={() => void submit(example)} disabled={busy} style={{ alignSelf: "flex-start", border: "1px solid #2d5960", background: "#12343b", color: "#bdf8ed", borderRadius: 999, padding: "9px 14px", cursor: busy ? "not-allowed" : "pointer", margin: "18px 0 28px" }}>
        Try the REST API task
      </button>

      <section style={{ flex: 1 }} aria-live="polite">
        {runs.length === 0 && <div style={{ color: "#71809a", border: "1px dashed #2d3a50", borderRadius: 14, padding: 24 }}>Submit a build task to watch autonomous handoffs.</div>}
        {runs.map((run, index) => (
          <article key={index} style={{ margin: "16px 0", padding: "16px 18px", borderRadius: 14, background: run.role === "user" ? "#172235" : "#101f2a", border: "1px solid #243149" }}>
            <div style={{ color: run.role === "user" ? "#75b7ff" : "#63d6c3", fontSize: 12, fontWeight: 700, letterSpacing: 1 }}>{run.role === "user" ? "TASK" : "SWARM RESULT"}</div>
            <div style={{ whiteSpace: "pre-wrap", marginTop: 8, lineHeight: 1.6 }}>{run.text}</div>
            {run.handoffs && run.handoffs.length > 0 && (
              <div style={{ marginTop: 18 }}>
                <div style={{ color: "#71809a", fontSize: 12, marginBottom: 8 }}>AUTONOMOUS HANDOFFS</div>
                <div style={{ display: "flex", gap: 8, flexWrap: "wrap" }}>
                  {run.handoffs.map((handoff, handoffIndex) => <span key={handoffIndex} style={{ background: "#193d59", color: "#87d5ff", borderRadius: 999, padding: "5px 9px", fontSize: 12 }}>{handoff.from} → {handoff.to}</span>)}
                </div>
              </div>
            )}
            {run.artifacts && run.artifacts.length > 0 && (
              <div style={{ marginTop: 18, display: "grid", gap: 8 }}>
                {run.artifacts.map((artifact) => <div key={artifact.agent} style={{ padding: 12, borderRadius: 10, background: "#152638" }}><div style={{ color: "#ffb454", fontSize: 12, fontWeight: 700 }}>{artifact.agent} · confidence {Math.round(artifact.confidence * 100)}%</div><div style={{ marginTop: 5, color: "#dbe5f5" }}>{artifact.artifact}</div></div>)}
              </div>
            )}
          </article>
        ))}
        {busy && <div style={{ color: "#71809a", padding: "8px 0" }}>Agents are handing off the task…</div>}
      </section>

      <form onSubmit={(event) => { event.preventDefault(); void submit(); }} style={{ display: "flex", gap: 10, padding: "24px 0 8px" }}>
        <input value={input} onChange={(event) => setInput(event.target.value)} placeholder="Describe the API or engineering task" style={{ flex: 1, padding: 14, borderRadius: 10, border: "1px solid #2d3a50", background: "#111a29", color: "inherit", fontSize: 15 }} />
        <button type="submit" disabled={busy} style={{ padding: "10px 20px", borderRadius: 10, border: 0, background: "#63d6c3", color: "#101722", fontWeight: 700, cursor: busy ? "not-allowed" : "pointer" }}>Run swarm</button>
      </form>
    </main>
  );
}
