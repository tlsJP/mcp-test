# mcp-test

A minimal Python MCP server (`MCPServer`, `mcp` 2.x) for learning how MCP servers are built, deployed, and called by local agents (such as a Qwen 3.6 agent).

## What's included

- [server.py](./server.py): Exposes 4 simple tools backed by a local `notes.json` file:
  - `add_note(title, body)`
  - `list_notes()`
  - `search_notes(query)`
  - `delete_note(note_id)`
- All logs go to `stderr` so `stdout` stays clean for JSON-RPC in `stdio` mode.

## Setup

Using `uv` (recommended):

```powershell
uv sync
```

## Run modes

### 1. Local `stdio` transport (default)
Most local agents spawn the server themselves using a config entry like:

```json
{
  "mcpServers": {
    "mcp-test-notes": {
      "command": "uv",
      "args": ["run", "--directory", "C:/Users/jp/projects/mcp-test", "python", "server.py"]
    }
  }
}
```

### 2. Streamable HTTP transport
Run the server yourself as a local web service:

```powershell
uv run python server.py --http
```

Then point an HTTP-capable MCP client at `http://localhost:8000/mcp`.

## Inspect / test interactively

```powershell
uv run mcp dev server.py
```
