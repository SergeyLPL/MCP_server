# Supabase Connector — MCP Server

Self-hosted **Supabase** конфигурация для локальной разработки в рамках MCP Server проекта.

## 📦 Что включено

| Сервис | Порт | Описание |
|--------|------|----------|
| **Kong (API Gateway)** | 8000 | Единая точка входа для всех API |
| **REST API (PostgREST)** | 3001 | RESTful API для PostgreSQL |
| **Auth (GoTrue)** | 9999 | Аутентификация и управление пользователями |
| **Storage** | 5000 | Файловое хранилище |
| **Realtime** | 4000 | WebSocket подписки на изменения БД |
| **Studio (Admin UI)** | 3002 | Веб-интерфейс для управления БД |
| **PostgreSQL** | 5432 | Основная база данных |
| **PGMeta** | 8080 | API для метаданных БД |
| **ImgProxy** | 5001 | Проксирование и трансформация изображений |

## 🚀 Быстрый старт

### 1. Копирование конфигурации

```bash
cd supabase
copy .env.example .env
```

### 2. Запуск Supabase

```bash
# Используем скрипт
.\setup-supabase.bat

# Или вручную
docker compose up -d
```

### 3. Проверка работоспособности

```bash
# Проверка REST API
curl http://localhost:3001/

# Проверка Auth
curl http://localhost:9999/health

# Studio (веб-интерфейс)
# Откройте http://localhost:3002
```

## 🔧 Подключение из приложений

### Supabase JS SDK

```javascript
import { createClient } from '@supabase/supabase-js'

const supabaseUrl = 'http://localhost:8000'
const supabaseKey = 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.ewogICJyb2xlIjogImFub24iLAogICJpc3MiOiAic3VwYWJhc2UtZGVtbyIsCiAgImlhdCI6IDE2NDE3NjkyMDAsCiAgImV4cCI6IDE3OTk1MzU2MDAKfQ.DaYlNEoUrrEn2Ig7tqibS-PHK5vgusbcboqX32XVtcQ'

const supabase = createClient(supabaseUrl, supabaseKey)

// Пример запроса
const { data, error } = await supabase
  .from('tasks')
  .select('*')
```

### Python (supabase-py)

```python
from supabase import create_client, Client

url = "http://localhost:8000"
key = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.ewogICJyb2xlIjogImFub24iLAogICJpc3MiOiAic3VwYWJhc2UtZGVtbyIsCiAgImlhdCI6IDE2NDE3NjkyMDAsCiAgImV4cCI6IDE3OTk1MzU2MDAKfQ.DaYlNEoUrrEn2Ig7tqibS-PHK5vgusbcboqX32XVtcQ"

supabase: Client = create_client(url, key)

# Пример запроса
response = supabase.table('tasks').select('*').execute()
print(response.data)
```

### Прямое подключение к PostgreSQL

```
Host: localhost
Port: 5432
Database: postgres
User: postgres
Password: postgres (или значение из POSTGRES_PASSWORD в .env)
```

## 📊 Использование Supabase Studio

Откройте **http://localhost:3002** и подключитесь с параметрами:

- **Database Host:** db
- **Database Port:** 5432
- **Database Name:** postgres
- **Database User:** postgres
- **Database Password:** (значение из .env)

## 🔑 API Ключи

### Анонимный ключ (ANON_KEY)
Используется для клиентских запросов (браузер, мобильные приложения).
Имеет ограниченные права (только чтение, только определённые таблицы).

### Service Role ключ (SERVICE_KEY)
Используется для серверных операций (администрирование, скрипты).
Имеет полные права к БД и Auth.

> ⚠️ **ВАЖНО:** В production сгенерируйте собственные ключи!

## 🛠 Основные операции

### Создание таблицы через REST API

```bash
curl -X POST http://localhost:8000/rest/v1/rpc/create_tasks_table \
  -H "Content-Type: application/json" \
  -H "apikey: YOUR_ANON_KEY" \
  -d '{}'
```

### Добавление записи

```bash
curl -X POST http://localhost:8000/rest/v1/tasks \
  -H "Content-Type: application/json" \
  -H "apikey: YOUR_ANON_KEY" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -d '{"title": "Моя задача", "status": "pending"}'
```

### Получение записей

```bash
curl http://localhost:8000/rest/v1/tasks \
  -H "apikey: YOUR_ANON_KEY"
```

### Аутентификация (регистрация)

```bash
curl -X POST http://localhost:8000/auth/v1/signup \
  -H "Content-Type: application/json" \
  -H "apikey: YOUR_ANON_KEY" \
  -d '{"email": "user@example.com", "password": "secure_password"}'
```

### Аутентификация (вход)

```bash
curl -X POST http://localhost:8000/auth/v1/token \
  -H "Content-Type: application/json" \
  -H "apikey: YOUR_ANON_KEY" \
  -d '{"email": "user@example.com", "password": "secure_password"}'
```

## 📁 Структура

```
supabase/
├── docker-compose.yml       # Конфигурация всех сервисов
├── .env.example            # Переменные окружения
├── config/
│   ├── kong.yml           # Конфигурация API Gateway
│   └── vector.yml         # Конфигурация логирования
├── volumes/                # Данные (создаётся автоматически)
│   ├── db/                # PostgreSQL данные
│   └── storage/           # Storage файлы
├── setup-supabase.bat     # Скрипт запуска
├── stop-supabase.bat      # Скрипт остановки
└── README.md              # Документация
```

## 🔄 Интеграция с Ollama MCP

Supabase можно использовать вместе с Ollama для:

1. **Хранение результатов** — сохранение ответов LLM в БД
2. **Векторный поиск** — использование pgvector для embedding поиска
3. **Аутентификация** — управление пользователями для AI-приложений
4. **Realtime** — стриминг ответов от LLM клиентам

### Пример: Сохранение чата в Supabase

```python
from supabase import create_client
import httpx

supabase = create_client("http://localhost:8000", "YOUR_ANON_KEY")

# Запрос к Ollama
response = httpx.post("http://localhost:11434/api/generate", json={
    "model": "llama3.2",
    "prompt": "Что такое Supabase?",
    "stream": False
})

answer = response.json()["response"]

# Сохранение в БД
supabase.table("chat_history").insert({
    "user_id": "user_123",
    "question": "Что такое Supabase?",
    "answer": answer,
    "model": "llama3.2"
}).execute()
```

## 🛑 Остановка

```bash
# Остановка сервисов
.\stop-supabase.bat

# Остановка с удалением данных
docker compose down -v
```

## ⚠️ Troubleshooting

**Контейнер не запускается:**
```bash
docker compose logs
docker compose logs db
docker compose logs auth
```

**Port уже занят:**
Измените порты в `docker-compose.yml` или остановите конфликтующий сервис.

**Auth не работает:**
Проверьте `JWT_SECRET` в `.env` — должен быть минимум 32 символа.

## 📚 Полезные ссылки

- [Supabase Docs](https://supabase.com/docs)
- [Self-Hosting Guide](https://supabase.com/docs/guides/self-hosting/docker)
- [Supabase JS Client](https://supabase.com/docs/reference/javascript/introduction)
- [PostgREST Docs](https://postgrest.org/)
- [GoTrue (Auth) Docs](https://supabase.com/docs/guides/auth)
