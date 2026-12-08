"""Testes da CLI, do menu e do executável."""

from __future__ import annotations

import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from termsearch_core.cli import parse_global_options, run
from termsearch_core.data import DataStore, default_data

from tests.helpers import FakeBrowser


class CliTestCase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.store = DataStore(Path(self.temp.name) / "data.json")
        self.browser = FakeBrowser()
        self.stream = io.StringIO()

    def tearDown(self):
        self.temp.cleanup()

    def run_cli(self, argv, **kwargs):
        kwargs.setdefault("stream", self.stream)
        kwargs.setdefault("interactive", False)
        kwargs.setdefault("color", False)
        kwargs.setdefault("browser", self.browser)
        kwargs.setdefault("store", self.store)
        return run(argv, **kwargs)

    def output(self):
        return self.stream.getvalue()


class GlobalOptionsTests(unittest.TestCase):
    def test_no_color_and_version(self):
        options, tokens = parse_global_options(
            ["--no-color", "--version"]
        )
        self.assertTrue(options.no_color)
        self.assertTrue(options.show_version)
        self.assertEqual(tokens, [])

    def test_literal_separator(self):
        options, tokens = parse_global_options(
            ["pesquisar", "--", "--não-é-flag"]
        )
        self.assertEqual(tokens, ["pesquisar", "--não-é-flag"])

    def test_theme_and_animation_options(self):
        options, tokens = parse_global_options(
            ["--tema", "neon", "--sem-animacoes", "gh"]
        )
        self.assertEqual(options.theme, "neon")
        self.assertTrue(options.no_animations)
        self.assertEqual(tokens, ["gh"])


class CliTests(CliTestCase):
    def test_version(self):
        self.assertEqual(self.run_cli(["--version"]), 0)
        self.assertEqual(self.output().strip(), "TermSearch 2.1.0")

    def test_version_command(self):
        self.assertEqual(self.run_cli(["versao"]), 0)
        self.assertEqual(self.output().strip(), "TermSearch 2.1.0")

    def test_help_does_not_create_data_file(self):
        self.assertEqual(self.run_cli(["--help"]), 0)
        output = self.output()
        self.assertIn("ABRIR E PESQUISAR", output)
        self.assertIn("termsearch pesquisar", output)
        self.assertFalse(self.store.path.exists())

    def test_no_arguments_noninteractive_shows_help(self):
        self.assertEqual(self.run_cli([]), 0)
        self.assertIn("ABRIR E PESQUISAR", self.output())
        self.assertFalse(self.store.path.exists())

    def test_unknown_flag_returns_usage_error(self):
        self.assertEqual(self.run_cli(["--foo"]), 2)
        self.assertIn("Opção desconhecida", self.output())

    def test_open_site_and_persist(self):
        self.assertEqual(self.run_cli(["youtube.com"]), 0)
        self.assertEqual(self.browser.urls, ["https://youtube.com"])
        self.assertIn("aberto", self.output())
        saved = self.store.load().data
        self.assertEqual(saved["historico"][0]["url"], "https://youtube.com")

    def test_credentials_are_not_opened(self):
        self.assertEqual(
            self.run_cli(["https://user:senha@example.com/"]), 1
        )
        self.assertEqual(self.browser.urls, [])
        self.assertIn("não parece", self.output())

    def test_control_characters_are_not_opened(self):
        self.assertEqual(
            self.run_cli(["https://example.com/\x1b[31m"]), 1
        )
        self.assertEqual(self.browser.urls, [])
        self.assertNotIn("\x1b", self.output())
        self.assertIn("não parece", self.output())

    def test_no_color_overrides_forced_color(self):
        self.assertEqual(
            self.run_cli(["--no-color", "--version"], color=True), 0
        )
        self.assertNotIn("\033", self.output())

    def test_interactive_menu_quits(self):
        with patch("builtins.input", side_effect=["q"]):
            self.assertEqual(self.run_cli([], interactive=True), 0)
        output = self.output()
        self.assertIn("PRIMEIROS PASSOS", output)
        self.assertIn("Até logo", output)

    def test_interactive_menu_accepts_zero_to_quit(self):
        with patch("builtins.input", side_effect=["0"]):
            self.assertEqual(self.run_cli([], interactive=True), 0)
        output = self.output()
        self.assertIn("Até logo", output)
        self.assertNotIn("Números só funcionam", output)

    def test_interactive_menu_runs_command(self):
        with patch(
            "builtins.input",
            side_effect=["favoritar youtube.com", "q"],
        ):
            self.assertEqual(self.run_cli([], interactive=True), 0)
        self.assertEqual(
            self.store.load().data["favoritos"][0]["url"],
            "https://youtube.com",
        )

    def test_interactive_menu_help(self):
        with patch("builtins.input", side_effect=["?", "q"]):
            self.assertEqual(self.run_cli([], interactive=True), 0)
        self.assertIn("ABRIR E PESQUISAR", self.output())

    def test_interactive_menu_eof_exits_cleanly(self):
        with patch("builtins.input", side_effect=EOFError):
            self.assertEqual(self.run_cli([], interactive=True), 0)
        self.assertIn("Até logo", self.output())

    def test_interactive_menu_keyboard_interrupt_exits_cleanly(self):
        with patch("builtins.input", side_effect=KeyboardInterrupt):
            self.assertEqual(self.run_cli([], interactive=True), 0)
        self.assertIn("Até logo", self.output())

    def test_browser_preference_from_data(self):
        data = default_data()
        data["config"]["navegador"] = "firefox"
        self.store.save(data)
        self.assertEqual(self.run_cli(["youtube.com"]), 0)
        self.assertEqual(self.browser.urls, ["https://youtube.com"])

    def test_data_warning_is_shown(self):
        self.store.path.parent.mkdir(parents=True, exist_ok=True)
        self.store.path.write_text("{quebrado", encoding="utf-8")
        self.assertEqual(self.run_cli(["config"]), 0)
        self.assertIn("corrompido", self.output())
        self.assertTrue(list(self.store.path.parent.glob("*.bak")))


class ExecutableTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(__file__).resolve().parents[1]
        self.env = os.environ.copy()
        self.env["TERMSEARCH_DATA_DIR"] = self.temp.name
        self.env["TERM"] = "dumb"
        self.env["NO_COLOR"] = "1"

    def tearDown(self):
        self.temp.cleanup()

    def test_script_version(self):
        result = subprocess.run(
            [sys.executable, "termsearch.py", "--version"],
            cwd=self.root,
            env=self.env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("TermSearch 2.1.0", result.stdout)

    def test_module_version(self):
        result = subprocess.run(
            [sys.executable, "-m", "termsearch_core", "--version"],
            cwd=self.root,
            env=self.env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("TermSearch 2.1.0", result.stdout)

    def test_script_help(self):
        result = subprocess.run(
            [sys.executable, "termsearch.py", "--help"],
            cwd=self.root,
            env=self.env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("termsearch historico", result.stdout)


if __name__ == "__main__":
    unittest.main()
