"""
Ollama MCP Server - Инструменты для работы с локальной LLM Ollama
"""

import os
import json
import asyncio
from typing import Optional
from contextlib import asynccontextmanager

import httpx
from mcp.server import FastMCP
from mcp.types import Tool, TextContent
from pydantic import Field

# Конфигурация
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "llama3.2")
REQUEST_TIMEOUT = int(os.getenv("REQUEST_TIMEOUT", "120"))
CLOUD_API_KEY = os.getenv("CLOUD_API_KEY", "")
CLOUD_API_BASE_URL = os.getenv("CLOUD_API_BASE_URL", "")
CLOUD_DEFAULT_MODEL = os.getenv("CLOUD_DEFAULT_MODEL", "openai/gpt-4o-mini")

# Инициализация MCP сервера
mcp = FastMCP(
    "ollama-connector",
    version="1.0.0",
    description="MCP Server для работы с Ollama - локальной LLM или cloud-моделями"
)


def cloud_enabled() -> bool:
    return bool(CLOUD_API_KEY and CLOUD_API_BASE_URL)


def is_cloud_model(model_name: str) -> bool:
    return bool(model_name and "/" in model_name and cloud_enabled())


async def api_request(endpoint: str, payload: dict, model_name: Optional[str] = None) -> dict:
    """Выполнить запрос к локальному Ollama или к облачному OpenAI/OpenRouter API."""
    if model_name and is_cloud_model(model_name):
        url = f"{CLOUD_API_BASE_URL}{endpoint}"
        headers = {"Authorization": f"Bearer {CLOUD_API_KEY}"}
    else:
        url = f"{OLLAMA_BASE_URL}{endpoint}"
        headers = {}

    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT, headers=headers) as client:
        response = await client.post(url, json=payload)
        response.raise_for_status()
        return response.json()


@mcp.tool()
async def chat(
    prompt: str = Field(description="Текст запроса к модели"),
    model: str = Field(default=None, description="Название модели (по умолчанию llama3.2)"),
    temperature: float = Field(default=0.7, description="Температура генерации (0.0-1.0)"),
    max_tokens: int = Field(default=512, description="Максимальное количество токенов")
) -> str:
    """
    Отправить запрос к LLM и получить ответ.
    
    Args:
        prompt: Текст запроса
        model: Название модели (llama3.2, mistral, codellama и др.)
        temperature: Температура генерации (0.0 - детерминировано, 1.0 - креативно)
        max_tokens: Максимальное количество токенов в ответе
    
    Returns:
        Ответ модели в виде текста
    """
    model_name = model or DEFAULT_MODEL

    if is_cloud_model(model_name):
        payload = {
            "model": model_name,
            "messages": [{"role": "user", "content": prompt}],
            "temperature": temperature,
            "max_tokens": max_tokens
        }
        try:
            response = await api_request("/chat/completions", payload, model_name=model_name)
            choices = response.get("choices", [])
            if choices:
                return choices[0].get("message", {}).get("content", "Пустой ответ от модели")
            return "Пустой ответ от модели"
        except httpx.ConnectError:
            return f"Ошибка: Не удалось подключиться к cloud API по адресу {CLOUD_API_BASE_URL}."
        except httpx.HTTPStatusError as e:
            return f"Ошибка HTTP: {e.response.status_code} - {e.response.text}"
        except Exception as e:
            return f"Ошибка при запросе: {str(e)}"

    payload = {
        "model": model_name,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": temperature,
            "num_predict": max_tokens
        }
    }
    
    try:
        response = await api_request("/api/generate", payload, model_name=model_name)
        return response.get("response", "Пустой ответ от модели")
    except httpx.ConnectError:
        return f"Ошибка: Не удалось подключиться к Ollama по адресу {OLLAMA_BASE_URL}. Убедитесь что Ollama запущен."
    except httpx.HTTPStatusError as e:
        return f"Ошибка HTTP: {e.response.status_code} - {e.response.text}"
    except Exception as e:
        return f"Ошибка при запросе: {str(e)}"


