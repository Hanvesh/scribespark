import subprocess
import webbrowser
import shutil
from PySide6.QtCore import QThread, QTimer
from PySide6.QtGui import QTextCursor
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit,
    QPushButton, QComboBox, QMessageBox, QDialog, QFormLayout, QLineEdit,
    QTabWidget, QDialogButtonBox, QCheckBox, QSpinBox
)
from config import APP_NAME, DEFAULT_OLLAMA_URL, DEFAULT_OPENAI_BASE_URL, DEFAULT_MAX_OUTPUT_TOKENS
from core.provider_manager import ProviderManager
from core.secrets import SecretStore
from core.usage_tracker import DailyUsageTracker, estimate_tokens
from core.clipboard import copy_text
from core.providers import (OllamaProvider, OpenAICompatibleProvider,
                            CodexProvider, CursorProvider, KiroProvider)
from desktop.worker import OptimizeWorker
from desktop.help_dialog import HelpDialog

class ProviderDialog(QDialog):
    def __init__(self, manager, secrets, parent=None):
        super().__init__(parent)
        self.manager, self.secrets = manager, secrets
        self.setWindowTitle("AI providers")
        self.resize(620, 430)
        layout = QVBoxLayout(self)
        heading = QLabel("Choose your AI provider")
        heading.setObjectName("dialogHeading")
        layout.addWidget(heading)
        detected = []
        for label, executable in (("Codex", "codex"), ("Cursor", "agent"), ("Kiro", "kiro-cli")):
            state = "installed" if shutil.which(executable) else "not installed"
            detected.append(label + " " + state)
        self.detected = QLabel("Detected on this computer: " + " · ".join(detected))
        self.detected.setObjectName("helperText")
        layout.addWidget(self.detected)
        self.kind = QComboBox()
        self.kind.addItem("ChatGPT subscription · Codex CLI", "codex")
        self.kind.addItem("Cursor subscription · Cursor CLI", "cursor")
        self.kind.addItem("Kiro subscription credits · Kiro CLI", "kiro")
        self.kind.addItem("Ollama · Local model", "ollama")
        self.kind.addItem("OpenAI-compatible API · API key", "openai-compatible")
        form = QFormLayout()
        form.addRow("Provider", self.kind)
        self.name = QLineEdit("OpenAI-compatible API")
        self.url = QLineEdit(DEFAULT_OPENAI_BASE_URL)
        self.model = QLineEdit("gpt-4o-mini")
        self.key = QLineEdit()
        self.key.setEchoMode(QLineEdit.Password)
        self.key.setPlaceholderText("Stored securely in your desktop keyring")
        self.name_label = QLabel("Display name")
        self.url_label = QLabel("Base URL")
        self.model_label = QLabel("Model")
        self.key_label = QLabel("API key")
        form.addRow(self.name_label, self.name)
        form.addRow(self.url_label, self.url)
        form.addRow(self.model_label, self.model)
        form.addRow(self.key_label, self.key)
        layout.addLayout(form)
        self.note = QLabel()
        self.note.setWordWrap(True)
        self.note.setObjectName("helperText")
        layout.addWidget(self.note)
        self.cli_status = QLabel("CLI status will appear here.")
        self.cli_status.setWordWrap(True)
        layout.addWidget(self.cli_status)
        row = QHBoxLayout()
        self.login_btn = QPushButton("Sign in / Login")
        test = QPushButton("Test connection")
        save = QPushButton("Use this provider")
        cancel = QPushButton("Cancel")
        self.login_btn.clicked.connect(self.login)
        test.clicked.connect(self.test)
        save.clicked.connect(self.save)
        cancel.clicked.connect(self.reject)
        row.addWidget(self.login_btn)
        row.addWidget(test)
        row.addWidget(save)
        row.addWidget(cancel)
        layout.addLayout(row)
        self.kind.currentIndexChanged.connect(self._provider_changed)
        current = self.manager.active_id
        index = self.kind.findData(current)
        if index >= 0:
            self.kind.setCurrentIndex(index)
        self._provider_changed()

    def _provider_changed(self):
        kind = self.kind.currentData()
        cli = kind in {"codex", "cursor", "kiro"}
        local = kind == "ollama"
        api = kind == "openai-compatible"
        self.name.setVisible(api); self.name_label.setVisible(api)
        self.url.setVisible(local or api); self.url_label.setVisible(local or api)
        self.model.setVisible(True); self.model_label.setVisible(True)
        self.key.setVisible(kind in {"kiro", "openai-compatible"})
        self.key_label.setVisible(kind in {"kiro", "openai-compatible"})
        self.login_btn.setVisible(kind in {"codex", "cursor", "kiro"})
        self.login_btn.setText("Open Kiro API keys" if kind == "kiro" else "Sign in / Login")
        if local:
            self.url.setText(DEFAULT_OLLAMA_URL); self.model.setText("qwen3:4b")
            self.note.setText("Runs locally through Ollama. No cloud API key or API billing is required.")
        elif api:
            self.url.setText(DEFAULT_OPENAI_BASE_URL); self.model.setText("gpt-4o-mini")
            self.note.setText("API usage is billed separately from a ChatGPT subscription. The key is stored in your OS keyring.")
        elif kind == "codex":
            self.model.setText("default")
            self.note.setText("Uses your local Codex CLI login. Select Sign in / Login, complete the browser flow, then test the connection. Uses eligible ChatGPT plan limits.")
        elif kind == "cursor":
            self.model.setText("default")
            self.note.setText("Uses Cursor CLI browser sign-in and its supported print mode. Cursor plan/model availability and CLI behavior depend on your account and installed CLI version.")
        elif kind == "kiro":
            self.model.setText("default")
            self.note.setText("Kiro headless mode requires a KIRO_API_KEY. Kiro documents that key usage is deducted from eligible Kiro subscription credits. Store the key securely here; interactive browser login alone is not sufficient for headless mode.")

    def _client(self):
        kind = self.kind.currentData()
        if kind == "ollama":
            return OllamaProvider(self.url.text().strip() or DEFAULT_OLLAMA_URL)
        if kind == "openai-compatible":
            key = self.key.text().strip() or self.secrets.get("openai-compatible")
            if not key:
                raise RuntimeError("Enter an API key before testing this provider.")
            return OpenAICompatibleProvider(self.url.text(), key)
        if kind == "codex": return CodexProvider()
        if kind == "cursor": return CursorProvider()
        if kind == "kiro":
            key = self.key.text().strip() or self.secrets.get("kiro-api-key")
            if not key: raise RuntimeError("Kiro headless mode requires a KIRO_API_KEY.")
            return KiroProvider(key)
        raise RuntimeError("Select a provider.")

    def login(self):
        kind = self.kind.currentData()
        if kind == "kiro":
            webbrowser.open("https://app.kiro.dev")
            QMessageBox.information(self, "Kiro API key", "In the Kiro web app, open API Keys and create a key. Paste it into the API key field, then choose Use this provider. Headless mode uses the key against your eligible Kiro subscription credits.")
            return
        try:
            client = self._client()
            command = client.login_command()
            subprocess.Popen(command, start_new_session=True)
            QMessageBox.information(self, "Complete sign-in", "The provider's CLI sign-in has been started. Complete the browser or terminal flow, then return here and choose Test connection.")
        except Exception as exc:
            QMessageBox.warning(self, "Provider login", str(exc))

    def test(self):
        try:
            ok, message = self._client().test_connection()
            self.cli_status.setText(("CONNECTED · " if ok else "NOT CONNECTED · ") + message)
        except Exception as exc:
            self.cli_status.setText("CHECK FAILED · " + str(exc))

    def save(self):
        try:
            kind = self.kind.currentData()
            if kind == "ollama":
                self.manager.configure_ollama(self.url.text(), self.model.text())
            elif kind == "openai-compatible":
                self.manager.configure_openai(self.name.text(), self.url.text(), self.model.text(), self.key.text().strip(), self.secrets)
            else:
                self.manager.configure_cli(kind, self.secrets, self.key.text().strip())
            self.accept()
        except Exception as exc:
            QMessageBox.warning(self, "Provider setup", str(exc))

