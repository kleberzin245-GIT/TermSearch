"""Detecção e abertura de navegadores de forma independente do terminal."""

from __future__ import annotations

import os
import platform
import shutil
import socket
import subprocess
import webbrowser
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Mapping, Optional, Sequence

from .constants import BROWSERS, SKIP_NETWORK_ENV


@dataclass(frozen=True)
class OpenResult:
    ok: bool
    usou_padrao: bool = False
    aviso: Optional[str] = None
    erro: Optional[str] = None


def detached_options(system: Optional[str] = None) -> dict:
    """Opções para o navegador continuar aberto depois do terminal."""
    options = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
        "close_fds": True,
    }
    if (system or platform.system()) == "Windows":
        detached = getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
        group = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
        options["creationflags"] = detached | group
    else:
        options["start_new_session"] = True
    return options


class BrowserLauncher:
    """Resolve a preferência do usuário e abre URLs."""

    def __init__(
        self,
        preference: str = "padrao",
        *,
        system: Optional[str] = None,
        environ: Optional[Mapping[str, str]] = None,
        which: Optional[Callable[[str], Optional[str]]] = None,
        popen: Optional[Callable[..., object]] = None,
        open_default: Optional[Callable[..., bool]] = None,
        release: Optional[str] = None,
    ) -> None:
        self.preference = (preference or "padrao").strip()
        if not self.preference or self.preference.casefold() in (
            "padrao",
            "default",
            "sistema",
        ):
            self.preference = "padrao"
        self.system = system or platform.system()
        self.environ = os.environ if environ is None else environ
        self._which = which or shutil.which
        self._popen = popen or subprocess.Popen
        self._open_default = open_default or webbrowser.open
        self._release = release if release is not None else platform.release()
        self._network: Optional[bool] = None

    def set_preference(self, preference: str) -> None:
        value = (preference or "padrao").strip()
        if not value or value.casefold() in ("padrao", "default", "sistema"):
            value = "padrao"
        self.preference = value

    @property
    def display_name(self) -> str:
        if self.preference == "padrao":
            return "navegador padrão do sistema"
        info = BROWSERS.get(self.preference)
        if info:
            return info["nome"]
        return Path(self.preference).name or self.preference

    def command(self) -> Optional[list[str]]:
        if self.preference == "padrao":
            return None
        if self.preference in BROWSERS:
            return self._known_command(self.preference)
        return self._custom_command(self.preference)

    def available(self, key: Optional[str] = None) -> bool:
        target = key or self.preference
        if target == "padrao":
            return True
        if target in BROWSERS:
            return self._known_command(target) is not None
        return self._custom_command(target) is not None

    def _known_command(self, key: str) -> Optional[list[str]]:
        info = BROWSERS[key]
        if self.system == "Windows":
            for variable, relative in info["windows"]:
                base = self.environ.get(variable)
                relative = relative.replace("\\", os.sep)
                if base and os.path.isfile(os.path.join(base, relative)):
                    return [os.path.join(base, relative)]
            for name in info["comandos"]:
                found = self._which(name)
                if found:
                    return [found]
        elif self.system == "Darwin":
            app = info.get("mac")
            if app:
                for folder in (
                    "/Applications",
                    os.path.expanduser("~/Applications"),
                    "/System/Applications",
                ):
                    if os.path.isdir(f"{folder}/{app}.app"):
                        return ["open", "-a", app]
        else:
            for name in info["comandos"]:
                found = self._which(name)
                if found:
                    return [found]
        return None

    def _custom_command(self, value: str) -> Optional[list[str]]:
        expanded = os.path.expanduser(value.strip().strip("\"'"))
        if not expanded:
            return None
        if os.path.isdir(expanded):
            if expanded.endswith(".app") and self.system == "Darwin":
                return ["open", "-a", expanded]
            return None
        if os.path.isfile(expanded):
            if os.name != "nt" and not os.access(expanded, os.X_OK):
                return None
            return [expanded]
        found = self._which(expanded)
        if found:
            return [found]
        return None

    def open(self, url: str) -> OpenResult:
        if not isinstance(url, str) or not url.strip():
            return OpenResult(False, erro="Endereço vazio.")
        warning: Optional[str] = None
        if self.preference != "padrao":
            command = self.command()
            if command:
                try:
                    self._spawn(command + [url])
                    return OpenResult(True)
                except (
                    OSError,
                    subprocess.SubprocessError,
                    ValueError,
                    TypeError,
                ) as exc:
                    return OpenResult(
                        False,
                        erro=f"Não consegui iniciar o navegador: {exc}",
                    )
            warning = (
                f'Não encontrei "{self.display_name}". '
                "Vou usar o navegador padrão do sistema."
            )
        try:
            ok = self._default(url)
        except (
            OSError,
            subprocess.SubprocessError,
            ValueError,
            TypeError,
            webbrowser.Error,
        ) as exc:
            return OpenResult(
                False,
                usou_padrao=True,
                aviso=warning,
                erro=f"Não consegui abrir o navegador: {exc}",
            )
        if not ok:
            return OpenResult(
                False,
                usou_padrao=True,
                aviso=warning,
                erro="Não consegui abrir o navegador padrão.",
            )
        return OpenResult(True, usou_padrao=True, aviso=warning)

    def _spawn(self, command: Sequence[str]) -> None:
        self._popen(list(command), **detached_options(self.system))

    def _default(self, url: str) -> bool:
        if self.system == "Windows":
            startfile = getattr(os, "startfile", None)
            if startfile is not None:
                startfile(url)
                return True
            return bool(self._open_default(url, new=2))
        if self.system == "Darwin":
            command = self._which("open") or "/usr/bin/open"
            self._spawn([command, url])
            return True
        candidates = [["xdg-open"], ["gio", "open"], ["sensible-browser"]]
        candidates.append(["x-www-browser"])
        if "microsoft" in (self._release or "").casefold():
            candidates = [["wslview"], ["explorer.exe"]] + candidates
        for candidate in candidates:
            found = self._which(candidate[0])
            if found:
                self._spawn([found] + candidate[1:] + [url])
                return True
        return bool(self._open_default(url, new=2, autoraise=False))

    def network_available(self, timeout: float = 0.7) -> bool:
        """Teste rápido e memorizado; serve apenas para avisar o usuário."""
        skip = self.environ.get(SKIP_NETWORK_ENV, "").strip().casefold()
        if skip not in ("", "0", "false", "no", "off"):
            return True
        if self._network is not None:
            return self._network
        self._network = False
        for host, port in (("1.1.1.1", 443), ("8.8.8.8", 53)):
            try:
                with socket.create_connection((host, port), timeout=timeout):
                    self._network = True
                    break
            except OSError:
                continue
        return self._network


def known_browser_keys(system: Optional[str] = None) -> list[str]:
    system = system or platform.system()
    keys = []
    for key, info in BROWSERS.items():
        if info.get("somente_mac") and system != "Darwin":
            continue
        keys.append(key)
    return keys
