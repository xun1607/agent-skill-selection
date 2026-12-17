param(
    [ValidateSet('preflight', 'tdd', 'sd_tdd')]
    [string]$Condition = 'preflight'
)
$ErrorActionPreference = 'Stop'

$pilotRepo = 'D:/PROJECT_GIT/agent_skill_selection'
$miniRepo = 'D:/2026.1/GR/tuan 9/mini-swe-agent'
$runner = Join-Path $miniRepo '.venv/Scripts/mini-extra.exe'
$datasetSnapshot = Join-Path $env:USERPROFILE '.cache/huggingface/hub/datasets--SWE-bench--SWE-bench_Verified/snapshots/78f471bf655a3137b2e8a75af1501690ec009ec3'
$env:HF_DATASETS_OFFLINE = '1'
$env:HF_DATASETS_CACHE = Join-Path $pilotRepo 'artifacts/hf_datasets_cache'
$env:DOCKER_DEFAULT_PLATFORM = 'linux/amd64'
$env:LITELLM_LOCAL_MODEL_COST_MAP = 'True'
$env:PYTHONIOENCODING = 'utf-8'
$common = @('swebench-single', '--subset', $datasetSnapshot, '--split', 'test', '--instance', 'pytest-dev__pytest-7236', '--model', 'openai/gpt-5.4-mini', '--config', (Join-Path $miniRepo 'src/minisweagent/config/benchmarks/swebench.yaml'), '--config', (Join-Path $pilotRepo 'src/pilot/runner_base_checkout_sanitized.yaml'), '--config', 'agent.step_limit=250', '--cost-limit', '3', '--yolo', '--exit-immediately', '--behavior-checks', (Join-Path $pilotRepo 'src/pilot/behavior_checks.json'))
$tdd = Join-Path $pilotRepo 'src/pilot/skills/test-driven-development'
$sd = Join-Path $pilotRepo 'src/pilot/skills/systematic-debugging'
$runDir = Join-Path $pilotRepo 'artifacts/pilot/extended_runs'
if ($Condition -eq 'preflight') {
    Write-Host 'Setup validated. Select -Condition tdd or -Condition sd_tdd to launch one paid run.'
    foreach ($required in @($runner, $datasetSnapshot, $tdd, $sd)) {
        if (-not (Test-Path -LiteralPath $required)) { throw "Missing path: $required" }
    }
    return
}
$outputPath = Join-Path $runDir "$Condition.traj.json"
$evidencePath = Join-Path $runDir "$Condition.traj.skill_evidence.json"
if ((Test-Path -LiteralPath $outputPath) -or (Test-Path -LiteralPath $evidencePath)) {
    throw "Run artifacts already exist for $Condition; refusing to overwrite."
}
New-Item -ItemType Directory -Force -Path $runDir | Out-Null
if ($Condition -eq 'tdd') {
    & $runner @common --fixed-skill-package $tdd --output $outputPath
} else {
    & $runner @common --fixed-skill-package $sd --additional-skill-package $tdd --output $outputPath
}
if ($LASTEXITCODE -ne 0) { throw "Runner exited with code $LASTEXITCODE" }
