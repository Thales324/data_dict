"""
Módulo de exportação do dicionário de dados para planilha Excel.

Utiliza ``openpyxl`` para gerar um arquivo ``.xlsx`` com 4 abas:
  1. Overview  - Resumo geral do banco
  2. Tabelas - Lista de entidades
  3. Colunas   - Detalhamento de cada coluna
  4. Relacionamentos - Chaves estrangeiras
"""

from __future__ import annotations

import logging
import re
from datetime import date
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from extractor import InfoRelacionamento, InfoTabela

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Estilos
# ---------------------------------------------------------------------------

_FONT_CABECALHO = Font(bold=True, color="FFFFFF", size=11)
_FILL_CABECALHO = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
_ALINHAMENTO_CABECALHO = Alignment(horizontal="center", vertical="center", wrap_text=True)
_ALINHAMENTO_DADOS = Alignment(vertical="top", wrap_text=False)
_BORDA_FINA = Border(
    left=Side(style="thin", color="D9D9D9"),
    right=Side(style="thin", color="D9D9D9"),
    top=Side(style="thin", color="D9D9D9"),
    bottom=Side(style="thin", color="D9D9D9"),
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _ajustar_largura_colunas(planilha: Worksheet) -> None:
    """Ajusta automaticamente a largura de cada coluna com base no conteúdo."""
    for col_idx, coluna_cells in enumerate(planilha.columns, start=1):
        max_len = 0
        for cell in coluna_cells:
            valor = str(cell.value) if cell.value is not None else ""
            max_len = max(max_len, len(valor))
        largura = min(max_len + 3, 60)
        planilha.column_dimensions[get_column_letter(col_idx)].width = largura


def _aplicar_estilo_cabecalho(planilha: Worksheet) -> None:
    """Aplica estilo visual ao cabeçalho da planilha (linha 1)."""
    for cell in planilha[1]:
        cell.font = _FONT_CABECALHO
        cell.fill = _FILL_CABECALHO
        cell.alignment = _ALINHAMENTO_CABECALHO
        cell.border = _BORDA_FINA


def _aplicar_estilo_dados(planilha: Worksheet) -> None:
    """Aplica estilo sutil nas linhas de dados (alternância de cor)."""
    fill_par = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")
    for row_idx, row in enumerate(planilha.iter_rows(min_row=2), start=2):
        for cell in row:
            cell.alignment = _ALINHAMENTO_DADOS
            cell.border = _BORDA_FINA
            if row_idx % 2 == 0:
                cell.fill = fill_par


def _configurar_planilha(planilha: Worksheet) -> None:
    """Aplica autofiltro, congela a primeira linha e ajusta larguras."""
    planilha.auto_filter.ref = planilha.dimensions
    planilha.freeze_panes = "A2"
    _ajustar_largura_colunas(planilha)


def _sanitizar_nome_aba(nome: str) -> str:
    """Remove caracteres inválidos para nomes de aba Excel."""
    return re.sub(r"[\\/?*\[\]:]", "_", nome)[:31]


def _escrever_aba(
    ws: Worksheet,
    cabecalhos: list[str],
    linhas: list[list[str]],
) -> None:
    """Escreve cabeçalho + dados e aplica formatação padrão."""
    ws.append(cabecalhos)
    for linha in linhas:
        ws.append(linha)
    _aplicar_estilo_cabecalho(ws)
    _aplicar_estilo_dados(ws)
    _configurar_planilha(ws)


# ---------------------------------------------------------------------------
# Exportação
# ---------------------------------------------------------------------------

def exportar_para_excel(
    tabelas: list[InfoTabela],
    relacionamentos: list[InfoRelacionamento],
    caminho_saida: Path,
    *,
    nome_banco: str = "",
    ambiente: str = "",
) -> None:
    """Exporta o dicionário de dados para um arquivo Excel formatado.

    Gera 4 abas:
      1. Overview - Resumo do banco
      2. Tabelas - Lista de entidades
      3. Colunas - Detalhamento coluna a coluna
      4. Relacionamentos - Chaves estrangeiras

    Parâmetros
    ----------
    tabelas:
        Lista de ``InfoTabela`` extraídas do banco de dados.
    relacionamentos:
        Lista de ``InfoRelacionamento`` extraídas do banco de dados.
    caminho_saida:
        Caminho completo do arquivo ``.xlsx`` de saída.
    nome_banco:
        Nome do banco de dados para exibir no Overview.
    ambiente:
        Ambiente (Produção / Homologação / Desenvolvimento).
    """
    total_tables = len(tabelas)
    total_colunas = sum(len(t.colunas) for t in tabelas)

    logger.info(
        "Resumo: %d tabelas, %d colunas, %d relacionamentos.",
        total_tables, total_colunas, len(relacionamentos),
    )

    logger.info("Gerando arquivo Excel: %s", caminho_saida)
    wb = Workbook()

    # ==================================================================
    # Aba 1 - Overview
    # ==================================================================
    ws_overview = wb.active
    ws_overview.title = "Overview"

    cabecalho_ov = ["Campo", "Valor"]
    dados_ov = [
        ["Nome do Banco de Dados", nome_banco],
        ["Data de Geração", date.today().strftime("%d/%m/%Y")],
        ["Ambiente", ambiente],
        ["Total de Tabelas", str(total_tables)],
        ["Total de Colunas", str(total_colunas)],
        ["Total de Relacionamentos (FK)", str(len(relacionamentos))],
    ]
    _escrever_aba(ws_overview, cabecalho_ov, dados_ov)

    # ==================================================================
    # Aba 2 - Tabelas
    # ==================================================================
    ws_entidades = wb.create_sheet(title="Tabelas")

    cabecalho_ev = ["Schema", "Nome", "Descrição / Comentário"]
    dados_ev = []
    for t in sorted(tabelas, key=lambda x: (x.schema, x.tabela)):
        dados_ev.append([
            t.schema,
            t.tabela,
            t.comentario or "",
        ])
    _escrever_aba(ws_entidades, cabecalho_ev, dados_ev)

    # ==================================================================
    # Aba 3 - Colunas
    # ==================================================================
    ws_colunas = wb.create_sheet(title="Colunas")

    cabecalho_col = [
        "Schema",
        "Tabela",
        "Coluna",
        "Tipo",
        "Tamanho / Precisão",
        "PK",
        "FK",
        "Nullable",
        "Default",
        "Comentário",
    ]
    dados_col = []
    for t in sorted(tabelas, key=lambda x: (x.schema, x.tabela)):
        for col in t.colunas:
            dados_col.append([
                col.schema,
                col.tabela,
                col.coluna,
                col.tipo,
                col.tamanho or "",
                "SIM" if col.pk else "NÃO",
                col.fk or "",
                "SIM" if col.nullable else "NÃO",
                col.default or "",
                col.comentario or "",
            ])
    _escrever_aba(ws_colunas, cabecalho_col, dados_col)

    # ==================================================================
    # Aba 4 - Relacionamentos
    # ==================================================================
    ws_rel = wb.create_sheet(title="Relacionamentos")

    cabecalho_rel = [
        "Schema Origem",
        "Tabela Origem",
        "Coluna Origem",
        "Schema Destino",
        "Tabela Destino",
        "Coluna Destino",
        "ON DELETE",
        "ON UPDATE",
    ]
    dados_rel = []
    for r in sorted(
        relacionamentos,
        key=lambda x: (x.schema_origem, x.tabela_origem, x.coluna_origem),
    ):
        dados_rel.append([
            r.schema_origem,
            r.tabela_origem,
            r.coluna_origem,
            r.schema_destino,
            r.tabela_destino,
            r.coluna_destino,
            r.on_delete or "",
            r.on_update or "",
        ])
    _escrever_aba(ws_rel, cabecalho_rel, dados_rel)

    # -- Salvar -------------------------------------------------------------
    caminho_saida.parent.mkdir(parents=True, exist_ok=True)
    wb.save(str(caminho_saida))
    logger.info("Arquivo salvo com sucesso: %s", caminho_saida)
