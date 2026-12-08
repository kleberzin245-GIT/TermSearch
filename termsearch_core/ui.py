"""Camada visual do TermSearch sobre as primitivas compartilhadas."""

from __future__ import annotations

import shutil
from typing import Optional

from .constants import APP_NAME, DESCRIPTION, VERSION
from .visual import (
    Console as _Console,
    Palette,
    Spinner,
    display_width,
    normalize_theme,
    strip_ansi,
    truncate,
    wrap_text,
)

_ART = [
    "████████╗███████╗██████╗ ███╗   ███╗",
    "╚══██╔══╝██╔════╝██╔══██╗████╗ ████║",
    "   ██║   █████╗  ██████╔╝██╔████╔██║",
    "   ██║   ██╔══╝  ██╔══██╗██║╚██╔╝██║",
    "   ██║   ███████╗██║  ██║██║ ╚═╝ ██║",
    "   ╚═╝   ╚══════╝╚═╝  ╚═╝╚═╝     ╚═╝",
]


class Console(_Console):
    """Console do TermSearch com largura máxima confortável de leitura."""

    @property
    def width(self) -> int:
        if self._width is not None:
            return max(20, self._width)
        try:
            columns = shutil.get_terminal_size((80, 24)).columns
        except OSError:
            columns = 80
        return max(40, min(columns, 100))

    def banner(self) -> None:
        super().banner(
            _ART,
            APP_NAME,
            DESCRIPTION,
            VERSION,
            subtitle="S E A R C H",
        )

    def compact_header(self) -> None:
        super().compact_header(APP_NAME, VERSION)

    def prompt_text(self) -> str:
        return super().prompt_text(APP_NAME)


__all__ = [
    "Console",
    "Palette",
    "Spinner",
    "display_width",
    "normalize_theme",
    "strip_ansi",
    "truncate",
    "wrap_text",
]
