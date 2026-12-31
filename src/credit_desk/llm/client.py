"""The one model client. Every model call in the desk goes through `LLMClient.complete_json`.

Model ids are written `provider:model` (e.g. `groq:openai/gpt-oss-120b`). Only Groq is wired, as in
Week 3, and the Week 3 lessons with gpt-oss on Groq are kept:
- strict Structured Outputs first; when Groq rejects an answer for not matching the schema it sends
  back what the model wrote (failed_generation), and that is used if it parses;
- then once in JSON object mode, with the schema written into the system prompt;
- reasoning_effort is dropped if the model refuses it; max_completion_tokens leaves room for reasoning;
- rate limits, timeouts and 5xx back off and retry; then the next model in models.fallback.
Cost is worked out per call from PRICES and returned with the result, so tracing can log it.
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
SCHEMA_MISS = ("does not match the expected schema", "json_validate_failed", "failed_generation")


class LLMError(Exception):
    pass


@dataclass
class LLMResult:
    data: dict[str, Any]
    model: str
    tokens_in: int
    tokens_out: int
    cost_usd: float
    via: str = "json_schema"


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


def _failed_generation(e: Exception) -> str:
    body = getattr(e, "body", None)
    for d in (body, (body or {}).get("error") if isinstance(body, dict) else None):
        if isinstance(d, dict) and isinstance(d.get("failed_generation"), str):
            return d["failed_generation"]
    return ""


class LLMClient:
    def __init__(self, settings: dict[str, Any] | None = None):
        s = settings or {}
        cfg = s.get("llm", {})
        self.api_key_env = cfg.get("api_key_env", "GROQ_API_KEY")
        self.max_tokens = max(int(cfg.get("max_tokens", 4096)), 2048)
        self.temperature = float(cfg.get("temperature", 0))
        self.retries = int(cfg.get("retries", 3))
        self.timeout = float(cfg.get("timeout_s", 30))
        self.effort = cfg.get("reasoning_effort", "medium")
        self.fallback = [m for m in (s.get("models", {}).get("fallback") or []) if isinstance(m, str)]
        self._groq = None
        self.no_effort: set[str] = set()

    def _client(self):
        if self._groq is None:
            key = os.environ.get(self.api_key_env)
            if not key:
                raise LLMError(f"{self.api_key_env} is not set")
            from groq import Groq

            self._groq = Groq(api_key=key, max_retries=0, timeout=self.timeout)
        return self._groq

    def complete_json(self, model: str, system: str, user: dict[str, Any], schema: dict[str, Any],
                      name: str = "answer") -> LLMResult:
        errors = []
        for m in [model, *[f for f in self.fallback if f != model]]:
            try:
                return self._one_model(m, system, user, schema, name)
            except LLMError as e:
                errors.append(f"{m}: {e}")
        raise LLMError("; ".join(errors)[:600])

    def _one_model(self, model: str, system: str, user: dict[str, Any], schema: dict[str, Any], name: str) -> LLMResult:
        provider, _, model_name = model.partition(":")
        if provider != "groq":
            raise LLMError(f"unknown provider in {model!r}; only groq is wired")
        import groq as g

        json_mode = False
        last: Exception | None = None
        attempt = 0
        while attempt < self.retries + 2:
            attempt += 1
            sys_txt = system if not json_mode else (
                system + "\n\nAnswer with ONE JSON object only, matching this JSON Schema exactly:\n" + json.dumps(schema))
            kw: dict[str, Any] = dict(
                model=model_name, temperature=self.temperature, max_completion_tokens=self.max_tokens,
                messages=[{"role": "system", "content": sys_txt},
                          {"role": "user", "content": json.dumps(user, ensure_ascii=False, default=str)}],
                response_format={"type": "json_object"} if json_mode else
                {"type": "json_schema", "json_schema": {"name": name, "schema": schema, "strict": True}})
            if self.effort and "gpt-oss" in model_name and model not in self.no_effort:
                kw["reasoning_effort"] = self.effort
            try:
                resp = self._client().chat.completions.create(**kw)
                usage = resp.usage
                tin = getattr(usage, "prompt_tokens", 0) or 0
                tout = getattr(usage, "completion_tokens", 0) or 0
                data = _parse_json(resp.choices[0].message.content)
                return LLMResult(data, model, tin, tout, cost_usd(model, tin, tout), "json_object" if json_mode else "json_schema")
            except LLMError as e:
                last = e
                if not json_mode:
                    json_mode = True
                    continue
                raise
            except g.BadRequestError as e:
                msg = str(e).lower()
                last = e
                if "reasoning_effort" in msg and model not in self.no_effort:
                    self.no_effort.add(model)
                    continue
                if any(s in msg for s in SCHEMA_MISS):
                    gen = _failed_generation(e)
                    if gen:
                        try:
                            return LLMResult(_parse_json(gen), model, 0, 0, 0.0, "failed_generation")
                        except LLMError:
                            pass
                if not json_mode:
                    json_mode = True
                    continue
                raise LLMError(f"400: {str(e)[:200]}") from e
            except (g.RateLimitError, g.APITimeoutError, g.APIConnectionError, g.InternalServerError) as e:
                last = e
                time.sleep(min(8.0, 0.5 * 2 ** attempt) + random.random() * 0.25)
            except g.AuthenticationError as e:
                raise LLMError("the model key was refused (401); check GROQ_API_KEY") from e
            except Exception as e:  # anything else: back off once more
                last = e
                time.sleep(0.5 + random.random() * 0.25)
        raise LLMError(f"model call failed after retries: {str(last)[:200]}")
