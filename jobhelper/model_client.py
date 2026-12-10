"""Talking to the model over the network.

Kept apart from engine.py on purpose: the engine must stay pure, so that
importing it opens no connection and costs nothing.

Any OpenAI-compatible chat endpoint works. Set these in .env:

    LLM_BASE_URL   https://api.groq.com/openai/v1          (default)
    LLM_MODEL      openai/gpt-oss-120b                     (default)
    LLM_API_KEY    your key
"""

from __future__ import annotations

import os
import time

import requests

DEFAULT_BASE_URL = "https://api.groq.com/openai/v1"
DEFAULT_MODEL = "openai/gpt-oss-120b"


class ApiError(Exception):
    """The provider could not be reached, or refused the request."""


def make_client(
    api_key: str | None = None,
    base_url: str | None = None,
    model: str | None = None,
    timeout: int = 90,
    retries: int = 4,
):
    """Return a function that takes a prompt and returns the model's text."""
    api_key = api_key or os.environ.get("LLM_API_KEY", "")
    base_url = (base_url or os.environ.get("LLM_BASE_URL") or DEFAULT_BASE_URL).rstrip("/")
    model = model or os.environ.get("LLM_MODEL") or DEFAULT_MODEL

    if not api_key:
        raise ApiError(
            "No API key. Put LLM_API_KEY=... in a file called .env in the "
            "project folder, or set it as an environment variable."
        )

    url = f"{base_url}/chat/completions"
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    # Providers disagree about temperature: Groq wants it, newer Claude models
    # reject it outright. Start by asking for 0 - we want the same answer for
    # the same posting - and drop it if the provider says no.
    send_temperature = True

    def call_model(prompt: str) -> str:
        nonlocal send_temperature
        body = {
            "model": model,
            "messages": [{"role": "user", "content": prompt}],
        }
        if send_temperature:
            body["temperature"] = 0

        wait = 2
        last = ""
        for attempt in range(1, retries + 1):
            try:
                response = requests.post(url, headers=headers, json=body, timeout=timeout)
            except requests.RequestException as err:
                last = f"could not reach {base_url}: {err}"
            else:
                if response.status_code == 429:
                    # A rate limit is not a network hiccup. Free tiers count
                    # tokens per MINUTE, so a 2 second retry always fails
                    # again. Wait what the provider asks for, or a minute.
                    wait = _retry_after(response, default=60)
                    last = f"rate limited by the provider (waited {wait:.0f}s)"
                    if attempt < retries:
                        time.sleep(wait)
                    continue
                if response.status_code == 200:
                    try:
                        return response.json()["choices"][0]["message"]["content"]
                    except (KeyError, IndexError, ValueError) as err:
                        raise ApiError(
                            f"The provider answered with something unexpected: {err}"
                        ) from err
                if (
                    response.status_code == 400
                    and send_temperature
                    and "temperature" in response.text.lower()
                ):
                    send_temperature = False
                    body.pop("temperature", None)
                    last = "this model does not accept temperature - asked again without it"
                    continue
                if response.status_code in (408, 500, 502, 503, 504):
                    last = f"HTTP {response.status_code} from the provider"
                else:
                    raise ApiError(
                        f"HTTP {response.status_code} from {base_url}: "
                        f"{response.text[:300]}"
                    )

            if attempt < retries:
                time.sleep(wait)
                wait *= 2

        raise ApiError(f"Gave up after {retries} tries: {last}")

    return call_model


def _retry_after(response, default: float) -> float:
    """Seconds to wait, from the provider's own header when it sends one."""
    header = response.headers.get("retry-after") or response.headers.get("Retry-After")
    if header:
        try:
            return min(max(float(header), 1.0), 120.0)
        except ValueError:
            pass
    return default


def load_dotenv(path: str = ".env") -> None:
    """Read KEY=value lines from .env into the environment. No library needed."""
    try:
        with open(path, encoding="utf-8") as handle:
            lines = handle.readlines()
    except FileNotFoundError:
        return
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))
