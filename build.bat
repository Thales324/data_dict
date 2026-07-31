@echo off
REM ============================================================
REM  Script de build - Gerador de Dicionario de Dados (GUI)
REM  Gera um executavel Windows via PyInstaller
REM ============================================================

echo.
echo ========================================
echo  Gerando executavel DicionarioDados...
echo ========================================

pyinstaller --onefile --name DicionarioDados gui.py

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [ERRO] Falha ao gerar o executavel.
    pause
    exit /b 1
)

echo.
echo ========================================
echo  Executavel gerado com sucesso!
echo  Caminho: dist\DicionarioDados.exe
echo ========================================
pause
