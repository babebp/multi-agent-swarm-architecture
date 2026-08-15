const SWARM_URL = process.env.SWARM_URL ?? "http://swarm:8000";
const SWARM_AUTH_TOKEN = process.env.SWARM_AUTH_TOKEN ?? "";

export const dynamic = "force-dynamic";

export async function POST(req: Request) {
  let body: unknown;
  try { body = await req.json(); } catch { return Response.json({ error: "invalid JSON body" }, { status: 400 }); }
  if (typeof body !== "object" || body === null || typeof (body as { task?: unknown }).task !== "string" || !(body as { task: string }).task.trim()) {
    return Response.json({ error: "task is required" }, { status: 400 });
  }
  const input = body as { task: string; session_id?: string };
  try {
    const response = await fetch(`${SWARM_URL}/build`, {
      method: "POST",
      headers: { "content-type": "application/json", authorization: `Bearer ${SWARM_AUTH_TOKEN}` },
      body: JSON.stringify({ task: input.task, session_id: input.session_id ?? "web-session" }),
      cache: "no-store",
    });
    return new Response(response.body, { status: response.status, headers: { "content-type": "application/json" } });
  } catch { return Response.json({ error: "swarm unavailable" }, { status: 502 }); }
}
