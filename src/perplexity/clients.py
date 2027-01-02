"""LLM clients for Perplexity (research) and OpenRouter (content generation).

This module provides modular access to different LLM providers:
- Perplexity: For online research tasks requiring real-time information
- OpenRouter: For content generation, translation, and curriculum tasks
"""

from __future__ import annotations

import math
import os
import random
import re
import socket
import threading
import time
from dataclasses import dataclass, replace
from email.utils import parsedate_to_datetime
from typing import Any, Literal, Optional
from urllib.parse import urlparse

from openai import OpenAI

from src.common.env import (
    DEFAULT_OPENROUTER_MODEL,
    DEFAULT_PERPLEXITY_MODEL,
    load_project_env,
    resolve_openrouter_model,
    resolve_perplexity_model,
)

_PERPLEXITY_ROOT = "https://api.perplexity.ai"
_PERPLEXITY_V1 = _PERPLEXITY_ROOT + "/v1"


@dataclass(frozen=True)
class PerplexityConfig:
    """Configuration for Perplexity AI client.

    Used for research tasks that require online/real-time information access.
    """

    api_key: str
    base_url: str = _PERPLEXITY_ROOT
    model: str = DEFAULT_PERPLEXITY_MODEL
    fallback_models: tuple[str, ...] = ()
    input_cost_per_million: float = 0.0
    output_cost_per_million: float = 0.0
    timeout: float = 60.0
    max_retries: int = 3
    backoff_seconds: float = 1.0

    def __post_init__(self) -> None:
        _validate_provider_settings(
            self.api_key,
            self.base_url,
            self.model,
            self.timeout,
            self.max_retries,
            self.backoff_seconds,
            self.fallback_models,
            self.input_cost_per_million,
            self.output_cost_per_million,
        )

    def to_chat_policy(self) -> "ChatPolicy":
        """Build an execution policy mirroring this provider configuration."""
        return ChatPolicy(
            model=self.model,
            fallback_models=self.fallback_models,
            timeout=self.timeout,
            max_retries=self.max_retries,
            backoff_seconds=self.backoff_seconds,
            input_cost_per_million=self.input_cost_per_million,
            output_cost_per_million=self.output_cost_per_million,
        )


@dataclass(frozen=True)
class OpenRouterConfig:
    """Configuration for OpenRouter client.

    Used for content generation tasks like translation and curriculum creation.
    """

    api_key: str
    base_url: str = "https://openrouter.ai/api/v1"
    model: str = DEFAULT_OPENROUTER_MODEL
    fallback_models: tuple[str, ...] = ()
    input_cost_per_million: float = 0.0
    output_cost_per_million: float = 0.0
    timeout: float = 120.0
    max_retries: int = 3
    backoff_seconds: float = 1.0

    def __post_init__(self) -> None:
        _validate_provider_settings(
            self.api_key,
            self.base_url,
            self.model,
            self.timeout,
            self.max_retries,
            self.backoff_seconds,
            self.fallback_models,
            self.input_cost_per_million,
            self.output_cost_per_million,
        )

    def to_chat_policy(self) -> "ChatPolicy":
        """Build an execution policy mirroring this provider configuration."""
        return ChatPolicy(
            model=self.model,
            fallback_models=self.fallback_models,
            timeout=self.timeout,
            max_retries=self.max_retries,
            backoff_seconds=self.backoff_seconds,
            input_cost_per_million=self.input_cost_per_million,
            output_cost_per_million=self.output_cost_per_million,
        )


