"""Stateless stdio JSON-RPC 2.0 MCP server for NotebookLM-to-Markdown sync."""

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

from .models import NotebookExport
from .syncer import NotebookLMSyncer, export_citation_graph

TOOLS: List[Dict[str, Any]] = [
    {
        "name": "sync_notebooklm_notes",
        "description": "Sinkronkan ekspor JSON NotebookLM (catatan, sitasi, audio overview) ke Markdown/MDX dan manifest Next.js.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "export_json_path": {"type": "string"},
                "output_dir": {"type": "string"},
                "format": {"type": "string", "enum": ["md", "mdx"]},
                "prune": {"type": "boolean"},
            },
            "required": ["export_json_path", "output_dir"],
        },
    },
    {
        "name": "export_citation_graph",
        "description": "Hasilkan grafik sitasi (nodes, edges, dan diagram Mermaid) dari ekspor NotebookLM.",
        "inputSchema": {
            "type": "object",
            "properties": {"export_json_path": {"type": "string"}},
            "required": ["export_json_path"],
        },
    },
    {
        "name": "diff_sync_state",
        "description": "Pratinjau perubahan sinkronisasi (create/update/unchanged/remove) tanpa menulis file.",
        "inputSchema": {
            "type": "object",
            "properties": {
                "export_json_path": {"type": "string"},
                "output_dir": {"type": "string"},
                "format": {"type": "string", "enum": ["md", "mdx"]},
            },
            "required": ["export_json_path", "output_dir"],
        },
    },
    {
        "name": "list_synced_notes",
        "description": "Daftar catatan tersinkronisasi dari manifest.json pada direktori target.",
        "inputSchema": {
            "type": "object",
            "properties": {"output_dir": {"type": "string"}},
            "required": ["output_dir"],
        },
    },
]


def handle_tool_call(name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
    """Dispatch an MCP tool call and return structured JSON content."""
    if name == "sync_notebooklm_notes":
        payload = json.loads(
            Path(arguments["export_json_path"]).read_text(encoding="utf-8")
        )
        notebook = NotebookExport.from_dict(payload)
        syncer = NotebookLMSyncer(
            Path(arguments["output_dir"]), format_ext=arguments.get("format", "md")
        )
        return syncer.sync(notebook, prune=bool(arguments.get("prune", False))).to_dict()

    if name == "export_citation_graph":
        payload = json.loads(
            Path(arguments["export_json_path"]).read_text(encoding="utf-8")
        )
        return export_citation_graph(NotebookExport.from_dict(payload))

    if name == "diff_sync_state":
        payload = json.loads(
            Path(arguments["export_json_path"]).read_text(encoding="utf-8")
        )
        syncer = NotebookLMSyncer(
            Path(arguments["output_dir"]), format_ext=arguments.get("format", "md")
        )
        return syncer.diff(NotebookExport.from_dict(payload))

    if name == "list_synced_notes":
        syncer = NotebookLMSyncer(Path(arguments["output_dir"]))
        return {"notes": syncer.list_synced_notes()}

    raise ValueError(f"Unknown tool: {name}")


def process_request(request: Dict[str, Any]) -> Dict[str, Any]:
    """Process a single JSON-RPC 2.0 request dict."""
    req_id = request.get("id")
    method = request.get("method")
    params = request.get("params") or {}

    if method == "initialize":
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "serverInfo": {"name": "notebooklm-markdown-sync-mcp", "version": "0.1.0"},
                "capabilities": {"tools": {}},
            },
        }
    if method == "tools/list":
        return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": TOOLS}}
    if method == "tools/call":
        try:
            output = handle_tool_call(params["name"], params.get("arguments") or {})
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "content": [{"type": "text", "text": json.dumps(output, ensure_ascii=False)}]
                },
            }
        except Exception as exc:
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "error": {"code": -32000, "message": str(exc)},
            }
    return {
        "jsonrpc": "2.0",
        "id": req_id,
        "error": {"code": -32601, "message": f"Method not found: {method}"},
    }


def main() -> None:
    """Run stdio JSON-RPC loop."""
    for line in sys.stdin:
        stripped = line.strip()
        if not stripped:
            continue
        req = json.loads(stripped)
        if "id" not in req:
            continue
        resp = process_request(req)
        sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
