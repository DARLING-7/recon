// Thin wrappers so the whole app imports its primitives from one place.
// TODO(beui Pro): replace the bodies below with the matching beui Pro components
// (Button, Badge, Card, Textarea). Call sites stay unchanged.
import type { ButtonHTMLAttributes, HTMLAttributes, TextareaHTMLAttributes } from "react";

export function Button({ variant = "primary", className = "", ...p }: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "ghost" }) {
  return <button className={`btn btn-${variant} ${className}`} {...p} />;
}

export function Badge({ tone, children }: { tone: string; children: React.ReactNode }) {
  return <span className={`badge tone-${tone}`}>{children}</span>;
}

export function Card({ className = "", ...p }: HTMLAttributes<HTMLDivElement>) {
  return <div className={`card ${className}`} {...p} />;
}

export function Textarea(p: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea className="textarea" {...p} />;
}
