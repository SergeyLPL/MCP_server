# Справочник подключений и конфигураций

> Все адреса, ключи, команды и способы соединения для проектов. 
> Используйте этот файл как шпаргалку при работе с другими проектами.

---

## Ollama (Docker)

### Контейнер
- **Имя контейнера**: `ollama-server` (в MCP_server) / `ollama` (в ollama)
- **Порт**: `11434`
- **API URL**: `http://localhost:11434`
- **Volume**: `ollama_data` → `/root/.ollama`

### Команды Docker
```bash
# Запуск
cd c:\Users\sergey.petrov\Documents\Project\ollama
docker compose up -d

# Или из MCP_server
cd c:\Users\sergey.petrov\Documents\Project\MCP_server
docker compose up -d ollama

# Остановка
docker compose down

# Остановка с удалением данных
docker compose down -v

# Проверка статуса
docker ps | findstr ollama
docker logs ollama-server

# Выполнить команду в контейнере
docker exec ollama-server ollama <команда>
```

### Ollama API Endpoints

| Метод | Endpoint | Описание |
|-------|----------|----------|
| `GET` | `/api/tags` | Список установленных моделей |
| `POST` | `/api/generate` | Генерация текста (prompt → response) |
| `POST` | `/api/chat` | Чат с сообщениями (messages → response) |
| `POST` | `/api/pull` | Загрузка модели |
| `POST` | `/api/show` | Информация о модели |
| `POST` | `/api/embeddings` | Векторное представление текста |
| `DELETE` | `/api/delete` | Удаление модели |

### Примеры запросов к API

```bash
# Проверка работоспособности
curl http://localhost:11434

# Список моделей
curl http://localhost:11434/api/tags

# Генерация текста
curl -X POST http://localhost:11434/api/generate -d "{\"model\":\"llama3.2\",\"prompt\":\"привет\",\"stream\":false}"

# Чат с историей
curl -X POST http://localhost:11434/api/chat -d "{\"model\":\"llama3.2\",\"messages\":[{\"role\":\"user\",\"content\":\"привет\"}],\"stream\":false}"

# Загрузка модели
curl -X POST http://localhost:11434/api/pull -d "{\"name\":\"llama3.2\"}"

# Информация о модели
curl -X POST http://localhost:11434/api/show -d "{\"name\":\"llama3.2\"}"

# Эмбеддинг
curl -X POST http://localhost:11434/api/embeddings -d "{\"model\":\"nomic-embed-text\",\"prompt\":\"текст\"}"
```

### Доступные модели

| Модель | Размер | Описание |
|--------|--------|----------|
| `llama3.2` | ~2GB | Легковесная, быстрая (установлена ✓) |
| `llama3.1` | ~4.7GB | Полная Llama от Meta |
| `mistral` | ~4.1GB | Mistral 7B, хороша для кода |
| `codellama` | ~3.8GB | Специализирована для программирования |
| `phi3` | ~2.3GB | Компактная модель от Microsoft |
| `gemma2` | ~2.6GB | Лёгкая модель от Google |
| `nomic-embed-text` | ~274MB | Для эмбеддингов |

### Установка модели
```bash
docker exec ollama-server ollama pull llama3.2
```

---

## MCP Server (Ollama Connector)

### Путь к проекту
```
c:\Users\sergey.petrov\Documents\Project\MCP_server\
```

### Конфигурация (.env)
```env
OLLAMA_BASE_URL=http://host.docker.internal:11434
DEFAULT_MODEL=llama3.2
REQUEST_TIMEOUT=120
```

> **Важно**: `host.docker.internal` используется когда MCP сервер работает в Docker контейнере и обращается к Ollama на хост-машине. Для локального запуска используйте `http://localhost:11434`.

### Доступные инструменты MCP

| Инструмент | Описание | Параметры |
|------------|----------|-----------|
| `chat` | Запрос к LLM | `prompt`, `model`, `temperature`, `max_tokens` |
| `chat_with_history` | Чат с историей | `messages` (JSON), `model`, `temperature` |
| `list_models` | Список моделей | — |
| `pull_model` | Загрузка модели | `model_name` |
| `get_model_info` | Инфо о модели | `model_name` |
| `embed_text` | Эмбеддинг текста | `text`, `model` |
| `delete_model` | Удаление модели | `model_name` |

### Подключение MCP сервера к клиентам

#### Qwen Code / Claude Code / Cursor
Добавить в конфигурацию MCP клиента:

```json
{
  "mcpServers": {
    "ollama": {
      "command": "python",
      "args": ["c:/Users/sergey.petrov/Documents/Project/MCP_server/server.py"],
      "env": {
        "OLLAMA_BASE_URL": "http://localhost:11434"
      }
    }
  }
}
```

### Запуск MCP сервера
```bash
cd c:\Users\sergey.petrov\Documents\Project\MCP_server
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python server.py
```

### Зависимости (requirements.txt)
```
mcp
httpx
pydantic
```

### Docker Compose сервисы (MCP_server)

| Сервис | Контейнер | Порт | Описание |
|--------|-----------|------|----------|
| `ollama` | `ollama-server` | `11434` | Ollama API |
| `mcp-server` | `ollama-mcp` | — | MCP сервер |
| `open-webui` | `ollama-webui` | `3000` | Веб-интерфейс (опционально) |

### Переменные окружения для Docker Compose

```yaml
# MCP Server
environment:
  - OLLAMA_BASE_URL=http://ollama:11434
  - DEFAULT_MODEL=llama3.2
  - REQUEST_TIMEOUT=120

# Open WebUI
environment:
  - OLLAMA_BASE_URL=http://ollama:11434
```

---

## Использование из других проектов

### Next.js / React
```typescript
export async function askOllama(prompt: string, model = 'llama3.2') {
  const response = await fetch('http://localhost:11434/api/generate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ model, prompt, stream: false })
  });
  const data = await response.json();
  return data.response;
}
```

### Python
```python
import httpx

async def ask_ollama(prompt: str, model: str = "llama3.2"):
    async with httpx.AsyncClient() as client:
        response = await client.post(
            "http://localhost:11434/api/generate",
            json={"model": model, "prompt": prompt, "stream": False}
        )
        return response.json()["response"]
```

### cURL
```bash
curl -X POST http://localhost:11434/api/generate \
  -H "Content-Type: application/json" \
  -d '{"model":"llama3.2","prompt":"привет","stream":false}'
```

---

## Troubleshooting

| Проблема | Решение |
|----------|---------|
| Ollama не отвечает | `docker ps` → проверить контейнер, `docker logs ollama-server` |
| Модель не найдена | `docker exec ollama-server ollama pull llama3.2` |
| Ошибка подключения из Docker | Использовать `http://host.docker.internal:11434` |
| MCP сервер не подключается | Проверить `OLLAMA_BASE_URL` в `.env` |
| Контейнер не запускается | `docker compose down -v` → сбросить volume |

---

## Полезные ссылки

- [Ollama Docs](https://ollama.com/docs)
- [Ollama API Reference](https://github.com/ollama/ollama/blob/main/docs/api.md)
- [MCP Protocol](https://modelcontextprotocol.io/)
- [Ollama Models Library](https://ollama.com/library)

---

*Обновлено: 15 апреля 2026*
