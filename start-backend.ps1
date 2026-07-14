# Starts the FastAPI backend. Run: powershell -ExecutionPolicy Bypass -File start-backend.ps1
Set-Location "$PSScriptRoot\backend"
if (-not (Test-Path ".\venv")) { python -m venv venv }
.\venv\Scripts\python.exe -m pip install -q -r requirements.txt
if (-not (Test-Path ".\.env")) { Copy-Item ".env.example" ".env"; Write-Host "Created .env — add your GROQ_API_KEY to enable the chat agent." -ForegroundColor Yellow }
.\venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
