"""
Módulo de filtros fornece funções para validar nomes de tabelas contra
uma lista de expressões regulares.

O objetivo é permitir que tabelas internas (por exemplo, tabelas do
ArcGIS Enterprise Geodatabase) sejam ignoradas de forma simples e
flexível.
"""

import re
from typing import Sequence


def _compilar_padroes(padroes: Sequence[str]) -> list[re.Pattern[str]]:
    """Compila uma lista de strings em objetos ``re.Pattern``.

    Parâmetros
    ----------
    padroes:
        Sequência de expressões regulares em formato de string.

    Retorna
    -------
    list[re.Pattern[str]]
        Lista de padrões compilados.
    """
    return [re.compile(p) for p in padroes]


def tabela_deve_ser_ignorada(
    nome_tabela: str,
    padroes: Sequence[str],
) -> bool:
    """Verifica se o nome da tabela corresponde a algum padrão de ignore.

    Parâmetros
    ----------
    nome_tabela:
        Nome da tabela a ser avaliada.
    padroes:
        Sequência de expressões regulares.  Se o nome da tabela casar com
        qualquer uma delas, a tabela será considerada ``ignorada``.

    Retorna
    -------
    bool
        ``True`` se a tabela deve ser ignorada, ``False`` caso contrário.
    """
    for padrao in _compilar_padroes(padroes):
        if padrao.search(nome_tabela):
            return True
    return False


def filtrar_tabelas(
    nomes: Sequence[str],
    padroes: Sequence[str],
) -> list[str]:
    """Retorna apenas os nomes de tabela que **não** casam com nenhum padrão.

    Parâmetros
    ----------
    nomes:
        Sequência de nomes de tabela.
    padroes:
        Expressões regulares que identificam tabelas a serem ignoradas.

    Retorna
    -------
    list[str]
        Lista filtrada contendo somente tabelas válidas.
    """
    return [n for n in nomes if not tabela_deve_ser_ignorada(n, padroes)]
