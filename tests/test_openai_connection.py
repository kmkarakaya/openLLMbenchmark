import json
from contextlib import contextmanager

import httpx
from fastapi.testclient import TestClient

import api
import api_service
import engine
from runner import LiveRunner


def test_models_uses_request_connection_and_reports_bad_key(monkeypatch):
    captured = {}

    def get(url, **kwargs):
        captured.update(url=url, **kwargs)
        return httpx.Response(200, json={"data": [{"id": "demo"}]}, request=httpx.Request("GET", url))

    monkeypatch.setattr(engine.httpx, "get", get)
    client = TestClient(api.app)
    response = client.get("/models", params={"provider": "openai", "base_url": "http://server:8001/v1/"}, headers={"X-Ollama-API-Key": "test-secret"})
    assert response.json() == {"models": ["demo:openai"]}
    assert captured["url"] == "http://server:8001/v1/models"
    assert captured["headers"] == {"Authorization": "Bearer test-secret"}

    monkeypatch.setattr(engine.httpx, "get", lambda url, **kw: httpx.Response(401, request=httpx.Request("GET", url)))
    response = client.get("/models", params={"provider": "openai", "base_url": "http://server/v1"})
    assert response.status_code == 503
    assert "401" in response.json()["detail"]


def test_rejects_invalid_url_and_mismatched_model_source():
    client = TestClient(api.app)
    assert client.get("/models", params={"provider": "openai", "base_url": "file:///tmp"}).status_code == 422
    response = client.post("/runs", json={"provider": "openai", "base_url": "http://server/v1", "dataset_key": "default_tr", "question_id": "q001", "models": ["demo:local"]})
    assert response.status_code == 422


def test_openai_run_persists_host_usage_and_exports_without_key(monkeypatch, tmp_path):
    captured = {}

    @contextmanager
    def stream(method, url, **kwargs):
        captured.update(method=method, url=url, **kwargs)
        chunks = [
            {"choices": [{"delta": {"content": "4"}}]},
            {"choices": [], "usage": {"completion_tokens": 2, "prompt_tokens": 6}},
        ]
        body = "\n\n".join("data: " + json.dumps(chunk) for chunk in chunks) + "\n\ndata: [DONE]\n"
        yield httpx.Response(200, text=body, request=httpx.Request(method, url))

    monkeypatch.setattr(engine.httpx, "stream", stream)
    dataset = {"key": "uploaded_demo", "signature": "test-sig", "questions": [{"id": "q1", "prompt": "2+2?", "expected_answer": "4"}]}
    monkeypatch.setattr(api_service, "_dataset_option_map", lambda: {"uploaded_demo": dataset})
    monkeypatch.setattr(api_service, "ROOT", tmp_path)
    monkeypatch.setattr(api_service, "DATA_DIR", tmp_path)
    monkeypatch.setattr(api_service, "LOCK_PATH", tmp_path / "global.lock")
    live = LiveRunner()
    monkeypatch.setattr(api_service, "get_runner", lambda session_id: live)
    response = TestClient(api.app).post("/runs", json={"session_id": "openai-test", "dataset_key": "uploaded_demo", "question_id": "q1", "models": ["demo:openai"], "provider": "openai", "base_url": "http://server/v1/", "provider_api_key": "test-secret"})
    assert response.status_code == 201
    for thread in live.state.threads:
        thread.join(timeout=2)
    status = api_service.get_run_status(run_id=response.json()["run_id"], session_id="openai-test")
    assert status["completed"]
    assert not status["error"]
    result = api_service.get_results("uploaded_demo")
    row = result["results"][0]
    assert row["model"] == "demo:openai"
    assert row["model_source"] == "openai"
    assert row["model_host"] == "http://server/v1"
    assert row["generated_tokens"] == 2
    assert row["prompt_tokens"] == 6
    assert row["generated_tokens_estimated"] is False
    assert result["metrics"][0]["model"] == "demo:openai"
    exported = api_service.export_results("uploaded_demo", "json")[0]
    assert b"test-secret" not in exported
    assert "test-secret" not in json.dumps(live.snapshot())
    assert captured["headers"]["Authorization"] == "Bearer test-secret"
    assert captured["url"] == "http://server/v1/chat/completions"
