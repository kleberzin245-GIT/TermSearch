#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TermSearch - abra sites direto do terminal, só digitando o nome.

Exemplos:
    termsearch youtube.com
    termsearch youtube github.com
    termsearch            (abre o menu interativo)

Só usa a biblioteca padrão do Python. Se o 'colorama' estiver instalado,
ele é usado para melhorar as cores no Windows (opcional).
"""

import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import time
import unicodedata
import webbrowser
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, quote_plus, urlparse

VERSAO = "1.0.0"

# ----------------------------------------------------------------------------
# 1. CONFIGURAÇÕES GERAIS
# ----------------------------------------------------------------------------

PASTA_DADOS = Path.home() / ".termsearch"
ARQUIVO_DADOS = PASTA_DADOS / "data.json"
MAX_HISTORICO = 500  # quantos acessos guardamos no máximo

# Atalhos que já vêm prontos (o usuário pode apagar ou criar os seus)
ATALHOS_PADRAO = {
    "yt": "youtube.com",
    "gh": "github.com",
    "gg": "google.com",
    "gm": "mail.google.com",
    "maps": "maps.google.com",
    "fb": "facebook.com",
    "ig": "instagram.com",
    "tw": "x.com",
    "li": "linkedin.com",
    "rd": "reddit.com",
    "wa": "web.whatsapp.com",
    "wiki": "wikipedia.org",
}

# Palavras que são comandos do programa (não podem ser usadas como atalho)
COMANDOS_RESERVADOS = {
    "ajuda", "help", "h", "historico", "hist", "favoritos", "fav", "favs",
    "favoritar", "desfavoritar", "limpar", "config", "atalho", "atalhos",
    "versao", "version",
}

# Navegadores conhecidos. "win" = caminhos típicos no Windows,
# "cmds" = nomes de programa (Linux e PATH do Windows), "mac" = nome do app.
NAVEGADORES = {
    "chrome": {
        "nome": "Google Chrome",
        "win": [("ProgramFiles", r"Google\Chrome\Application\chrome.exe"),
                ("ProgramFiles(x86)", r"Google\Chrome\Application\chrome.exe"),
                ("LOCALAPPDATA", r"Google\Chrome\Application\chrome.exe")],
        "cmds": ["google-chrome", "google-chrome-stable", "chrome",
                 "chromium", "chromium-browser"],
        "mac": "Google Chrome",
    },
    "firefox": {
        "nome": "Mozilla Firefox",
        "win": [("ProgramFiles", r"Mozilla Firefox\firefox.exe"),
                ("ProgramFiles(x86)", r"Mozilla Firefox\firefox.exe")],
        "cmds": ["firefox"],
        "mac": "Firefox",
    },
    "edge": {
        "nome": "Microsoft Edge",
        "win": [("ProgramFiles(x86)", r"Microsoft\Edge\Application\msedge.exe"),
                ("ProgramFiles", r"Microsoft\Edge\Application\msedge.exe")],
        "cmds": ["microsoft-edge", "microsoft-edge-stable", "msedge"],
        "mac": "Microsoft Edge",
    },
    "brave": {
        "nome": "Brave",
        "win": [("ProgramFiles", r"BraveSoftware\Brave-Browser\Application\brave.exe"),
                ("ProgramFiles(x86)", r"BraveSoftware\Brave-Browser\Application\brave.exe"),
                ("LOCALAPPDATA", r"BraveSoftware\Brave-Browser\Application\brave.exe")],
        "cmds": ["brave-browser", "brave", "brave-browser-stable"],
        "mac": "Brave Browser",
    },
    "opera": {
        "nome": "Opera",
        "win": [("LOCALAPPDATA", r"Programs\Opera\opera.exe"),
                ("ProgramFiles", r"Opera\opera.exe")],
        "cmds": ["opera"],
        "mac": "Opera",
    },
    "vivaldi": {
        "nome": "Vivaldi",
        "win": [("LOCALAPPDATA", r"Vivaldi\Application\vivaldi.exe"),
                ("ProgramFiles", r"Vivaldi\Application\vivaldi.exe")],
        "cmds": ["vivaldi", "vivaldi-stable"],
        "mac": "Vivaldi",
    },
    "safari": {
        "nome": "Safari (somente macOS)",
        "win": [],
        "cmds": [],
        "mac": "Safari",
    },
}

# Expressões para reconhecer o que a pessoa digitou
REGEX_DOMINIO = re.compile(
    r"^([a-z0-9]([a-z0-9-]*[a-z0-9])?\.)+[a-z]{2,63}(:\d+)?([/?#].*)?$", re.I)
REGEX_LOCAL = re.compile(
    r"^(localhost|\d{1,3}(\.\d{1,3}){3})(:\d+)?([/?#].*)?$", re.I)
REGEX_PALAVRA = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}$", re.I)


# ----------------------------------------------------------------------------
# 2. VISUAL: CORES, LOGO E MENSAGENS
# ----------------------------------------------------------------------------

USAR_COR = False
CORES = {
    "reset": "\033[0m", "negrito": "\033[1m", "fraco": "\033[2m",
    "vermelho": "\033[31m", "verde": "\033[32m", "amarelo": "\033[33m",
    "azul": "\033[34m", "magenta": "\033[35m", "ciano": "\033[36m",
    "branco": "\033[37m",
}

# Logo: um mini terminal com uma lupa
LOGO = [
    "╭────────╮",
    "│ >_  ○╲ │",
    "╰────────╯",
]

# Letras do nome em ASCII (cada letra tem 5 linhas)
_LETRAS = {
    "T": [r" _____ ", r"|_   _|", r"  | |  ", r"  | |  ", r"  |_|  "],
    "e": [r"       ", r"  ___  ", r" / _ \ ", r"|  __/ ", r" \___| "],
    "r": [r"       ", r" _ __  ", r"| '__| ", r"| |    ", r"|_|    "],
    "m": [r"           ", r" _ __ ___  ", r"| '_ ` _ \ ", r"| | | | | |", r"|_| |_| |_|"],
    "S": [r" ____  ", r"/ ___| ", r"\___ \ ", r" ___) |", r"|____/ "],
    "a": [r"        ", r"  __ _  ", r" / _` | ", r"| (_| | ", r" \__,_| "],
    "c": [r"       ", r"  ___  ", r" / __| ", r"| (__  ", r" \___| "],
    "h": [r" _     ", r"| |__  ", r"| '_ \ ", r"| | | |", r"|_| |_|"],
}


def _montar_palavra(letras):
    """Junta as letras lado a lado, linha por linha."""
    return ["".join(_LETRAS[l][i] for l in letras) for i in range(5)]


def cor(texto, *estilos):
    """Pinta o texto (se o terminal aceitar cores)."""
    if not USAR_COR:
        return texto
    return "".join(CORES[e] for e in estilos) + texto + CORES["reset"]


def iniciar_terminal():
    """Prepara acentos e cores. No Windows, usa colorama se existir."""
    global USAR_COR
    for fluxo in (sys.stdout, sys.stderr):
        try:
            fluxo.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    USAR_COR = sys.stdout.isatty() and "NO_COLOR" not in os.environ
    if USAR_COR:
        try:
            import colorama
            consertar = getattr(colorama, "just_fix_windows_console", None)
            if consertar:
                consertar()
            else:
                colorama.init()
        except ImportError:
            if os.name == "nt":
                os.system("")  # liga o suporte a cores no Windows 10+


def mostrar_banner():
    """Logo + nome em ASCII (usado no menu e na ajuda)."""
    print()
    for linha in LOGO:
        print("  " + cor(linha, "ciano"))
    print()
    parte1 = _montar_palavra("Term")
    parte2 = _montar_palavra("Search")
    for a, b in zip(parte1, parte2):
        print(" " + cor(a, "ciano", "negrito") + cor(b, "branco", "negrito"))
    print(cor("  Abra qualquer site direto do terminal  •  v" + VERSAO, "fraco"))
    print()


def cabecalho_pequeno():
    """Cabeçalho de uma linha, para quando só estamos abrindo sites."""
    print(cor(" >_○ ", "ciano", "negrito") + cor("TermSearch", "negrito"))


def ok(msg):
    print(cor("✔ ", "verde", "negrito") + msg)


def aviso(msg):
    print(cor("! ", "amarelo", "negrito") + msg)


def erro(msg):
    print(cor("✘ ", "vermelho", "negrito") + msg)


def info(msg):
    print(cor("• ", "ciano") + msg)


def titulo(texto):
    print("\n" + cor(texto, "negrito", "ciano"))
    print(cor("─" * max(len(texto), 20), "fraco"))


def interativo():
    """True se uma pessoa está digitando no terminal."""
    return sys.stdin.isatty() and sys.stdout.isatty()


def perguntar_sim_nao(pergunta, padrao=True):
    """Pergunta [S/n]. Sem terminal interativo, responde 'não'."""
    if not interativo():
        return False
    dica = "[S/n]" if padrao else "[s/N]"
    resp = input(f"{pergunta} {dica} ").strip().lower()
    if not resp:
        return padrao
    return resp in ("s", "sim", "y", "yes")


def normalizar_comando(texto):
    """'--Histórico' -> 'historico' (minúsculo, sem acento, sem traços)."""
    sem_acento = unicodedata.normalize("NFD", texto)
    sem_acento = "".join(c for c in sem_acento if unicodedata.category(c) != "Mn")
    return sem_acento.lower().lstrip("-")


# ----------------------------------------------------------------------------
# 3. DADOS (histórico, favoritos, atalhos, configuração)
# ----------------------------------------------------------------------------

def dados_padrao():
    return {
        "historico": [],
        "favoritos": [],
        "atalhos": dict(ATALHOS_PADRAO),
        "config": {"navegador": "padrao"},
    }


def carregar_dados():
    """Lê o arquivo JSON. Se estiver estragado, guarda um backup e recomeça."""
    base = dados_padrao()
    if not ARQUIVO_DADOS.exists():
        return base
    try:
        with open(ARQUIVO_DADOS, "r", encoding="utf-8") as f:
            dados = json.load(f)
        if not isinstance(dados, dict):
            raise ValueError("formato inválido")
    except (OSError, ValueError):
        try:
            ARQUIVO_DADOS.replace(ARQUIVO_DADOS.with_suffix(".json.bak"))
        except OSError:
            pass
        aviso("Seu arquivo de dados estava com problema. Guardei uma cópia "
              "(data.json.bak) e comecei um novo.")
        return base
    for chave, valor in base.items():
        if not isinstance(dados.get(chave), type(valor)):
            dados[chave] = valor
    return dados


def salvar_dados(dados):
    """Salva com segurança (escreve num arquivo temporário e troca)."""
    try:
        PASTA_DADOS.mkdir(parents=True, exist_ok=True)
        temporario = ARQUIVO_DADOS.with_suffix(".tmp")
        with open(temporario, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False, indent=2)
        os.replace(temporario, ARQUIVO_DADOS)
        return True
    except OSError as e:
        erro(f"Não consegui salvar seus dados em {ARQUIVO_DADOS}: {e}")
        return False


# ----------------------------------------------------------------------------
# 4. ENTENDENDO O QUE A PESSOA DIGITOU
# ----------------------------------------------------------------------------

def interpretar_site(texto):
    """
    Transforma o texto em uma URL. Retorna um dicionário ou None.
      'youtube.com'       -> https://youtube.com
      'youtube'           -> https://youtube.com   (completa com .com)
      'https://x.com'     -> usado como está
      'bom dia pessoal'   -> None (não parece um site)
    """
    t = texto.strip().strip("\"'")
    if not t or " " in t:
        return None

    if re.match(r"^https?://", t, re.I):
        try:
            host = urlparse(t).hostname
        except ValueError:
            return None
        if host and (REGEX_DOMINIO.match(host) or REGEX_LOCAL.match(host)):
            return {"url": t, "autocompletado": False}
        return None

    if REGEX_DOMINIO.match(t):
        return {"url": "https://" + t, "autocompletado": False}
    if REGEX_LOCAL.match(t):
        return {"url": "http://" + t, "autocompletado": False}
    if REGEX_PALAVRA.match(t):
        return {"url": f"https://{t}.com", "autocompletado": True}
    return None


def resolver(texto, dados):
    """Igual a interpretar_site, mas antes confere os atalhos (yt, gh...)."""
    chave = texto.strip().lower()
    alvo_atalho = dados["atalhos"].get(chave)
    if alvo_atalho:
        r = interpretar_site(alvo_atalho)
        if r:
            r["atalho"] = chave
            return r
    return interpretar_site(texto)


def url_de_busca(texto):
    return "https://www.google.com/search?q=" + quote_plus(texto)


def rotulo(url):
    """Nome bonito para mostrar: https://www.youtube.com/ -> youtube.com"""
    p = urlparse(url)
    if p.netloc.endswith("google.com") and p.path == "/search":
        q = parse_qs(p.query).get("q", [""])[0]
        return f"Pesquisa: {q}"
    host = p.netloc[4:] if p.netloc.startswith("www.") else p.netloc
    texto = host + p.path.rstrip("/")
    if p.query:
        texto += "?" + p.query
    return texto


