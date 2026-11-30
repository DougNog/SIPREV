@echo off
setlocal EnableExtensions
title SIPREV

rem ============================================================
rem  SIPREV - instalacao e inicializacao automatica
rem  1. Encontra o Python 3.10+ ou INSTALA o Python 3.12 (winget ou python.org)
rem  2. Cria o .venv se nao existir (ou recria se estiver quebrado)
rem  3. Instala/atualiza as bibliotecas quando requirements.txt muda
rem  4. Confere se as bibliotecas carregam (instala o Visual C++ se faltar)
rem  5. Roda o pipeline (main.py) se o banco ou o modelo nao existirem
rem  6. Abre o dashboard Streamlit em http://localhost:8501
rem
rem  Uso:  iniciar.bat            (normal)
rem        iniciar.bat retrain    (forca novo treino antes de abrir)
rem        iniciar.bat pipeline   (roda o pipeline completo antes de abrir)
rem ============================================================

set "PY_VERSAO=3.12.10"
set "PY_URL=https://www.python.org/ftp/python/%PY_VERSAO%/python-%PY_VERSAO%-amd64.exe"
set "VC_URL=https://aka.ms/vs/17/release/vc_redist.x64.exe"

cd /d "%~dp0maintenance-ai" || (
    echo [ERRO] Pasta maintenance-ai nao encontrada ao lado deste arquivo.
    goto :fim_erro
)

rem Limpa sobras de ambientes virtuais de outras janelas
set "VIRTUAL_ENV="
set "PYTHONHOME="
set "PYTHONPATH="

if exist "pyvenv.cfg" (
    echo [AVISO] Existe um pyvenv.cfg solto na pasta do projeto ^(resto de um
    echo         "python -m venv ." antigo^). Se aparecer o erro
    echo         "No module named 'encodings'", apague pyvenv.cfg, Lib e Scripts
    echo         da pasta maintenance-ai.
    echo.
)

set "VENV_PY=.venv\Scripts\python.exe"

rem ---------- 1/2. Python e ambiente virtual ----------
if exist "%VENV_PY%" (
    "%VENV_PY%" -c "import sys" >nul 2>&1 || (
        echo [AVISO] O .venv existente esta quebrado ^(copiado ou movido?^). Recriando...
        rmdir /s /q ".venv"
    )
)

if exist "%VENV_PY%" (
    echo [1/5] Ambiente virtual encontrado.
    goto :bibliotecas
)
call :achar_python
if not defined PY_CMD call :instalar_python
if not defined PY_CMD goto :fim_erro
echo [1/5] Criando ambiente virtual com: %PY_CMD%
%PY_CMD% -m venv .venv
if not exist "%VENV_PY%" (
    echo [ERRO] Falha ao criar o ambiente virtual.
    goto :fim_erro
)

:bibliotecas

rem ---------- 3. Bibliotecas ----------
set "MARCA=.venv\requirements.instalado"
set "INSTALAR=1"
if exist "%MARCA%" (
    fc /b "requirements.txt" "%MARCA%" >nul 2>&1 && set "INSTALAR=0"
)

if "%INSTALAR%"=="1" (
    echo [2/5] Instalando bibliotecas ^(pode demorar alguns minutos^)...
    "%VENV_PY%" -m pip install --upgrade pip
    "%VENV_PY%" -m pip install -r requirements.txt || (
        echo [ERRO] Falha ao instalar as bibliotecas. Verifique a conexao com a internet.
        goto :fim_erro
    )
    copy /y "requirements.txt" "%MARCA%" >nul
) else (
    echo [2/5] Bibliotecas ja instaladas.
)

