"""Comandos do TermSearch e roteamento de entradas."""

from __future__ import annotations

from datetime import datetime
from typing import Iterable, Optional

from .app import App
from .constants import (
    APP_NAME,
    COMMAND_ALIASES,
    DATA_DIR_ENV,
    DEFAULT_SHORTCUTS,
    RESERVED_ALIASES,
    VERSION,
)
from .data import (
    append_history,
    append_search,
    favorite_urls,
    format_date,
    latest_site,
    pretty_path,
    unique_recent,
    unique_searches,
)
from .settings import cmd_config, engine_name as _engine_name
from .sites import (
    Target,
    build_search_url,
    clean_text,
    is_local_url,
    label,
    matches,
    normalize_command,
    parse_target,
    resolve,
    search_query,
    valid_alias,
)


def _command_lookup() -> dict[str, str]:
    lookup: dict[str, str] = {}
    for name, aliases in COMMAND_ALIASES.items():
        for alias in aliases:
            lookup[alias] = name
    return lookup


_COMMANDS = _command_lookup()


def dispatch(app: App, argv: list[str]) -> int:
    """Executa um comando conhecido ou interpreta os argumentos como sites."""
    tokens = [token for token in argv if token != ""]
    if not tokens:
        app.ui.warning("Nada foi digitado.")
        return 2
    command = normalize_command(tokens[0])
    name = _COMMANDS.get(command)
    if name is not None:
        return _HANDLERS[name](app, tokens[1:])
    if tokens[0].startswith("-"):
        app.ui.error(f"Opção desconhecida: {clean_text(tokens[0])}")
        app.ui.hint("Use --help para ver as opções disponíveis.")
        return 2
    return open_entries(app, tokens)


def _open_targets(app: App, targets: Iterable[Target]) -> int:
    ordered: list[Target] = []
    seen: set[str] = set()
    for target in targets:
        key = target.url.casefold()
        if key in seen:
            continue
        seen.add(key)
        ordered.append(target)
    if not ordered:
        app.ui.warning("Nenhum endereço para abrir.")
        return 1

    if (
        app.interactive
        and not all(is_local_url(target.url) for target in ordered)
        and not app.browser.network_available()
    ):
        app.ui.warning(
            "Sem conexão aparente. Vou tentar abrir mesmo assim."
        )

    failures = 0
    opened_any = False
    total = len(ordered)
    for index, target in enumerate(ordered, 1):
        result = app.browser.open(target.url)
        if result.aviso:
            app.ui.warning(clean_text(result.aviso))
        if not result.ok:
            failures += 1
            app.ui.error(
                clean_text(result.erro)
                if result.erro
                else f"Não consegui abrir {label(target.url)}."
            )
            app.ui.hint(f"Endereço: {clean_text(target.url)}")
            app.ui.hint("Tente outro navegador com: config navegador")
            continue
        opened_any = True
        append_history(app.data, target.url)
        query = search_query(target.url)
        if query:
            append_search(app.data, query)
        extras = []
        if target.atalho:
            extras.append(f'atalho "{clean_text(target.atalho)}"')
        if target.autocompletado:
            extras.append("completei com .com")
        separator = " " + app.ui.symbol("·", "-") + " "
        suffix = (
            app.ui.style("  (" + separator.join(extras) + ")", "dim")
            if extras
            else ""
        )
        if query:
            message = f'Pesquisa aberta: "{query}"'
        else:
            message = (
                f"{label(target.url)} aberto no "
                f"{clean_text(app.browser.display_name)}"
            )
        prefix = (
            app.ui.style(f"[{index}/{total}] ", "dim")
            if total > 1
            else ""
        )
        app.ui.success(prefix + message + suffix)

    if opened_any and not app.save():
        failures += 1
    return 0 if failures == 0 else 1


def _open_one(app: App, url: str) -> int:
    return _open_targets(app, [Target(url=url)])