def eh_pesquisa(url):
    return rotulo(url).startswith("Pesquisa: ")


def alvo_de_url(url):
    return {"url": url, "autocompletado": False}


# ----------------------------------------------------------------------------
# 5. ABRINDO O NAVEGADOR (desanexado do terminal)
# ----------------------------------------------------------------------------

def opcoes_desanexar():
    """
    Opções para o navegador continuar aberto mesmo se o terminal fechar.
    Windows: DETACHED_PROCESS + CREATE_NEW_PROCESS_GROUP
    Linux/macOS: start_new_session=True (equivale ao 'nohup')
    """
    kw = {
        "stdin": subprocess.DEVNULL,
        "stdout": subprocess.DEVNULL,
        "stderr": subprocess.DEVNULL,
        "close_fds": True,
    }
    if os.name == "nt":
        detached = getattr(subprocess, "DETACHED_PROCESS", 0x00000008)
        grupo = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)
        kw["creationflags"] = detached | grupo
    else:
        kw["start_new_session"] = True
    return kw


def comando_navegador(chave, sistema):
    """
    Descobre como executar o navegador escolhido.
    Retorna a lista do comando (sem a URL no final) ou None se não achar.
    """
    if chave not in NAVEGADORES:  # caminho personalizado
        caminho = shutil.which(chave) or (chave if os.path.exists(chave) else None)
        if not caminho:
            return None
        if sistema == "Darwin" and caminho.endswith(".app"):
            return ["open", "-a", caminho]
        return [caminho]

    info_nav = NAVEGADORES[chave]
    if sistema == "Windows":
        for variavel, relativo in info_nav["win"]:
            base = os.environ.get(variavel)
            if base and os.path.isfile(os.path.join(base, relativo)):
                return [os.path.join(base, relativo)]
        for nome in info_nav["cmds"]:
            achado = shutil.which(nome)
            if achado:
                return [achado]
    elif sistema == "Darwin":
        app = info_nav["mac"]
        for pasta in ("/Applications", os.path.expanduser("~/Applications"),
                      "/System/Applications"):
            if os.path.isdir(f"{pasta}/{app}.app"):
                return ["open", "-a", app]
    else:  # Linux e outros
        for nome in info_nav["cmds"]:
            achado = shutil.which(nome)
            if achado:
                return [achado]
    return None


