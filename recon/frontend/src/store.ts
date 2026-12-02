import { create } from "zustand";
import type { Action } from "./types";

interface UiState {
  selectedId: string | null;
  filter: Action | "all";
  select: (id: string | null) => void;
  setFilter: (f: Action | "all") => void;
}

export const useUi = create<UiState>((set) => ({
  selectedId: null,
  filter: "all",
  select: (selectedId) => set({ selectedId }),
  setFilter: (filter) => set({ filter }),
}));