def open_entries(app: App, tokens: list[str]) -> int:
    """Interpreta uma ou mais entradas, com desambiguação de frases."""
    raw_entries = [token for token in tokens if clean_text(token)]
    if not raw_entries:
        app.ui.warning("Você não digitou nenhum site.")
        return 2

    entries = [clean_text(token) for token in raw_entries]
    resolved: list[tuple[str, Optional[Target]]] = [
        (display, resolve(raw, app.data.get("atalhos", {})))
        for raw, display in zip(raw_entries, entries)
    ]
    invalid = [entry for entry, target in resolved if target is None]
    valid = [target for _, target in resolved if target is not None]
    phrase = " ".join(entries)

    if len(entries) > 1 and app.interactive:
        if invalid:
            app.ui.warning("Alguns itens não parecem ser endereços de sites.")
            if app.ui.confirm(f'Pesquisar a frase "{phrase}" na web?', True):
                return _search(app, phrase)
            for item in invalid:
                app.ui.error(f'"{item}" não parece ser um site.')
            if not valid:
                return 1
            return _open_targets(app, valid)
        if all(target.autocompletado and not target.atalho for target in valid):
            app.ui.info("Várias palavras detectadas. O que você prefere?")
            app.ui.write(
                "  "
                + app.ui.style("1", "cyan")
                + ") Abrir como sites: "
                + ", ".join(label(target.url) for target in valid)
            )
            app.ui.write(
                "  "
                + app.ui.style("2", "cyan")
                + f') Pesquisar "{phrase}" em {_engine_name(app)}'
            )
            choice = app.ui.ask("  Escolha [1]: ").strip()
            if choice == "2":
                return _search(app, phrase)

    if invalid:
        for item in invalid:
            app.ui.error(f'"{item}" não parece ser o endereço de um site.')
            if app.interactive and len(entries) == 1:
                if app.ui.confirm("Quer pesquisar isso na web?", True):
                    return _search(app, item)
            elif not app.interactive:
                escaped = item.replace('"', '\\"')
                app.ui.hint(f'Para pesquisar: termsearch pesquisar "{escaped}"')
        if not valid:
            return 1
    return _open_targets(app, valid)


def _search(app: App, phrase: str) -> int:
    cleaned = clean_text(phrase)
    if not cleaned:
        app.ui.warning("Digite algo para pesquisar.")
        return 2
    engine = app.data.get("config", {}).get("motor_busca", "google")
    url = build_search_url(cleaned, engine)
    if not url:
        app.ui.error("Não consegui montar a pesquisa.")
        return 1
    ellipsis = app.ui.symbol("…", "...")
    app.ui.info(f'Pesquisando "{cleaned}" em {_engine_name(app)}{ellipsis}')
    return _open_one(app, url)


def cmd_search(app: App, args: list[str]) -> int:
    phrase = " ".join(args).strip()
    if not phrase:
        if not app.interactive:
            app.ui.error("Diga o que pesquisar.")
            app.ui.hint('Exemplo: termsearch pesquisar "python asyncio"')
            return 2
        phrase = app.ui.ask("  O que pesquisar? ").strip()
    return _search(app, phrase)


