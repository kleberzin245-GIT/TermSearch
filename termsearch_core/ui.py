"""Camada visual: cores, layout, mensagens e componentes de terminal."""

from __future__ import annotations

import os
import re
import shutil
import sys
import textwrap
import unicodedata
from typing import Iterable, Mapping, Optional, TextIO

from .constants import APP_NAME, DESCRIPTION, VERSION

_CODES = {
    "bold": "1",
    "dim": "2",
    "red": "31",
    "green": "32",
    "yellow": "33",
    "cyan": "36",
    "white": "37",
    "bright_cyan": "96",
}
_RESET = "\033[0m"

_ART = [
    "████████╗███████╗██████╗ ███╗   ███╗",
    "╚══██╔══╝██╔════╝██╔══██╗████╗ ████║",
    "   ██║   █████╗  ██████╔╝██╔████╔██║",
    "   ██║   ██╔══╝  ██╔══██╗██║╚██╔╝██║",
    "   ██║   ███████╗██║  ██║██║ ╚═╝ ██║",
    "   ╚═╝   ╚══════╝╚═╝  ╚═╝╚═╝     ╚═╝",
]
_ART_WIDTH = max(len(line) for line in _ART)
_UNICODE_SAMPLE = "╭─│✔★❯█"


def _stream_supports_unicode(stream: TextIO) -> bool:
    encoding = getattr(stream, "encoding", None)
    if not encoding:
        return True
    try:
        _UNICODE_SAMPLE.encode(encoding)
    except (UnicodeEncodeError, LookupError):
        return False
    return True


def _terminal_supports_unicode(stream: TextIO, env: Mapping[str, str]) -> bool:
    if env.get("TERM", "").strip().casefold() == "dumb":
        return False
    return _stream_supports_unicode(stream)


def display_width(text: str) -> int:
    """Largura visível, contando caracteres de largura dupla."""
    width = 0
    for char in text:
        if unicodedata.combining(char):
            continue
        width += 2 if unicodedata.east_asian_width(char) in ("F", "W") else 1
    return width


def truncate(text: str, limit: int, suffix: str = "…") -> str:
    if limit <= 0:
        return ""
    if display_width(text) <= limit:
        return text
    if display_width(suffix) > limit:
        suffix = ""
    target = limit - display_width(suffix)
    result = []
    used = 0
    for char in text:
        char_width = 0 if unicodedata.combining(char) else (
            2 if unicodedata.east_asian_width(char) in ("F", "W") else 1
        )
        if used + char_width > target:
            break
        result.append(char)
        used += char_width
    return "".join(result).rstrip() + suffix


