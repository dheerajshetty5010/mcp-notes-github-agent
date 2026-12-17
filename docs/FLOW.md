# Complete flow

```mermaid
sequenceDiagram
    participant U as You
    participant A as agent.py (MCP client)
    participant L as LLM
    participant S as server.py (MCP server)
    participant X as Notes / GitHub
    A->>S: start as a subprocess (stdio)
    U->>A: question
    A->>S: list tools
    S-->>A: names, descriptions, input schemas
    loop until the LLM answers, 10 steps at most
        A->>L: conversation + tools
        L-->>A: tool calls, or the final answer
        A->>S: call tool
        S->>X: read
        X-->>S: content
        S-->>A: text or error
    end
    A-->>U: answer
```

## Step by step

1. `agent.py` loads `.env` and starts `server.py` as a subprocess. It passes on only `NOTES_DIR` and
   `GITHUB_TOKEN`, so the server never holds the LLM key.
2. Each turn, it asks the server for its tools and converts them to the LLM's tool format.
3. The LLM either answers or asks for tools. The agent prints each call so you can see what it did.
4. The result goes back to the LLM as a tool message. Errors go back too, as `ERROR: ...`, so the LLM
   can try something else.
5. The loop ends with an answer or after 10 steps. In chat mode the conversation is kept.

## Where it is protected

| Risk | Protection |
|---|---|
| Reading files outside the notes folder | Only names the server listed itself can be read; links leading outside are skipped |
| Odd repo names or paths | Checked before any request is made |
| Huge files flooding the LLM | Results are cut at 20,000 characters, and say so |
| Instructions hidden in a note or repo | Tools can only read, and the system prompt says tool results are data. This lowers the risk; it does not remove it |
| Endless tool calls | 10-step limit |

## Decisions

- **Separate process over stdio:** the normal setup for local MCP servers, and it needs no ports.
- **A hand-written loop, no agent framework:** it is about 20 lines, and the loop is the thing to show.
- **Keyword search:** easy to understand and enough for a small folder.
- **OpenAI chat completions API:** many providers copy it, so switching is a settings change.