def _show_help(app: App, args: list[str]) -> int:
    if app.in_menu:
        app.ui.compact_header()
        app.ui.hint(
            "Dentro do menu, digite apenas o comando ou site "
            "(sem 'termsearch')."
        )
    else:
        app.ui.banner()
    app.ui.section("ABRIR E PESQUISAR")
    app.ui.help_row("termsearch", "abre o menu interativo")
    app.ui.help_row("termsearch youtube.com", "abre um site")
    app.ui.help_row("termsearch youtube", "completa com .com sozinho")
    app.ui.help_row("termsearch gh", "usa um atalho rápido")
    app.ui.help_row("termsearch youtube github", "abre vários sites")
    app.ui.help_row('termsearch pesquisar "termo"', "pesquisa na web")
    app.ui.help_row("termsearch historico [filtro]", "últimos sites")
    app.ui.help_row("termsearch pesquisas [filtro]", "últimas pesquisas")

    app.ui.section("ORGANIZAR")
    app.ui.help_row("termsearch favoritos [filtro]", "lista seus favoritos")
    app.ui.help_row(
        "termsearch favoritar [site]",
        "favorita (sem site = último aberto)",
    )
    app.ui.help_row("termsearch desfavoritar [n|site]", "remove um favorito")
    app.ui.help_row("termsearch atalhos", "lista os atalhos rápidos")
    app.ui.help_row("termsearch atalhos add nome site", "cria ou atualiza um atalho")
    app.ui.help_row("termsearch atalhos remover nome", "remove um atalho")

    app.ui.section("CONFIGURAÇÃO")
    app.ui.help_row("termsearch config", "configurações interativas")
    app.ui.help_row("termsearch config navegador chrome", "define o navegador")
    app.ui.help_row("termsearch config busca duckduckgo", "define o motor de busca")
    app.ui.help_row("termsearch limpar", "apaga histórico e pesquisas")
    app.ui.help_row("termsearch ajuda", "mostra esta ajuda")
    app.ui.help_row("termsearch --version", "mostra a versão")

    app.ui.section("DENTRO DO MENU")
    app.ui.help_row("hist / fav / atalhos / config", "navegação rápida")
    app.ui.help_row("? / q / 0", "ajuda / sair")
    app.ui.help_row("<site> ou <atalho>", "abre direto")

    app.ui.section("DADOS")
    app.ui.settings_row("Arquivo", pretty_path(app.store.path))
    app.ui.hint(
        f"Use {DATA_DIR_ENV} para escolher outra pasta. "
        "Favoritos e atalhos nunca são apagados por 'limpar'."
    )
    app.ui.blank()
    return 0


def _show_version(app: App, args: list[str]) -> int:
    app.ui.write(f"{APP_NAME} {VERSION}")
    return 0


def _render_history(app: App, entries: list[dict], query: str = "") -> None:
    favorites = favorite_urls(app.data)
    for index, entry in enumerate(entries, 1):
        url = str(entry.get("url", ""))
        app.ui.list_item(
            index,
            str(entry.get("rotulo") or label(url)),
            meta=format_date(str(entry.get("data", ""))),
            starred=url.casefold() in favorites,
            query=query,
        )


def _offer_open(app: App, entries: list[dict], noun: str = "abrir") -> int:
    if not app.interactive or not entries:
        return 0
    response = app.ui.ask(
        f"\n  Digite o número para {noun} (Enter para voltar): "
    ).strip()
    if not response:
        return 0
    if not response.isdigit() or not 1 <= int(response) <= len(entries):
        app.ui.warning("Número inválido.")
        return 1
    entry = entries[int(response) - 1]
    return _open_one(app, str(entry.get("url", "")))


def cmd_history(app: App, args: list[str]) -> int:
    history = app.data.get("historico", [])
    if not history:
        app.ui.empty(
            "Seu histórico está vazio.",
            "Abra um site, por exemplo: youtube.com",
        )
        return 0

    if args and args[0].isdigit():
        if len(args) > 1:
            app.ui.error("Uso: termsearch historico [filtro|número]")
            return 2
        items = unique_recent(history, limit=10)
        number = int(args[0])
        if not 1 <= number <= len(items):
            app.ui.error("Esse número não está no histórico.")
            return 1
        return _open_one(app, str(items[number - 1]["url"]))

    query = clean_text(" ".join(args))
    entries = unique_recent(history, limit=None)
    total = len(entries)
    if query:
        entries = [
            entry
            for entry in entries
            if matches(query, str(entry.get("rotulo", "")), str(entry.get("url", "")))
        ]
        total = len(entries)
        entries = entries[:20]
        title = "Histórico"
        meta = f"{total} resultado" + ("s" if total != 1 else "")
    else:
        entries = entries[:10]
        meta = f"{total} " + ("item" if total == 1 else "itens")
        title = "Histórico recente"

    if not entries:
        app.ui.empty(
            f'Nada encontrado para "{query}".',
            "Tente outro termo ou digite apenas: historico",
        )
        return 0
    app.ui.section(title, meta)
    _render_history(app, entries, query)
    if len(entries) < total and query:
        app.ui.hint(f"Mostrando os {len(entries)} mais recentes.")
    if app.interactive:
        app.ui.hint(f"{app.ui.symbol('★', '*')} = favorito")
        return _offer_open(app, entries)
    return 0


