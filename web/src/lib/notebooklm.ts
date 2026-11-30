import fs from "node:fs";
import path from "node:path";

export interface SyncedNoteMeta {
  note_id: string;
  title: string;
  slug: string;
  filename: string;
  tags: string[];
  citation_count: number;
  updated_at?: string | null;
  has_audio_overview: boolean;
}

export interface SyncManifest {
  notebook_id: string;
  notebook_title: string;
  format: "md" | "mdx";
  notes: SyncedNoteMeta[];
}

export interface CitationGraph {
  notebook_id: string;
  notebook_title: string;
  nodes: Array<{ id: string; kind: "source" | "note"; label: string }>;
  edges: Array<{ from: string; to: string; citation_id: string; locator: string }>;
  mermaid: string;
}

export function loadSyncedKnowledgeBase(syncDir: string): {
  manifest: SyncManifest;
  graph: CitationGraph;
} {
  const manifestRaw = fs.readFileSync(path.join(syncDir, "manifest.json"), "utf-8");
  const graphRaw = fs.readFileSync(path.join(syncDir, "citation-graph.json"), "utf-8");
  return {
    manifest: JSON.parse(manifestRaw) as SyncManifest,
    graph: JSON.parse(graphRaw) as CitationGraph,
  };
}
