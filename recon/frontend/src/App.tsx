import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { askRecon, fetchEvents, fetchStats } from "./api";
import { useUi } from "./store";
import { Badge, Button, Card, Textarea } from "./components/ui";
import type { Action, ReconEvent } from "./types";

const MAYA = "I have a fix ready for the billing bug. How do I release on a Friday?";
const LABEL: Record<Action, string> = {
  allow: "Allowed",
  note: "Allowed with note",
  ask: "Asked questions",
  warn: "Warned",
  block: "Held back",
};
const FILTERS: (Action | "all")[] = ["all", "block", "warn", "ask", "note", "allow"];

function time(ts: string) {
  return new Date(ts).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function AskPanel() {
  const [text, setText] = useState("");
  const qc = useQueryClient();
  const select = useUi((s) => s.select);
  const mutation = useMutation({
    mutationFn: askRecon,
    onSuccess: (e) => {
      qc.invalidateQueries({ queryKey: ["events"] });
      qc.invalidateQueries({ queryKey: ["stats"] });
      select(e.id);
      setText("");
    },
  });
  return (
    <Card>
      <h2>Ask as Maya</h2>
      <Textarea value={text} onChange={(e) => setText(e.target.value)} placeholder="Type a question about how work gets done at Northwind" rows={3} />
      <div className="row">
        <Button disabled={!text.trim() || mutation.isPending} onClick={() => mutation.mutate(text)}>
          {mutation.isPending ? "Checking..." : "Ask Recon"}
        </Button>
        <Button variant="ghost" onClick={() => setText(MAYA)}>Use Maya's Friday question</Button>
      </div>
      {mutation.isError && <p className="error">{(mutation.error as Error).message}</p>}
    </Card>
  );
}

function Feed({ events }: { events: ReconEvent[] }) {
  const { selectedId, select, filter, setFilter } = useUi();
  const shown = events.filter((e) => filter === "all" || e.action === filter);
  return (
    <Card className="feed">
      <div className="filters" role="tablist">
        {FILTERS.map((f) => (
          <button key={f} className={`chip ${filter === f ? "on" : ""}`} onClick={() => setFilter(f)}>
            {f === "all" ? "All" : LABEL[f]}
          </button>
        ))}
      </div>
      {shown.length === 0 && <p className="muted">Nothing here yet. Ask a question above, or call Recon from Claude Desktop or Cursor.</p>}
      <ul>
        {shown.map((e) => (
          <li key={e.id}>
            <button className={`item ${selectedId === e.id ? "sel" : ""}`} onClick={() => select(e.id)}>
              <span className="item-top">
                <Badge tone={e.action}>{LABEL[e.action]}</Badge>
                <span className="muted">{e.user} at {time(e.ts)}</span>
              </span>
              <span className="item-q">{e.request}</span>
            </button>
          </li>
        ))}
      </ul>
    </Card>
  );
}

function Detail({ event }: { event: ReconEvent | undefined }) {
  if (!event) {
    return (
      <Card className="detail empty">
        <h2>What Recon did and why</h2>
        <p className="muted">Pick a request on the left to see the rules Recon found, its verdict, and the reply it gave.</p>
      </Card>
    );
  }
  const cited = new Set(event.verdict.rule_ids);
  return (
    <Card className="detail">
      <div className="detail-head">
        <Badge tone={event.action}>{LABEL[event.action]}</Badge>
        <span className="muted">{event.source} | {event.mode} mode</span>
      </div>
      <h3>Request</h3>
      <blockquote>{event.request}</blockquote>
      <h3>Why</h3>
      <p>{event.verdict.reason}</p>
      <p className="muted">
        Severity: {event.verdict.severity}. {event.verdict.intent_to_act_now ? "About to act now." : "Asking in general."}
      </p>
      <h3>Northwind rules Recon looked at</h3>
      <ul className="rules">
        {event.matched.map((m) => (
          <li key={m.id} className={cited.has(m.id) ? "hit" : ""}>
            <strong>{m.id}</strong> {m.title}
            {m.hard && <Badge tone="block">Hard rule</Badge>}
            {cited.has(m.id) && <Badge tone="warn">Conflicts</Badge>}
            <div className="muted">{m.text}</div>
          </li>
        ))}
      </ul>
      <h3>What Recon told {event.user}</h3>
      <pre className="reply">{event.reply}</pre>
    </Card>
  );
}

export default function App() {
  const events = useQuery({ queryKey: ["events"], queryFn: fetchEvents, refetchInterval: 3000 });
  const stats = useQuery({ queryKey: ["stats"], queryFn: fetchStats, refetchInterval: 3000 });
  const selectedId = useUi((s) => s.selectedId);
  const list = events.data ?? [];
  const selected = list.find((e) => e.id === selectedId) ?? list[0];

  return (
    <div className="app">
      <header>
        <h1>Recon</h1>
        <p>Keeps Northwind's AI use in line with how Northwind works.</p>
        {stats.data && (
          <dl className="stats">
            <div><dt>Checked</dt><dd>{stats.data.total}</dd></div>
            <div><dt>Held back</dt><dd>{stats.data.block}</dd></div>
            <div><dt>Warned</dt><dd>{stats.data.warn}</dd></div>
            <div><dt>Model</dt><dd>{stats.data.llm}</dd></div>
          </dl>
        )}
      </header>
      {events.isError && <p className="error">Cannot reach the Recon API. Start it with: uvicorn recon.api:app --port 8000</p>}
      <main>
        <section className="left">
          <AskPanel />
          <Feed events={list} />
        </section>
        <section className="right">
          <Detail event={selected} />
        </section>
      </main>
    </div>
  );
}
