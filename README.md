# Data Dict

Gerador de Dicionario de Dados - aplicacao desktop para extrair metadados de bancos de dados e gerar planilhas Excel (.xlsx) formatadas.

## Funcionalidades

- Conexao com multiplos bancos de dados (PostgreSQL, SQL Server, MySQL, SQLite, Oracle)
- Interface grafica intuitiva com CustomTkinter
- Geracao de dicionario de dados em 4 abas:
  - **Overview** - Resumo geral do banco (nome, data, ambiente, totais)
  - **Tabelas** - Lista de entidades do banco
  - **Colunas** - Detalhamento coluna a coluna (tipo, tamanho, PK, FK, nullable, default)
  - **Relacionamentos** - Chaves estrangeiras com regras ON DELETE/ON UPDATE
- Selecao de schemas para extracao
- Suporte a ambientes (Producao / Homologacao / Desenvolvimento)
- Icones de bancos de dados nativos

## Pre-requisitos

- Python 3.10+
- pip (gerenciador de pacotes)

## Instalacao

```bash
# Clonar o repositorio
git clone <url-do-repositorio>
cd data_dictionary

# Instalar dependencias
pip install -r requirements.txt
```

## Execucao

```bash
# Executar pela interface grafica
python gui.py

# Executar via linha de comando
python main.py --host localhost --port 5432 --user postgres --password senha --database meu_banco --schema public --output dicionario.xlsx
```

## Build do .exe

```bash
# Instalar PyInstaller (se nao estiver instalado)
pip install pyinstaller

# Gerar executavel
pyinstaller --onefile --name DicionarioDados --icon=icon.ico --noconfirm --clean gui.py
```

O executavel sera gerado em `dist/DicionarioDados.exe`.

## Estrutura do Projeto

```
data_dictionary/
├── gui.py              # Interface grafica principal
├── main.py             # Ponto de entrada CLI
├── extractor.py        # Extracao de metadados do banco
├── exporter.py         # Exportacao para Excel
├── config.py           # Configuracoes padrao
├── build.bat           # Script de build
├── icon.ico            # Icone do executavel
└── requirements.txt    # Dependencias
```

## Planilha Gerada

| Aba | Descricao |
|-----|-----------|
| Overview | Nome do banco, data de geracao, ambiente, total de tabelas/colunas/relacionamentos |
| Tabelas | Schema, nome da tabela, comentario |
| Colunas | Schema, tabela, coluna, tipo, tamanho, PK, FK, nullable, default, comentario |
| Relacionamentos | Schema/tabela/coluna origem e destino, ON DELETE, ON UPDATE |

## Licenca

MIT