def _abrir_padrao(url, sistema):
    """Abre no navegador padrão do sistema."""
    kw = opcoes_desanexar()
    if sistema == "Windows":
        os.startfile(url)  # já é independente do terminal
        return True
    if sistema == "Darwin":
        subprocess.Popen(["open", url], **kw)
        return True
    # Linux (inclui WSL)
    candidatos = [["xdg-open"], ["gio", "open"], ["sensible-browser"], ["x-www-browser"]]
    if "microsoft" in platform.release().lower():  # WSL
        candidatos = [["wslview"], ["explorer.exe"]] + candidatos
    for cmd in candidatos:
        if shutil.which(cmd[0]):
            subprocess.Popen(cmd + [url], **kw)
            return True
    return webbrowser.open(url)  # último recurso


def abrir_url(url, navegador):
    """Abre a URL. Retorna True se conseguiu iniciar o navegador."""
    sistema = platform.system()
    try:
        if navegador != "padrao":
            cmd = comando_navegador(navegador, sistema)
            if cmd:
                subprocess.Popen(cmd + [url], **opcoes_desanexar())
                return True
            nome = NAVEGADORES.get(navegador, {}).get("nome", navegador)
            aviso(f"Não encontrei o navegador \"{nome}\". Vou usar o padrão do sistema.")
        return _abrir_padrao(url, sistema)
    except (OSError, subprocess.SubprocessError) as e:
        erro(f"Não consegui abrir o navegador: {e}")
        return False


