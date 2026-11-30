"""Core NotebookLM-to-Markdown/MDX sync engine and citation graph builder."""

import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from .models import NotebookExport, NotebookNote, NotebookSource, SyncResult


def slugify(text: str) -> str:
    """Convert a note title or ID into a clean kebab-case filename slug."""
    cleaned = re.sub(r"[^a-zA-Z0-9\s-]", "", text).strip().lower()
    slug = re.sub(r"[\s_]+", "-", cleaned)
    slug = re.sub(r"-{2,}", "-", slug).strip("-")
    return slug or "untitled-note"


def _yaml_escape(value: str) -> str:
    escaped = value.replace("\\", "\\\\").replace('"', '\\"')
    return f'"{escaped}"'


def _render_markdown(
    notebook: NotebookExport,
    note: NotebookNote,
    source_map: Dict[str, NotebookSource],
    format_ext: str = "md",
) -> str:
    """Render a NotebookLM note into Markdown/MDX with YAML frontmatter and citations."""
    lines: List[str] = ["---"]
    lines.append(f"id: {_yaml_escape(note.note_id)}")
    lines.append(f"notebook_id: {_yaml_escape(notebook.notebook_id)}")
    lines.append(f"notebook_title: {_yaml_escape(notebook.notebook_title)}")
    lines.append(f"title: {_yaml_escape(note.title)}")
    if note.updated_at:
        lines.append(f"updated_at: {_yaml_escape(note.updated_at)}")
    lines.append(f"format: {_yaml_escape(format_ext)}")
    if note.tags:
        lines.append("tags:")
        for tag in note.tags:
            lines.append(f"  - {_yaml_escape(tag)}")
    else:
        lines.append("tags: []")
    lines.append(f"citation_count: {len(note.citations)}")
    lines.append("---")
    lines.append("")
    lines.append(f"# {note.title}")
    lines.append("")
    lines.append(note.body.strip())

    if note.audio_overview_transcript:
        lines.append("")
        lines.append("## Audio Overview Transcript")
        lines.append("")
        lines.append(note.audio_overview_transcript.strip())

    if note.citations:
        lines.append("")
        lines.append("## Sitasi & Referensi Sumber")
        lines.append("")
        for idx, cit in enumerate(note.citations, start=1):
            src = source_map.get(cit.source_id)
            src_title = src.title if src else cit.source_id
            src_link = f"[{src_title}]({src.url})" if src and src.url else src_title
            locator = f" ({cit.locator})" if cit.locator else ""
            lines.append(f"{idx}. **{src_link}**{locator} — `{cit.citation_id}`")
            if cit.quote:
                lines.append(f"   > {cit.quote.strip()}")

    lines.append("")
    return "\n".join(lines)


def export_citation_graph(notebook: NotebookExport) -> Dict[str, Any]:
    """Build a structured citation graph and Mermaid diagram from a NotebookExport."""
    source_map = {s.source_id: s for s in notebook.sources}
    nodes: List[Dict[str, Any]] = []
    edges: List[Dict[str, str]] = []
    mermaid_lines: List[str] = ["flowchart LR"]

    for src in notebook.sources:
        nodes.append(
            {
                "id": src.source_id,
                "kind": "source",
                "label": src.title,
                "source_type": src.source_type,
                "url": src.url,
            }
        )
        safe_label = src.title.replace('"', "'")
        mermaid_lines.append(f'    {src.source_id}["Source: {safe_label}"]')

    for note in notebook.notes:
        nodes.append(
            {
                "id": note.note_id,
                "kind": "note",
                "label": note.title,
                "tags": note.tags,
            }
        )
        safe_note = note.title.replace('"', "'")
        mermaid_lines.append(f'    {note.note_id}["Note: {safe_note}"]')
        for cit in note.citations:
            if cit.source_id not in source_map:
                continue
            edges.append(
                {
                    "from": note.note_id,
                    "to": cit.source_id,
                    "citation_id": cit.citation_id,
                    "locator": cit.locator or "",
                }
            )
            mermaid_lines.append(
                f"    {note.note_id} -->|{cit.citation_id}| {cit.source_id}"
            )

    return {
        "notebook_id": notebook.notebook_id,
        "notebook_title": notebook.notebook_title,
        "nodes": nodes,
        "edges": edges,
        "mermaid": "\n".join(mermaid_lines),
    }


