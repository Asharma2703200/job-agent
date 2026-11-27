from __future__ import annotations

import json
import re

from anthropic import Anthropic


def extract_json(text: str) -> dict:
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ValueError(f"No JSON object in model output: {text[:200]!r}")
    return json.loads(text[start : end + 1])


def strip_fences(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```[a-zA-Z]*\n", "", text)
    return re.sub(r"\n```$", "", text).strip()


class LLM:
    def __init__(self, api_key: str, model: str):
        self._client = Anthropic(api_key=api_key)
        self._model = model

    def ask(self, system: str, user: str, max_tokens: int = 4096) -> str:
        resp = self._client.messages.create(
            model=self._model,
            max_tokens=max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
        )
        return "".join(b.text for b in resp.content if b.type == "text")

    def ask_json(self, system: str, user: str, max_tokens: int = 4096) -> dict:
        system = system + "\n\nRespond with a single valid JSON object only. No prose, no code fences."
        last_error: Exception | None = None
        for _ in range(2):
            try:
                return extract_json(self.ask(system, user, max_tokens))
            except ValueError as exc:
                last_error = exc
        raise ValueError(f"Model did not return valid JSON: {last_error}")
