from __future__ import annotations

import json
import traceback

import httpx2
import pytest
from fixtures import LocalCompletionServer
from openai import OpenAI

from src.perplexity import clients, curriculum, domain, entity, translation
from src.perplexity.clients import (
    ChatPolicy,
    OpenRouterConfig,
    PerplexityConfig,
    build_openrouter_client,
    build_perplexity_client,
)


def test_provider_configs_are_explicit() -> None:
    perplexity = PerplexityConfig(api_key="configured", model="research-model")
    openrouter = OpenRouterConfig(api_key="configured", model="content-model")
    assert build_perplexity_client(perplexity).base_url.host == "api.perplexity.ai"
    assert build_openrouter_client(openrouter).base_url.host == "openrouter.ai"
    assert ChatPolicy(model="local", min_content_length=3).model == "local"


def test_provider_credentials_are_required(monkeypatch) -> None:
    monkeypatch.setattr(clients, "load_project_env", lambda: None)
    monkeypatch.setenv("PERPLEXITY_API_KEY", "")
    monkeypatch.setenv("OPENROUTER_API_KEY", "")
    with pytest.raises(EnvironmentError):
        build_perplexity_client()
    with pytest.raises(EnvironmentError):
        build_openrouter_client()


def test_policy_rejects_invalid_values() -> None:
    with pytest.raises(ValueError, match="max_retries"):
        ChatPolicy(model="local", max_retries=0)


@pytest.mark.parametrize(
    ("prefix", "config_type", "builder"),
    [
        ("PERPLEXITY", PerplexityConfig, build_perplexity_client),
        ("OPENROUTER", OpenRouterConfig, build_openrouter_client),
    ],
)
def test_builders_preserve_explicit_models_and_reject_empty_exports(
    monkeypatch, tmp_path, prefix, config_type, builder
):
    env = tmp_path / "settings.env"
    env.write_text(f"{prefix}_MODEL=file/model\n", encoding="utf-8")
    load = clients.load_project_env
    monkeypatch.setattr(clients, "load_project_env", lambda: load(env))
    monkeypatch.setenv(f"{prefix}_API_KEY", "local-only-test")
    monkeypatch.setenv(f"{prefix}_MODEL", "")
    with pytest.raises(ValueError, match="Model name cannot be empty"):
        builder()
    config = config_type(api_key="local-only-test", model="chosen/model")
    with builder(config):
        assert config.to_chat_policy().model == "chosen/model"


class _LocalTransport(httpx2.BaseTransport):
    """Pass requests through the installed SDK without opening a socket."""

    def __init__(self, *replies):
        self.replies = iter(replies)
        self.requests = []
        self.timeouts = []

    def handle_request(self, request):
        self.requests.append((str(request.url), json.loads(request.read())))
        self.timeouts.append(request.extensions["timeout"])
        status, payload = next(self.replies)
        return httpx2.Response(status, json=payload)

    def client(self, base_url="https://api.perplexity.ai"):
        return OpenAI(
            api_key="local-only",
            base_url=base_url,
            max_retries=0,
            http_client=httpx2.Client(transport=self, trust_env=False),
        )


def _agent_reply(status="completed", text="  Research result  "):
    return {
        "object": "response",
        "status": status,
        "output": [
            {"type": "search_results", "results": []},
            {
                "type": "message",
                "role": "assistant",
                "content": [{"type": "output_text", "text": text}],
            },
        ],
        "usage": {
            "input_tokens": 20,
            "output_tokens": 4,
            "total_tokens": 24,
            "cost": {"total_cost": 0.002},
        },
    }


@pytest.mark.parametrize("research", [domain.chat_result, entity.chat_result])
def test_default_research_uses_agent_with_search(monkeypatch, research):
    monkeypatch.delenv("PERPLEXITY_MODEL", raising=False)
    transport = _LocalTransport((200, _agent_reply()))
    with transport.client() as client:
        result = research(client, "question", "guidance", limiter=clients.RequestLimiter())
    assert len(transport.requests) == 1
    url, body = transport.requests[0]
    assert url == "https://api.perplexity.ai/v1/responses"
    assert body["model"] == result.model == PerplexityConfig(api_key="local").model
    assert result.model == "perplexity/sonar"
    assert body["input"] == [
        {"type": "message", "role": "system", "content": "guidance"},
        {"type": "message", "role": "user", "content": "question"},
    ]
    assert body["tools"] == [{"type": "web_search"}]
    assert body["store"] is False
    assert set(transport.timeouts[0].values()) == {60.0}
    assert "messages" not in body and "response_format" not in body
    assert result.content == "Research result"
    assert (result.usage.prompt_tokens, result.usage.completion_tokens) == (20, 4)
    assert result.usage.estimated_cost_usd == pytest.approx(0.000015)
    assert result.usage.actual_cost_usd == 0.002


