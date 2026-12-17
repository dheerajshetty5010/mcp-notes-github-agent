"""MCP server: read-only tools for a notes folder and public GitHub repos."""
import base64
import os
import re
from pathlib import Path
from urllib.parse import quote

import httpx
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError  # the only errors whose text reaches the client

NOTES_DIR = Path(os.getenv("NOTES_DIR") or Path(__file__).parent / "notes").resolve()
NOTE_TYPES = {".md", ".txt"}
MAX_CHARS = 20_000  # keeps one tool result from flooding the model's context

mcp = MCPServer("notes-and-github", log_level="WARNING")


def _note_files() -> list[Path]:
    # resolve() + is_relative_to keeps symlinks from leading outside the folder
    return sorted(
        p for p in NOTES_DIR.rglob("*")
        if p.is_file() and p.suffix.lower() in NOTE_TYPES
        and p.resolve().is_relative_to(NOTES_DIR)
    )


def _truncate(text: str) -> str:
    if len(text) <= MAX_CHARS:
        return text
    return text[:MAX_CHARS] + f"\n[truncated: showing {MAX_CHARS} of {len(text)} characters]"


def _github(repo: str, path: str) -> dict | list:
    if not re.fullmatch(r"[\w.-]+/[\w.-]+", repo) or ".." in repo:
        raise ToolError("repo must look like 'owner/name'")
    path = path.strip("/")
    if ".." in path.split("/"):
        raise ToolError("path may not contain '..'")
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "mcp-agent-demo"}
    if token := os.getenv("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    try:
        r = httpx.get(f"https://api.github.com/repos/{repo}/contents/{quote(path)}",
                      headers=headers, timeout=15, follow_redirects=True)
    except httpx.HTTPError as e:
        raise ToolError(f"could not reach GitHub: {e}") from e
    if r.status_code == 404:
        raise ToolError(f"not found: {repo}/{path}")
    if r.status_code in (403, 429):
        raise ToolError("GitHub refused the request, probably its rate limit; set GITHUB_TOKEN to raise it")
    if r.status_code != 200:
        raise ToolError(f"GitHub returned HTTP {r.status_code}")
    return r.json()


@mcp.tool()
def list_notes() -> str:
    """List the file names of all the user's notes."""
    return "\n".join(p.relative_to(NOTES_DIR).as_posix() for p in _note_files()) or "No notes."


@mcp.tool()
def search_notes(query: str) -> str:
    """Keyword search over the user's notes. Returns the best matching notes with matching lines.
    Use a few distinctive words rather than a full sentence."""
    words = set(re.findall(r"\w+", query.lower()))
    if not words:
        raise ToolError("query is empty")
    hits = []
    for p in _note_files():
        name = p.relative_to(NOTES_DIR).as_posix()
        text = p.read_text(encoding="utf-8", errors="replace")
        found = {w for w in words if w in f"{name}\n{text}".lower()}
        if found:
            lines = [f"  {i}: {line.strip()[:200]}" for i, line in enumerate(text.splitlines(), 1)
                     if any(w in line.lower() for w in found)]
            hits.append((len(found), len(lines), name, lines[:5]))
    hits.sort(key=lambda h: (-h[0], -h[1], h[2]))
    return "\n".join("\n".join([name, *lines]) for _, _, name, lines in hits[:5]) or "No matches."


@mcp.tool()
def read_note(name: str) -> str:
    """Read one note in full, by the file name that list_notes or search_notes returned."""
    for p in _note_files():  # only names we list ourselves can be read
        if p.relative_to(NOTES_DIR).as_posix() == name:
            return _truncate(p.read_text(encoding="utf-8", errors="replace"))
    raise ToolError(f"no note called {name!r}")


@mcp.tool()
def list_repo_files(repo: str, path: str = "") -> str:
    """List files and folders in a GitHub repo ('owner/name') at path. Empty path means the root."""
    data = _github(repo, path)
    if isinstance(data, dict):
        raise ToolError(f"{path} is a file; use read_repo_file")
    return "\n".join(f"{e['type']}\t{e['path']}\t{e['size']} bytes" for e in data)


@mcp.tool()
def read_repo_file(repo: str, path: str) -> str:
    """Read a text file from a GitHub repo ('owner/name')."""
    data = _github(repo, path)
    if isinstance(data, list):
        raise ToolError(f"{path or '/'} is a folder; use list_repo_files")
    if data.get("encoding") != "base64":
        raise ToolError("file is too large or is not a regular file")
    raw = base64.b64decode(data["content"])
    if b"\0" in raw:
        raise ToolError("file is binary")
    return _truncate(raw.decode("utf-8", errors="replace"))


if __name__ == "__main__":
    mcp.run()  # stdio
