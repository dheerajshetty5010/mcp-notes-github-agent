# What I learned about MCP

- A server offers tools, resources and prompts. A client connects to it and lists them.
- stdio transport suits local tools; Streamable HTTP suits remote ones.
- With stdio, never print to stdout in the server: it corrupts the protocol.
- The official Python SDK lives at github.com/modelcontextprotocol/python-sdk
- Tool descriptions are prompts. Vague ones lead to wrong tool choices.
