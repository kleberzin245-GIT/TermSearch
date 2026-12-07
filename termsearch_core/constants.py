"""Constantes, valores padrão e metadados do TermSearch."""

from __future__ import annotations

APP_NAME = "TermSearch"
VERSION = "2.0.0"
DESCRIPTION = "Abra qualquer site direto do terminal."

DATA_DIR_ENV = "TERMSEARCH_DATA_DIR"
DEBUG_ENV = "TERMSEARCH_DEBUG"
SKIP_NETWORK_ENV = "TERMSEARCH_SKIP_NETWORK_CHECK"

MAX_HISTORY = 500
MAX_SEARCHES = 100
MAX_ALIAS_LENGTH = 20

# Atalhos iniciais. O usuário pode removê-los ou criar os seus.
DEFAULT_SHORTCUTS = {
    "yt": "https://youtube.com",
    "gh": "https://github.com",
    "gg": "https://google.com",
    "gm": "https://mail.google.com",
    "maps": "https://maps.google.com",
    "fb": "https://facebook.com",
    "ig": "https://instagram.com",
    "tw": "https://x.com",
    "li": "https://linkedin.com",
    "rd": "https://reddit.com",
    "wa": "https://web.whatsapp.com",
    "wiki": "https://wikipedia.org",
}

DEFAULT_CONFIG = {
    "navegador": "padrao",
    "motor_busca": "google",
}

SEARCH_ENGINES = {
    "google": {
        "nome": "Google",
        "url": "https://www.google.com/search?q={consulta}",
    },
    "duckduckgo": {
        "nome": "DuckDuckGo",
        "url": "https://duckduckgo.com/?q={consulta}",
    },
}

# Navegadores conhecidos. Os caminhos do Windows são relativos às variáveis
# de ambiente indicadas; os comandos são procurados no PATH.
BROWSERS = {
    "chrome": {
        "nome": "Google Chrome",
        "windows": [
            ("ProgramFiles", r"Google\Chrome\Application\chrome.exe"),
            ("ProgramFiles(x86)", r"Google\Chrome\Application\chrome.exe"),
            ("LOCALAPPDATA", r"Google\Chrome\Application\chrome.exe"),
        ],
        "comandos": [
            "google-chrome",
            "google-chrome-stable",
            "chrome",
            "chromium",
            "chromium-browser",
        ],
        "mac": "Google Chrome",
    },
    "firefox": {
        "nome": "Mozilla Firefox",
        "windows": [
            ("ProgramFiles", r"Mozilla Firefox\firefox.exe"),
            ("ProgramFiles(x86)", r"Mozilla Firefox\firefox.exe"),
        ],
        "comandos": ["firefox"],
        "mac": "Firefox",
    },
    "edge": {
        "nome": "Microsoft Edge",
        "windows": [
            ("ProgramFiles(x86)", r"Microsoft\Edge\Application\msedge.exe"),
            ("ProgramFiles", r"Microsoft\Edge\Application\msedge.exe"),
        ],
        "comandos": ["microsoft-edge", "microsoft-edge-stable", "msedge"],
        "mac": "Microsoft Edge",
    },
    "brave": {
        "nome": "Brave",
        "windows": [
            ("ProgramFiles", r"BraveSoftware\Brave-Browser\Application\brave.exe"),
            ("ProgramFiles(x86)", r"BraveSoftware\Brave-Browser\Application\brave.exe"),
            ("LOCALAPPDATA", r"BraveSoftware\Brave-Browser\Application\brave.exe"),
        ],
        "comandos": ["brave-browser", "brave", "brave-browser-stable"],
        "mac": "Brave Browser",
    },
    "opera": {
        "nome": "Opera",
        "windows": [
            ("LOCALAPPDATA", r"Programs\Opera\opera.exe"),
            ("ProgramFiles", r"Opera\opera.exe"),
        ],
        "comandos": ["opera"],
        "mac": "Opera",
    },
    "vivaldi": {
        "nome": "Vivaldi",
        "windows": [
            ("LOCALAPPDATA", r"Vivaldi\Application\vivaldi.exe"),
            ("ProgramFiles", r"Vivaldi\Application\vivaldi.exe"),
        ],
        "comandos": ["vivaldi", "vivaldi-stable"],
        "mac": "Vivaldi",
    },
    "safari": {
        "nome": "Safari",
        "windows": [],
        "comandos": [],
        "mac": "Safari",
        "somente_mac": True,
    },
}

# Aliases aceitos na linha de comando e no menu.
COMMAND_ALIASES = {
    "help": ("ajuda", "help", "h", "?"),
    "version": ("versao", "version", "v"),
    "history": ("historico", "hist"),
    "favorites": ("favoritos", "fav", "favs"),
    "favorite": ("favoritar",),
    "unfavorite": ("desfavoritar", "remover-favorito"),
    "aliases": ("atalho", "atalhos"),
    "config": ("config", "configuracao", "configuracoes"),
    "clear": ("limpar",),
    "search": ("pesquisar", "pesquisa", "buscar", "search"),
    "searches": ("pesquisas", "buscas"),
}

MENU_QUIT = ("q", "sair", "exit", "quit", "0")
MENU_CLEAR = ("tela", "limpar-tela", "cls", "clear")

RESERVED_ALIASES = (
    frozenset(
        alias
        for aliases in COMMAND_ALIASES.values()
        for alias in aliases
    )
    | frozenset(MENU_QUIT)
    | frozenset(MENU_CLEAR)
)
