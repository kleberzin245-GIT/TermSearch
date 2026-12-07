<div align="center">

<img src="assets/banner.svg" alt="TermSearch — abra qualquer site direto do terminal" width="900">

### Um atalho entre o seu terminal e a web.

Digite um domínio, uma palavra ou um atalho. O TermSearch resolve o endereço,
abre no navegador e guarda tudo localmente — **sem conta, sem nuvem, sem complicação**.

[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/downloads/)
[![Versão](https://img.shields.io/badge/Vers%C3%A3o-2.0.0-0891B2?style=for-the-badge)](https://github.com/kleberzin245-GIT/TermSearch)
[![Dependências](https://img.shields.io/badge/Depend%C3%AAncias-0-16A34A?style=for-the-badge)](pyproject.toml)
[![Plataformas](https://img.shields.io/badge/Linux_%7C_macOS_%7C_Windows-334155?style=for-the-badge)](#compatibilidade-e-limitações)

[**Instalação**](#instalação) · [**Uso rápido**](#uso-rápido) · [**Comandos**](#comandos) · [**Atalhos**](#atalhos-prontos) · [**Configuração**](#configuração) · [**FAQ**](#perguntas-frequentes)

</div>

---

## Índice

- **Começando:** [O que é](#o-que-é-o-termsearch) · [Destaques](#destaques) · [Prévia](#prévia) · [Instalação](#instalação)
- **No dia a dia:** [Uso rápido](#uso-rápido) · [Menu interativo](#menu-interativo) · [Comandos](#comandos) · [Atalhos prontos](#atalhos-prontos)
- **Avançado:** [Configuração](#configuração) · [Seus dados](#seus-dados) · [Perguntas frequentes](#perguntas-frequentes) · [Desenvolvimento](#desenvolvimento)

---

## O que é o TermSearch?

O TermSearch é um **inicializador de sites para o terminal**. Em vez de abrir o navegador,
clicar na barra de endereços e digitar, você resolve tudo em uma linha:

```bash
termsearch github.com
```

Ele entende endereços completos, nomes incompletos (`youtube` vira `youtube.com`),
atalhos (`gh`), `localhost:3000` e até vários sites de uma vez. O histórico, os favoritos,
as pesquisas, os atalhos e as preferências ficam em um único arquivo local.

> **Sem conta. Sem servidores próprios. Sem dependências obrigatórias.**
> Só Python 3.9+ e um navegador.

---

## Destaques

| | Recurso | O que faz |
|:-:|:--|:--|
| ⚡ | **Abertura inteligente** | Aceita `youtube.com`, `youtube`, URLs completas, `localhost:3000` e atalhos. |
| 🧩 | **Vários sites de uma vez** | `termsearch github youtube reddit` abre tudo em sequência. |
| 🔎 | **Pesquisa na web** | Pesquisa no Google ou DuckDuckGo e guarda as buscas recentes. |
| 🕘 | **Histórico e favoritos** | Lista, filtra e reabre qualquer item pelo número. |
| 🏷️ | **Atalhos personalizados** | Crie apelidos como `noticias` para os sites que mais usa. |
| 🔐 | **Dados locais** | Tudo em `~/.termsearch/data.json`, sem conta e sem sincronização. |
| 📦 | **Zero dependências** | Apenas a biblioteca padrão do Python; `colorama` é opcional no Windows. |
| 🎨 | **Feito para o terminal** | Banner, cores discretas, estados vazios e degradação elegante. |

---

## Prévia

### No menu

```text
$ termsearch

  RECENTES                                                             2 itens
  ──────────────────────────────────────────────────────────────────────────────
  •   youtube.com                                                           agora
  •   Pesquisa: python asyncio                                              agora

  navegador padrão  ·  histórico 2  ·  favoritos 0  ·  atalhos 12
  hist histórico   fav favoritos   atalhos atalhos   config config   ? ajuda   0/q sair

  >
```

### Na linha de comando

```text
$ termsearch gh
  ✔ github.com aberto no navegador padrão do sistema  (atalho "gh")

$ termsearch pesquisar "python asyncio"
  • Pesquisando "python asyncio" em Google…
  ✔ Pesquisa aberta: "python asyncio"
```

> As cores e os símbolos se adaptam ao seu terminal. Em terminais sem suporte,
> o TermSearch usa uma versão ASCII e nunca mostra traceback em uso normal.

---

## Instalação

### O que você precisa

- **Python 3.9 ou superior** — confira com `python3 --version`.
- **Um navegador instalado** — Chrome, Firefox, Edge, Brave etc.
- **`pipx`** (recomendado) ou `pip` para instalar o comando.

> **Nunca usou o terminal?** Sem problema. Abra o terminal do seu sistema e copie
> e cole os comandos abaixo, um de cada vez. O `$` nos exemplos é o prompt do
> terminal: não faz parte do comando.

### Instalação recomendada (pipx)

O `pipx` instala o TermSearch em um ambiente isolado e deixa o comando disponível
em qualquer terminal.

```bash
git clone https://github.com/kleberzin245-GIT/TermSearch.git
cd TermSearch
pipx install .
```

Se o projeto já está no seu computador, basta entrar na pasta e executar:

```bash
pipx install .
```

Confira se deu certo:

```bash
termsearch --version
# TermSearch 2.0.0
```

> **Não tem `git`?** Baixe o ZIP pelo botão **Code → Download ZIP** no GitHub,
> extraia e abra a pasta no terminal.
>
> **Não tem `pipx`?** Instale pelo gerenciador de pacotes da sua distribuição ou
> siga a [documentação oficial do pipx](https://pipx.pypa.io/).

### Instalação com pip

Se preferir, instale diretamente no seu usuário:

```bash
python3 -m pip install --user .
```

> Em algumas distribuições, o `pip` do sistema bloqueia instalações fora de um
> ambiente virtual. Se aparecer um erro, use `pipx`.

### Rodar sem instalar

Para testar direto do repositório, sem criar o comando global:

```bash
python3 termsearch.py
```

Ou como módulo:

```bash
python3 -m termsearch_core
```

### Windows

No Windows, use `python` no lugar de `python3` nos exemplos. O `pipx` também
funciona por lá. Se o console for antigo e as cores não aparecerem, instale o
`colorama` opcional:

```bash
python -m pip install colorama
```

O TermSearch continua funcionando sem ele.

### Se o comando não aparecer

| Problema | Solução |
|:--|:--|
| `termsearch: command not found` | Abra um terminal novo. Se continuar, rode `hash -r`. Se ainda não funcionar, rode `pipx ensurepath` e abra outro terminal. |
| Mudei o código e o comando continua igual | Entre na pasta do projeto e rode `pipx reinstall termsearch`. |
| Quero remover o comando | Rode `pipx uninstall termsearch`. Seus dados permanecem em `~/.termsearch`. |
| As cores atrapalham | Rode `termsearch --no-color` ou use `NO_COLOR=1 termsearch`. |

---

## Uso rápido

| Quero… | Digite |
|:--|:--|
| Abrir um site | `termsearch youtube.com` |
| Abrir sem digitar `.com` | `termsearch youtube` |
| Abrir vários sites | `termsearch github youtube reddit` |
| Usar um atalho | `termsearch gh` |
| Pesquisar na web | `termsearch pesquisar "python asyncio"` |
| Ver os últimos sites | `termsearch historico` |
| Favoritar o último site aberto | `termsearch favoritar` |
| Abrir o menu interativo | `termsearch` |

### Exemplos

```bash
# Endereço completo
termsearch youtube.com

# O TermSearch completa o domínio sozinho
termsearch youtube

# Endereços locais usam http:// e respeitam a porta
termsearch localhost:3000

# Atalhos embutidos
termsearch gh

# Vários sites de uma vez
termsearch github wikipedia.org

# Pesquisa com histórico
termsearch pesquisar "python asyncio"
```

> **Dica:** use aspas quando a pesquisa tiver espaços. Se você digitar duas
> palavras desconhecidas no modo interativo, o TermSearch pergunta se quer abrir
> como sites ou pesquisar a frase. No modo não interativo, use `pesquisar` para
> deixar a intenção explícita.

---

## Menu interativo

Execute `termsearch` sem argumentos em um terminal interativo. O menu mostra seus
sites recentes, o navegador atual e os atalhos disponíveis.

Dentro do menu, digite o comando **sem** o prefixo `termsearch`:

| Entrada | Ação |
|:--|:--|
| `youtube.com` ou `gh` | Abre o site ou atalho |
| `hist` / `historico` | Lista o histórico e permite abrir por número |
| `pesquisas` / `buscas` | Lista ou repete pesquisas recentes |
| `fav` / `favoritos` | Lista os favoritos |
| `atalhos` | Lista os atalhos |
| `config` | Abre as configurações |
| `pesquisar "termo"` | Pesquisa na web |
| `favoritar`, `desfavoritar`, `limpar` | Organiza seus dados |
| `tela` | Limpa a tela e redesenha o painel |
| `?` | Mostra a ajuda |
| `q` ou `0` | Sai |

> Depois de listar histórico, favoritos ou pesquisas, digite o número do item
> para abri-lo ou repeti-lo.

---

## Comandos

Os comandos de abertura, histórico, favoritos, atalhos e configuração também
funcionam na linha de comando, com o prefixo `termsearch`.

### Abrir e pesquisar

| Comando | Também aceita | O que faz |
|:--|:--|:--|
| `termsearch <site> [site...]` | — | Abre um ou mais sites ou atalhos |
| `termsearch pesquisar <termo...>` | `pesquisa`, `buscar`, `search` | Pesquisa no motor configurado |
| `termsearch historico [filtro\|número]` | `hist` | Lista, filtra ou abre um site do histórico |
| `termsearch pesquisas [filtro\|número]` | `buscas` | Lista, filtra ou repete uma pesquisa |
| `termsearch favoritos [filtro\|número]` | `fav`, `favs` | Lista, filtra ou abre um favorito |

### Organizar

| Comando | Também aceita | O que faz |
|:--|:--|:--|
| `termsearch favoritar [site...]` | — | Favorita sites; sem argumento, o último site aberto |
| `termsearch desfavoritar [número\|site...]` | `remover-favorito` | Remove favoritos |
| `termsearch atalhos [filtro]` | `atalho` | Lista os atalhos |
| `termsearch atalhos add <nome> <site>` | — | Cria ou atualiza um atalho |
| `termsearch atalhos remover <nome>` | — | Remove um atalho |
| `termsearch limpar [sim]` | — | Apaga histórico e pesquisas; favoritos e atalhos ficam |

### Configuração e ajuda

| Comando | Também aceita | O que faz |
|:--|:--|:--|
| `termsearch config` | `configuracao`, `configuracoes` | Abre as configurações |
| `termsearch config navegador <nome\|caminho>` | — | Define o navegador |
| `termsearch config busca <google\|duckduckgo>` | — | Define o motor de busca |
| `termsearch ajuda` | `help`, `h`, `?` | Mostra a ajuda |
| `termsearch versao` | `version`, `v` | Mostra a versão |

### Opções globais

| Opção | O que faz |
|:--|:--|
| `-h`, `--help` | Mostra a ajuda |
| `-v`, `-V`, `--version` | Mostra a versão |
| `--no-color`, `--sem-cor` | Desativa as cores nesta execução |
| `--` | Trata os próximos argumentos como texto literal |

---

## Atalhos prontos

O TermSearch já vem com estes atalhos:

| Atalho | Site | Atalho | Site |
|:--:|:--|:--:|:--|
| `yt` | youtube.com | `gh` | github.com |
| `gg` | google.com | `gm` | mail.google.com |
| `maps` | maps.google.com | `fb` | facebook.com |
| `ig` | instagram.com | `tw` | x.com |
| `li` | linkedin.com | `rd` | reddit.com |
| `wa` | web.whatsapp.com | `wiki` | wikipedia.org |

Você pode alterar, remover ou criar os seus:

```bash
termsearch atalhos add noticias g1.globo.com
termsearch atalhos add docs docs.python.org
termsearch atalhos remover noticias
termsearch atalhos
```

Regras para o nome de um atalho:

- até **20 caracteres**;
- letras, números, `-` e `_`;
- começa com letra ou número;
- não pode ter o mesmo nome de um comando do TermSearch.

Os atalhos padrão também podem ser removidos ou substituídos.

---

## Configuração

### Navegador

Por padrão, o TermSearch usa o navegador padrão do sistema. Para escolher outro:

```bash
termsearch config navegador            # menu interativo
termsearch config navegador chrome     # navegador conhecido
termsearch config navegador firefox
termsearch config navegador /usr/bin/brave-browser
termsearch config navegador padrao     # volta ao padrão do sistema
```

Navegadores conhecidos: **Chrome, Firefox, Edge, Brave, Opera e Vivaldi**.
No macOS, o **Safari** também está disponível.

Se o navegador escolhido não for encontrado na hora de abrir, o TermSearch avisa
e tenta o navegador padrão do sistema.

### Motor de busca

```bash
termsearch config busca google
termsearch config busca duckduckgo
```

### Variáveis de ambiente

| Variável | Efeito |
|:--|:--|
| `TERMSEARCH_DATA_DIR` | Usa outra pasta para o `data.json` |
| `NO_COLOR` | Desativa as cores quando presente, mesmo com valor vazio |
| `TERM=dumb` | Desativa cores, usa símbolos ASCII e um banner compacto |
| `TERMSEARCH_SKIP_NETWORK_CHECK` | Pula a verificação heurística de conexão |
| `TERMSEARCH_DEBUG` | Mostra o traceback de erros inesperados |

Exemplo:

```bash
TERMSEARCH_DATA_DIR=~/meus-dados termsearch historico
```

---

## Seus dados

O TermSearch não tem conta nem servidor próprio. Tudo fica em um único arquivo:

```text
~/.termsearch/data.json
```

| O que fica lá | Detalhes |
|:--|:--|
| Histórico | Até 500 sites, com data e rótulo |
| Pesquisas | Até 100 buscas recentes |
| Favoritos | Sites marcados manualmente |
| Atalhos | Os atalhos padrão e os que você criou ou alterou |
| Preferências | Navegador e motor de busca |

Para fazer backup, basta copiar o `data.json`. Para usar outra pasta:

```bash
TERMSEARCH_DATA_DIR=~/meus-dados termsearch
```

> **Privacidade:** o TermSearch não envia seus dados para servidores próprios.
> A pesquisa na web abre a URL do Google ou DuckDuckGo no seu navegador.

### Segurança e recuperação

- Gravação atômica: o arquivo é escrito em um temporário e trocado com `os.replace`.
- Permissões `0600` no arquivo de dados em sistemas POSIX.
- JSON corrompido é preservado como `data.json.corrupt-AAAAmmdd-HHMMSS.bak`.
- URLs com esquemas perigosos (`javascript:`, `data:`, `file:`) são rejeitadas.
- URLs com credenciais embutidas (`https://usuario:senha@exemplo.com`) são rejeitadas.
- Caracteres de controle e bidirecionais são removidos ou rejeitados.
- `termsearch limpar` apaga histórico e pesquisas, mas **mantém favoritos e atalhos**.

### Verificação de conexão

Em um terminal interativo, ao abrir um site não local, o TermSearch faz uma verificação curta
de conectividade (uma conexão TCP com `1.1.1.1:443` ou `8.8.8.8:53`) apenas para
avisar se a rede parece indisponível. Nenhum dado da aplicação é enviado e a
verificação não bloqueia a abertura. Para desativar:

```bash
TERMSEARCH_SKIP_NETWORK_CHECK=1 termsearch
```

---

## Perguntas frequentes

<details>
<summary><strong>O comando <code>termsearch</code> não é encontrado. E agora?</strong></summary>

Abra um terminal novo e tente de novo. No bash ou zsh, rode `hash -r` para
limpar o cache. Caso o `~/.local/bin` não esteja no `PATH`, rode
`pipx ensurepath` e abra outro terminal. Se você instalou com `pip`, confirme
se a pasta de scripts do Python (normalmente `~/.local/bin`) está no `PATH`.

</details>

<details>
<summary><strong>Preciso de internet para usar?</strong></summary>

Para abrir sites e pesquisar, sim. Para armazenar seus dados, o TermSearch não
depende de nenhum serviço externo: histórico, favoritos e atalhos ficam no seu
computador. A verificação de conexão é apenas um aviso local.

</details>

<details>
<summary><strong>O TermSearch coleta meus dados?</strong></summary>

Não. Não há conta, telemetria ou servidor próprio. A pesquisa na web abre a URL
do Google ou DuckDuckGo no navegador, como se você tivesse digitado lá.

</details>

<details>
<summary><strong>Funciona no Windows e no macOS?</strong></summary>

Sim, os caminhos de detecção e abertura estão implementados e cobertos por testes
de unidade. O Linux é o ambiente principal de desenvolvimento e testes deste
repositório; macOS e Windows ainda não foram validados em máquinas reais aqui.

</details>

<details>
<summary><strong>Posso usar um navegador diferente?</strong></summary>

Sim:

```bash
termsearch config navegador chrome
termsearch config navegador firefox
termsearch config navegador /caminho/para/o/navegador
```

Sem argumento, `termsearch config navegador` abre um menu interativo.

</details>

<details>
<summary><strong>O arquivo de dados corrompeu. Perdi tudo?</strong></summary>

Provavelmente não. O TermSearch guarda uma cópia com o nome
`data.json.corrupt-AAAAmmdd-HHMMSS.bak` na mesma pasta. Renomeie a cópia para
`data.json` depois de corrigir o problema, ou copie os dados dela manualmente.

</details>

<details>
<summary><strong>Como atualizo ou desinstalo?</strong></summary>

Para atualizar:

```bash
cd TermSearch
git pull
pipx reinstall termsearch
```

Para desinstalar o comando:

```bash
pipx uninstall termsearch
```

Seus dados continuam em `~/.termsearch` até você apagá-los.

</details>

---

## Desenvolvimento

O projeto é intencionalmente simples: Python puro, sem dependências obrigatórias
e com a implementação separada por responsabilidade.

```bash
git clone https://github.com/kleberzin245-GIT/TermSearch.git
cd TermSearch
python3 termsearch.py
```

### Testes

```bash
# Sintaxe
python3 -m compileall -q termsearch_core termsearch.py tests

# Suíte automatizada, sem abrir navegadores reais
TERM=dumb python3 -m unittest discover -s tests -v
```

A suíte foi executada com **Python 3.14.10** neste ambiente e cobre interpretação
de sites e URLs, persistência, histórico, favoritos, atalhos, configuração,
abertura de navegadores com processos simulados, cores, layout, CLI e menu.

<details>
<summary><strong>Ver estrutura do projeto</strong></summary>

```text
TermSearch/
├── assets/
│   └── banner.svg           # banner do README
├── termsearch.py            # entrada executável usada no repositório
├── termsearch_core/
│   ├── __init__.py          # metadados e versão
│   ├── __main__.py          # python -m termsearch_core
│   ├── app.py               # contexto compartilhado
│   ├── browser.py           # detecção e abertura de navegadores
│   ├── cli.py               # opções, códigos de saída e tratamento de erros
│   ├── commands.py          # comandos e roteamento
│   ├── constants.py         # padrões, navegadores e aliases
│   ├── data.py              # persistência, validação e datas
│   ├── menu.py              # menu interativo
│   ├── settings.py          # comandos e menus de configuração
│   ├── sites.py             # URLs, atalhos e buscas
│   └── ui.py                # cores, banner, tabelas e prompts
├── tests/                   # testes com unittest
├── pyproject.toml           # instalação e comando `termsearch`
├── .gitignore
├── AGENTS.md
└── README.md
```

</details>

<details>
<summary><strong>Testar a abertura sem abrir um navegador real</strong></summary>

Crie um executável falso e configure-o como navegador:

```bash
cat > /tmp/fake-browser <<'SH'
#!/bin/sh
printf '%s\n' "$1" >> /tmp/opened-urls.txt
SH
chmod +x /tmp/fake-browser

TERMSEARCH_DATA_DIR=/tmp/termsearch-teste \
  python3 termsearch.py config navegador /tmp/fake-browser
TERMSEARCH_DATA_DIR=/tmp/termsearch-teste \
  TERMSEARCH_SKIP_NETWORK_CHECK=1 \
  python3 termsearch.py youtube.com
```

O endereço aberto será registrado em `/tmp/opened-urls.txt`.

</details>

---

## Compatibilidade e limitações

- **Linux** é o ambiente principal de desenvolvimento e testes.
- Os caminhos para **macOS** e **Windows** estão implementados e cobertos por
  testes de unidade, mas não foram validados em máquinas reais neste repositório.
- A abertura depende de ferramentas do sistema (`xdg-open`, `gio`, `open`,
  `wslview`, `startfile`). Se nenhuma estiver disponível, o TermSearch tenta o
  módulo `webbrowser` do Python.
- A abertura é assíncrona: o TermSearch confirma que o comando foi iniciado, mas
  não garante que a página terminou de carregar.
- A verificação de conexão é apenas um aviso heurístico; ela não bloqueia a abertura.
- A pesquisa na web abre o navegador. O TermSearch não faz scraping nem coleta resultados.
- Em terminais muito estreitos, o banner completo é substituído por uma versão
  compacta. Com `TERM=dumb`, os símbolos decorativos viram ASCII.
- Não há sincronização entre máquinas. O `data.json` pode ser copiado manualmente.

---

## Licença

Este projeto não inclui um arquivo de licença. Consulte o responsável pelo
repositório antes de redistribuí-lo.

---

<div align="center">

**TermSearch** · feito para deixar a web a um comando de distância.

<sub>Se o projeto for útil para você, deixe uma estrela no repositório.</sub>

</div>
