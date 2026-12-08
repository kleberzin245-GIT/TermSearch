"""Testes de correspondência inteligente e ranking."""

from __future__ import annotations

import unittest
from datetime import datetime, timezone

from termsearch_core.smart_search import (
    fuzzy_score,
    interpret_input,
    rank_candidates,
)
from termsearch_core.constants import DEFAULT_SHORTCUTS
from termsearch_core.sites import parse_search_prefix


class InputInterpretationTests(unittest.TestCase):
    def test_known_site_and_typo(self) -> None:
        found = interpret_input("youtube", DEFAULT_SHORTCUTS)
        self.assertEqual(found.kind, "site")
        self.assertEqual(found.target.url, "https://youtube.com")
        typo = interpret_input("gihtub", DEFAULT_SHORTCUTS)
        self.assertEqual(typo.kind, "site")
        self.assertEqual(typo.target.url, "https://github.com")
        self.assertIn("Você quis dizer", typo.note)

    def test_common_word_becomes_search(self) -> None:
        found = interpret_input("python", DEFAULT_SHORTCUTS)
        self.assertEqual(found.kind, "search")
        self.assertEqual(found.query, "python")

    def test_phrase_becomes_search(self) -> None:
        found = interpret_input("python asyncio", DEFAULT_SHORTCUTS)
        self.assertEqual(found.kind, "search")

    def test_explicit_url_and_shortcut(self) -> None:
        self.assertEqual(
            interpret_input("https://example.com/x", DEFAULT_SHORTCUTS).kind,
            "site",
        )
        shortcut = interpret_input("yt", DEFAULT_SHORTCUTS)
        self.assertEqual(shortcut.target.url, "https://youtube.com")
        self.assertEqual(shortcut.target.atalho, "yt")


class FuzzyScoreTests(unittest.TestCase):
    def test_ignores_accents_and_case(self) -> None:
        self.assertEqual(fuzzy_score("historico", "Histórico"), 1.0)

    def test_prefix_substring_acronym_and_typo_match(self) -> None:
        self.assertGreater(fuzzy_score("git", "github"), 0.8)
        self.assertGreater(fuzzy_score("hub", "github"), 0.6)
        self.assertGreater(fuzzy_score("gh", "GitHub"), 0.6)
        self.assertGreater(fuzzy_score("gihtub", "github"), 0.6)

    def test_unrelated_candidate_has_no_score(self) -> None:
        self.assertEqual(fuzzy_score("python", "wikipedia"), 0.0)


class CandidateRankingTests(unittest.TestCase):
    def test_match_quality_precedes_frequency(self) -> None:
        candidates = [
            {"text": "python language", "frequency": 100},
            {"text": "python", "frequency": 1},
        ]
        ranked = rank_candidates("python", candidates)
        self.assertEqual(ranked[0]["text"], "python")

    def test_frequency_and_recency_break_equal_match_scores(self) -> None:
        now = datetime(2026, 1, 10, tzinfo=timezone.utc)
        candidates = [
            {
                "text": "Python",
                "frequency": 1,
                "last_used": "2026-01-01T00:00:00+00:00",
            },
            {
                "text": "python",
                "frequency": 3,
                "last_used": "2026-01-09T00:00:00+00:00",
            },
        ]
        ranked = rank_candidates("python", candidates, now=now)
        self.assertEqual(ranked[0]["frequency"], 3)

    def test_limit_does_not_mutate_input(self) -> None:
        candidates = [{"text": value} for value in ("python", "pythonic", "pythons")]
        original = list(candidates)
        self.assertEqual(len(rank_candidates("py", candidates, limit=2)), 2)
        self.assertEqual(candidates, original)


class SearchPrefixTests(unittest.TestCase):
    def test_builtin_prefix_and_spacing(self) -> None:
        found = parse_search_prefix("yt: lofi beats")
        self.assertIsNotNone(found)
        self.assertEqual(found.prefix, "yt")
        self.assertEqual(found.query, "lofi beats")
        self.assertEqual(found.name, "YouTube")
        self.assertIn("search_query=lofi+beats", found.url)

    def test_custom_prefix(self) -> None:
        found = parse_search_prefix(
            "so: erro x",
            {"so": "https://stackoverflow.com/search?q={q}"},
        )
        self.assertIsNotNone(found)
        self.assertEqual(found.prefix, "so")
        self.assertEqual(found.query, "erro x")
        self.assertEqual(
            found.url, "https://stackoverflow.com/search?q=erro+x"
        )

    def test_unknown_or_empty_prefix_is_not_a_search(self) -> None:
        self.assertIsNone(parse_search_prefix("wat: termo"))
        self.assertIsNone(parse_search_prefix("yt:"))


if __name__ == "__main__":
    unittest.main()
