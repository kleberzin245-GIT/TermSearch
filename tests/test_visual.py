"""Testes das primitivas visuais: temas, cor, painéis, tabelas e spinner."""

from __future__ import annotations

import io
import unittest

from termsearch_core.ui import Console, display_width, truncate
from termsearch_core.visual import THEME_NAMES, normalize_theme


class TTYStringIO(io.StringIO):
    encoding = "utf-8"

    def isatty(self):
        return True


class ColorModeTests(unittest.TestCase):
    def test_truecolor_256_16_and_none(self):
        cases = [
            ({"TERM": "xterm", "COLORTERM": "truecolor"}, "truecolor"),
            ({"TERM": "xterm-256color"}, "256"),
            ({"TERM": "xterm"}, "16"),
            ({"TERM": "xterm", "NO_COLOR": ""}, "none"),
            ({"TERM": "dumb"}, "none"),
        ]
        for env, expected in cases:
            with self.subTest(env=env):
                console = Console(stream=TTYStringIO(), env=env)
                self.assertEqual(console.color_mode, expected)

    def test_pipe_disables_color_even_without_no_color(self):
        console = Console(stream=io.StringIO(), env={"TERM": "xterm"})
        self.assertEqual(console.color_mode, "none")
        self.assertFalse(console.color)
        self.assertFalse(console.unicode)

    def test_explicit_color_does_not_override_no_color(self):
        console = Console(
            stream=TTYStringIO(),
            color=True,
            env={"TERM": "xterm", "NO_COLOR": "1"},
        )
        self.assertEqual(console.color_mode, "none")

    def test_all_themes_emit_ansi_when_enabled(self):
        for theme in THEME_NAMES:
            with self.subTest(theme=theme):
                console = Console(
                    stream=TTYStringIO(),
                    color=True,
                    env={"TERM": "xterm", "COLORTERM": "truecolor"},
                    theme=theme,
                )
                styled = console.style("destaque", "accent", "bold")
                self.assertIn("\x1b[", styled)
                self.assertEqual(console.theme, theme)

    def test_theme_normalization(self):
        self.assertEqual(normalize_theme("dark"), "escuro")
        self.assertEqual(normalize_theme("CLARO"), "claro")
        self.assertEqual(normalize_theme("inexistente"), "escuro")


class PanelTableTests(unittest.TestCase):
    def _console(self, width: int = 60) -> tuple[Console, io.StringIO]:
        stream = TTYStringIO()
        console = Console(
            stream=stream,
            color=False,
            interactive=False,
            env={"TERM": "xterm"},
            width=width,
        )
        return console, stream

    def test_panel_has_title_in_border_and_aligned_edges(self):
        console, stream = self._console(48)
        console.panel("Título", ["ação", "日本語"], footer="rodapé")
        lines = stream.getvalue().splitlines()
        self.assertIn("TÍTULO", lines[0])
        widths = {display_width(line) for line in lines}
        self.assertEqual(len(widths), 1)
        self.assertIn("日本語", stream.getvalue())

    def test_table_aligns_and_handles_wide_characters(self):
        console, stream = self._console(40)
        console.table(
            ["Nome", "Largura"],
            [["ação", "2"], ["日本語", "6"]],
            align=["left", "right"],
        )
        lines = stream.getvalue().splitlines()
        self.assertTrue(all(display_width(line) <= 40 for line in lines))
        self.assertIn("日本語", stream.getvalue())

    def test_table_truncates_long_cells(self):
        console, stream = self._console(36)
        console.table(["Nome", "Destino"], [["x", "a" * 200]])
        self.assertIn("…", stream.getvalue())

    def test_list_item_long_meta_fits_width(self):
        console, stream = self._console(40)
        console.list_item("1", "Gato", meta="descrição muito longa " * 10)
        lines = stream.getvalue().splitlines()
        self.assertTrue(lines)
        self.assertTrue(all(display_width(line) <= 40 for line in lines))
        self.assertIn("…", stream.getvalue())

    def test_ascii_fallback_uses_no_unicode_borders(self):
        stream = io.StringIO()
        console = Console(
            stream=stream,
            color=False,
            env={"TERM": "dumb"},
            width=40,
        )
        console.panel("Título", ["ação"])
        console.table(["A", "B"], [["1", "2"]])
        output = stream.getvalue()
        self.assertNotIn("╭", output)
        self.assertNotIn("─", output)


class SpinnerTests(unittest.TestCase):
    def test_spinner_is_silent_in_pipe(self):
        stream = io.StringIO()
        console = Console(stream=stream, color=False, interactive=False)
        with console.spinner("Carregando…"):
            pass
        self.assertEqual(stream.getvalue(), "")

    def test_truncate_ignores_ansi(self):
        self.assertEqual(display_width("\x1b[31mGato\x1b[0m"), 4)
        self.assertEqual(truncate("\x1b[31mabcdef\x1b[0m", 4), "abc…")


if __name__ == "__main__":
    unittest.main()