class NotebookLMSyncer:
    """Idempotent sync engine writing Markdown/MDX notes, manifest, and citation graph."""

    STATE_FILENAME = ".notebooklm-sync-state.json"

    def __init__(self, output_dir: Path, format_ext: str = "md") -> None:
        if format_ext not in ("md", "mdx"):
            raise ValueError("format_ext must be 'md' or 'mdx'")
        self.output_dir = Path(output_dir)
        self.format_ext = format_ext
        self.notes_dir = self.output_dir / "notes"
        self.state_path = self.output_dir / self.STATE_FILENAME

    def _load_state(self) -> Dict[str, Any]:
        if not self.state_path.exists():
            return {"notes": {}}
        return json.loads(self.state_path.read_text(encoding="utf-8"))

    def _save_state(self, state: Dict[str, Any]) -> None:
        self.state_path.write_text(
            json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )

    @staticmethod
    def _hash_text(content: str) -> str:
        return hashlib.sha256(content.encode("utf-8")).hexdigest()

    def sync(self, notebook: NotebookExport, prune: bool = False) -> SyncResult:
        """Synchronize NotebookLM notes into output_dir/notes with incremental diffing."""
        self.notes_dir.mkdir(parents=True, exist_ok=True)
        prev_state = self._load_state()
        prev_notes: Dict[str, Dict[str, str]] = prev_state.get("notes", {})
        new_notes: Dict[str, Dict[str, str]] = {}

        source_map = {s.source_id: s for s in notebook.sources}
        result = SyncResult()
        manifest_entries: List[Dict[str, Any]] = []

        for note in notebook.notes:
            filename = f"{slugify(note.title)}-{slugify(note.note_id)}.{self.format_ext}"
            target_path = self.notes_dir / filename
            rendered = _render_markdown(notebook, note, source_map, self.format_ext)
            digest = self._hash_text(rendered)

            prev_entry = prev_notes.get(note.note_id)
            if prev_entry is None or not target_path.exists():
                target_path.write_text(rendered, encoding="utf-8")
                result.created.append(filename)
            elif prev_entry.get("hash") != digest:
                target_path.write_text(rendered, encoding="utf-8")
                result.updated.append(filename)
            else:
                result.unchanged.append(filename)

            new_notes[note.note_id] = {"filename": filename, "hash": digest}
            manifest_entries.append(
                {
                    "note_id": note.note_id,
                    "title": note.title,
                    "slug": filename.rsplit(".", 1)[0],
                    "filename": filename,
                    "tags": note.tags,
                    "citation_count": len(note.citations),
                    "updated_at": note.updated_at,
                    "has_audio_overview": bool(note.audio_overview_transcript),
                }
            )

        if prune:
            for old_id, old_meta in prev_notes.items():
                if old_id not in new_notes:
                    old_file = self.notes_dir / old_meta["filename"]
                    if old_file.exists():
                        old_file.unlink()
                    result.removed.append(old_meta["filename"])

        manifest_path = self.output_dir / "manifest.json"
        manifest_payload = {
            "notebook_id": notebook.notebook_id,
            "notebook_title": notebook.notebook_title,
            "format": self.format_ext,
            "notes": manifest_entries,
        }
        manifest_path.write_text(
            json.dumps(manifest_payload, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

        graph_path = self.output_dir / "citation-graph.json"
        graph_payload = export_citation_graph(notebook)
        graph_path.write_text(
            json.dumps(graph_payload, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

        self._save_state({"notebook_id": notebook.notebook_id, "notes": new_notes})
        result.manifest_path = str(manifest_path)
        result.graph_path = str(graph_path)
        return result

    def list_synced_notes(self) -> List[Dict[str, Any]]:
        """Read the generated manifest.json if present."""
        manifest_path = self.output_dir / "manifest.json"
        if not manifest_path.exists():
            return []
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        return list(data.get("notes", []))

    def diff(self, notebook: NotebookExport) -> Dict[str, List[str]]:
        """Preview created, updated, unchanged, and removable notes without writing."""
        prev_notes = self._load_state().get("notes", {})
        source_map = {s.source_id: s for s in notebook.sources}
        report: Dict[str, List[str]] = {
            "would_create": [],
            "would_update": [],
            "unchanged": [],
            "would_remove": [],
        }
        seen_ids = set()
        for note in notebook.notes:
            seen_ids.add(note.note_id)
            filename = f"{slugify(note.title)}-{slugify(note.note_id)}.{self.format_ext}"
            rendered = _render_markdown(notebook, note, source_map, self.format_ext)
            digest = self._hash_text(rendered)
            prev_entry = prev_notes.get(note.note_id)
            if prev_entry is None:
                report["would_create"].append(filename)
            elif prev_entry.get("hash") != digest:
                report["would_update"].append(filename)
            else:
                report["unchanged"].append(filename)

        for old_id, old_meta in prev_notes.items():
            if old_id not in seen_ids:
                report["would_remove"].append(old_meta["filename"])
        return report