class LimitsDialog(QDialog):
    def __init__(self, manager, usage, parent=None):
        super().__init__(parent)
        self.manager, self.usage = manager, usage
        self.setWindowTitle("Daily usage & limits")
        self.resize(480, 280)
        layout = QVBoxLayout(self)
        provider = manager.active_id or "No active provider"
        layout.addWidget(QLabel(f"Usage for today · {provider}"))
        stats = usage.today(provider) if manager.active_id else {}
        layout.addWidget(QLabel(
            f"Provider-reported tokens: {stats.get('total_tokens', 0):,}  |  "
            f"Estimated tokens: {stats.get('estimated_tokens', 0):,}  |  "
            f"Requests: {stats.get('requests', 0):,}"
        ))
        current = manager.daily_limit()
        self.enabled = QCheckBox("Enforce daily token limit for this provider")
        self.enabled.setChecked(current.get("enabled", False))
        self.limit = QSpinBox()
        self.limit.setRange(0, 100_000_000)
        self.limit.setSingleStep(1000)
        self.limit.setValue(int(current.get("daily_tokens", 0)))
        self.limit.setSuffix(" tokens / day")
        form = QFormLayout()
        form.addRow(self.enabled)
        form.addRow("Daily budget", self.limit)
        layout.addLayout(form)
        layout.addWidget(QLabel("The limit is provider-specific and resets at local midnight. Actual enforcement depends on token usage metadata returned by the provider."))
        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def save(self):
        self.manager.set_daily_limit(self.enabled.isChecked(), self.limit.value())
        self.accept()

