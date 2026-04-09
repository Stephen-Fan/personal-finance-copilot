# Run Project

This project is configured to run locally with:

- Docker PostgreSQL on `localhost:5433`
- FastAPI backend on `http://127.0.0.1:8000`
- React frontend on `http://127.0.0.1:5173`

## Prerequisites

- Docker Desktop is running
- The root [`.env`](../.env) file already exists
- `OPENAI_API_KEY` is set in [`.env`](../.env)
- A working Python environment is available
- Node.js and npm are installed

## Daily Startup

Use this path for normal day-to-day development. You do not need to rerun Alembic every time.

### Start Backend

Open a PowerShell terminal and run:

```powershell
cd <your-project-path>
docker compose up -d postgres
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Backend URLs:

- Health check: `http://127.0.0.1:8000/api/health`
- Swagger docs: `http://127.0.0.1:8000/docs`

### Start Frontend

Open a second PowerShell terminal and run:

```powershell
cd <your-project-path>\frontend
if (!(Test-Path .env)) { copy .env.example .env }
npm install
npm run dev
```

Frontend URL:

- App: `http://127.0.0.1:5173`

## First-Time Init Or Database Rebuild

Use this path only when:

- you are starting from a fresh PostgreSQL database
- you deleted and recreated the Docker volume
- new Alembic migrations were added and need to be applied

Open a PowerShell terminal and run:

```powershell
cd <your-project-path>
docker compose up -d postgres
$env:DATABASE_URL='postgresql+psycopg://finance:finance@localhost:5433/finance_assistant'
python -c "from alembic.config import main; main(argv=['upgrade','head'])"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Notes:

- The root [`.env`](../.env) already contains the same `DATABASE_URL`
- The explicit `$env:DATABASE_URL=...` line is mainly useful when you want to force the connection string for this terminal session
- Alembic should not be your default daily startup step unless the schema actually changed

## Stop Services

Stop the backend by pressing `Ctrl+C` in the backend terminal.

To stop PostgreSQL:

```powershell
cd <your-project-path>
docker compose stop postgres
```

## Quick Verification

After startup:

1. Open `http://127.0.0.1:8000/api/health`
2. Confirm the response contains `{"status":"ok"}`
3. Open `http://127.0.0.1:8000/docs`
4. Open `http://127.0.0.1:5173`

## Notes

- The project now uses PostgreSQL on `5433`
- If `npm install` was already run before, you can skip it
- If Alembic has already been applied, rerunning `upgrade head` is safe, but usually unnecessary for daily startup
