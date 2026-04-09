$ErrorActionPreference = "Stop"

$env:DATABASE_URL = "sqlite:///./data/local_finance_assistant.db"
if (-not $env:OPENAI_API_KEY) {
  $env:OPENAI_API_KEY = "test-key"
}

& "C:\Users\fanqi\anaconda3\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
