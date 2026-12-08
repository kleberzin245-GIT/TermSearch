# Changelog

Todas as mudanças relevantes do TermSearch são registradas aqui.
O formato segue [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/)
e o versionamento segue [SemVer](https://semver.org/lang/pt-BR/).

## [Não publicado]

### Adicionado
- `termsearch atalhos sugeridos`: sugere atalhos para sites abertos ao menos
  3 vezes e ainda sem atalho, com nome livre derivado do domínio.
- Workflow de testes no GitHub Actions (Linux, macOS e Windows).
- Comando `stats`: contagens, arquivo de dados e sites mais abertos.
- Comando `backup`: cópia datada dos seus dados em `backups/`.
- GIF de demonstração gerado com VHS em `docs/demo.gif` e embutido no README.
- Tema `xp` como padrão, em estilo Windows XP/Frutiger Aero: barrinha de janela
  com botões `[_][□][X]` no banner e nos painéis, banner do GitHub redesenhado
  (céu/colina Bliss) e carinhas (`:)`, `:3`, `:/`, `(>_<)`) nas mensagens de status.

### Corrigido
- Descrições muito longas estourando a largura em listas e no Navigator —
  meta e rótulos agora são truncados.

## [2.1.0] — 2026-12-07

### Adicionado
- Identidade visual compartilhada (`visual.py`): paleta semântica, temas
  `escuro`, `claro`, `mono` e `neon`, detecção truecolor/256/16/sem cor,
  banner com degradê, painéis arredondados e tabelas com colunas inteligentes.
- Spinner braille em thread, limpo ao terminar e desligado em pipe.
- Navegação interativa com setas, Home/End, PageUp/PageDown, Enter, `/` para
  filtrar e `q` para voltar; fallback numérico sem TTY.
- Histórico e edição de linha com `readline`, incluindo TAB para comandos,
  atalhos, prefixos e sites recentes.
- Interpretação inteligente de entradas: URL, domínio, IP, `localhost:porta`,
  atalho, site popular, erro de digitação ou termo de busca.
- Fuzzy search com acentos, caixa, prefixo, sigla, substring e erros; ranking
  por semelhança, frequência e recência; sugestão “Você quis dizer…?”.
- Prefixos de busca embutidos (`g:`, `ddg:`, `bing:`, `brave:`, `yt:`, `gh:`,
  `w:`, `so:`, `maps:`, `gi:`, `ml:`) e motores personalizados via
  `motores add`.
- Busca global local em `buscar <texto>`, com tipo, trecho destacado e
  abertura por número ou setas.
- Frequência de uso em histórico e pesquisas, com migração retrocompatível.
- Opções `--tema` e `--sem-animacoes` e configurações `config tema` e
  `config animacoes`.
- README redesenhado, `LICENSE` MIT, `CHANGELOG.md`, roteiro VHS em
  `docs/demo.tape` e metadados sugeridos em `docs/github-metadata.md`.
- Testes para temas, detecção de cor, painéis/tabelas, caracteres largos,
  spinner em pipe, fuzzy, interpretação, busca global e frequência.

### Alterado
- `buscar` agora é busca global local; pesquisa na web continua em
  `pesquisar`.
- Palavras comuns sem domínio (por exemplo, `python`) viram pesquisa em vez de
  abrir `python.com`.
- Saída em pipe, `NO_COLOR` ou `TERM=dumb` usa somente ASCII, sem animação.
- Versão atualizada para **2.1.0**.

### Corrigido
- Comando `motores` e abertura de pesquisas por prefixo, que estavam
  incompletos no trabalho pendente.
- Alinhamento de painéis e tabelas com acentos, ANSI e caracteres de largura
  dupla.

## [2.0.0] — 2026-12-07

- Primeira versão estável publicada com abertura de sites, histórico,
  favoritos, atalhos, pesquisa, configuração, menu interativo e testes.
