# Requirements

**Goal:** show how an agent reaches the real world through MCP, with tools that do real work.

**User:** a developer asking questions about their own notes and public code from the terminal.

## Must have (all built)

1. An MCP server with tools for searching notes and reading GitHub repos.
2. An agent that discovers the tools over MCP and works with any OpenAI-compatible LLM.
3. Follow-up questions in one chat.
4. Tool failures that the agent explains rather than crashing on.
5. Tools that only read, and only inside the notes folder.

## Not in this version

Web interface, writing notes, private repos as a tested feature, search by meaning, remote hosting.

## Accepted when

Tests pass, and live questions needing one tool, several tools and no available answer all behave
correctly. Evidence is in [TESTING.md](TESTING.md).
