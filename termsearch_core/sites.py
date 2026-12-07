"""Interpretação de sites, atalhos, rótulos e buscas na web."""

from __future__ import annotations

import ipaddress
import re
import unicodedata
from dataclasses import dataclass
from typing import Mapping, Optional
from urllib.parse import parse_qs, quote_plus, urlsplit

from .constants import MAX_ALIAS_LENGTH, SEARCH_ENGINES

_WORD_RE = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$", re.IGNORECASE)
_ALIAS_RE = re.compile(
    rf"^[a-z0-9][a-z0-9_-]{{0,{MAX_ALIAS_LENGTH - 1}}}$", re.IGNORECASE
)
_SCHEME_RE = re.compile(r"^([a-z][a-z0-9+.-]*):", re.IGNORECASE)
_ANSI_RE = re.compile(
    r"\x1b\[[0-?]*[ -/]*[@-~]"
    r"|\x1b\][^\x07]*(?:\x07|\x1b\\)"
    r"|\x1b[@-_]"
)
_BIDI_CONTROLS = frozenset(
    "\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069\u200e\u200f"
)


@dataclass(frozen=True)
class Target:
    """Um endereço resolvido que pode ser aberto no navegador."""

    url: str
    autocompletado: bool = False
    atalho: Optional[str] = None


def strip_controls(text: str) -> str:
    """Remove ANSI e caracteres que poderiam quebrar ou falsificar o terminal."""
    text = _ANSI_RE.sub("", text)
    return "".join(
        " "
        if unicodedata.category(char) in ("Cc", "Cs")
        or char in _BIDI_CONTROLS
        else char
        for char in text
    )


def clean_text(text: str) -> str:
    """Remove controles e normaliza espaços de um texto exibido ao usuário."""
    return " ".join(strip_controls(text).split())


def _has_unsafe_controls(text: str) -> bool:
    return any(
        unicodedata.category(char) in ("Cc", "Cs")
        or char in _BIDI_CONTROLS
        for char in text
    )


def fold(text: str) -> str:
    """Minúsculas, sem acentos, adequado para comparações."""
    decomposed = unicodedata.normalize("NFD", text)
    return "".join(
        char for char in decomposed if unicodedata.category(char) != "Mn"
    ).casefold()


def normalize_command(text: str) -> str:
    """'--Histórico' -> 'historico'."""
    return fold(text.strip()).lstrip("-")


def valid_alias(name: str) -> bool:
    """Confere o formato de um atalho (sem olhar a lista de reservados)."""
    return bool(_ALIAS_RE.fullmatch(name.strip()))