def tem_internet():
    """Teste rápido de conexão (só para avisar, não bloqueia nada)."""
    for host in (("1.1.1.1", 443), ("8.8.8.8", 53)):
        try:
            socket.create_connection(host, timeout=2).close()
            return True
        except OSError:
            continue
    return False


# ----------------------------------------------------------------------------
# 6. HISTÓRICO
# ----------------------------------------------------------------------------

def registrar_historico(dados, url):
    dados["historico"].append({
        "url": url,
        "rotulo": rotulo(url),
        "data": datetime.now().isoformat(timespec="seconds"),
    })
    dados["historico"] = dados["historico"][-MAX_HISTORICO:]
    salvar_dados(dados)


def ultimos_unicos(historico, quantidade):
    """Últimos sites, do mais recente para o mais antigo, sem repetir."""
    vistos, resultado = set(), []
    for item in reversed(historico):
        if item["url"] in vistos:
            continue
        vistos.add(item["url"])
        resultado.append(item)
        if len(resultado) == quantidade:
            break
    return resultado


def formatar_data(iso):
    try:
        return datetime.fromisoformat(iso).strftime("%d/%m %H:%M")
    except (ValueError, TypeError):
        return ""


def imprimir_lista(dados, itens, com_data=False):
    favoritos = {f["rotulo"] for f in dados["favoritos"]}
    for i, item in enumerate(itens, 1):
        linha = f" {cor(str(i).rjust(2), 'amarelo')}. {cor(item['rotulo'], 'negrito')}"
        if item["rotulo"] in favoritos:
            linha += cor(" ★", "amarelo")
        if com_data and item.get("data"):
            linha += cor("   " + formatar_data(item["data"]), "fraco")
        print(linha)


# ----------------------------------------------------------------------------
# 7. ABRIR SITES (o coração do programa)
# ----------------------------------------------------------------------------

