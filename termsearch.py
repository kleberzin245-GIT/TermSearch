#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""TermSearch — abra qualquer site direto do terminal.

Este arquivo é o ponto de entrada usado para rodar o projeto direto do
repositório. A implementação fica no pacote ``termsearch_core``.
"""

from termsearch_core.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
