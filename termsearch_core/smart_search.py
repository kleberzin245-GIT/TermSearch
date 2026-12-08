"""Correspondência aproximada e ranking local de candidatos."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from difflib import SequenceMatcher
from typing import Any, Iterable, Mapping, Optional
from urllib.parse import urlsplit

from .sites import (
    Target,
    fold,
    parse_target,
    resolve,
    valid_hostname,
)

_WORDS = re.compile(r"[\w]+", re.UNICODE)
_MIN_FUZZY_SCORE = 0.55

# Sites populares que merecem o atalho implícito ".com". Palavras comuns
# ficam de fora: "python" vira pesquisa, não python.com.
KNOWN_SITE_WORDS = frozenset(
    {
        "youtube",
        "github",
        "google",
        "facebook",
        "instagram",
        "twitter",
        "linkedin",
        "reddit",
        "wikipedia",
        "whatsapp",
        "gmail",
        "amazon",
        "netflix",
        "twitch",
        "discord",
        "stackoverflow",
        "maps",
        "mercadolivre",
        "chatgpt",
        "openai",
        "globo",
        "uol",
        "terra",
        "folha",
        "estadao",
        "ifood",
        "spotify",
        "tiktok",
        "pinterest",
        "telegram",
        "notion",
        "figma",
        "canva",
        "medium",
        "devto",
    }
)


@dataclass(frozen=True)
class Interpretation:
    """Decisão sobre o que fazer com uma entrada digitada."""

    kind: str  # "site" ou "search"
    query: str
    target: Optional[Target] = None
    note: str = ""


def _explicit_site(text: str) -> bool:
    if "://" in text or text.startswith("//"):
        return True
    if any(char.isspace() for char in text):
        return False
    if ":" in text:
        return True
    if "." in text:
        try:
            parsed = urlsplit("//" + text)
        except ValueError:
            return False
        host = parsed.hostname or ""
        return bool(host and valid_hostname(host))
    return False


def _best_shortcut(
    word: str, shortcuts: Mapping[str, str]
) -> tuple[float, str, str]:
    best_score = 0.0
    best_name = ""
    best_url = ""
    for name, url in shortcuts.items():
        if not isinstance(name, str) or not isinstance(url, str):
            continue
        score = fuzzy_score(word, name)
        if score > best_score:
            best_score, best_name, best_url = score, name, url
    return best_score, best_name, best_url


def interpret_input(text: str, shortcuts: Mapping[str, str]) -> Interpretation:
    """Interpreta URL, domínio, atalho, erro de digitação ou termo de busca."""
    cleaned = " ".join(text.split())
    if not cleaned:
        return Interpretation("search", "")

    key = cleaned.casefold()
    if key in shortcuts:
        target = resolve(cleaned, shortcuts)
        if target is not None:
            return Interpretation(
                "site",
                cleaned,
                target,
                f'Usando o atalho "{key}".',
            )

    if " " in cleaned:
        return Interpretation("search", cleaned)

    if _explicit_site(cleaned):
        target = parse_target(cleaned)
        if target is not None:
            return Interpretation("site", cleaned, target)

    normalized = fold(cleaned)
    if normalized in KNOWN_SITE_WORDS:
        target = parse_target(cleaned)
        if target is not None:
            return Interpretation(
                "site",
                cleaned,
                target,
                f"Completei o endereço para {cleaned.casefold()}.com.",
            )

    score, name, url = _best_shortcut(normalized, shortcuts)
    if score >= 0.78 and url:
        target = parse_target(url)
        if target is not None:
            suggestion = f'{name} ({target.url.split("://", 1)[-1]})'
            return Interpretation(
                "site",
                cleaned,
                Target(
                    url=target.url,
                    autocompletado=False,
                    atalho=name,
                ),
                f'Você quis dizer "{suggestion}"?',
            )

    best_word = ""
    best_score = 0.0
    for candidate in KNOWN_SITE_WORDS:
        candidate_score = fuzzy_score(normalized, candidate)
        if candidate_score > best_score:
            best_word, best_score = candidate, candidate_score
    if best_score >= 0.78:
        target = parse_target(best_word)
        if target is not None:
            return Interpretation(
                "site",
                cleaned,
                target,
                f'Você quis dizer "{best_word}.com"?',
            )

    return Interpretation("search", cleaned)


def _words(value: str) -> list[str]:
    # Separa limites CamelCase antes de remover acentos e caixa.
    value = re.sub(r"(?<=[a-z])(?=[A-Z])", " ", value)
    return _WORDS.findall(fold(value))


def _token_score(query: str, candidate: str) -> float:
    if query == candidate:
        return 1.0
    if candidate.startswith(query):
        return 0.92
    if query in candidate:
        return 0.82
    ratio = SequenceMatcher(None, query, candidate).ratio()
    # Palavras curtas geram falsos positivos em SequenceMatcher ("lofi" vs
    # "linkedin"). Só aceitamos erro de digitação quando o início combina.
    if len(query) <= 4 and not candidate.startswith(query[:2]):
        ratio *= 0.5
    return ratio


def fuzzy_score(query: str, text: str) -> float:
    """Retorna similaridade entre 0 e 1, tolerando acentos e pequenos erros."""
    query_words = _words(query)
    text_words = _words(text)
    if not query_words or not text_words:
        return 0.0

    query_key = " ".join(query_words)
    text_key = " ".join(text_words)
    if query_key == text_key:
        return 1.0
    if text_key.startswith(query_key):
        return 0.94
    if query_key in text_key:
        return 0.84

    scores = []
    for word in query_words:
        best = max(_token_score(word, item) for item in text_words)
        if best < _MIN_FUZZY_SCORE:
            # Sigla: "gh" corresponde a "GitHub".
            initials = "".join(item[0] for item in text_words if item)
            acronym_score = 0.78 if initials.startswith(word) else 0.0
            best = max(best, acronym_score)
        if best < _MIN_FUZZY_SCORE:
            return 0.0
        scores.append(best)

    return sum(scores) / len(scores)


def _candidate_text(candidate: Mapping[str, Any]) -> str:
    for key in ("text", "value", "rotulo", "url", "nome", "titulo"):
        value = candidate.get(key)
        if isinstance(value, str) and value:
            return value
    return ""


def _as_utc(value: Any) -> Optional[datetime]:
    if isinstance(value, datetime):
        moment = value
    elif isinstance(value, str) and value.strip():
        try:
            moment = datetime.fromisoformat(value.strip())
        except ValueError:
            return None
    else:
        return None
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=timezone.utc)
    try:
        return moment.astimezone(timezone.utc)
    except (OverflowError, OSError, ValueError):
        return None


def _now_utc(now: Optional[datetime]) -> datetime:
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    return current.astimezone(timezone.utc)


def rank_candidates(
    query: str,
    candidates: Iterable[Mapping[str, Any]],
    *,
    limit: Optional[int] = None,
    now: Optional[datetime] = None,
) -> list[dict[str, Any]]:
    """Filtra e ordena cópias por semelhança, frequência e recência."""
    cleaned_query = " ".join(query.split())
    if not cleaned_query:
        return []
    current = _now_utc(now)
    ranked: list[tuple[float, float, float, int, dict[str, Any]]] = []

    for position, raw in enumerate(candidates):
        if not isinstance(raw, Mapping):
            continue
        text = _candidate_text(raw)
        score = fuzzy_score(cleaned_query, text)
        if not score:
            continue
        try:
            frequency = max(0, int(raw.get("frequency", raw.get("frequencia", 0))))
        except (TypeError, ValueError, OverflowError):
            frequency = 0
        used = _as_utc(raw.get("last_used", raw.get("data")))
        if used is None:
            recency = 0.0
        else:
            age_days = max(0.0, (current - used).total_seconds() / 86400)
            recency = 5.0 / (1.0 + age_days / 7.0)
        popularity = min(math.log1p(frequency), 5.0)
        ranking_score = score * 100.0 + popularity + recency
        item = dict(raw)
        item["match_score"] = score
        item["ranking_score"] = ranking_score
        ranked.append((ranking_score, score, recency, -position, item))

    ranked.sort(key=lambda row: row[:4], reverse=True)
    result = [row[4] for row in ranked]
    return result if limit is None else result[: max(0, limit)]
