import json
from pathlib import Path
from PySide6.QtCore import QStandardPaths
from config import DEFAULT_OLLAMA_URL, DEFAULT_OPENAI_BASE_URL
from core.providers import (OllamaProvider, OpenAICompatibleProvider,
                             CodexProvider, CursorProvider, KiroProvider)

class ProviderManager:
    def __init__(self):
        base = Path(QStandardPaths.writableLocation(QStandardPaths.AppConfigLocation))
        self.directory = base / "ScribeSpark"
        self.directory.mkdir(parents=True, exist_ok=True)
        self.path = self.directory / "settings.json"
        self.settings = self._load()

    def _load(self):
        try:
            data = json.loads(self.path.read_text())
            data.setdefault("profiles", {})
            data.setdefault("limits", {})
            data.setdefault("active_provider", "")
            return data
        except (OSError, json.JSONDecodeError):
            return {"active_provider": "", "profiles": {}, "limits": {}}

    def save(self):
        temp = self.path.with_suffix(".tmp")
        temp.write_text(json.dumps(self.settings, indent=2))
        temp.chmod(0o600)
        temp.replace(self.path)
        self.path.chmod(0o600)

    @property
    def profiles(self):
        return self.settings["profiles"]

    @property
    def active_id(self):
        return self.settings.get("active_provider", "")

    def configure_ollama(self, base_url, model):
        self.profiles["ollama"] = {
            "enabled": True, "base_url": base_url.strip() or DEFAULT_OLLAMA_URL,
            "model": model.strip() or "qwen3:4b"
        }
        self.settings["active_provider"] = "ollama"
        self.save()

    def configure_openai(self, name, base_url, model, api_key, secrets):
        if api_key:
            secrets.set("openai-compatible", api_key)
        if not secrets.get("openai-compatible"):
            raise RuntimeError("An API key is required for this endpoint.")
        self.profiles["openai-compatible"] = {
            "enabled": True, "name": name.strip() or "OpenAI-compatible API",
            "base_url": base_url.strip().rstrip("/") or DEFAULT_OPENAI_BASE_URL,
            "model": model.strip()
        }
        self.settings["active_provider"] = "openai-compatible"
        self.save()


    def configure_cli(self, provider_id, secrets, api_key=""):
        if provider_id not in {"codex", "cursor", "kiro"}:
            raise RuntimeError("Unknown CLI provider.")
        if provider_id == "kiro":
            if api_key:
                secrets.set("kiro-api-key", api_key)
            if not secrets.get("kiro-api-key"):
                raise RuntimeError("Kiro headless mode requires a KIRO_API_KEY. Create one in your Kiro account; usage is deducted from eligible Kiro subscription credits.")
        self.profiles[provider_id] = {"enabled": True, "model": "default"}
        self.settings["active_provider"] = provider_id
        self.save()

    def build(self, secrets):
        provider_id = self.active_id
        profile = self.profiles.get(provider_id, {})
        if not profile.get("enabled"):
            raise RuntimeError("No active provider. Configure one in AI provider settings.")
        if provider_id == "ollama":
            return OllamaProvider(profile.get("base_url", DEFAULT_OLLAMA_URL))
        if provider_id == "openai-compatible":
            key = secrets.get(provider_id)
            if not key:
                raise RuntimeError("API key not found in the OS keyring. Re-enter it in provider settings.")
            return OpenAICompatibleProvider(profile["base_url"], key)
        if provider_id == "codex":
            return CodexProvider()
        if provider_id == "cursor":
            return CursorProvider()
        if provider_id == "kiro":
            return KiroProvider(secrets.get("kiro-api-key"))
        raise RuntimeError(f"Unsupported provider: {provider_id}")

    def model(self):
        return self.profiles.get(self.active_id, {}).get("model", "")

    def set_model(self, model):
        if self.active_id:
            self.profiles[self.active_id]["model"] = model
            self.save()

    def set_daily_limit(self, enabled, tokens):
        self.settings["limits"][self.active_id] = {
            "enabled": bool(enabled), "daily_tokens": max(0, int(tokens))
        }
        self.save()

    def daily_limit(self):
        return self.settings["limits"].get(self.active_id, {"enabled": False, "daily_tokens": 0})
