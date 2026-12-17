# Instructions for AI coding tools

`CLAUDE.md` imports this file, so keep the rules here only.

## Commands

- Install: `uv sync`
- Test: `uv run pytest` (no network, no API key)
- Run: `uv run python agent.py "question"` (calls the paid API)

## Map

- `server.py`: MCP server; every tool lives here
- `agent.py`: MCP client plus the LLM loop; must not know any tool by name
- `notes/`: fictional sample notes
- `docs/FLOW.md`: how a question becomes an answer, and why it is built this way

## Rules

- Tools stay read-only. Ask before adding one that writes, sends or deletes.
- Never `print` in `server.py`: stdout carries the MCP protocol.
- Raise `ToolError` for expected failures. SDK v2 hides the text of every other exception.
- This uses MCP SDK v2 (`MCPServer`, `Client`, `input_schema`). Most examples online are v1 (`FastMCP`).
- `read_note` may only open files that `_note_files()` lists. Never build a path from model input.
- Don't pass `OPENAI_API_KEY` to the server process.
- Never read out, log or commit `.env`.
- Tool docstrings are prompts: the model picks tools by them. Recheck live questions after editing one.

## Done means

Tests pass, a live question has been tried if behaviour changed, and `docs/` matches the code.
