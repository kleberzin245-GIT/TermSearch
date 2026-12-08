"""Comandos e menus de configuração do TermSearch."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from .app import App
from .browser import known_browser_keys
from .constants import BROWSERS, SEARCH_ENGINES
from .data import pretty_path
from .sites import normalize_command, strip_controls
from .visual import THEME_NAMES, normalize_theme


def engine_name(app: App) -> str:
    engine = app.data.get("config", {}).get("motor_busca", "google")
    return SEARCH_ENGINES.get(engine, SEARCH_ENGINES["google"])["nome"]


def _settings_summary(app: App) -> None:
    config = app.data.get("config", {})
    dot = app.ui.symbol("·", "-")
    animations = "ligadas" if config.get("animacoes", "on") == "on" else "desligadas"
    app.ui.panel(
        "Configurações",
        [
            f"Navegador  {dot}  {app.browser.display_name}",
            f"Busca      {dot}  {engine_name(app)}",
            f"Tema       {dot}  {config.get('tema', 'escuro')}",
            f"Animações  {dot}  {animations}",
            f"Dados      {dot}  {pretty_path(app.store.path)}",
        ],
        footer=f"config tema  {dot}  config animacoes  {dot}  config busca",
    )


def _config_help(app: App) -> None:
    app.ui.hint("Use: termsearch config navegador <nome>")
    app.ui.hint("Ou:  termsearch config busca <google|duckduckgo>")
    app.ui.hint("Tema: termsearch config tema <" + "|".join(THEME_NAMES) + ">")
    app.ui.hint("Animações: termsearch config animacoes <on|off>")
    app.ui.hint(
        "Navegadores: " + ", ".join(["padrao"] + known_browser_keys())
    )
    app.ui.hint("Busca: " + ", ".join(SEARCH_ENGINES))


def _browser_menu(app: App) -> int:
    current = app.data.get("config", {}).get("navegador", "padrao")
    keys = known_browser_keys()
    options: list[str] = ["padrao"] + keys + ["outro"]
    custom = current not in options
    app.ui.section("Navegador")
    for index, key in enumerate(options, 1):
        if key == "padrao":
            name = "Navegador padrão do sistema"
            meta = "(recomendado)"
        elif key == "outro":
            name = "Outro (informar o caminho do programa)"
            meta = ""
        else:
            name = BROWSERS[key]["nome"]
            meta = (
                "(instalado)"
                if app.browser.available(key)
                else "(não encontrado)"
            )
        app.ui.option_row(
            index,
            name,
            current=(key == current or (key == "outro" and custom)),
            meta=meta,
        )
    app.ui.write("  " + app.ui.style("0", "cyan") + "  Voltar")
    if not app.interactive:
        return 0
    response = app.ui.ask("\n  Escolha um número: ").strip()
    if not response or response == "0":
        return 0
    if not response.isdigit() or not 1 <= int(response) <= len(options):
        app.ui.warning("Opção inválida.")
        return 1
    key = options[int(response) - 1]
    if key == "outro":
        path = app.ui.ask(
            "  Caminho do programa do navegador: "
        ).strip().strip("\"'")
        if not path:
            app.ui.warning("Nada foi alterado.")
            return 0
        return _set_browser(app, path)
    return _set_browser(app, key)


def _engine_menu(app: App) -> int:
    keys = list(SEARCH_ENGINES)
    current = app.data.get("config", {}).get("motor_busca", "google")
    app.ui.section("Motor de busca")
    for index, key in enumerate(keys, 1):
        app.ui.option_row(
            index,
            SEARCH_ENGINES[key]["nome"],
            current=(key == current),
        )
    app.ui.write("  " + app.ui.style("0", "cyan") + "  Voltar")
    if not app.interactive:
        return 0
    response = app.ui.ask("\n  Escolha um número: ").strip()
    if not response or response == "0":
        return 0
    if not response.isdigit() or not 1 <= int(response) <= len(keys):
        app.ui.warning("Opção inválida.")
        return 1
    return _set_engine(app, keys[int(response) - 1])


def _set_browser(app: App, value: str) -> int:
    value = strip_controls(value).strip().strip("\"'")
    normalized = normalize_command(value)
    if normalized in ("padrao", "default", "sistema"):
        choice = "padrao"
    elif normalized in BROWSERS:
        choice = normalized
    else:
        expanded = str(Path(value).expanduser())
        candidate = Path(expanded)
        if candidate.is_file():
            if os.name != "nt" and not os.access(expanded, os.X_OK):
                app.ui.error(
                    "O arquivo informado não tem permissão de execução."
                )
                return 1
        elif not (
            os.name != "nt"
            and candidate.is_dir()
            and expanded.endswith(".app")
        ):
            found = shutil.which(expanded)
            if not found:
                app.ui.error(
                    "Não encontrei esse navegador. Use um nome conhecido ou "
                    "o caminho completo do programa."
                )
                return 1
            expanded = found
        choice = expanded
    app.data.setdefault("config", {})["navegador"] = choice
    app.browser.set_preference(choice)
    if not app.save():
        return 1
    if choice != "padrao" and not app.browser.available(choice):
        app.ui.warning(
            f'{app.browser.display_name} não foi encontrado agora. '
            "O navegador padrão será usado até ele estar disponível."
        )
    else:
        app.ui.success(f"Navegador definido: {app.browser.display_name}.")
    return 0


def _set_engine(app: App, value: str) -> int:
    engine = normalize_command(value)
    aliases = {
        "google": "google",
        "gg": "google",
        "duckduckgo": "duckduckgo",
        "ddg": "duckduckgo",
    }
    choice = aliases.get(engine)
    if choice is None:
        app.ui.error("Motor desconhecido. Opções: google, duckduckgo.")
        return 2
    app.data.setdefault("config", {})["motor_busca"] = choice
    if not app.save():
        return 1
    app.ui.success(f"Motor de busca definido: {SEARCH_ENGINES[choice]['nome']}.")
    return 0


def _set_theme(app: App, value: str) -> int:
    key = normalize_command(value)
    valid = set(THEME_NAMES) | {"dark", "light", "monocromatico"}
    if key not in valid:
        app.ui.error("Tema desconhecido. Opções: " + ", ".join(THEME_NAMES) + ".")
        return 2
    theme = normalize_theme(key)
    app.data.setdefault("config", {})["tema"] = theme
    app.ui.set_theme(theme)
    if not app.save():
        return 1
    app.ui.success(f"Tema definido: {theme}.")
    return 0


def _set_animations(app: App, value: str) -> int:
    choice = normalize_command(value)
    if choice in ("on", "ligar", "ligadas", "sim", "true", "1"):
        enabled = True
    elif choice in ("off", "desligar", "desligadas", "nao", "não", "false", "0"):
        enabled = False
    else:
        app.ui.error("Use: termsearch config animacoes <on|off>")
        return 2
    app.data.setdefault("config", {})["animacoes"] = "on" if enabled else "off"
    app.ui.animations = enabled and app.ui.interactive if enabled else False
    if not app.save():
        return 1
    app.ui.success("Animações " + ("ligadas" if enabled else "desligadas") + ".")
    return 0


def _theme_menu(app: App) -> int:
    current = app.data.get("config", {}).get("tema", "escuro")
    app.ui.section("Tema visual")
    for index, theme in enumerate(THEME_NAMES, 1):
        app.ui.option_row(index, theme, current=(theme == current))
    app.ui.write("  " + app.ui.style("0", "accent") + "  Voltar")
    if not app.interactive:
        return 0
    response = app.ui.ask("\n  Escolha um número: ").strip()
    if not response or response == "0":
        return 0
    if not response.isdigit() or not 1 <= int(response) <= len(THEME_NAMES):
        app.ui.warning("Opção inválida.")
        return 1
    return _set_theme(app, THEME_NAMES[int(response) - 1])


def _animations_menu(app: App) -> int:
    current = app.data.get("config", {}).get("animacoes", "on")
    options = ("on", "off")
    app.ui.section("Animações")
    for index, option in enumerate(options, 1):
        app.ui.option_row(
            index,
            "Ligadas" if option == "on" else "Desligadas",
            current=(option == current),
        )
    app.ui.write("  " + app.ui.style("0", "accent") + "  Voltar")
    if not app.interactive:
        return 0
    response = app.ui.ask("\n  Escolha um número: ").strip()
    if not response or response == "0":
        return 0
    if not response.isdigit() or not 1 <= int(response) <= len(options):
        app.ui.warning("Opção inválida.")
        return 1
    return _set_animations(app, options[int(response) - 1])


def _settings_menu(app: App) -> int:
    while True:
        _settings_summary(app)
        app.ui.write(
            "  " + app.ui.style("1", "accent") + "  Alterar navegador"
        )
        app.ui.write(
            "  " + app.ui.style("2", "accent") + "  Alterar motor de busca"
        )
        app.ui.write("  " + app.ui.style("3", "accent") + "  Alterar tema")
        app.ui.write("  " + app.ui.style("4", "accent") + "  Animações")
        app.ui.write("  " + app.ui.style("0", "accent") + "  Voltar")
        response = app.ui.ask("\n  Escolha uma opção: ").strip()
        if not response or response == "0":
            return 0
        if response == "1":
            _browser_menu(app)
        elif response == "2":
            _engine_menu(app)
        elif response == "3":
            _theme_menu(app)
        elif response == "4":
            _animations_menu(app)
        else:
            app.ui.warning("Opção inválida.")


def cmd_config(app: App, args: list[str]) -> int:
    if args:
        sub = normalize_command(args[0])
        if sub in ("navegador", "browser", "nav"):
            if len(args) >= 2:
                return _set_browser(app, args[1])
            if app.interactive:
                return _browser_menu(app)
            _settings_summary(app)
            return 0
        if sub in ("busca", "motor", "motor-busca", "engine"):
            if len(args) >= 2:
                return _set_engine(app, args[1])
            if app.interactive:
                return _engine_menu(app)
            _settings_summary(app)
            return 0
        if sub in ("tema", "theme", "cores"):
            if len(args) < 2:
                if app.interactive:
                    return _theme_menu(app)
                app.ui.info("Tema atual: " + str(app.data.get("config", {}).get("tema", "escuro")))
                return 0
            return _set_theme(app, args[1])
        if sub in ("animacoes", "animação", "animações", "animacao", "animations"):
            if len(args) < 2:
                if app.interactive:
                    return _animations_menu(app)
                _settings_summary(app)
                return 0
            return _set_animations(app, args[1])
        # Compatibilidade: "config chrome" continua funcionando.
        return _set_browser(app, args[0])
    if app.interactive:
        return _settings_menu(app)
    _settings_summary(app)
    _config_help(app)
    return 0
