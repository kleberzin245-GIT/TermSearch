"""Testes da interpretação de sites e buscas."""

from __future__ import annotations

import unittest

from termsearch_core.sites import (
    Target,
    build_search_url,
    canonical_web_url,
    fold,
    is_local_url,
    is_search_url,
    label,
    matches,
    normalize_command,
    parse_target,
    resolve,
    search_query,
    valid_alias,
    valid_hostname,
)


class ParseTargetTests(unittest.TestCase):
    def test_domain_gets_https(self):
        self.assertEqual(
            parse_target("youtube.com"),
            Target(url="https://youtube.com"),
        )

    def test_single_word_autocompletes_com(self):
        target = parse_target("youtube")
        self.assertIsNotNone(target)
        self.assertEqual(target.url, "https://youtube.com")
        self.assertTrue(target.autocompletado)

    def test_explicit_url_preserved(self):
        target = parse_target("http://example.com/a?b=1#c")
        self.assertEqual(target, Target(url="http://example.com/a?b=1#c"))

    def test_localhost_and_ports(self):
        self.assertEqual(
            parse_target("localhost:3000"),
            Target(url="http://localhost:3000"),
        )
        self.assertEqual(
            parse_target("127.0.0.1:8080/x"),
            Target(url="http://127.0.0.1:8080/x"),
        )

    def test_invalid_inputs(self):
        for value in (
            "",
            "bom dia",
            "javascript:alert(1)",
            "file:///etc/passwd",
            "data:text/plain,abc",
            "mailto:a@b.com",
            "999.999.999.999",
            "example.com:99999",
            "foo.c",
            "-x.com",
            "http:example.com",
            "https://",
            "exa mple.com",
        ):
            with self.subTest(value=value):
                self.assertIsNone(parse_target(value))

    def test_idn_domain(self):
        target = parse_target("bücher.de")
        self.assertIsNotNone(target)
        self.assertEqual(target.url, "https://bücher.de")

    def test_protocol_relative_url(self):
        self.assertEqual(
            parse_target("//example.com/x"),
            Target(url="https://example.com/x"),
        )

    def test_credentials_and_control_characters_are_rejected(self):
        for value in (
            "https://user:senha@example.com/",
            "https://user@example.com/",
            "https://example.com/\x1b[31m",
            "https://example.com/\x7f",
            "https://example.com/\x9b",
        ):
            with self.subTest(value=value):
                self.assertIsNone(parse_target(value))
                self.assertIsNone(canonical_web_url(value))

    def test_resolve_shortcut(self):
        target = resolve("yt", {"yt": "https://youtube.com"})
        self.assertIsNotNone(target)
        self.assertEqual(target.url, "https://youtube.com")
        self.assertEqual(target.atalho, "yt")

    def test_resolve_falls_back_to_site(self):
        self.assertEqual(
            resolve("example.com", {}),
            Target(url="https://example.com"),
        )


class HostnameTests(unittest.TestCase):
    def test_valid_hosts(self):
        for host in ("example.com", "localhost", "127.0.0.1", "bücher.de"):
            with self.subTest(host=host):
                self.assertTrue(valid_hostname(host))

    def test_invalid_hosts(self):
        for host in ("", "foo", "foo.c", "a..b", "-a.com", "a-.com", "a_b.com"):
            with self.subTest(host=host):
                self.assertFalse(valid_hostname(host))

    def test_shortcut_format(self):
        self.assertTrue(valid_alias("yt"))
        self.assertTrue(valid_alias("noticias-2"))
        self.assertFalse(valid_alias("-yt"))
        self.assertFalse(valid_alias("a" * 21))
        self.assertFalse(valid_alias("com espaço"))


class SearchTests(unittest.TestCase):
    def test_google_search_url(self):
        self.assertEqual(
            build_search_url("python asyncio", "google"),
            "https://www.google.com/search?q=python+asyncio",
        )

    def test_duckduckgo_search_url(self):
        self.assertEqual(
            build_search_url("olá mundo", "duckduckgo"),
            "https://duckduckgo.com/?q=ol%C3%A1+mundo",
        )

    def test_empty_query(self):
        self.assertIsNone(build_search_url("   "))

    def test_extract_google_query(self):
        url = "https://www.google.com/search?q=python+asyncio"
        self.assertEqual(search_query(url), "python asyncio")
        self.assertEqual(label(url), "Pesquisa: python asyncio")
        self.assertTrue(is_search_url(url))

    def test_extract_duckduckgo_query(self):
        url = "https://duckduckgo.com/?q=teste"
        self.assertEqual(search_query(url), "teste")

    def test_non_search_url(self):
        self.assertIsNone(search_query("https://example.com/search?q=x"))
        self.assertFalse(is_search_url("https://example.com"))

    def test_percent_decoded_controls_are_sanitized(self):
        google = "https://www.google.com/search?q="
        self.assertEqual(search_query(google + "python+%1b%5B31m"), "python")
        self.assertEqual(search_query(google + "py%0athon"), "py thon")
        self.assertEqual(
            search_query(google + "%E2%80%AEabc"),
            "abc",
        )
        label_text = label(google + "python+%1b%5B31m")
        self.assertEqual(label_text, "Pesquisa: python")
        self.assertNotIn("\x1b", label_text)


class LabelTests(unittest.TestCase):
    def test_strips_www_and_trailing_slash(self):
        self.assertEqual(label("https://www.youtube.com/"), "youtube.com")

    def test_keeps_path_and_query(self):
        self.assertEqual(
            label("https://example.com/a/b?x=1"),
            "example.com/a/b?x=1",
        )

    def test_hides_credentials(self):
        self.assertEqual(
            label("https://user:senha@example.com/"),
            "example.com",
        )

    def test_keeps_non_default_port(self):
        self.assertEqual(
            label("http://localhost:8000/"),
            "localhost:8000",
        )
        self.assertEqual(
            label("https://example.com:80/"),
            "example.com:80",
        )
        self.assertEqual(
            label("http://example.com:80/"),
            "example.com",
        )

    def test_direct_control_characters_are_not_displayed(self):
        text = label("https://example.com/\x1b[31m")
        self.assertNotIn("\x1b", text)
        self.assertEqual(text, "example.com/")


class TextHelpersTests(unittest.TestCase):
    def test_fold_and_normalize(self):
        self.assertEqual(fold("Histórico"), "historico")
        self.assertEqual(normalize_command("--Histórico"), "historico")

    def test_matches_ignores_accents_and_order(self):
        self.assertTrue(matches("historico", "Histórico"))
        self.assertTrue(matches("python asyncio", "Asyncio com Python"))
        self.assertFalse(matches("rust", "Python"))

    def test_canonical_web_url_rejects_dangerous_schemes(self):
        self.assertEqual(
            canonical_web_url("youtube.com"), "https://youtube.com"
        )
        self.assertIsNone(canonical_web_url("javascript:alert(1)"))

    def test_local_url_detection(self):
        self.assertTrue(is_local_url("http://localhost:3000"))
        self.assertTrue(is_local_url("http://192.168.0.10"))
        self.assertFalse(is_local_url("https://youtube.com"))


if __name__ == "__main__":
    unittest.main()
