"""Adapters for officially supported local AI CLIs.

These adapters call the user's installed CLI and rely on its own login/session.
They never read browser cookies or scrape private application credentials.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from collections.abc import Iterator

from .base import AIProvider, ProviderError, Usage


class CLIProvider(AIProvider):
    executable = ""
    provider_id = "cli"
    display_name = "CLI provider"

    def __init__(self, executable: str | None = None, env_overrides: dict | None = None):
        self.executable = executable or self.executable
        self.env_overrides = env_overrides or {}
        self.path = shutil.which(self.executable)
        if not self.path:
            raise ProviderError(f"{self.executable} was not found on PATH. Install it first, then restart ScribeSpark.")

    def list_models(self) -> list[str]:
        return ["default"]

    def login_command(self) -> list[str]:
        return [self.path, "login"]

    def status_command(self) -> list[str]:
        return [self.path, "status"]

    def command(self, prompt: str, model: str) -> list[str]:
        raise NotImplementedError

    def _extract(self, obj):
        """Extract only assistant-facing text from common CLI event formats."""
        if not isinstance(obj, dict):
            return ""
        typ = str(obj.get("type", "")).lower()
        # Codex JSONL events.
        if typ in {"item.agent_message.delta", "agent_message_delta"}:
            return str(obj.get("delta", obj.get("text", "")))
        item = obj.get("item")
        if isinstance(item, dict) and str(item.get("type", "")).lower() in {"agent_message", "assistant_message"}:
            return str(item.get("text", item.get("content", ""))) if isinstance(item.get("text", item.get("content", "")), str) else ""
        # Kiro stream-json event variants. Ignore tool/command events.
        if any(word in typ for word in ("assistant", "message", "text")):
            for key in ("delta", "text", "content", "message"):
                value = obj.get(key)
                if isinstance(value, str):
                    return value
                if isinstance(value, dict) and isinstance(value.get("text"), str):
                    return value["text"]
        return ""

    def stream(self, text: str, instruction: str, model: str,
               max_output_tokens: int) -> Iterator[tuple[str, Usage | None]]:
        prompt = (
            "You are ScribeSpark, a writing assistant. Do not execute commands, edit files, "
            "browse the filesystem, or use tools. Return only the improved text.\n\n"
            f"Writing style: {instruction}\n\nText to improve:\n{text}"
        )
        args = self.command(prompt, model)
        try:
            process = subprocess.Popen(
                args, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
                bufsize=1, env={**os.environ, **self.env_overrides},
            )
        except OSError as exc:
            raise ProviderError(f"Could not start {self.display_name}: {exc}") from exc

        captured = []
        raw_output = []
        for line in process.stdout or []:
            if not line.strip():
                continue
            raw_output.append(line)
            piece = ""
            try:
                event = json.loads(line)
                piece = self._extract(event)
                # Some CLIs wrap the final answer in output/result fields.
                if not piece and event.get("type") in {"result", "turn.completed"}:
                    for key in ("result", "output", "text"):
                        if isinstance(event.get(key), str):
                            piece = event[key]
                            break
            except json.JSONDecodeError:
                # Plain-text output (Cursor, or CLI versions without JSON mode).
                if self.provider_id == "cursor":
                    piece = line
            if piece:
                captured.append(piece)
                yield piece, None
        code = process.wait()
        output = "".join(captured).strip()
        if code != 0:
            detail = "".join(raw_output).strip()[-1200:] or output[-1200:]
            if not detail:
                detail = f"CLI exited with status {code}. Check its login with the provider's status command."
            raise ProviderError(detail)
        if not output:
            raise ProviderError(f"{self.display_name} returned no text. Check CLI version, login and command compatibility.")

    def test_connection(self) -> tuple[bool, str]:
        try:
            result = subprocess.run(self.status_command(), capture_output=True, text=True, timeout=12, env={**os.environ, **self.env_overrides})
            output = (result.stdout + result.stderr).strip()
            if result.returncode == 0:
                return True, output or f"{self.display_name} CLI is available."
            return False, output or "CLI is installed but not authenticated. Use the Login button."
        except (OSError, subprocess.TimeoutExpired) as exc:
            return False, str(exc)


class CodexProvider(CLIProvider):
    executable = "codex"
    provider_id = "codex"
    display_name = "ChatGPT (Codex)"

    def status_command(self) -> list[str]:
        return [self.path, "login", "status"]

    def command(self, prompt: str, model: str) -> list[str]:
        args = [self.path, "exec", "--json", "--sandbox", "read-only", "--skip-git-repo-check"]
        if model and model != "default":
            args += ["--model", model]
        return args + [prompt]


class CursorProvider(CLIProvider):
    executable = "agent"
    provider_id = "cursor"
    display_name = "Cursor"

    def login_command(self) -> list[str]:
        return [self.path, "login"]

    def status_command(self) -> list[str]:
        return [self.path, "status"]

    def command(self, prompt: str, model: str) -> list[str]:
        args = [self.path, "-p", prompt, "--output-format", "text"]
        if model and model != "default":
            args += ["--model", model]
        return args


class KiroProvider(CLIProvider):
    executable = "kiro-cli"

    def __init__(self, api_key: str | None = None):
        super().__init__(env_overrides={"KIRO_API_KEY": api_key} if api_key else {})
    provider_id = "kiro"
    display_name = "Kiro"

    def login_command(self) -> list[str]:
        return [self.path, "login"]

    def status_command(self) -> list[str]:
        return [self.path, "whoami"]

    def command(self, prompt: str, model: str) -> list[str]:
        args = [self.path, "chat", "--v2", "--no-interactive", "--output-format", "stream-json"]
        if model and model != "default":
            args += ["--model", model]
        return args + [prompt]
