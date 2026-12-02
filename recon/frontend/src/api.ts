import type { ReconEvent, Stats } from "./types";

async function json<T>(res: Response): Promise<T> {
  if (!res.ok) throw new Error(`Request failed (${res.status}). Is the backend running on port 8000?`);
  return res.json() as Promise<T>;
}

export const fetchEvents = () => fetch("/api/events").then((r) => json<ReconEvent[]>(r));
export const fetchStats = () => fetch("/api/stats").then((r) => json<Stats>(r));
export const askRecon = (question: string, user = "maya") =>
  fetch("/api/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question, user }),
  }).then((r) => json<ReconEvent>(r));
