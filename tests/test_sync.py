import json
import tempfile
import unittest
from pathlib import Path

from notebooklm_sync.cli import main as cli_main
from notebooklm_sync.mcp_server import process_request
from notebooklm_sync.models import NotebookExport
from notebooklm_sync.syncer import NotebookLMSyncer, export_citation_graph


SAMPLE_PAYLOAD = {
    "notebook_id": "nb-001",
    "notebook_title": "Riset Regulasi AI & MCP 2026",
    "sources": [
        {
            "source_id": "src_1",
            "title": "Google Open Source Blog: AAIF & MCP",
            "source_type": "article",
            "url": "https://opensource.googleblog.com/2026/11/scaling-ai-agents-open-standards-mcp-aaif.html",
        },
        {
            "source_id": "src_2",
            "title": "UU No. 27 Tahun 2022 (UU PDP)",
            "source_type": "regulation",
            "url": "https://peraturan.bpk.go.id/Details/229798/uu-no-27-tahun-2022",
        },
    ],
    "notes": [
        {
            "note_id": "note_1",
            "title": "Progressive Disclosure MCP",
            "body": "Stateless MCP dan Agent Skills mencegah tool bloat melalui pemuatan konteks bertahap.",
            "tags": ["mcp", "aaif"],
            "updated_at": "2026-11-30",
            "audio_overview_transcript": "Host A: MCP kini bersifat stateless di bawah AAIF.",
            "citations": [
                {
                    "citation_id": "cit_1",
                    "source_id": "src_1",
                    "quote": "Progressive disclosure prevents tool bloat across large skill catalogs.",
                    "locator": "Section 2",
                }
            ],
        },
        {
            "note_id": "note_2",
            "title": "Ringkasan Minimisasi Data",
            "body": "Dataset LLM wajib disaring sebelum diproses oleh agen eksternal.",
            "tags": ["uupdp", "privacy"],
            "citations": [
                {
                    "citation_id": "cit_2",
                    "source_id": "src_2",
                    "quote": "Pemrosesan data pribadi wajib terbatas dan spesifik.",
                    "locator": "Pasal 16",
                }
            ],
        },
    ],
}


class NotebookLMSyncTests(unittest.TestCase):
    def test_incremental_sync_and_prune(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            out_dir = Path(tmp) / "kb"
            notebook = NotebookExport.from_dict(SAMPLE_PAYLOAD)
            syncer = NotebookLMSyncer(out_dir, format_ext="mdx")

            first = syncer.sync(notebook)
            self.assertEqual(len(first.created), 2)
            self.assertEqual(len(first.updated), 0)
            self.assertTrue((out_dir / "manifest.json").exists())
            self.assertTrue((out_dir / "citation-graph.json").exists())

            second = syncer.sync(notebook)
            self.assertEqual(len(second.created), 0)
            self.assertEqual(len(second.unchanged), 2)

            # Mutate note_1 and remove note_2 with prune=True
            mutated = json.loads(json.dumps(SAMPLE_PAYLOAD))
            mutated["notes"][0]["body"] = "Konten diperbarui untuk rilis malam."
            mutated["notes"] = [mutated["notes"][0]]
            third = syncer.sync(NotebookExport.from_dict(mutated), prune=True)
            self.assertEqual(len(third.updated), 1)
            self.assertEqual(len(third.removed), 1)

    def test_citation_graph_and_mermaid(self) -> None:
        notebook = NotebookExport.from_dict(SAMPLE_PAYLOAD)
        graph = export_citation_graph(notebook)
        self.assertEqual(len(graph["nodes"]), 4)
        self.assertEqual(len(graph["edges"]), 2)
        self.assertIn("flowchart LR", graph["mermaid"])
        self.assertIn("note_1 -->|cit_1| src_1", graph["mermaid"])

    def test_mcp_server_tools_and_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            export_file = Path(tmp) / "export.json"
            out_dir = Path(tmp) / "out"
            export_file.write_text(json.dumps(SAMPLE_PAYLOAD), encoding="utf-8")

            list_resp = process_request({"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
            tool_names = [t["name"] for t in list_resp["result"]["tools"]]
            self.assertIn("sync_notebooklm_notes", tool_names)

            call_resp = process_request(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "name": "sync_notebooklm_notes",
                        "arguments": {
                            "export_json_path": str(export_file),
                            "output_dir": str(out_dir),
                            "format": "md",
                        },
                    },
                }
            )
            parsed = json.loads(call_resp["result"]["content"][0]["text"])
            self.assertEqual(len(parsed["created"]), 2)

            rc = cli_main(["diff", str(export_file), "--out", str(out_dir)])
            self.assertEqual(rc, 0)


if __name__ == "__main__":
    unittest.main()