def abrir_alvos(dados, alvos):
    """Abre cada alvo no navegador e salva no histórico."""
    if not alvos:
        return 0
    if not tem_internet():
        aviso("Parece que você está sem internet. Vou tentar abrir mesmo assim, "
              "mas o navegador pode mostrar um erro.")
    navegador = dados["config"].get("navegador", "padrao")
    abertos = 0
    for i, alvo in enumerate(alvos):
        url = alvo["url"]
        nome = rotulo(url)
        if abrir_url(url, navegador):
            abertos += 1
            registrar_historico(dados, url)
            extra = ""
            if alvo.get("atalho"):
                extra = cor(f"  (atalho \"{alvo['atalho']}\")", "fraco")
            elif alvo.get("autocompletado"):
                extra = cor("  (completei com .com)", "fraco")
            ok(f"Abrindo {cor(nome, 'negrito')}{extra}")
        else:
            erro(f"Não consegui abrir {nome}.")
            print(cor("  Tente escolher outro navegador com: termsearch config", "fraco"))
            print(cor(f"  Ou copie e cole este endereço no navegador: {url}", "fraco"))
        if i < len(alvos) - 1:
            time.sleep(0.4)  # dá um respiro entre as abas
    return abertos


def pesquisar_google(dados, texto):
    return abrir_alvos(dados, [alvo_de_url(url_de_busca(texto))])


def abrir_varios(dados, entradas):
    """
    Recebe o que a pessoa digitou (lista de palavras) e decide o que abrir.
    Cuida dos casos: site válido, vários sites, frase que deveria ser pesquisa.
    """
    entradas = [e for e in entradas if e.strip()]
    if not entradas:
        aviso("Você não digitou nenhum site.")
        return 1

    resolvidos = [(e, resolver(e, dados)) for e in entradas]
    invalidos = [e for e, r in resolvidos if r is None]
    completados = [e for e, r in resolvidos if r and r["autocompletado"]]

    # Várias palavras: pode ser uma frase de pesquisa em vez de vários sites
    if len(entradas) > 1 and interativo():
        frase = " ".join(entradas)
        if invalidos:
            aviso("Algumas palavras não parecem ser sites.")
            if perguntar_sim_nao(f"Quer pesquisar \"{frase}\" no Google?", True):
                return 0 if pesquisar_google(dados, frase) else 1
        elif completados:
            sites = ", ".join(rotulo(r["url"]) for _, r in resolvidos)
            print(f"Você digitou várias palavras. O que prefere?\n"
                  f"  {cor('1', 'amarelo')}) Abrir como sites: {sites}\n"
                  f"  {cor('2', 'amarelo')}) Pesquisar \"{frase}\" no Google")
            if input("Escolha [1]: ").strip() == "2":
                return 0 if pesquisar_google(dados, frase) else 1

    alvos = []
    for texto, r in resolvidos:
        if r is not None:
            alvos.append(r)
            continue
        aviso(f"\"{texto}\" não parece ser o endereço de um site.")
        if len(entradas) == 1 and perguntar_sim_nao("Quer pesquisar isso no Google?", True):
            alvos.append(alvo_de_url(url_de_busca(texto)))
    return 0 if abrir_alvos(dados, alvos) else 1


def oferecer_abrir(dados, itens):
    """Depois de mostrar uma lista, deixa a pessoa abrir um item pelo número."""
    if not itens or not interativo():
        return
    resp = input(cor("\nDigite o número para abrir (ou Enter para sair): ", "fraco")).strip()
    if resp.isdigit() and 1 <= int(resp) <= len(itens):
        abrir_alvos(dados, [alvo_de_url(itens[int(resp) - 1]["url"])])
    elif resp:
        aviso("Número inválido.")


# ----------------------------------------------------------------------------
# 8. COMANDOS
# ----------------------------------------------------------------------------

def cmd_historico(dados, args):
    itens = ultimos_unicos(dados["historico"], 10)
    if not itens:
        info("Seu histórico está vazio. Abra um site, por exemplo: termsearch youtube.com")
        return 0
    if args and args[0].isdigit():
        n = int(args[0])
        if 1 <= n <= len(itens):
            return 0 if abrir_alvos(dados, [alvo_de_url(itens[n - 1]["url"])]) else 1
        erro("Esse número não está no histórico.")
        return 1
    titulo("Últimos 10 sites")
    imprimir_lista(dados, itens, com_data=True)
    oferecer_abrir(dados, itens)
    return 0


def cmd_limpar(dados, args):
    if not dados["historico"]:
        info("O histórico já está vazio.")
        return 0
    forcar = bool(args) and normalizar_comando(args[0]) in ("sim", "y", "yes")
    if forcar or perguntar_sim_nao("Apagar todo o histórico? (os favoritos não são apagados)", False):
        dados["historico"] = []
        if salvar_dados(dados):
            ok("Histórico limpo!")
        return 0
    info("Tudo bem, nada foi apagado.")
    return 0


