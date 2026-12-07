"""Testes dos comandos e do roteamento."""

from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from termsearch_core.commands import dispatch
from termsearch_core.data import (
    append_history,
    append_search,
    default_data,
)

from tests.helpers import FakeApp, FakeBrowser


class CommandTestCase(unittest.TestCase):
    def make(self, **kwargs):
        helper = FakeApp(**kwargs)
        self.addCleanup(helper.cleanup)
        return helper

    def data_with_recent(self, *urls: str) -> dict:
        data = default_data()
        for url in urls:
            append_history(data, url)
        return data


class HistoryCommandTests(CommandTestCase):
    def test_empty_history(self):
        helper = self.make()
        self.assertEqual(dispatch(helper.app, ["historico"]), 0)
        self.assertIn("histórico está vazio", helper.output())

    def test_lists_and_filters(self):
        helper = self.make(
            data=self.data_with_recent(
                "https://youtube.com",
                "https://github.com",
                "https://youtube.com/watch?v=1",
            )
        )
        self.assertEqual(dispatch(helper.app, ["historico", "github"]), 0)
        output = helper.output()
        self.assertIn("github.com", output)
        self.assertNotIn("youtube.com", output)
        self.assertIn("1 resultado", output)

    def test_open_by_number(self):
        helper = self.make(
            data=self.data_with_recent(
                "https://youtube.com", "https://github.com"
            )
        )
        self.assertEqual(dispatch(helper.app, ["historico", "1"]), 0)
        self.assertEqual(helper.browser.urls, ["https://github.com"])
        saved = helper.store.load().data
        self.assertEqual(saved["historico"][-1]["url"], "https://github.com")

    def test_invalid_number(self):
        helper = self.make(data=self.data_with_recent("https://youtube.com"))
        self.assertEqual(dispatch(helper.app, ["historico", "9"]), 1)
        self.assertIn("não está no histórico", helper.output())


class FavoriteCommandTests(CommandTestCase):
    def test_add_list_and_remove(self):
        helper = self.make()
        self.assertEqual(dispatch(helper.app, ["favoritar", "youtube.com"]), 0)
        self.assertEqual(len(helper.app.data["favoritos"]), 1)
        helper.stream.seek(0)
        helper.stream.truncate(0)
        self.assertEqual(dispatch(helper.app, ["favoritos"]), 0)
        self.assertIn("youtube.com", helper.output())
        self.assertEqual(
            dispatch(helper.app, ["desfavoritar", "youtube.com"]), 0
        )
        self.assertEqual(helper.app.data["favoritos"], [])
        self.assertIn("removido", helper.output())

    def test_duplicate_is_not_added(self):
        helper = self.make()
        dispatch(helper.app, ["favoritar", "youtube.com"])
        dispatch(helper.app, ["favoritar", "https://youtube.com"])
        self.assertEqual(len(helper.app.data["favoritos"]), 1)
        self.assertIn("já está nos favoritos", helper.output())

    def test_favorite_latest_site_excludes_searches(self):
        helper = self.make(
            data=self.data_with_recent(
                "https://youtube.com",
                "https://www.google.com/search?q=teste",
            )
        )
        self.assertEqual(dispatch(helper.app, ["favoritar"]), 0)
        self.assertEqual(
            helper.app.data["favoritos"][0]["url"], "https://youtube.com"
        )

    def test_remove_by_number(self):
        helper = self.make()
        dispatch(helper.app, ["favoritar", "a.com", "b.com"])
        self.assertEqual(dispatch(helper.app, ["desfavoritar", "2"]), 0)
        self.assertEqual(
            [item["url"] for item in helper.app.data["favoritos"]],
            ["https://a.com"],
        )

    def test_favorite_with_invalid_entry_returns_error(self):
        helper = self.make()
        self.assertEqual(
            dispatch(helper.app, ["favoritar", "youtube.com", "bom dia"]), 1
        )
        self.assertEqual(len(helper.app.data["favoritos"]), 1)


class AliasCommandTests(CommandTestCase):
    def test_create_list_filter_and_remove(self):
        helper = self.make()
        self.assertEqual(
            dispatch(helper.app, ["atalhos", "add", "noticias", "g1.globo.com"]),
            0,
        )
        self.assertEqual(
            helper.app.data["atalhos"]["noticias"], "https://g1.globo.com"
        )
        helper.stream.seek(0)
        helper.stream.truncate(0)
        dispatch(helper.app, ["atalhos", "noticias"])
        self.assertIn("g1.globo.com", helper.output())
        self.assertNotIn("youtube.com", helper.output())
        self.assertEqual(
            dispatch(helper.app, ["atalhos", "remover", "noticias"]), 0
        )
        self.assertNotIn("noticias", helper.app.data["atalhos"])

    def test_reserved_name_is_rejected(self):
        helper = self.make()
        self.assertEqual(
            dispatch(helper.app, ["atalhos", "add", "config", "x.com"]), 2
        )
        self.assertNotIn("config", helper.app.data["atalhos"])
        self.assertIn("comando do TermSearch", helper.output())

    def test_menu_clear_name_is_reserved(self):
        helper = self.make()
        self.assertEqual(
            dispatch(helper.app, ["atalhos", "add", "tela", "x.com"]), 2
        )
        self.assertNotIn("tela", helper.app.data["atalhos"])

    def test_invalid_alias_and_site(self):
        helper = self.make()
        self.assertEqual(
            dispatch(helper.app, ["atalhos", "add", "com espaço", "x.com"]), 2
        )
        self.assertEqual(
            dispatch(helper.app, ["atalhos", "add", "ok", "bom dia"]), 1
        )

    def test_remove_missing_alias(self):
        helper = self.make()
        self.assertEqual(
            dispatch(helper.app, ["atalhos", "remover", "naoexiste"]), 1
        )


