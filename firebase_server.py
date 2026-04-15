"""
Firebase MCP Server — полный доступ к сервисам Firebase
Firestore, Realtime Database, Authentication, Storage
"""

import os
import json
import tempfile
from typing import Optional
from datetime import datetime, timezone

import firebase_admin
from firebase_admin import credentials, firestore, db, auth, storage
from mcp.server import FastMCP
from pydantic import Field

# Конфигурация
FIREBASE_SERVICE_ACCOUNT = os.getenv(
    "FIREBASE_SERVICE_ACCOUNT",
    os.path.join(os.path.dirname(__file__), "firebase-service-account.json")
)
FIREBASE_STORAGE_BUCKET = os.getenv("FIREBASE_STORAGE_BUCKET", "")
FIREBASE_DATABASE_URL = os.getenv("FIREBASE_DATABASE_URL", "")

# Инициализация Firebase App
def init_firebase():
    """Инициализация Firebase Admin SDK"""
    if not os.path.exists(FIREBASE_SERVICE_ACCOUNT):
        raise FileNotFoundError(
            f"Service account key not found: {FIREBASE_SERVICE_ACCOUNT}\n"
            f"Положите файл firebase-service-account.json в папку MCP_server"
        )

    cred = credentials.Certificate(FIREBASE_SERVICE_ACCOUNT)

    firebase_options = {}
    if FIREBASE_STORAGE_BUCKET:
        firebase_options["storageBucket"] = FIREBASE_STORAGE_BUCKET
    if FIREBASE_DATABASE_URL:
        firebase_options["databaseURL"] = FIREBASE_DATABASE_URL

    if firebase_admin._DEFAULT_APP_NAME not in firebase_admin._apps:
        firebase_admin.initialize_app(cred, firebase_options)

    return firebase_admin.get_app()


app = init_firebase()
mcp = FastMCP(
    "firebase-connector",
    version="1.0.0",
    description="MCP Server для работы с Firebase — Firestore, Realtime DB, Auth, Storage"
)


# ==================== FIRESTORE ====================

@mcp.tool()
async def firestore_create_document(
    collection: str = Field(description="Название коллекции"),
    document: str = Field(description="JSON объекта документа для создания")
) -> str:
    """
    Создать новый документ в Firestore.

    Args:
        collection: Название коллекции (например "users")
        document: JSON объекта документа, например {"name": "John", "age": 30}

    Returns:
        ID созданного документа
    """
    try:
        data = json.loads(document)
        fs = firestore.client()
        doc_ref = fs.collection(collection).document()
        doc_ref.set(data)
        return f"Документ создан в коллекции '{collection}'\nID: {doc_ref.id}"
    except json.JSONDecodeError:
        return "Ошибка: document должен быть валидным JSON"
    except Exception as e:
        return f"Ошибка: {str(e)}"


@mcp.tool()
async def firestore_get_document(
    collection: str = Field(description="Название коллекции"),
    document_id: str = Field(description="ID документа")
) -> str:
    """
    Получить документ из Firestore по ID.

    Args:
        collection: Название коллекции
        document_id: ID документа

    Returns:
        JSON документа
    """
    try:
        fs = firestore.client()
        doc_ref = fs.collection(collection).document(document_id)
        doc = doc_ref.get()
        if doc.exists:
            result = {"id": doc.id, **doc.to_dict()}
            return json.dumps(result, indent=2, ensure_ascii=False, default=str)
        return f"Документ '{document_id}' не найден в коллекции '{collection}'"
    except Exception as e:
        return f"Ошибка: {str(e)}"


@mcp.tool()
async def firestore_update_document(
    collection: str = Field(description="Название коллекции"),
    document_id: str = Field(description="ID документа"),
    data: str = Field(description="JSON с полями для обновления")
) -> str:
    """
    Обновить существующий документ в Firestore.

    Args:
        collection: Название коллекции
        document_id: ID документа
        data: JSON с полями для обновления, например {"age": 31}

    Returns:
        Статус обновления
    """
    try:
        update_data = json.loads(data)
        fs = firestore.client()
        doc_ref = fs.collection(collection).document(document_id)
        doc_ref.update(update_data)
        return f"Документ '{document_id}' обновлён в коллекции '{collection}'"
    except json.JSONDecodeError:
        return "Ошибка: data должен быть валидным JSON"
    except Exception as e:
        return f"Ошибка: {str(e)}"


