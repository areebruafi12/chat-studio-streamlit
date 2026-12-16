"""Minimal streaming clients for Ollama and the OpenAI Responses API."""
from collections.abc import Iterable
import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class ModelError(RuntimeError):
    pass


def read_stream(provider: str, model: str, messages: list[dict], key: str = "") -> Iterable[str]:
    if provider in {"Ollama", "Ollama Cloud"}:
        cloud = provider == "Ollama Cloud"
        if cloud and not key:
            raise ModelError("An Ollama Cloud API key is required.")
        url = "https://ollama.com/api/chat" if cloud else "http://127.0.0.1:11434/api/chat"
        payload = {"model": model, "messages": messages, "stream": True,
                   "options": {"num_ctx": 4096, "num_predict": 1024}}
        headers = {"Content-Type": "application/json"}
        if cloud:
            headers["Authorization"] = f"Bearer {key}"
            payload["options"].pop("num_ctx")
        parser = ollama_chunks
    elif provider == "OpenAI":
        if not key:
            raise ModelError("An OpenAI API key is required for this model.")
        url = "https://api.openai.com/v1/responses"
        payload = {"model": model, "input": messages, "stream": True, "store": False,
                   "max_output_tokens": 1024}
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {key}"}
        parser = openai_chunks
    else:
        raise ModelError("Unknown model provider.")

    request = Request(url, json.dumps(payload).encode("utf-8"), headers, method="POST")
    try:
        with urlopen(request, timeout=120) as response:
            yield from parser(response)
    except HTTPError as exc:
        if exc.code == 401:
            advice = "Check the API key."
        elif exc.code == 429:
            advice = "Check rate limits, API credits or billing."
        elif exc.code == 404 and provider == "Ollama":
            advice = f"Run 'ollama pull {model}' locally and try again."
        elif exc.code == 404:
            advice = "Check the model name and your API access."
        else:
            advice = "Check the model name and try again."
        raise ModelError(f"{provider} returned HTTP {exc.code}. {advice}") from None
    except (URLError, TimeoutError, ConnectionError, OSError):
        advice = "Start the Ollama desktop app first." if provider == "Ollama" else "Check the network and try again."
        raise ModelError(f"Couldn't complete the request to {provider}. {advice}") from None
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ModelError(f"{provider} returned an unreadable streaming response.") from None


def ollama_chunks(lines: Iterable[bytes]) -> Iterable[str]:
    for raw in lines:
        if not raw.strip():
            continue
        event = json.loads(raw)
        if event.get("error"):
            raise ModelError("Ollama could not complete the model request. Check the Ollama app or try a smaller model.")
        content = event.get("message", {}).get("content", "")
        if content:
            yield content
        if event.get("done"):
            return
    raise ModelError("Ollama stopped responding before completing the reply.")


def openai_chunks(lines: Iterable[bytes]) -> Iterable[str]:
    data = []
    for raw in lines:
        line = raw.decode("utf-8").rstrip("\r\n")
        if line.startswith("data:"):
            data.append(line[5:].lstrip(" "))
        if line or not data:
            continue
        body = "\n".join(data)
        data.clear()
        if body == "[DONE]":
            return
        event = json.loads(body)
        kind = event.get("type", "")
        if kind in {"response.output_text.delta", "response.refusal.delta"} and event.get("delta"):
            yield event["delta"]
        elif kind == "response.completed":
            return
        elif kind in {"error", "response.failed", "response.incomplete"}:
            raise ModelError("OpenAI could not complete the reply. Try a shorter request or check API access.")
    raise ModelError("The OpenAI stream disconnected before completion.")
