<div align="center">

<img src="TermSearch-banner.png" alt="TermSearch — abra qualquer site direto do terminal" width="900">

### Um atalho entre o seu terminal e a web.

Digite um site, um atalho ou uma dúvida. O TermSearch entende a intenção,
abre o navegador e guarda tudo localmente — **sem conta, sem nuvem, sem complicação**.

[![Python](https://img.shields.io/badge/Python-3.9%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/downloads/)
[![Versão](https://img.shields.io/badge/Vers%C3%A3o-2.1.0-0891B2?style=for-the-badge)](CHANGELOG.md)
[![Licença](https://img.shields.io/badge/Licen%C3%A7a-MIT-16A34A?style=for-the-badge)](LICENSE)
[![Testes](https://img.shields.io/badge/Testes-206%20passando-22C55E?style=for-the-badge)](#testes)
[![Dependências](https://img.shields.io/badge/Depend%C3%AAncias-0-334155?style=for-the-badge)](pyproject.toml)

[**Instalação**](#instalação) · [**Uso rápido**](#uso-rápido) · [**Busca inteligente**](#busca-inteligente) · [**Comandos**](#comandos) · [**Temas**](#temas-e-aparência) · [**FAQ**](#perguntas-frequentes)

</div>

---

## Destaques

| | Recurso | O que faz |
|:-:|:--|:--|
| 🧠 | **Interpretação inteligente** | Diferencia URL, domínio, IP, `localhost:porta`, atalho, prefixo de motor e termo de busca. |
| 🔎 | **Busca global local** | `termsearch buscar python` procura em histórico, favoritos, atalhos e pesquisas. |
| 🎯 | **Fuzzy search** | Ignora acentos e caixa, entende prefixos, siglas e erros como `gihtub`. |
| ⚡ | **Prefixos de motor** | `yt: lofi`, `gh: termsearch`, `w: gato`, `maps: café` e motores personalizados. |
| 🕘 | **Histórico, favoritos e atalhos** | Listas navegáveis com setas, filtro `/`, Enter e fallback por número. |
| 🪟 | **Tema XP (padrão)** | Visual Windows XP/Frutiger Aero: barrinha azul com botões `[_][□][X]`, céu e colina verde, e carinhas `:)` `:3` por todo o terminal — mais `escuro`, `claro`, `mono` e `neon`. |
| 🧱 | **Painéis e tabelas** | Bordas arredondadas, títulos na moldura, colunas inteligentes e truncamento `…`. |
| 🔐 | **Dados locais** | Um único `~/.termsearch/data.json`, gravação atômica e permissões `0600`. |
| 📦 | **Zero dependências** | Só a biblioteca padrão; `colorama` é opcional no Windows. |

---

## Prévia

<img src="docs/demo.gif" alt="Demonstração do TermSearch no terminal" width="900">

> GIF gerado com `vhs docs/demo.tape`.
> Enquanto isso, esta é a saída real do programa:

```text
$ termsearch yt: lofi
  • Pesquisando no YouTube: "lofi"…
  ✔ youtube.com/results?search_query=lofi aberto no navegador padrão

$ termsearch gihtub
  • Você quis dizer "github (github.com)"?
  ✔ github.com aberto no navegador padrão  (atalho "gh")

$ termsearch buscar python
  BUSCA LOCAL                                              3 resultados
  ─────────────────────────────────────────────────────────────────────
    1     python asyncio                          ⌕ pesquisa  agora
    2     python.org                              ↺ histórico  ontem
    3     py  python.org                          ⌁ atalho
```

Em `NO_COLOR`, `TERM=dumb` ou saída redirecionada, o TermSearch usa apenas ASCII,
sem animação e sem caracteres de controle.

---

## Instalação

Precisa de **Python 3.9+** e um navegador. O jeito recomendado é o `pipx`:

```bash
git clone https://github.com/kleberzin245-GIT/TermSearch.git
cd TermSearch && pipx install .
```

Sem instalar nada globalmente:

```bash
python3 termsearch.py
```

Confira com `termsearch --version` (esperado: `TermSearch 2.1.0`). No Windows,
troque `python3` por `python`. Se as cores não aparecerem em consoles antigos,
instale o opcional `colorama`.

<details>
<summary><strong>Outras formas de instalar e resolver problemas</strong></summary>

### pip no usuário

```bash
python3 -m pip install --user .
```

### Rodar como módulo

```bash
python3 -m termsearch_core
```

### O comando não aparece

| Problema | Solução |
|:--|:--|
| `termsearch: command not found` | Abra um terminal novo, rode `hash -r` e, se necessário, `pipx ensurepath`. |
| Mudei o código, mas o comando está igual | `pipx reinstall termsearch` dentro da pasta do projeto. |
| Quero remover | `pipx uninstall termsearch`; os dados permanecem em `~/.termsearch`. |
| As cores atrapalham | `termsearch --no-color` ou `NO_COLOR=1 termsearch`. |

</details>

---

## Uso rápido

| Quero… | Digite |
|:--|:--|
| Abrir um site | `termsearch youtube.com` |
| Abrir um site popular sem `.com` | `termsearch youtube` |
| Pesquisar na web | `termsearch pesquisar "python asyncio"` |
| Pesquisar direto no YouTube | `termsearch yt: lofi` |
| Buscar nos meus dados | `termsearch buscar python` |
| Abrir vários sites | `termsearch github wikipedia.org` |
| Usar um atalho | `termsearch gh` |
| Abrir o menu interativo | `termsearch` |

### O que conta como site?

- URLs completas: `https://example.com/a?b=1`
- domínios: `github.com`, `bücher.de`
- IPs e portas: `127.0.0.1:8080`, `localhost:3000`
- atalhos exatos: `gh`, `yt`, `wiki`
- sites populares sem domínio: `youtube`, `github`, `wikipedia`
- erros claros de digitação em atalhos/sites populares: `gihtub` → `github.com`

Qualquer outro texto — `python`, `bom dia`, `receita de bolo` — vira **pesquisa
na web**, com a interpretação explicada na tela. URLs com credenciais ou
caracteres de controle são recusadas.

---

## Busca inteligente

### Prefixos de motor

Use `prefixo: termo` para escolher o destino sem mudar a configuração:

| Prefixo | Motor | Prefixo | Motor |
|:--:|:--|:--:|:--|
| `g:` | Google | `ddg:` | DuckDuckGo |
| `bing:` | Bing | `brave:` | Brave |
| `yt:` | YouTube | `gh:` | GitHub |
| `w:` | Wikipédia | `so:` | Stack Overflow |
| `maps:` | Google Maps | `gi:` | Google Imagens |
| `ml:` | Mercado Livre | | |

Crie os seus com uma URL que contenha exatamente `{q}`:

```bash
termsearch motores add npm https://www.npmjs.com/search?q={q} "npm"
termsearch npm: fastapi
termsearch motores remover npm
termsearch motores
```

### Busca global local

`termsearch buscar <texto>` procura em **histórico, favoritos, atalhos e
pesquisas** ao mesmo tempo. O resultado mostra o tipo (`histórico`, `favorito`,
`atalho`, `pesquisa`), o trecho correspondente e permite abrir por número ou
com as setas. A ordenação combina semelhança, frequência de uso e recência.

### Fuzzy search

- ignora acentos e diferença entre maiúsculas/minúsculas;
- aceita prefixo, substring e siglas (`gh` → GitHub);
- tolera pequenos erros (`gihtub`, `wkipedia`);
- mostra **“Você quis dizer…?”** quando a correção é clara;
- nunca transforma uma palavra comum em domínio `.com` por acidente.

<details>
<summary><strong>Ranking, autocomplete e migração de dados</strong></summary>

- Cada item recebe uma pontuação de semelhança; frequência e recência entram
  como desempate.
- No menu, `TAB` completa comandos, atalhos, prefixos e sites do histórico
  quando `readline` está disponível.
- Listas longas abrem um seletor com `↑↓`, `Home/End`, `PageUp/PageDown`,
  Enter para abrir, `/` para filtrar e `q` para voltar. Sem TTY, o fallback
  numérico continua funcionando.
- O `data.json` mantém a versão de esquema e aceita arquivos antigos; campos
  novos (`frequencia`, `tema`, `animacoes`, motores personalizados) são
  normalizados na leitura.

</details>

---

## Menu interativo

Execute `termsearch` sem argumentos. Dentro do menu, digite o comando **sem**
o prefixo `termsearch`:

| Entrada | Ação |
|:--|:--|
| `youtube.com` ou `gh` | Abre o site ou atalho |
| `hist` | Histórico navegável |
| `pesquisas` | Pesquisas recentes |
| `fav` | Favoritos |
| `atalhos` | Atalhos |
| `buscar python` | Busca global local |
| `pesquisar "termo"` | Pesquisa na web |
| `config` | Configurações interativas |
| `tela` | Limpa e redesenha |
| `?` | Ajuda |
| `q` ou `0` | Sai |

Depois de uma lista, use as setas e Enter ou digite o número do item.

---

## Comandos

### Abrir e pesquisar

| Comando | Também aceita | O que faz |
|:--|:--|:--|
| `termsearch <entrada...>` | — | Interpreta sites, atalhos, prefixos e pesquisas |
| `termsearch pesquisar <termo...>` | `pesquisa`, `search` | Pesquisa no motor configurado |
| `termsearch buscar <termo...>` | `busca`, `procurar`, `find` | Busca global nos dados locais |
| `termsearch historico [filtro\|número]` | `hist` | Lista, filtra ou abre um site |
| `termsearch pesquisas [filtro\|número]` | `buscas` | Lista, filtra ou repete uma pesquisa |
| `termsearch favoritos [filtro\|número]` | `fav`, `favs` | Lista, filtra ou abre um favorito |

### Organizar

| Comando | O que faz |
|:--|:--|
| `termsearch favoritar [site...]` | Favorita sites; sem argumento, o último aberto |
| `termsearch desfavoritar [número\|site...]` | Remove favoritos |
| `termsearch atalhos [filtro]` | Lista os atalhos |
| `termsearch atalhos add <nome> <site>` | Cria ou atualiza um atalho |
| `termsearch atalhos remover <nome>` | Remove um atalho |
| `termsearch atalhos sugeridos` | Sugere atalhos dos sites abertos 3+ vezes |
| `termsearch motores [listar]` | Lista motores embutidos e personalizados |
| `termsearch motores add <prefixo> <url> [nome]` | Cria um prefixo de busca |
| `termsearch motores remover <prefixo>` | Remove um prefixo personalizado |
| `termsearch limpar [sim]` | Apaga histórico e pesquisas; favoritos e atalhos ficam |
| `termsearch stats` | Estatísticas dos seus dados locais |
| `termsearch backup` | Copia seus dados para `backups/` |

### Configuração e ajuda

| Comando | O que faz |
|:--|:--|
| `termsearch config` | Menu interativo de configuração |
| `termsearch config navegador <nome\|caminho>` | Define o navegador |
| `termsearch config busca <google\|duckduckgo>` | Define o motor padrão |
| `termsearch config tema <xp\|escuro\|claro\|mono\|neon>` | Define o tema (`xp` é o padrão) |
| `termsearch config animacoes <on\|off>` | Liga ou desliga animações |
| `termsearch ajuda` | Mostra a ajuda |
| `termsearch versao` | Mostra a versão |

### Opções globais

| Opção | O que faz |
|:--|:--|
| `-h`, `--help` | Mostra a ajuda |
| `-v`, `-V`, `--version` | Mostra a versão |
| `--no-color`, `--sem-cor` | Desativa as cores nesta execução |
| `--tema <nome>`, `--theme <nome>` | Usa um tema nesta execução |
| `--sem-animacoes`, `--no-animations` | Desativa animações nesta execução |
| `--` | Trata os próximos argumentos como texto literal |

---

## Temas e aparência

```bash
termsearch config tema xp       # padrão, estilo Windows XP :)
termsearch config tema escuro
termsearch config tema claro
termsearch config tema mono
termsearch config tema neon

termsearch --tema neon
termsearch config animacoes off
```

A paleta é semântica: destaque, secundário, sucesso, erro, aviso, seleção,
borda, link e trecho destacado. A capacidade do terminal é detectada em camadas:

| Capacidade | Como é detectada | Resultado |
|:--|:--|:--|
| truecolor | `COLORTERM=truecolor` ou `24bit` | RGB completo no banner e nos painéis |
| 256 cores | `TERM` com `256color` | Conversão para a paleta xterm-256 |
| 16 cores | terminais básicos | Códigos ANSI clássicos |
| sem cor | pipe, `NO_COLOR`, `TERM=dumb`, `CLICOLOR=0` | Texto puro, sem ESC |

Com o tema `xp` (padrão), o banner e os painéis ganham barrinha de janela estilo Windows XP com botões `[_][□][X]` e carinhas como `:)` e `:3`. O banner usa degradê vertical e vira uma versão compacta em terminais estreitos.
Painéis têm título na borda e largura adaptativa; tabelas calculam colunas com
`unicodedata.east_asian_width`, truncam com `…` e alinham números à direita.
O spinner braille roda em uma thread, é limpo ao terminar e fica desligado em pipe.

---

## Atalhos prontos

| Atalho | Site | Atalho | Site |
|:--:|:--|:--:|:--|
| `yt` | youtube.com | `gh` | github.com |
| `gg` | google.com | `gm` | mail.google.com |
| `maps` | maps.google.com | `fb` | facebook.com |
| `ig` | instagram.com | `tw` | x.com |
| `li` | linkedin.com | `rd` | reddit.com |
| `wa` | web.whatsapp.com | `wiki` | wikipedia.org |

Crie os seus:

```bash
termsearch atalhos add noticias g1.globo.com
termsearch atalhos add docs docs.python.org
termsearch atalhos remover noticias
termsearch atalhos sugeridos
```

Regras: até 20 caracteres, começando por letra ou número; letras, números,
`-` e `_`; o nome não pode coincidir com um comando.

---

## Seus dados

```text
~/.termsearch/data.json
```

| O que fica lá | Limite |
|:--|:--|
| Histórico | 500 entradas, com data, rótulo e frequência |
| Pesquisas | 100 buscas recentes, com frequência |
| Favoritos | Sites marcados manualmente |
| Atalhos | Padrões e personalizados |
| Preferências | Navegador, motor, tema, animações, motores personalizados |

Para usar outra pasta:

```bash
TERMSEARCH_DATA_DIR=~/meus-dados termsearch
```

<details>
<summary><strong>Segurança, privacidade e recuperação</strong></summary>

- Gravação atômica com `os.replace` e permissões `0600` em POSIX.
- JSON corrompido é preservado como `data.json.corrupt-AAAAmmdd-HHMMSS.bak`.
- Esquemas perigosos (`javascript:`, `data:`, `file:`) e credenciais embutidas
  são recusados.
- Textos de rede/disco são limpos de ANSI e caracteres de controle antes de
  aparecer na tela.
- Não há conta, telemetria nem servidor próprio. A pesquisa na web apenas abre
  a URL do motor escolhido no seu navegador.
- A checagem de conexão é heurística e não bloqueia a abertura; desative com
  `TERMSEARCH_SKIP_NETWORK_CHECK=1`.

</details>

---

## Perguntas frequentes

<details>
<summary><strong>Preciso de internet para usar?</strong></summary>

Para abrir sites e pesquisar, sim. Histórico, favoritos, atalhos e busca local
funcionam sem rede.

</details>

<details>
<summary><strong>O TermSearch coleta meus dados?</strong></summary>

Não. Tudo fica no seu computador. A busca na web abre a URL do Google,
DuckDuckGo ou do motor escolhido, como se você tivesse digitado lá.

</details>

<details>
<summary><strong>Funciona no Windows e no macOS?</strong></summary>

Os caminhos de detecção, abertura e teclado estão implementados para as três
plataformas (termios/msvcrt). O Linux é o ambiente principal de desenvolvimento
e testes; macOS e Windows ainda não foram validados em máquinas reais aqui.

</details>

<details>
<summary><strong>O arquivo de dados corrompeu. Perdi tudo?</strong></summary>

Provavelmente não. Procure `data.json.corrupt-*.bak` na mesma pasta e recupere
os dados manualmente ou renomeie a cópia após corrigir o problema.

</details>

<details>
<summary><strong>Como atualizo ou desinstalo?</strong></summary>

```bash
cd TermSearch && git pull && pipx reinstall termsearch
pipx uninstall termsearch
```

Seus dados continuam em `~/.termsearch` até você apagá-los.

</details>

---

## Desenvolvimento

```bash
git clone https://github.com/kleberzin245-GIT/TermSearch.git
cd TermSearch
python3 termsearch.py
```

### Testes

```bash
python3 -m compileall -q termsearch_core tests termsearch.py
TERM=dumb python3 -m unittest discover -s tests -v
```

A suíte cobre interpretação de entradas, fuzzy/ranking, prefixos, autocomplete,
temas, detecção de cor, painéis/tabelas com acentos e caracteres largos, spinner
em pipe, migração do `data.json`, histórico, favoritos, atalhos, configuração,
navegadores simulados, CLI e menu. Nenhum teste acessa a rede real.

<details>
<summary><strong>Estrutura do projeto</strong></summary>

```text
TermSearch/
├── assets/banner.svg
├── docs/demo.tape           # roteiro VHS para gerar o GIF
├── docs/github-metadata.md  # descrição e topics sugeridos
├── termsearch.py
├── termsearch_core/
│   ├── app.py               # contexto compartilhado
│   ├── browser.py           # detecção e abertura de navegadores
│   ├── cli.py               # opções, códigos de saída e erros
│   ├── commands.py          # comandos, busca global e roteamento
│   ├── constants.py         # padrões, motores, aliases e versão
│   ├── data.py              # persistência, migração e frequência
│   ├── interactive.py       # setas, filtro, readline e fallback
│   ├── menu.py              # menu, dashboard e autocomplete
│   ├── settings.py          # configuração e temas
│   ├── sites.py             # URLs, atalhos e prefixos
│   ├── smart_search.py      # fuzzy, ranking e interpretação
│   ├── ui.py                # fachada visual do TermSearch
│   └── visual.py            # paleta, temas, painéis, tabelas, spinner
├── tests/
├── CHANGELOG.md
├── LICENSE
└── pyproject.toml
```

</details>

<details>
<summary><strong>Testar a abertura sem abrir um navegador real</strong></summary>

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

</details>

---

## Compatibilidade e limitações

- **Linux** é o ambiente principal de desenvolvimento e testes.
- macOS e Windows têm caminhos implementados e testados por unidade, mas não
  foram validados em máquinas reais neste repositório.
- A abertura depende de `xdg-open`, `gio`, `open`, `wslview`, `startfile` ou do
  módulo `webbrowser`.
- A confirmação é de que o comando foi iniciado, não de que a página carregou.
- A verificação de conexão é apenas um aviso e pode ser desativada.
- A busca na web não faz scraping: apenas abre o navegador.
- O seletor de setas exige TTY real; fora dele, o fallback numérico é usado.

---

## Licença

Distribuído sob a licença **MIT**. Veja [LICENSE](LICENSE).

---

<div align="center">

**TermSearch** · feito para deixar a web a um comando de distância.

<sub>Se o projeto for útil, deixe uma estrela no repositório.</sub>

</div>
