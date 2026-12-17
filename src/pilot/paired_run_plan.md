# First paired experiment — executed command design

Task: `pytest-dev__pytest-7236` from pinned SWE-bench Verified snapshot `78f471bf655a3137b2e8a75af1501690ec009ec3`. Both arms use `openai/gpt-5.4-mini`, at most 250 iterations and a nominal US$3 cost limit each (US$6 for the pair). The only intended difference is the fixed `systematic-debugging` package in the treatment arm. The original Control attempt under `pair_001/` failed before any API call due console encoding; the researcher approved one retry with `PYTHONIOENCODING=utf-8` under `pair_001_retry1/`. The commands below reflect that completed retry. See `control_startup_incident.md` and `pair_001_report.md`.

Run the setup once in PowerShell:

```powershell
$pilotRepo = 'D:\PROJECT_GIT\agent_skill_selection'
$miniRepo = 'D:\2026.1\GR\tuan 9\mini-swe-agent'
$runner = Join-Path $miniRepo '.venv\Scripts\mini-extra.exe'
$swebenchConfig = Join-Path $miniRepo 'src\minisweagent\config\benchmarks\swebench.yaml'
$checkoutConfig = Join-Path $pilotRepo 'src\pilot\runner_base_checkout_sanitized.yaml'
$checks = Join-Path $pilotRepo 'src\pilot\behavior_checks.json'
$skillPackage = Join-Path $pilotRepo 'src\pilot\skills\systematic-debugging'
$datasetSnapshot = Join-Path $env:USERPROFILE '.cache\huggingface\hub\datasets--SWE-bench--SWE-bench_Verified\snapshots\78f471bf655a3137b2e8a75af1501690ec009ec3'
$runDir = Join-Path $pilotRepo 'artifacts\pilot\pair_001_retry1'
$env:HF_DATASETS_OFFLINE = '1'
$env:HF_DATASETS_CACHE = Join-Path $pilotRepo 'artifacts\hf_datasets_cache'
$env:DOCKER_DEFAULT_PLATFORM = 'linux/amd64'
$env:LITELLM_LOCAL_MODEL_COST_MAP = 'True'
$env:PYTHONIOENCODING = 'utf-8'
New-Item -ItemType Directory -Force -Path $runDir | Out-Null
```

Control, **no skill**:

```powershell
& $runner swebench-single `
  --subset $datasetSnapshot --split test --instance 'pytest-dev__pytest-7236' `
  --model 'openai/gpt-5.4-mini' `
  --config $swebenchConfig --config $checkoutConfig --config 'agent.step_limit=250' `
  --cost-limit 3 --yolo --exit-immediately `
  --behavior-checks $checks `
  --output (Join-Path $runDir 'control.traj.json')
```

Treatment, **Systematic Debugging**:

```powershell
& $runner swebench-single `
  --subset $datasetSnapshot --split test --instance 'pytest-dev__pytest-7236' `
  --model 'openai/gpt-5.4-mini' `
  --config $swebenchConfig --config $checkoutConfig --config 'agent.step_limit=250' `
  --cost-limit 3 --yolo --exit-immediately `
  --behavior-checks $checks --fixed-skill-package $skillPackage `
  --output (Join-Path $runDir 'treatment.traj.json')
```

`-c` options are ordered deliberately: the runner does not load its default config when any `-c` is supplied. The first file supplies the SWE-bench prompt and environment; the second sanitizes Git history and checks base HEAD; the final key-value option fixes the iteration limit. The model and cost limit are explicit on each command. `--behavior-checks` uses the same empty list in both arms so each produces `skill_evidence.json` without adding a behavioral gate; the instruction catalog was coded manually after the run in `pair_001_report.md`. The fixed package is injected only in treatment, while the ordinary agent loop remains in both arms.

Outputs are separate under ignored `artifacts/pilot/pair_001_retry1/`: each trajectory and skill evidence file; treatment additionally saves a package zip. The runner used a fresh Docker container per command. Both submitted patches were evaluated separately with the same pinned SWE-bench evaluator procedure used in preflight. The actual serialized configs and first system messages were inspected before trajectory interpretation. Gold patch files, generated `eval.sh`, and evaluator logs were never mounted into an agent container.

Cost-limit behavior: mini-SWE-agent checks accumulated cost **before** each model call, then adds the completed call's cost. Thus `--cost-limit 3` is a nominal stopping threshold, not a hard billing cap; the last call can push an arm above US$3. The local LiteLLM price map contains the same GPT-5.4 mini token rates as the [OpenAI model page](https://developers.openai.com/api/docs/models/gpt-5.4-mini): US$0.75 per million input tokens and US$4.50 per million output tokens. `LITELLM_LOCAL_MODEL_COST_MAP=True` keeps both arms on the same local cost table and avoids a live price-map update between runs. No automatic retry or budget increase is authorized.