def _favorite_entries(app: App, query: str = "") -> list[dict]:
    favorites = list(app.data.get("favoritos", []))
    if query:
        favorites = [
            entry
            for entry in favorites
            if matches(query, str(entry.get("rotulo", "")), str(entry.get("url", "")))
        ]
    return favorites


def cmd_favorites(app: App, args: list[str]) -> int:
    if args:
        sub = normalize_command(args[0])
        if sub in ("add", "adicionar", "novo"):
            return cmd_favorite(app, args[1:])
        if sub in ("remover", "rm", "apagar", "excluir"):
            return cmd_unfavorite(app, args[1:])
        if args[0].isdigit():
            if len(args) > 1:
                app.ui.error("Uso: termsearch favoritos [filtro|número]")
                return 2
            favorites = list(app.data.get("favoritos", []))
            number = int(args[0])
            if not 1 <= number <= len(favorites):
                app.ui.error("Esse número não está nos favoritos.")
                return 1
            return _open_one(app, str(favorites[number - 1]["url"]))

    query = clean_text(" ".join(args))
    favorites = _favorite_entries(app, query)
    if not app.data.get("favoritos"):
        app.ui.empty(
            "Você ainda não tem favoritos.",
            "Adicione com: termsearch favoritar youtube.com",
        )
        return 0
    if not favorites:
        app.ui.empty(
            f'Nenhum favorito encontrado para "{query}".',
            "Digite apenas: favoritos",
        )
        return 0
    meta = f"{len(favorites)} favorito" + ("s" if len(favorites) != 1 else "")
    app.ui.section("Favoritos", meta)
    _render_history(app, favorites, query)
    app.ui.hint("Remover: termsearch desfavoritar <número ou site>")
    if app.interactive:
        return _offer_open(app, favorites)
    return 0


def _already_favorite(app: App, url: str, rotulo: str) -> bool:
    for entry in app.data.get("favoritos", []):
        if str(entry.get("url", "")).casefold() == url.casefold():
            return True
        if str(entry.get("rotulo", "")).casefold() == rotulo.casefold():
            return True
    return False


def cmd_favorite(app: App, args: list[str]) -> int:
    targets: list[Target] = []
    if args:
        had_error = False
        for text in args:
            target = resolve(text, app.data.get("atalhos", {}))
            if target is None:
                app.ui.error(
                    f'"{clean_text(text)}" não parece ser um site válido.'
                )
                had_error = True
            else:
                targets.append(target)
    else:
        recent = latest_site(app.data)
        if not recent:
            app.ui.empty(
                "Você ainda não abriu nenhum site.",
                "Use: termsearch favoritar youtube.com",
            )
            return 1
        app.ui.info(
            "Favoritando o último site aberto: "
            + app.ui.style(str(recent["rotulo"]), "bold")
        )
        targets.append(Target(url=str(recent["url"])))
        had_error = False

    if not targets:
        return 1
    changed = False
    for target in targets:
        rotulo = label(target.url)
        if _already_favorite(app, target.url, rotulo):
            app.ui.info(f"{rotulo} já está nos favoritos.")
            continue
        app.data.setdefault("favoritos", []).append(
            {
                "url": target.url,
                "rotulo": rotulo,
                "data": datetime.now().isoformat(timespec="seconds"),
            }
        )
        app.ui.success(f"{rotulo} foi adicionado aos favoritos.")
        changed = True
    if changed and not app.save():
        return 1
    return 1 if had_error else 0


