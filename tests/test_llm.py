from __future__ import annotations

import json
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

from dirtywork.llm import LLMError, LLMTimeout, LMStudioClient, http_json
from dirtywork.providers.openai_compat import OpenAICompatClient


class _FakeLMStudio(BaseHTTPRequestHandler):
    last_payload: dict = {}
    get_body: object = {"data": [{"id": "m1"}, {"id": "m2"}]}

    def do_GET(self):
        body = json.dumps(_FakeLMStudio.get_body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        length = int(self.headers["Content-Length"])
        _FakeLMStudio.last_payload = json.loads(self.rfile.read(length))
        body = json.dumps({
            "choices": [{"message": {"role": "assistant", "content": "hi"}}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1},
        }).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):  # silence test output
        pass


@pytest.fixture()
def server():
    _FakeLMStudio.get_body = {"data": [{"id": "m1"}, {"id": "m2"}]}
    srv = HTTPServer(("127.0.0.1", 0), _FakeLMStudio)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}/v1"
    srv.shutdown()
    _FakeLMStudio.get_body = {"data": [{"id": "m1"}, {"id": "m2"}]}


class _SlowLMStudio(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers["Content-Length"])
        self.rfile.read(length)
        time.sleep(2)
        body = json.dumps({
            "choices": [{"message": {"role": "assistant", "content": "hi"}}],
            "usage": {"prompt_tokens": 1, "completion_tokens": 1},
        }).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):  # silence test output
        pass


@pytest.fixture()
def slow_server():
    srv = HTTPServer(("127.0.0.1", 0), _SlowLMStudio)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}/v1"
    srv.shutdown()


def test_list_models(server: str):
    client = LMStudioClient(base_url=server)
    assert client.list_models() == ["m1", "m2"]


@pytest.mark.parametrize("bad_body", [
    [],
    {"data": {}},
    {"data": [{}]},
])
def test_list_models_unexpected_shape_raises_llmerror(server: str, bad_body):
    _FakeLMStudio.get_body = bad_body
    client = LMStudioClient(base_url=server)
    with pytest.raises(LLMError):
        client.list_models()


def test_chat_payload_and_response(server: str):
    client = LMStudioClient(base_url=server)
    resp = client.chat("m1", [{"role": "user", "content": "x"}], tools=[])
    assert resp.text == "hi"
    payload = _FakeLMStudio.last_payload
    assert payload["model"] == "m1"
    assert payload["max_tokens"] == 4096
    assert "temperature" not in payload  # omitted when None


def test_chat_temperature_included(server: str):
    client = LMStudioClient(base_url=server)
    client.chat("m1", [], tools=[], temperature=0.2)
    assert _FakeLMStudio.last_payload["temperature"] == 0.2


def test_chat_timeout_kwarg_passthrough(server: str):
    client = LMStudioClient(base_url=server)
    resp = client.chat("m1", [{"role": "user", "content": "x"}], tools=[], timeout=5)
    assert resp.text == "hi"


def test_connection_error_raises_llmerror():
    client = LMStudioClient(base_url="http://127.0.0.1:1/v1", timeout=2)
    with pytest.raises(LLMError):
        client.list_models()


def test_empty_base_url_raises_llmerror():
    # urllib.request.Request('') raises ValueError ("unknown url type") outside
    # any try in the pre-fix code, escaping the LLMError-only contract.
    client = LMStudioClient(base_url="")
    with pytest.raises(LLMError):
        client.list_models()


def test_unparseable_base_url_raises_llmerror():
    client = LMStudioClient(base_url="not-a-url")
    with pytest.raises(LLMError):
        client.list_models()


def test_chat_tools_omitted_when_empty(server: str):
    client = LMStudioClient(base_url=server)
    client.chat("m1", [], tools=[])
    assert "tools" not in _FakeLMStudio.last_payload


def test_chat_timeout_raises_llmtimeout(slow_server: str):
    client = LMStudioClient(base_url=slow_server, timeout=0.5)
    with pytest.raises(LLMTimeout) as exc_info:
        client.chat("m1", [{"role": "user", "content": "x"}], tools=[])
    assert isinstance(exc_info.value, LLMError)


def test_chat_tools_included_when_nonempty(server: str):
    client = LMStudioClient(base_url=server)
    tools = [{"type": "function", "function": {"name": "t", "parameters": {"type": "object", "properties": {}}}}]
    client.chat("m1", [], tools=tools)
    assert _FakeLMStudio.last_payload["tools"] == tools


class _DripLMStudio(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers["Content-Length"])
        self.rfile.read(length)
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        # Valid body delivered one byte at a time — each write lands within the
        # per-socket timeout, so only a whole-transfer deadline can stop it.
        body = json.dumps({"choices": [{"message": {"content": "hi"}}]}).encode()
        try:
            for b in body:
                self.wfile.write(bytes([b]))
                self.wfile.flush()
                time.sleep(0.05)
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass

    def log_message(self, *a):
        pass


@pytest.fixture()
def drip_server():
    srv = HTTPServer(("127.0.0.1", 0), _DripLMStudio)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}/v1"
    srv.shutdown()