rem ---------- 4. Conferencia ----------
echo [3/5] Conferindo as bibliotecas...
call :testar_libs
if errorlevel 1 (
    echo [AVISO] Alguma biblioteca nao carregou. Instalando o Microsoft Visual C++ Redistributable...
    call :instalar_vcredist
    call :testar_libs
    if errorlevel 1 (
        echo [AVISO] Ainda ha falha. Reinstalando as bibliotecas...
        "%VENV_PY%" -m pip install --force-reinstall -r requirements.txt
        call :testar_libs || (
            echo [ERRO] As bibliotecas continuam sem carregar. Veja a mensagem acima.
            del /q "%MARCA%" >nul 2>&1
            goto :fim_erro
        )
    )
)

rem ---------- 5. Pipeline ----------
set "PIPE_ARGS="
set "RODAR_PIPE=0"
if /i "%~1"=="retrain"  ( set "RODAR_PIPE=1" & set "PIPE_ARGS=--retrain" )
if /i "%~1"=="pipeline" set "RODAR_PIPE=1"
if not exist "data\maintenance_ai.db" set "RODAR_PIPE=1"
if not exist "models\*.pkl" set "RODAR_PIPE=1"

if "%RODAR_PIPE%"=="1" (
    echo [4/5] Rodando o pipeline ^(dados, modelo, previsoes, banco^)...
    "%VENV_PY%" main.py %PIPE_ARGS% || (
        echo [ERRO] O pipeline falhou. Veja as mensagens acima e a pasta logs.
        goto :fim_erro
    )
) else (
    echo [4/5] Banco e modelo ja existem - pipeline nao sera executado.
)

rem ---------- Chave da IA do Assistente (opcional) ----------
if not exist ".streamlit\secrets.toml" (
    > ".streamlit\secrets.toml" (
        echo # Chave da Groq para o modo IA do Assistente.
        echo # Normalmente nao precisa mexer aqui: o iniciar.bat pede a chave e salva no Windows.
        echo # Para usar este arquivo, tire o # da linha abaixo e cole a chave.
        echo # Deixar a linha ativa com aspas vazias DESLIGA a IA.
        echo # GROQ_API_KEY = "cole_sua_chave_aqui"
    )
)
rem A chave fica salva no Windows (variavel de usuario), entao vale para
rem qualquer clone do projeto neste computador e so e pedida uma vez.
if not defined GROQ_API_KEY (
    for /f "tokens=2,*" %%A in ('reg query HKCU\Environment /v GROQ_API_KEY 2^>nul ^| find "GROQ_API_KEY"') do set "GROQ_API_KEY=%%B"
)
rem Confere se a chave existe E se a Groq aceita (0 = ok, 1 = falta, 2 = recusada)
"%VENV_PY%" src\assistant\checar_chave.py
if not errorlevel 1 goto :chave_ok

echo.
if errorlevel 2 (
    echo [IA] A Groq recusou a chave salva ^(apagada, expirada ou de outra conta^).
) else (
    echo [IA] O Assistente pode usar IA ^(Groq^), mas falta a chave neste computador.
)
echo      Crie a chave em https://console.groq.com/keys
echo      Ela sera salva no Windows e nao sera pedida de novo neste computador.
set "NOVA_CHAVE="
rem Leitura mascarada (mostra * no lugar da chave)
for /f "usebackq delims=" %%K in (`powershell -NoProfile -Command "$s = Read-Host '     Cole a chave e aperte Enter (ou so Enter para pular)' -AsSecureString; [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))"`) do set "NOVA_CHAVE=%%K"
if not defined NOVA_CHAVE (
    echo      Sem chave: o Assistente vai funcionar no modo local.
    echo.
    goto :chave_ok
)
setx GROQ_API_KEY "%NOVA_CHAVE%" >nul
set "GROQ_API_KEY=%NOVA_CHAVE%"
set "NOVA_CHAVE="
echo      Chave salva. A IA do Assistente esta ligada.
echo.

:chave_ok