@mcp.tool()
async def firestore_delete_document(
    collection: str = Field(description="Название коллекции"),
    document_id: str = Field(description="ID документа для удаления")
) -> str:
    """
    Удалить документ из Firestore.

    Args:
        collection: Название коллекции
        document_id: ID документа для удаления

    Returns:
        Статус удаления
    """
    try:
        fs = firestore.client()
        doc_ref = fs.collection(collection).document(document_id)
        doc_ref.delete()
        return f"Документ '{document_id}' удалён из коллекции '{collection}'"
    except Exception as e:
        return f"Ошибка: {str(e)}"


@mcp.tool()
async def firestore_query(
    collection: str = Field(description="Название коллекции"),
    filters: str = Field(default="[]", description='JSON массив фильтров: [{"field": "age", "op": ">", "value": 18}]'),
    order_by: str = Field(default=None, description="Поле для сортировки"),
    limit: int = Field(default=20, description="Лимит результатов"),
    direction: str = Field(default="ASCENDING", description="Направление сортировки: ASCENDING или DESCENDING")
) -> str:
    """
    Выполнить запрос к коллекции Firestore.

    Args:
        collection: Название коллекции
        filters: JSON массив фильтров, например [{"field": "age", "op": ">", "value": 18}]
        order_by: Поле для сортировки
        limit: Лимит результатов (по умолчанию 20)
        direction: Направление сортировки

    Returns:
        JSON массив найденных документов
    """
    try:
        filters_list = json.loads(filters) if filters else []
    except json.JSONDecodeError:
        return "Ошибка: filters должен быть валидным JSON массивом"

    try:
        fs = firestore.client()
        query = fs.collection(collection)

        for f in filters_list:
            query = query.where(filter=f)

        if order_by:
            dir = firestore.Query.DESCENDING if direction == "DESCENDING" else firestore.Query.ASCENDING
            query = query.order_by(order_by, direction=dir)

        if limit:
            query = query.limit(limit)

        docs = query.stream()
        results = []
        for doc in docs:
            results.append({"id": doc.id, **doc.to_dict()})

        if not results:
            return f"Нет документов в коллекции '{collection}' по заданным фильтрам"

        return json.dumps(results, indent=2, ensure_ascii=False, default=str)
    except Exception as e:
        return f"Ошибка: {str(e)}"


# ==================== REALTIME DATABASE ====================

@mcp.tool()
async def rtdb_set(
    path: str = Field(description="Путь в базе данных, например '/users/user123'"),
    data: str = Field(description="JSON данных для записи")
) -> str:
    """
    Записать данные в Realtime Database (полная перезапись по пути).

    Args:
        path: Путь в базе данных
        data: JSON данных для записи

    Returns:
        Статус записи
    """
    try:
        data_dict = json.loads(data)
        ref = db.reference(path)
        ref.set(data_dict)
        return f"Данные записаны в Realtime Database по пути '{path}'"
    except json.JSONDecodeError:
        return "Ошибка: data должен быть валидным JSON"
    except Exception as e:
        return f"Ошибка: {str(e)}"


@mcp.tool()
async def rtdb_get(
    path: str = Field(description="Путь в базе данных, например '/users'")
) -> str:
    """
    Получить данные из Realtime Database по пути.

    Args:
        path: Путь в базе данных

    Returns:
        JSON данных
    """
    try:
        ref = db.reference(path)
        data = ref.get()
        if data is None:
            return f"Нет данных по пути '{path}'"
        return json.dumps(data, indent=2, ensure_ascii=False, default=str)
    except Exception as e:
        return f"Ошибка: {str(e)}"


@mcp.tool()
async def rtdb_update(
    path: str = Field(description="Путь в базе данных"),
    data: str = Field(description="JSON с полями для обновления")
) -> str:
    """
    Частично обновить данные в Realtime Database.

    Args:
        path: Путь в базе данных
        data: JSON с полями для обновления

    Returns:
        Статус обновления
    """
    try:
        data_dict = json.loads(data)
        ref = db.reference(path)
        ref.update(data_dict)
        return f"Данные обновлены в Realtime Database по пути '{path}'"
    except json.JSONDecodeError:
        return "Ошибка: data должен быть валидным JSON"
    except Exception as e:
        return f"Ошибка: {str(e)}"