def is_ip(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
    except ValueError:
        return False
    return True


def valid_hostname(host: str) -> bool:
    """Valida domínios, IDN, localhost e endereços IP."""
    if not isinstance(host, str):
        return False
    candidate = host.strip().rstrip(".")
    if not candidate or len(candidate) > 253:
        return False
    if candidate.casefold() == "localhost" or is_ip(candidate):
        return True
    try:
        ascii_host = candidate.encode("idna").decode("ascii")
    except UnicodeError:
        return False
    labels = ascii_host.split(".")
    if len(labels) < 2:
        return False
    for label in labels:
        if not 1 <= len(label) <= 63:
            return False
        if label[0] == "-" or label[-1] == "-":
            return False
        if not re.fullmatch(r"[A-Za-z0-9-]+", label):
            return False
    # TLDs muito curtos ou numéricos quase sempre indicam erro de digitação.
    return len(labels[-1]) >= 2 and not labels[-1].isdigit()


def _port_ok(parsed) -> bool:
    try:
        port = parsed.port
    except ValueError:
        return False
    return port is None or 1 <= port <= 65535


def _looks_local(host: str) -> bool:
    candidate = host.rstrip(".").casefold()
    if candidate == "localhost":
        return True
    try:
        address = ipaddress.ip_address(candidate)
    except ValueError:
        return candidate.endswith(".local")
    return bool(
        address.is_loopback
        or address.is_private
        or address.is_link_local
        or address.is_unspecified
    )


def parse_target(text: str) -> Optional[Target]:
    """Transforma texto digitado em um Target http(s), ou None.

    Exemplos:
        youtube.com       -> https://youtube.com
        youtube           -> https://youtube.com (autocompletado)
        localhost:3000    -> http://localhost:3000
        https://x.com     -> usado como está
        javascript:...    -> None (esquemas não suportados)
    """
    if not isinstance(text, str):
        return None
    raw = text.strip().strip("\"'")
    if not raw or any(char.isspace() for char in raw):
        return None
    if _has_unsafe_controls(raw):
        return None

    scheme_match = _SCHEME_RE.match(raw)
    if "://" in raw:
        if not scheme_match or scheme_match.group(1).casefold() not in (
            "http",
            "https",
        ):
            return None
        try:
            parsed = urlsplit(raw)
        except ValueError:
            return None
        if not parsed.netloc or not parsed.hostname:
            return None
        if parsed.username is not None or parsed.password is not None:
            return None
        if not valid_hostname(parsed.hostname) or not _port_ok(parsed):
            return None
        return Target(url=raw)
    if scheme_match:
        # Pode ser host:porta (localhost:3000) ou um esquema não suportado
        # (javascript:, mailto:). Só segue adiante se o prefixo for um host.
        if not valid_hostname(scheme_match.group(1)):
            return None

    if raw.startswith("//"):
        raw = raw[2:]
        if not raw:
            return None

    try:
        parsed = urlsplit("//" + raw)
    except ValueError:
        return None
    if parsed.username is not None or parsed.password is not None:
        return None
    host = parsed.hostname
    if not host or not valid_hostname(host) or not _port_ok(parsed):
        # Talvez seja uma palavra única sem domínio.
        if _WORD_RE.fullmatch(raw):
            return Target(url=f"https://{raw.casefold()}.com", autocompletado=True)
        return None

    scheme = "http" if _looks_local(host) else "https"
    return Target(url=f"{scheme}://{raw}")


def resolve(text: str, shortcuts: Mapping[str, str]) -> Optional[Target]:
    """Resolve primeiro como atalho; depois como site comum."""
    key = text.strip().casefold()
    shortcut_target = shortcuts.get(key)
    if shortcut_target:
        target = parse_target(shortcut_target)
        if target:
            return Target(
                url=target.url,
                autocompletado=target.autocompletado,
                atalho=key,
            )
    return parse_target(text)


def build_search_url(query: str, engine: str = "google") -> Optional[str]:
    """Monta a URL de pesquisa no motor escolhido."""
    cleaned = " ".join(query.split())
    if not cleaned:
        return None
    info = SEARCH_ENGINES.get(engine) or SEARCH_ENGINES["google"]
    return info["url"].format(consulta=quote_plus(cleaned))


def search_query(url: str) -> Optional[str]:
    """Extrai o termo de uma URL de pesquisa conhecida (Google/DDG)."""
    try:
        parsed = urlsplit(url)
    except ValueError:
        return None
    host = (parsed.hostname or "").casefold().removeprefix("www.")
    path = parsed.path.rstrip("/")
    is_google = (
        host == "google.com"
        or host.startswith("google.")
        or ".google." in host
    )
    is_ddg = host == "duckduckgo.com"
    if not (
        (is_google and path == "/search")
        or (is_ddg and path in ("", "/html"))
    ):
        return None
    value = clean_text(parse_qs(parsed.query).get("q", [""])[0])
    return value or None


def label(url: str) -> str:
    """Rótulo curto e legível para uma URL."""
    query = search_query(url)
    if query:
        return f"Pesquisa: {query}"
    try:
        parsed = urlsplit(url)
    except ValueError:
        return url
    host = (parsed.hostname or "").removeprefix("www.")
    if not host:
        return clean_text(url)
    if ":" in host:
        host = f"[{host}]"
    port = ""
    try:
        default_port = 443 if parsed.scheme == "https" else 80
        if parsed.port and parsed.port != default_port:
            port = f":{parsed.port}"
    except ValueError:
        pass
    path = parsed.path.rstrip("/")
    text = host + port + path
    if parsed.query:
        text += "?" + parsed.query
    if parsed.fragment:
        text += "#" + parsed.fragment
    return clean_text(text) or clean_text(url)


def is_search_url(url: str) -> bool:
    return search_query(url) is not None


def is_local_url(url: str) -> bool:
    try:
        parsed = urlsplit(url)
    except ValueError:
        return False
    return bool(parsed.hostname and _looks_local(parsed.hostname))


def canonical_web_url(url: str) -> Optional[str]:
    """Normaliza e valida uma URL vinda de dados antigos."""
    target = parse_target(url)
    if target is None:
        return None
    if not target.url.casefold().startswith(("http://", "https://")):
        return None
    return target.url


def matches(query: str, *values: str) -> bool:
    """Verdadeiro quando todos os termos aparecem nos valores."""
    tokens = fold(query).split()
    if not tokens:
        return True
    haystack = fold(" ".join(value for value in values if value))
    return all(token in haystack for token in tokens)
