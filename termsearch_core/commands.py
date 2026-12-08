"""Comandos do TermSearch e roteamento de entradas."""

from __future__ import annotations

import shutil
from datetime import datetime
from typing import Any, Iterable, Optional

from .app import App
from .constants import (
    APP_NAME,
    COMMAND_ALIASES,
    DATA_DIR_ENV,
    DEFAULT_PREFIX_SEARCHES,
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
from .interactive import Navigator, is_tty
from .settings import cmd_config, engine_name as _engine_name
from .smart_search import interpret_input, rank_candidates
from .visual import truncate
from .sites import (
    Target,
    build_search_url,
    clean_text,
    fold,
    is_local_url,
    label,
    matches,
    normalize_command,
    parse_target,
    parse_search_prefix,
    resolve,
    sanitize_search_engines,
    search_query,
    strip_controls,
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
    config = app.data.get("config", {})
    request = parse_search_prefix(
        " ".join(tokens), config.get("motores_customizados", {})
    )
    if request is not None:
        return _search_request(app, request.query, request.url, request.name)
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
    ):
        with app.ui.spinner("Verificando conexão…"):
            online = app.browser.network_available()
        if not online:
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
    """Interpreta entradas: sites claros abrem; o resto vira pesquisa."""
    originals = [token for token in tokens if clean_text(token)]
    raw_entries = [clean_text(token) for token in originals]
    if not raw_entries:
        app.ui.warning("Você não digitou nenhum site.")
        return 2
    shortcuts = app.data.get("atalhos", {})
    for original in originals:
        if strip_controls(original) != original:
            app.ui.error(
                "A entrada contém caracteres de controle e não parece segura."
            )
            return 1
    interpretations = [
        interpret_input(entry, shortcuts) for entry in raw_entries
    ]

    if len(raw_entries) == 1:
        decision = interpretations[0]
        original = raw_entries[0]
        if decision.kind == "search" and (
            "://" in original or original.startswith("//")
        ):
            app.ui.error(f'"{original}" não parece ser um endereço válido.')
            app.ui.hint("Endereços com usuário, senha ou esquema inválido não abrem.")
            return 1
        return _open_entries_single(app, original, shortcuts)

    valid = [
        decision.target
        for decision in interpretations
        if decision.kind == "site" and decision.target is not None
    ]
    if len(valid) != len(interpretations):
        phrase = " ".join(raw_entries)
        app.ui.info(f'Interpretando como pesquisa: "{phrase}"')
        return _search(app, phrase)
    for decision in interpretations:
        if decision.note:
            app.ui.info(decision.note)
    if app.interactive and all(
        target.autocompletado and not target.atalho for target in valid
    ):
        phrase = " ".join(raw_entries)
        app.ui.info("Várias palavras detectadas. O que você prefere?")
        app.ui.write(
            "  "
            + app.ui.style("1", "accent")
            + ") Abrir como sites: "
            + ", ".join(label(target.url) for target in valid)
        )
        app.ui.write(
            "  "
            + app.ui.style("2", "accent")
            + f') Pesquisar "{phrase}" em {_engine_name(app)}'
        )
        choice = app.ui.ask("  Escolha [1]: ").strip()
        if choice == "2":
            return _search(app, phrase)
    return _open_targets(app, valid)


def _search_request(app: App, query: str, url: Optional[str], name: str) -> int:
    """Abre uma pesquisa já montada por prefixo de motor."""
    cleaned = clean_text(query)
    if not cleaned or not url:
        app.ui.warning("Digite algo para pesquisar.")
        return 2
    ellipsis = app.ui.symbol("…", "...")
    app.ui.info(
        f'Pesquisando no {clean_text(name) or _engine_name(app)}: '
        f'"{cleaned}"{ellipsis}'
    )
    status = _open_one(app, url)
    if status == 0 and search_query(url) is None:
        append_search(app.data, cleaned)
        app.save()
    return status


def _choose_input_kind(app: App, word: str) -> Optional[str]:
    """Em TTY real, deixa o usuário escolher entre pesquisar e abrir o site."""
    target = parse_target(word)
    if not (
        target is not None
        and app.interactive
        and is_tty(getattr(app.ui, "stdin", None))
        and is_tty(app.ui.stream)
    ):
        return None
    options = [
        ("search", f'Pesquisar "{word}" na web'),
        ("site", f"Abrir {label(target.url)}"),
    ]
    nav = Navigator(
        options,
        title=f'Como interpretar "{word}"?',
        stdin=app.ui.stdin,
        stdout=app.ui.stream,
        unicode=app.ui.unicode,
        match=lambda item, text: fold(text) in fold(item[1]),
        render=lambda item, number: f"{number}. {item[1]}",
        footer="Enter confirmar",
    )
    selected = nav.run()
    if selected is None:
        return "cancel"
    return options[selected][0]


def _open_entries_single(app: App, word: str, shortcuts: dict) -> int:
    decision = interpret_input(word, shortcuts)
    if decision.note:
        app.ui.info(decision.note)
    if decision.kind == "site" and decision.target is not None:
        return _open_targets(app, [decision.target])
    choice = _choose_input_kind(app, word)
    if choice == "site":
        target = parse_target(word)
        if target is not None:
            app.ui.info(f"Abrindo {label(target.url)}.")
            return _open_targets(app, [target])
    if choice == "cancel":
        return 0
    return _search(app, decision.query)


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
    app.ui.info(f'Pesquisando no {_engine_name(app)}: "{cleaned}"{ellipsis}')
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
    app.ui.help_row("termsearch yt: lofi", "pesquisa no YouTube")
    app.ui.help_row("termsearch buscar python", "busca local em tudo")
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
    app.ui.help_row("termsearch atalhos sugeridos", "sugere atalhos dos sites mais usados")

    app.ui.section("CONFIGURAÇÃO")
    app.ui.help_row("termsearch config", "configurações interativas")
    app.ui.help_row("termsearch config navegador chrome", "define o navegador")
    app.ui.help_row("termsearch config busca duckduckgo", "define o motor de busca")
    app.ui.help_row("termsearch config tema neon", "muda o tema visual")
    app.ui.help_row("termsearch config animacoes off", "desliga animações")
    app.ui.help_row("termsearch motores", "lista motores e prefixos")
    app.ui.help_row("termsearch limpar", "apaga histórico e pesquisas")
    app.ui.help_row("termsearch stats", "estatísticas dos seus dados")
    app.ui.help_row("termsearch backup", "copia seus dados para backups/")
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
    if not app.interactive:
        rows = []
        for index, entry in enumerate(entries, 1):
            url = str(entry.get("url", ""))
            star = app.ui.symbol("★", "*") if url.casefold() in favorites else ""
            rows.append(
                [
                    str(index),
                    f"{star} {entry.get('rotulo') or label(url)}".strip(),
                    format_date(str(entry.get("data", ""))),
                ]
            )
        app.ui.table(["#", "Site", "Quando"], rows)
        return
    for index, entry in enumerate(entries, 1):
        url = str(entry.get("url", ""))
        app.ui.list_item(
            index,
            str(entry.get("rotulo") or label(url)),
            meta=format_date(str(entry.get("data", ""))),
            starred=url.casefold() in favorites,
            query=query,
        )


def _entry_match(entry: dict, query: str) -> bool:
    haystack = fold(f"{entry.get('rotulo', '')} {entry.get('url', '')}")
    return fold(query) in haystack


def _navigate_entries(
    app: App, entries: list[dict], title: str, action: str
) -> Optional[int]:
    """Abre seletor de setas em TTY real; devolve None quando não aplicável."""
    if not (
        app.interactive
        and is_tty(getattr(app.ui, "stdin", None))
        and is_tty(app.ui.stream)
    ):
        return None
    nav = Navigator(
        entries,
        title=title,
        stdin=app.ui.stdin,
        stdout=app.ui.stream,
        unicode=app.ui.unicode,
        match=_entry_match,
        render=lambda entry, number: (
            f"{number:>3}  {entry.get('rotulo') or label(str(entry.get('url', '')))}"
            f"  {format_date(str(entry.get('data', '')))}"
        ),
        footer=f"Enter {action}",
    )
    return nav.run()


def _offer_open(app: App, entries: list[dict], noun: str = "abrir") -> int:
    if not app.interactive or not entries:
        return 0
    selected = _navigate_entries(app, entries, "Escolha um item", "abrir")
    if selected is not None:
        return _open_one(app, str(entries[selected].get("url", "")))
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


def _offer_search(app: App, entries: list[dict]) -> int:
    if not app.interactive:
        return 0
    selected = _navigate_entries(app, entries, "Pesquisas recentes", "pesquisar")
    if selected is not None:
        return _search(app, str(entries[selected].get("texto", "")))
    response = app.ui.ask(
        "\n  Número para pesquisar de novo (Enter para voltar): "
    ).strip()
    if not response:
        return 0
    if not response.isdigit() or not 1 <= int(response) <= len(entries):
        app.ui.warning("Número inválido.")
        return 1
    return _search(app, str(entries[int(response) - 1].get("texto", "")))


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
    if not app.interactive:
        app.ui.table(
            ["Atalho", "Destino"],
            [[name, label(url)] for name, url in items],
        )
    else:
        for name, url in items:
            app.ui.alias_row(name, label(url))
    dot = app.ui.symbol("·", "-")
    app.ui.hint(
        f"Criar: atalhos add nome site.com  {dot}  "
        "Remover: atalhos remover nome"
    )
    return 0


def _suggested_alias_name(url: str, taken: set[str]) -> str:
    """Deriva um nome de atalho livre a partir do domínio."""
    host = label(url).split(":")[0]
    slug = "".join(
        char for char in fold(host.split(".")[0]) if char.isalnum() or char in "-_"
    ).strip("-_")
    if not slug:
        slug = "site"
    candidates = [slug] + [f"{slug}{number}" for number in range(2, 100)]
    for candidate in candidates:
        name = candidate[:20].rstrip("-_")
        if (
            valid_alias(name)
            and name not in RESERVED_ALIASES
            and name.casefold() not in taken
        ):
            return name
    return ""


def _alias_suggestions(app: App, limit: int = 5) -> list[tuple[str, str, int]]:
    """Sites abertos ao menos 3 vezes e ainda sem atalho."""
    shortcuts = app.data.get("atalhos", {}) or {}
    taken = {str(name).casefold() for name in shortcuts}
    targets = {str(url).casefold() for url in shortcuts.values()}
    best: dict[str, dict[str, Any]] = {}
    history = app.data.get("historico", []) or []
    for entry in history:
        if not isinstance(entry, dict):
            continue
        url = str(entry.get("url", "")).strip()
        if not url or url.casefold() in targets or search_query(url):
            continue
        try:
            frequency = int(entry.get("frequencia", 1) or 1)
        except (TypeError, ValueError, OverflowError):
            frequency = 1
        key = url.casefold()
        current = best.get(key)
        if current is None or frequency > int(current["freq"]):
            best[key] = {"url": url, "freq": frequency}
    ranked = sorted(
        best.values(), key=lambda item: (-int(item["freq"]), str(item["url"]))
    )
    suggestions: list[tuple[str, str, int]] = []
    for item in ranked:
        if int(item["freq"]) < 3:
            break
        name = _suggested_alias_name(str(item["url"]), taken)
        if not name:
            continue
        taken.add(name)
        suggestions.append((name, str(item["url"]), int(item["freq"])))
        if len(suggestions) >= limit:
            break
    return suggestions


def _list_alias_suggestions(app: App) -> int:
    suggestions = _alias_suggestions(app)
    app.ui.section(
        "Atalhos sugeridos",
        f"{len(suggestions)} sugest" + ("ão" if len(suggestions) == 1 else "ões"),
    )
    if not suggestions:
        app.ui.empty(
            "Nenhuma sugestão por enquanto.",
            "Abra um site ao menos 3 vezes e volte aqui.",
        )
        return 0
    app.ui.table(
        ["Atalho sugerido", "Destino", "Usos"],
        [[name, label(url), f"{frequency}x"] for name, url, frequency in suggestions],
    )
    dot = app.ui.symbol("·", "-")
    app.ui.hint(f"Crie com: atalhos add <nome> <site>  {dot}  mínimo de 3 aberturas")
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
    if sub in ("sugeridos", "sugestões", "sugestoes", "sugerir"):
        return _list_alias_suggestions(app)
    if sub in ("listar", "lista", "ls"):
        return _list_aliases(app, " ".join(args[1:]).strip())
    if len(args) == 1:
        return _list_aliases(app, args[0])
    app.ui.error(
        "Uso: termsearch atalhos [listar [filtro]] | "
        "add <nome> <site> | remover <nome> | sugeridos"
    )
    return 2


def _stats_bytes(total: int) -> str:
    if total >= 1024 * 1024:
        return f"{total / (1024 * 1024):.1f} MB"
    if total >= 1024:
        return f"{total / 1024:.0f} KB"
    return f"{total} B"


def cmd_stats(app: App, args: list[str]) -> int:
    """Resumo dos dados locais: contagens, arquivo e sites mais abertos."""
    if args:
        app.ui.error("Uso: termsearch stats")
        return 2
    history = app.data.get("historico", [])
    if not isinstance(history, list):
        history = []
    searches = app.data.get("pesquisas", [])
    if not isinstance(searches, list):
        searches = []
    favorites = app.data.get("favoritos", [])
    if not isinstance(favorites, list):
        favorites = []
    shortcuts = app.data.get("atalhos", {})
    if not isinstance(shortcuts, dict):
        shortcuts = {}
    unique = unique_recent(history, limit=None) if history else []
    top: dict[str, int] = {}
    for entry in history:
        if not isinstance(entry, dict):
            continue
        url = str(entry.get("url", "")).strip()
        if not url:
            continue
        try:
            frequency = max(1, int(entry.get("frequencia", 1) or 1))
        except (TypeError, ValueError, OverflowError):
            frequency = 1
        top[url] = max(top.get(url, 0), frequency)
    ranked = sorted(top.items(), key=lambda item: (-item[1], item[0].casefold()))[:5]
    try:
        size = app.store.path.stat().st_size
    except OSError:
        size = 0
    app.ui.section("Suas estatísticas", "dados locais")
    app.ui.write(f"  {'Histórico':<14} {len(history)} abertura(s)")
    app.ui.write(f"  {'Sites únicos':<14} {len(unique)}")
    app.ui.write(f"  {'Pesquisas':<14} {len(searches)}")
    app.ui.write(f"  {'Favoritos':<14} {len(favorites)}")
    app.ui.write(f"  {'Atalhos':<14} {len(shortcuts)}")
    app.ui.write(
        f"  {'Arquivo':<14} {truncate(pretty_path(app.store.path), max(10, app.ui.width - 34))} ({_stats_bytes(size)})"
    )
    if ranked:
        app.ui.blank()
        app.ui.write("  " + app.ui.style("MAIS USADOS", "accent", "bold"))
        for url, frequency in ranked:
            app.ui.write(f"    {truncate(label(url), max(10, app.ui.width - 12))} — {frequency}x")
    app.ui.hint("Tudo fica só no seu computador :)")
    return 0


def cmd_backup(app: App, args: list[str]) -> int:
    """Copia o data.json atual para backups/ com carimbo de data/hora."""
    if args:
        app.ui.error("Uso: termsearch backup")
        return 2
    if not app.save():
        return 1
    backups = app.store.path.parent / "backups"
    try:
        backups.mkdir(parents=True, exist_ok=True)
        target = backups / f"data-{datetime.now().strftime('%Y%m%d-%H%M%S')}.json"
        shutil.copy2(app.store.path, target)
    except OSError as exc:
        app.ui.error(f"Não consegui salvar a cópia: {exc}")
        return 1
    app.ui.success(f"Cópia salva: {pretty_path(target)}")
    return 0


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
    if not app.interactive:
        rows = [
            [
                str(index),
                str(entry.get("texto", "")),
                format_date(str(entry.get("data", ""))),
            ]
            for index, entry in enumerate(entries, 1)
        ]
        app.ui.table(["#", "Pesquisa", "Quando"], rows)
        return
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


def _render_motors(app: App, engines: list[tuple[str, str, str]]) -> None:
    app.ui.table(
        ["Prefixo", "Motor", "Modelo"],
        [[f"{prefix}:", name, url] for prefix, name, url in engines],
    )


def cmd_motors(app: App, args: list[str]) -> int:
    """Lista, adiciona e remove motores de busca por prefixo."""
    config = app.data.setdefault("config", {})
    customs = config.setdefault("motores_customizados", {})
    sub = normalize_command(args[0]) if args else ""

    if not args or sub in ("listar", "lista", "ls"):
        engines = [
            (prefix, str(info.get("nome", prefix)), str(info.get("url", "")))
            for prefix, info in DEFAULT_PREFIX_SEARCHES.items()
        ]
        engines += [
            (prefix, str(info.get("nome", prefix)), str(info.get("url", "")))
            for prefix, info in customs.items()
        ]
        engines.sort(key=lambda row: row[0])
        app.ui.section(
            "Motores de busca",
            f"{len(engines)} prefixo" + ("s" if len(engines) != 1 else ""),
        )
        _render_motors(app, engines)
        dot = app.ui.symbol("·", "-")
        app.ui.hint(
            f"Usar: yt: termo  {dot}  "
            "Adicionar: motores add prefixo https://site/busca?q={q}"
        )
        return 0

    if sub in ("add", "adicionar", "novo", "criar"):
        if len(args) not in (3, 4):
            app.ui.error(
                "Uso: termsearch motores add <prefixo> <url com {q}> [nome]"
            )
            return 2
        prefix = args[1].strip().casefold()
        template = args[2].strip()
        name = clean_text(" ".join(args[3:])) if len(args) == 4 else ""
        cleaned = sanitize_search_engines(
            {prefix: {"nome": name, "url": template}}
        )
        if prefix not in cleaned:
            app.ui.error(
                "Prefixo ou modelo inválido. Use http(s) e exatamente "
                "um {q} na URL."
            )
            return 2
        customs[prefix] = cleaned[prefix]
        if not app.save():
            return 1
        app.ui.success(f'Motor "{prefix}" salvo: {cleaned[prefix]["nome"]}.')
        app.ui.hint(f"Teste com: termsearch {prefix}: seu termo")
        return 0

    if sub in ("remover", "rm", "apagar", "excluir"):
        if len(args) != 2:
            app.ui.error("Uso: termsearch motores remover <prefixo>")
            return 2
        prefix = args[1].strip().casefold()
        if prefix not in customs:
            app.ui.warning(f'Não existe motor personalizado "{prefix}".')
            return 1
        del customs[prefix]
        if not app.save():
            return 1
        app.ui.success(f'Motor personalizado "{prefix}" removido.')
        return 0

    app.ui.error(
        "Uso: termsearch motores [listar] | add <prefixo> <url com {q}> "
        "| remover <prefixo>"
    )
    return 2


def _local_candidates(app: App) -> list[dict]:
    """Reúne histórico, favoritos, atalhos e pesquisas para a busca global."""
    shortcuts = app.data.get("atalhos", {})
    favorites = [entry for entry in app.data.get("favoritos", []) if isinstance(entry, dict)]
    favorite_urls_set = {
        str(entry.get("url", "")).casefold() for entry in favorites
    }
    candidates: list[dict] = []
    for entry in favorites:
        url = str(entry.get("url", ""))
        candidates.append(
            {
                "tipo": "favorito",
                "titulo": str(entry.get("rotulo") or label(url)),
                "text": f"{entry.get('rotulo', '')} {label(url)} {url}",
                "url": url,
                "data": str(entry.get("data", "")),
                "frequencia": int(entry.get("frequencia", 1) or 1),
                "last_used": entry.get("data"),
            }
        )
    for entry in unique_recent(app.data.get("historico", []), limit=None):
        url = str(entry.get("url", ""))
        if url.casefold() in favorite_urls_set:
            continue
        candidates.append(
            {
                "tipo": "histórico",
                "titulo": str(entry.get("rotulo") or label(url)),
                "text": f"{entry.get('rotulo', '')} {label(url)} {url}",
                "url": url,
                "data": str(entry.get("data", "")),
                "frequencia": int(entry.get("frequencia", 1) or 1),
                "last_used": entry.get("data"),
            }
        )
    for name, url in shortcuts.items():
        candidates.append(
            {
                "tipo": "atalho",
                "titulo": f"{name}  {label(url)}",
                "text": f"{name} {label(url)} {url}",
                "url": url,
                "atalho": name,
                "frequencia": 1,
            }
        )
    for entry in unique_searches(app.data.get("pesquisas", []), limit=None):
        text = str(entry.get("texto", ""))
        candidates.append(
            {
                "tipo": "pesquisa",
                "titulo": text,
                "text": text,
                "url": "",
                "data": str(entry.get("data", "")),
                "frequencia": int(entry.get("frequencia", 1) or 1),
                "last_used": entry.get("data"),
            }
        )
    return candidates


def _render_find(app: App, items: list[dict], query: str) -> None:
    symbols = {
        "favorito": app.ui.symbol("★", "*"),
        "histórico": app.ui.symbol("↺", "<"),
        "atalho": app.ui.symbol("⌁", ">"),
        "pesquisa": app.ui.symbol("⌕", "?"),
    }
    for index, item in enumerate(items, 1):
        kind = str(item.get("tipo", "item"))
        mark = symbols.get(kind, "-")
        detail = kind
        date = format_date(str(item.get("data", "")))
        if date:
            detail += f"  {date}"
        app.ui.list_item(
            index,
            str(item.get("titulo", "")),
            meta=f"{mark} {detail}",
            query=query,
        )


def _offer_find(app: App, items: list[dict]) -> int:
    if not app.interactive or not items:
        return 0
    if (
        is_tty(getattr(app.ui, "stdin", None))
        and is_tty(app.ui.stream)
    ):
        nav = Navigator(
            items,
            title="Busca local",
            stdin=app.ui.stdin,
            stdout=app.ui.stream,
            unicode=app.ui.unicode,
            match=lambda item, text: fold(text) in fold(str(item.get("text", ""))),
            render=lambda item, number: (
                f"{number:>3}  [{item.get('tipo')}] {item.get('titulo')}"
            ),
            footer="Enter abrir",
        )
        selected = nav.run()
        if selected is None:
            return 0
        return _run_find_item(app, items[selected])
    response = app.ui.ask(
        "\n  Número para abrir (Enter para voltar): "
    ).strip()
    if not response:
        return 0
    if not response.isdigit() or not 1 <= int(response) <= len(items):
        app.ui.warning("Número inválido.")
        return 1
    return _run_find_item(app, items[int(response) - 1])


def _run_find_item(app: App, item: dict) -> int:
    if item.get("tipo") == "pesquisa":
        return _search(app, str(item.get("titulo", "")))
    return _open_one(app, str(item.get("url", "")))


def cmd_find(app: App, args: list[str]) -> int:
    """Busca global por histórico, favoritos, atalhos e pesquisas locais."""
    query = clean_text(" ".join(args))
    if not query:
        app.ui.error("Diga o que buscar.")
        app.ui.hint('Exemplo: termsearch buscar python')
        return 2
    candidates = _local_candidates(app)
    if not candidates:
        app.ui.empty(
            "Ainda não há dados locais para buscar.",
            "Abra sites, pesquise ou crie atalhos primeiro.",
        )
        return 0
    ranked = rank_candidates(query, candidates, limit=20)
    if not ranked:
        app.ui.empty(
            f'Nada encontrado para "{query}".',
            "Tente parte do nome, um atalho ou pesquise na web: "
            f'termsearch pesquisar "{query}"',
        )
        return 0
    app.ui.section(
        "Busca local",
        f'{len(ranked)} resultado' + ("s" if len(ranked) != 1 else ""),
    )
    _render_find(app, ranked, query)
    kinds = {str(item.get("tipo")) for item in ranked}
    dot = app.ui.symbol("·", "-")
    app.ui.hint(
        "Tipos: "
        + ", ".join(sorted(kinds))
        + f"  {dot}  Enter ou número para abrir"
    )
    return _offer_find(app, ranked)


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
    "find": cmd_find,
    "searches": cmd_searches,
    "motors": cmd_motors,
    "stats": cmd_stats,
    "backup": cmd_backup,
}
