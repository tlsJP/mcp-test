"""Minimal Python MCP server for learning how agents use MCP tools.

Run modes:
  stdio (default):          python server.py
  Streamable HTTP:          python server.py --http
"""

from __future__ import annotations

import json
import logging
import sys
import urllib.parse
import urllib.request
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


_WMO_WEATHER_CODES: dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snow",
    73: "Moderate snow",
    75: "Heavy snow",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    95: "Thunderstorm",
}


def _fetch_json(url: str) -> dict[str, Any]:
    with urllib.request.urlopen(url, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


@mcp.tool()
def get_weather(location: str) -> dict[str, Any]:
    """Get current local weather for a city or place name using Open-Meteo (no API key required).

    Args:
        location: City or place name, e.g. "Seattle" or "Tokyo".
    """
    logger.info("tools/call get_weather(location=%r)", location)
    query = urllib.parse.urlencode({"name": location.strip(), "count": 1, "format": "json"})
    geo = _fetch_json(f"https://geocoding-api.open-meteo.com/v1/search?{query}")
    results = geo.get("results")
    if not results:
        return {"error": f"Location not found: {location}"}

    place = results[0]
    lat, lon = place["latitude"], place["longitude"]

    params = urllib.parse.urlencode({
        "latitude": lat,
        "longitude": lon,
        "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,weather_code",
        "temperature_unit": "fahrenheit",
        "wind_speed_unit": "mph",
    })
    forecast = _fetch_json(f"https://api.open-meteo.com/v1/forecast?{params}")
    current = forecast.get("current", {})
    code = current.get("weather_code")

    return {
        "location": f"{place.get('name')}, {place.get('admin1', '')}, {place.get('country', '')}".replace(", , ", ", ").strip(", "),
        "condition": _WMO_WEATHER_CODES.get(code, f"Weather code {code}"),
        "temperature_f": current.get("temperature_2m"),
        "humidity_pct": current.get("relative_humidity_2m"),
        "wind_speed_mph": current.get("wind_speed_10m"),
    }


def main() -> None:
    if "--http" in sys.argv:
        logger.info("Starting MCP server with Streamable HTTP transport...")
        mcp.run(transport="streamable-http")
    else:
        logger.info("Starting MCP server with stdio transport...")
        mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
