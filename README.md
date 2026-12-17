# MCP-powered agent

A command-line agent that answers questions from your notes and from public GitHub repos. Its tools
live in a separate [MCP](https://modelcontextprotocol.io) server, so any MCP client can use them, and
the agent discovers them at run time instead of having them hard-coded.

```text
$ python agent.py "Using my MCP notes, find the official Python SDK repo and tell me its minimum Python version."
  -> search_notes({"query":"official Python SDK repo"})
  -> list_repo_files({"repo":"modelcontextprotocol/python-sdk"})
  -> read_repo_file({"repo":"modelcontextprotocol/python-sdk","path":"pyproject.toml"})
The minimum Python version specified is 3.11.
```

(Real run, answer shortened.)

## Tools

| Tool | What it does |
|---|---|
| `list_notes` | Lists note files |
| `search_notes` | Keyword search, best match first |
| `read_note` | Reads one note |
| `list_repo_files` | Lists a folder in a GitHub repo |
| `read_repo_file` | Reads a text file in a GitHub repo |

All of them only read.

## Run it

Needs Python 3.12+, [uv](https://docs.astral.sh/uv/) and an OpenAI API key.

```powershell
git clone https://github.com/dheerajshetty5010/mcp-notes-github-agent.git
cd mcp-notes-github-agent
uv sync
copy .env.example .env    # then add your key
uv run python agent.py "When does Atlas launch?"
uv run python agent.py    # chat mode; type exit to leave
uv run pytest             # tests, no key needed
```

To use the server from another MCP client, have it launch `server.py` over stdio with this project's
Python.

## Limits

- Search is by keyword, not meaning.
- Without a `GITHUB_TOKEN`, GitHub allows only a small number of requests per hour.
- Note contents and repo files are sent to the LLM provider.

## Docs

[Requirements](docs/PRD.md) · [Complete flow](docs/FLOW.md) · [Testing](docs/TESTING.md) ·
[Roadmap](docs/ROADMAP.md) · [Instructions for AI coding tools](AGENTS.md)

## License

[MIT](LICENSE)
