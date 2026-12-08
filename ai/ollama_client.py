"""
BitTrace v2 - ai/ollama_client.py

Thin wrapper around a locally-running Ollama server. This keeps BitTrace's
AI assistant fully local/offline - no API keys, no data leaving the
investigator's machine, which matters for forensics work.

Requires Ollama installed and running locally (https://ollama.com) with a
model pulled, e.g.:
    ollama pull llama3.1

Fails gracefully (raises a clear, catchable OllamaUnavailableError) if the
server isn't reachable, so the rest of the app can degrade nicely rather
than crashing.
"""

import json
import logging
import time
from pathlib import Path
from typing import Callable, List, Optional
from urllib.parse import urlsplit
import sys

import requests

sys.path.append(str(Path(__file__).resolve().parent.parent))
import config

# Diagnostics go to the console that runs Streamlit. Timings, sizes and status codes only -
# never prompts, replies or investigation data.
log = logging.getLogger("bittrace.ai")
if not log.handlers and sys.stderr is not None:      # stderr is None under pythonw.exe
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(asctime)s [ai] %(message)s"))
    log.addHandler(_handler)
    log.setLevel(logging.INFO)
    log.propagate = False

CONNECT_TIMEOUT_S = 5


class OllamaUnavailableError(RuntimeError):
    pass


def normalize_host(host: str) -> str:
    """Accept the forms OLLAMA_HOST takes for the Ollama server itself, e.g. '0.0.0.0' or '127.0.0.1:11434'."""
    host = (host or "").strip().rstrip("/") or "http://localhost:11434"
    if "://" not in host:
        host = f"http://{host}"
        if urlsplit(host).port is None:
            host += ":11434"
    return host.replace("//0.0.0.0", "//127.0.0.1")


