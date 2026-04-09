# Local Demo And PostgreSQL Setup

## What Is Already Included

This repository already includes:

- local demo scripts in `scripts/`
- a seeded finance dataset
- FastAPI + PostgreSQL integration
- React frontend pages for `Query`, `Chat`, and `Dashboard`
- verification-gated finance access for sensitive answers

## Fastest Local Run Path

Backend:

```powershell
cd <your-project-path>
docker compose up -d postgres
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Frontend:

```powershell
cd <your-project-path>\frontend
if (!(Test-Path .env)) { copy .env.example .env }
npm install
npm run dev
```

Open:

- Frontend: `http://127.0.0.1:5173`
- Swagger: `http://127.0.0.1:8000/docs`

## PostgreSQL Notes

- This project uses Docker PostgreSQL on host port `5433`
- Recommended connection string:

```env
DATABASE_URL=postgresql+psycopg://finance:finance@localhost:5433/finance_assistant
```

- If you rebuild the database from scratch, run:

```powershell
cd <your-project-path>
$env:DATABASE_URL='postgresql+psycopg://finance:finance@localhost:5433/finance_assistant'
python -c "from alembic.config import main; main(argv=['upgrade','head'])"
```

## Verification Flow

For account-aware `Query` and `Chat` answers:

1. Open the built-in `Verify Identity` card
2. Enter `user_code` plus one matching credential
3. Receive a short-lived verification session in the browser
4. Run finance questions without repeating credentials in the prompt

Demo verification values:

- `U0001`
- `alex.chen@example.com`
- `3125551001`
- `1024`

## If You Plan To Publish This Repository

- Keep `.env` local only
- Commit `.env.example`, not `.env`
- Use demo credentials only
- Do not publish any real API key, generated audio, or local database file