class MainWindow(QMainWindow):
    def __init__(self, initial_text=""):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(860, 760)
        self.manager, self.secrets = ProviderManager(), SecretStore()
        self.usage = DailyUsageTracker()
        self.provider = None
        self.thread = self.worker = None
        self._last_usage = None
        self._request_input_estimate = 0
        self._build_ui(initial_text)
        QTimer.singleShot(0, self.refresh_provider)

    def _build_ui(self, initial_text):
        root = QWidget()
        layout = QVBoxLayout(root)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(10)
        title = QLabel("✦ ScribeSpark")
        title.setStyleSheet("font-size:26px;font-weight:700;")
        subtitle = QLabel("AI writing assistant · choose the provider you trust")
        subtitle.setStyleSheet("color:#CBD5E1;")
        layout.addWidget(title); layout.addWidget(subtitle)
        top = QHBoxLayout()
        self.status = QLabel("No provider configured")
        provider_btn = QPushButton("Settings · AI providers")
        provider_btn.clicked.connect(self.configure_provider)
        limits_btn = QPushButton("Usage & limits")
        limits_btn.clicked.connect(self.configure_limits)
        help_btn = QPushButton("Usage guide")
        help_btn.clicked.connect(lambda: HelpDialog(self).exec())
        top.addWidget(self.status, 1)
        top.addWidget(provider_btn); top.addWidget(limits_btn); top.addWidget(help_btn)
        layout.addLayout(top)
        controls = QHBoxLayout()
        controls.addWidget(QLabel("Writing style"))
        self.mode = QComboBox()
        self.mode.addItems(["Professional", "Concise", "Technical", "Grammar", "Jira", "Casual"])
        controls.addWidget(self.mode, 1)
        controls.addWidget(QLabel("Model"))
        self.model = QComboBox()
        self.model.setEditable(True)
        controls.addWidget(self.model, 1)
        refresh = QPushButton("Refresh models")
        refresh.clicked.connect(self.refresh_models)
        controls.addWidget(refresh)
        layout.addLayout(controls)
        tabs = QTabWidget()
        write = QWidget()
        wl = QVBoxLayout(write)
        wl.addWidget(QLabel("YOUR TEXT"))
        self.original = QTextEdit()
        self.original.setPlaceholderText("Paste text here, or invoke the Wayland selection shortcut…")
        self.original.setPlainText(initial_text)
        self._set_placeholder_palette(self.original)
        wl.addWidget(self.original, 1)
        self.optimize_btn = QPushButton("✦  Optimize text")
        self.optimize_btn.setMinimumHeight(42)
        self.optimize_btn.clicked.connect(self.optimize)
        wl.addWidget(self.optimize_btn)
        wl.addWidget(QLabel("OPTIMIZED RESULT"))
        self.result = QTextEdit()
        self.result.setPlaceholderText("Your improved text will stream here…")
        self._set_placeholder_palette(self.result)
        wl.addWidget(self.result, 1)
        actions = QHBoxLayout()
        copy = QPushButton("Copy optimized text")
        copy.clicked.connect(self.copy_result)
        copy_close = QPushButton("Copy & close")
        copy_close.clicked.connect(self.copy_close)
        actions.addWidget(copy); actions.addWidget(copy_close)
        wl.addLayout(actions)
        tabs.addTab(write, "Write")
        quick = QTextEdit()
        quick.setReadOnly(True)
        quick.setPlainText(
            "QUICK START\\n\\n1. Configure a provider in Settings · AI providers.\\n"
            "2. Paste text or select text and press Ctrl+Shift+O.\\n"
            "3. Choose a style and model, then Optimize.\\n"
            "4. Output streams into the result panel.\\n"
            "5. Copy the result and paste it back with Ctrl+V.\\n\\n"
            "Use Usage & limits to configure a daily token cap for the active provider."
        )
        tabs.addTab(quick, "Quick start")
        layout.addWidget(tabs, 1)
        footer = QLabel("Wayland-safe workflow: copy the result, return to the original app and press Ctrl+V.")
        footer.setStyleSheet("color:#CBD5E1;font-size:11px;")
        footer.setWordWrap(True)
        layout.addWidget(footer)
        self.setCentralWidget(root)
        self.setStyleSheet("""
        QMainWindow, QDialog { background: #111827; color: #F8FAFC; }
        QWidget { color: #F1F5F9; font-size: 13px; }
        QLabel { color: #E2E8F0; }
        QLabel#dialogHeading { color: #FFFFFF; font-size: 20px; font-weight: 700; padding: 4px 0 10px; }
        QLabel#helperText { color: #CBD5E1; background: #1E293B; border: 1px solid #334155; border-radius: 8px; padding: 10px; }
        QTextEdit, QTextBrowser, QComboBox, QLineEdit, QSpinBox { background: #1E293B; color: #F8FAFC; border: 1px solid #475569; border-radius: 8px; padding: 9px; selection-background-color: #2563EB; selection-color: #FFFFFF; }
        QTextEdit:focus, QTextBrowser:focus, QComboBox:focus, QLineEdit:focus, QSpinBox:focus { border: 1px solid #60A5FA; }
        QComboBox QAbstractItemView { background: #1E293B; color: #F8FAFC; selection-background-color: #2563EB; border: 1px solid #475569; }
        QTabWidget::pane { border: 1px solid #334155; border-radius: 8px; }
        QTabBar::tab { background: #1E293B; color: #CBD5E1; padding: 9px 16px; margin-right: 4px; border-radius: 6px; }
        QTabBar::tab:selected { background: #1D4ED8; color: #FFFFFF; }
        QPushButton { background: #2563EB; color: #FFFFFF; border: 2px solid transparent; border-radius: 8px; padding: 8px 12px; font-weight: 600; }
        QPushButton:hover { background: #1D4ED8; }
        QPushButton:pressed { background: #1E40AF; }
        QPushButton:focus { border-color: #BFDBFE; }
        QPushButton:disabled { background: #334155; color: #CBD5E1; }
        QCheckBox { color: #F1F5F9; spacing: 8px; }
        QToolTip { background: #1E293B; color: #F8FAFC; border: 1px solid #60A5FA; padding: 6px; }
        """)

    @staticmethod
    def _set_placeholder_palette(widget):
        from PySide6.QtGui import QPalette, QColor
        palette = widget.palette()
        palette.setColor(QPalette.PlaceholderText, QColor("#A8B5C7"))
        widget.setPalette(palette)

    def refresh_provider(self):
        try:
            self.provider = self.manager.build(self.secrets)
            self.status.setText(f"READY · {self.provider.display_name}")
            self.refresh_models()
        except Exception as exc:
            self.provider = None
            self.status.setText(f"NO PROVIDER · {exc}")

    def configure_provider(self):
        if ProviderDialog(self.manager, self.secrets, self).exec():
            self.refresh_provider()

    def configure_limits(self):
        if not self.manager.active_id:
            QMessageBox.information(self, APP_NAME, "Configure an AI provider first.")
            return
        if LimitsDialog(self.manager, self.usage, self).exec():
            self.update_usage_status()

    def refresh_models(self):
        if not self.provider:
            return
        try:
            models = self.provider.list_models()
            current = self.manager.model() or (models[0] if models else "")
            self.model.clear()
            self.model.addItems(models)
            self.model.setEditable(True)
            if current:
                self.model.setCurrentText(current)
            self.status.setText(f"READY · {self.provider.display_name} · {len(models)} model(s)")
        except Exception as exc:
            self.status.setText(f"PROVIDER CHECK · {exc}")

    def update_usage_status(self):
        entry = self.usage.today(self.manager.active_id)
        limit = self.manager.daily_limit()
        suffix = f" · today {entry['total_tokens']:,} tokens"
        if limit.get("enabled"):
            suffix += f" / {limit['daily_tokens']:,}"
        self.status.setText(f"{self.provider.display_name if self.provider else 'Provider'}{suffix}")

    def optimize(self):
        text = self.original.toPlainText().strip()
        if not text:
            QMessageBox.information(self, APP_NAME, "Paste or select some text first.")
            return
        if not self.provider:
            QMessageBox.warning(self, APP_NAME, "Configure an AI provider first.")
            return
        if self.thread and self.thread.isRunning():
            return
        provider_id = self.manager.active_id
        limit = self.manager.daily_limit()
        # Reserve input estimate plus the maximum output allowance before starting.
        estimated_reservation = estimate_tokens(text) + DEFAULT_MAX_OUTPUT_TOKENS
        allowed, reason = self.usage.can_start(provider_id, limit, estimated_reservation)
        if not allowed:
            QMessageBox.warning(self, "Daily token limit reached", reason)
            return
        model = self.model.currentText().strip()
        if not model:
            QMessageBox.warning(self, APP_NAME, "Enter or select a model.")
            return
        self.manager.set_model(model)
        max_output = DEFAULT_MAX_OUTPUT_TOKENS
        self._request_input_estimate = estimate_tokens(text)
        self._last_usage = None
        self.optimize_btn.setEnabled(False)
        self.result.clear()
        self.status.setText("CONNECTING · WAITING FOR FIRST TOKENS…")
        self.thread = QThread(self)
        self.worker = OptimizeWorker(self.provider, text, self.mode.currentText(), model, max_output)
        self.worker.moveToThread(self.thread)
        self.thread.started.connect(self.worker.run)
        self.worker.fragment.connect(self.append_fragment)
        self.worker.usage_received.connect(self.capture_usage)
        self.worker.succeeded.connect(self.finished)
        self.worker.failed.connect(self.failed)
        self.worker.succeeded.connect(self.thread.quit)
        self.worker.failed.connect(self.thread.quit)
        self.thread.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(
            lambda thread=self.thread, worker=self.worker: self._release_worker_thread(thread, worker)
        )
        self.thread.finished.connect(self.thread.deleteLater)
        self.thread.start()

    def append_fragment(self, value):
        cursor = self.result.textCursor()
        cursor.movePosition(QTextCursor.End)
        cursor.insertText(value)
        self.result.setTextCursor(cursor)
        self.result.ensureCursorVisible()
        if self.status.text().startswith("CONNECTING"):
            self.status.setText("GENERATING · STREAMING RESPONSE…")

    def capture_usage(self, usage):
        if usage and usage.total_tokens is not None:
            self._last_usage = usage

    def _record_request(self):
        if self._last_usage and self._last_usage.total_tokens is not None:
            input_n = self._last_usage.input_tokens
            output_n = self._last_usage.output_tokens
            if input_n is None or output_n is None:
                total = self._last_usage.total_tokens
                input_n = self._request_input_estimate
                output_n = max(0, total - input_n)
            self.usage.record(self.manager.active_id, input_n, output_n, self._last_usage.source)
        else:
            # Approximate local estimate; explicitly shown separately from provider-reported tokens.
            self.usage.record_estimate(
                self.manager.active_id, self._request_input_estimate, DEFAULT_MAX_OUTPUT_TOKENS
            )

    def _release_worker_thread(self, thread, worker):
        if self.thread is thread:
            self.thread = None
        if self.worker is worker:
            self.worker = None

    def finished(self):
        self._record_request()
        self.optimize_btn.setEnabled(True)
        self.update_usage_status()

    def failed(self, message):
        self.optimize_btn.setEnabled(True)
        self.status.setText("OPTIMIZATION FAILED")
        QMessageBox.warning(self, "Could not optimize", message)

    def copy_result(self):
        value = self.result.toPlainText().strip()
        if value:
            try:
                copy_text(value)
                self.status.setText("COPIED · RETURN TO ORIGINAL APP AND PRESS CTRL+V")
            except Exception as exc:
                QMessageBox.warning(self, "Clipboard error", str(exc))

    def copy_close(self):
        if self.result.toPlainText().strip():
            self.copy_result()
            self.close()
