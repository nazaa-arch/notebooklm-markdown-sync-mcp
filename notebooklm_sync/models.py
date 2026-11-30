"""Data models for NotebookLM notes, citations, and sync state."""

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class NotebookSource:
    """Represents a source document referenced in a NotebookLM notebook."""

    source_id: str
    title: str
    source_type: str = "article"
    url: Optional[str] = None
    author: Optional[str] = None
    published_at: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NotebookSource":
        return cls(
            source_id=str(data["source_id"]),
            title=str(data["title"]),
            source_type=str(data.get("source_type", "article")),
            url=data.get("url"),
            author=data.get("author"),
            published_at=data.get("published_at"),
        )


@dataclass
class Citation:
    """Represents an inline citation linking a note claim to a source."""

    citation_id: str
    source_id: str
    quote: str
    locator: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Citation":
        return cls(
            citation_id=str(data["citation_id"]),
            source_id=str(data["source_id"]),
            quote=str(data.get("quote", "")),
            locator=data.get("locator"),
        )


@dataclass
class NotebookNote:
    """Represents a research note or Audio Overview summary from NotebookLM."""

    note_id: str
    title: str
    body: str
    tags: List[str] = field(default_factory=list)
    citations: List[Citation] = field(default_factory=list)
    audio_overview_transcript: Optional[str] = None
    updated_at: Optional[str] = None

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NotebookNote":
        return cls(
            note_id=str(data["note_id"]),
            title=str(data["title"]),
            body=str(data.get("body", "")),
            tags=[str(t) for t in data.get("tags", [])],
            citations=[Citation.from_dict(c) for c in data.get("citations", [])],
            audio_overview_transcript=data.get("audio_overview_transcript"),
            updated_at=data.get("updated_at"),
        )


@dataclass
class NotebookExport:
    """Top-level payload representing a NotebookLM notebook export."""

    notebook_id: str
    notebook_title: str
    sources: List[NotebookSource] = field(default_factory=list)
    notes: List[NotebookNote] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "NotebookExport":
        return cls(
            notebook_id=str(data["notebook_id"]),
            notebook_title=str(data["notebook_title"]),
            sources=[NotebookSource.from_dict(s) for s in data.get("sources", [])],
            notes=[NotebookNote.from_dict(n) for n in data.get("notes", [])],
        )


@dataclass
class SyncResult:
    """Summary of an incremental Markdown/Next.js knowledge sync run."""

    created: List[str] = field(default_factory=list)
    updated: List[str] = field(default_factory=list)
    unchanged: List[str] = field(default_factory=list)
    removed: List[str] = field(default_factory=list)
    manifest_path: str = ""
    graph_path: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "created": self.created,
            "updated": self.updated,
            "unchanged": self.unchanged,
            "removed": self.removed,
            "manifest_path": self.manifest_path,
            "graph_path": self.graph_path,
        }