@mcp.tool()
async def chat_with_history(
    messages: str = Field(description="JSON массив сообщений в формате [{'role': 'user', 'content': '...'}, ...]"),
    model: str = Field(default=None, description="Название модели"),
    temperature: float = Field(default=0.7, description="Температура генерации")
) -> str:
    """
    Чат с поддержкой контекста (истории сообщений).
    
    Args:
        messages: JSON массив сообщений с полями role (system/user/assistant) и content
        model: Название модели
        temperature: Температура генерации
    
    Returns:
        Ответ модели
    """
    model_name = model or DEFAULT_MODEL
    
    try:
        messages_list = json.loads(messages)
    except json.JSONDecodeError:
        return "Ошибка: messages должен быть валидным JSON массивом"
    
    if is_cloud_model(model_name):
        payload = {
            "model": model_name,
            "messages": messages_list,
            "temperature": temperature
        }
        try:
            response = await api_request("/chat/completions", payload, model_name=model_name)
            choices = response.get("choices", [])
            if choices:
                return choices[0].get("message", {}).get("content", "Пустой ответ от модели")
            return "Пустой ответ от модели"
        except httpx.ConnectError:
            return f"Ошибка: Не удалось подключиться к cloud API по адресу {CLOUD_API_BASE_URL}."
        except httpx.HTTPStatusError as e:
            return f"Ошибка HTTP: {e.response.status_code} - {e.response.text}"
        except Exception as e:
            return f"Ошибка при запросе: {str(e)}"

    payload = {
        "model": model_name,
        "messages": messages_list,
        "stream": False,
        "options": {
            "temperature": temperature
        }
    }
    
    try:
        response = await api_request("/api/chat", payload, model_name=model_name)
        message = response.get("message", {})
        return message.get("content", "Пустой ответ от модели")
    except httpx.ConnectError:
        return f"Ошибка: Не удалось подключиться к Ollama по адресу {OLLAMA_BASE_URL}"
    except Exception as e:
        return f"Ошибка при запросе: {str(e)}"


@mcp.tool()
async def list_models() -> str:
    """
    Получить список всех установленных моделей Ollama.
    
    Returns:
        JSON список доступных моделей с размерами
    """
    url = f"{OLLAMA_BASE_URL}/api/tags"
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        try:
            response = await client.get(url)
            response.raise_for_status()
            data = response.json()
            
            models = data.get("models", [])
            if not models:
                return "Нет установленных моделей. Используйте pull_model для загрузки."
            
            result = "Доступные модели:\n"
            for m in models:
                name = m.get("name", "unknown")
                size = m.get("size", 0)
                size_gb = round(size / (1024**3), 2)
                result += f"  • {name} ({size_gb} GB)\n"
            
            return result
        except httpx.ConnectError:
            return f"Ошибка: Не удалось подключиться к Ollama по адресу {OLLAMA_BASE_URL}"
        except Exception as e:
            return f"Ошибка: {str(e)}"


@mcp.tool()
async def pull_model(
    model_name: str = Field(description="Название модели для загрузки (например llama3.5)")
) -> str:
    """
    Загрузить модель из Ollama registry.
    
    Args:
        model_name: Название модели (llama3.2, mistral, codellama, phi3 и др.)
    
    Returns:
        Статус загрузки модели
    """
    if is_cloud_model(model_name):
        return "Инструмент pull_model поддерживает только локальные модели Ollama. Для cloud-моделей используйте соответствующий cloud API."

    payload = {
        "name": model_name,
        "stream": False
    }
    
    try:
        response = await api_request("/api/pull", payload, model_name=model_name)
        status = response.get("status", "unknown")
        return f"Модель {model_name}: {status}"
    except httpx.ConnectError:
        return f"Ошибка: Не удалось подключиться к Ollama по адресу {OLLAMA_BASE_URL}"
    except Exception as e:
        return f"Ошибка при загрузке модели: {str(e)}"


