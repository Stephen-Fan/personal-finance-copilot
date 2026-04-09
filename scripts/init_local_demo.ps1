$ErrorActionPreference = "Stop"

if (-not (Get-Command sqlite3 -ErrorAction SilentlyContinue)) {
  throw "sqlite3 is required for local demo initialization."
}

$env:DATABASE_URL = "sqlite:///./data/local_finance_assistant.db"
if (-not $env:OPENAI_API_KEY) {
  $env:OPENAI_API_KEY = "test-key"
}

if (Test-Path "data/local_finance_assistant.db") {
  Remove-Item "data/local_finance_assistant.db" -Force
}

& "C:\Users\fanqi\anaconda3\python.exe" -c "from app.db.init_db import init_db; init_db(); print('db initialized')"
sqlite3 data/local_finance_assistant.db ".read scripts/seed_demo_data.sql"

Write-Output "Local finance demo database is ready: data/local_finance_assistant.db"
