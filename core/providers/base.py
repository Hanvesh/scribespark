from abc import ABC, abstractmethod
from collections.abc import Iterator
from dataclasses import dataclass

class ProviderError(RuntimeError):
    """Provider error safe to display in the desktop UI."""

@dataclass
class Usage:
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None
    source: str = "provider"

    def normalized(self):
        if self.total_tokens is None and self.input_tokens is not None and self.output_tokens is not None:
            self.total_tokens = self.input_tokens + self.output_tokens
        return self

class AIProvider(ABC):
    provider_id = "base"
    display_name = "AI provider"

    @abstractmethod
    def list_models(self) -> list[str]:
        raise NotImplementedError

    @abstractmethod
    def stream(self, text: str, instruction: str, model: str,
               max_output_tokens: int) -> Iterator[tuple[str, Usage | None]]:
        """Yield (text fragment, optional usage); final usage may arrive with an empty fragment."""
        raise NotImplementedError

    def test_connection(self) -> tuple[bool, str]:
        try:
            models = self.list_models()
            return True, f"Connection successful. {len(models)} model(s) found."
        except Exception as exc:
            return False, str(exc)
