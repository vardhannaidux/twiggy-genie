import { API_URL } from "@/lib/api";

export const dynamic = "force-dynamic";
export const maxDuration = 60;

/** Vercel calls this each morning (vercel.json), because a sleeping server cannot wake itself. */
export async function GET() {
  const giveUp = Date.now() + 50_000;
  while (Date.now() < giveUp) {
    const signal = AbortSignal.timeout(Math.max(1, giveUp - Date.now()));
    const answer = await fetch(`${API_URL}/healthz`, { cache: "no-store", signal }).catch(() => null);
    if (answer?.ok) return Response.json({ awake: true });
    await new Promise((resolve) => setTimeout(resolve, 2_000));
  }
  return Response.json({ awake: false }, { status: 503 });
}
