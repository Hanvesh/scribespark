from PySide6.QtCore import QObject, Signal, Slot
from core.ai_engine import optimize

class OptimizeWorker(QObject):
    succeeded = Signal(str)
    failed = Signal(str)

    def __init__(self, text: str, mode: str, model: str):
        super().__init__()
        self.text = text
        self.mode = mode
        self.model = model

    @Slot()
    def run(self):
        try:
            self.succeeded.emit(optimize(self.text, self.mode, self.model))
        except Exception as exc:
            self.failed.emit(str(exc))