def cmd_favoritos(dados, args):
    if args:
        sub = normalizar_comando(args[0])
        if sub in ("add", "adicionar", "novo"):
            return cmd_favoritar(dados, args[1:])
        if sub in ("remover", "rm", "apagar", "excluir"):
            return cmd_desfavoritar(dados, args[1:])
        if args[0].isdigit():
            n = int(args[0])
            if 1 <= n <= len(dados["favoritos"]):
                alvo = alvo_de_url(dados["favoritos"][n - 1]["url"])
                return 0 if abrir_alvos(dados, [alvo]) else 1
            erro("Esse número não está nos favoritos.")
            return 1

    if not dados["favoritos"]:
        info("Você ainda não tem favoritos.")
        print(cor("  Para adicionar: termsearch favoritar youtube.com", "fraco"))
        return 0
    titulo("Seus favoritos ★")
    imprimir_lista(dados, dados["favoritos"])
    print(cor("\n  Remover: termsearch desfavoritar <número ou site>", "fraco"), end="")
    oferecer_abrir(dados, dados["favoritos"])
    return 0


def _ja_favorito(dados, url):
    nome = rotulo(url)
    return any(f["url"] == url or f["rotulo"] == nome for f in dados["favoritos"])


def cmd_favoritar(dados, args):
    """Favorita os sites informados ou, sem argumentos, o último site aberto."""
    urls = []
    if args:
        for texto in args:
            r = resolver(texto, dados)
            if r:
                urls.append(r["url"])
            else:
                erro(f"\"{texto}\" não parece ser um site válido.")
    else:
        recentes = [i for i in ultimos_unicos(dados["historico"], 50) if not eh_pesquisa(i["url"])]
        if not recentes:
            info("Você ainda não abriu nenhum site. Use: termsearch favoritar youtube.com")
            return 1
        urls.append(recentes[0]["url"])
        info(f"Favoritando o último site aberto: {cor(recentes[0]['rotulo'], 'negrito')}")

    for url in urls:
        if _ja_favorito(dados, url):
            info(f"{rotulo(url)} já está nos favoritos.")
            continue
        dados["favoritos"].append({
            "url": url,
            "rotulo": rotulo(url),
            "data": datetime.now().isoformat(timespec="seconds"),
        })
        if salvar_dados(dados):
            ok(f"{cor(rotulo(url), 'negrito')} foi adicionado aos favoritos ★")
    return 0 if urls else 1


def cmd_desfavoritar(dados, args):
    favs = dados["favoritos"]
    if not favs:
        info("Você não tem favoritos para remover.")
        return 0
    if not args:
        if not interativo():
            erro("Diga qual remover. Exemplo: termsearch desfavoritar 2")
            return 1
        titulo("Qual favorito remover?")
        imprimir_lista(dados, favs)
        resp = input("\nDigite o número (ou Enter para cancelar): ").strip()
        if not resp:
            return 0
        args = [resp]

    remover = []
    for a in args:
        if a.isdigit() and 1 <= int(a) <= len(favs):
            remover.append(favs[int(a) - 1])
            continue
        r = resolver(a, dados)
        nome = rotulo(r["url"]) if r else a.lower()
        achados = [f for f in favs if (r and f["url"] == r["url"]) or f["rotulo"].lower() == nome]
        remover.extend(achados)
        if not achados:
            aviso(f"\"{a}\" não está nos favoritos.")

    if not remover:
        return 1
    dados["favoritos"] = [f for f in favs if f not in remover]
    if salvar_dados(dados):
        for f in remover:
            ok(f"{cor(f['rotulo'], 'negrito')} foi removido dos favoritos.")
    return 0


def _opcoes_navegador():
    sistema = platform.system()
    opcoes = [("padrao", "Navegador padrão do sistema (recomendado)")]
    for chave, nav in NAVEGADORES.items():
        if chave == "safari" and sistema != "Darwin":
            continue
        achou = comando_navegador(chave, sistema) is not None
        selo = cor(" (instalado)", "verde") if achou else cor(" (não encontrado)", "fraco")
        opcoes.append((chave, nav["nome"] + selo))
    opcoes.append(("outro", "Outro (informar o caminho do programa)"))
    return opcoes


def _nome_navegador(chave):
    if chave == "padrao":
        return "Navegador padrão do sistema"
    return NAVEGADORES.get(chave, {}).get("nome", chave)


