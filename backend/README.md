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

## Authentication

Start Next.js with `npm run dev` from `app` and FastAPI from `backend` in a second terminal.
Use http://localhost:3000 for the browser. Better Auth handles email and Google
sign-in and stores sessions in PostgreSQL. Set `BETTER_AUTH_URL` to the same
Next.js origin in both environments. Keep `BETTER_AUTH_SECRET` in Next.js.
Register http://localhost:3000/api/auth/callback/google in Google Cloud for local development.

The browser can request `GET /api/me` on Next.js. Next.js forwards only the signed
session cookie to FastAPI's `GET /me`. The server-only `FASTAPI_URL` in `app/.env`
defaults to http://127.0.0.1:8000. FastAPI verifies the session with Better Auth
on each request and returns the user's ID, name, email and verification status.
A missing or expired session returns 401. An unavailable service returns 503.

Use `get_current_user` for protected FastAPI routes. Its ID comes from Better Auth's
`user` table. The separate `users` table holds GitHub identities. Link the two
through an authenticated GitHub connection before granting repository access.
