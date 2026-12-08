"""Testes de persistência, validação e datas."""

from __future__ import annotations

import json
import os
import stat
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from termsearch_core.constants import MAX_HISTORY
from termsearch_core.data import (
    DataStore,
    append_history,
    append_search,
    default_data,
    default_data_dir,
    format_date,
    latest_site,
    pretty_path,
    sanitize_data,
    unique_recent,
    unique_searches,
)


class DataStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "data.json"
        self.store = DataStore(self.path)

    def tearDown(self):
        self.temp.cleanup()

    def test_missing_file_returns_defaults(self):
        result = self.store.load()
        self.assertEqual(result.data, default_data())
        self.assertIsNone(result.warning)

    def test_save_and_load_roundtrip(self):
        data = default_data()
        append_history(data, "https://youtube.com")
        self.store.save(data)
        loaded = self.store.load()
        self.assertEqual(loaded.data["historico"][0]["url"], "https://youtube.com")
        self.assertIsNone(loaded.warning)

    def test_file_permissions_are_restricted(self):
        if os.name == "nt":
            self.skipTest("permissões POSIX não se aplicam ao Windows")
        self.store.save(default_data())
        mode = stat.S_IMODE(self.path.stat().st_mode)
        self.assertEqual(mode, 0o600)

    def test_corrupt_file_is_backed_up(self):
        self.path.write_text("{isso não é json", encoding="utf-8")
        result = self.store.load()
        self.assertIn("corrompido", result.warning or "")
        self.assertEqual(result.data["historico"], [])
        backups = list(self.path.parent.glob("data.json.corrupt-*.bak"))
        self.assertEqual(len(backups), 1)
        self.assertIn("não é json", backups[0].read_text(encoding="utf-8"))

    def test_non_object_json_is_treated_as_corrupt(self):
        self.path.write_text("[]", encoding="utf-8")
        result = self.store.load()
        self.assertIsNotNone(result.warning)
        self.assertEqual(result.data, default_data())
        self.assertTrue(list(self.path.parent.glob("*.bak")))

    def test_unknown_keys_are_preserved(self):
        self.path.write_text(
            json.dumps({"futuro": {"x": 1}, "historico": []}),
            encoding="utf-8",
        )
        result = self.store.load()
        self.assertEqual(result.data["futuro"], {"x": 1})


