"""The model client's Week 3 lessons, with Groq faked: no network, no key."""
import types

import groq
import httpx
import pytest

from credit_desk.llm.client import LLMClient, LLMError

REQ = httpx.Request("POST", "https://api.groq.com/x")


def resp(text, tin=50, tout=10):
    return types.SimpleNamespace(usage=types.SimpleNamespace(prompt_tokens=tin, completion_tokens=tout),
                                 choices=[types.SimpleNamespace(message=types.SimpleNamespace(content=text))])


class FakeGroq:
    def __init__(self, steps):
        self.steps, self.kws = list(steps), []
        self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=self.create))

    def create(self, **kw):
        self.kws.append(kw)
        s = self.steps.pop(0)
        if isinstance(s, Exception):
            raise s
        return s


def client(steps, fallback=()):
    c = LLMClient({"llm": {"retries": 2}, "models": {"fallback": list(fallback)}})
    c._groq = FakeGroq(steps)
    return c


def test_ok_call_has_cost_and_reasoning_room():
    c = client([resp('{"a": 1}', 1000, 200)])
    r = c.complete_json("groq:openai/gpt-oss-120b", "s", {"x": 1}, {"type": "object"})
    assert r.data == {"a": 1} and r.cost_usd > 0 and r.via == "json_schema"
    assert c._groq.kws[0]["max_completion_tokens"] >= 2048 and c._groq.kws[0]["reasoning_effort"] == "medium"


def test_schema_reject_uses_failed_generation():
    e = groq.BadRequestError("Generated JSON does not match the expected schema", response=httpx.Response(400, request=REQ),
                             body={"error": {"failed_generation": '{"a": 2}'}})
    r = client([e]).complete_json("groq:openai/gpt-oss-120b", "s", {}, {"type": "object"})
    assert r.data == {"a": 2} and r.via == "failed_generation"


def test_bad_json_moves_to_json_object_mode():
    c = client([resp("not json"), resp('{"a": 3}')])
    r = c.complete_json("groq:openai/gpt-oss-120b", "s", {}, {"type": "object"})
    assert r.data == {"a": 3} and c._groq.kws[1]["response_format"] == {"type": "json_object"}


def test_rate_limit_backs_off_then_next_model(monkeypatch):
    monkeypatch.setattr("time.sleep", lambda s: None)
    rl = lambda: groq.RateLimitError("slow down", response=httpx.Response(429, request=REQ), body=None)  # noqa: E731
    c = client([rl(), rl(), rl(), rl(), resp('{"a": 4}')], fallback=["groq:openai/gpt-oss-20b"])
    r = c.complete_json("groq:openai/gpt-oss-120b", "s", {}, {"type": "object"})
    assert r.data == {"a": 4} and r.model == "groq:openai/gpt-oss-20b"


def test_no_key_is_an_error_not_a_crash(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    with pytest.raises(LLMError):
        LLMClient({}).complete_json("groq:openai/gpt-oss-120b", "s", {}, {"type": "object"})
