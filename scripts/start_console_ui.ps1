$ErrorActionPreference = 'Stop'
$RepoRoot = Split-Path -Parent $PSScriptRoot
$VenvPython = Join-Path $RepoRoot '.venv\Scripts\python.exe'
$Python = if (Test-Path -LiteralPath $VenvPython) { $VenvPython } else { 'python' }
$Api = Start-Process -FilePath $Python -ArgumentList (Join-Path $PSScriptRoot 'serve_console_api.py') -WorkingDirectory $RepoRoot -WindowStyle Hidden -PassThru
try {
    npm.cmd --prefix (Join-Path $RepoRoot 'frontend') run dev
}
finally {
    Stop-Process -Id $Api.Id -ErrorAction SilentlyContinue
}
