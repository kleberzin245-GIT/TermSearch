"""Testes da camada visual e da degradação de terminal."""

from __future__ import annotations

import io
import os
import unittest
from unittest.mock import patch

from termsearch_core.ui import Console, display_width, truncate


class TTYStringIO(io.StringIO):
    encoding = "utf-8"

    def isatty(self):
        return True


class ConsoleTests(unittest.TestCase):
    def test_color_disabled_has_no_escape_codes(self):
        stream = io.StringIO()
        console = Console(stream=stream, color=False)
        console.success("ok")
        console.error("falha")
        console.banner()
        self.assertNotIn("\033", stream.getvalue())

    def test_color_enabled_has_escape_codes(self):
        stream = io.StringIO()
        console = Console(stream=stream, color=True)
        console.success("ok")
        self.assertIn("\033[", stream.getvalue())

    def test_no_color_environment_disables(self):
        stream = TTYStringIO()
        console = Console(stream=stream, env={"TERM": "xterm", "NO_COLOR": "1"})
        self.assertFalse(console.color)

    def test_empty_no_color_still_disables(self):
        stream = TTYStringIO()
        console = Console(stream=stream, env={"TERM": "xterm", "NO_COLOR": ""})
        self.assertFalse(console.color)

    def test_dumb_terminal_disables_color(self):
        stream = TTYStringIO()
        console = Console(stream=stream, env={"TERM": "dumb"})
        self.assertFalse(console.color)

    def test_tty_enables_color(self):
        stream = TTYStringIO()
        console = Console(stream=stream, env={"TERM": "xterm"})
        self.assertTrue(console.color)

    def test_banner_contains_name_and_version(self):
        stream = TTYStringIO()
        console = Console(stream=stream, color=False, env={"TERM": "xterm"})
        console.banner()
        output = stream.getvalue()
        self.assertIn("S E A R C H", output)
        self.assertIn("2.1.0", output)
        self.assertIn("Abra qualquer site", output)
        self.assertIn("[_][□][X]", output)
        self.assertIn(":3", output)

    def test_narrow_terminal_uses_compact_banner(self):
        stream = io.StringIO()
        console = Console(stream=stream, color=False)
        with patch(
            "termsearch_core.ui.shutil.get_terminal_size",
            return_value=os.terminal_size((40, 24)),
        ):
            console.banner()
        output = stream.getvalue()
        self.assertIn("TermSearch", output)
        self.assertNotIn("████", output)

    def test_list_item_renders_content(self):
        stream = TTYStringIO()
        console = Console(stream=stream, color=False, env={"TERM": "xterm"})
        console.list_item(1, "youtube.com", meta="agora", starred=True)
        output = stream.getvalue()
        self.assertIn("youtube.com", output)
        self.assertIn("agora", output)
        self.assertIn("★", output)

    def test_bullet_item_does_not_show_zero(self):
        stream = io.StringIO()
        console = Console(stream=stream, color=False)
        console.list_item(None, "youtube.com", bullet=True)
        self.assertNotIn("0", stream.getvalue())

    def test_list_item_meta_is_right_aligned(self):
        for number, bullet in ((1, False), (None, True)):
            with self.subTest(number=number, bullet=bullet):
                stream = io.StringIO()
                console = Console(stream=stream, color=False)
                with patch(
                    "termsearch_core.ui.shutil.get_terminal_size",
                    return_value=os.terminal_size((80, 24)),
                ):
                    console.list_item(
                        number,
                        "youtube.com",
                        meta="agora",
                        bullet=bullet,
                    )
                line = stream.getvalue().rstrip("\n")
                self.assertEqual(display_width(line), 78)

    def test_clear_only_when_interactive(self):
        stream = io.StringIO()
        Console(
            stream=stream,
            color=False,
            interactive=False,
            env={"TERM": "xterm"},
        ).clear()
        self.assertEqual(stream.getvalue(), "")
        interactive = io.StringIO()
        Console(
            stream=interactive,
            color=False,
            interactive=True,
            env={"TERM": "xterm"},
        ).clear()
        self.assertIn("\033[2J", interactive.getvalue())

    def test_dumb_terminal_does_not_use_ansi_clear(self):
        stream = io.StringIO()
        Console(
            stream=stream,
            color=False,
            interactive=True,
            env={"TERM": "dumb"},
        ).clear()
        self.assertEqual(stream.getvalue(), "")

    def test_dumb_terminal_uses_ascii_symbols(self):
        stream = TTYStringIO()
        console = Console(stream=stream, env={"TERM": "dumb"})
        self.assertFalse(console.unicode)
        self.assertEqual(console.symbol("★", "*"), "*")
        console.banner()
        console.compact_header()
        console.success("ok")
        console.error("falha")
        console.info("nota")
        console.list_item(1, "youtube.com", meta="agora", starred=True)
        console.alias_row("yt", "youtube.com")
        console.status_bar([("navegador", "padrão")])
        console.shortcuts_bar([("?", "ajuda")])
        console.rule()
        output = stream.getvalue()
        self.assertNotIn("████", output)
        self.assertIn("TermSearch", output)
        for symbol in "❯·─✔✘•●★→…":
            self.assertNotIn(symbol, output)

    def test_alias_row(self):
        stream = io.StringIO()
        Console(stream=stream, color=False).alias_row("yt", "youtube.com")
        self.assertIn("yt", stream.getvalue())
        self.assertIn("youtube.com", stream.getvalue())

    def test_help_row_long_command_wraps(self):
        stream = io.StringIO()
        console = Console(stream=stream, color=False)
        console.help_row(
            "termsearch config navegador chrome",
            "define o navegador",
        )
        self.assertIn("define o navegador", stream.getvalue())

    def test_long_hint_wraps_within_narrow_terminal(self):
        stream = io.StringIO()
        console = Console(stream=stream, color=False)
        with patch(
            "termsearch_core.ui.shutil.get_terminal_size",
            return_value=os.terminal_size((40, 24)),
        ):
            console.hint(
                "Use TERMSEARCH_DATA_DIR para escolher outra pasta. "
                "Favoritos e atalhos nunca são apagados por 'limpar'."
            )
        lines = stream.getvalue().splitlines()
        self.assertGreater(len(lines), 1)
        for line in lines:
            self.assertLessEqual(display_width(line), 40)

    def test_status_bar_wraps_within_narrow_terminal(self):
        stream = io.StringIO()
        console = Console(stream=stream, color=False)
        with patch(
            "termsearch_core.ui.shutil.get_terminal_size",
            return_value=os.terminal_size((40, 24)),
        ):
            console.status_bar(
                [
                    ("navegador", "navegador padrao do sistema"),
                    ("histórico", "123"),
                    ("favoritos", "45"),
                ]
            )
        output = stream.getvalue()
        self.assertIn("navegador", output)
        self.assertIn("favoritos", output)
        for line in output.splitlines():
            self.assertLessEqual(display_width(line), 40)

    def test_long_alias_and_setting_fit_narrow_terminal(self):
        stream = io.StringIO()
        console = Console(stream=stream, color=False)
        target = "https://exemplo.com/" + "a" * 80
        with patch(
            "termsearch_core.ui.shutil.get_terminal_size",
            return_value=os.terminal_size((40, 24)),
        ):
            console.alias_row("noticias", target)
            console.settings_row("Dados", "/caminho/" + "b" * 80)
        for line in stream.getvalue().splitlines():
            self.assertLessEqual(display_width(line), 40)


class TextTests(unittest.TestCase):
    def test_display_width(self):
        self.assertEqual(display_width("abc"), 3)
        self.assertEqual(display_width("日本"), 4)

    def test_truncate(self):
        self.assertEqual(truncate("youtube.com", 20), "youtube.com")
        result = truncate("youtube.com", 8)
        self.assertEqual(display_width(result), 8)
        self.assertTrue(result.endswith("…"))

    def test_truncate_custom_suffix(self):
        result = truncate("youtube.com", 8, suffix="...")
        self.assertEqual(result, "youtu...")


if __name__ == "__main__":
    unittest.main()
