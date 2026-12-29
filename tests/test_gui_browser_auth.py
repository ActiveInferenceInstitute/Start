"""Exercise the browser bootstrap and authenticated API without starting a provider."""

from __future__ import annotations

import json
import threading
from contextlib import contextmanager
from http import HTTPStatus
from http.client import HTTPConnection

import pytest

from learning.curriculum_creation import generate_curriculum_gui as gui


@contextmanager
def _serving(token: str | None):
    with gui._GuiServer("127.0.0.1", 0, token) as server:
        thread = threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True)
        thread.start()
        try:
            yield server
        finally:
            server.shutdown()
            thread.join(timeout=2)
            assert not thread.is_alive()


def _request(server, method, path, *, headers=None, body=None):
    client = HTTPConnection("127.0.0.1", server.server_port, timeout=3)
    try:
        client.request(method, path, body=body, headers=headers or {})
        response = client.getresponse()
        assert response.getheader("Cache-Control") == "no-store"
        assert response.getheader("Referrer-Policy") == "same-origin"
        return response.status, response.read().decode()
    finally:
        client.close()


def test_token_bootstrap_and_run(monkeypatch: pytest.MonkeyPatch) -> None:
    token = "offline-gui-test"
    started = threading.Event()
    monkeypatch.setattr(gui, "_RUN_ACTIVE", False)
    monkeypatch.setattr(gui, "_CANCEL_EVENT", threading.Event())
    monkeypatch.setattr(gui, "_run_pipeline_in_thread", lambda config: started.set())
    monkeypatch.setattr(gui._STATUS, "results", {"demo": {"success": 1}})

    with _serving(token) as server:
        for path in ("/", "/index.html"):
            status, shell = _request(server, "GET", path)
            assert status == HTTPStatus.OK and token not in shell
            assert 'type="password"' in shell
            assert "headers.set('X-START-Token', authToken)" in shell
            assert "localStorage" not in shell and "sessionStorage" not in shell
            assert "redirect: 'error'" in shell
            for endpoint in ("/options", "/start", "/status", "/results"):
                assert f"apiRequest('{endpoint}'" in shell
        for method, path in (
            ("GET", "/options"),
            ("GET", "/status"),
            ("GET", "/results"),
            ("POST", "/start"),
            ("POST", "/cancel"),
        ):
            for headers in ({}, {"X-START-Token": "incorrect"}):
                status, message = _request(server, method, path, headers=headers)
                assert status == HTTPStatus.UNAUTHORIZED and token not in message
        assert not started.is_set()

        headers = {"X-START-Token": token}
        status, body = _request(server, "GET", "/options", headers=headers)
        assert status == HTTPStatus.OK and token not in body
        defaults = json.loads(body)["defaults"]
        origin = f"http://127.0.0.1:{server.server_port}"
        headers.update({"Origin": origin, "Content-Type": "application/json"})
        status, _ = _request(server, "POST", "/start", headers=headers, body=json.dumps(defaults))
        assert status == HTTPStatus.ACCEPTED and started.wait(timeout=1)
        status, body = _request(server, "GET", "/status", headers=headers)
        assert status == HTTPStatus.OK and json.loads(body)["running"]
        status, body = _request(server, "GET", "/results", headers=headers)
        assert status == HTTPStatus.OK and "1 successful" in body
        status, _ = _request(server, "POST", "/cancel", headers=headers)
        assert status == HTTPStatus.ACCEPTED and gui._CANCEL_EVENT.is_set()


def test_browser_post_requires_matching_socket_host_port_and_origin(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(gui, "_RUN_ACTIVE", False)
    with _serving("offline") as server:
        # Simulate the operator's explicit DNS bind without external DNS or network access.
        server.bind_host = "gui.example"
        authority = f"gui.example:{server.server_port}"
        origin = f"http://{authority}"
        headers = {"Host": authority, "Origin": origin, "X-START-Token": "offline"}
        for extra in (
            {},
            {"Referer": f"{origin}/index.html", "Sec-Fetch-Site": "same-origin"},
        ):
            status, _ = _request(server, "POST", "/cancel", headers=headers | extra)
            assert status == HTTPStatus.CONFLICT  # Reached the idle-run guard.
        for extra in (
            {"Origin": "null"},
            {"Origin": "http://[invalid"},
            {"Origin": "http://gui.example:1"},
            {"Origin": f"https://{authority}"},
            {"Origin": f"http://127.0.0.1:{server.server_port}"},
            {"Origin": f"http://user@{authority}"},
            {"Origin": origin + "/other"},
            {"Referer": "http://other.example/"},
            {"Sec-Fetch-Site": "cross-site"},
            {"Host": "other.example", "Origin": "http://other.example"},
        ):
            status, _ = _request(server, "POST", "/cancel", headers=headers | extra)
            assert status == HTTPStatus.FORBIDDEN


def test_loopback_remains_token_optional(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(gui, "_RUN_ACTIVE", False)
    with _serving(None) as server:
        assert _request(server, "GET", "/status")[0] == HTTPStatus.OK
        assert _request(server, "POST", "/cancel")[0] == HTTPStatus.CONFLICT
        status, _ = _request(server, "POST", "/cancel", headers={"Origin": "http://other.example"})
        assert status == HTTPStatus.FORBIDDEN


@pytest.mark.parametrize("token", ["", "  ", "ends ", "\n", "café"])
def test_rejects_unusable_header_tokens(token: str) -> None:
    with pytest.raises(ValueError, match="authentication token"):
        gui._GuiServer("127.0.0.1", 0, token)
