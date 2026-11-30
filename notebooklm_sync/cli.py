"""CLI entry point for notebooklm-markdown-sync-mcp."""

import argparse
import json
from pathlib import Path
from typing import List, Optional

from .models import NotebookExport
from .syncer import NotebookLMSyncer, export_citation_graph


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="notebooklm-sync",
        description="Sinkronkan catatan dan sitasi NotebookLM ke Markdown/MDX dan Next.js.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sync_cmd = sub.add_parser("sync", help="Sinkronkan file ekspor JSON NotebookLM ke folder target")
    sync_cmd.add_argument("export_json", type=Path, help="Path ke file JSON ekspor NotebookLM")
    sync_cmd.add_argument("--out", type=Path, required=True, help="Direktori output Git/Next.js")
    sync_cmd.add_argument("--format", choices=["md", "mdx"], default="md")
    sync_cmd.add_argument("--prune", action="store_true", help="Hapus file catatan yang tidak ada lagi")

    diff_cmd = sub.add_parser("diff", help="Pratinjau perubahan sinkronisasi")
    diff_cmd.add_argument("export_json", type=Path)
    diff_cmd.add_argument("--out", type=Path, required=True)
    diff_cmd.add_argument("--format", choices=["md", "mdx"], default="md")

    graph_cmd = sub.add_parser("graph", help="Hasilkan diagram Mermaid & JSON grafik sitasi")
    graph_cmd.add_argument("export_json", type=Path)
    graph_cmd.add_argument("--mermaid", action="store_true", help="Cetak hanya diagram Mermaid")

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    payload = json.loads(args.export_json.read_text(encoding="utf-8"))
    notebook = NotebookExport.from_dict(payload)

    if args.command == "sync":
        syncer = NotebookLMSyncer(args.out, format_ext=args.format)
        res = syncer.sync(notebook, prune=args.prune)
        print(json.dumps(res.to_dict(), indent=2, ensure_ascii=False))
        return 0

    if args.command == "diff":
        syncer = NotebookLMSyncer(args.out, format_ext=args.format)
        print(json.dumps(syncer.diff(notebook), indent=2, ensure_ascii=False))
        return 0

    if args.command == "graph":
        graph = export_citation_graph(notebook)
        if args.mermaid:
            print(graph["mermaid"])
        else:
            print(json.dumps(graph, indent=2, ensure_ascii=False))
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
