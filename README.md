# ScribeSpark for Ubuntu Wayland

A PySide6 desktop writing assistant with selection capture, streaming output, provider selection, secure key storage, and local daily usage guardrails.

## Screenshots

**Compact selection rewrite dialog**

![Compact ScribeSpark rewrite dialog](assets/compact-rewrite-dialog.svg)

**Full editor**

![ScribeSpark full editor](assets/full-editor.svg)

## Features

- Rewrite selected text from an Ubuntu Wayland shortcut in a compact dialog.
- Stream responses from Codex, Cursor, Kiro, Ollama, and OpenAI-compatible providers.
- Open the full editor from the compact dialog to adjust settings, style, or model.
- Copy results through the Wayland clipboard for a safe paste-back workflow.
- Track local daily token usage by provider.

## Planned features

The following items are planned and are not part of the current release:

- A separate reply-to-selection shortcut (`Ctrl+Alt+R`) and compact reply dialog with selectable response tones.
- A main-window daily usage page with provider-reported and estimated token totals.
- Multiple named profiles for supported provider types, so separate work, personal, local, and API configurations can retain their own model, limit, and usage data.

## AI providers

| Provider | Authentication | Notes |
|---|---|---|
| ChatGPT / Codex | `codex login` browser sign-in | Uses the installed Codex CLI and eligible ChatGPT plan limits. Requires the Codex CLI. |
| Cursor | `agent login` browser sign-in | Uses Cursor CLI print mode. Availability and model access follow the installed CLI and Cursor account. |
| Kiro | Kiro API key in Settings | Kiro documents API-key use in headless mode; eligible key usage is deducted from Kiro subscription credits. |
| Ollama | Local Ollama server | No API key; runs locally. |
| OpenAI-compatible API | API key | Separate provider/API billing may apply. |

ScribeSpark invokes only documented local CLI interfaces. It does not inspect browser cookies, extract private app tokens, or impersonate another product's private API. Subscription entitlements, model availability, CLI versions and rate limits remain controlled by each provider.

### Install provider CLIs

Install and authenticate each provider using its official documentation:

- Codex CLI: https://developers.openai.com/codex/cli
- Cursor CLI: https://cursor.com/docs/cli/overview
- Kiro CLI: https://kiro.dev/docs/cli/quick-start/

For ChatGPT subscription access, run `codex login` in a terminal and complete the browser sign-in. ScribeSpark calls `codex exec` in read-only mode for text optimization.

For Cursor, run `agent login` and complete browser sign-in. ScribeSpark calls `agent -p` in non-interactive print mode.

For Kiro, create a CLI API key in the Kiro web app and enter it in ScribeSpark settings. Kiro's documentation states that headless mode uses `KIRO_API_KEY` and consumes eligible subscription credits. The key is stored in the OS keyring by ScribeSpark.

## Install

```bash
sudo apt install -y python3 python3-venv python3-pip wl-clipboard gnome-keyring libnotify-bin
./install.sh
./run.sh
```

The installer creates `.venv` and installs Python requirements. A working desktop Secret Service/keyring is required for API keys.

## Use

1. Open **Settings · AI providers**.
2. Select ChatGPT/Codex, Cursor, Kiro, Ollama, or an OpenAI-compatible API.
3. Complete the provider-specific authentication described above.
4. Test the connection and select **Use this provider**.
5. Paste text or select text in another app and invoke the Wayland shortcut.
6. Choose a writing style, optimize, then copy and paste the result back.

## Wayland selection shortcut

Configure a desktop keyboard shortcut to run the absolute path printed by:

```bash
realpath scripts/optimize-selection.sh
```

Suggested shortcut: `Ctrl+Shift+O`.

The shortcut opens a compact rewrite dialog instead of the full editor. Use **Copy & return** to copy the rewrite and close the dialog, then press `Ctrl+V` in the original field. Select the **↗** icon to open the full editor when you need to change settings, style, or model.

Wayland-safe behavior: ScribeSpark copies the result to the clipboard. Return to the source application and press `Ctrl+V`; it does not attempt unsupported synthetic typing.

## Usage tracking

Daily token limits are local guardrails. CLI-based providers may not expose token usage to ScribeSpark, so their usage is shown as an estimate. This is not an exact billing meter and cannot guarantee provider spend limits. Use each provider's own account usage controls as the authoritative source.

## Security

- API keys are stored through the desktop OS keyring; no plaintext fallback is provided.
- Provider CLIs manage their own sign-in sessions.
- Do not commit `.env`, local settings, keyring exports, or CLI auth caches.
- Cloud providers receive the text you submit for optimization.

## Notes and limitations

- Codex, Cursor and Kiro CLI behavior can change between releases. If a CLI updates its flags or output format, update the corresponding adapter and run a connection test.
- ScribeSpark does not guarantee every provider subscription supports every model or request type.
- CLI adapters run a constrained text-only prompt. Codex is invoked with a read-only sandbox and ScribeSpark does not request repository edits.
- The daily cap is a best-effort local limit. For providers without usage metadata, estimates are used.
