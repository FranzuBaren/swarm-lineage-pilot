"""Async OpenRouter LLM client with rate limiting, exponential backoff + jitter,
per-call token/latency/USD tracking, and a hard USD budget circuit breaker.
"""

from __future__ import annotations

import asyncio
import json
import os
import random
import time
from dataclasses import dataclass
from typing import Any

import httpx


# Verified OpenRouter catalog pricing (USD per 1M tokens, December 2026)
MODEL_PRICING_PER_M: dict[str, tuple[float, float]] = {
    "google/gemini-3.8-flash": (0.750, 3.750),
    "google/gemini-3.7-flash": (0.750, 3.750),
    "anthropic/claude-haiku-5.5": (0.100, 0.500),
    "openai/gpt-5.6-luna": (0.200, 1.200),
    "qwen/qwen3.8-flash": (0.150, 0.470),
}


def estimate_cost_usd(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    p_in, p_out = MODEL_PRICING_PER_M.get(model, (1.0, 5.0))
    return (prompt_tokens * p_in + completion_tokens * p_out) / 1_000_000.0


class BudgetExceededError(RuntimeError):
    """Raised immediately when cumulative spend would exceed the configured USD cap."""


@dataclass(frozen=True)
class LLMResponse:
    model: str
    content: str
    prompt_tokens: int
    completion_tokens: int
    latency_ms: float
    cost_usd: float
    finish_reason: str = "stop"
    truncated: bool = False
    attempts: int = 1


class OpenRouterClient:
    """Async HTTP client targeting openrouter.ai/api/v1/chat/completions."""

    BASE_URL = "https://openrouter.ai/api/v1/chat/completions"

    def __init__(
        self,
        max_cost_usd: float = 8.0,
        max_concurrency: int = 8,
        timeout_sec: float = 90.0,
        max_retries: int = 5,
    ) -> None:
        self.max_cost_usd = float(max_cost_usd)
        self.max_retries = int(max_retries)
        self._sem = asyncio.Semaphore(max_concurrency)
        self._lock = asyncio.Lock()
        self.total_cost_usd: float = 0.0
        self.total_calls: int = 0
        self.total_prompt_tokens: int = 0
        self.total_completion_tokens: int = 0
        self.total_truncated_retries: int = 0
        self._client = httpx.AsyncClient(timeout=timeout_sec)

    async def aclose(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> "OpenRouterClient":
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.aclose()

    def _headers(self) -> dict[str, str]:
        api_key = os.environ.get("OPENROUTER_API_KEY", "")
        if not api_key:
            raise RuntimeError("OPENROUTER_API_KEY environment variable is not set.")
        return {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "HTTP-Referer": "https://github.com/FranzuBaren/swarm-lineage-pilot",
            "X-Title": "swarm-lineage-pilot",
        }

    async def chat(
        self,
        model: str,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int = 1024,
        temperature: float = 0.0,
        json_mode: bool = False,
    ) -> LLMResponse:
        async with self._lock:
            if self.total_cost_usd >= self.max_cost_usd:
                raise BudgetExceededError(
                    f"Hard USD budget cap reached: ${self.total_cost_usd:.4f} >= ${self.max_cost_usd:.2f}"
                )

        cur_max_tokens = int(max_tokens)
        payload: dict[str, Any] = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "max_tokens": cur_max_tokens,
            "temperature": temperature,
        }
        if json_mode:
            payload["response_format"] = {"type": "json_object"}

        last_err: Exception | None = None
        acc_pt = 0
        acc_ct = 0
        acc_cost = 0.0
        acc_lat = 0.0
        attempts_made = 0

        for attempt in range(self.max_retries):
            payload["max_tokens"] = cur_max_tokens
            sleep_sec: float | None = None

            async with self._sem:
                async with self._lock:
                    if self.total_cost_usd >= self.max_cost_usd:
                        raise BudgetExceededError(
                            f"Hard USD budget cap reached: ${self.total_cost_usd:.4f} >= ${self.max_cost_usd:.2f}"
                        )
                t0 = time.perf_counter()
                try:
                    resp = await self._client.post(
                        self.BASE_URL, headers=self._headers(), json=payload
                    )
                    latency_ms = (time.perf_counter() - t0) * 1000.0
                    if resp.status_code == 200:
                        data = resp.json()
                        choices = data.get("choices") or []
                        if not choices:
                            last_err = RuntimeError(f"Empty choices from {model}: {data}")
                            sleep_sec = 0.8 * (2**attempt) + random.uniform(0.0, 0.5)
                        else:
                            c0 = choices[0]
                            msg = c0.get("message") or {}
                            content = (msg.get("content") or "").strip()
                            fin = str(c0.get("finish_reason") or "stop")
                            usage = data.get("usage") or {}
                            pt = int(usage.get("prompt_tokens") or 0)
                            ct = int(usage.get("completion_tokens") or 0)
                            reported_cost = usage.get("cost")
                            cost = (
                                float(reported_cost)
                                if reported_cost is not None
                                else estimate_cost_usd(model, pt, ct)
                            )
                            async with self._lock:
                                self.total_cost_usd += cost
                                self.total_calls += 1
                                self.total_prompt_tokens += pt
                                self.total_completion_tokens += ct

                            acc_pt += pt
                            acc_ct += ct
                            acc_cost += cost
                            acc_lat += latency_ms
                            attempts_made += 1

                            # Guard against mandatory-reasoning models truncating or returning empty content
                            is_trunc = (
                                fin == "length"
                                or not content
                                or (json_mode and ("{" not in content or "}" not in content))
                            )
                            if is_trunc and cur_max_tokens < 4096 and attempt < self.max_retries - 1:
                                async with self._lock:
                                    self.total_truncated_retries += 1
                                cur_max_tokens = min(4096, max(cur_max_tokens * 2, 2048))
                                continue

                            return LLMResponse(
                                model=model,
                                content=content,
                                prompt_tokens=acc_pt,
                                completion_tokens=acc_ct,
                                latency_ms=acc_lat,
                                cost_usd=acc_cost,
                                finish_reason=fin,
                                truncated=is_trunc,
                                attempts=attempts_made,
                            )
                    elif resp.status_code in (429, 500, 502, 503, 504) or (
                        resp.status_code == 402 and "in_flight_budget_exhausted" in resp.text
                    ):
                        retry_after = resp.headers.get("Retry-After")
                        delay = (
                            float(retry_after)
                            if retry_after and retry_after.replace(".", "", 1).isdigit()
                            else (1.5 * (2**attempt) + random.uniform(0.0, 0.8))
                        )
                        last_err = RuntimeError(f"HTTP {resp.status_code}: {resp.text[:250]}")
                        sleep_sec = min(delay, 20.0)
                    elif resp.status_code == 400 and json_mode and "response_format" in payload:
                        payload.pop("response_format", None)
                        last_err = RuntimeError(f"HTTP 400 json_mode fallback: {resp.text[:250]}")
                        continue
                    else:
                        raise RuntimeError(f"HTTP {resp.status_code} from {model}: {resp.text[:300]}")
                except (httpx.TimeoutException, httpx.NetworkError, json.JSONDecodeError) as exc:
                    last_err = exc
                    sleep_sec = 0.8 * (2**attempt) + random.uniform(0.0, 0.5)

            if sleep_sec is not None:
                await asyncio.sleep(sleep_sec)

        raise RuntimeError(f"OpenRouter call failed after {self.max_retries} retries: {last_err}")