def cmd_config(dados, args):
    """Escolha do navegador preferido."""
    atual = dados["config"].get("navegador", "padrao")

    if args:  # ex.: termsearch config chrome
        escolha = normalizar_comando(args[0])
        if escolha in ("padrao", "default", "sistema"):
            escolha = "padrao"
        if escolha != "padrao" and escolha not in NAVEGADORES:
            erro("Não conheço esse navegador. Opções: padrao, " + ", ".join(NAVEGADORES))
            return 1
        dados["config"]["navegador"] = escolha
        if salvar_dados(dados):
            ok(f"Navegador definido: {cor(_nome_navegador(escolha), 'negrito')}")
        return 0

    titulo("Configuração do navegador")
    print(f"Atual: {cor(_nome_navegador(atual), 'negrito')}\n")
    opcoes = _opcoes_navegador()
    for i, (_, nome) in enumerate(opcoes, 1):
        print(f" {cor(str(i).rjust(2), 'amarelo')}. {nome}")
    if not interativo():
        return 0
    resp = input("\nEscolha um número (Enter para manter): ").strip()
    if not resp:
        return 0
    if not (resp.isdigit() and 1 <= int(resp) <= len(opcoes)):
        erro("Opção inválida.")
        return 1
    chave = opcoes[int(resp) - 1][0]
    if chave == "outro":
        caminho = input("Cole o caminho completo do programa do navegador: ").strip().strip("\"'")
        if not caminho or comando_navegador(caminho, platform.system()) is None:
            erro("Não encontrei esse programa.")
            return 1
        chave = caminho
    dados["config"]["navegador"] = chave
    if salvar_dados(dados):
        ok(f"Navegador definido: {cor(_nome_navegador(chave), 'negrito')}")
    return 0


def criar_atalho(dados, apelido, site):
    apelido = apelido.strip().lower()
    if not re.match(r"^[a-z0-9_-]{1,20}$", apelido):
        erro("O atalho deve ter até 20 letras, números, - ou _ (sem espaços).")
        return False
    if apelido in COMANDOS_RESERVADOS:
        erro(f"\"{apelido}\" é um comando do TermSearch. Escolha outro nome.")
        return False
    r = interpretar_site(site)
    if not r:
        erro(f"\"{site}\" não parece ser um site válido.")
        return False
    dados["atalhos"][apelido] = r["url"]
    if salvar_dados(dados):
        ok(f"Atalho criado: {cor(apelido, 'amarelo', 'negrito')} → {rotulo(r['url'])}")
    return True


def remover_atalho(dados, apelido):
    apelido = apelido.strip().lower()
    if apelido not in dados["atalhos"]:
        erro(f"Não existe o atalho \"{apelido}\".")
        return False
    del dados["atalhos"][apelido]
    if salvar_dados(dados):
        ok(f"Atalho \"{apelido}\" removido.")
    return True


def listar_atalhos(dados):
    titulo("Seus atalhos")
    if not dados["atalhos"]:
        info("Nenhum atalho criado ainda.")
        return
    for apelido in sorted(dados["atalhos"]):
        print(f"  {cor(apelido.ljust(8), 'amarelo', 'negrito')} → {rotulo(dados['atalhos'][apelido])}")


def cmd_atalhos(dados, args):
    if not args:
        listar_atalhos(dados)
        print(cor("\n  Criar:   termsearch atalhos add nome site.com"
                  "\n  Remover: termsearch atalhos remover nome", "fraco"))
        return 0
    sub = normalizar_comando(args[0])
    if sub in ("add", "adicionar", "novo", "criar") and len(args) >= 3:
        return 0 if criar_atalho(dados, args[1], args[2]) else 1
    if sub in ("remover", "rm", "apagar", "excluir") and len(args) >= 2:
        return 0 if remover_atalho(dados, args[1]) else 1
    erro("Uso: termsearch atalhos add <nome> <site>   ou   termsearch atalhos remover <nome>")
    return 1


def menu_atalhos(dados):
    listar_atalhos(dados)
    print(f"\n  {cor('1', 'amarelo')}) Criar atalho   {cor('2', 'amarelo')}) Remover atalho   {cor('0', 'amarelo')}) Voltar")
    resp = input("Escolha: ").strip()
    if resp == "1":
        apelido = input("Nome do atalho (ex: noticias): ").strip()
        site = input("Site para abrir (ex: g1.globo.com): ").strip()
        if apelido and site:
            criar_atalho(dados, apelido, site)
    elif resp == "2":
        apelido = input("Qual atalho remover? ").strip()
        if apelido:
            remover_atalho(dados, apelido)


def mostrar_ajuda():
    mostrar_banner()
    c = lambda t: cor(t, "amarelo", "negrito")
    print(cor("COMO USAR", "negrito", "ciano"))
    print(f"  {c('termsearch')}                       abre o menu interativo")
    print(f"  {c('termsearch youtube.com')}           abre um site")
    print(f"  {c('termsearch youtube')}               completa com .com sozinho")
    print(f"  {c('termsearch https://x.com')}         aceita endereço completo")
    print(f"  {c('termsearch youtube.com github.com')}  abre vários de uma vez")
    print(f"  {c('termsearch yt')}                    atalho rápido (yt = youtube.com)")
    print()
    print(cor("COMANDOS", "negrito", "ciano"))
    print(f"  {c('historico')}                 mostra os últimos 10 sites")
    print(f"  {c('favoritos')}                 lista seus favoritos")
    print(f"  {c('favoritar')} [site]          favorita um site (sem site = o último aberto)")
    print(f"  {c('desfavoritar')} [n ou site]  remove um favorito")
    print(f"  {c('atalhos')}                   lista os atalhos; veja também: atalhos add / remover")
    print(f"  {c('config')}                    escolhe o navegador preferido")
    print(f"  {c('limpar')}                    limpa o histórico")
    print(f"  {c('ajuda')}                     mostra esta ajuda")
    print()
    print(cor(f"Seus dados ficam em: {ARQUIVO_DADOS}", "fraco"))
    print()