rem ---------- 6. Dashboard ----------
echo [5/5] Abrindo o dashboard em http://localhost:8501
echo        Para parar, pressione Ctrl+C nesta janela.
echo.
rem Liga as cores (sequencias ANSI) na janela do cmd antes de iniciar o
rem Streamlit; sem isso aparecem codigos como "<-[0m" no lugar das cores.
"%VENV_PY%" -c "import ctypes, runpy, sys; k = ctypes.windll.kernel32; h = k.GetStdHandle(-11); m = ctypes.c_uint32(); k.GetConsoleMode(h, ctypes.byref(m)) and k.SetConsoleMode(h, m.value | 4); sys.argv = ['streamlit', 'run', r'src\dashboard\app.py', '--browser.gatherUsageStats', 'false']; runpy.run_module('streamlit', run_name='__main__')"
goto :eof


rem ============================================================
:achar_python
rem Procura um Python 3.10+ real (ignora o atalho da Microsoft Store)
set "PY_CMD="
set "TESTE=import sys; sys.exit(0 if sys.version_info >= (3,10) else 1)"
for %%V in (3.12 3.13 3.11 3.10) do (
    if not defined PY_CMD (
        py -%%V -c "%TESTE%" >nul 2>&1 && set "PY_CMD=py -%%V"
    )
)
for %%P in (
    "%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
    "%LOCALAPPDATA%\Programs\Python\Python313\python.exe"
    "%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
    "%ProgramFiles%\Python312\python.exe"
    "%ProgramFiles%\Python313\python.exe"
    "%ProgramFiles%\Python311\python.exe"
) do (
    if not defined PY_CMD if exist %%P (
        %%P -c "%TESTE%" >nul 2>&1 && set "PY_CMD="%%~P""
    )
)
if not defined PY_CMD (
    python -c "%TESTE%" >nul 2>&1 && set "PY_CMD=python"
)
exit /b 0


:instalar_python
echo [INFO] Python 3.10+ nao encontrado. Instalando o Python %PY_VERSAO%...
where winget >nul 2>&1 && (
    echo        Usando o winget...
    winget install --id Python.Python.3.12 -e --source winget --scope user --silent --accept-package-agreements --accept-source-agreements
    call :achar_python
)
if defined PY_CMD goto :python_ok

echo        Baixando o instalador oficial de python.org...
set "PY_INST=%TEMP%\python-%PY_VERSAO%-amd64.exe"
powershell -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol='Tls12'; $ProgressPreference='SilentlyContinue'; Invoke-WebRequest -Uri '%PY_URL%' -OutFile '%PY_INST%'" || (
    echo [ERRO] Nao foi possivel baixar o Python. Verifique a conexao com a internet
    echo        ou instale manualmente: https://www.python.org/downloads/
    exit /b 1
)
"%PY_INST%" /quiet InstallAllUsers=0 PrependPath=1 Include_launcher=1 Include_test=0
del /q "%PY_INST%" >nul 2>&1
call :achar_python
if defined PY_CMD goto :python_ok

echo [ERRO] A instalacao do Python falhou.
echo        Instale manualmente: https://www.python.org/downloads/
echo        e marque "Add python.exe to PATH" durante a instalacao.
exit /b 1

:python_ok
echo [INFO] Python pronto: %PY_CMD%
exit /b 0


:testar_libs
"%VENV_PY%" -c "import pandas, numpy, openpyxl, matplotlib, sklearn, xgboost, joblib, sqlalchemy, streamlit, plotly, groq, pytest"
exit /b %errorlevel%


:instalar_vcredist
where winget >nul 2>&1 && (
    winget install --id Microsoft.VCRedist.2015+.x64 -e --source winget --silent --accept-package-agreements --accept-source-agreements && exit /b 0
)
set "VC_INST=%TEMP%\vc_redist.x64.exe"
powershell -NoProfile -ExecutionPolicy Bypass -Command "[Net.ServicePointManager]::SecurityProtocol='Tls12'; $ProgressPreference='SilentlyContinue'; Invoke-WebRequest -Uri '%VC_URL%' -OutFile '%VC_INST%'" || exit /b 1
"%VC_INST%" /install /quiet /norestart
del /q "%VC_INST%" >nul 2>&1
exit /b 0


:fim_erro
echo.
pause
exit /b 1
