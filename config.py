"""
Módulo de configuração da aplicação.

Centraliza a string de conexão, lista de schemas, expressões regulares
para ignorar tabelas e demais parâmetros utilizados pelo gerador de
dicionário de dados.
"""

from pathlib import Path


# ---------------------------------------------------------------------------
# Conexão com o banco de dados
# ---------------------------------------------------------------------------
# Ajuste os parâetros abaixo de acordo com o seu ambiente.
# Exemplos de strings de conexão:
#   postgresql+psycopg://usuario:senha@host:5432/banco
#   postgresql+psycopg2://usuario:senha@host:5432/banco
#   sqlite:///caminho/banco.db

DATABASE_URL: str = "postgresql+psycopg://usuario:senha@host:5432/banco"

# ---------------------------------------------------------------------------
# Schemas a serem lidos
# ---------------------------------------------------------------------------

SCHEMAS: list[str] = []

# ---------------------------------------------------------------------------
# Expressões regulares para ignorar tabelas (ArcGIS / internas)
# ---------------------------------------------------------------------------
# Qualquer tabela cujo nome combine com alguma das regex abaixo será
# ignorada durante a extração.

IGNORE_TABLE_PATTERNS: list[str] = [
    r"^i\d+$",
    r"^a\d+$",
    r"^d\d+$",
    r"^sde_.*",
    r"^gdb_.*",
]

# ---------------------------------------------------------------------------
# Saída
# ---------------------------------------------------------------------------

# Nome do arquivo Excel gerado
OUTPUT_FILE: str = "Dicionario_Dados.xlsx"

# Diretório de saída (mesmo diretório do script por padrão)
OUTPUT_DIR: Path = Path(__file__).resolve().parent

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

LOG_LEVEL: str = "INFO"
