# Knowledge Base — База решений

> Записаны итоговые решения подтверждённых задач.

---

## Firebase Integration — подключение Firebase к MCP Server

**Дата**: 15 апреля 2026
**Проект**: `testrx-2c7db`
**Файлы**:
- `firebase_server.py` — MCP сервер для Firebase (Firestore, Realtime DB, Auth, Storage)
- `firebase-service-account.json` — Service Account Key (не коммитить в git!)
- `.env.firebase` — конфигурация Firebase
- `.env.example` — обновлён с Firebase переменными
- `requirements.txt` — добавлен `firebase-admin>=7.4.0`

### Проблема
Нужно было настроить полный доступ к Firebase (Firestore, Realtime DB, Auth, Storage) через MCP сервер для использования в других проектах.

### Решение

#### 1. Установка Python
```bash
winget install --id Python.Python.3.12 --silent --accept-package-agreements --accept-source-agreements
```
Путь: `%LOCALAPPDATA%\Programs\Python\Python312`

#### 2. Установка зависимостей
```bash
cd c:\Users\sergey.petrov\Documents\Project\MCP_server
python -m venv venv
venv\Scripts\pip install -r requirements.txt
```

#### 3. Service Account Key
- Скачан из Firebase Console → Project Settings → Service Accounts → Generate new private key
- Положен в: `MCP_server/firebase-service-account.json`
- ⚠️ **Не коммитить в git!** (добавить в `.gitignore`)

#### 4. Включение API в Firebase/Google Cloud
Firestore API нужно включить отдельно:
- https://console.developers.google.com/apis/api/firestore.googleapis.com/overview?project=testrx-2c7db
- Нажать **Enable**

Остальные API (Realtime DB, Storage, Auth) включаются через Firebase Console:
- **Firestore**: Firestore Database → Create Database → Native mode
- **Auth**: Authentication → Get Started → Email/Password
- **Realtime DB**: Realtime Database → Create Database
- **Storage**: Storage → Get Started

#### 5. Конфигурация (.env.firebase)
```env
FIREBASE_SERVICE_ACCOUNT=firebase-service-account.json
FIREBASE_STORAGE_BUCKET=testrx-2c7db.appspot.com
FIREBASE_DATABASE_URL=
FIREBASE_PROJECT_ID=testrx-2c7db
```

#### 6. Тестирование
Firestore ✅ — работает
Auth ✅ — работает (пока 0 пользователей)
Realtime DB ✅ — работает, URL: `https://testrx-2c7db-default-rtdb.firebaseio.com`
Storage ⏸️ — отложено. Bucket создан (`testrx-2c7db.firebasestorage.app`) но не виден через API — возможно задержка репликации или нужно включить Google Cloud Storage API

#### 7. Итоговая конфигурация (.env.firebase)
```env
FIREBASE_SERVICE_ACCOUNT=firebase-service-account.json
FIREBASE_STORAGE_BUCKET=<узнать в Console>
FIREBASE_DATABASE_URL=https://testrx-2c7db-default-rtdb.firebaseio.com
FIREBASE_PROJECT_ID=testrx-2c7db
```

#### 7. Подключение к MCP клиенту
```json
{
  "mcpServers": {
    "firebase": {
      "command": "python",
      "args": ["c:/Users/sergey.petrov/Documents/Project/MCP_server/firebase_server.py"],
      "env": {
        "FIREBASE_SERVICE_ACCOUNT": "c:/Users/sergey.petrov/Documents/Project/MCP_server/firebase-service-account.json",
        "FIREBASE_STORAGE_BUCKET": "testrx-2c7db.appspot.com",
        "FIREBASE_DATABASE_URL": "",
        "FIREBASE_PROJECT_ID": "testrx-2c7db"
      }
    }
  }
}
```

### Доступные инструменты Firebase MCP

| Инструмент | Описание |
|------------|----------|
| `firebase_project_info` | Информация о проекте |
| `firestore_create_document` | Создать документ в коллекции |
| `firestore_get_document` | Получить документ по ID |
| `firestore_update_document` | Обновить документ |
| `firestore_delete_document` | Удалить документ |
| `firestore_query` | Запрос с фильтрами и сортировкой |
| `rtdb_set` | Запись в Realtime DB |
| `rtdb_get` | Чтение из Realtime DB |
| `rtdb_update` | Обновление в Realtime DB |
| `rtdb_delete` | Удаление из Realtime DB |
| `auth_create_user` | Создать пользователя |
| `auth_get_user` | Получить пользователя по UID |
| `auth_list_users` | Список пользователей |
| `auth_update_user` | Обновить пользователя |
| `auth_delete_user` | Удалить пользователя |
| `storage_upload` | Загрузить файл в Storage |
| `storage_get_url` | Получить ссылку на файл |
| `storage_list_files` | Список файлов |
| `storage_delete` | Удалить файл из Storage |

### Важные нюансы
- Версия `firebase-admin>=7.4.0` (не 6.5.0 — там баг с `list_users`)
- Service Account Key — чувствительный файл, не должен попадать в репозиторий
- Если API не включён — сервер вернёт понятное сообщение об ошибке, а не краш

---
