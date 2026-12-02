from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel, QTextBrowser, QPushButton

class HelpDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("ScribeSpark — Usage guide")
        self.resize(680, 600)
        layout = QVBoxLayout(self)
        intro = QLabel("A built-in guide to provider setup, text optimization, usage limits and Ubuntu Wayland.")
        intro.setWordWrap(True)
        layout.addWidget(intro)
        browser = QTextBrowser()
        browser.setHtml("""
        <h2>1. Write and optimize</h2>
        <p>Paste text, choose a writing style and model, then click <b>Optimize text</b>. Output appears as the provider streams it.</p>
        <h2>2. Connect an AI provider</h2>
        <p>Open <b>Settings → AI providers</b>. Choose ChatGPT/Codex, Cursor, Kiro, Ollama or an OpenAI-compatible API. ScribeSpark detects whether the supported command-line tools are installed. Use the provider-specific login/key setup shown in the dialog, test the connection and save.</p>
        <p>ChatGPT uses the official Codex CLI sign-in and execution flow. Cursor uses its documented CLI browser login and print mode. Kiro headless mode requires a Kiro API key; Kiro documents that eligible key usage is deducted from subscription credits. CLI versions and plan entitlements can affect availability.</p>
        <h2>3. Daily token limit</h2>
        <p>Open <b>Usage & limits</b>, enable the daily token cap and enter a per-provider daily token budget. ScribeSpark uses provider-reported usage when available (Ollama reports prompt/evaluation counts; compatible APIs may return streaming usage metadata). Providers that do not expose token usage cannot be accurately capped by tokens.</p>
        <p>The cap is a local guardrail, not a billing meter. Tokenization and usage reporting vary by model/provider. The app blocks new requests after the recorded daily total reaches the configured cap; it cannot guarantee that an in-flight request will not exceed it.</p>
        <h2>4. Wayland shortcut</h2>
        <p>Configure <code>scripts/optimize-selection.sh</code> as an Ubuntu custom shortcut (recommended <b>Ctrl+Shift+O</b>). Select text and invoke it to open a compact rewrite dialog. Choose <b>Copy &amp; return</b> to copy the rewrite and close the dialog, then paste it into the original field with <b>Ctrl+V</b>. Use the <b>↗</b> icon to open the full editor when you want to change settings, style or model.</p>
        <h2>5. Credentials and privacy</h2>
        <p>API keys are stored in the OS keyring (GNOME Keyring / Secret Service). Codex and Cursor use their own official CLI login sessions. Kiro API keys are stored in the OS keyring. Cloud providers receive the text submitted to them. Use only official vendor-supported authentication; ScribeSpark never reads browser cookies or extracts private tokens.</p>
        <h2>6. Troubleshooting</h2>
        <ul><li>Connection error: verify endpoint, model, key, network and provider access.</li><li>No selected text: copy using Ctrl+C, then invoke the shortcut.</li><li>Slow local output: use a smaller model or a hosted provider.</li><li>Token usage unavailable: check whether the endpoint supports usage metadata in streaming responses.</li></ul>
        <h2>7. Add another provider</h2>
        <p>Implement <code>AIProvider</code> in <code>core/providers</code>. Return model names from <code>list_models()</code> and yield (fragment, optional Usage) tuples from <code>stream()</code>. Use documented APIs and auth only; do not scrape browser cookies or private tokens.</p>
        """)
        layout.addWidget(browser, 1)
        close = QPushButton("Close")
        close.clicked.connect(self.accept)
        layout.addWidget(close)
