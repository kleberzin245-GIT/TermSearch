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
from termsearch_core.menu import _completion_candidates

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

    def test_suggested_aliases_from_history(self):
        helper = self.make()
        for _ in range(3):
            append_history(helper.app.data, "https://g1.globo.com", "G1")
        for _ in range(2):
            append_history(helper.app.data, "https://exemplo.com", "Exemplo")
        helper.stream.seek(0)
        helper.stream.truncate(0)
        self.assertEqual(dispatch(helper.app, ["atalhos", "sugeridos"]), 0)
        output = helper.output()
        self.assertIn("ATALHOS SUGERIDOS", output)
        self.assertIn("g1", output)
        self.assertIn("3x", output)
        self.assertNotIn("exemplo.com", output)

    def test_suggested_alias_avoids_taken_name(self):
        helper = self.make()
        dispatch(helper.app, ["atalhos", "add", "g1", "outro.site"])
        for _ in range(3):
            append_history(helper.app.data, "https://g1.globo.com", "G1")
        helper.stream.seek(0)
        helper.stream.truncate(0)
        self.assertEqual(dispatch(helper.app, ["atalhos", "sugeridos"]), 0)
        self.assertIn("g12", helper.output())

    def test_suggested_aliases_empty(self):
        helper = self.make()
        self.assertEqual(dispatch(helper.app, ["atalhos", "sugeridos"]), 0)
        self.assertIn("Nenhuma sugestão", helper.output())

    def test_backup_copies_data_file(self):
        helper = self.make()
        self.assertEqual(dispatch(helper.app, ["backup"]), 0)
        backups = list((helper.app.store.path.parent / "backups").glob("*.json"))
        self.assertEqual(len(backups), 1)
        self.assertIn("historico", backups[0].read_text(encoding="utf-8"))

    def test_stats_shows_counts_and_top(self):
        helper = self.make()
        for _ in range(3):
            append_history(helper.app.data, "https://python.org", "python.org")
        append_search(helper.app.data, "python asyncio")
        helper.stream.seek(0)
        helper.stream.truncate(0)
        self.assertEqual(dispatch(helper.app, ["stats"]), 0)
        output = helper.output()
        self.assertIn("ESTATÍSTICAS", output)
        self.assertIn("python.org", output)
        self.assertIn("3x", output)
        self.assertIn("Pesquisas", output)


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

    def test_invalid_single_noninteractive_searches_phrase(self):
        helper = self.make()
        self.assertEqual(dispatch(helper.app, ["bom dia"]), 0)
        self.assertEqual(
            helper.browser.urls,
            ["https://www.google.com/search?q=bom+dia"],
        )
        self.assertIn("Pesquisando no Google", helper.output())

    def test_unknown_single_word_searches_instead_of_autocompleting(self):
        helper = self.make()
        self.assertEqual(dispatch(helper.app, ["python"]), 0)
        self.assertEqual(
            helper.browser.urls,
            ["https://www.google.com/search?q=python"],
        )

    def test_typo_shortcut_suggests_and_opens_site(self):
        helper = self.make()
        self.assertEqual(dispatch(helper.app, ["gihtub"]), 0)
        self.assertEqual(helper.browser.urls, ["https://github.com"])
        self.assertIn("Você quis dizer", helper.output())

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