class ConfigCommandTests(CommandTestCase):
    def test_noninteractive_summary(self):
        helper = self.make()
        self.assertEqual(dispatch(helper.app, ["config"]), 0)
        self.assertIn("Navegador", helper.output())
        self.assertIn("Busca", helper.output())

    def test_noninteractive_browser_subcommand_shows_summary(self):
        helper = self.make()
        self.assertEqual(dispatch(helper.app, ["config", "navegador"]), 0)
        output = helper.output()
        self.assertIn("CONFIGURAÇÕES", output)
        self.assertNotIn("Outro (informar", output)

    def test_set_engine(self):
        helper = self.make()
        self.assertEqual(
            dispatch(helper.app, ["config", "busca", "duckduckgo"]), 0
        )
        self.assertEqual(
            helper.app.data["config"]["motor_busca"], "duckduckgo"
        )
        self.assertEqual(
            helper.store.load().data["config"]["motor_busca"], "duckduckgo"
        )

    def test_invalid_engine(self):
        helper = self.make()
        self.assertEqual(dispatch(helper.app, ["config", "busca", "bing"]), 2)

    def test_set_known_browser(self):
        helper = self.make()
        self.assertEqual(dispatch(helper.app, ["config", "firefox"]), 0)
        self.assertEqual(helper.app.data["config"]["navegador"], "firefox")
        self.assertEqual(helper.browser.preference, "firefox")

    def test_set_custom_browser_path(self):
        helper = self.make()
        executable = helper.directory / "navegador-fake"
        executable.write_text("#!/bin/sh\n", encoding="utf-8")
        executable.chmod(0o755)
        self.assertEqual(
            dispatch(
                helper.app,
                ["config", "navegador", f'"{executable}"'],
            ),
            0,
        )
        self.assertEqual(
            helper.app.data["config"]["navegador"], str(executable)
        )

    def test_custom_browser_requires_executable_permission(self):
        if os.name == "nt":
            self.skipTest("permissões POSIX não se aplicam ao Windows")
        helper = self.make()
        executable = helper.directory / "sem-permissao"
        executable.write_text("#!/bin/sh\n", encoding="utf-8")
        executable.chmod(0o644)
        if os.access(executable, os.X_OK):
            self.skipTest("o ambiente permite executar o arquivo mesmo sem +x")
        self.assertEqual(
            dispatch(helper.app, ["config", "navegador", str(executable)]), 1
        )
        self.assertEqual(
            helper.app.data["config"]["navegador"], "padrao"
        )
        self.assertIn("permissão", helper.output())


class ClearCommandTests(CommandTestCase):
    def test_clear_requires_confirmation_when_noninteractive(self):
        helper = self.make(data=self.data_with_recent("https://youtube.com"))
        self.assertEqual(dispatch(helper.app, ["limpar"]), 2)
        self.assertTrue(helper.app.data["historico"])
        self.assertIn("Confirmação", helper.output())

    def test_clear_with_force(self):
        data = self.data_with_recent("https://youtube.com")
        append_search(data, "teste")
        helper = self.make(data=data)
        self.assertEqual(dispatch(helper.app, ["limpar", "sim"]), 0)
        self.assertEqual(helper.app.data["historico"], [])
        self.assertEqual(helper.app.data["pesquisas"], [])
        self.assertIn("limpo", helper.output())

    def test_clear_keeps_favorites_and_aliases(self):
        data = self.data_with_recent("https://youtube.com")
        data["favoritos"] = [
            {"url": "https://github.com", "rotulo": "github.com", "data": ""}
        ]
        helper = self.make(data=data)
        dispatch(helper.app, ["limpar", "sim"])
        self.assertEqual(len(helper.app.data["favoritos"]), 1)
        self.assertTrue(helper.app.data["atalhos"])


