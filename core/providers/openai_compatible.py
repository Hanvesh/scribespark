import json
import requests
from collections.abc import Iterator
from .base import AIProvider, ProviderError, Usage

class OpenAICompatibleProvider(AIProvider):
    """Streaming adapter for endpoints implementing OpenAI Chat Completions."""
    provider_id = "openai-compatible"
    display_name = "OpenAI-compatible API"

    def __init__(self, base_url, api_key, timeout=90):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key.strip()
        self.timeout = timeout

    def _headers(self):
        result = {"Content-Type": "application/json"}
        if self.api_key:
            result["Authorization"] = f"Bearer {self.api_key}"
        return result

    def list_models(self):
        response = requests.get(f"{self.base_url}/models", headers=self._headers(), timeout=12)
        response.raise_for_status()
        return sorted(x.get("id", "") for x in response.json().get("data", []) if x.get("id"))

    def stream(self, text, instruction, model, max_output_tokens):
        body = {
            "model": model, "stream": True, "temperature": 0.25,
            "max_tokens": max_output_tokens,
            "stream_options": {"include_usage": True},
            "messages": [
                {"role": "system", "content": instruction},
                {"role": "user", "content": text}
            ]
        }
        try:
            with requests.post(
                f"{self.base_url}/chat/completions", headers=self._headers(),
                json=body, stream=True, timeout=(12, self.timeout)
            ) as response:
                response.raise_for_status()
                for raw in response.iter_lines(decode_unicode=True):
                    if not raw or not raw.startswith("data:"):
                        continue
                    data = raw[5:].strip()
                    if data == "[DONE]":
                        break
                    payload = json.loads(data)
                    usage = None
                    info = payload.get("usage")
                    if info:
                        usage = Usage(
                            input_tokens=info.get("prompt_tokens"),
                            output_tokens=info.get("completion_tokens"),
                            total_tokens=info.get("total_tokens"),
                            source="provider"
                        ).normalized()
                    choices = payload.get("choices") or []
                    fragment = ""
                    if choices:
                        delta = choices[0].get("delta") or {}
                        content = delta.get("content", "")
                        if isinstance(content, str):
                            fragment = content
                        elif isinstance(content, list):
                            fragment = "".join(
                                part.get("text", "") for part in content if isinstance(part, dict)
                            )
                    if fragment or usage:
                        yield fragment, usage
        except requests.RequestException as exc:
            raise ProviderError(f"API request failed: {exc}") from exc
        except (ValueError, KeyError, TypeError) as exc:
            raise ProviderError(f"Could not parse API response: {exc}") from exc
