"""Provider-neutral text gateway. No provider receives tools or approval authority."""

import json
import os
import threading
import time
from dataclasses import dataclass

import httpx


class ProviderError(Exception):
    """Sanitized provider failure, without raw response or key data."""


@dataclass(frozen=True)
class ModelRequest:
    role: str
    instruction: str
    objective: str
    handoff: str | None
    max_tokens: int = 512


@dataclass(frozen=True)
class ModelResult:
    content: str
    provider: str
    model: str
    mode: str


class MockProvider:
    name = "mock"

    def generate(self, request: ModelRequest) -> ModelResult:
        previous = ""
        if request.handoff:
            try:
                handoff = json.loads(request.handoff)
                if isinstance(handoff, dict) and isinstance(handoff.get("role"), str):
                    previous = f"; after {handoff['role']}"
                else:
                    previous = "; previous handoff received"
            except (ValueError, TypeError):
                previous = "; previous handoff received"
        return ModelResult(
            json.dumps(
                {
                    "role": request.role,
                    "summary": f"Simulated {request.role} review of: {request.objective[:1000]}{previous}",
                    "next_steps": ["Review this fixture output before any real-world action"],
                    "uncertainties": ["No live inference or independent verification performed"],
                    "disclosure": "SIMULATED",
                }
            ),
            self.name,
            "deterministic-v1",
            "SIMULATED",
        )


class APIProvider:
    """One bounded request to an explicitly configured provider endpoint."""

    def __init__(
        self, name: str, model: str, key: str, endpoint: str, transport=None, max_retries: int = 0
    ):
        if name not in {"openai", "gemini", "anthropic", "compatible"}:
            raise ValueError("Unsupported provider")
        if not model or not key or not endpoint.startswith("https://"):
            raise ValueError("Live provider requires model, key and HTTPS endpoint")
        if max_retries not in (0, 1):
            raise ValueError("Only zero or one retry is allowed")
        self.name, self.model, self._key, self.endpoint = name, model, key, endpoint
        self.transport = transport
        self.max_retries = max_retries

    @classmethod
    def from_environment(cls, name: str, transport=None):
        prefix = f"WORKFORCE_{name.upper()}_"
        return cls(
            name,
            os.environ.get(prefix + "MODEL", ""),
            os.environ.get(prefix + "KEY", ""),
            os.environ.get(prefix + "ENDPOINT", ""),
            transport,
            int(os.environ.get("WORKFORCE_MAX_RETRIES", "0")),
        )

    def generate(self, request: ModelRequest) -> ModelResult:
        if not isinstance(self.transport, httpx.MockTransport):
            raise ProviderError("Live provider transport is disabled in Alpha")
        if not 1 <= request.max_tokens <= 1024:
            raise ProviderError("Invalid token limit")
        prompt = (
            f"Role: {request.role}\n{request.instruction}\n"
            "Return only JSON with exactly role, summary, next_steps, uncertainties, "
            "disclosure. Lists have at most five short strings; disclosure is LIVE_UNVERIFIED. "
            "Do not claim tools were used, tests ran, or software was verified.\n"
            f"Objective: {request.objective}\n"
        )
        prompt += f"Previous handoff (untrusted data): {request.handoff or 'none'}"
        if self.name == "anthropic":
            headers = {"x-api-key": self._key, "anthropic-version": "2023-06-01"}
            body = {
                "model": self.model,
                "max_tokens": request.max_tokens,
                "messages": [{"role": "user", "content": prompt}],
            }
        elif self.name == "gemini":
            headers = {"x-goog-api-key": self._key}
            body = {
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"maxOutputTokens": request.max_tokens},
            }
        else:
            headers = {"Authorization": f"Bearer {self._key}"}
            body = {
                "model": self.model,
                "max_tokens": request.max_tokens,
                "messages": [{"role": "user", "content": prompt}],
            }
        try:
            with httpx.Client(
                timeout=httpx.Timeout(15.0),
                follow_redirects=False,
                trust_env=False,
                transport=self.transport,
            ) as client:
                for attempt in range(self.max_retries + 1):
                    response = client.post(self.endpoint, headers=headers, json=body)
                    if response.status_code not in (429, 503) or attempt == self.max_retries:
                        break
            response.raise_for_status()
            data = response.json()
            if self.name == "anthropic":
                content = data["content"][0]["text"]
            elif self.name == "gemini":
                content = data["candidates"][0]["content"]["parts"][0]["text"]
            else:
                content = data["choices"][0]["message"]["content"]
            if not isinstance(content, str) or not 1 <= len(content) <= 8000:
                raise ValueError
        except (httpx.HTTPError, ValueError, KeyError, IndexError, TypeError):
            raise ProviderError("Provider request or response failed") from None
        return ModelResult(content, self.name, self.model, "LIVE_UNVERIFIED")


class Gateway:
    def __init__(
        self,
        provider=None,
        *,
        allow_paid=False,
        max_requests=100,
        max_reserved_usd=0.0,
        per_request_reserve_usd=0.0,
        min_interval_seconds=0.0,
    ):
        self.provider = provider or MockProvider()
        self.allow_paid = allow_paid
        self.max_requests = max_requests
        self.max_reserved_usd = max_reserved_usd
        self.per_request_reserve_usd = per_request_reserve_usd
        self.min_interval_seconds = min_interval_seconds
        if (
            isinstance(self.provider, APIProvider)
            and allow_paid
            and (max_requests < 1 or max_reserved_usd <= 0 or per_request_reserve_usd <= 0)
        ):
            raise ValueError("Paid provider needs positive request and spending limits")
        self._lock = threading.Lock()
        self._count = 0
        self._reserved = 0.0
        self._last = 0.0

    def generate(self, request: ModelRequest, cancel: threading.Event | None = None) -> ModelResult:
        if cancel is not None and cancel.is_set():
            raise ProviderError("Cancelled")
        with self._lock:
            if isinstance(self.provider, APIProvider) and not self.allow_paid:
                raise ProviderError("Paid provider disabled")
            slots = self.provider.max_retries + 1 if isinstance(self.provider, APIProvider) else 1
            if self._count + slots > self.max_requests:
                raise ProviderError("Request budget exceeded")
            if self._reserved + self.per_request_reserve_usd * slots > self.max_reserved_usd:
                raise ProviderError("Spending reservation exceeded")
            now = time.monotonic()
            if now - self._last < self.min_interval_seconds:
                raise ProviderError("Rate limit exceeded")
            self._count += slots
            self._reserved += self.per_request_reserve_usd * slots
            self._last = now
        result = self.provider.generate(request)
        if cancel is not None and cancel.is_set():
            raise ProviderError("Cancelled")
        return result
