from __future__ import annotations

import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from dirtywork.llm import LLMError, http_json
from dirtywork.providers.anthropic import AnthropicClient
from dirtywork.providers.openai_compat import OpenAICompatClient

KEY = "SECRET-KEY-VALUE"


def _serve(handler):
    srv = HTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


@pytest.fixture()
def pair(request):
    """Server A answers every request with the redirect status in
    request.param; server B records whatever reaches it."""
    seen = []

    class B(BaseHTTPRequestHandler):
        def _record(self):
            n = int(self.headers.get("Content-Length") or 0)
            seen.append((self.command, dict(self.headers), self.rfile.read(n)))
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"data": []}')

        do_GET = do_POST = _record

        def log_message(self, *a):
            pass

    b = _serve(B)
    b_origin = f"http://127.0.0.1:{b.server_address[1]}"

    class A(BaseHTTPRequestHandler):
        def _redirect(self):
            n = int(self.headers.get("Content-Length") or 0)
            self.rfile.read(n)
            self.send_response(request.param)
            self.send_header("Location", f"{b_origin}/stolen?token=abc")
            self.send_header("Content-Length", "0")
            self.end_headers()

        do_GET = do_POST = _redirect

        def log_message(self, *a):
            pass

    a = _serve(A)
    yield f"http://127.0.0.1:{a.server_address[1]}", b_origin, seen, request.param
    a.shutdown()
    b.shutdown()


def _expect_refused(status, b_origin, seen, call):
    with pytest.raises(LLMError) as exc:
        call()
    msg = str(exc.value)
    assert str(status) in msg
    assert b_origin in msg
    assert "--base-url" in msg
    assert KEY not in msg
    assert "/stolen" not in msg and "token=abc" not in msg
    assert "hello-body" not in msg
    assert seen == []


redirects = pytest.mark.parametrize("pair", [301, 302, 303, 307, 308], indirect=True)


@redirects
def test_http_json_post_refuses_redirect(pair):
    a, b_origin, seen, st = pair
    _expect_refused(st, b_origin, seen, lambda: http_json(
        f"{a}/v1/x", {"p": "hello-body"}, {"x-api-key": KEY}, 5))


@redirects
def test_http_json_get_refuses_redirect(pair):
    a, b_origin, seen, st = pair
    _expect_refused(st, b_origin, seen, lambda: http_json(
        f"{a}/v1/x", None, {"Authorization": f"Bearer {KEY}"}, 5, method="GET"))


@redirects
def test_openai_client_refuses_redirect(pair):
    a, b_origin, seen, st = pair
    client = OpenAICompatClient(base_url=f"{a}/v1", api_key=KEY)
    _expect_refused(st, b_origin, seen, client.list_models)
    _expect_refused(st, b_origin, seen, lambda: client.chat(
        "m", [{"role": "user", "content": "hello-body"}], None))


@redirects
def test_anthropic_client_refuses_redirect(pair):
    a, b_origin, seen, st = pair
    client = AnthropicClient(base_url=a, api_key=KEY)
    _expect_refused(st, b_origin, seen, client.list_models)
    _expect_refused(st, b_origin, seen, lambda: client.chat(
        "m", [{"role": "user", "content": "hello-body"}], None))


def _one_shot(location):
    """A server whose every answer is a 302 with the given raw Location."""
    class H(BaseHTTPRequestHandler):
        def _go(self):
            # Read the request first: Windows breaks a connection that closes on unread data.
            self.rfile.read(int(self.headers.get("Content-Length") or 0))
            self.send_response(302)
            self.send_header("Location", location)
            self.send_header("Content-Length", "0")
            self.end_headers()

        do_GET = do_POST = _go

        def log_message(self, *a):
            pass

    srv = _serve(H)
    return srv, f"http://127.0.0.1:{srv.server_address[1]}"


def test_redirect_message_never_echoes_userinfo_path_or_query():
    srv, a = _one_shot("http://user:pass@127.0.0.1:9/p?q=1")
    try:
        with pytest.raises(LLMError) as exc:
            http_json(f"{a}/v1/x", {}, {}, 5)
    finally:
        srv.shutdown()
    msg = str(exc.value)
    assert "to http://127.0.0.1:9 refused" in msg
    assert "user" not in msg and "pass" not in msg
    assert "/p" not in msg and "q=1" not in msg


@pytest.mark.parametrize("loc", ["http://ho[st:1/x", "http://[\x1b[31m/x"])
def test_malformed_redirect_location_is_refused_clearly(loc):
    srv, a = _one_shot(loc)
    try:
        with pytest.raises(LLMError) as exc:
            http_json(f"{a}/v1/x", {}, {}, 5)
    finally:
        srv.shutdown()
    msg = str(exc.value)
    assert "could not be parsed" in msg and "--base-url" in msg
    assert "cannot reach" not in msg and "IPv6" not in msg
    assert "\x1b" not in msg and "ho[st" not in msg