class Console:
    """Saída de terminal com degradação segura e componentes reutilizáveis."""

    def __init__(
        self,
        stream: Optional[TextIO] = None,
        *,
        color: Optional[bool] = None,
        interactive: Optional[bool] = None,
        env: Optional[Mapping[str, str]] = None,
    ) -> None:
        self.stream = stream or sys.stdout
        self.env = os.environ if env is None else env
        self.unicode = _terminal_supports_unicode(self.stream, self.env)
        if interactive is None:
            interactive = self._is_tty(sys.stdin) and self._is_tty(self.stream)
        self.interactive = interactive
        if color is None:
            color = self._detect_color()
        self.color = color
        if self.color:
            self._prepare_windows()

    @staticmethod
    def _is_tty(stream: object) -> bool:
        try:
            return bool(stream.isatty())  # type: ignore[attr-defined]
        except (AttributeError, OSError):
            return False

    def _detect_color(self) -> bool:
        if not self._is_tty(self.stream):
            return False
        term = self.env.get("TERM", "").casefold()
        if term == "dumb":
            return False
        if "NO_COLOR" in self.env:
            return False
        if self.env.get("CLICOLOR") == "0":
            return False
        return True

    def _prepare_windows(self) -> None:
        if os.name != "nt":
            return
        try:
            import colorama

            fix = getattr(colorama, "just_fix_windows_console", None)
            if fix:
                fix()
            else:
                colorama.init()
        except ImportError:
            try:
                os.system("")
            except OSError:
                pass

    @property
    def width(self) -> int:
        try:
            columns = shutil.get_terminal_size((80, 24)).columns
        except OSError:
            columns = 80
        return max(40, min(columns, 100))

    def symbol(self, unicode_char: str, ascii_char: str) -> str:
        return unicode_char if self.unicode else ascii_char

    def style(self, text: str, *names: str) -> str:
        if not self.color or not text:
            return text
        codes = "".join(_CODES[name] for name in names if name in _CODES)
        return f"\033[{codes}m{text}{_RESET}" if codes else text

    def write(self, text: str = "", end: str = "\n") -> None:
        print(text, end=end, file=self.stream)

    def blank(self) -> None:
        self.write()

    def clear(self) -> None:
        if not self.interactive:
            return
        if self.env.get("TERM", "").strip().casefold() == "dumb":
            return
        self.write("\033[2J\033[H", end="")

    def rule(self, width: Optional[int] = None, indent: int = 2) -> None:
        size = max(10, (self.width if width is None else width) - indent)
        char = self.symbol("─", "-")
        self.write(" " * indent + self.style(char * size, "dim"))

    def banner(self) -> None:
        self.blank()
        dot = self.symbol("·", "-")
        tagline = f"{APP_NAME}  {dot}  {DESCRIPTION}"
        full_width = max(_ART_WIDTH + 2, display_width(tagline) + 2)
        if self.unicode and self.width >= full_width:
            for line in _ART:
                self.write("  " + self.style(line, "cyan"))
            label = f"S E A R C H   {dot}   v{VERSION}"
            padding = 2 + max(0, (_ART_WIDTH - display_width(label)) // 2)
            self.write(
                " " * padding
                + self.style("S E A R C H", "bold", "white")
                + self.style(f"   {dot}   v{VERSION}", "dim")
            )
            tagline_padding = 2 + max(
                0, (_ART_WIDTH - display_width(tagline)) // 2
            )
            self.write(" " * tagline_padding + self.style(tagline, "dim"))
        else:
            marker = self.symbol("❯", ">")
            dot = self.symbol("·", "-")
            self.write(
                "  "
                + self.style(marker, "cyan", "bold")
                + "  "
                + self.style(APP_NAME, "bold", "white")
                + self.style(f"  {dot}  v{VERSION}", "dim")
            )
            for line in self._wrap(DESCRIPTION, self.width - 5):
                self.write("     " + self.style(line, "dim"))
        self.rule(min(self.width, 52))

    def compact_header(self) -> None:
        marker = self.symbol("❯", ">")
        dot = self.symbol("·", "-")
        self.write(
            "  "
            + self.style(marker, "cyan", "bold")
            + "  "
            + self.style(APP_NAME, "bold")
            + self.style(f"  {dot}  v{VERSION}", "dim")
        )

    def section(self, title: str, meta: Optional[str] = None) -> None:
        self.blank()
        plain_title = title.upper()
        available = max(10, self.width - 4)
        meta_text = meta or ""
        prefix = self.style(plain_title, "bold", "cyan")
        if (
            meta_text
            and display_width(plain_title) + display_width(meta_text) + 2
            <= available
        ):
            gap = available - display_width(plain_title) - display_width(meta_text)
            self.write("  " + prefix + " " * gap + self.style(meta_text, "dim"))
        else:
            self.write("  " + prefix)
            if meta_text:
                self.write("  " + self.style(meta_text, "dim"))
        self.rule()

    def success(self, message: str) -> None:
        mark = self.symbol("✔", "+")
        self.write(f"  {self.style(mark, 'green', 'bold')} {message}")

    def warning(self, message: str) -> None:
        mark = self.symbol("!", "!")
        self.write(f"  {self.style(mark, 'yellow', 'bold')} {message}")

    def error(self, message: str) -> None:
        mark = self.symbol("✘", "x")
        self.write(f"  {self.style(mark, 'red', 'bold')} {message}")

    def info(self, message: str) -> None:
        mark = self.symbol("•", "-")
        self.write(f"  {self.style(mark, 'cyan')} {message}")

    def _wrap(self, text: str, width: int) -> list[str]:
        lines = textwrap.wrap(
            text,
            width=max(10, width),
            break_long_words=True,
            break_on_hyphens=False,
        )
        return lines or [""]

    def hint(self, message: str) -> None:
        for line in self._wrap(message, self.width - 2):
            self.write("  " + self.style(line, "dim"))

    def empty(self, message: str, hint: Optional[str] = None) -> None:
        self.blank()
        for line in self._wrap(message, self.width - 2):
            self.write("  " + self.style(line, "bold"))
        if hint:
            for line in self._wrap(hint, self.width - 2):
                self.write("  " + self.style(line, "dim"))

    def help_row(self, command: str, description: str) -> None:
        column = 34
        if (
            display_width(command) <= column
            and 2 + column + 2 + display_width(description) <= self.width
        ):
            self.write(
                "  "
                + self.style(command.ljust(column), "cyan")
                + "  "
                + description
            )
        else:
            for line in self._wrap(command, self.width - 2):
                self.write("  " + self.style(line, "cyan"))
            for line in self._wrap(description, self.width - 6):
                self.write("      " + self.style(line, "dim"))

    def _highlight_markup(self, text: str, query: Optional[str]) -> str:
        if not query or not self.color:
            return self.style(text, "bold")
        tokens = [token for token in query.split() if token]
        if not tokens:
            return self.style(text, "bold")
        pattern = re.compile(
            "(" + "|".join(re.escape(token) for token in tokens) + ")",
            re.IGNORECASE,
        )
        parts = []
        for part in pattern.split(text):
            if not part:
                continue
            if pattern.fullmatch(part):
                parts.append(self.style(part, "bold", "bright_cyan"))
            else:
                parts.append(self.style(part, "bold"))
        return "".join(parts)

    def list_item(
        self,
        number: Optional[int],
        text: str,
        *,
        meta: Optional[str] = None,
        starred: bool = False,
        query: Optional[str] = None,
        bullet: bool = False,
    ) -> None:
        if bullet or number is None:
            mark = self.symbol("•", "-")
            prefix_plain = f"  {mark}   "
            prefix = "  " + self.style(mark, "cyan") + "   "
        else:
            star = self.symbol("★", "*") if starred else " "
            prefix_plain = f"  {number:>3}  {star}  "
            prefix = (
                "  "
                + self.style(f"{number:>3}", "cyan")
                + "  "
                + (self.style(star, "yellow") if starred else star)
                + "  "
            )
        meta_text = meta or ""
        meta_space = display_width(meta_text) + 3 if meta_text else 0
        available = max(12, self.width - 2 - display_width(prefix_plain) - meta_space)
        label = truncate(
            text, available, suffix=self.symbol("…", "...")
        )
        line = prefix + self._highlight_markup(label, query)
        if meta_text:
            missing = self.width - display_width(prefix_plain) - display_width(label)
            missing -= display_width(meta_text) + 2
            line += " " * max(1, missing) + self.style(meta_text, "dim")
        self.write(line)

    def alias_row(self, name: str, target: str) -> None:
        pad_width = max(1, 12 - display_width(name))
        arrow = self.symbol("→", "->")
        available = max(
            8,
            self.width
            - 2
            - display_width(name)
            - pad_width
            - display_width(arrow)
            - 2,
        )
        self.write(
            "  "
            + self.style(name, "yellow", "bold")
            + " " * pad_width
            + self.style(arrow, "dim")
            + "  "
            + truncate(target, available, suffix=self.symbol("…", "..."))
        )

    def settings_row(self, label: str, value: str) -> None:
        available = self.width - 14
        if display_width(value) <= available:
            self.write(
                "  "
                + self.style(f"{label:<12}", "dim")
                + self.style(value, "bold")
            )
            return
        self.write("  " + self.style(f"{label:<12}", "dim"))
        for line in self._wrap(value, self.width - 4):
            self.write("    " + self.style(line, "bold"))

    def option_row(
        self,
        number: int,
        text: str,
        *,
        current: bool = False,
        meta: Optional[str] = None,
    ) -> None:
        marker = self.symbol("●", "*") if current else " "
        prefix_plain = f"  {marker} {number:>2}  "
        prefix = (
            "  "
            + self.style(marker, "green" if current else "dim")
            + " "
            + self.style(f"{number:>2}", "cyan")
            + "  "
        )
        available = self.width - display_width(prefix_plain)
        suffix = self.symbol("…", "...")
        meta_text = meta or ""
        meta_width = display_width(meta_text)
        if meta_text and display_width(text) + meta_width + 2 <= available:
            self.write(
                prefix
                + truncate(text, available - meta_width - 2, suffix=suffix)
                + "  "
                + self.style(meta_text, "dim")
            )
            return
        self.write(prefix + truncate(text, available, suffix=suffix))
        if meta_text:
            self.write(
                " " * display_width(prefix_plain)
                + self.style(
                    truncate(meta_text, available, suffix=suffix), "dim"
                )
            )

    def status_bar(self, parts: Iterable[tuple[str, str]]) -> None:
        line = "  "
        line_width = 2
        separator_plain = "  " + self.symbol("·", "-") + "  "
        separator_width = display_width(separator_plain)
        suffix = self.symbol("…", "...")
        for key, value in parts:
            value = truncate(
                value,
                max(8, self.width - 2 - display_width(key) - 1),
                suffix=suffix,
            )
            piece_plain = f"{key} {value}"
            piece_width = display_width(piece_plain)
            separator = separator_plain if line_width > 2 else ""
            if (
                line_width > 2
                and line_width + separator_width + piece_width > self.width
            ):
                self.write(line)
                line = "  "
                line_width = 2
                separator = ""
            line += (
                self.style(separator, "dim") if separator else ""
            ) + self.style(key, "dim") + " " + self.style(value, "white")
            line_width += display_width(separator) + piece_width
        if line_width > 2:
            self.write(line)

    def shortcuts_bar(self, items: Iterable[tuple[str, str]]) -> None:
        line = "  "
        line_width = 2
        for key, description in items:
            piece_plain = f"{key} {description}"
            piece_width = display_width(piece_plain)
            separator = "   " if line_width > 2 else ""
            if line_width > 2 and line_width + 3 + piece_width > self.width:
                self.write(line)
                line = "  "
                line_width = 2
                separator = ""
            piece = self.style(key, "cyan") + " " + self.style(
                description, "dim"
            )
            line += separator + piece
            line_width += display_width(separator) + piece_width
        if line_width > 2:
            self.write(line)

    def prompt_text(self) -> str:
        arrow = self.symbol("❯", ">")
        return (
            "  "
            + self.style(APP_NAME, "dim")
            + " "
            + self.style(arrow, "cyan", "bold")
            + " "
        )

    def ask(self, prompt: Optional[str] = None) -> str:
        if prompt is None:
            prompt = self.prompt_text()
        self.write(prompt, end="")
        try:
            self.stream.flush()
        except (AttributeError, OSError):
            pass
        return input()

    def confirm(self, question: str, default: bool = True) -> bool:
        if not self.interactive:
            return False
        suffix = "[S/n]" if default else "[s/N]"
        answer = self.ask(f"  {question} {suffix} ").strip().casefold()
        if not answer:
            return default
        return answer in ("s", "sim", "y", "yes")
