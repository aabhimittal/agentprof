"""A one-hour cache write costs 2x the input rate, a five-minute one 1.25x."""
import json

import pytest

from agentprof import pricing
from agentprof.analyze import _span_cost, analyze
from agentprof.ingest.claude_code import read


def test_one_hour_writes_have_their_own_rate():
    r = pricing.rates("claude-opus-5")
    assert (r["cache_write"], r["cache_write_1h"]) == (6.25, 10.0)
    assert pricing.cost("claude-opus-5", {"cache_write": 1_000_000, "cache_write_1h": 400_000}) == pytest.approx(0.6 * 6.25 + 0.4 * 10)


def test_transcript_with_one_hour_writes_is_priced_at_the_one_hour_rate(tmp_path):
    usage = {"input_tokens": 0, "output_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 1_000_000,
             "cache_creation": {"ephemeral_5m_input_tokens": 0, "ephemeral_1h_input_tokens": 1_000_000}}
    path = tmp_path / "s.jsonl"
    path.write_text(json.dumps({"type": "assistant", "uuid": "u", "timestamp": "2026-09-01T10:00:00.000Z",
                                "message": {"id": "m", "model": "claude-opus-5", "content": [], "usage": usage}}))
    events = read(str(path))
    assert events[0]["usage"]["cache_write"] == events[0]["usage"]["cache_write_1h"] == 1_000_000
    assert analyze(events)["totals"]["cost"] == pytest.approx(10.0)


def test_one_hour_tokens_come_first_in_the_written_part_of_the_prompt():
    """The API requires longer TTLs earlier in the prompt, so the first written blocks carry the 2x rate."""
    usage = {"input": 0, "output": 0, "cache_read": 0, "cache_write": 200, "cache_write_1h": 100}
    r = pricing.rates("claude-opus-5")
    assert _span_cost(0, 100, usage, r) * 1e6 == pytest.approx(100 * r["cache_write_1h"])
    assert _span_cost(100, 200, usage, r) * 1e6 == pytest.approx(100 * r["cache_write"])
