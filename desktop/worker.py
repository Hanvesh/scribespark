from PySide6.QtCore import QObject, Signal, Slot
from core.providers.base import Usage
from core.ai_engine import PROMPTS

class OptimizeWorker(QObject):
    fragment = Signal(str)
    usage_received = Signal(object)
    succeeded = Signal()
    failed = Signal(str)

    def __init__(self, provider, text, mode, model, max_output_tokens):
        super().__init__()
        self.provider, self.text = provider, text
        self.mode, self.model = mode, model
        self.max_output_tokens = max_output_tokens

    @Slot()
    def run(self):
        try:
            for fragment, usage in self.provider.stream(
                self.text, PROMPTS.get(self.mode, PROMPTS["Professional"]),
                self.model, self.max_output_tokens
            ):
                if fragment:
                    self.fragment.emit(fragment)
                if usage:
                    self.usage_received.emit(usage)
            self.succeeded.emit()
        except Exception as exc:
            self.failed.emit(str(exc))
