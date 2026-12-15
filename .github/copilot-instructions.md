# Hotel Management Agent Instructions

## Project overview

- This is a Python 3.11+ FastAPI hotel-management service.
- Dependencies and the virtual environment are managed with `uv`.
- PostgreSQL is the database; SQLAlchemy 2.x is the ORM and Alembic manages schema migrations.
- The application is composed into these main layers:
  - `main.py`: FastAPI application, middleware, lifespan scheduler, AI endpoints, and router registration.
  - `view/`: FastAPI routers and HTTP path definitions.
  - `controller/`: business logic and database operations.
  - `schemas/`: Pydantic request/response models.
  - `model/`: SQLAlchemy models and database session setup.
  - `ai/`: LangChain chat model, agent, and hotel tools.
  - `migrations/`: Alembic revision history.
- Preserve the existing project structure unless the user explicitly asks for a broader refactor.

## Environment and setup

- Use the workspace `uv` environment and commands:
  - Install dependencies: `uv sync`
  - Run the API: `uv run uvicorn main:app --reload`
  - Run a Python entry point or utility: `uv run python <script>`
- Do not run or install into a global interpreter. Prefer the project `.venv` or `uv run`.
- The application requires environment variables, normally provided by `.env`:
  - `db_url`: PostgreSQL SQLAlchemy URL.
  - `JWT_SECRET_KEY`: JWT signing secret.
  - `GROQ_API_KEY`: Groq API key used by LangChain.
- Never print, log, hardcode, or commit credentials. Do not copy secrets from configuration or existing files into diffs or responses.
- When adding configuration, read it with `os.getenv(...)` and fail clearly when required values are missing. Use the patterns already present in `model/database.py`, `auth.py`, and `ai/llm.py`.

## Architecture and conventions

- Keep HTTP concerns in `view/`, business/database logic in `controller/`, transport schemas in `schemas/`, and persistence mappings in `model/`.
- Register routers from `main.py` with an appropriate `/prefix` and tags.
- Use dependency injection for database sessions and authenticated users:
  - `Session = Depends(get_db)`
  - `Depends(get_current_user)` for protected routes
  - `Depends(admin_user)` where admin authorization is required
- Public paths are declared in the JWT middleware configuration in `main.py`. Update that list only when intentionally exposing an endpoint.
- Preserve Pydantic v2 conventions:
  - Use `model_config = ConfigDict(from_attributes=True)` for ORM response models.
  - Use `model_dump(...)` rather than deprecated Pydantic v1 APIs.
  - Use `Optional[T]` and `exclude_unset=True` for patch/update payloads.
- SQLAlchemy models inherit from `model.database.Base` and use explicit foreign keys and relationships.
- Keep route parameters and response models typed.
- Preserve existing status strings unless a change explicitly updates the domain model. Known room statuses include `Available`, `Occupied`, `Maintenance`, and `Cleaning`; booking statuses include `Booked`, `check in`, `Checked In`, `Checked Out`, and `Cancelled`.

## Database and migrations

- Use SQLAlchemy sessions from `get_db()` and close them through the dependency or an explicit `finally`.
- Commit only after all operations for the unit of work succeed; roll back and raise an `HTTPException(status_code=500, detail=...)` on `SQLAlchemyError`.
- Do not catch an `HTTPException` and replace it with a database error response.
- Treat `Decimal` values as monetary values. Do not convert money to float for persistence or totals.
- Use timezone-aware UTC values for validation and comparisons. The shared `to_utc()` helper in `utils.py` is the project convention.
- Store naive datetimes only where the existing model/schema pattern requires it, and convert consistently before writing.
- Use Alembic for every schema change:
  - Inspect `model/models.py` and `migrations/versions/` before generating or editing a revision.
  - Run `uv run alembic revision --autogenerate -m "<short description>"`.
  - Review the generated revision; do not blindly accept dropped columns or renamed constraints.
  - Do not edit already-applied migration history unless the user explicitly requests migration repair.
- When changing models and migrations, update affected Pydantic schemas and controller behavior together.

## FastAPI behavior

- Follow the existing pattern of one thin router function per endpoint plus a controller implementation.
- Use `HTTPException` for invalid input and missing resources. Prefer semantically appropriate status codes:
  - `400` for invalid state or input.
  - `401` for authentication failures.
  - `404` for missing entities.
  - `409` for conflicts where that matches the API.
- Keep response models on endpoints that return persistent objects.
- Preserve existing route names and prefixes unless the task explicitly changes the API.
- Preserve the booking overlap rule: cancelled bookings do not block rooms, and existing stays receive a one-hour cleaning buffer.
- Recalculate availability and billing from database state rather than trusting client-provided totals or room status.

## Authentication and authorization

- Hash passwords with `pwdlib.PasswordHash` through `auth.py`; never store or compare plaintext passwords.
- JWT subject (`sub`) identifies the user ID. Decode and validate the token with `auth.py` helpers.
- Protected routers normally add `Depends(get_current_user)` at the router level.
- Add authorization checks at the point of mutation, not only in route decorators.
- Do not weaken or bypass public path and JWT middleware rules for testing convenience.

## AI integration

- The LangChain model and agent are initialized in `ai/llm.py` and `ai/ai_agent.py`.
- Keep AI prompts and tools grounded in the current database or explicit hotel policy.
- AI tool functions must expose inputs and database-session behavior that match their LangChain `@tool` signatures.
- Return structured, deterministic data from tools where possible; use the model to format the response, not to fabricate availability or prices.
- `/ai/ask` and `/ai/rooms/availability` must remain public only according to the stated middleware policy.
- Preserve a clear 502-style HTTP error for failures of external AI providers, but do not expose API keys or raw provider secrets.

## Validation and testing

- There is currently no dedicated test suite or test runner configuration in `pyproject.toml`. Do not claim tests pass unless they were actually run.
- Before editing, inspect the relevant route, controller, schema, model, and migration surfaces.
- After a change, run the smallest relevant validation:
  - Syntax: `uv run python -m compileall <changed Python files>`
  - Application startup/import: `uv run python -c "import main; print(main.app.title)"`
  - Database migration check: `uv run alembic heads` and, when appropriate, `uv run alembic upgrade head` only against an authorized local/test database.
  - Focused tests: run `uv run pytest <test-file>` only if a test suite has been added or the task explicitly introduces tests.
- For bug fixes, add focused tests that cover the changed behavior and edge cases if pytest is available or the repository gains a test dependency.
- Use `git diff --check` before finishing and report exactly what was not validated.

## Change discipline

- Make surgical changes and avoid unrelated formatting or cleanup.
- Preserve the user's existing worktree changes and do not revert, reset, or delete unrelated files.
- Do not modify old migrations for behavior changes that do not require schema repair.
- Use clear names consistent with the surrounding module:
  - routers as `<entity>_routes.py`;
  - controllers as `<entity>_controller.py`;
  - Pydantic models as `Create`, `Update`, and `Response`;
  - SQLAlchemy tables and classes as domain entities.
- Update directly related documentation only when behavior or setup changes; the README may remain untouched unless the task requests documentation.