def test_agent_rejects_partial_text_and_keeps_the_json_contract():
    transport = _LocalTransport((200, _agent_reply("incomplete")))
    with transport.client() as client, pytest.raises(clients.ProviderRequestError):
        domain.chat_result(
            client, "question", "guidance", model="perplexity/sonar", strict_schema=True
        )
    assert transport.requests[0][1]["response_format"]["type"] == "json_schema"


def test_strict_agent_requests_match_both_stage_parsers(tmp_path, monkeypatch):
    monkeypatch.setenv("PERPLEXITY_MODEL", "vendor/chosen")
    research = {
        "schema_version": "1.0",
        "kind": "research",
        "content": "A short analysis.",
        "citations": ["https://example.org/source"],
    }
    lesson = {
        "schema_version": "1.0",
        "kind": "curriculum",
        "sections": {"Overview": "A short lesson."},
    }
    transport = _LocalTransport(
        (200, _agent_reply(text=json.dumps(research))),
        (200, _agent_reply(text=json.dumps(lesson))),
    )
    with transport.client("https://api.perplexity.ai/v1/") as client:
        result = domain.analyze_domain(
            client, "Subject", "Foundation", str(tmp_path), strict_schema=True, timeout=2.5
        )
    assert result.domain_analysis == research["content"]
    assert result.curriculum_content == "# Overview\n\nA short lesson."
    assert result.metadata["citations_analysis"] == research["citations"]
    assert result.metadata["model"] == result.metadata["model_curriculum"] == "vendor/chosen"
    assert len(transport.requests) == 2
    for (url, body), expected in zip(transport.requests, (research, lesson), strict=True):
        assert url == "https://api.perplexity.ai/v1/responses"
        assert body["model"] == "vendor/chosen" and body["store"] is False
        assert body["tools"] == [{"type": "web_search"}]
        schema = body["response_format"]["json_schema"]["schema"]
        assert set(schema["required"]) == set(expected)
        assert schema["properties"]["kind"]["enum"] == [expected["kind"]]
        assert schema["properties"]["schema_version"]["enum"] == ["1.0"]
    assert all(set(opts.values()) == {2.5} for opts in transport.timeouts)


def test_agent_missing_citations_refuses_to_write_research(tmp_path):
    from src.pipeline.schemas import StructuredPayloadError

    reply = {"schema_version": "1.0", "kind": "research", "content": "Analysis", "citations": []}
    transport = _LocalTransport((200, _agent_reply(text=json.dumps(reply))))
    with transport.client() as client, pytest.raises(StructuredPayloadError, match="citation"):
        entity.research_target_audience(
            client,
            "Reader",
            "Foundation",
            str(tmp_path),
            model="perplexity/sonar",
            strict_schema=True,
        )
    assert not list(tmp_path.iterdir())
    schema = transport.requests[0][1]["response_format"]["json_schema"]["schema"]
    assert "citations" in schema["required"]


@pytest.mark.parametrize("empty", ["", "  ", None])
def test_empty_agent_text_retries_only_within_policy(empty):
    reply = _agent_reply(text=empty)
    if empty is None:
        reply["output"] = []
    transport = _LocalTransport((200, reply), (200, reply))
    policy = ChatPolicy(
        model="perplexity/sonar", max_retries=2, backoff_seconds=0, jitter_seconds=0
    )
    with transport.client() as client, pytest.raises(clients.ProviderRequestError) as failure:
        clients.complete_chat_result(client, [{"role": "user", "content": "Query"}], policy)
    assert failure.value.attempts == len(transport.requests) == 2
    assert failure.value.retryable


@pytest.mark.parametrize(
    "invalid",
    [
        {"timeout": 0},
        {"timeout": float("nan")},
        {"max_retries": 0},
        {"min_content_length": 0},
        {"input_cost_per_million": -1},
        {"output_cost_per_million": float("inf")},
    ],
)
def test_invalid_parameters_stop_before_dispatch(invalid):
    transport = _LocalTransport()
    with transport.client() as client, pytest.raises(ValueError):
        clients.complete_chat_result(
            client,
            [{"role": "user", "content": "Query"}],
            ChatPolicy(model="perplexity/sonar", **invalid),
        )
    assert not transport.requests


@pytest.mark.parametrize(
    ("provider_cost", "actual"),
    [
        (0, 0.0),
        ("0.002", 0.002),
        (None, None),
        (-1, None),
        ("nan", None),
        ("inf", None),
        (False, None),
    ],
)
def test_reported_zero_is_distinct_from_unknown_or_invalid_price(provider_cost, actual):
    reply = _agent_reply()
    reply["usage"]["cost"] = {"total_cost": provider_cost}
    transport = _LocalTransport((200, reply))
    with transport.client() as client:
        usage = entity.chat_result(client, "question", "guidance", model="vendor/unpriced").usage
    assert usage.actual_cost_usd == actual
    assert usage.estimated_cost_usd == 0.0 and not usage.local_rate_known


