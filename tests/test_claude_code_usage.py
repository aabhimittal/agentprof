"""Claude Code writes one line per content block and repeats the whole usage on each."""
import json

from agentprof.ingest.claude_code import read

USAGE = {"input_tokens": 10, "output_tokens": 50, "cache_read_input_tokens": 1000, "cache_creation_input_tokens": 200}


def line(uuid, mid, content, usage=USAGE):
    msg = {"model": "claude-opus-5", "content": [content], "usage": usage}
    if mid:
        msg["id"] = mid
    return {"type": "assistant", "uuid": uuid, "timestamp": "2026-09-01T10:00:00.000Z", "message": msg}


def events(tmp_path, *lines):
    path = tmp_path / "s.jsonl"
    path.write_text("\n".join(json.dumps(x) for x in lines))
    evs = read(str(path))
    return [e for e in evs if e["kind"] == "llm"], [e for e in evs if e["kind"] == "tool"]


def test_one_message_over_several_lines_is_one_call(tmp_path):
    llms, tools = events(
        tmp_path,
        line("u1", "msg_1", {"type": "thinking", "thinking": "hm"}),
        line("u2", "msg_1", {"type": "text", "text": "reading"}),
        line("u3", "msg_1", {"type": "tool_use", "id": "t1", "name": "Read", "input": {"file_path": "a.py"}}))
    assert len(llms) == 1 and llms[0]["usage"]["output"] == 50 and llms[0]["usage"]["cache_read"] == 1000
    assert [t["parent"] for t in tools] == [llms[0]["id"]]


def test_different_messages_and_lines_without_an_id_stay_separate(tmp_path):
    text = {"type": "text", "text": "x"}
    llms, _ = events(tmp_path, line("u1", "msg_1", text), line("u2", "msg_2", text), line("u3", None, text), line("u4", None, text))
    assert len(llms) == 4
