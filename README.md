# API de Gestión Médica

API REST hecha con **FastAPI** para administrar médicos, especialidades, pacientes y turnos, con autenticación **JWT** y permisos por rol (administrador / paciente). Incluye una interfaz web simple (`frontend/`) servida por la misma aplicación.

## Tecnologías

- Python 3.11+ y FastAPI
- SQLAlchemy 2 (asíncrono) con SQLite (`aiosqlite`)
- Pydantic v2 y pydantic-settings
- Autenticación con JWT (`python-jose`) y contraseñas con `bcrypt`
- Tests con pytest, pytest-asyncio, pytest-mock y httpx
- Ruff como linter, [uv](https://docs.astral.sh/uv/) como gestor de dependencias
- CI con GitHub Actions

## Arquitectura

Capas separadas, siguiendo el patrón Repository/Service:

```
app/
├── routers/        # Endpoints HTTP y permisos (solo traducen request/response)
├── services/       # Reglas de negocio y validaciones
├── repositories/   # Acceso a datos con SQLAlchemy
├── core/           # Configuración, base de datos, seguridad (JWT) y transacciones
├── models.py       # Modelos de base de datos
└── schemas.py      # Esquemas Pydantic de entrada y salida
```

Reglas de negocio destacadas: no se pueden crear turnos en fechas pasadas, un médico no puede tener dos turnos en el mismo día y horario, y la matrícula de cada médico es única.

## Roles y permisos

| Recurso | Paciente | Administrador |
|---|---|---|
| Especialidades y médicos | Solo lectura | Lectura y escritura |
| Pacientes (`/users`) | Ver su propio perfil (`/users/me`) | Gestión completa |
| Turnos | Ver, crear y modificar **solo los propios** | Gestión completa de todos |

Cualquier persona puede registrarse en `POST /auth/register` (queda como paciente) e iniciar sesión en `POST /auth/login`, que devuelve el token `Bearer`.

## Cómo correrlo

```bash
uv sync
cp .env.example .env      # y reemplazar SECRET_KEY por un valor propio
uv run fastapi dev
```

- Interfaz web: http://127.0.0.1:8000
- Documentación interactiva (Swagger): http://127.0.0.1:8000/docs

Generar una clave secreta: `python -c "import secrets; print(secrets.token_urlsafe(32))"`.

### Primer administrador

La API no incluye un alta de administrador inicial: el registro público crea pacientes. Para promover a un usuario ya registrado hay que modificarlo en la base una única vez:

```bash
sqlite3 gestion_medicos.db "UPDATE users SET is_admin = 1 WHERE email = 'tu@email.com';"
```

Desde ahí, ese administrador gestiona al resto desde la API o la interfaz web.

## Tests

```bash
uv run pytest --cov
```

La suite tiene pruebas unitarias de los servicios (con mocks) y pruebas de integración de los endpoints sobre una base SQLite en memoria, incluyendo autenticación y permisos por rol. No necesita un `.env`: los tests fijan su propia clave.

Cobertura actual: **98 %**. La configuración de `coverage` activa `concurrency = ["greenlet", "thread"]` porque SQLAlchemy async ejecuta el código en greenlets; sin eso la cobertura se subestima.

## Calidad

```bash
uv run ruff check .
```

El pipeline de GitHub Actions (`.github/workflows/ci.yml`) corre ruff y la suite de tests con cobertura en cada push y pull request.