class SearchCommandTests(CommandTestCase):
    def test_search_uses_configured_engine_and_records_history(self):
        data = default_data()
        data["config"]["motor_busca"] = "duckduckgo"
        helper = self.make(data=data)
        self.assertEqual(
            dispatch(helper.app, ["pesquisar", "python", "asyncio"]), 0
        )
        self.assertEqual(
            helper.browser.urls,
            ["https://duckduckgo.com/?q=python+asyncio"],
        )
        self.assertEqual(helper.app.data["pesquisas"][0]["texto"], "python asyncio")
        self.assertTrue(helper.app.data["historico"][0]["url"].startswith(
            "https://duckduckgo.com"
        ))

    def test_search_without_term_noninteractive(self):
        helper = self.make()
        self.assertEqual(dispatch(helper.app, ["pesquisar"]), 2)
        self.assertFalse(helper.browser.urls)

    def test_recent_searches_and_repeat(self):
        helper = self.make()
        dispatch(helper.app, ["pesquisar", "python"])
        helper.stream.seek(0)
        helper.stream.truncate(0)
        self.assertEqual(dispatch(helper.app, ["pesquisas"]), 0)
        self.assertIn("python", helper.output())
        self.assertEqual(dispatch(helper.app, ["pesquisas", "1"]), 0)
        self.assertEqual(
            helper.browser.urls[-1],
            "https://www.google.com/search?q=python",
        )

    def test_search_results_can_be_filtered(self):
        data = default_data()
        append_search(data, "python asyncio")
        append_search(data, "rust tokio")
        helper = self.make(data=data)
        dispatch(helper.app, ["pesquisas", "rust"])
        self.assertIn("rust tokio", helper.output())
        self.assertNotIn("python asyncio", helper.output())


class OpenEntriesTests(CommandTestCase):
    def test_single_site_opens(self):
        helper = self.make()
        self.assertEqual(dispatch(helper.app, ["youtube.com"]), 0)
        self.assertEqual(helper.browser.urls, ["https://youtube.com"])
        self.assertEqual(len(helper.app.data["historico"]), 1)

    def test_alias_opens_and_marks_shortcut(self):
        helper = self.make()
        self.assertEqual(dispatch(helper.app, ["yt"]), 0)
        self.assertEqual(helper.browser.urls, ["https://youtube.com"])
        self.assertIn("atalho", helper.output())

    def test_multiple_sites_open_without_duplicates(self):
        helper = self.make()
        self.assertEqual(
            dispatch(helper.app, ["youtube.com", "https://youtube.com"]), 0
        )
        self.assertEqual(helper.browser.urls, ["https://youtube.com"])

    def test_invalid_single_noninteractive(self):
        helper = self.make()
        self.assertEqual(dispatch(helper.app, ["bom dia"]), 1)
        self.assertFalse(helper.browser.urls)
        self.assertIn("termsearch pesquisar", helper.output())

    def test_invalid_single_interactive_accepts_search(self):
        helper = self.make(interactive=True)
        with patch("builtins.input", return_value="s"):
            self.assertEqual(dispatch(helper.app, ["bom dia"]), 0)
        self.assertTrue(helper.browser.urls[0].startswith(
            "https://www.google.com/search?q=bom+dia"
        ))

    def test_multiple_autocompleted_can_search_phrase(self):
        helper = self.make(interactive=True)
        with patch("builtins.input", return_value="2"):
            self.assertEqual(dispatch(helper.app, ["youtube", "github"]), 0)
        self.assertEqual(
            helper.browser.urls,
            ["https://www.google.com/search?q=youtube+github"],
        )

    def test_multiple_autocompleted_defaults_to_sites(self):
        helper = self.make(interactive=True)
        with patch("builtins.input", return_value=""):
            self.assertEqual(dispatch(helper.app, ["youtube", "github"]), 0)
        self.assertEqual(
            helper.browser.urls,
            ["https://youtube.com", "https://github.com"],
        )

    def test_browser_failure_returns_error(self):
        browser = FakeBrowser(ok=False)
        helper = self.make(browser=browser)
        self.assertEqual(dispatch(helper.app, ["youtube.com"]), 1)
        self.assertIn("Não consegui abrir", helper.output())

    def test_offline_warning_does_not_block(self):
        browser = FakeBrowser(online=False)
        helper = self.make(browser=browser, interactive=True)
        self.assertEqual(dispatch(helper.app, ["youtube.com"]), 0)
        self.assertIn("Sem conexão aparente", helper.output())


class DispatchTests(CommandTestCase):
    def test_unknown_flag(self):
        helper = self.make()
        self.assertEqual(dispatch(helper.app, ["--foo"]), 2)
        self.assertIn("Opção desconhecida", helper.output())

    def test_empty_dispatch(self):
        helper = self.make()
        self.assertEqual(dispatch(helper.app, []), 2)

    def test_help_contains_commands(self):
        helper = self.make()
        self.assertEqual(dispatch(helper.app, ["ajuda"]), 0)
        output = helper.output()
        self.assertIn("ABRIR E PESQUISAR", output)
        self.assertIn("TermSearch", output)
        self.assertIn("2.0.0", output)

    def test_version(self):
        helper = self.make()
        self.assertEqual(dispatch(helper.app, ["--version"]), 0)
        self.assertIn("TermSearch 2.0.0", helper.output())


if __name__ == "__main__":
    unittest.main()