def test_explicit_chat_fallback_preserves_format_and_price_override():
    transport = _LocalTransport(
        (400, {"error": {"code": "unsupported_model"}}),
        (
            200,
            {
                "choices": [{"message": {"role": "assistant", "content": "Answer"}}],
                "usage": {"prompt_tokens": 20, "completion_tokens": 4, "cost": 0},
            },
        ),
    )
    with transport.client() as client:
        result = domain.chat_result(
            client,
            "question",
            "guidance",
            model="perplexity/sonar",
            fallback_models=("custom",),
            strict_schema=True,
            input_cost_per_million=2,
            output_cost_per_million=4,
        )
    assert result.model == "custom" and result.attempts == 2
    assert result.usage.local_rate_known
    assert result.usage.estimated_cost_usd == pytest.approx(0.000056)
    assert result.usage.actual_cost_usd == result.usage.as_dict()["actual_cost_usd"] == 0
    url, body = transport.requests[1]
    assert url == "https://api.perplexity.ai/chat/completions"
    assert body["model"] == "custom" and body["response_format"] == {"type": "json_object"}
    assert "store" not in body and "tools" not in body


def test_openrouter_default_remains_chat_and_preserves_missing_cost(monkeypatch):
    monkeypatch.delenv("OPENROUTER_MODEL", raising=False)
    reply = {
        "choices": [{"message": {"role": "assistant", "content": "A sufficiently long lesson."}}],
        "usage": {"prompt_tokens": 20, "completion_tokens": 4},
    }
    transport = _LocalTransport((200, reply))
    with transport.client("https://openrouter.ai/api/v1") as client:
        result = curriculum.chat_result(client, "question", "guidance")
    url, body = transport.requests[0]
    assert url == "https://openrouter.ai/api/v1/chat/completions"
    assert body["model"] == "anthropic/claude-sonnet-4.6"
    assert "messages" in body and "input" not in body and "store" not in body
    assert result.usage.actual_cost_usd is None and result.usage.local_rate_known
    assert result.usage.estimated_cost_usd == pytest.approx(0.00012)


def test_overrides_and_custom_chat_endpoint(monkeypatch):
    seen = []

    def respond(body):
        seen.append(body["model"])
        return "Detailed text for a local curriculum and its translation."

    monkeypatch.setenv("PERPLEXITY_MODEL", "local/research")
    monkeypatch.delenv("OPENROUTER_MODEL", raising=False)
    with LocalCompletionServer(respond) as server, server.client() as client:
        domain.chat_result(client, "question", "guidance")
        entity.chat_result(client, "question", "guidance", model="explicit")
        result = curriculum.chat_result(client, "outline", "guidance")
        monkeypatch.setenv("OPENROUTER_MODEL", "local/writer")
        translation.translate_curriculum_result(client, "A short example.", "Spanish")
        curriculum.chat_result(client, "outline", "guidance", model="chosen/writer")
    assert result.model == OpenRouterConfig(api_key="local").model == "anthropic/claude-sonnet-4.6"
    assert seen == ["local/research", "explicit", result.model, "local/writer", "chosen/writer"]


@pytest.mark.parametrize(
    ("status", "detail", "model_error"),
    [
        (400, {"type": "invalid_model"}, True),
        (404, {"code": "model_not_found"}, True),
        (422, {"param": "model"}, True),
        (400, {"message": "Model not supported"}, True),
        (403, {"message": "Model 'perplexity/unknown' does not exist"}, True),
        (403, {"message": "Access denied"}, False),
        (400, {"param": "input", "message": "Invalid model mentioned in input"}, False),
        (404, {"message": "Route not found"}, False),
        (401, {"message": "Invalid model"}, False),
        (200, {"code": "model_not_found"}, True),
    ],
)
def test_perplexity_model_error_is_specific_and_private(status, detail, model_error):
    detail = {**detail, "message": detail.get("message", "") + " private body"}
    question = "private question"
    transport = _LocalTransport((status, {"error": detail}))
    with transport.client() as client, pytest.raises(clients.ProviderRequestError) as failure:
        entity.chat_result(client, question, "system", model="perplexity/unknown")
    assert len(transport.requests) == failure.value.attempts == 1
    assert failure.value.retryable is False
    assert ("PERPLEXITY_MODEL" in str(failure.value)) is model_error
    assert ("rejected a configured model" in str(failure.value)) is model_error
    trace = "".join(traceback.format_exception(failure.value))
    assert "private body" not in trace and question not in trace
    assert "perplexity/unknown" not in str(failure.value)


