"""Persistência local de histórico, favoritos, atalhos e configuração."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional

from .constants import (
    DATA_DIR_ENV,
    DATA_VERSION,
    DEFAULT_CONFIG,
    DEFAULT_SHORTCUTS,
    MAX_HISTORY,
    MAX_SEARCHES,
    RESERVED_ALIASES,
    SEARCH_ENGINES,
)
from .sites import (
    canonical_web_url,
    clean_text,
    fold,
    is_search_url,
    label,
    strip_controls,
    sanitize_search_engines,
    valid_alias,
)
from .visual import normalize_theme


class DataError(Exception):
    """Falha ao gravar o arquivo de dados."""


@dataclass
class LoadResult:
    data: dict[str, Any]
    warning: Optional[str] = None


def default_data_dir(environ: Optional[Mapping[str, str]] = None) -> Path:
    env = os.environ if environ is None else environ
    override = env.get(DATA_DIR_ENV, "").strip()
    if override:
        return Path(override).expanduser()
    return Path.home() / ".termsearch"


def default_data() -> dict[str, Any]:
    config = dict(DEFAULT_CONFIG)
    config["motores_customizados"] = {}
    return {
        "versao_dados": DATA_VERSION,
        "historico": [],
        "favoritos": [],
        "pesquisas": [],
        "atalhos": dict(DEFAULT_SHORTCUTS),
        "config": config,
    }


def _now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _clean_entry(raw: Any) -> Optional[dict[str, str]]:
    if not isinstance(raw, dict):
        return None
    url = canonical_web_url(raw.get("url", ""))
    if not url:
        return None
    rotulo = raw.get("rotulo")
    if not isinstance(rotulo, str) or not rotulo.strip():
        rotulo = label(url)
    rotulo = clean_text(rotulo)[:300] or label(url)
    data = raw.get("data")
    try:
        frequency = max(1, int(raw.get("frequencia", raw.get("frequency", 1))))
    except (TypeError, ValueError, OverflowError):
        frequency = 1
    return {
        "url": url,
        "rotulo": rotulo,
        "data": data if isinstance(data, str) else "",
        "frequencia": frequency,
    }


def _sanitize_entries(raw: Any, limit: Optional[int] = None) -> list[dict[str, str]]:
    if not isinstance(raw, list):
        return []
    entries: list[dict[str, str]] = []
    for item in raw:
        entry = _clean_entry(item)
        if entry is not None:
            entries.append(entry)
    if limit is not None:
        entries = entries[-limit:]
    return entries


def _sanitize_shortcuts(raw: Any) -> dict[str, str]:
    if not isinstance(raw, dict):
        return dict(DEFAULT_SHORTCUTS)
    shortcuts: dict[str, str] = {}
    for name, value in raw.items():
        if not isinstance(name, str) or not isinstance(value, str):
            continue
        name = name.strip().casefold()
        if name in RESERVED_ALIASES or not valid_alias(name):
            continue
        target = canonical_web_url(value)
        if target:
            shortcuts[name] = target
    return shortcuts


def _sanitize_config(raw: Any) -> dict[str, Any]:
    config: dict[str, Any] = dict(DEFAULT_CONFIG)
    if not isinstance(raw, dict):
        return config
    browser = raw.get("navegador")
    if isinstance(browser, str):
        browser = strip_controls(browser).strip()
        if browser:
            config["navegador"] = browser
    engine = raw.get("motor_busca")
    if isinstance(engine, str) and engine in SEARCH_ENGINES:
        config["motor_busca"] = engine
    theme = raw.get("tema")
    if isinstance(theme, str):
        config["tema"] = normalize_theme(theme)
    animations = raw.get("animacoes")
    if isinstance(animations, bool):
        config["animacoes"] = "on" if animations else "off"
    elif isinstance(animations, str):
        config["animacoes"] = (
            "on" if animations.strip().casefold() in ("on", "sim", "true", "1")
            else "off"
        )
    config["motores_customizados"] = sanitize_search_engines(
        raw.get("motores_customizados")
    )
    for key, value in raw.items():
        if key not in config:
            config[key] = value
    return config


def _iter_search_entries(raw: Any) -> Iterable[dict[str, str]]:
    """Normaliza pesquisas novas e o formato legado (lista de strings)."""
    if not isinstance(raw, list):
        return
    for item in raw:
        if isinstance(item, str):
            text, date = item, ""
            frequency = 1
        elif isinstance(item, Mapping):
            text = item.get("texto")
            date = item.get("data", "")
            try:
                frequency = max(
                    1, int(item.get("frequencia", item.get("frequency", 1)))
                )
            except (TypeError, ValueError, OverflowError):
                frequency = 1
        else:
            continue
        if not isinstance(text, str):
            continue
        text = clean_text(text)[:300]
        if not text:
            continue
        yield {
            "texto": text,
            "data": date if isinstance(date, str) else "",
            "frequencia": frequency,
        }


def _sanitize_searches(raw: Any) -> list[dict[str, str]]:
    return list(_iter_search_entries(raw))[-MAX_SEARCHES:]


def sanitize_data(raw: Any) -> dict[str, Any]:
    """Valida dados carregados, preservando chaves desconhecidas."""
    if not isinstance(raw, dict):
        return default_data()
    data = {
        key: value
        for key, value in raw.items()
        if key
        not in {
            "versao_dados",
            "historico",
            "favoritos",
            "pesquisas",
            "atalhos",
            "config",
        }
    }
    data["versao_dados"] = DATA_VERSION
    data["historico"] = _sanitize_entries(raw.get("historico"), MAX_HISTORY)
    data["favoritos"] = _dedupe_entries(
        _sanitize_entries(raw.get("favoritos"))
    )
    data["pesquisas"] = _sanitize_searches(raw.get("pesquisas"))
    data["atalhos"] = _sanitize_shortcuts(raw.get("atalhos"))
    data["config"] = _sanitize_config(raw.get("config"))
    return data


def _dedupe_entries(entries: Iterable[dict[str, str]]) -> list[dict[str, str]]:
    seen: set[str] = set()
    result: list[dict[str, str]] = []
    for entry in entries:
        key = entry["url"].casefold()
        if key in seen:
            continue
        seen.add(key)
        result.append(entry)
    return result


class DataStore:
    """Leitura e gravação atômica do arquivo data.json."""

    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = Path(path) if path is not None else default_data_dir() / "data.json"

    def load(self) -> LoadResult:
        if not self.path.exists():
            return LoadResult(default_data())
        try:
            text = self.path.read_text(encoding="utf-8")
        except (OSError, UnicodeError) as exc:
            return LoadResult(
                default_data(),
                f"Não consegui ler {self.path}: {exc}. Comecei com dados vazios.",
            )
        try:
            raw = json.loads(text)
        except (json.JSONDecodeError, UnicodeError, RecursionError):
            backup = self._backup_corrupt()
            if backup is not None:
                warning = (
                    "Seu arquivo de dados estava corrompido. Guardei uma cópia "
                    f"em {backup.name} e comecei um novo."
                )
            else:
                warning = (
                    "Seu arquivo de dados estava corrompido e não consegui "
                    "guardar uma cópia. Comecei com dados vazios."
                )
            return LoadResult(default_data(), warning)
        if not isinstance(raw, dict):
            backup = self._backup_corrupt()
            detail = (
                f" Guardei uma cópia em {backup.name}."
                if backup is not None
                else ""
            )
            return LoadResult(
                default_data(),
                "O arquivo de dados não tinha o formato esperado." + detail,
            )
        return LoadResult(sanitize_data(raw))

    def _backup_corrupt(self) -> Optional[Path]:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        candidate = self.path.with_name(
            f"{self.path.name}.corrupt-{stamp}.bak"
        )
        counter = 1
        while candidate.exists():
            candidate = self.path.with_name(
                f"{self.path.name}.corrupt-{stamp}-{counter}.bak"
            )
            counter += 1
        try:
            self.path.replace(candidate)
        except OSError:
            try:
                shutil.copy2(self.path, candidate)
            except OSError:
                return None
        return candidate

    def save(self, data: dict[str, Any]) -> None:
        """Grava de forma atômica e com permissões restritas."""
        try:
            self.path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            payload = json.dumps(data, ensure_ascii=False, indent=2)
            payload += "\n"
            fd, temp_name = tempfile.mkstemp(
                prefix=f".{self.path.name}.",
                suffix=".tmp",
                dir=self.path.parent,
            )
        except (OSError, TypeError, ValueError, OverflowError) as exc:
            raise DataError(
                f"Não consegui preparar a gravação em {self.path}: {exc}"
            ) from exc
        temp_path = Path(temp_name)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
            try:
                os.chmod(temp_path, 0o600)
            except OSError:
                pass
            os.replace(temp_path, self.path)
        except (OSError, TypeError, ValueError) as exc:
            try:
                temp_path.unlink(missing_ok=True)
            except OSError:
                pass
            raise DataError(
                f"Não consegui salvar seus dados em {self.path}: {exc}"
            ) from exc


def append_history(
    data: dict[str, Any], url: str, rotulo: Optional[str] = None
) -> None:
    text = clean_text(rotulo) if isinstance(rotulo, str) else ""
    history = data.setdefault("historico", [])
    previous = 0
    for entry in history:
        if isinstance(entry, Mapping) and str(entry.get("url", "")).casefold() == url.casefold():
            try:
                previous = max(previous, int(entry.get("frequencia", 1)))
            except (TypeError, ValueError, OverflowError):
                previous = max(previous, 1)
    history.append(
        {
            "url": url,
            "rotulo": text[:300] or label(url),
            "data": _now_iso(),
            "frequencia": previous + 1,
        }
    )
    data["historico"] = history[-MAX_HISTORY:]


def append_search(data: dict[str, Any], query: str) -> None:
    cleaned = clean_text(query)
    if not cleaned:
        return
    previous = 1
    searches = []
    for entry in _iter_search_entries(data.setdefault("pesquisas", [])):
        if fold(entry["texto"]) == fold(cleaned):
            previous = max(previous, entry.get("frequencia", 1)) + 1
            continue
        searches.append(entry)
    searches.append(
        {"texto": cleaned[:300], "data": _now_iso(), "frequencia": previous}
    )
    data["pesquisas"] = searches[-MAX_SEARCHES:]


def unique_recent(
    entries: Iterable[Mapping[str, Any]],
    limit: Optional[int] = None,
    exclude_searches: bool = False,
) -> list[dict[str, Any]]:
    """Itens do mais recente ao mais antigo, sem URLs repetidas."""
    seen: set[str] = set()
    result: list[dict[str, Any]] = []
    for item in reversed(list(entries)):
        if not isinstance(item, Mapping):
            continue
        url = item.get("url")
        if not isinstance(url, str) or not url:
            continue
        key = url.casefold()
        if key in seen:
            continue
        if exclude_searches and is_search_url(url):
            continue
        seen.add(key)
        result.append(dict(item))
        if limit is not None and len(result) >= limit:
            break
    return result


def unique_searches(
    entries: Iterable[Mapping[str, Any]], limit: Optional[int] = None
) -> list[dict[str, Any]]:
    seen: set[str] = set()
    result: list[dict[str, Any]] = []
    for item in reversed(list(entries)):
        if not isinstance(item, Mapping):
            continue
        text = item.get("texto")
        if not isinstance(text, str) or not text.strip():
            continue
        key = fold(text)
        if key in seen:
            continue
        seen.add(key)
        result.append(dict(item))
        if limit is not None and len(result) >= limit:
            break
    return result


def favorite_urls(data: Mapping[str, Any]) -> set[str]:
    return {
        str(item.get("url", "")).casefold()
        for item in data.get("favoritos", [])
        if isinstance(item, Mapping)
    }


def latest_site(data: Mapping[str, Any]) -> Optional[dict[str, Any]]:
    recent = unique_recent(
        data.get("historico", []), limit=1, exclude_searches=True
    )
    return recent[0] if recent else None


def format_date(iso: str, now: Optional[datetime] = None) -> str:
    """Data curta e relativa, tolerante a valores inválidos."""
    if not isinstance(iso, str) or not iso:
        return ""
    try:
        moment = datetime.fromisoformat(iso.strip())
        if moment.tzinfo is not None:
            moment = moment.astimezone().replace(tzinfo=None)
    except (ValueError, TypeError, OverflowError, OSError):
        return ""
    current = now or datetime.now()
    if current.tzinfo is not None:
        try:
            current = current.astimezone().replace(tzinfo=None)
        except (OverflowError, OSError):
            current = current.replace(tzinfo=None)
    try:
        seconds = (current - moment).total_seconds()
    except (OverflowError, ValueError):
        return moment.strftime("%d/%m/%Y")
    if seconds < 0:
        return moment.strftime("%d/%m/%Y")
    if seconds < 60:
        return "agora"
    if seconds < 3600:
        return f"há {int(seconds // 60)} min"
    if moment.date() == current.date():
        return "hoje " + moment.strftime("%H:%M")
    if moment.date() == (current - timedelta(days=1)).date():
        return "ontem " + moment.strftime("%H:%M")
    if moment.year == current.year:
        return moment.strftime("%d/%m")
    return moment.strftime("%d/%m/%Y")


def pretty_path(path: Path) -> str:
    try:
        home = str(Path.home())
        text = str(path)
        if text == home:
            return "~"
        if text.startswith(home + os.sep):
            return "~" + text[len(home) :]
    except (OSError, RuntimeError):
        pass
    return str(path)
