"""The network layer. No real requests - requests.post is replaced."""

import pytest

from jobhelper import model_client
from jobhelper.model_client import ApiError, make_client


class FakeResponse:
    def __init__(self, status_code=200, text="", content=None, headers=None):
        self.status_code = status_code
        self.text = text
        self._content = content
        self.headers = headers or {}

    def json(self):
        if self._content is None:
            raise ValueError("not json")
        return self._content


def answer(text="hello"):
    return FakeResponse(content={"choices": [{"message": {"content": text}}]})


TEMPERATURE_REFUSED = FakeResponse(
    status_code=400,
    text='{"error":{"message":"`temperature` is deprecated for this model."}}',
)


def test_a_normal_answer_comes_back(monkeypatch):
    monkeypatch.setattr(model_client.requests, "post", lambda *a, **k: answer("hi"))
    assert make_client(api_key="k")("prompt") == "hi"


def test_temperature_is_sent_by_default(monkeypatch):
    sent = {}

    def fake_post(url, headers=None, json=None, timeout=None):
        sent.update(json)
        return answer()

    monkeypatch.setattr(model_client.requests, "post", fake_post)
    make_client(api_key="k")("prompt")
    assert sent["temperature"] == 0


def test_a_model_that_refuses_temperature_is_asked_again_without_it(monkeypatch):
    bodies = []

    def fake_post(url, headers=None, json=None, timeout=None):
        bodies.append(dict(json))
        return TEMPERATURE_REFUSED if len(bodies) == 1 else answer("ok")

    monkeypatch.setattr(model_client.requests, "post", fake_post)
    assert make_client(api_key="k")("prompt") == "ok"
    assert "temperature" in bodies[0]
    assert "temperature" not in bodies[1]


def test_the_lesson_is_remembered_for_later_calls(monkeypatch):
    bodies = []

    def fake_post(url, headers=None, json=None, timeout=None):
        bodies.append(dict(json))
        return TEMPERATURE_REFUSED if len(bodies) == 1 else answer("ok")

    monkeypatch.setattr(model_client.requests, "post", fake_post)
    client = make_client(api_key="k")
    client("first")
    client("second")
    # three calls in total, and the last one did not try temperature again
    assert "temperature" not in bodies[-1]


def test_a_rate_limit_waits_for_what_the_provider_asks(monkeypatch):
    waited = []
    monkeypatch.setattr(model_client.time, "sleep", lambda s: waited.append(s))
    calls = []

    def fake_post(*a, **k):
        calls.append(1)
        if len(calls) == 1:
            return FakeResponse(status_code=429, headers={"retry-after": "7"})
        return answer("ok")

    monkeypatch.setattr(model_client.requests, "post", fake_post)
    assert make_client(api_key="k")("prompt") == "ok"
    assert waited == [7.0]


def test_a_rate_limit_with_no_header_waits_a_minute(monkeypatch):
    waited = []
    monkeypatch.setattr(model_client.time, "sleep", lambda s: waited.append(s))
    calls = []

    def fake_post(*a, **k):
        calls.append(1)
        return FakeResponse(status_code=429) if len(calls) == 1 else answer("ok")

    monkeypatch.setattr(model_client.requests, "post", fake_post)
    make_client(api_key="k")("prompt")
    assert waited == [60]


def test_a_missing_key_is_refused_before_any_request():
    with pytest.raises(ApiError, match="No API key"):
        make_client(api_key="")


def test_a_real_error_is_not_retried_forever(monkeypatch):
    calls = []

    def fake_post(*a, **k):
        calls.append(1)
        return FakeResponse(status_code=401, text="Invalid API Key")

    monkeypatch.setattr(model_client.requests, "post", fake_post)
    with pytest.raises(ApiError, match="401"):
        make_client(api_key="k")("prompt")
    assert len(calls) == 1
