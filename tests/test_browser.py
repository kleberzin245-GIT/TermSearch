"""Testes da detecção e abertura de navegadores."""

from __future__ import annotations

import tempfile
import unittest
import webbrowser
from pathlib import Path
from unittest.mock import patch

from termsearch_core.browser import (
    BrowserLauncher,
    detached_options,
    known_browser_keys,
)


class RecordingPopen:
    def __init__(self):
        self.calls = []

    def __call__(self, command, **kwargs):
        self.calls.append((command, kwargs))
        return object()


class BrowserLauncherTests(unittest.TestCase):
    def test_default_linux_uses_xdg_open(self):
        popen = RecordingPopen()
        launcher = BrowserLauncher(
            "padrao",
            system="Linux",
            which=lambda name: "/usr/bin/xdg-open" if name == "xdg-open" else None,
            popen=popen,
            release="6.0",
        )
        result = launcher.open("https://example.com")
        self.assertTrue(result.ok)
        self.assertEqual(
            popen.calls[0][0],
            ["/usr/bin/xdg-open", "https://example.com"],
        )
        self.assertTrue(popen.calls[0][1]["start_new_session"])

    def test_known_browser_is_used(self):
        popen = RecordingPopen()
        launcher = BrowserLauncher(
            "chrome",
            system="Linux",
            which=lambda name: (
                "/usr/bin/google-chrome" if name == "google-chrome" else None
            ),
            popen=popen,
            release="6.0",
        )
        self.assertTrue(launcher.available())
        self.assertTrue(launcher.open("https://example.com").ok)
        self.assertEqual(
            popen.calls[0][0],
            ["/usr/bin/google-chrome", "https://example.com"],
        )

    def test_missing_browser_falls_back_with_warning(self):
        popen = RecordingPopen()
        opened = []
        launcher = BrowserLauncher(
            "chrome",
            system="Linux",
            which=lambda name: None,
            popen=popen,
            open_default=lambda url, **kwargs: opened.append(url) or True,
            release="6.0",
        )
        result = launcher.open("https://example.com")
        self.assertTrue(result.ok)
        self.assertTrue(result.usou_padrao)
        self.assertIn("Não encontrei", result.aviso or "")
        self.assertEqual(opened, ["https://example.com"])
        self.assertFalse(popen.calls)

    def test_custom_executable_path(self):
        with tempfile.TemporaryDirectory() as directory:
            executable = Path(directory) / "meu-navegador"
            executable.write_text("#!/bin/sh\n", encoding="utf-8")
            executable.chmod(0o755)
            popen = RecordingPopen()
            launcher = BrowserLauncher(
                str(executable),
                system="Linux",
                which=lambda name: None,
                popen=popen,
                release="6.0",
            )
            self.assertTrue(launcher.available())
            self.assertTrue(launcher.open("https://example.com").ok)
            self.assertEqual(
                popen.calls[0][0], [str(executable), "https://example.com"]
            )

    def test_default_falls_back_to_webbrowser(self):
        calls = []
        launcher = BrowserLauncher(
            "padrao",
            system="Linux",
            which=lambda name: None,
            popen=RecordingPopen(),
            open_default=lambda url, **kwargs: calls.append(url) or True,
            release="6.0",
        )
        result = launcher.open("https://example.com")
        self.assertTrue(result.ok)
        self.assertEqual(calls, ["https://example.com"])

    def test_default_failure_returns_error(self):
        launcher = BrowserLauncher(
            "padrao",
            system="Linux",
            which=lambda name: None,
            popen=RecordingPopen(),
            open_default=lambda url, **kwargs: False,
            release="6.0",
        )
        result = launcher.open("https://example.com")
        self.assertFalse(result.ok)
        self.assertIn("Não consegui", result.erro or "")

    def test_default_exceptions_are_reported(self):
        for error in (webbrowser.Error("falhou"), ValueError("inválido")):
            with self.subTest(error=type(error).__name__):
                def fail(*args, **kwargs):
                    raise error

                launcher = BrowserLauncher(
                    "padrao",
                    system="Linux",
                    which=lambda name: None,
                    popen=RecordingPopen(),
                    open_default=fail,
                    release="6.0",
                )
                result = launcher.open("https://example.com")
                self.assertFalse(result.ok)
                self.assertTrue(result.usou_padrao)
                self.assertIn("Não consegui", result.erro or "")

    def test_windows_known_path(self):
        with tempfile.TemporaryDirectory() as directory:
            chrome = (
                Path(directory)
                / "Google"
                / "Chrome"
                / "Application"
                / "chrome.exe"
            )
            chrome.parent.mkdir(parents=True)
            chrome.write_text("", encoding="utf-8")
            launcher = BrowserLauncher(
                "chrome",
                system="Windows",
                environ={"ProgramFiles": directory},
                which=lambda name: None,
                popen=RecordingPopen(),
            )
            self.assertEqual(launcher.command(), [str(chrome)])

    def test_set_preference(self):
        launcher = BrowserLauncher(system="Linux", which=lambda name: None)
        launcher.set_preference("firefox")
        self.assertEqual(launcher.preference, "firefox")
        launcher.set_preference("padrao")
        self.assertEqual(launcher.preference, "padrao")

    def test_empty_url(self):
        launcher = BrowserLauncher(system="Linux")
        self.assertFalse(launcher.open("").ok)


class NetworkTests(unittest.TestCase):
    def test_skip_environment(self):
        launcher = BrowserLauncher(
            environ={"TERMSEARCH_SKIP_NETWORK_CHECK": "1"}
        )
        with patch("termsearch_core.browser.socket.create_connection") as connect:
            self.assertTrue(launcher.network_available())
            connect.assert_not_called()

    def test_failure_is_memoized(self):
        launcher = BrowserLauncher(environ={})
        with patch(
            "termsearch_core.browser.socket.create_connection",
            side_effect=OSError("sem rede"),
        ) as connect:
            self.assertFalse(launcher.network_available())
            self.assertFalse(launcher.network_available())
            self.assertEqual(connect.call_count, 2)

    def test_success(self):
        class Connection:
            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        launcher = BrowserLauncher(environ={})
        with patch(
            "termsearch_core.browser.socket.create_connection",
            return_value=Connection(),
        ):
            self.assertTrue(launcher.network_available())


class OptionsTests(unittest.TestCase):
    def test_linux_detached_options(self):
        options = detached_options("Linux")
        self.assertTrue(options["start_new_session"])
        self.assertTrue(options["close_fds"])

    def test_windows_detached_options(self):
        options = detached_options("Windows")
        self.assertIn("creationflags", options)

    def test_known_keys_exclude_safari_on_linux(self):
        self.assertNotIn("safari", known_browser_keys("Linux"))
        self.assertIn("safari", known_browser_keys("Darwin"))
        self.assertIn("chrome", known_browser_keys("Linux"))


if __name__ == "__main__":
    unittest.main()
