"""Ollama client and assistant against a local stand-in HTTP server (no real model involved)."""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

import config
from ai.assistant import Assistant, strip_reasoning
from ai.ollama_client import OllamaClient, OllamaUnavailableError, normalize_host


@pytest.fixture
def server():
    state = {"requests": [], "status": 200, "lines": [], "delay": 0, "stall": 0, "reject_think": False}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            self._send(200, [{"models": [{"name": "qwen3:8b"}]}])

        def do_POST(self):
            req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            state["requests"].append(req)
            if state["reject_think"] and "think" in req:
                return self._send(400, [{"error": "model does not support thinking"}])
            time.sleep(state["delay"])
            self._send(state["status"], state["lines"], state["stall"])

        def _send(self, status, lines, stall=0):
            try:
                self.send_response(status)
                self.end_headers()
                for line in lines:
                    self.wfile.write((json.dumps(line) + "\n").encode())
                    self.wfile.flush()
                time.sleep(stall)
            except OSError:
                pass

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    state["client"] = OllamaClient(host=f"http://127.0.0.1:{httpd.server_port}", model="qwen3:8b")
    yield state
    httpd.shutdown()
    httpd.server_close()


def _say(text):
    return {"message": {"content": text}, "done": False}


DONE = {"done": True, "done_reason": "stop", "message": {"content": ""}, "eval_duration": 2_000_000_000}
MESSAGES = [{"role": "user", "content": "hi"}]


def test_streamed_reply_and_request_settings(server):
    server["lines"] = [_say("Hel"), _say("lo"), DONE]
    seen = []
    assert server["client"].is_available() and server["client"].has_model()
    assert server["client"].chat(MESSAGES, on_token=seen.append) == "Hello" and seen == ["Hel", "Hello"]
    req = server["requests"][0]
    assert req["model"] == "qwen3:8b" and req["stream"] is True and req["think"] is False
    assert req["options"]["num_ctx"] == config.OLLAMA_NUM_CTX == 8192
    assert server["client"].last_stats["eval_s"] == 2.0


def test_retries_without_think_if_rejected(server):
    server.update(reject_think=True, lines=[_say("ok"), DONE])
    assert server["client"].chat(MESSAGES) == "ok" and "think" not in server["requests"][1]


@pytest.mark.parametrize("update,expect", [
    ({"status": 404, "lines": [{"error": "model 'qwen3:8b' not found"}]}, "HTTP 404"),
    ({"lines": [{"error": "out of memory"}]}, "out of memory"),
    ({"lines": []}, "closed the connection"),
    ({"delay": 3}, "did not answer within"),
    ({"stall": 3}, "did not answer within"),
])
def test_failures_raise_a_clear_error(server, monkeypatch, update, expect):
    monkeypatch.setattr(config, "OLLAMA_TIMEOUT_S", 1)
    server.update(update)
    started = time.monotonic()
    with pytest.raises(OllamaUnavailableError, match=expect):
        server["client"].chat(MESSAGES)
    assert time.monotonic() - started < 2.5


def test_nothing_listening():
    with pytest.raises(OllamaUnavailableError, match="Could not reach"):
        OllamaClient(host="http://127.0.0.1:1").chat(MESSAGES)


def test_partial_reply_is_kept_when_the_stream_stalls(server, monkeypatch):
    monkeypatch.setattr(config, "OLLAMA_TIMEOUT_S", 1)
    server.update(lines=[_say("Partial")], stall=3)
    assert server["client"].chat(MESSAGES) == "Partial" and server["client"].last_stats["incomplete"]


def test_reasoning_only_reply_is_explained_not_blank(server):
    server["lines"] = [{"message": {"content": "", "thinking": "hmm"}}, dict(DONE, done_reason="length")]
    assistant = Assistant({"investigation_id": 1, "root_address": "R", "addresses": ["R"], "clusters": [],
                           "patterns": {}, "risk_scores": {}, "entity_map": {}}, server["client"])
    assert "no final answer" in assistant.ask("Summarize") and assistant.history == []
    assert strip_reasoning("<think>cut off mid-thought") == ""


def test_prompt_is_trimmed_to_budget_and_keeps_instructions(monkeypatch):
    monkeypatch.setattr(config, "OLLAMA_PROMPT_CHAR_BUDGET", 2000)
    assistant = Assistant({"investigation_id": 1, "root_address": "R", "addresses": ["R"], "clusters": [],
                           "patterns": {}, "risk_scores": {}, "entity_map": {}}, ollama_client=object())
    assistant.history = [{"role": r, "content": "x" * 700} for r in ("user", "assistant") * 3]
    docs = [{"id": str(i), "text": f"fact {i}"} for i in range(5)]
    messages, _ = assistant._build_messages("q", docs)
    assert sum(len(m["content"]) for m in messages) <= 2000
    assert messages[0]["role"] == "system" and "fact 0" in messages[-1]["content"] and len(messages) > 2


def test_host_forms():
    assert normalize_host("0.0.0.0") == "http://127.0.0.1:11434"
    assert normalize_host("127.0.0.1:5000") == "http://127.0.0.1:5000"
    assert normalize_host("http://localhost:11434/") == "http://localhost:11434"