class SanitizeTests(unittest.TestCase):
    def test_invalid_entries_are_discarded(self):
        raw = {
            "historico": [
                {"url": "https://youtube.com"},
                {"url": "javascript:alert(1)"},
                "lixo",
                {"rotulo": "sem url"},
            ],
            "favoritos": [
                {"url": "https://github.com", "rotulo": "github"},
                {"url": "https://github.com", "rotulo": "duplicado"},
            ],
        }
        data = sanitize_data(raw)
        self.assertEqual(len(data["historico"]), 1)
        self.assertEqual(data["historico"][0]["rotulo"], "youtube.com")
        self.assertEqual(len(data["favoritos"]), 1)

    def test_shortcuts_missing_and_empty(self):
        self.assertEqual(
            sanitize_data({})["atalhos"],
            default_data()["atalhos"],
        )
        self.assertEqual(sanitize_data({"atalhos": {}})["atalhos"], {})

    def test_invalid_shortcuts_are_removed(self):
        data = sanitize_data(
            {
                "atalhos": {
                    "ok": "youtube.com",
                    "ruim": "javascript:alert(1)",
                    "-x": "example.com",
                }
            }
        )
        self.assertEqual(data["atalhos"], {"ok": "https://youtube.com"})

    def test_config_validation(self):
        data = sanitize_data(
            {
                "config": {
                    "navegador": "firefox",
                    "motor_busca": "inexistente",
                    "extra": True,
                }
            }
        )
        self.assertEqual(data["config"]["navegador"], "firefox")
        self.assertEqual(data["config"]["motor_busca"], "google")
        self.assertTrue(data["config"]["extra"])

    def test_custom_search_engines_are_validated(self):
        data = sanitize_data(
            {
                "config": {
                    "motores_customizados": {
                        "so": {
                            "nome": "Stack Overflow",
                            "url": "https://stackoverflow.com/search?q={q}",
                        },
                        "bad": "javascript:alert({q})",
                        "bad2": "https://example.com/search?q={q}&x={q}",
                    }
                }
            }
        )
        self.assertEqual(
            data["config"]["motores_customizados"],
            {
                "so": {
                    "nome": "Stack Overflow",
                    "url": "https://stackoverflow.com/search?q={q}",
                }
            },
        )

    def test_search_history_accepts_legacy_strings(self):
        data = sanitize_data({"pesquisas": ["python", {"texto": "asyncio"}]})
        self.assertEqual(
            [item["texto"] for item in data["pesquisas"]],
            ["python", "asyncio"],
        )

    def test_reserved_shortcuts_are_removed(self):
        data = sanitize_data(
            {
                "atalhos": {
                    "q": "https://exemplo.com",
                    "help": "https://exemplo.com",
                    "tela": "https://exemplo.com",
                    "ok": "https://exemplo.com",
                }
            }
        )
        self.assertEqual(data["atalhos"], {"ok": "https://exemplo.com"})

    def test_control_characters_are_removed_from_labels_and_searches(self):
        data = sanitize_data(
            {
                "historico": [
                    {
                        "url": "https://youtube.com",
                        "rotulo": "you\ntube\x1b[31m.com",
                    }
                ],
                "pesquisas": [{"texto": "py\nthon\x1b[0m"}],
            }
        )
        self.assertEqual(data["historico"][0]["rotulo"], "you tube.com")
        self.assertEqual(data["pesquisas"][0]["texto"], "py thon")
        self.assertNotIn("\x1b", data["historico"][0]["rotulo"])
        self.assertNotIn("\n", data["historico"][0]["rotulo"])


class HistoryTests(unittest.TestCase):
    def test_history_is_limited(self):
        data = default_data()
        for index in range(MAX_HISTORY + 5):
            append_history(data, f"https://example.com/{index}")
        self.assertEqual(len(data["historico"]), MAX_HISTORY)
        self.assertTrue(data["historico"][-1]["url"].endswith("/504"))

    def test_custom_history_label_is_sanitized(self):
        data = default_data()
        append_history(data, "https://example.com", "you\ntube\x1b[31m")
        self.assertEqual(data["historico"][0]["rotulo"], "you tube")

    def test_unique_recent_order_and_deduplication(self):
        data = default_data()
        for url in ("https://a.com", "https://b.com", "https://a.com"):
            append_history(data, url)
        recent = unique_recent(data["historico"])
        self.assertEqual(
            [item["url"] for item in recent],
            ["https://a.com", "https://b.com"],
        )

    def test_exclude_searches(self):
        data = default_data()
        append_history(data, "https://youtube.com")
        append_history(data, "https://www.google.com/search?q=teste")
        recent = unique_recent(data["historico"], exclude_searches=True)
        self.assertEqual([item["url"] for item in recent], ["https://youtube.com"])

    def test_append_search_deduplicates_query(self):
        data = default_data()
        append_search(data, "Python")
        append_search(data, "python")
        self.assertEqual(len(data["pesquisas"]), 1)
        self.assertEqual(unique_searches(data["pesquisas"])[0]["texto"], "python")
        self.assertEqual(data["pesquisas"][0]["frequencia"], 2)

    def test_history_tracks_frequency(self):
        data = default_data()
        append_history(data, "https://youtube.com")
        append_history(data, "https://youtube.com")
        self.assertEqual(data["historico"][-1]["frequencia"], 2)

    def test_legacy_search_entries_receive_frequency(self):
        data = sanitize_data({"pesquisas": ["python"]})
        self.assertEqual(data["pesquisas"][0]["frequencia"], 1)

    def test_append_search_accepts_legacy_strings(self):
        data = default_data()
        data["pesquisas"] = ["python"]
        append_search(data, "asyncio")
        self.assertEqual(
            [item["texto"] for item in data["pesquisas"]],
            ["python", "asyncio"],
        )

    def test_latest_site_skips_any_number_of_searches(self):
        data = default_data()
        append_history(data, "https://youtube.com")
        for index in range(60):
            append_history(
                data, f"https://www.google.com/search?q=consulta+{index}"
            )
        self.assertEqual(latest_site(data)["url"], "https://youtube.com")