@dataclass(frozen=True)
class ChatPolicy:
    """Execution policy shared by all provider calls."""

    model: str
    fallback_models: tuple[str, ...] = ()
    timeout: float = 120.0
    max_retries: int = 3
    backoff_seconds: float = 1.0
    min_content_length: int = 1
    delay_seconds: float = 0.0
    max_backoff_seconds: float = 30.0
    jitter_seconds: float = 0.25
    input_cost_per_million: float = 0.0
    output_cost_per_million: float = 0.0
    response_format: dict[str, object] | None = None
    agent_output_kind: Literal["research", "curriculum"] | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.model, str) or not self.model.strip():
            raise ValueError("Model name cannot be empty")
        for fallback in self.fallback_models:
            if not isinstance(fallback, str) or not fallback.strip():
                raise ValueError("fallback_models must contain non-empty model names")
        if (
            not math.isfinite(self.input_cost_per_million)
            or self.input_cost_per_million < 0
            or not math.isfinite(self.output_cost_per_million)
            or self.output_cost_per_million < 0
        ):
            raise ValueError("per-million token costs cannot be negative")
        if not math.isfinite(self.timeout) or self.timeout <= 0:
            raise ValueError("timeout must be greater than zero")
        if self.max_retries < 1:
            raise ValueError("max_retries must be at least one")
        if (
            not math.isfinite(self.backoff_seconds)
            or not math.isfinite(self.delay_seconds)
            or self.backoff_seconds < 0
            or self.delay_seconds < 0
        ):
            raise ValueError("backoff_seconds and delay_seconds cannot be negative")
        if (
            not math.isfinite(self.max_backoff_seconds)
            or not math.isfinite(self.jitter_seconds)
            or self.max_backoff_seconds < 0
            or self.jitter_seconds < 0
        ):
            raise ValueError("backoff and jitter bounds cannot be negative")
        if (
            not math.isfinite(self.input_cost_per_million)
            or not math.isfinite(self.output_cost_per_million)
            or self.input_cost_per_million < 0
            or self.output_cost_per_million < 0
        ):
            raise ValueError("token costs cannot be negative")
        if self.min_content_length < 1:
            raise ValueError("min_content_length must be positive")


def validate_chat_response(response: Any, *, min_content_length: int = 1) -> str:
    """Extract and validate assistant text from an OpenAI-compatible response."""
    if min_content_length < 1:
        raise ValueError("min_content_length must be positive")
    try:
        choices = response.choices
        message = choices[0].message
        content = message.content
    except (AttributeError, IndexError, TypeError) as exc:
        raise ValueError("Provider response does not contain a completion choice") from exc
    return _validate_content(content, min_content_length)


def _validate_content(content: object, min_content_length: int) -> str:
    if not isinstance(content, str) or len(content.strip()) < min_content_length:
        raise ContentValidationError(
            f"Provider response content is empty or shorter than {min_content_length} characters"
        )
    return content.strip()


def _is_loopback_host(hostname: str | None) -> bool:
    """Return True for loopback hosts where an http:// API key is permitted.

    Dotted names are accepted only when every component is a decimal integer and
    ``socket.inet_aton`` maps the host onto 127.0.0.0/8. Strings such as
    ``127.999.0.1`` or ``127...1`` are not addresses, so they are not loopback.
    """
    if not hostname:
        return False
    hostname = hostname.lower().rstrip(".")
    if hostname in {"localhost", "::1", "0.0.0.0"}:
        return True
    parts = hostname.split(".")
    if not 2 <= len(parts) <= 4 or not all(part.isascii() and part.isdigit() for part in parts):
        return False
    numbers = [int(part, 10) for part in parts]
    if len(numbers) == 2:
        first, last = numbers
        if first > 255 or last > 0xFFFFFF:
            return False
    elif len(numbers) == 3:
        first, middle, last = numbers
        if first > 255 or middle > 255 or last > 0xFFFF:
            return False
    else:
        if any(number > 255 for number in numbers):
            return False
        first = numbers[0]
    if first != 127:
        return False
    try:
        packed = socket.inet_aton(hostname)
    except OSError:
        return False
    return packed[0] == 127


