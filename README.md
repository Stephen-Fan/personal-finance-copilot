# Personal Finance Copilot

`Personal Finance Copilot` is a full-stack portfolio project built around grounded financial Q&A, layered memory, hybrid retrieval, multimodal receipt understanding, optional OpenAI TTS, and a React + TypeScript frontend.

This repository is intentionally scoped to personal finance support and analysis. It does not provide investment advice, tax rulings, credit decisions, or real money movement.

## What It Does

- Account overview across checking, savings, and credit accounts
- Transaction search with category, date-range, and account filters
- Monthly spending summaries with category breakdowns and largest expenses
- Recurring subscription detection and upcoming bill reminders
- Hybrid retrieval over long-term financial events
- Short-term conversation memory and long-term user profile extraction
- Multimodal receipt and statement understanding
- Optional OpenAI TTS audio summaries
- React + Vite + TypeScript frontend for query, chat, and dashboard flows

## Product Flow

This project currently uses a demo-friendly two-step access pattern:

1. Verify identity with `user_code + email/phone/account_last4`
2. Receive a short-lived verification token
3. Use that token for `Query` and `Chat` requests without rewriting credentials into each prompt

This is an intentional prototype-stage substitute for a full sign-in system. It keeps sensitive finance answers behind an access gate without forcing a full OAuth/session implementation.

## Tech Stack

- Backend: Python, FastAPI, SQLAlchemy, Pydantic v2, pydantic-settings
- Database: PostgreSQL, pgvector, Alembic
- AI: OpenAI GPT-4o-mini, text-embedding-3-small, OpenAI function calling, OpenAI TTS
- Orchestration: custom Planner + Tool Loop + Finalizer with MCP-style internal tools
- Frontend: React, Vite, TypeScript, Tailwind CSS
- Testing: pytest, httpx
- Engineering: structured logging with request IDs, Docker, short-lived verification tokens

## Architecture

```text
Frontend (React + Vite + TypeScript)
        |
        v
FastAPI REST API
        |
        +--> Identity Verification API
        |      `- short-lived verification token
        |
        +--> Finance Agent
        |      |- Planner
        |      |- Tool Loop
        |      `- Finalizer
        |
        +--> Finance Services / MCP-style Tools
        |      |- identity
        |      |- accounts
        |      |- transactions
        |      |- subscriptions
        |      `- memory retrieval
        |
        `--> PostgreSQL + pgvector
               |- users / accounts / transactions / subscriptions
               |- financial_events
               `- conversation_memories / user_profiles / user_preferences
```

See also:

- [Product Requirements](docs/prd-finance-assistant.md)
- [Agent Architecture](docs/finance-agent-architecture.md)
- [Run Instructions](docs/run-project.md)
- [Demo Walkthrough](docs/demo-walkthrough.md)
- [Resume Summary](docs/resume-project-summary.md)

## Example Questions

After verification:

- `How much did I spend on dining last month?`
- `Show my largest expenses this week.`
- `Do I have recurring subscriptions?`
- `What bills are coming up soon?`
- `Did I receive my salary this month?`
- `Please read this receipt and categorize it.`

## Local Setup

### Backend

```bash
pip install -r requirements.txt
copy .env.example .env
docker compose up -d postgres
alembic upgrade head
uvicorn app.main:app --reload
```

Backend URLs:

- Swagger: `http://127.0.0.1:8000/docs`
- Health: `http://127.0.0.1:8000/api/health`

### Frontend

```bash
cd frontend
copy .env.example .env
npm install
npm run dev
```

Frontend URL:

- App: `http://127.0.0.1:5173`

For the exact day-to-day workflow, use [docs/run-project.md](docs/run-project.md).

## Demo Credentials

Demo data is seeded locally. Example verification values:

- `user_code`: `U0001`
- `email`: `alex.chen@example.com`
- `phone`: `3125551001`
- `account_last4`: `1024`

## Core API Surface

- `POST /api/auth/verify-identity`
- `POST /api/agent/query`
- `GET /api/accounts`
- `GET /api/transactions`
- `GET /api/subscriptions`
- `GET /api/preferences`
- `GET /api/memory/profile`
- `POST /api/memory/search/events`

## Project Highlights

- Multi-step AI backend using tool orchestration instead of framework-heavy abstraction
- Layered memory architecture with short-term chat memory and long-term financial profiles
- Hybrid retrieval that merges keyword matching and vector similarity over financial events
- Finance-domain service layer designed around clear REST resources
- Multimodal user experience covering text, images, and optional voice output
- Full-stack delivery with a React + TypeScript frontend and Dockerized local setup

## Boundaries

This project is intentionally not a robo-advisor, tax engine, or banking platform. Answers are constrained to:

- account information
- transactions and spending patterns
- subscription detection
- upcoming bills
- receipt and statement explanation
- grounded summaries from tool outputs and uploaded images

## Repository Layout

```text
.
|- app/
|  |- api/
|  |- core/
|  |- db/
|  |- llm/
|  |- schemas/
|  `- services/
|- alembic/
|- docs/
|- frontend/
|- scripts/
|- tests/
|- Dockerfile
`- docker-compose.yml
```

## Release Notes

- Do not commit `.env`
- Rotate any API key that was ever pasted into a public surface
- This repository assumes local demo data, not real bank integrations
