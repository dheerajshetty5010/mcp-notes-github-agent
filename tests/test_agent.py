import asyncio
import base64
from types import SimpleNamespace as NS

import pytest
from mcp import Client

import agent
import server


def call(tool, **args):
    async def go():
        async with Client(server.mcp) as c:
            r = await c.call_tool(tool, args)
            return r.is_error, "\n".join(x.text for x in r.content)
    return asyncio.run(go())


@pytest.fixture(autouse=True)
def notes(tmp_path, monkeypatch):
    folder = tmp_path / "notes"
    folder.mkdir()
    (folder / "a.md").write_text("Launch is in March\nOwner: Priya", encoding="utf-8")
    (folder / "b.txt").write_text("Launch party ideas", encoding="utf-8")
    (folder / "secret.env").write_text("KEY=1", encoding="utf-8")
    (tmp_path / "outside.md").write_text("private", encoding="utf-8")
    monkeypatch.setattr(server, "NOTES_DIR", folder.resolve())


def test_list_only_note_files():
    assert call("list_notes") == (False, "a.md\nb.txt")


def test_search_ranks_best_match_first():
    err, text = call("search_notes", query="launch march")
    assert not err and text.startswith("a.md") and "b.txt" in text


def test_search_no_match():
    assert call("search_notes", query="zebra") == (False, "No matches.")


@pytest.mark.parametrize("name", ["../outside.md", "secret.env", "C:/Windows/win.ini", "nope.md"])
def test_read_note_refuses_anything_not_listed(name):
    assert call("read_note", name=name)[0]


@pytest.mark.parametrize("repo,path", [("bad", ""), ("a/b/c", ""), ("../x", ""), ("a/b", "../../user")])
def test_github_rejects_bad_input_before_any_request(repo, path, monkeypatch):
    monkeypatch.setattr(server.httpx, "get", lambda *a, **k: pytest.fail("made a request"))
    assert call("list_repo_files", repo=repo, path=path)[0]


def test_read_repo_file_decodes(monkeypatch):
    body = {"encoding": "base64", "content": base64.b64encode(b"hello").decode()}
    monkeypatch.setattr(server.httpx, "get", lambda *a, **k: NS(
        status_code=200, json=lambda: body))
    assert call("read_repo_file", repo="a/b", path="x.txt") == (False, "hello")


class Msg:
    def __init__(self, content=None, tool=None):
        self.content = content
        self.tool_calls = [NS(id="1", function=NS(name=tool[0], arguments=tool[1]))] if tool else None

    def model_dump(self, **_):
        return {"role": "assistant", "content": self.content}


def run_with(replies):
    """Run one agent turn against the real MCP server with a scripted model."""
    replies = iter(replies)

    async def create(**_):
        return NS(choices=[NS(message=next(replies))])

    async def go():
        messages = []
        llm = NS(chat=NS(completions=NS(create=create)))
        async with Client(server.mcp) as c:
            return await agent.run_turn(llm, c, messages, "fake", log=lambda *_: None), messages
    return asyncio.run(go())


def test_agent_feeds_tool_result_back():
    answer, messages = run_with([Msg(tool=("read_note", '{"name":"a.md"}')), Msg("March")])
    assert answer == "March" and "Launch is in March" in messages[1]["content"]


@pytest.mark.parametrize("tool", [("read_note", "{not json"), ("no_such_tool", "{}"), ("read_note", "{}")])
def test_agent_survives_bad_tool_calls(tool):
    answer, messages = run_with([Msg(tool=tool), Msg("ok")])
    assert answer == "ok" and messages[1]["content"].startswith("ERROR")


def test_agent_stops_looping():
    answer, _ = run_with([Msg(tool=("list_notes", "{}"))] * agent.MAX_STEPS)
    assert "Stopped" in answer


def test_error_messages_reach_the_model(monkeypatch):
    err, text = call("read_note", name="nope.md")
    assert err and "no note called 'nope.md'" in text
    monkeypatch.setattr(server.httpx, "get", lambda *a, **k: NS(status_code=404))
    err, text = call("list_repo_files", repo="a/b")
    assert err and "not found: a/b" in text


def test_network_failure_is_a_clean_error(monkeypatch):
    def boom(*a, **k):
        raise server.httpx.ConnectError("offline")
    monkeypatch.setattr(server.httpx, "get", boom)
    err, text = call("list_repo_files", repo="a/b")
    assert err and "could not reach GitHub" in text
