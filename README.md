# API Management Service

A FastAPI-based API key management, authentication, quota enforcement, and usage analytics service backed by async PostgreSQL and SQLAlchemy.

## Features

- **User Authentication**: Registration, login, and profile retrieval using `bcrypt` password hashing and JWT (`HS256`) bearer tokens.
- **API Key Lifecycle**: Generate `dk_live_...` API keys (stored as SHA-256 hashes), list keys, inspect metadata, update monthly usage limits, and revoke keys.
- **API Key Authorization & Quota Enforcement**: Middleware dependency (`X-API-Key` header) that validates active/non-expired keys, enforces monthly request limits (`429 Too Many Requests` when exceeded), and logs every request with HTTP status and response time.
- **Usage Analytics**: Per-user summaries, per-key breakdowns, and recent request history.
- **Admin Endpoints**: Role-protected endpoints (`admin` role) to list registered users and view global usage statistics.

## Tech Stack

- **Framework**: FastAPI
- **Database & ORM**: PostgreSQL (`asyncpg`), SQLAlchemy (AsyncIO)
- **Migrations**: Alembic
- **Auth & Security**: PyJWT, `bcrypt`, SHA-256 key hashing
- **Configuration**: `pydantic-settings`
- **Package Manager**: `uv` (Python `>=3.14`)

## Project Structure

```text
API-Management/
├── alembic/                 # Database migrations
├── app/
│   ├── Auth/
│   │   ├── api_key_auth.py  # X-API-Key verification, quota checks & usage logging
│   │   ├── authentication.py# JWT creation/verification & get_current_user
│   │   └── encryption.py    # bcrypt password hashing & verification
│   ├── Schemas/             # Pydantic request/response schemas
│   ├── models/              # SQLAlchemy ORM models & query helpers
│   ├── routes/
│   │   ├── admin.py         # /admin endpoints
│   │   ├── analytics.py     # /analytics endpoints
│   │   ├── api_key.py       # /api-keys endpoints
│   │   ├── auth.py          # /auth endpoints
│   │   └── protected.py     # /v1 API-key-protected demo routes
│   ├── config.py            # Environment settings
│   ├── database.py          # Async engine & session setup
│   └── main.py              # FastAPI app & health check
├── alembic.ini
└── pyproject.toml
```

## Setup & Installation

1. **Install dependencies** using `uv`:
   ```bash
   uv sync
   ```

2. **Configure environment variables** by creating a `.env` file in the project root:
   ```env
   DATABASE_URL=postgresql+asyncpg://<user>:<password>@<host>:<port>/<db_name>
   SECRET_KEY=your-secret-key
   ALGORITHM=HS256
   ```

3. **Run database migrations**:
   ```bash
   uv run alembic upgrade head
   ```

4. **Start the development server**:
   ```bash
   uv run uvicorn app.main:app --reload
   ```

   Once running, interactive API docs are available at `http://127.0.0.1:8000/docs`.

## API Endpoints

### Health Check
| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | None | Returns service health status |

### Authentication (`/auth`)
| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/auth/register` | None | Register a new user account |
| `POST` | `/auth/login` | None | Authenticate and receive a JWT `access_token` |
| `GET` | `/auth/me` | Bearer JWT | Get current authenticated user details |

### API Keys (`/api-keys`)
| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `POST` | `/api-keys/` | Bearer JWT | Generate a new API key (`key_name` query param; raw key shown once) |
| `GET` | `/api-keys/` | Bearer JWT | List all API keys for the current user |
| `GET` | `/api-keys/{key_id}` | Bearer JWT | Get metadata for a specific API key |
| `DELETE` | `/api-keys/{key_id}` | Bearer JWT | Revoke an API key |
| `PATCH` | `/api-keys/{key_id}/limit` | Bearer JWT | Update an API key's monthly limit (`limit` query param) |

### Protected Routes (`/v1`)
| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/v1/demo` | `X-API-Key` | Returns total, used, and remaining monthly quota |
| `GET` | `/v1/demo2` | `X-API-Key` | Returns the API key owner's public profile |

### Analytics (`/analytics`)
| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/analytics/summary` | Bearer JWT | Total keys, monthly requests, remaining quota, avg response time |
| `GET` | `/analytics/keys/{key_id}` | Bearer JWT | Detailed usage statistics for a specific API key |
| `GET` | `/analytics/history` | Bearer JWT | Recent request logs across the user's API keys |

### Admin (`/admin`)
| Method | Path | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/admin/users` | Bearer JWT (`admin`) | List all registered users and their key counts |
| `GET` | `/admin/usage` | Bearer JWT (`admin`) | Global usage statistics across all users and keys |
