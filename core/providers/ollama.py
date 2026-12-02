import json
import requests
from collections.abc import Iterator
from .base import AIProvider, ProviderError, Usage

class OllamaProvider(AIProvider):
    provider_id = "ollama"
    display_name = "Ollama (local)"

    def __init__(self, base_url="http://127.0.0.1:11434", timeout=180):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def list_models(self):
        response = requests.get(f"{self.base_url}/api/tags", timeout=8)
        response.raise_for_status()
        return sorted(x["name"] for x in response.json().get("models", []) if x.get("name"))

    def stream(self, text, instruction, model, max_output_tokens):
        try:
            with requests.post(
                f"{self.base_url}/api/generate",
                json={
                    "model": model, "system": instruction, "prompt": text, "stream": True,
                    "options": {"temperature": 0.25, "num_predict": max_output_tokens}
                },
                stream=True, timeout=(8, self.timeout)
            ) as response:
                response.raise_for_status()
                for raw in response.iter_lines(decode_unicode=True):
                    if not raw:
                        continue
                    payload = json.loads(raw)
                    fragment = payload.get("response", "")
                    usage = None
                    if payload.get("done"):
                        prompt_n = payload.get("prompt_eval_count")
                        output_n = payload.get("eval_count")
                        if prompt_n is not None or output_n is not None:
                            usage = Usage(
                                input_tokens=prompt_n, output_tokens=output_n,
                                total_tokens=(prompt_n or 0) + (output_n or 0),
                                source="provider"
                            )
                    if fragment or usage:
                        yield fragment, usage
        except requests.RequestException as exc:
            raise ProviderError(f"Ollama request failed: {exc}") from exc
        except (ValueError, KeyError) as exc:
            raise ProviderError(f"Could not read Ollama response: {exc}") from exc
