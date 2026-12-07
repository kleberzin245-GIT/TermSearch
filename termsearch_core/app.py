"""Contexto compartilhado da aplicação."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from .browser import OpenResult
from .data import DataError, DataStore
from .ui import Console


class BrowserProtocol(Protocol):
    @property
    def display_name(self) -> str: ...

    def open(self, url: str) -> OpenResult: ...

    def network_available(self, timeout: float = 0.7) -> bool: ...

    def available(self, key: str | None = None) -> bool: ...

    def set_preference(self, preference: str) -> None: ...


@dataclass
class App:
    data: dict[str, Any]
    store: DataStore
    ui: Console
    browser: BrowserProtocol
    interactive: bool
    in_menu: bool = False

    def save(self) -> bool:
        try:
            self.store.save(self.data)
            return True
        except DataError as exc:
            self.ui.error(str(exc))
            if self.in_menu:
                self.ui.hint("Seus dados continuam disponíveis nesta sessão.")
            else:
                self.ui.hint("As alterações não foram gravadas.")
            return False
