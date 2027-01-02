"""Cleartext API keys are allowed only for hosts that are actually loopback."""

from __future__ import annotations

import pytest

from src.perplexity.clients import PerplexityConfig, _is_loopback_host


@pytest.mark.parametrize(
    "hostname",
    [
        "127.0.0.1",
        "127.1",
        "127.0.1",
        "127.0.0.01",
        "127.255.255.255",
        "127.65536",
        "localhost",
        "LOCALHOST.",
        "::1",
        "0.0.0.0",
    ],
)
def test_real_loopback_hosts(hostname: str) -> None:
    assert _is_loopback_host(hostname) is True


@pytest.mark.parametrize(
    "hostname",
    [
        "127.999.0.1",
        "127...1",
        "127.0.0.256",
        "127.256.0.1",
        "127.0.0.08",
        "0127.0.0.1",
        "2130706433",
        None,
        "",
        "example.com",
    ],
)
def test_non_addresses_are_not_loopback(hostname: str | None) -> None:
    assert _is_loopback_host(hostname) is False


def test_http_api_key_refused_for_illegal_dotted_name() -> None:
    with pytest.raises(ValueError, match="loopback"):
        PerplexityConfig(api_key="secret", base_url="http://127.999.0.1")
    PerplexityConfig(api_key="secret", base_url="http://127.1/v1")
    PerplexityConfig(api_key="secret", base_url="http://127.0.0.1/v1")