@mcp.tool()
async def get_model_info(
    model_name: str = Field(description="Название модели")
) -> str:
    """
    Получить информацию о конкретной модели.
    
    Args:
        model_name: Название модели
    
    Returns:
        Информация о модели (параметры, шаблон, системный промпт)
    """
    payload = {
        "name": model_name,
        "verbose": True
    }
    
    if is_cloud_model(model_name):
        return "Информация о cloud-моделях недоступна через этот инструмент. Используйте cloud API провайдера напрямую."

    try:
        response = await api_request("/api/show", payload, model_name=model_name)
        
        info = {
            "model": model_name,
            "modelfile": response.get("modelfile", "N/A"),
            "parameters": response.get("parameters", "N/A"),
            "template": response.get("template", "N/A"),
            "system": response.get("system", "N/A")
        }
        
        return json.dumps(info, indent=2, ensure_ascii=False)
    except httpx.ConnectError:
        return f"Ошибка: Не удалось подключиться к Ollama по адресу {OLLAMA_BASE_URL}"
    except Exception as e:
        return f"Ошибка: {str(e)}"


@mcp.tool()
async def embed_text(
    text: str = Field(description="Текст для эмбеддинга"),
    model: str = Field(default=None, description="Название модели для эмбеддинга")
) -> str:
    """
    Получить векторное представление (эмбеддинг) текста.
    
    Args:
        text: Текст для эмбеддинга
        model: Модель для эмбеддинга (по умолчанию nomic-embed-text)
    
    Returns:
        JSON с вектором эмбеддинга
    """
    model_name = model or "nomic-embed-text"
    
    if is_cloud_model(model_name):
        payload = {
            "model": model_name,
            "input": text
        }
        try:
            response = await api_request("/embeddings", payload, model_name=model_name)
            data = response.get("data", [])
            if data:
                embedding = data[0].get("embedding", [])
            else:
                embedding = []
            return json.dumps({
                "model": model_name,
                "dimensions": len(embedding),
                "embedding": embedding
            }, indent=2)
        except httpx.ConnectError:
            return f"Ошибка: Не удалось подключиться к cloud API по адресу {CLOUD_API_BASE_URL}."
        except httpx.HTTPStatusError as e:
            return f"Ошибка HTTP: {e.response.status_code} - {e.response.text}"
        except Exception as e:
            return f"Ошибка при запросе: {str(e)}"

    payload = {
        "model": model_name,
        "prompt": text
    }
    
    try:
        response = await api_request("/api/embeddings", payload, model_name=model_name)
        embedding = response.get("embedding", [])
        return json.dumps({
            "model": model_name,
            "dimensions": len(embedding),
            "embedding": embedding
        }, indent=2)
    except httpx.ConnectError:
        return f"Ошибка: Не удалось подключиться к Ollama по адресу {OLLAMA_BASE_URL}"
    except Exception as e:
        return f"Ошибка: {str(e)}"


@mcp.tool()
async def delete_model(
    model_name: str = Field(description="Название модели для удаления")
) -> str:
    """
    Удалить модель из локального хранилища Ollama.
    
    Args:
        model_name: Название модели для удаления
    
    Returns:
        Статус удаления
    """
    if is_cloud_model(model_name):
        return "Инструмент delete_model поддерживает только локальные модели Ollama."

    url = f"{OLLAMA_BASE_URL}/api/delete"
    payload = {"name": model_name}
    
    async with httpx.AsyncClient(timeout=REQUEST_TIMEOUT) as client:
        try:
            response = await client.delete(url, json=payload)
            response.raise_for_status()
            return f"Модель {model_name} успешно удалена"
        except httpx.ConnectError:
            return f"Ошибка: Не удалось подключиться к Ollama по адресу {OLLAMA_BASE_URL}"
        except Exception as e:
            return f"Ошибка при удалении: {str(e)}"


# Запуск сервера
def main():
    """Запуск MCP сервера"""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
