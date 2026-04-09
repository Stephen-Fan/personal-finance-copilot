# Demo Walkthrough

## Recommended Local Demo Flow

### 1. Start the backend

```powershell
cd <your-project-path>
docker compose up -d postgres
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### 2. Start the frontend

```powershell
cd <your-project-path>\frontend
if (!(Test-Path .env)) { copy .env.example .env }
npm install
npm run dev
```

### 3. Verify identity in the UI

Use the built-in verification card in `Query` or `Chat`.

Demo credentials:

- `user_code`: `U0001`
- `email`: `alex.chen@example.com`
- `phone`: `3125551001`
- `account_last4`: `1024`

## Demo Scenarios

### Scenario A: Subscription Detection

Question:

```text
Do I have recurring subscriptions?
```

Expected outcome:

- grounded answer listing recurring merchants
- tool output from `detect_recurring_subscriptions`
- optional audio if voice summary is enabled

### Scenario B: Dining Spend Summary

Question:

```text
How much did I spend on dining last month?
```

Expected outcome:

- total dining spend
- largest dining charge
- tool output from `get_monthly_spending_summary`

### Scenario C: Financial Event Retrieval

Question:

```text
Have I had any Netflix charges recently?
```

Expected outcome:

- answer grounded in long-term event retrieval
- hybrid retrieval metadata visible in the backend API response

### Scenario D: Receipt Understanding

Question:

```text
Read this receipt and categorize it.
```

Expected outcome:

- multimodal answer using uploaded image
- no hallucinated finance records beyond visible receipt content

## Talking Points

- Custom planner/tool/finalizer orchestration instead of framework-heavy agents
- Finance-domain service layer with explicit REST resources
- Layered memory: conversation context plus long-term financial events
- Hybrid retrieval over keyword match and vector similarity
- Short-lived verification flow separates prototype access control from future full sign-in
- Same app can run in local mock mode or with real OpenAI credentials