def _validate_provider_settings(
    api_key: str,
    base_url: str,
    model: str,
    timeout: float,
    max_retries: int,
    backoff_seconds: float,
    fallback_models: tuple[str, ...] = (),
    input_cost_per_million: float = 0.0,
    output_cost_per_million: float = 0.0,
) -> None:
    if not isinstance(api_key, str) or not api_key.strip():
        raise ValueError("API key cannot be empty")
    parsed = urlparse(base_url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError(f"Invalid base URL: {base_url}")
    if parsed.scheme == "http" and not _is_loopback_host(parsed.hostname):
        raise ValueError(
            f"base_url http:// is only allowed for loopback hosts; refusing to send an API key "
            f"to {base_url}"
        )
    ChatPolicy(
        model=model,
        fallback_models=fallback_models,
        timeout=timeout,
        max_retries=max_retries,
        backoff_seconds=backoff_seconds,
        input_cost_per_million=input_cost_per_million,
        output_cost_per_million=output_cost_per_million,
    )


@dataclass(frozen=True)
class CompletionUsage:
    """Provider usage information normalized across compatible APIs."""

    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    estimated_cost_usd: float = 0.0
    actual_cost_usd: float | None = None
    # Keep this signal on the typed result. Existing manifests use numeric fields.
    local_rate_known: bool = False

    def as_dict(self) -> dict[str, float | int]:
        return {
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
            "estimated_cost_usd": self.estimated_cost_usd,
            "actual_cost_usd": (
                self.estimated_cost_usd if self.actual_cost_usd is None else self.actual_cost_usd
            ),
            "requests": 1,
        }


@dataclass(frozen=True)
class CompletionResult:
    """Validated completion text plus operational metadata."""

    content: str
    model: str
    provider: str
    attempts: int
    usage: CompletionUsage = CompletionUsage()

    def as_dict(self) -> dict[str, object]:
        return {
            "content": self.content,
            "model": self.model,
            "provider": self.provider,
            "attempts": self.attempts,
            "usage": self.usage.as_dict(),
        }


class ProviderRequestError(RuntimeError):
    """Base error for provider calls that were not successfully completed."""

    def __init__(self, message: str, *, retryable: bool = False, attempts: int = 0):
        super().__init__(_redact_sensitive(message))
        self.retryable = retryable
        self.attempts = attempts


class ProviderOfflineError(ProviderRequestError):
    """Raised when an offline run reaches a live provider boundary."""


class ContentValidationError(ValueError):
    """Transient empty or too-short content that should be retried."""


def _wait_with_cancellation(
    seconds: float, cancellation_event: threading.Event | None = None
) -> bool:
    """Wait without making cancellation wait for a backoff or pacing delay."""

    if seconds <= 0:
        return bool(cancellation_event and cancellation_event.is_set())
    if cancellation_event is None:
        time.sleep(seconds)
        return False
    return cancellation_event.wait(seconds)


class RequestLimiter:
    """Small process-local limiter for concurrent provider requests."""

    def __init__(self, max_concurrent: int = 1, min_interval_seconds: float = 0.0):
        if max_concurrent < 1:
            raise ValueError("max_concurrent must be at least one")
        if min_interval_seconds < 0:
            raise ValueError("min_interval_seconds cannot be negative")
        self._semaphore = threading.BoundedSemaphore(max_concurrent)
        self._min_interval = min_interval_seconds
        self._lock = threading.Lock()
        self._next_allowed = 0.0

    def acquire(self, cancellation_event: threading.Event | None = None) -> None:
        """Acquire a slot while allowing callers to cancel a queued request."""

        while not self._semaphore.acquire(timeout=0.05):
            if cancellation_event is not None and cancellation_event.is_set():
                raise ProviderRequestError("provider request cancelled")
        with self._lock:
            wait = max(0.0, self._next_allowed - time.monotonic())
            self._next_allowed = max(time.monotonic(), self._next_allowed) + self._min_interval
        if _wait_with_cancellation(wait, cancellation_event):
            self.release()
            raise ProviderRequestError("provider request cancelled")

    def release(self) -> None:
        self._semaphore.release()

    def __enter__(self) -> "RequestLimiter":
        self.acquire()
        return self

    def __exit__(self, *_args: object) -> None:
        self.release()


def _retry_after_seconds(exc: Exception) -> float | None:
    response = getattr(exc, "response", None)
    headers = getattr(response, "headers", None)
    if not headers:
        return None
    value = headers.get("retry-after") or headers.get("Retry-After")
    try:
        return max(0.0, float(value)) if value is not None else None
    except (TypeError, ValueError):
        if not value:
            return None
        try:
            target = parsedate_to_datetime(str(value)).timestamp()
            return max(0.0, target - time.time())
        except (TypeError, ValueError, OverflowError):
            return None


def _redact_sensitive(value: object) -> str:
    """Remove common credential forms and cap provider text exposed to callers."""

    text = str(value)
    text = re.sub(r"(?:sk|pplx)-[A-Za-z0-9_-]+", "[redacted-key]", text)
    text = re.sub(r"Bearer\s+[A-Za-z0-9._-]+", "Bearer [redacted]", text, flags=re.IGNORECASE)
    text = re.sub(r"(?i)(api[_ -]?key\s*[:=]\s*)\S+", r"\1[redacted]", text)
    text = re.sub(r"eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", "[redacted-jwt]", text)
    return text[:500]


class _ModelRejected(ValueError):
    """A model error returned inside a successful HTTP response."""


def _model_rejected(error: Any, model: str) -> bool:
    if isinstance(error, dict):
        error = error.get("error", error)

    def field(name: str) -> str:
        value = error.get(name) if isinstance(error, dict) else getattr(error, name, None)
        return value.casefold() if isinstance(value, str) else ""

    codes = {
        "invalid_model",
        "invalid_model_id",
        "model_not_found",
        "model_not_supported",
        "unsupported_model",
    }
    if field("param") == "model" or field("code") in codes or field("type") in codes:
        return True
    if field("param"):
        return False
    # Some providers send only a numeric code and a model-specific message.
    message = error.casefold() if isinstance(error, str) else field("message")
    message = message.replace("'", "").replace('"', "").replace("`", "")
    model_id = model.casefold()
    return any(
        marker in message
        for marker in (
            "invalid model",
            "unsupported model",
            "unknown model",
            "is not a valid model",
            "model not supported",
            "model not found",
            f"model {model_id} not found",
            f"model {model_id} does not exist",
            f"model {model_id} is not supported",
            # A routing filter can also yield a 404 with "no endpoints found".
            "no endpoints for this model found",
            f"no endpoints found for {model_id}",
        )
    )


def _safe_provider_error(exc: Exception) -> str:
    """Expose only provider error class/status, never prompt or response text."""

    status_code = getattr(exc, "status_code", None)
    status = f" status={status_code}" if isinstance(status_code, int) else ""
    redacted = _redact_sensitive(exc)
    credential_marker = " [redacted-key]" if "[redacted-key]" in redacted else ""
    return f"{type(exc).__name__}{status}{credential_marker}"


def _is_retryable_error(exc: Exception) -> bool:
    if isinstance(exc, ContentValidationError):
        return True
    status_code = getattr(exc, "status_code", None)
    if isinstance(status_code, int):
        return status_code in {408, 409, 425, 429} or status_code >= 500
    name = type(exc).__name__.lower()
    return any(token in name for token in ("timeout", "connection", "rate_limit"))


# Uncached USD per million tokens, checked 2026-12-22. Tool fees are excluded.
# Use provider-reported totals when available. Keep the earlier Sonnet rate
# for explicit selections. Unknown models have no local rate.
_DEFAULT_COST_PER_MILLION: dict[str, tuple[float, float]] = {
    DEFAULT_PERPLEXITY_MODEL: (0.25, 2.50),
    DEFAULT_OPENROUTER_MODEL: (3.00, 15.00),
    "anthropic/claude-3.5-sonnet": (3.00, 15.00),
}


def _effective_cost_rates(policy: ChatPolicy) -> tuple[float, float] | None:
    """Resolve explicit policy rates, falling back to known default-model rates."""
    if policy.input_cost_per_million or policy.output_cost_per_million:
        return policy.input_cost_per_million, policy.output_cost_per_million
    return _DEFAULT_COST_PER_MILLION.get(policy.model)


def _usage_from_response(response: object, policy: ChatPolicy) -> CompletionUsage:
    usage = getattr(response, "usage", None)
    prompt = int(getattr(usage, "prompt_tokens", getattr(usage, "input_tokens", 0)) or 0)
    completion = int(getattr(usage, "completion_tokens", getattr(usage, "output_tokens", 0)) or 0)
    total = int(getattr(usage, "total_tokens", prompt + completion) or 0)
    rates = _effective_cost_rates(policy)
    input_rate, output_rate = rates or (0.0, 0.0)
    cost = (prompt * input_rate + completion * output_rate) / 1_000_000
    provider_cost = getattr(usage, "cost", None)
    if isinstance(provider_cost, dict):
        provider_cost = provider_cost.get("total_cost")
    else:
        provider_cost = getattr(provider_cost, "total_cost", provider_cost)
    if provider_cost is None:
        provider_cost = getattr(usage, "total_cost", None)
    actual_cost = None
    if provider_cost is not None and not isinstance(provider_cost, bool):
        try:
            value = float(provider_cost)
        except (TypeError, ValueError, OverflowError):
            pass
        else:
            if math.isfinite(value) and value >= 0:
                actual_cost = value
    return CompletionUsage(
        prompt, completion, total, cost, actual_cost, local_rate_known=rates is not None
    )


def _agent_object_format(kind: Literal["research", "curriculum"] | None) -> dict[str, object]:
    """Request the envelope the stage parser requires. Generic callers need only an object."""
    schema: dict[str, object] = {"type": "object"}
    if kind is not None:
        fields: dict[str, object] = {
            "schema_version": {"type": "string", "enum": ["1.0"]},
            "kind": {"type": "string", "enum": [kind]},
        }
        if kind == "research":
            fields["content"] = {"type": "string"}
            fields["citations"] = {"type": "array", "items": {"type": "string"}, "minItems": 1}
        else:
            fields["sections"] = {"type": "object", "additionalProperties": {"type": "string"}}
        schema.update(properties=fields, required=list(fields))
    return {
        "type": "json_schema",
        "json_schema": {"name": f"start_{kind or 'object'}", "schema": schema},
    }


def _request_completion(
    client: OpenAI,
    messages: list[dict[str, str]],
    policy: ChatPolicy,
    *,
    provider: str,
    connectivity_probe: bool,
) -> tuple[Any, str]:
    # Qualified IDs on Perplexity use the Agent API. Preserve caller-supplied
    # endpoints and the original Chat Completions path for unqualified IDs.
    base = str(getattr(client, "base_url", "")).rstrip("/")
    agent = (
        provider in ("perplexity", "openai-compatible")
        and base in (_PERPLEXITY_ROOT, _PERPLEXITY_V1)
        and "/" in policy.model
    )
    request: dict[str, Any] = {"model": policy.model, "timeout": policy.timeout}
    response: Any
    if agent:
        request["input"] = [
            {"type": "message", "role": message["role"], "content": message["content"]}
            for message in messages
        ]
        request["store"] = False
        if connectivity_probe:
            request["max_output_tokens"] = 8
        else:
            request["tools"] = [{"type": "web_search"}]
        if policy.response_format is not None:
            output_format = policy.response_format
            if output_format == {"type": "json_object"}:
                output_format = _agent_object_format(policy.agent_output_kind)
            request["extra_body"] = {"response_format": output_format}
        response = client.with_options(base_url=_PERPLEXITY_V1).responses.create(**request)
    else:
        request["messages"] = messages
        if connectivity_probe:
            request["max_tokens"] = 8
        if policy.response_format is not None:
            request["response_format"] = policy.response_format
        response = client.chat.completions.create(**request)

    error = getattr(response, "error", None)
    if error:
        if _model_rejected(error, policy.model):
            raise _ModelRejected()
        raise ValueError("Provider returned an error")
    if agent:
        if response.status != "completed":
            raise ValueError("Provider did not complete the response")
        return response, _validate_content(response.output_text, policy.min_content_length)
    return response, validate_chat_response(response, min_content_length=policy.min_content_length)


def complete_chat_result(
    client: OpenAI,
    messages: list[dict[str, str]],
    policy: ChatPolicy,
    *,
    provider: str = "openai-compatible",
    limiter: RequestLimiter | None = None,
    offline: bool = False,
    cancellation_event: threading.Event | None = None,
    connectivity_probe: bool = False,
) -> CompletionResult:
    """Execute a bounded request and return validated text plus usage metadata."""

    if offline:
        raise ProviderOfflineError("offline mode refuses live provider requests")
    if client is None or not hasattr(client, "chat"):
        raise ValueError("client must provide a chat completions interface")
    if not messages or any(
        not isinstance(message, dict)
        or not isinstance(message.get("role"), str)
        or not isinstance(message.get("content"), str)
        or not message["content"].strip()
        for message in messages
    ):
        raise ValueError("messages must contain non-empty role and content strings")
    model_pool = (policy.model, *policy.fallback_models)
    total_attempts = 0
    last_error: Exception | None = None
    last_retryable = False
    model_rejected = False
    for active_model in model_pool:
        active_policy = replace(policy, model=active_model)
        for attempt in range(policy.max_retries):
            total_attempts += 1
            if cancellation_event is not None and cancellation_event.is_set():
                raise ProviderRequestError("provider request cancelled", attempts=total_attempts)
            try:
                if limiter is not None:
                    limiter.acquire(cancellation_event)
                try:
                    response, content = _request_completion(
                        client,
                        messages,
                        active_policy,
                        provider=provider,
                        connectivity_probe=connectivity_probe,
                    )
                finally:
                    if limiter is not None:
                        limiter.release()
                if _wait_with_cancellation(policy.delay_seconds, cancellation_event):
                    raise ProviderRequestError(
                        "provider request cancelled", attempts=total_attempts
                    )
                return CompletionResult(
                    content=content,
                    model=active_model,
                    provider=provider,
                    attempts=total_attempts,
                    usage=_usage_from_response(response, active_policy),
                )
            except Exception as exc:
                if isinstance(exc, ProviderRequestError):
                    raise
                if isinstance(exc, _ModelRejected) or (
                    getattr(exc, "status_code", None) in (400, 403, 404, 422)
                    and _model_rejected(getattr(exc, "body", None) or exc, active_model)
                ):
                    model_rejected = True
                retryable = _is_retryable_error(exc)
                last_error = exc
                last_retryable = retryable
                if not retryable or attempt + 1 >= policy.max_retries:
                    # Give up on this model; fall back to the next one if any.
                    break
                retry_after = _retry_after_seconds(exc)
                delay = (
                    retry_after
                    if retry_after is not None
                    else policy.backoff_seconds * (2**attempt)
                )
                # Apply jitter before capping so the configured bound is respected.
                if policy.jitter_seconds:
                    delay += random.uniform(0.0, policy.jitter_seconds)
                delay = min(policy.max_backoff_seconds, delay)
                if _wait_with_cancellation(delay, cancellation_event):
                    raise ProviderRequestError(
                        "provider request cancelled", attempts=total_attempts
                    ) from None
    guidance = ""
    if model_rejected:
        setting = {
            "perplexity": "--perplexity-model or PERPLEXITY_MODEL",
            "openrouter": "--openrouter-model or OPENROUTER_MODEL",
        }.get(provider, "the model ID")
        guidance = (
            f". Provider rejected a configured model. Check {setting}, "
            "any fallback IDs and account access against the provider catalog."
        )
    raise ProviderRequestError(
        "Provider completion failed after "
        f"{total_attempts} attempt(s) across {len(model_pool)} model(s): "
        f"{_safe_provider_error(last_error) if last_error else 'unknown error'}{guidance}",
        retryable=last_retryable,
        attempts=total_attempts,
    ) from None


class ProviderAdapter:
    """Provider boundary carrying stable identity and operational policy."""

    def __init__(
        self,
        client: OpenAI,
        *,
        provider: str,
        policy: ChatPolicy,
        limiter: RequestLimiter | None = None,
        offline: bool = False,
        cancellation_event: threading.Event | None = None,
    ) -> None:
        if not provider or not provider.strip():
            raise ValueError("provider cannot be empty")
        self.client = client
        self.provider = provider.strip()
        self.policy = policy
        self.limiter = limiter
        self.offline = offline
        self.cancellation_event = cancellation_event

    def complete(self, messages: list[dict[str, str]]) -> CompletionResult:
        """Complete a request using the configured provider policy."""

        return complete_chat_result(
            self.client,
            messages,
            self.policy,
            provider=self.provider,
            limiter=self.limiter,
            offline=self.offline,
            cancellation_event=self.cancellation_event,
        )


def _validate_config(config: PerplexityConfig | OpenRouterConfig) -> None:
    _validate_provider_settings(
        config.api_key,
        config.base_url,
        config.model,
        config.timeout,
        config.max_retries,
        config.backoff_seconds,
    )


def build_perplexity_client(config: Optional[PerplexityConfig] = None) -> OpenAI:
    """Build Perplexity client for research tasks.

    Args:
        config: Optional configuration. If None, loads from environment.

    Returns:
        OpenAI client configured for Perplexity API

    Raises:
        EnvironmentError: If PERPLEXITY_API_KEY is not found or invalid
        ValueError: If configuration parameters are invalid
    """
    if config is None:
        load_project_env()
        api_key = os.environ.get("PERPLEXITY_API_KEY")
        if not api_key:
            raise EnvironmentError(
                "PERPLEXITY_API_KEY environment variable is required. "
                "Please set it in your .env file or environment."
            )

        # Basic validation of API key format
        if len(api_key.strip()) < 10:
            raise ValueError("PERPLEXITY_API_KEY appears to be invalid (too short)")

        config = PerplexityConfig(
            api_key=api_key.strip(),
            model=resolve_perplexity_model(),
        )

    _validate_config(config)

    try:
        return OpenAI(
            api_key=config.api_key,
            base_url=config.base_url,
            timeout=config.timeout,
            max_retries=0,
        )
    except Exception as e:
        raise EnvironmentError(f"Failed to create Perplexity client: {_redact_sensitive(e)}") from e


def build_openrouter_client(config: Optional[OpenRouterConfig] = None) -> OpenAI:
    """Build OpenRouter client for content generation tasks.

    Args:
        config: Optional configuration. If None, loads from environment.

    Returns:
        OpenAI client configured for OpenRouter API

    Raises:
        EnvironmentError: If OPENROUTER_API_KEY is not found or invalid
        ValueError: If configuration parameters are invalid
    """
    if config is None:
        load_project_env()
        api_key = os.environ.get("OPENROUTER_API_KEY")
        if not api_key:
            raise EnvironmentError(
                "OPENROUTER_API_KEY environment variable is required. "
                "Please set it in your .env file or environment."
            )

        # Basic validation of API key format
        if len(api_key.strip()) < 10:
            raise ValueError("OPENROUTER_API_KEY appears to be invalid (too short)")

        config = OpenRouterConfig(
            api_key=api_key.strip(),
            model=resolve_openrouter_model(),
        )

    _validate_config(config)

    try:
        return OpenAI(
            api_key=config.api_key,
            base_url=config.base_url,
            timeout=config.timeout,
            max_retries=0,
        )
    except Exception as e:
        raise EnvironmentError(f"Failed to create OpenRouter client: {_redact_sensitive(e)}") from e
