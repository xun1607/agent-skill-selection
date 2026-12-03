$ErrorActionPreference = 'Stop'
$RepoRoot = Split-Path -Parent $PSScriptRoot
$VenvPython = Join-Path $RepoRoot '.venv\Scripts\python.exe'
$Python = if (Test-Path -LiteralPath $VenvPython) { $VenvPython } else { 'python' }
$ApiScript = Join-Path $PSScriptRoot 'serve_console_api.py'
$ApiPort = 8765
$ExistingApi = $null
try { $ExistingApi = Invoke-RestMethod -Uri "http://127.0.0.1:$ApiPort/api/health" -TimeoutSec 1 } catch { }
if ($ExistingApi) {
    throw "Console API da chay tren port $ApiPort. Hay dong phien cu roi chay lai script de nap source moi."
}
$Api = Start-Process -FilePath $Python -ArgumentList @($ApiScript, '--port', $ApiPort) -WorkingDirectory $RepoRoot -WindowStyle Hidden -PassThru
try {
    $Ready = $false
    for ($Attempt = 0; $Attempt -lt 20; $Attempt += 1) {
        if ($Api.HasExited) { throw 'Console API exited before becoming ready.' }
        try {
            $Health = Invoke-RestMethod -Uri "http://127.0.0.1:$ApiPort/api/health" -TimeoutSec 1
            if ($Health.service -eq 'benchmark-console-api' -and $Health.version -eq 3 -and $Health.capabilities -contains 'read-trajectory-transfer') {
                $Ready = $true
                break
            }
        }
        catch { }
        Start-Sleep -Milliseconds 250
    }
    if (-not $Ready) { throw "Console API did not become ready on port $ApiPort." }
    npm.cmd --prefix (Join-Path $RepoRoot 'frontend') run dev
}
finally {
    Stop-Process -Id $Api.Id -ErrorAction SilentlyContinue
}
