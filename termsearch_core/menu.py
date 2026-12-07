"""Menu interativo principal."""

from __future__ import annotations

import os
import shlex
import traceback

from .app import App
from .commands import dispatch
from .constants import DEBUG_ENV, MENU_CLEAR, MENU_QUIT
from .data import format_date, unique_recent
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
        app.ui.section("Primeiros passos")
        app.ui.hint("Digite um site ou atalho e pressione Enter.")
        dot = app.ui.symbol("·", "-")
        app.ui.hint(
            f"Exemplos: youtube.com  {dot}  github.com  {dot}  gh"
        )
        app.ui.hint('Pesquise: pesquisar "python asyncio"')
        app.ui.hint("Ajuda completa: ?")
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


def run_menu(app: App) -> int:
    app.in_menu = True
    app.ui.banner()
    _dashboard(app)
    while True:
        try:
            line = app.ui.ask()
        except EOFError:
            app.ui.blank()
            app.ui.write("  " + app.ui.style("Até logo.", "cyan"))
            return 0
        except KeyboardInterrupt:
            app.ui.blank()
            app.ui.write("  " + app.ui.style("Até logo.", "cyan"))
            return 0

        text = line.strip()
        if not text:
            continue
        command = normalize_command(text)
        if command in MENU_QUIT:
            app.ui.write("  " + app.ui.style("Até logo.", "cyan"))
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
            app.ui.write("  " + app.ui.style("Até logo.", "cyan"))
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
