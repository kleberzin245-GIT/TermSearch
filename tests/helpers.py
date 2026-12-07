"""Utilitários compartilhados pelos testes."""

from __future__ import annotations

import io
import tempfile
from pathlib import Path
from typing import Optional

from termsearch_core.app import App
from termsearch_core.browser import OpenResult
from termsearch_core.data import DataStore, default_data
from termsearch_core.ui import Console


class FakeBrowser:
    def __init__(
        self,
        *,
        ok: bool = True,
        available: bool = True,
        online: bool = True,
    ) -> None:
        self.ok = ok
        self.is_available = available
        self.online = online
        self.urls: list[str] = []
        self.preference = "padrao"
        self.display_name = "navegador de teste"
        self.warnings: list[str] = []

    def open(self, url: str) -> OpenResult:
        self.urls.append(url)
        return OpenResult(self.ok)

    def network_available(self, timeout: float = 0.7) -> bool:
        return self.online

    def available(self, key: Optional[str] = None) -> bool:
        return self.is_available

    def set_preference(self, preference: str) -> None:
        self.preference = preference


class FakeApp:
    def __init__(
        self,
        *,
        data: Optional[dict] = None,
        interactive: bool = False,
        browser: Optional[FakeBrowser] = None,
        directory: Optional[tempfile.TemporaryDirectory] = None,
    ) -> None:
        self._temp = directory or tempfile.TemporaryDirectory()
        self.directory = Path(self._temp.name)
        self.store = DataStore(self.directory / "data.json")
        self.browser = browser or FakeBrowser()
        self.stream = io.StringIO()
        self.ui = Console(
            stream=self.stream,
            color=False,
            interactive=interactive,
            env={"TERM": "xterm"},
        )
        self.app = App(
            data=data if data is not None else default_data(),
            store=self.store,
            ui=self.ui,
            browser=self.browser,
            interactive=interactive,
        )

    def output(self) -> str:
        return self.stream.getvalue()

    def cleanup(self) -> None:
        self._temp.cleanup()


def minimal_data(**overrides) -> dict:
    data = default_data()
    data.update(overrides)
    return data
