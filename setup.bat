@echo off
echo ========================================
echo   Ollama MCP Server - Setup Script
echo ========================================
echo.

echo [1/4] Запуск Ollama в Docker...
docker compose up -d ollama
if %errorlevel% neq 0 (
    echo ОШИБКА: Не удалось запустить Docker контейнер
    pause
    exit /b 1
)
echo OK: Ollama запущен
echo.

echo [2/4] Ожидание запуска Ollama API (10 сек)...
timeout /t 10 /nobreak >nul
echo OK
echo.

echo [3/4] Загрузка модели llama3.2 (может занять время)...
docker exec ollama-server ollama pull llama3.2
echo.

echo [4/4] Проверка установленных моделей...
docker exec ollama-server ollama list
echo.

echo ========================================
echo   Установка завершена!
echo ========================================
echo.
echo Ollama API: http://localhost:11434
echo Open WebUI: http://localhost:3000 (опционально)
echo.
echo Для запуска MCP сервера выполните:
echo   python -m venv venv
echo   venv\Scripts\activate
echo   pip install -r requirements.txt
echo   python server.py
echo.
pause
