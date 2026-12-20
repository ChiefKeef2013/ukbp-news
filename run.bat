@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Создание виртуального окружения...
    python -m venv .venv
    if errorlevel 1 goto :error
    .\.venv\Scripts\python.exe -m pip install -r requirements.txt
    if errorlevel 1 goto :error
)

set "NEED_SEED=0"
if not exist "db.sqlite3" set "NEED_SEED=1"

echo Применение миграций...
.\.venv\Scripts\python.exe manage.py migrate --noinput
if errorlevel 1 goto :error

if "%NEED_SEED%"=="1" (
    echo Добавление демонстрационных новостей...
    .\.venv\Scripts\python.exe manage.py seed_news
    if errorlevel 1 goto :error
)

start "" http://127.0.0.1:8000/
echo Сайт запущен: http://127.0.0.1:8000/
echo Для остановки нажмите Ctrl+C в этом окне.
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
goto :eof

:error
echo.
echo Не удалось запустить проект. Проверьте установку Python.
pause
exit /b 1