class SearchPrefixCommandTests(CommandTestCase):
    def test_builtin_prefix_opens_named_engine(self):
        helper = self.make()
        self.assertEqual(dispatch(helper.app, ["yt:", "lofi"]), 0)
        self.assertEqual(
            helper.browser.urls,
            ["https://www.youtube.com/results?search_query=lofi"],
        )
        self.assertIn("Pesquisando no YouTube", helper.output())

    def test_prefix_can_be_attached_to_query(self):
        helper = self.make()
        self.assertEqual(dispatch(helper.app, ["gh:termsearch"]), 0)
        self.assertEqual(
            helper.browser.urls,
            ["https://github.com/search?q=termsearch"],
        )

    def test_custom_search_engine_is_saved_and_used(self):
        helper = self.make()
        template = "https://stackoverflow.com/search?q={q}"
        self.assertEqual(
            dispatch(helper.app, ["motores", "add", "so", template]), 0
        )
        self.assertEqual(
            helper.app.data["config"]["motores_customizados"]["so"]["url"],
            template,
        )
        self.assertEqual(dispatch(helper.app, ["so:", "erro x"]), 0)
        self.assertEqual(
            helper.browser.urls[-1],
            "https://stackoverflow.com/search?q=erro+x",
        )
        self.assertIn("Pesquisando no Stack Overflow", helper.output())

    def test_custom_engine_rejects_unsafe_template(self):
        helper = self.make()
        self.assertEqual(
            dispatch(
                helper.app,
                ["motores", "add", "bad", "javascript:alert({q})"],
            ),
            2,
        )
        self.assertNotIn("bad", helper.app.data["config"]["motores_customizados"])


class FindCommandTests(CommandTestCase):
    def test_global_search_lists_types_and_does_not_open_browser(self):
        data = self.data_with_recent("https://youtube.com")
        data["favoritos"].append(
            {
                "url": "https://github.com",
                "rotulo": "GitHub",
                "data": "2026-12-01T10:00:00",
            }
        )
        append_search(data, "python asyncio")
        helper = self.make(data=data)
        self.assertEqual(dispatch(helper.app, ["buscar", "python"]), 0)
        output = helper.output()
        self.assertIn("BUSCA LOCAL", output)
        self.assertIn("python asyncio", output)
        self.assertIn("pesquisa", output)
        self.assertFalse(helper.browser.urls)

    def test_global_search_finds_shortcut_and_history(self):
        data = self.data_with_recent("https://youtube.com")
        helper = self.make(data=data)
        self.assertEqual(dispatch(helper.app, ["buscar", "yt"]), 0)
        output = helper.output()
        self.assertIn("atalho", output)
        self.assertIn("youtube.com", output)

    def test_global_search_without_results_suggests_web_search(self):
        helper = self.make()
        self.assertEqual(dispatch(helper.app, ["buscar", "assunto-inexistente"]), 0)
        self.assertIn("Nada encontrado", helper.output())
        self.assertIn("termsearch pesquisar", helper.output())

    def test_global_search_requires_term(self):
        helper = self.make()
        self.assertEqual(dispatch(helper.app, ["buscar"]), 2)
        self.assertIn("Diga o que buscar", helper.output())


class ThemeConfigTests(CommandTestCase):
    def test_theme_and_animations_are_persisted(self):
        helper = self.make()
        self.assertEqual(dispatch(helper.app, ["config", "tema", "neon"]), 0)
        self.assertEqual(helper.app.data["config"]["tema"], "neon")
        self.assertEqual(helper.app.ui.theme, "neon")
        self.assertEqual(dispatch(helper.app, ["config", "animacoes", "off"]), 0)
        self.assertEqual(helper.app.data["config"]["animacoes"], "off")
        saved = helper.store.load().data
        self.assertEqual(saved["config"]["tema"], "neon")
        self.assertEqual(saved["config"]["animacoes"], "off")

    def test_unknown_theme_is_rejected(self):
        helper = self.make()
        self.assertEqual(dispatch(helper.app, ["config", "tema", "xpto"]), 2)
        self.assertEqual(
            helper.app.data["config"]["tema"],
            default_data()["config"]["tema"],
        )


class AutocompleteTests(CommandTestCase):
    def test_candidates_include_commands_shortcuts_prefixes_and_history(self):
        data = self.data_with_recent("https://youtube.com")
        helper = self.make(data=data)
        candidates = _completion_candidates(helper.app)
        self.assertIn("historico", candidates)
        self.assertIn("gh", candidates)
        self.assertIn("yt:", candidates)
        self.assertIn("https://youtube.com", candidates)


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
        self.assertIn("2.1.0", output)

    def test_version(self):
        helper = self.make()
        self.assertEqual(dispatch(helper.app, ["--version"]), 0)
        self.assertIn("TermSearch 2.1.0", helper.output())


if __name__ == "__main__":
    unittest.main()
