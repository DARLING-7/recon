export type Action = "allow" | "note" | "ask" | "warn" | "block";

export interface MatchedRule {
  id: string;
  title: string;
  text: string;
  source: string;
  hard: boolean;
  score: number;
}

export interface Verdict {
  conflict: boolean;
  rule_ids: string[];
  severity: "none" | "low" | "medium" | "high";
  intent_to_act_now: boolean;
  needs_clarification: boolean;
  reason: string;
}

export interface ReconEvent {
  id: string;
  ts: string;
  user: string;
  source: string;
  request: string;
  matched: MatchedRule[];
  verdict: Verdict;
  action: Action;
  reply: string;
  mode: "gemini" | "offline" | "mixed";
}

export interface Stats {
  total: number;
  allow: number;
  note: number;
  ask: number;
  warn: number;
  block: number;
  llm: "gemini" | "offline";
}
