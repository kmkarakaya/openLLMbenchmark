from __future__ import annotations

import os
import json
from urllib.parse import urlsplit
from dataclasses import dataclass
from typing import Any, Iterator

from ollama import Client
import httpx

from model_identity import (
    CLOUD_SOURCE,
    LOCAL_SOURCE,
    normalize_model_source,
    resolve_model_host,
)


@dataclass(frozen=True)
class ChatStreamEvent:
    content: str = ""
    done: bool = False
    generated_tokens: int | None = None
    prompt_tokens: int | None = None


def _chunk_value(chunk: Any, key: str) -> Any:
    if isinstance(chunk, dict):
        return chunk.get(key)
    return getattr(chunk, key, None)


def _chunk_content(chunk: Any) -> str:
    content = ""
    message = _chunk_value(chunk, "message")
    if isinstance(message, dict):
        content = str(message.get("content", "") or "")
    elif message is not None:
        content = str(getattr(message, "content", "") or "")
    if not content:
        content = str(_chunk_value(chunk, "response") or "")
    return content


def _optional_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float) and value.is_integer():
        return int(value)
    return None


def get_cloud_client(api_key: str | None = None) -> Client:
    resolved_api_key = str(api_key or "").strip() or os.getenv("OLLAMA_API_KEY", "").strip()
    if not resolved_api_key:
        raise RuntimeError("OLLAMA_API_KEY is not set. Enter Ollama API Key to use Ollama Cloud models.")
    host = resolve_model_host(CLOUD_SOURCE, cloud_host=os.getenv("OLLAMA_HOST", ""))
    return Client(host=host, headers={"Authorization": f"Bearer {resolved_api_key}"})


def get_local_client(host: str | None = None) -> Client:
    resolved_host = resolve_model_host(LOCAL_SOURCE, local_host=host)
    return Client(host=resolved_host)


def get_client_for_source(source: str, host: str | None = None, api_key: str | None = None) -> Client:
    normalized_source = normalize_model_source(source)
    if normalized_source == LOCAL_SOURCE:
        return get_local_client(host)
    return get_cloud_client(api_key=api_key)


def normalize_server_url(base_url: str) -> str:
    value = base_url.strip().rstrip("/")
    parsed = urlsplit(value)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("Enter an HTTP(S) base URL without credentials, query parameters or fragments.")
    return value


def list_openai_models(base_url: str, api_key: str) -> list[str]:
    base_url = normalize_server_url(base_url)
    try:
        response = httpx.get(f"{base_url}/models", headers={"Authorization": f"Bearer {api_key}"} if api_key else {}, timeout=20)
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
            raise ValueError("Expected an OpenAI-compatible model list.")
        return sorted({str(item["id"]) for item in payload["data"] if isinstance(item, dict) and item.get("id")})
    except httpx.HTTPStatusError as exc:
        raise RuntimeError(f"Model server returned HTTP {exc.response.status_code}. Check the URL and API key.") from exc
    except httpx.RequestError as exc:
        raise RuntimeError("Cannot reach the model server from the benchmark backend.") from exc


def _model_server_error(payload: Any, api_key: str) -> str:
    detail = payload.get("error", payload.get("detail", "")) if isinstance(payload, dict) else ""
    if isinstance(detail, dict):
        detail = detail.get("message", "")
    message = str(detail or "The model server reported an error.")
    if api_key:
        message = message.replace(api_key, "[redacted]")
    return message[:1000]


def stream_openai_events(base_url: str, api_key: str, model: str, prompt: str, system_prompt: str = "") -> Iterator[ChatStreamEvent]:
    messages = ([{"role": "system", "content": system_prompt.strip()}] if system_prompt.strip() else [])
    messages.append({"role": "user", "content": prompt.strip()})
    with httpx.stream("POST", f"{normalize_server_url(base_url)}/chat/completions", headers={"Authorization": f"Bearer {api_key}"} if api_key else {}, json={"model": model, "messages": messages, "stream": True, "stream_options": {"include_usage": True}}, timeout=300) as response:
        if response.is_error:
            response.read()
            try:
                detail = _model_server_error(response.json(), api_key)
            except ValueError:
                detail = "Check the server URL, credentials and model configuration."
            raise RuntimeError(f"Model server HTTP {response.status_code}: {detail}")
        for line in response.iter_lines():
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            if not data:
                continue
            chunk = json.loads(data)
            if chunk.get("error"):
                raise RuntimeError(_model_server_error(chunk, api_key))
            usage = chunk.get("usage") or {}
            if usage:
                yield ChatStreamEvent(generated_tokens=_optional_int(usage.get("completion_tokens")), prompt_tokens=_optional_int(usage.get("prompt_tokens")))
            choices = chunk.get("choices", [])
            if choices:
                content = choices[0].get("delta", {}).get("content", "")
                if content:
                    yield ChatStreamEvent(content=content)


def get_client(api_key: str | None = None) -> Client:
    # Backward-compatible alias for call sites that still use cloud-only path.
    return get_cloud_client(api_key=api_key)


def list_models(client: Client, *, source: str = CLOUD_SOURCE) -> list[str]:
    normalized_source = normalize_model_source(source)
    try:
        payload = client.list()
    except Exception:
        if normalized_source == LOCAL_SOURCE:
            return []
        raise

    models = []
    if isinstance(payload, dict):
        raw_models = payload.get("models", [])
    elif isinstance(payload, list):
        raw_models = payload
    else:
        raw_models = getattr(payload, "models", []) or []

    for item in raw_models:
        if isinstance(item, dict):
            name = item.get("model") or item.get("name")
        else:
            name = getattr(item, "model", None) or getattr(item, "name", None)
        if name:
            models.append(str(name))
    return sorted(set(models))


def stream_chat_events(
    client: Client,
    model: str,
    prompt: str,
    system_prompt: str = "",
) -> Iterator[ChatStreamEvent]:
    messages = []
    if system_prompt.strip():
        messages.append({"role": "system", "content": system_prompt.strip()})
    messages.append({"role": "user", "content": prompt.strip()})

    stream = client.chat(model=model, messages=messages, stream=True)
    for chunk in stream:
        content = _chunk_content(chunk)
        done = bool(_chunk_value(chunk, "done"))
        generated_tokens = _optional_int(_chunk_value(chunk, "eval_count"))
        prompt_tokens = _optional_int(_chunk_value(chunk, "prompt_eval_count"))
        if content or done or generated_tokens is not None or prompt_tokens is not None:
            yield ChatStreamEvent(
                content=content,
                done=done,
                generated_tokens=generated_tokens,
                prompt_tokens=prompt_tokens,
            )


def stream_chat(
    client: Client,
    model: str,
    prompt: str,
    system_prompt: str = "",
) -> Iterator[str]:
    for event in stream_chat_events(client=client, model=model, prompt=prompt, system_prompt=system_prompt):
        if event.content:
            yield event.content