@mcp.tool()
async def rtdb_delete(path: str = Field(description="Путь в базе данных для удаления")) -> str:
    """
    Удалить данные из Realtime Database по пути.

    Args:
        path: Путь для удаления

    Returns:
        Статус удаления
    """
    try:
        ref = db.reference(path)
        ref.delete()
        return f"Данные удалены из Realtime Database по пути '{path}'"
    except Exception as e:
        return f"Ошибка: {str(e)}"


# ==================== AUTHENTICATION ====================

@mcp.tool()
async def auth_create_user(
    email: str = Field(description="Email пользователя"),
    password: str = Field(description="Пароль (мин. 6 символов)"),
    display_name: str = Field(default=None, description="Отображаемое имя"),
    disabled: bool = Field(default=False, description="Заблокирован ли аккаунт")
) -> str:
    """
    Создать нового пользователя в Firebase Authentication.

    Args:
        email: Email пользователя
        password: Пароль (минимум 6 символов)
        display_name: Отображаемое имя
        disabled: Заблокирован ли аккаунт

    Returns:
        UID созданного пользователя
    """
    try:
        user = auth.create_user(
            email=email,
            password=password,
            display_name=display_name,
            disabled=disabled
        )
        return f"Пользователь создан\nEmail: {user.email}\nUID: {user.uid}"
    except Exception as e:
        return f"Ошибка: {str(e)}"


@mcp.tool()
async def auth_get_user(uid: str = Field(description="UID пользователя")) -> str:
    """
    Получить информацию о пользователе по UID.

    Args:
        uid: UID пользователя

    Returns:
        Информация о пользователе
    """
    try:
        user = auth.get_user(uid)
        result = {
            "uid": user.uid,
            "email": user.email,
            "display_name": user.display_name,
            "email_verified": user.email_verified,
            "disabled": user.disabled,
            "created_at": datetime.fromtimestamp(
                user.user_metadata.creation_timestamp / 1000, tz=timezone.utc
            ).isoformat(),
        }
        return json.dumps(result, indent=2, ensure_ascii=False)
    except Exception as e:
        return f"Ошибка: {str(e)}"


@mcp.tool()
async def auth_list_users(max_results: int = Field(default=20, description="Максимум пользователей для вывода")) -> str:
    """
    Получить список пользователей Firebase Auth.

    Args:
        max_results: Максимальное количество пользователей

    Returns:
        JSON список пользователей
    """
    try:
        users = auth.list_users(max_results)
        result = []
        for u in users.users:
            result.append({
                "uid": u.uid,
                "email": u.email,
                "display_name": u.display_name,
                "disabled": u.disabled,
                "email_verified": u.email_verified
            })
        return json.dumps(result, indent=2, ensure_ascii=False)
    except Exception as e:
        return f"Ошибка: {str(e)}"


@mcp.tool()
async def auth_update_user(
    uid: str = Field(description="UID пользователя"),
    display_name: str = Field(default=None, description="Новое отображаемое имя"),
    disabled: bool = Field(default=None, description="Заблокировать/разблокировать"),
    email: str = Field(default=None, description="Новый email")
) -> str:
    """
    Обновить данные пользователя.

    Args:
        uid: UID пользователя
        display_name: Новое отображаемое имя
        disabled: Заблокировать (True) или разблокировать (False)
        email: Новый email

    Returns:
        Статус обновления
    """
    try:
        update_args = {}
        if display_name is not None:
            update_args["display_name"] = display_name
        if disabled is not None:
            update_args["disabled"] = disabled
        if email is not None:
            update_args["email"] = email

        auth.update_user(uid, **update_args)
        return f"Пользователь '{uid}' обновлён"
    except Exception as e:
        return f"Ошибка: {str(e)}"