class DateTests(unittest.TestCase):
    def test_relative_dates(self):
        now = datetime(2026, 12, 7, 12, 0, 0)
        cases = [
            (now - timedelta(seconds=20), "agora"),
            (now - timedelta(minutes=30), "há 30 min"),
            (now - timedelta(hours=3), "hoje 09:00"),
            (now - timedelta(days=1, hours=2), "ontem 10:00"),
            (datetime(2026, 1, 2, 10, 0), "02/01"),
            (datetime(2025, 1, 2, 10, 0), "02/01/2025"),
        ]
        for moment, expected in cases:
            with self.subTest(expected=expected):
                self.assertEqual(
                    format_date(moment.isoformat(), now=now), expected
                )

    def test_invalid_date_is_empty(self):
        self.assertEqual(format_date("não é data"), "")
        self.assertEqual(format_date(""), "")

    def test_future_date_is_safe(self):
        now = datetime(2026, 12, 7, 12, 0, 0)
        self.assertEqual(
            format_date(
                (now + timedelta(days=1)).isoformat(), now=now
            ),
            "08/12/2026",
        )

    def test_extreme_timezones_do_not_raise(self):
        for value in (
            "0001-01-01T00:00:00+14:00",
            "9999-12-31T23:59:59-12:00",
            "0001-01-01T00:00:00",
            "9999-12-31T23:59:59",
        ):
            with self.subTest(value=value):
                self.assertIsInstance(format_date(value), str)


class MigrationTests(unittest.TestCase):
    def test_original_data_format_is_migrated(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "data.json"
            path.write_text(
                json.dumps(
                    {
                        "historico": [
                            {
                                "url": "https://youtube.com",
                                "rotulo": "YouTube",
                                "data": "2026-12-01T10:00:00",
                            }
                        ],
                        "favoritos": [
                            {
                                "url": "https://github.com",
                                "rotulo": "GitHub",
                                "data": "2026-12-02T10:00:00",
                            }
                        ],
                        "atalhos": {
                            "yt": "youtube.com",
                            "docs": "https://docs.python.org",
                        },
                        "config": {"navegador": "firefox"},
                    }
                ),
                encoding="utf-8",
            )
            result = DataStore(path).load()

        self.assertIsNone(result.warning)
        data = result.data
        self.assertEqual(data["versao_dados"], 3)
        self.assertEqual(data["pesquisas"], [])
        self.assertEqual(data["historico"][0]["rotulo"], "YouTube")
        self.assertEqual(data["favoritos"][0]["url"], "https://github.com")
        self.assertEqual(data["atalhos"]["yt"], "https://youtube.com")
        self.assertEqual(
            data["atalhos"]["docs"], "https://docs.python.org"
        )
        self.assertEqual(data["config"]["navegador"], "firefox")
        self.assertEqual(data["config"]["motor_busca"], "google")


class PrettyPathTests(unittest.TestCase):
    def test_home_prefix_is_abbreviated(self):
        path = Path.home() / "meus-dados" / "data.json"
        self.assertEqual(pretty_path(path), str(Path("~/meus-dados/data.json")))

    def test_similar_prefix_is_not_abbreviated(self):
        home = Path.home()
        path = home.with_name(home.name + "2") / "data.json"
        self.assertEqual(pretty_path(path), str(path))


class DataDirTests(unittest.TestCase):
    def test_environment_override(self):
        path = default_data_dir({"TERMSEARCH_DATA_DIR": "~/meus-dados"})
        self.assertEqual(path, Path.home() / "meus-dados")

    def test_default_dir(self):
        self.assertEqual(default_data_dir({}), Path.home() / ".termsearch")


if __name__ == "__main__":
    unittest.main()