def cmd_unfavorite(app: App, args: list[str]) -> int:
    favorites = list(app.data.get("favoritos", []))
    if not favorites:
        app.ui.info("Você não tem favoritos para remover.")
        return 0
    if not args:
        if not app.interactive:
            app.ui.error("Diga qual favorito remover.")
            app.ui.hint("Exemplo: termsearch desfavoritar 2")
            return 2
        app.ui.section("Remover favorito", f"{len(favorites)} no total")
        _render_history(app, favorites)
        response = app.ui.ask(
            "\n  Número ou site (Enter para cancelar): "
        ).strip()
        if not response:
            return 0
        args = response.split()

    remove_ids: set[int] = set()
    for text in args:
        if text.isdigit():
            number = int(text)
            if 1 <= number <= len(favorites):
                remove_ids.add(id(favorites[number - 1]))
            else:
                app.ui.warning(f"O número {number} não está nos favoritos.")
            continue
        target = resolve(text, app.data.get("atalhos", {}))
        name = label(target.url) if target else text
        found = False
        for entry in favorites:
            same_url = bool(target) and (
                str(entry.get("url", "")).casefold() == target.url.casefold()
            )
            same_name = (
                str(entry.get("rotulo", "")).casefold() == name.casefold()
            )
            if same_url or same_name:
                remove_ids.add(id(entry))
                found = True
        if not found:
            app.ui.warning(
                f'"{clean_text(text)}" não está nos favoritos.'
            )

    if not remove_ids:
        return 1
    removed = [entry for entry in favorites if id(entry) in remove_ids]
    app.data["favoritos"] = [
        entry for entry in favorites if id(entry) not in remove_ids
    ]
    if not app.save():
        return 1
    for entry in removed:
        app.ui.success(f'{entry.get("rotulo", "")} foi removido dos favoritos.')
    return 0


def _list_aliases(app: App, query: str = "") -> int:
    query = clean_text(query)
    shortcuts = app.data.get("atalhos", {})
    items = sorted(shortcuts.items())
    if query:
        items = [
            (name, url)
            for name, url in items
            if matches(query, name, label(url), url)
        ]
    app.ui.section(
        "Atalhos",
        f"{len(items)} atalho" + ("s" if len(items) != 1 else ""),
    )
    if not items:
        if query:
            app.ui.empty(f'Nenhum atalho encontrado para "{query}".')
        else:
            app.ui.empty(
                "Nenhum atalho criado ainda.",
                "Crie com: termsearch atalhos add nome site.com",
            )
        return 0
    for name, url in items:
        app.ui.alias_row(name, label(url))
    dot = app.ui.symbol("·", "-")
    app.ui.hint(
        f"Criar: atalhos add nome site.com  {dot}  "
        "Remover: atalhos remover nome"
    )
    return 0


def _create_alias(app: App, name: str, site: str) -> int:
    alias = name.strip().casefold()
    if not valid_alias(alias):
        app.ui.error(
            "O atalho deve começar com letra ou número e ter até 20 "
            "caracteres (letras, números, - ou _)."
        )
        return 2
    if alias in RESERVED_ALIASES:
        app.ui.error(f'"{alias}" é um comando do TermSearch. Escolha outro nome.')
        return 2
    target = parse_target(site)
    if target is None:
        app.ui.error(
            f'"{clean_text(site)}" não parece ser um site válido.'
        )
        return 1
    shortcuts = app.data.setdefault("atalhos", {})
    existed = alias in shortcuts
    shortcuts[alias] = target.url
    if not app.save():
        return 1
    if existed:
        app.ui.success(
            f"Atalho {alias} atualizado para {label(target.url)}."
        )
    else:
        arrow = app.ui.symbol("→", "->")
        app.ui.success(
            f"Atalho criado: {alias} {arrow} {label(target.url)}"
        )
    if alias in DEFAULT_SHORTCUTS and shortcuts[alias] != DEFAULT_SHORTCUTS[alias]:
        app.ui.hint("Esse era um atalho padrão; agora ele aponta para outro site.")
    return 0


def _remove_alias(app: App, name: str) -> int:
    alias = name.strip().casefold()
    shortcuts = app.data.setdefault("atalhos", {})
    if alias not in shortcuts:
        app.ui.error(f'Não existe o atalho "{clean_text(alias)}".')
        return 1
    del shortcuts[alias]
    if not app.save():
        return 1
    app.ui.success(f'Atalho "{alias}" removido.')
    return 0


