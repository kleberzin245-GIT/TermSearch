"""Ponto de entrada da linha de comando."""

from __future__ import annotations

import os
import sys
import traceback
from dataclasses import dataclass
from typing import Optional, TextIO

from .app import App, BrowserProtocol
from .browser import BrowserLauncher
from .commands import dispatch
from .constants import APP_NAME, DEBUG_ENV, VERSION
from .data import DataStore
from .menu import run_menu
from .sites import clean_text
from .ui import Console


@dataclass
class GlobalOptions:
    no_color: bool = False
    show_help: bool = False
    show_version: bool = False
    theme: Optional[str] = None
    no_animations: bool = False


def parse_global_options(argv: list[str]) -> tuple[GlobalOptions, list[str]]:
    options = GlobalOptions()
    remaining: list[str] = []
    literal = False
    index = 0
    while index < len(argv):
        token = argv[index]
        index += 1
        if literal:
            remaining.append(token)
            continue
        if token == "--":
            literal = True
            continue
        if token in ("--no-color", "--sem-cor"):
            options.no_color = True
            continue
        if token in ("--sem-animacoes", "--sem-animações", "--no-animations"):
            options.no_animations = True
            continue
        if token in ("--tema", "--theme") and index < len(argv):
            options.theme = argv[index]
            index += 1
            continue
        if token.startswith(("--tema=", "--theme=")):
            options.theme = token.split("=", 1)[1]
            continue
        if token in ("--help", "-h", "--ajuda", "-?"):
            options.show_help = True
            continue
        if token in ("--version", "-V", "-v", "--versao"):
            options.show_version = True
            continue
        remaining.append(token)
    return options, remaining


def prepare_streams() -> None:
    for name in ("stdout", "stderr"):
        stream = getattr(sys, name, None)
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except (OSError, ValueError):
                pass


def _main_app(
    data: dict,
    store: DataStore,
    ui: Console,
    browser: BrowserProtocol,
    interactive: bool,
) -> App:
    return App(
        data=data,
        store=store,
        ui=ui,
        browser=browser,
        interactive=interactive,
    )


def run(
    argv: Optional[list[str]] = None,
    *,
    stream: Optional[TextIO] = None,
    interactive: Optional[bool] = None,
    color: Optional[bool] = None,
    browser: Optional[BrowserProtocol] = None,
    store: Optional[DataStore] = None,
) -> int:
    """Executa o TermSearch. Retorna o código de saída do processo."""
    arguments = list(sys.argv[1:] if argv is None else argv)
    options, tokens = parse_global_options(arguments)
    if options.no_color:
        color = False
    ui = Console(
        stream=stream,
        color=color,
        interactive=interactive,
        theme=options.theme or "escuro",
    )
    if options.no_animations:
        ui.animations = False
    data_store = store or DataStore()

    if options.show_version:
        ui.write(f"{APP_NAME} {VERSION}")
        return 0

    if options.show_help:
        app = _main_app(
            data={},
            store=data_store,
            ui=ui,
            browser=browser or BrowserLauncher(),
            interactive=bool(ui.interactive),
        )
        return dispatch(app, ["ajuda"])

    if not tokens and not ui.interactive:
        app = _main_app(
            data={},
            store=data_store,
            ui=ui,
            browser=browser or BrowserLauncher(),
            interactive=False,
        )
        return dispatch(app, ["ajuda"])

    loaded = data_store.load()
    data = loaded.data
    config = data.get("config", {})
    if options.theme is None:
        ui.set_theme(str(config.get("tema", "escuro")))
    if options.no_animations or config.get("animacoes", "on") != "on":
        ui.animations = False
    if loaded.warning:
        ui.warning(loaded.warning)
        ui.blank()

    preference = data.get("config", {}).get("navegador", "padrao")
    launcher = browser or BrowserLauncher(preference)
    app = _main_app(
        data=data,
        store=data_store,
        ui=ui,
        browser=launcher,
        interactive=bool(ui.interactive),
    )

    if not tokens:
        return run_menu(app)
    return dispatch(app, tokens)


def main(argv: Optional[list[str]] = None) -> int:
    prepare_streams()
    try:
        return run(argv)
    except (KeyboardInterrupt, EOFError):
        print()
        return 0
    except BrokenPipeError:
        try:
            sys.stdout.close()
        except OSError:
            pass
        return 0
    except Exception as exc:  # última barreira: nunca despejar um traceback
        if os.environ.get(DEBUG_ENV):
            traceback.print_exc()
        else:
            dumb = os.environ.get("TERM", "").strip().casefold() == "dumb"
            marker = "x" if dumb else "✘"
            print(
                f"{marker} Algo inesperado aconteceu: {clean_text(str(exc))}",
                file=sys.stderr,
            )
            print(
                f"  Para detalhes técnicos, execute com {DEBUG_ENV}=1.",
                file=sys.stderr,
            )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
