"""Menu interativo principal."""

from __future__ import annotations

import os
import shlex
import traceback
from typing import Optional

from .app import App
from .commands import dispatch
from .constants import (
    COMMAND_ALIASES,
    DEBUG_ENV,
    DEFAULT_PREFIX_SEARCHES,
    MENU_CLEAR,
    MENU_QUIT,
)
from .data import format_date, unique_recent
from .interactive import configure_readline, is_tty, save_readline
from .sites import clean_text, normalize_command


def _is_first_run(app: App) -> bool:
    return not (
        app.data.get("historico")
        or app.data.get("favoritos")
        or app.data.get("pesquisas")
    )


def _browser_short_name(app: App) -> str:
    name = clean_text(app.browser.display_name)
    if name == "navegador padrão do sistema":
        return "padrão"
    return name


def _dashboard(app: App) -> None:
    recent_all = unique_recent(app.data.get("historico", []), limit=None)
    if _is_first_run(app):
        dot = app.ui.symbol("·", "-")
        app.ui.panel(
            "Primeiros passos",
            [
                "Digite um site ou atalho e pressione Enter.",
                f"Exemplos: youtube.com  {dot}  github.com  {dot}  gh",
                'Pesquise: pesquisar "python asyncio"',
                "Busca local: buscar python",
                "Ajuda completa: ?",
            ],
            footer="Enter para começar",
        )
    else:
        recent = recent_all[:5]
        total = len(recent_all)
        item_label = "item" if total == 1 else "itens"
        app.ui.section("Recentes", f"{total} {item_label}")
        if not recent:
            app.ui.write("  Nenhum site recente ainda.")
        else:
            for entry in recent:
                app.ui.list_item(
                    None,
                    str(entry.get("rotulo", "")),
                    meta=format_date(str(entry.get("data", ""))),
                    bullet=True,
                )
    app.ui.blank()
    app.ui.status_bar(
        [
            ("navegador", _browser_short_name(app)),
            ("histórico", str(len(recent_all))),
            ("favoritos", str(len(app.data.get("favoritos", [])))),
            ("atalhos", str(len(app.data.get("atalhos", {})))),
        ]
    )
    app.ui.shortcuts_bar(
        [
            ("hist", "histórico"),
            ("fav", "favoritos"),
            ("atalhos", "atalhos"),
            ("config", "config"),
            ("?", "ajuda"),
            ("0/q", "sair"),
        ]
    )
    app.ui.blank()


def _completion_candidates(app: App) -> list[str]:
    """Nomes disponíveis para TAB: comandos, atalhos, prefixos e sites."""
    candidates: list[str] = []
    for aliases in COMMAND_ALIASES.values():
        candidates.extend(aliases)
    candidates.extend(str(name) for name in app.data.get("atalhos", {}))
    candidates.extend(f"{prefix}:" for prefix in DEFAULT_PREFIX_SEARCHES)
    candidates.extend(
        f"{prefix}:" for prefix in app.data.get("config", {}).get(
            "motores_customizados", {}
        )
    )
    for entry in unique_recent(app.data.get("historico", []), limit=30):
        url = str(entry.get("url", ""))
        rotulo = str(entry.get("rotulo", ""))
        if url:
            candidates.append(url)
        if rotulo:
            candidates.append(rotulo)
    seen: set[str] = set()
    unique: list[str] = []
    for item in candidates:
        key = item.casefold()
        if key and key not in seen:
            seen.add(key)
            unique.append(item)
    return unique


def _make_completer(app: App):
    def complete(text: str, state: int) -> Optional[str]:
        folded = text.casefold()
        matches = [
            item
            for item in _completion_candidates(app)
            if item.casefold().startswith(folded)
        ]
        return matches[state] if state < len(matches) else None

    return complete


def run_menu(app: App) -> int:
    app.in_menu = True
    app.ui.banner()
    _dashboard(app)
    history_path = None
    if (
        app.ui.interactive
        and is_tty(getattr(app.ui, "stdin", None))
        and is_tty(app.ui.stream)
    ):
        try:
            history_path = str(app.store.path.parent / "history")
        except (AttributeError, OSError):
            history_path = None
        configure_readline(history_path, _make_completer(app))
    while True:
        try:
            line = app.ui.ask()
        except EOFError:
            app.ui.blank()
            app.ui.write("  " + app.ui.style("Até logo. :3", "accent"))
            save_readline(history_path)
            return 0
        except KeyboardInterrupt:
            app.ui.blank()
            app.ui.write("  " + app.ui.style("Até logo. :3", "accent"))
            save_readline(history_path)
            return 0

        text = line.strip()
        if not text:
            continue
        command = normalize_command(text)
        if command in MENU_QUIT:
            app.ui.write("  " + app.ui.style("Até logo. :3", "accent"))
            save_readline(history_path)
            return 0
        if command in MENU_CLEAR:
            app.ui.clear()
            app.ui.banner()
            _dashboard(app)
            continue
        if text.isdigit():
            app.ui.warning(
                "Números só funcionam logo após uma lista ser exibida."
            )
            continue
        try:
            argv = shlex.split(text)
        except ValueError as exc:
            app.ui.error(
                f"Não consegui entender a linha: {clean_text(str(exc))}"
            )
            continue
        if not argv:
            continue
        try:
            dispatch(app, argv)
        except (EOFError, KeyboardInterrupt):
            app.ui.blank()
            app.ui.write("  " + app.ui.style("Até logo. :3", "accent"))
            save_readline(history_path)
            return 0
        except Exception as exc:
            if os.environ.get(DEBUG_ENV):
                traceback.print_exc()
            else:
                app.ui.error(
                    f"Algo inesperado aconteceu: {clean_text(str(exc))}"
                )
                app.ui.hint(
                    "A sessão continua. Use Ctrl+D, q ou 0 para sair."
                )
        app.ui.blank()