def test_drip_feed_response_hits_wallclock_deadline(drip_server: str):
    client = LMStudioClient(base_url=drip_server, timeout=0.5)
    start = time.monotonic()
    with pytest.raises(LLMTimeout):
        client.chat("m1", [{"role": "user", "content": "x"}], tools=[])
    assert time.monotonic() - start < 2.0  # hard deadline ~0.5s, not the full ~2s drip (CI regression was 4.47s)


def test_oversized_response_raises_llmerror(server: str, monkeypatch):
    import dirtywork.llm as llm_mod
    monkeypatch.setattr(llm_mod, "MAX_RESPONSE_BYTES", 10)
    client = LMStudioClient(base_url=server)
    with pytest.raises(LLMError):
        client.chat("m1", [{"role": "user", "content": "x"}], tools=[])


class _RealLMStudio(BaseHTTPRequestHandler):
    """Handler with an explicit Content-Length, so http.client can fully
    buffer the (short) response body before our code touches the socket.
    Regression test for CI (ubuntu-latest / Python 3.13): once the body is
    fully buffered, http.client may already have closed the underlying
    socket, so tightening its timeout with settimeout() raises
    OSError(EBADF)."""

    def do_GET(self):
        body = json.dumps({"data": [{"id": "m"}]}).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        length = int(self.headers["Content-Length"])
        self.rfile.read(length)
        body = json.dumps({
            "choices": [{"message": {"role": "assistant", "content": "hi"}}],
        }).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):  # silence test output
        pass


@pytest.fixture()
def real_server():
    srv = HTTPServer(("127.0.0.1", 0), _RealLMStudio)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{srv.server_address[1]}/v1"
    srv.shutdown()


def test_real_http_server_list_models_and_chat(real_server: str):
    # This is the exact CI failure mode: [Errno 9] Bad file descriptor from
    # settimeout() on a socket http.client already closed. The Content-Length
    # header above is what lets http.client fully buffer the body up front
    # (triggering the early close on Linux/3.13); the assertions here are
    # portable and are expected to pass on macOS too.
    client = LMStudioClient(base_url=real_server)
    assert client.list_models() == ["m"]
    resp = client.chat("m", [{"role": "user", "content": "x"}], tools=[])
    assert resp.text == "hi"


def test_http_error_body_read_is_bounded(monkeypatch):
    import urllib.error
    import urllib.request

    calls = []

    class BoundedFP:
        def read(self, n=-1):
            calls.append(n)
            return b"x" * 10

        def close(self):
            pass

    def fake_open(self, req, data=None, timeout=None):
        raise urllib.error.HTTPError(req.full_url, 500, "boom", {}, BoundedFP())

    monkeypatch.setattr(urllib.request.OpenerDirector, "open", fake_open)
    client = LMStudioClient(base_url="http://127.0.0.1:9/v1")
    with pytest.raises(LLMError):
        client.list_models()
    assert calls == [500]


def test_http_json_get(server: str):
    body = http_json(f"{server}/models", None, {"Content-Type": "application/json"},
                     5, method="GET")
    assert body == {"data": [{"id": "m1"}, {"id": "m2"}]}


def test_http_json_post_roundtrip(server: str):
    body = http_json(f"{server}/chat/completions", {"a": 1},
                     {"Content-Type": "application/json"}, 5)
    assert body["choices"][0]["message"]["content"] == "hi"
    assert _FakeLMStudio.last_payload == {"a": 1}


def test_http_json_custom_headers_are_sent(server: str, monkeypatch):
    seen = {}
    import urllib.request
    real = urllib.request.OpenerDirector.open

    def spy(self, req, data=None, timeout=None):
        seen.update(req.headers)
        return real(self, req, data, timeout)

    monkeypatch.setattr(urllib.request.OpenerDirector, "open", spy)
    http_json(f"{server}/x", {"a": 1}, {"Content-Type": "application/json",
                                        "X-Api-Key": "secret"}, 5)
    assert seen.get("X-api-key") == "secret"


def test_http_json_connection_error_raises_llmerror():
    with pytest.raises(LLMError):
        http_json("http://127.0.0.1:1/x", {}, {"Content-Type": "application/json"}, 2)


def test_http_json_unparseable_url_raises_llmerror():
    with pytest.raises(LLMError):
        http_json("not-a-url", {}, {"Content-Type": "application/json"}, 2)


def test_lmstudio_client_alias_resolves_to_openai_compat_client():
    assert LMStudioClient is OpenAICompatClient


def test_importing_openai_compat_first_does_not_break_the_alias():
    # Regression: an eager `from .providers.openai_compat import ...` at the
    # bottom of llm.py made this ImportError when openai_compat was imported
    # before llm. PEP 562 __getattr__ keeps it lazy.
    import subprocess
    import sys
    rc = subprocess.run(
        [sys.executable, "-c",
         "import dirtywork.providers.openai_compat as oc;"
         " import dirtywork.llm as llm;"
         " assert llm.LMStudioClient is oc.OpenAICompatClient"],
        capture_output=True)
    assert rc.returncode == 0, rc.stderr.decode()