def test_rejection_allows_only_the_configured_fallback():
    transport = _LocalTransport(
        (400, {"error": {"type": "invalid_model"}}),
        (200, _agent_reply()),
    )
    with transport.client() as client:
        result = domain.chat_result(
            client, "question", "system", model="custom", fallback_models=("perplexity/sonar",)
        )
    assert result.attempts == 2 and result.model == "perplexity/sonar"
    assert result.usage.estimated_cost_usd == pytest.approx(0.000015)
    assert [(url, body["model"]) for url, body in transport.requests] == [
        ("https://api.perplexity.ai/chat/completions", "custom"),
        ("https://api.perplexity.ai/v1/responses", "perplexity/sonar"),
    ]


def test_model_hint_survives_a_different_fallback_failure():
    transport = _LocalTransport(
        (400, {"error": {"type": "invalid_model"}}),
        (503, {"error": {"message": "Temporarily unavailable"}}),
    )
    with transport.client() as client, pytest.raises(clients.ProviderRequestError) as failure:
        entity.chat_result(
            client, "question", "system", model="old", fallback_models=("next",), max_retries=1
        )
    assert failure.value.attempts == 2 and failure.value.retryable
    assert "PERPLEXITY_MODEL" in str(failure.value) and "status=503" in str(failure.value)


@pytest.mark.parametrize(
    ("message", "model_error"),
    [
        ("No endpoints for this model found.", True),
        ("No endpoints found for selected/writer", True),
        ("No endpoints found for the request with quantization: int8.", False),
    ],
)
def test_probe_is_bounded_and_redacts_openrouter_rejection(monkeypatch, message, model_error):
    from src.system.dependencies import probe_api_connectivity

    research = _LocalTransport((200, _agent_reply()))
    writing = _LocalTransport((404, {"error": {"code": 404, "message": message + " private"}}))

    def build_research():
        monkeypatch.setenv("PERPLEXITY_MODEL", "perplexity/sonar")
        return research.client()

    monkeypatch.setenv("PERPLEXITY_MODEL", "before-builder")
    monkeypatch.setenv("OPENROUTER_MODEL", "selected/writer")
    monkeypatch.setattr(clients, "build_perplexity_client", build_research)
    monkeypatch.setattr(
        clients, "build_openrouter_client", lambda: writing.client("https://openrouter.ai/api/v1")
    )
    result = probe_api_connectivity()
    assert result["perplexity"] is True and result["openrouter"] is False
    assert len(research.requests) == len(writing.requests) == 1
    assert research.requests[0][1]["max_output_tokens"] == 8
    assert research.requests[0][1]["store"] is False
    assert set(research.timeouts[0].values()) == set(writing.timeouts[0].values()) == {10.0}
    assert "tools" not in research.requests[0][1]
    assert writing.requests[0][0] == "https://openrouter.ai/api/v1/chat/completions"
    assert writing.requests[0][1]["max_tokens"] == 8
    assert writing.requests[0][1]["model"] == "selected/writer"
    assert ("OPENROUTER_MODEL" in result["errors"]["openrouter"]) is model_error
    assert "private" not in str(result) and "selected/writer" not in str(result)


def test_offline_model_precedence_and_manifest_preservation(tmp_path, monkeypatch):
    from learning.curriculum_creation.generate_custom_curriculum import main

    def plan(run_id, *extra, expected=0):
        args = [
            "--non-interactive",
            "--offline",
            "--dry-run",
            "--max-concurrent",
            "1",
            "--output-dir",
            str(tmp_path),
            "--run-id",
            run_id,
            *extra,
        ]
        assert main(args) == expected
        return tmp_path / "written_curriculums" / ".runs" / run_id / "manifest.json"

    def selected(path):
        metadata = json.loads(path.read_bytes())["provider_metadata"]
        return metadata["research"]["model"], metadata["content"]["model"]

    monkeypatch.delenv("PERPLEXITY_MODEL", raising=False)
    monkeypatch.delenv("OPENROUTER_MODEL", raising=False)
    first = plan("defaults")
    original = first.read_bytes()
    assert selected(first) == ("perplexity/sonar", "anthropic/claude-sonnet-4.6")
    monkeypatch.setenv("PERPLEXITY_MODEL", "env/research")
    monkeypatch.setenv("OPENROUTER_MODEL", "env/writer")
    assert selected(plan("environment")) == ("env/research", "env/writer")
    cli = plan("flags", "--perplexity-model", "cli/research", "--openrouter-model", "cli/writer")
    assert selected(cli) == ("cli/research", "cli/writer")
    plan("defaults", "--resume", expected=1)
    assert first.read_bytes() == original
