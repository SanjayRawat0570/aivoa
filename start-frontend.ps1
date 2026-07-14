# Starts the React dev server. Run: powershell -ExecutionPolicy Bypass -File start-frontend.ps1
Set-Location "$PSScriptRoot\frontend"
if (-not (Test-Path ".\node_modules")) { npm install }
npm run dev