def cmd_aliases(app: App, args: list[str]) -> int:
    if not args:
        return _list_aliases(app)
    sub = normalize_command(args[0])
    if sub in ("add", "adicionar", "novo", "criar"):
        if len(args) != 3:
            app.ui.error("Uso: termsearch atalhos add <nome> <site>")
            return 2
        return _create_alias(app, args[1], args[2])
    if sub in ("remover", "rm", "apagar", "excluir"):
        if len(args) != 2:
            app.ui.error("Uso: termsearch atalhos remover <nome>")
            return 2
        return _remove_alias(app, args[1])
    if sub in ("listar", "lista", "ls"):
        return _list_aliases(app, " ".join(args[1:]).strip())
    if len(args) == 1:
        return _list_aliases(app, args[0])
    app.ui.error(
        "Uso: termsearch atalhos [listar [filtro]] | "
        "add <nome> <site> | remover <nome>"
    )
    return 2


def cmd_clear(app: App, args: list[str]) -> int:
    history = app.data.get("historico", [])
    searches = app.data.get("pesquisas", [])
    if not history and not searches:
        app.ui.info("O histórico já está vazio.")
        return 0
    forced = any(
        normalize_command(arg) in ("sim", "s", "y", "yes", "confirmar")
        for arg in args
    )
    if not forced:
        if not app.interactive:
            app.ui.error("Confirmação necessária para limpar o histórico.")
            app.ui.hint("Use: termsearch limpar sim")
            return 2
        if not app.ui.confirm(
            "Apagar todo o histórico de sites e pesquisas? "
            "(favoritos e atalhos são mantidos)",
            False,
        ):
            app.ui.info("Tudo bem, nada foi apagado.")
            return 0
    app.data["historico"] = []
    app.data["pesquisas"] = []
    if not app.save():
        return 1
    app.ui.success("Histórico de sites e pesquisas limpo.")
    return 0


def _render_searches(app: App, entries: list[dict], query: str = "") -> None:
    for index, entry in enumerate(entries, 1):
        app.ui.list_item(
            index,
            str(entry.get("texto", "")),
            meta=format_date(str(entry.get("data", ""))),
            query=query,
        )


def _offer_search(app: App, entries: list[dict]) -> int:
    if not app.interactive:
        return 0
    response = app.ui.ask(
        "\n  Número para pesquisar de novo (Enter para voltar): "
    ).strip()
    if not response:
        return 0
    if not response.isdigit() or not 1 <= int(response) <= len(entries):
        app.ui.warning("Número inválido.")
        return 1
    return _search(app, str(entries[int(response) - 1].get("texto", "")))


def cmd_searches(app: App, args: list[str]) -> int:
    searches = app.data.get("pesquisas", [])
    if not searches:
        app.ui.empty(
            "Nenhuma pesquisa recente.",
            'Pesquise com: termsearch pesquisar "termo"',
        )
        return 0
    if args and args[0].isdigit():
        if len(args) > 1:
            app.ui.error("Uso: termsearch pesquisas [filtro|número]")
            return 2
        items = unique_searches(searches, limit=10)
        number = int(args[0])
        if not 1 <= number <= len(items):
            app.ui.error("Esse número não está nas pesquisas.")
            return 1
        return _search(app, str(items[number - 1]["texto"]))
    query = clean_text(" ".join(args))
    entries = unique_searches(searches, limit=None)
    total = len(entries)
    if query:
        entries = [
            entry for entry in entries if matches(query, str(entry.get("texto", "")))
        ]
        total = len(entries)
        entries = entries[:20]
    else:
        entries = entries[:10]
    if not entries:
        app.ui.empty(
            f'Nenhuma pesquisa encontrada para "{query}".',
            "Digite apenas: pesquisas",
        )
        return 0
    app.ui.section(
        "Pesquisas recentes",
        f"{total} pesquisa" + ("s" if total != 1 else ""),
    )
    _render_searches(app, entries, query)
    return _offer_search(app, entries)


_HANDLERS = {
    "help": _show_help,
    "version": _show_version,
    "history": cmd_history,
    "favorites": cmd_favorites,
    "favorite": cmd_favorite,
    "unfavorite": cmd_unfavorite,
    "aliases": cmd_aliases,
    "config": cmd_config,
    "clear": cmd_clear,
    "search": cmd_search,
    "searches": cmd_searches,
}