class OllamaClient:
    def __init__(self, host: str = config.OLLAMA_HOST, model: str = config.OLLAMA_MODEL):
        self.host = normalize_host(host)
        self.model = model
        self.last_stats: dict = {}
        self._session = requests.Session()
        if urlsplit(self.host).hostname in ("localhost", "127.0.0.1", "::1"):
            self._session.trust_env = False      # never send a local prompt through a system/corporate proxy

    def is_available(self) -> bool:
        try:
            resp = self._session.get(f"{self.host}/api/tags", timeout=3)
            return resp.status_code == 200
        except requests.RequestException:
            return False

    def list_models(self) -> List[str]:
        try:
            resp = self._session.get(f"{self.host}/api/tags", timeout=5)
            resp.raise_for_status()
            return [m["name"] for m in resp.json().get("models", [])]
        except (requests.RequestException, ValueError) as e:
            raise OllamaUnavailableError(f"Could not reach Ollama at {self.host}: {e}") from e

    def has_model(self, model: Optional[str] = None) -> bool:
        """True if the model is installed (a bare name like `llama3.2` matches `llama3.2:latest`)."""
        want = (model or self.model).lower()
        for name in self.list_models():
            n = name.lower()
            if n == want or n == f"{want}:latest" or (":" not in want and n.split(":")[0] == want):
                return True
        return False

    def chat(self, messages: List[dict], model: Optional[str] = None, temperature: float = 0.2,
             on_token: Optional[Callable[[str], None]] = None) -> str:
        """
        messages: [{"role": "system"|"user"|"assistant", "content": "..."}]
        Returns the assistant's reply text. The reply is streamed; on_token(text_so_far)
        is called as it arrives. self.last_stats describes what happened.

        Waiting is bounded: OLLAMA_TIMEOUT_S limits the silence between two pieces of the
        reply and the total time spent receiving it.
        """
        model = model or self.model
        payload = {
            "model": model,
            "messages": messages,
            "stream": True,
            "think": config.OLLAMA_THINK,
            "options": {"temperature": temperature, "num_ctx": config.OLLAMA_NUM_CTX,
                        "num_predict": config.OLLAMA_NUM_PREDICT},
        }
        self.last_stats = stats = {"model": model, "prompt_chars": sum(len(m["content"]) for m in messages)}
        started = time.monotonic()
        parts: List[str] = []
        log.info("request start: model=%s messages=%d prompt_chars=%d think=%s",
                 model, len(messages), stats["prompt_chars"], config.OLLAMA_THINK)
        try:
            resp = self._post(payload)
            if resp.status_code == 400 and "think" in resp.text.lower():
                resp.close()                     # this Ollama/model does not accept the option
                payload.pop("think")
                resp = self._post(payload)
            with resp:                           # closing the connection also stops generation in Ollama
                log.info("HTTP %s after %.1fs", resp.status_code, time.monotonic() - started)
                if resp.status_code != 200:
                    raise OllamaUnavailableError(
                        f"Ollama returned HTTP {resp.status_code} for model {model}: {_error_text(resp)}")
                done = False
                for line in resp.iter_lines(chunk_size=1):
                    if not line:
                        continue
                    data = json.loads(line)
                    if data.get("error"):
                        raise OllamaUnavailableError(f"Ollama reported a model error: {str(data['error'])[:300]}")
                    message = data.get("message") or {}
                    if "first_output_s" not in stats and (message.get("content") or message.get("thinking")):
                        stats["first_output_s"] = time.monotonic() - started
                        log.info("first output after %.1fs", stats["first_output_s"])
                    if message.get("thinking"):
                        stats["thinking_chars"] = stats.get("thinking_chars", 0) + len(message["thinking"])
                    if message.get("content"):
                        parts.append(message["content"])
                        if on_token:
                            on_token("".join(parts))
                    if data.get("done"):
                        done = True
                        stats["done_reason"] = data.get("done_reason")
                        for key in ("load_duration", "prompt_eval_duration", "eval_duration"):
                            if data.get(key) is not None:
                                stats[key.replace("_duration", "_s")] = data[key] / 1e9
                        stats["prompt_tokens"], stats["reply_tokens"] = data.get("prompt_eval_count"), data.get("eval_count")
                        break
                    if time.monotonic() - started > config.OLLAMA_TIMEOUT_S:
                        stats["timed_out"] = True
                        break
                if not done and not "".join(parts).strip():
                    if stats.get("timed_out"):
                        raise OllamaUnavailableError(_timeout_text(model))
                    raise OllamaUnavailableError("Ollama closed the connection before sending an answer. "
                                                 "Check the Ollama log (it may have run out of memory).")
                stats["incomplete"] = not done
        except requests.RequestException as e:
            partial = "".join(parts)
            if "timed out" in str(e).lower() and not isinstance(e, requests.ConnectTimeout):
                stats["timed_out"] = True
                message = _timeout_text(model)
            else:
                message = (f"Could not reach Ollama at {self.host} (model={model}). Is Ollama running? "
                           f"Error: {type(e).__name__}")
            if not partial.strip():
                log.warning("request failed after %.1fs: %s", time.monotonic() - started, type(e).__name__)
                raise OllamaUnavailableError(message) from e
            stats["incomplete"] = True
        except ValueError as e:                  # a line that is not JSON
            log.warning("unreadable response after %.1fs", time.monotonic() - started)
            raise OllamaUnavailableError(f"Ollama at {self.host} sent a response BitTrace could not read.") from e
        except OllamaUnavailableError:
            log.warning("request failed after %.1fs", time.monotonic() - started)
            raise
        finally:
            stats["total_s"] = time.monotonic() - started

        answer = "".join(parts)
        log.info("request done: total=%.1fs load=%s prompt=%s generate=%s prompt_tokens=%s reply_tokens=%s "
                 "done_reason=%s incomplete=%s empty=%s", stats["total_s"], _secs(stats.get("load_s")),
                 _secs(stats.get("prompt_eval_s")), _secs(stats.get("eval_s")), stats.get("prompt_tokens"),
                 stats.get("reply_tokens"), stats.get("done_reason"), stats["incomplete"], not answer.strip())
        return answer

    def _post(self, payload: dict) -> requests.Response:
        return self._session.post(f"{self.host}/api/chat", json=payload, stream=True,
                                  timeout=(CONNECT_TIMEOUT_S, config.OLLAMA_TIMEOUT_S))


def _error_text(resp) -> str:
    try:
        return str(resp.json().get("error") or resp.text)[:300]
    except (ValueError, AttributeError):
        return resp.text[:300]


def _timeout_text(model: str) -> str:
    return (f"{model} did not answer within {config.OLLAMA_TIMEOUT_S} seconds. Wait for Ollama to finish loading "
            f"and try again, or raise the OLLAMA_TIMEOUT_S environment variable.")


def _secs(value) -> str:
    return "n/a" if value is None else f"{value:.1f}s"


if __name__ == "__main__":
    client = OllamaClient()
    if client.is_available():
        print(f"Ollama reachable at {client.host}. Models: {client.list_models()}")
        reply = client.chat([{"role": "user", "content": "Reply with exactly: OK"}])
        print("Test reply:", reply)
    else:
        print(f"Ollama not reachable at {client.host} in this environment (expected in a sandbox "
              f"with no local Ollama server) - this is the intended graceful-degradation path. "
              f"On your machine, run `ollama serve` and `ollama pull {config.OLLAMA_MODEL}` first.")
