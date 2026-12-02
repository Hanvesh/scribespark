import unittest
from unittest.mock import Mock, patch

from core.providers.base import ProviderError
from core.providers.cli_provider import CodexProvider, CursorProvider, KiroProvider


class CLIProviderCommandTests(unittest.TestCase):
    def provider(self, cls):
        obj = cls.__new__(cls)
        obj.path = "/usr/bin/" + cls.executable
        obj.env_overrides = {}
        return obj

    def test_codex_uses_compatible_read_only_command(self):
        provider = self.provider(CodexProvider)
        self.assertEqual(
            provider.command("rewrite this", "default"),
            [
                "/usr/bin/codex", "exec", "--json", "--sandbox", "read-only",
                "--skip-git-repo-check", "rewrite this",
            ],
        )

    def test_codex_adds_custom_model_without_obsolete_approval_flag(self):
        args = self.provider(CodexProvider).command("rewrite this", "gpt-5")
        self.assertEqual(args[-3:], ["--model", "gpt-5", "rewrite this"])
        self.assertNotIn("--ask-for-approval", args)

    def test_codex_uses_login_status_for_connection_check(self):
        provider = self.provider(CodexProvider)
        self.assertEqual(provider.status_command(), ["/usr/bin/codex", "login", "status"])

    def test_cursor_uses_print_mode(self):
        args = self.provider(CursorProvider).command("rewrite this", "default")
        self.assertIn("-p", args)
        self.assertIn("--output-format", args)
        self.assertIn("rewrite this", args)

    def test_kiro_uses_headless_mode(self):
        args = self.provider(KiroProvider).command("rewrite this", "default")
        self.assertIn("--no-interactive", args)
        self.assertIn("--output-format", args)
        self.assertEqual(args[-1], "rewrite this")

    def test_codex_completed_agent_message_is_extracted(self):
        provider = self.provider(CodexProvider)
        text = provider._extract({"type": "item.completed", "item": {"type": "agent_message", "text": "Improved text"}})
        self.assertEqual(text, "Improved text")

    @patch("core.providers.cli_provider.subprocess.Popen")
    def test_codex_cli_error_output_is_reported(self, popen):
        provider = self.provider(CodexProvider)
        process = Mock()
        process.stdout = ["error: unexpected argument '--ask-for-approval' found\n"]
        process.wait.return_value = 2
        popen.return_value = process

        with self.assertRaisesRegex(ProviderError, "unexpected argument"):
            list(provider.stream("text", "Professional", "default", 100))


if __name__ == "__main__":
    unittest.main()
