# notebooklm-markdown-sync-mcp

[![CI](https://github.com/nazaa-arch/notebooklm-markdown-sync-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/nazaa-arch/notebooklm-markdown-sync-mcp/actions/workflows/ci.yml) ![Update](https://img.shields.io/badge/label-update%20%7C%202026--12--19-2ea44f) ![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)

Server **Model Context Protocol (MCP)** dan CLI untuk menyinkronkan catatan riset, transkrip *Audio Overview*, serta grafik sitasi dari **NotebookLM** ke file **Markdown / MDX** terstruktur bagi repositori Git maupun web **Next.js**.

## Fitur Utama

- **Sinkronisasi Inkremental (Idempoten)**: Melacak hash SHA-256 di `.notebooklm-sync-state.json` sehingga hanya file yang berubah yang ditulis ulang, lengkap dengan mode `--prune` dan `diff`.
- **Markdown & MDX Siap Next.js**: Menghasilkan YAML frontmatter (`id`, `notebook_id`, `tags`, `citation_count`, `updated_at`), kutipan blok (*blockquote*) sitasi, serta transkrip *Audio Overview*.
- **Grafik Sitasi & Diagram Mermaid**: Mengekspor `citation-graph.json` berisi *nodes*, *edges*, dan string diagram `flowchart LR` Mermaid siap pakai.
- **Stateless MCP Server (stdio JSON-RPC 2.0)**: Menyediakan tools `sync_notebooklm_notes`, `export_citation_graph`, `diff_sync_state`, dan `list_synced_notes`.
- **Helper TypeScript untuk Next.js**: Menyertakan `web/src/lib/notebooklm.ts` untuk memuat `manifest.json` dan `citation-graph.json` di App Router.

## Instalasi

Tidak memerlukan dependensi eksternal Python (cukup Python 3.9+ standard library):

```bash
git clone https://github.com/nazaa-arch/notebooklm-markdown-sync-mcp.git
cd notebooklm-markdown-sync-mcp
```

## Contoh Penggunaan

### 1. CLI

```bash
# Sinkronkan ekspor NotebookLM ke folder knowledge-base (format MDX)
python -m notebooklm_sync.cli sync ./sample-export.json --out ./knowledge-base --format mdx

# Pratinjau diff sebelum menulis perubahan
python -m notebooklm_sync.cli diff ./sample-export.json --out ./knowledge-base --format mdx

# Ekspor diagram Mermaid grafik sitasi
python -m notebooklm_sync.cli graph ./sample-export.json --mermaid
```

### 2. Menjalankan MCP Server

```bash
python -m notebooklm_sync.mcp_server
```

### 3. Menjalankan Unit Tests

```bash
python -m unittest discover -s tests -v
```

## Lisensi

MIT License — lihat [LICENSE](LICENSE).
