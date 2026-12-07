# TermSearch

**Abra qualquer site direto do terminal.**

TermSearch é um inicializador de sites para o terminal: digite um domínio, uma palavra ou um atalho, e ele abre o endereço no seu navegador. Também mantém histórico, favoritos, atalhos e pesquisas recentes — tudo localmente, sem conta e sem serviços externos.

```text
  ████████╗███████╗██████╗ ███╗   ███╗
  ╚══██╔══╝██╔════╝██╔══██╗████╗ ████║
     ██║   █████╗  ██████╔╝██╔████╔██║
     ██║   ██╔══╝  ██╔══██╗██║╚██╔╝██║
     ██║   ███████╗██║  ██║██║ ╚═╝ ██║
     ╚═╝   ╚══════╝╚═╝  ╚═╝╚═╝     ╚═╝
        S E A R C H   ·   v2.0.0
  TermSearch  ·  Abra qualquer site direto do terminal.
```

---

## Índice

- [Destaques](#destaques)
- [Prévia](#prévia)
- [Instalação](#instalação)
- [Uso rápido](#uso-rápido)
- [Menu interativo](#menu-interativo)
- [Comandos](#comandos)
- [Atalhos padrão](#atalhos-padrão)
- [Configuração](#configuração)
- [Dados e privacidade](#dados-e-privacidade)
- [Estrutura do projeto](#estrutura-do-projeto)
- [Desenvolvimento e testes](#desenvolvimento-e-testes)
- [Compatibilidade e limitações](#compatibilidade-e-limitações)

---

## Destaques

- **Interface de terminal cuidada** — banner, hierarquia visual, cores discretas e estados vazios.
- **Abertura inteligente** — aceita `youtube.com`, `youtube`, URLs completas, `localhost:3000` e atalhos como `yt`.
- **Vários sites de uma vez** — `termsearch youtube github`.
- **Pesquisa na web** — Google ou DuckDuckGo, com histórico de pesquisas.
- **Histórico e favoritos** — listas com datas relativas, marcação de favoritos e abertura por número.
- **Atalhos personalizados** — crie, atualize e remova apelidos para seus sites.
- **Busca local por filtro** — `historico python`, `favoritos github`, `pesquisas asyncio`.
- **Configuração de navegador** — padrão do sistema ou um navegador específico.
- **Dados locais e seguros** — gravação atômica, permissões restritas e backup automático de arquivos corrompidos.
- **Sem dependências obrigatórias** — apenas a biblioteca padrão do Python. `colorama` é opcional no Windows.
- **Degradação elegante** — respeita `NO_COLOR`, funciona sem cores e nunca mostra traceback em uso normal.

---

## Prévia

### Menu principal

```text
  ████████╗███████╗██████╗ ███╗   ███╗
  ╚══██╔══╝██╔════╝██╔══██╗████╗ ████║
     ██║   █████╗  ██████╔╝██╔████╔██║
     ██║   ██╔══╝  ██╔══██╗██║╚██╔╝██║
     ██║   ███████╗██║  ██║██║ ╚═╝ ██║
     ╚═╝   ╚══════╝╚═╝  ╚═╝╚═╝     ╚═╝
        S E A R C H   ·   v2.0.0
  TermSearch  ·  Abra qualquer site direto do terminal.
  ──────────────────────────────────────────────────

  RECENTES                                                             2 itens
  ──────────────────────────────────────────────────────────────────────────────
  •   youtube.com                                                           agora
  •   Pesquisa: python asyncio                                              agora

  navegador padrão  ·  histórico 2  ·  favoritos 0  ·  atalhos 12
  hist histórico   fav favoritos   atalhos atalhos   config config   ? ajuda   0/q sair
```

### Histórico

```text
  HISTÓRICO RECENTE                                                    3 itens
  ──────────────────────────────────────────────────────────────────────────────
    1     github.com                                                     há 2 min
    2  ★  youtube.com                                                    hoje 14:32
    3     Pesquisa: python asyncio                                       ontem 09:10

  ★ = favorito

  Digite o número para abrir (Enter para voltar):
```

### Configuração

```text
  CONFIGURAÇÕES
  ──────────────────────────────────────────────────────────────────────────────
  Navegador   navegador padrão do sistema
  Busca       Google
  Dados       ~/.termsearch/data.json

  1  Alterar navegador
  2  Alterar motor de busca
  0  Voltar
```

---

## Instalação

### Requisitos

- Python **3.9 ou superior**.
- Um navegador instalado e um abridor de URLs do sistema (`xdg-open`, `gio`, `open`, etc.).
- Nenhuma biblioteca Python obrigatória.

### Rodar direto do repositório

```bash
git clone <url-do-repositorio> TermSearch
cd TermSearch
python3 termsearch.py
```

O projeto também pode ser executado como módulo:

```bash
python3 -m termsearch_core
```

### Instalar o comando `termsearch`

Com `pipx` (recomendado para aplicações de terminal):

```bash
pipx install .
```

Ou com `pip`:

```bash
python3 -m pip install --user .
```

Depois:

```bash
termsearch --version
termsearch youtube.com
```

### Gerenciar a instalação com `pipx`

O `pipx` instala o comando em um ambiente isolado, fora do repositório, e cria um atalho em `~/.local/bin`. Se o comando não for encontrado logo após a instalação:

- abra um terminal novo; ou
- execute `hash -r` para limpar o cache de comandos do shell;
- se `~/.local/bin` não estiver no `PATH`, rode `pipx ensurepath` e abra um terminal novo.

O `pipx install .` copia o código para esse ambiente. Depois de alterar o projeto, atualize o comando instalado com:

```bash
pipx reinstall termsearch
```

Para remover o comando:

```bash
pipx uninstall termsearch
```

### Windows (opcional)

Em terminais modernos, o suporte a cores já costuma estar disponível. Se estiver usando um console antigo, instale o `colorama` opcional:

```bash
python -m pip install colorama
```

O TermSearch continua funcionando sem ele.

---

## Uso rápido

```bash
# Abre um site
termsearch youtube.com

# Completa com .com automaticamente
termsearch youtube

# Abre vários sites
termsearch github.com wikipedia.org

# Usa um atalho
termsearch gh

# Usa um atalho personalizado (exemplo: local = localhost:3000)
termsearch local

# Pesquisa na web
termsearch pesquisar "python asyncio"

# Vê os últimos sites
termsearch historico

# Filtra o histórico
termsearch historico python

# Favorita o último site aberto
termsearch favoritar

# Lista e remove favoritos
termsearch favoritos
termsearch desfavoritar 1

# Cria um atalho
termsearch atalhos add noticias g1.globo.com

# Escolhe o navegador
termsearch config navegador firefox

# Escolhe o motor de busca
termsearch config busca duckduckgo

# Abre o menu interativo
termsearch
```

### Saída de exemplo

```text
$ termsearch youtube.com
  ✔ youtube.com aberto no navegador padrão do sistema

$ termsearch gh
  ✔ github.com aberto no navegador padrão do sistema  (atalho "gh")

$ termsearch pesquisar "python asyncio"
  • Pesquisando "python asyncio" em Google…
  ✔ Pesquisa aberta: "python asyncio"
```

---

## Menu interativo

Execute `termsearch` sem argumentos em um terminal interativo.

No menu, digite diretamente:

| Entrada | Ação |
| --- | --- |
| `youtube.com` | Abre o site |
| `gh` | Abre o atalho |
| `hist` | Lista o histórico e permite abrir por número |
| `fav` | Lista os favoritos |
| `atalhos` | Lista os atalhos |
| `config` | Abre as configurações |
| `pesquisar "termo"` | Pesquisa na web |
| `favoritar`, `desfavoritar`, `limpar` | Organiza seus dados |
| `?` | Mostra a ajuda |
| `q` ou `0` | Sai |
| `tela` | Limpa a tela e redesenha o painel |

Os mesmos comandos funcionam na CLI com o prefixo `termsearch`, por exemplo `termsearch hist` ou `termsearch config`.

---

## Comandos

| Comando | Aliases | Descrição |
| --- | --- | --- |
| `ajuda` | `help`, `h`, `?` | Mostra a ajuda |
| `versao` | `version`, `v` | Mostra a versão |
| `historico [filtro\|número]` | `hist` | Lista ou abre um site do histórico |
| `pesquisas [filtro\|número]` | `buscas` | Lista ou repete pesquisas recentes |
| `favoritos [filtro\|número]` | `fav`, `favs` | Lista ou abre favoritos |
| `favoritar [site...]` | — | Favorita sites; sem argumento, o último aberto |
| `desfavoritar [número\|site...]` | `remover-favorito` | Remove favoritos |
| `atalhos [filtro]` | `atalho` | Lista atalhos |
| `atalhos add <nome> <site>` | — | Cria ou atualiza um atalho |
| `atalhos remover <nome>` | — | Remove um atalho |
| `config` | `configuracao`, `configuracoes` | Abre as configurações |
| `config navegador <nome\|caminho>` | — | Define o navegador |
| `config busca <google\|duckduckgo>` | — | Define o motor de busca |
| `pesquisar <termo...>` | `pesquisa`, `buscar`, `search` | Pesquisa na web |
| `limpar [sim]` | — | Apaga histórico de sites e pesquisas |
| `<site>` / `<atalho>` | — | Abre o destino |

### Opções globais

| Opção | Descrição |
| --- | --- |
| `-h`, `--help` | Mostra a ajuda |
| `-v`, `-V`, `--version` | Mostra a versão |
| `--no-color` | Desativa cores nesta execução |
| `--` | Trata os próximos argumentos como texto literal |

---

## Atalhos padrão

| Atalho | Site |
| --- | --- |
| `yt` | youtube.com |
| `gh` | github.com |
| `gg` | google.com |
| `gm` | mail.google.com |
| `maps` | maps.google.com |
| `fb` | facebook.com |
| `ig` | instagram.com |
| `tw` | x.com |
| `li` | linkedin.com |
| `rd` | reddit.com |
| `wa` | web.whatsapp.com |
| `wiki` | wikipedia.org |

Os atalhos padrão podem ser removidos ou substituídos. Crie os seus com:

```bash
termsearch atalhos add noticias g1.globo.com
termsearch atalhos add docs docs.python.org
termsearch atalhos remover noticias
```

Nomes de atalho aceitam letras, números, `-` e `_`, começam com letra ou número e têm até 20 caracteres. Nomes reservados para comandos não podem ser usados.

---

## Configuração

### Navegador

```bash
termsearch config navegador            # menu interativo
termsearch config navegador chrome     # navegador conhecido
termsearch config navegador firefox
termsearch config navegador /usr/bin/brave-browser
termsearch config navegador padrao     # volta ao padrão do sistema
```

Navegadores conhecidos: Chrome, Firefox, Edge, Brave, Opera, Vivaldi e Safari (macOS).

Se o navegador escolhido não for encontrado no momento da abertura, o TermSearch avisa e tenta o navegador padrão do sistema.

### Motor de busca

```bash
termsearch config busca google
termsearch config busca duckduckgo
```

### Variáveis de ambiente

| Variável | Efeito |
| --- | --- |
| `TERMSEARCH_DATA_DIR` | Pasta alternativa para o `data.json` |
| `NO_COLOR` | Desativa cores quando presente, mesmo com valor vazio |
| `TERM=dumb` | Desativa cores, usa símbolos ASCII e um banner compacto |
| `TERMSEARCH_SKIP_NETWORK_CHECK` | Pula a verificação heurística de conexão |
| `TERMSEARCH_DEBUG` | Mostra o traceback de erros inesperados |

Exemplo:

```bash
TERMSEARCH_DATA_DIR=~/meus-dados termsearch historico
```

---

## Dados e privacidade

Tudo fica em um único arquivo local:

```text
~/.termsearch/data.json
```

O arquivo guarda:

- histórico de sites e pesquisas;
- favoritos;
- atalhos personalizados;
- preferências de navegador e motor de busca.

O TermSearch não envia dados para servidores próprios. A pesquisa na web abre a URL do mecanismo escolhido no seu navegador.

Quando você abre um site em um terminal interativo, o TermSearch faz uma verificação curta de conectividade (uma conexão TCP com `1.1.1.1:443` ou `8.8.8.8:53`) apenas para avisar se a rede parece indisponível. Nenhum dado da aplicação é enviado. Para desativar, use `TERMSEARCH_SKIP_NETWORK_CHECK=1`.

### Segurança e recuperação

- Gravação atômica: um arquivo temporário é escrito e trocado com `os.replace`.
- Permissões `0600` no arquivo de dados em sistemas POSIX.
- Se o JSON estiver corrompido, uma cópia é preservada como `data.json.corrupt-AAAAmmdd-HHMMSS.bak` e um novo conjunto de dados é iniciado.
- URLs com esquemas perigosos (`javascript:`, `data:`, `file:`) são rejeitadas.
- URLs com credenciais embutidas (`https://usuario:senha@exemplo.com`) são rejeitadas.
- Caracteres de controle são rejeitados na validação de URLs e removidos de rótulos, pesquisas e textos exibidos, inclusive quando vêm de dados antigos.

---

## Estrutura do projeto

```text
TermSearch/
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
│   ├── sites.py             # interpretação de URLs, atalhos e buscas
│   └── ui.py                # cores, banner, tabelas e prompts
├── tests/                   # testes com unittest
├── pyproject.toml           # instalação e comando `termsearch`
├── .gitignore
├── AGENTS.md
└── README.md
```

A implementação foi separada em módulos por responsabilidade. O arquivo `termsearch.py` permanece como ponto de entrada simples para preservar o uso original `python3 termsearch.py`.

---

## Desenvolvimento e testes

```bash
# Sintaxe
python3 -m compileall -q termsearch_core termsearch.py tests

# Testes automatizados
TERM=dumb python3 -m unittest discover -s tests -v

# Testes sem rede (a suíte não abre navegadores reais)
```

A suíte foi executada com Python 3.14.10 neste ambiente e cobre:

- interpretação e validação de sites, URLs, IPs, portas e IDN;
- busca e extração de termos;
- persistência, corrupção de arquivo, permissões e migração;
- histórico, favoritos, atalhos, configuração e limpeza;
- abertura de navegadores com processos simulados;
- cores, banner, truncamento e largura de terminal;
- CLI, menu interativo e execução via `termsearch.py` e `python -m termsearch_core`.

### Verificação manual sem abrir um navegador real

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

---

## Compatibilidade e limitações

- **Linux** é o ambiente principal de desenvolvimento e testes.
- Os caminhos de detecção para **macOS** e **Windows** estão implementados e cobertos por testes de unidade, mas não foram validados em máquinas reais neste repositório.
- A abertura de URLs depende de ferramentas do sistema (`xdg-open`, `gio`, `open`, `wslview`, `startfile`). Se nenhuma estiver disponível, o TermSearch tenta o módulo `webbrowser` do Python.
- A abertura é assíncrona: o TermSearch confirma que o comando do navegador foi iniciado, mas não consegue garantir que a página terminou de carregar.
- A verificação de conexão é apenas um aviso heurístico; ela não bloqueia a abertura. Use `TERMSEARCH_SKIP_NETWORK_CHECK=1` para desativá-la.
- A pesquisa na web abre o navegador. O TermSearch não faz scraping nem coleta resultados.
- Em terminais muito estreitos, o banner completo é substituído por uma versão compacta. Com `TERM=dumb` ou uma codificação que não aceite os símbolos, o TermSearch usa símbolos ASCII no lugar dos decorativos e não envia sequências ANSI de limpeza de tela.
- Não há sincronização entre máquinas. O arquivo `data.json` pode ser copiado manualmente.

---

## Licença

Este projeto não inclui um arquivo de licença. Consulte o responsável pelo repositório antes de redistribuí-lo.