# ----------------------------------------------------------------------------
# 9. MENU INTERATIVO
# ----------------------------------------------------------------------------

def mostrar_recentes(dados):
    recentes = ultimos_unicos(dados["historico"], 3)
    print(cor("Últimos sites visitados", "negrito", "ciano"))
    if not recentes:
        print(cor("  (nenhum ainda — que tal abrir o primeiro?)", "fraco"))
    for item in recentes:
        print(f"  {cor('•', 'ciano')} {item['rotulo']}" + cor("   " + formatar_data(item["data"]), "fraco"))
    print()


def menu_interativo(dados):
    mostrar_banner()
    mostrar_recentes(dados)
    while True:
        print(cor("O que você quer fazer?", "negrito"))
        itens = [
            ("1", "Abrir um site"),
            ("2", "Ver histórico (últimos 10)"),
            ("3", "Ver favoritos"),
            ("4", "Favoritar um site"),
            ("5", "Remover um favorito"),
            ("6", "Atalhos rápidos"),
            ("7", "Escolher navegador"),
            ("8", "Limpar histórico"),
            ("9", "Ajuda"),
            ("0", "Sair"),
        ]
        for numero, texto in itens:
            print(f"  {cor(numero, 'amarelo', 'negrito')}) {texto}")
        escolha = input(cor("\nDigite uma opção (0-9) ou o nome de um site: ", "negrito")).strip()
        print()

        if escolha == "0":
            break
        elif escolha == "1":
            texto = input("Qual site? (ex: youtube.com): ").strip()
            if texto:
                abrir_varios(dados, texto.split())
        elif escolha == "2":
            cmd_historico(dados, [])
        elif escolha == "3":
            cmd_favoritos(dados, [])
        elif escolha == "4":
            texto = input("Qual site favoritar? (Enter = o último aberto): ").strip()
            cmd_favoritar(dados, texto.split())
        elif escolha == "5":
            cmd_desfavoritar(dados, [])
        elif escolha == "6":
            menu_atalhos(dados)
        elif escolha == "7":
            cmd_config(dados, [])
        elif escolha == "8":
            cmd_limpar(dados, [])
        elif escolha == "9":
            mostrar_ajuda()
        elif escolha:
            abrir_varios(dados, escolha.split())  # digitou um site direto

        print(cor("\n" + "─" * 44 + "\n", "fraco"))
        mostrar_recentes(dados)
    print(cor("Até logo! 👋", "ciano"))


# ----------------------------------------------------------------------------
# 10. PROGRAMA PRINCIPAL
# ----------------------------------------------------------------------------

def executar(argv):
    dados = carregar_dados()

    if not argv:
        menu_interativo(dados)
        return 0

    comando = normalizar_comando(argv[0])
    resto = argv[1:]

    if comando in ("ajuda", "help", "h", "?"):
        mostrar_ajuda()
        return 0
    if comando in ("versao", "version", "v"):
        print(f"TermSearch {VERSAO}")
        return 0
    if comando in ("historico", "hist"):
        return cmd_wrap(cmd_historico, dados, resto)
    if comando in ("favoritos", "fav", "favs"):
        return cmd_wrap(cmd_favoritos, dados, resto)
    if comando == "favoritar":
        return cmd_wrap(cmd_favoritar, dados, resto)
    if comando in ("desfavoritar", "remover-favorito"):
        return cmd_wrap(cmd_desfavoritar, dados, resto)
    if comando == "limpar":
        return cmd_wrap(cmd_limpar, dados, resto)
    if comando == "config":
        return cmd_wrap(cmd_config, dados, resto)
    if comando in ("atalho", "atalhos"):
        return cmd_wrap(cmd_atalhos, dados, resto)

    # Não é um comando: então é um (ou mais) site(s)
    cabecalho_pequeno()
    return abrir_varios(dados, argv)


def cmd_wrap(funcao, dados, args):
    """Mostra o cabeçalho pequeno e executa o comando."""
    cabecalho_pequeno()
    return funcao(dados, args)


def main():
    iniciar_terminal()
    try:
        return executar(sys.argv[1:])
    except (KeyboardInterrupt, EOFError):
        print(cor("\nAté logo! 👋", "ciano"))
        return 0
    except Exception as e:  # rede de segurança: nunca mostrar um traceback assustador
        erro(f"Algo inesperado aconteceu: {e}")
        print(cor("  Se o problema continuar, apague a pasta ~/.termsearch e tente de novo.", "fraco"))
        return 1


if __name__ == "__main__":
    sys.exit(main())
