"""
Gerador Automático de Dicionário de Dados
==========================================

Ponto de entrada da aplicação.  Conecta-se ao banco de dados configurado,
extrai os metadados de schemas, tabelas e colunas e gera um arquivo Excel
formatado com o dicionário de dados completo.

Uso
---
::

    python main.py

Ou compile com PyInstaller para gerar um executável Windows::

    pyinstaller --onefile --name DicionarioDados main.py
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path

# Garante que o diretório do script esteja no path para imports locais.
_DIR_SCRIPT = Path(__file__).resolve().parent
if str(_DIR_SCRIPT) not in sys.path:
    sys.path.insert(0, str(_DIR_SCRIPT))

import config
from extractor import extrair_metadados
from exporter import exportar_para_excel


# ---------------------------------------------------------------------------
# Configuração do logging
# ---------------------------------------------------------------------------

def _configurar_logging() -> None:
    """Configura o sistema de logging da aplicação."""
    logging.basicConfig(
        level=getattr(logging, config.LOG_LEVEL.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[logging.StreamHandler(sys.stdout)],
    )


# ---------------------------------------------------------------------------
# Validação
# ---------------------------------------------------------------------------

def _validar_configuracao() -> None:
    """Realiza validações básicas antes de iniciar a extração."""
    if not config.DATABASE_URL or config.DATABASE_URL.strip() == "":
        raise ValueError(
            "A string de conexão DATABASE_URL não está configurada em config.py."
        )
    if not config.SCHEMAS:
        raise ValueError(
            "A lista SCHEMAS não pode estar vazia em config.py."
        )


# ---------------------------------------------------------------------------
# Execução principal
# ---------------------------------------------------------------------------

def executar() -> None:
    """Fluxo principal: configura, extrai e exporta o dicionário de dados."""
    _configurar_logging()
    logger = logging.getLogger(__name__)

    logger.info("=" * 60)
    logger.info("Gerador Automático de Dicionário de Dados")
    logger.info("=" * 60)

    try:
        _validar_configuracao()
    except ValueError as exc:
        logger.error("Erro de configuração: %s", exc)
        sys.exit(1)

    logger.info("Schemas: %s", config.SCHEMAS)
    logger.info("Padrões de ignore: %d regex(s)", len(config.IGNORE_TABLE_PATTERNS))

    # Extração
    try:
        tabelas, relacionamentos = extrair_metadados(
            database_url=config.DATABASE_URL,
            schemas=config.SCHEMAS,
            padroes_ignore=config.IGNORE_TABLE_PATTERNS,
        )
    except Exception as exc:
        logger.error("Falha na extração de metadados: %s", exc, exc_info=True)
        sys.exit(1)

    if not tabelas:
        logger.warning(
            "Nenhuma tabela encontrada. Verifique os schemas e os filtros de ignore."
        )
        sys.exit(0)

    # Exportação
    caminho_saida = config.OUTPUT_DIR / config.OUTPUT_FILE
    try:
        exportar_para_excel(
            tabelas=tabelas,
            relacionamentos=relacionamentos,
            caminho_saida=caminho_saida,
            nome_banco=config.DATABASE_URL.split("/")[-1].split("?")[0],
            ambiente="Produção",
        )
    except Exception as exc:
        logger.error("Falha ao exportar para Excel: %s", exc, exc_info=True)
        sys.exit(1)

    logger.info("Processo finalizado com sucesso!")


if __name__ == "__main__":
    executar()
