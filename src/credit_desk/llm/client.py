"""The one model client. Every model call in the desk goes through `LLMClient.complete_json`.

Model ids are written `provider:model` (e.g. `groq:openai/gpt-oss-120b`). Only Groq is wired, as in
Week 3. Cost is worked out per call from PRICES and returned with the result, so tracing can log it.
"""
from __future__ import annotations

import json
import os
import random
import time
from dataclasses import dataclass
from typing import Any

# USD per million tokens (input, output). From Groq's model pages as used in Week 3 (read Dec 24, 2026).
# Check them before relying on cost numbers. An unknown model still runs; its cost is logged as 0.
PRICES: dict[str, tuple[float, float]] = {
    "groq:openai/gpt-oss-120b": (0.33, 0.71),
    "groq:openai/gpt-oss-20b": (0.17, 0.36),
}


class LLMError(Exception):
    pass


@dataclass
class LLMResult:
    data: dict[str, Any]
    model: str
    tokens_in: int
    tokens_out: int
    cost_usd: float


def cost_usd(model: str, tokens_in: int, tokens_out: int) -> float:
    pin, pout = PRICES.get(model, (0.0, 0.0))
    return round(tokens_in / 1e6 * pin + tokens_out / 1e6 * pout, 6)


def _parse_json(text: str) -> dict[str, Any]:
    text = (text or "").strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < 0:
        raise LLMError(f"no JSON object in model output: {text[:120]!r}")
    try:
        return json.loads(text[start : end + 1])
    except json.JSONDecodeError as e:
        raise LLMError(f"bad JSON from model: {e}") from e


class LLMClient:
    def __init__(self, settings: dict[str, Any] | None = None):
        cfg = (settings or {}).get("llm", {})
        self.api_key_env = cfg.get("api_key_env", "GROQ_API_KEY")
        self.max_tokens = int(cfg.get("max_tokens", 2048))
        self.temperature = float(cfg.get("temperature", 0))
        self.retries = int(cfg.get("retries", 3))
        self._groq = None

    def _client(self):
        if self._groq is None:
            key = os.environ.get(self.api_key_env)
            if not key:
                raise LLMError(f"{self.api_key_env} is not set")
            from groq import Groq

            self._groq = Groq(api_key=key)
        return self._groq

    def complete_json(
        self, model: str, system: str, user: dict[str, Any], schema: dict[str, Any], name: str = "answer"
    ) -> LLMResult:
        provider, _, model_name = model.partition(":")
        if provider != "groq":
            raise LLMError(f"unknown provider in {model!r}; only groq is wired")
        last: Exception | None = None
        for attempt in range(self.retries):
            try:
                resp = self._client().chat.completions.create(
                    model=model_name,
                    messages=[
                        {"role": "system", "content": system},
                        {"role": "user", "content": json.dumps(user, ensure_ascii=False)},
                    ],
                    response_format={
                        "type": "json_schema",
                        "json_schema": {"name": name, "schema": schema, "strict": True},
                    },
                    max_tokens=self.max_tokens,
                    temperature=self.temperature,
                )
                usage = resp.usage
                tin = getattr(usage, "prompt_tokens", 0) or 0
                tout = getattr(usage, "completion_tokens", 0) or 0
                data = _parse_json(resp.choices[0].message.content)
                return LLMResult(data, model, tin, tout, cost_usd(model, tin, tout))
            except LLMError:
                raise
            except Exception as e:  # rate limits, timeouts, 5xx: back off and try again
                last = e
                body = getattr(e, "body", None)
                err = (body or {}).get("error", body) if isinstance(body, dict) else None
                gen = err.get("failed_generation") if isinstance(err, dict) else None
                if isinstance(gen, str) and gen.strip():   # Groq rejected the schema check: use what it wrote
                    try:
                        return LLMResult(_parse_json(gen), model, 0, 0, 0.0)
                    except LLMError:
                        pass
                time.sleep(min(8.0, 0.5 * 2**attempt) + random.random() * 0.25)
        raise LLMError(f"model call failed after {self.retries} tries: {last}")
