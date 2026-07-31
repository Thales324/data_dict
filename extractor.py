"""
Módulo de extração de metadados do banco de dados.

Utiliza exclusivamente o ``Inspector`` do SQLAlchemy para obter informações
sobre schemas, tabelas, views e colunas **sem** executar consultas SELECT
nas tabelas de dados.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.exc import SQLAlchemyError

from filters import filtrar_tabelas

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Estruturas de dados
# ---------------------------------------------------------------------------

@dataclass
class InfoColuna:
    """Representa os metadados de uma única coluna."""

    schema: str
    tabela: str
    coluna: str
    tipo: str
    nullable: bool
    default: str | None
    comentario: str | None
    pk: bool
    fk: str | None
    tamanho: str | None = None


@dataclass
class InfoRelacionamento:
    """Representa uma chave estrangeira entre duas tabelas."""

    schema_origem: str
    tabela_origem: str
    coluna_origem: str
    schema_destino: str
    tabela_destino: str
    coluna_destino: str
    on_delete: str | None = None
    on_update: str | None = None


@dataclass
class InfoTabela:
    """Representa os metadados de uma tabela ou view."""

    schema: str
    tabela: str
    tipo: str  # "Table", "View", "Materialized View"
    comentario: str | None
    colunas: list[InfoColuna] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Funções auxiliares
# ---------------------------------------------------------------------------

def _obter_comentario_tabela(
    inspector: Any,
    schema: str,
    tabela: str,
) -> str | None:
    """Obtém o comentário (remark) de uma tabela, se suportado pelo banco."""
    try:
        comentario = inspector.get_table_comment(tabela, schema=schema)
        texto = comentario.get("text") if isinstance(comentario, dict) else None
        return str(texto) if texto else None
    except NotImplementedError:
        return None
    except SQLAlchemyError as exc:
        logger.warning(
            "Erro ao obter comentário da tabela %s.%s: %s",
            schema, tabela, exc,
        )
        return None


def _obter_comentario_coluna(
    columns_info: list[dict[str, Any]],
    nome_coluna: str,
) -> str | None:
    """Extrai o comentário de uma coluna a partir da lista do Inspector."""
    for col in columns_info:
        if col.get("name") == nome_coluna:
            comment = col.get("comment")
            if comment is not None:
                return str(comment)
            return None
    return None


def _obter_chaves_primarias(
    inspector: Any,
    schema: str,
    tabela: str,
) -> set[str]:
    """Retorna o conjunto de nomes de colunas que compõem a PK."""
    try:
        pk = inspector.get_pk_constraint(tabela, schema=schema)
        if pk and "constrained_columns" in pk:
            return set(pk["constrained_columns"])
    except SQLAlchemyError as exc:
        logger.warning(
            "Erro ao obter PK de %s.%s: %s", schema, tabela, exc
        )
    return set()


def _obter_chaves_estrangeiras(
    inspector: Any,
    schema: str,
    tabela: str,
) -> dict[str, str]:
    """Mapeia coluna local -> representação da FK."""
    mapa: dict[str, str] = {}
    try:
        fks = inspector.get_foreign_keys(tabela, schema=schema)
        for fk in fks:
            colunas_locais = fk.get("constrained_columns", [])
            tabela_ref = fk.get("referred_table", "?")
            colunas_ref = fk.get("referred_columns", ["?"])
            for idx, col_local in enumerate(colunas_locais):
                col_ref = (
                    colunas_ref[idx] if idx < len(colunas_ref) else "?"
                )
                mapa[col_local] = f"{tabela_ref}.{col_ref}"
    except SQLAlchemyError as exc:
        logger.warning(
            "Erro ao obter FKs de %s.%s: %s", schema, tabela, exc
        )
    return mapa


def _obter_tamanho_coluna(col_info: dict[str, Any]) -> str | None:
    """Extrai tamanho/precisão do tipo da coluna."""
    col_type = col_info.get("type")
    if col_type is None:
        return None
    parts = []
    if hasattr(col_type, "length") and col_type.length is not None:
        parts.append(str(col_type.length))
    if hasattr(col_type, "precision") and col_type.precision is not None:
        p = str(col_type.precision)
        if hasattr(col_type, "scale") and col_type.scale is not None:
            p += f",{col_type.scale}"
        parts.append(p)
    return ", ".join(parts) if parts else None



def _obter_acoes_fk(
    engine: Any,
    schema: str,
    tabela: str,
) -> dict[str, tuple[str | None, str | None]]:
    """Obtém ON DELETE e ON UPDATE de cada FK da tabela via information_schema."""
    resultado: dict[str, tuple[str | None, str | None]] = {}
    try:
        with engine.connect() as conn:
            query = text("""
                SELECT
                    kcu.column_name,
                    rc.update_rule,
                    rc.delete_rule
                FROM information_schema.referential_constraints rc
                JOIN information_schema.key_column_usage kcu
                    ON rc.constraint_catalog = kcu.constraint_catalog
                    AND rc.constraint_schema = kcu.constraint_schema
                    AND rc.constraint_name = kcu.constraint_name
                WHERE kcu.table_schema = :schema
                  AND kcu.table_name = :tabela
            """)
            rows = conn.execute(query, {"schema": schema, "tabela": tabela})
            for row in rows:
                resultado[row[0]] = (row[1], row[2])
    except SQLAlchemyError as exc:
        logger.debug(
            "Não foi possível obter ações FK via information_schema para %s.%s: %s",
            schema, tabela, exc,
        )
    return resultado


# ---------------------------------------------------------------------------
# Função principal
# ---------------------------------------------------------------------------

def extrair_metadados(
    database_url: str,
    schemas: list[str],
    padroes_ignore: list[str],
) -> tuple[list[InfoTabela], list[InfoRelacionamento]]:
    """Extrai o dicionário de dados completo do banco informado.

    Para cada ``schema`` informado, lista todas as tabelas e views
    (após aplicar os filtros de ignore) e coleta metadados de tabela,
    colunas e relacionamentos.

    Retorna
    -------
    tuple[list[InfoTabela], list[InfoRelacionamento]]
        Tupla com (tabelas/views, relacionamentos FK).
    """
    logger.info("Conectando ao banco de dados...")
    engine = create_engine(database_url)
    inspector = inspect(engine)

    tabelas: list[InfoTabela] = []
    relacionamentos: list[InfoRelacionamento] = []

    for schema in schemas:
        logger.info("Processando schema: %s", schema)

        # -- Tabelas ---------------------------------------------------------
        try:
            nomes_tabelas = inspector.get_table_names(schema=schema)
        except SQLAlchemyError as exc:
            logger.error(
                "Erro ao listar tabelas do schema %s: %s", schema, exc
            )
            nomes_tabelas = []

        nomes_filtrados = filtrar_tabelas(nomes_tabelas, padroes_ignore)
        logger.info(
            "Schema %s: %d tabelas, %d após filtros.",
            schema, len(nomes_tabelas), len(nomes_filtrados),
        )

        for nome_tabela in sorted(nomes_filtrados):
            comentario_tbl = _obter_comentario_tabela(inspector, schema, nome_tabela)

            try:
                columns_info = inspector.get_columns(
                    nome_tabela, schema=schema
                )
            except SQLAlchemyError as exc:
                logger.error(
                    "Erro ao obter colunas de %s.%s: %s",
                    schema, nome_tabela, exc,
                )
                continue

            pk_cols = _obter_chaves_primarias(inspector, schema, nome_tabela)
            fk_map = _obter_chaves_estrangeiras(inspector, schema, nome_tabela)
            acoes_fk = _obter_acoes_fk(engine, schema, nome_tabela)

            colunas: list[InfoColuna] = []
            for col_info in columns_info:
                nome_coluna = col_info["name"]
                tipo_str = str(col_info.get("type", ""))
                nullable = col_info.get("nullable", True)
                default_raw = col_info.get("default")
                default_str = str(default_raw) if default_raw is not None else None
                comentario_col = _obter_comentario_coluna(columns_info, nome_coluna)
                tamanho = _obter_tamanho_coluna(col_info)

                colunas.append(
                    InfoColuna(
                        schema=schema,
                        tabela=nome_tabela,
                        coluna=nome_coluna,
                        tipo=tipo_str,
                        nullable=nullable,
                        default=default_str,
                        comentario=comentario_col,
                        pk=nome_coluna in pk_cols,
                        fk=fk_map.get(nome_coluna),
                        tamanho=tamanho,
                    )
                )

            tabelas.append(
                InfoTabela(
                    schema=schema,
                    tabela=nome_tabela,
                    tipo="Table",
                    comentario=comentario_tbl,
                    colunas=colunas,
                )
            )

            # Relacionamentos FK
            try:
                fks = inspector.get_foreign_keys(nome_tabela, schema=schema)
                for fk in fks:
                    colunas_locais = fk.get("constrained_columns", [])
                    tabela_ref = fk.get("referred_table", "?")
                    schema_ref = fk.get("referred_schema", schema)
                    colunas_ref = fk.get("referred_columns", ["?"])
                    for idx, col_local in enumerate(colunas_locais):
                        col_ref = (
                            colunas_ref[idx] if idx < len(colunas_ref) else "?"
                        )
                        on_del, on_upd = acoes_fk.get(col_local, (None, None))
                        relacionamentos.append(
                            InfoRelacionamento(
                                schema_origem=schema,
                                tabela_origem=nome_tabela,
                                coluna_origem=col_local,
                                schema_destino=schema_ref,
                                tabela_destino=tabela_ref,
                                coluna_destino=col_ref,
                                on_delete=on_del,
                                on_update=on_upd,
                            )
                        )
            except SQLAlchemyError as exc:
                logger.warning(
                    "Erro ao obter FKs de %s.%s: %s", schema, nome_tabela, exc
                )

    engine.dispose()
    logger.info(
        "Extração concluída. Total: %d tabelas, %d relacionamentos.",
        len(tabelas), len(relacionamentos),
    )
    return tabelas, relacionamentos
