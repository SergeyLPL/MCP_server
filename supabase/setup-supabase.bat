@echo off
echo ========================================
echo   Supabase Setup - MCP Server
echo ========================================
echo.

echo [1/3] Копирование конфигурации...
if not exist .env (
    copy .env.example .env
    echo OK: .env создан из .env.example
) else (
    echo OK: .env уже существует
)
echo.

echo [2/3] Запуск Supabase сервисов...
docker compose up -d
if %errorlevel% neq 0 (
    echo ОШИБКА: Не удалось запустить Docker контейнеры
    pause
    exit /b 1
)
echo OK: Supabase запущен
echo.

echo [3/3] Ожидание запуска всех сервисов (30 сек)...
timeout /t 30 /nobreak >nul
echo.

echo ========================================
echo   Supabase запущен!
echo ========================================
echo.
echo API Gateway:     http://localhost:8000
echo REST API:        http://localhost:3001
echo Auth:            http://localhost:9999
echo Storage:         http://localhost:5000
echo Realtime:        http://localhost:4000
echo Studio (Admin):  http://localhost:3002
echo PGMeta:          http://localhost:8080
echo.
echo Анонимный ключ:  eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
echo Service ключ:    eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
echo.
echo Для подключения используйте Supabase JS SDK:
echo   const supabase = createClient('http://localhost:8000', 'your-anon-key')
echo.
pause