@mcp.tool()
async def auth_delete_user(uid: str = Field(description="UID пользователя для удаления")) -> str:
    """
    Удалить пользователя из Firebase Authentication.

    Args:
        uid: UID пользователя для удаления

    Returns:
        Статус удаления
    """
    try:
        auth.delete_user(uid)
        return f"Пользователь '{uid}' удалён"
    except Exception as e:
        return f"Ошибка: {str(e)}"


# ==================== STORAGE ====================

@mcp.tool()
async def storage_upload(
    file_path: str = Field(description="Путь к файлу на диске, например 'C:/Users/file.txt'"),
    destination: str = Field(description="Путь в Firebase Storage, например 'images/photo.jpg'")
) -> str:
    """
    Загрузить файл в Firebase Storage.

    Args:
        file_path: Путь к файлу на локальном диске
        destination: Путь в Firebase Storage

    Returns:
        Публичная ссылка на файл
    """
    try:
        if not FIREBASE_STORAGE_BUCKET:
            return "Ошибка: FIREBASE_STORAGE_BUCKET не настроен в .env"

        bucket = storage.bucket()
        blob = bucket.blob(destination)
        blob.upload_from_filename(file_path)

        blob.make_public()
        return f"Файл загружен в Firebase Storage\nПуть: {destination}\nURL: {blob.public_url}"
    except Exception as e:
        return f"Ошибка: {str(e)}"


@mcp.tool()
async def storage_get_url(
    path: str = Field(description="Путь к файлу в Firebase Storage")
) -> str:
    """
    Получить публичную ссылку на файл в Storage.

    Args:
        path: Путь к файлу в Storage

    Returns:
        Публичная ссылка
    """
    try:
        if not FIREBASE_STORAGE_BUCKET:
            return "Ошибка: FIREBASE_STORAGE_BUCKET не настроен в .env"

        bucket = storage.bucket()
        blob = bucket.blob(path)

        if not blob.exists():
            return f"Файл '{path}' не найден в Storage"

        if not blob.public_url:
            blob.make_public()

        return f"URL: {blob.public_url}"
    except Exception as e:
        return f"Ошибка: {str(e)}"


@mcp.tool()
async def storage_list_files(
    prefix: str = Field(default="", description="Префикс пути, например 'images/'"),
    max_results: int = Field(default=50, description="Максимум файлов")
) -> str:
    """
    Получить список файлов в Storage.

    Args:
        prefix: Префикс пути (папка)
        max_results: Максимальное количество файлов

    Returns:
        JSON список файлов
    """
    try:
        if not FIREBASE_STORAGE_BUCKET:
            return "Ошибка: FIREBASE_STORAGE_BUCKET не настроен в .env"

        bucket = storage.bucket()
        blobs = list(bucket.list_blobs(prefix=prefix, max_results=max_results))

        if not blobs:
            return f"Нет файлов по префиксу '{prefix}'"

        result = []
        for b in blobs:
            result.append({
                "name": b.name,
                "size": b.size,
                "updated": b.updated.isoformat() if b.updated else None,
                "public_url": b.public_url if b.public_url else None
            })

        return json.dumps(result, indent=2, ensure_ascii=False, default=str)
    except Exception as e:
        return f"Ошибка: {str(e)}"


@mcp.tool()
async def storage_delete(
    path: str = Field(description="Путь к файлу в Firebase Storage для удаления")
) -> str:
    """
    Удалить файл из Firebase Storage.

    Args:
        path: Путь к файлу в Storage

    Returns:
        Статус удаления
    """
    try:
        if not FIREBASE_STORAGE_BUCKET:
            return "Ошибка: FIREBASE_STORAGE_BUCKET не настроен в .env"

        bucket = storage.bucket()
        blob = bucket.blob(path)
        blob.delete()
        return f"Файл '{path}' удалён из Storage"
    except Exception as e:
        return f"Ошибка: {str(e)}"


# ==================== PROJECT INFO ====================

@mcp.tool()
async def firebase_project_info() -> str:
    """
    Получить информацию о текущем Firebase проекте.

    Returns:
        Информация о проекте
    """
    try:
        project_id = app.project_id
        info = {
            "project_id": project_id,
            "name": app.name,
        }
        return json.dumps(info, indent=2, ensure_ascii=False)
    except Exception as e:
        return f"Ошибка: {str(e)}"


# Запуск сервера
def main():
    """Запуск MCP сервера"""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
