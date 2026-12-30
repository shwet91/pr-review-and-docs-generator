# PR Review and Docs Generator

Run these commands from the backend directory with uv installed.

```powershell
uv sync --locked
uv run uvicorn backend.main:app --reload
```

Open [API docs](http://127.0.0.1:8000/docs) or [health](http://127.0.0.1:8000/health).
Use `uv run backend` to start without automatic reload.

Run `uv run pytest` and `uv run ruff check .` to verify the setup.
The API starts without a database. To run migrations, set DATABASE_URL in a local
.env file using the PostgreSQL example in .env.example.
