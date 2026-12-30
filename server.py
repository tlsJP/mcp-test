"""Minimal Python MCP server for learning how agents use MCP tools.

Run modes:
  stdio (default):          python server.py
  Streamable HTTP:          python server.py --http
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer

# IMPORTANT: Never print() to stdout when using stdio transport.
# stdout is the JSON-RPC message channel between the client and server.
logging.basicConfig(
    level=logging.INFO,
    stream=sys.stderr,
    format="%(asctime)s [mcp-test] %(levelname)s: %(message)s",
)
logger = logging.getLogger(__name__)

NOTES_FILE = Path(__file__).parent / "notes.json"

mcp = MCPServer("mcp-test-notes")


def _load_notes() -> list[dict[str, Any]]:
    if not NOTES_FILE.exists():
        return []
    try:
        data = json.loads(NOTES_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except json.JSONDecodeError:
        logger.warning("Corrupt notes.json detected; returning empty list.")
        return []


def _save_notes(notes: list[dict[str, Any]]) -> None:
    NOTES_FILE.write_text(json.dumps(notes, indent=2), encoding="utf-8")


@mcp.tool()
def add_note(title: str, body: str) -> dict[str, Any]:
    """Save a new note with a title and body to local storage.

    Args:
        title: Short title describing the note.
        body: Full text content of the note.
    """
    logger.info("tools/call add_note(title=%r)", title)
    notes = _load_notes()
    next_id = max((n.get("id", 0) for n in notes), default=0) + 1
    note = {
        "id": next_id,
        "title": title.strip(),
        "body": body.strip(),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    notes.append(note)
    _save_notes(notes)
    return note


@mcp.tool()
def list_notes() -> list[dict[str, Any]]:
    """List all saved notes."""
    logger.info("tools/call list_notes()")
    return _load_notes()


@mcp.tool()
def search_notes(query: str) -> list[dict[str, Any]]:
    """Search saved notes by case-insensitive keyword match in title or body.

    Args:
        query: Keyword or phrase to search for.
    """
    logger.info("tools/call search_notes(query=%r)", query)
    q = query.strip().lower()
    if not q:
        return []
    return [
        note
        for note in _load_notes()
        if q in note.get("title", "").lower() or q in note.get("body", "").lower()
    ]


@mcp.tool()
def delete_note(note_id: int) -> dict[str, Any]:
    """Delete a saved note by its numeric ID.

    Args:
        note_id: The ID of the note to delete.
    """
    logger.info("tools/call delete_note(note_id=%d)", note_id)
    notes = _load_notes()
    remaining = [n for n in notes if n.get("id") != note_id]
    if len(remaining) == len(notes):
        return {"deleted": False, "error": f"Note {note_id} not found."}
    _save_notes(remaining)
    return {"deleted": True, "id": note_id}


def main() -> None:
    if "--http" in sys.argv:
        logger.info("Starting MCP server with Streamable HTTP transport...")
        mcp.run(transport="streamable-http")
    else:
        logger.info("Starting MCP server with stdio transport...")
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
