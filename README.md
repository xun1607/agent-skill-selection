# agent_skill_selection

Framework thực nghiệm cho bài toán **chọn skill theo ngữ cảnh** (context-aware skill selection) của LLM agent.
Phần lõi là benchmark truy xuất: catalog skill + query + nhãn relevance → selector → evaluator. Agent chỉ là adapter
tùy chọn để kiểm chứng end-to-end (chưa có).

Tiếp nối đồ án GR1. Thuật toán mới (Graph base task decomposition, Thompson Sampling)

Khung schema GR2 và công cụ nhập skill theo commit từ Superpowers/Anthropic:
[hướng dẫn](docs/registry/README.md), [kế hoạch file](docs/registry/implementation-plan.md).
Phần này tạo inventory cần duyệt; adapter agent E2E chưa được triển khai.

## Cấu trúc

```
src/skill_selection/            BACKEND
  schemas.py        SkillRecord, QueryRecord, Qrels, SelectionResult
  datasets/         skillret.py (SkillRet, ghim revision), local_skills.py (thư mục SKILL.md), gr1.py (snapshot GR1)
  filters/          constraint.py (tầng 1: OS / RAM / blacklist, có lý do loại)
  encoders/         Qwen3-Embedding (local, ghim revision), OpenAI; cache trên đĩa; chỉ nạp khi cần
  selectors/        base.py (fit / select / update), random_selector.py, bm25.py, dense.py (cosine)
  evaluation/       metrics.py (nDCG, Recall, Precision, MAP, Completeness; ngữ nghĩa trec_eval)
  experiments/      runner.py (chạy offline, ghi artifact)
  explorer.py       tính sẵn index và kết quả chọn cho giao diện
  reporting/        markdown.py
  cli.py
app/explorer.py                 FRONTEND (Streamlit), chỉ đọc JSON đã tính sẵn
benchmarks/gr1_internal/        snapshot bộ GR1 (41 skill, 6 nhiệm vụ, cổng kiểm định), kiểm sha256
scripts/                        export snapshot GR1, kiểm tra trùng khớp với GR1 (chạy bằng venv GR1)
tests/              unit/, integration/
doc/                nhật ký công việc theo ngày / tuần
data/               raw/ (tải về), processed/ -- không commit
artifacts/          runs/, reports/, explorer/, cache/ -- không commit
```

Nguyên tắc: lõi retrieval không import LangChain/LangGraph/sandbox/API client; selector không bao giờ thấy nhãn
(chỉ evaluator đọc qrels); mọi dataset tải về được ghim theo commit.

## Chạy

Không cần cài đặt, chỉ cần `numpy`, `scipy`, `pyyaml` (và `pytest` để chạy test):

```bash
cd D:/PROJECT_GIT/agent_skill_selection
export PYTHONPATH=src            # PowerShell: $env:PYTHONPATH = "src"
python -m pytest -q

python -m skill_selection download skillret --split test                  # v1.1 (mặc định)
python -m skill_selection --revision v1.0 download skillret --split test  # v1.0 (bản của bài báo)
python -m skill_selection stats skillret --split test
python -m skill_selection run --selector bm25 --k 15
python -m skill_selection --revision v1.0 run --selector bm25 --k 15      # so với số của bài báo
python -m skill_selection catalog --path <thư mục skills> --out data/processed/gr1_skills.jsonl --source gr1
```

Hoặc cài dạng editable: `pip install -e ".[dev]"`, sau đó dùng lệnh `skill-selection ...`.

## Local experiment console

### React pilot research view

The React/Vite console reads the completed `pair_001_retry1` pilot through the local Python API. It groups Control and Treatment in **Experiment History** and provides Overview, manual Phase Analysis, manual Skill Adherence, Trajectory Viewer, and Artifacts tabs. No model call is made to inspect this pilot.

```powershell
Set-Location 'D:\PROJECT_GIT\agent_skill_selection'
powershell -ExecutionPolicy Bypass -File .\scripts\start_console_ui.ps1
```

Open the Vite URL printed by the command (usually `http://127.0.0.1:5173/`; Vite may choose another port if it is occupied). The API listens on `127.0.0.1:8765`; `http://127.0.0.1:8765/api/health` should return a JSON health response. A 502 in History means the Vite proxy cannot reach that API. Starting the React dev server alone does not start the API.

For the pilot video: open **Experiment History** → **Pilot pair 001** → compare Overview → click Control/Treatment phases → open linked trajectory messages → filter Skill Adherence and open evidence → inspect system message `[0]` and Artifacts. New Experiment shows the retained pilot configuration as a review flow; opening that pilot does not launch another run. The separate local launch adapter currently supports one No Skill run at a time; Fixed Skill launch and new paired runs are disabled in the UI.

The pilot reader is read-only over `artifacts/pilot/pair_001_retry1/`; manual phase and instruction annotations are stored separately in `src/pilot/annotations/pair_001_retry1.json`. They are explicitly preliminary, and Control instruction adherence has not been assessed. Artifact JSON/text downloads are redacted by the API. The retained skill ZIP is available as-is.

### Streamlit console

The Streamlit console provides a read-only view of the pinned skill inventory and a two-stage runner for the curated
SWE-bench tasks. Stage 1 runs mini-SWE-agent and can incur model API cost. Stage 2 converts a submitted trajectory to
a prediction, runs the local Docker evaluator, and shows the report and `test_output.txt` tail.

```powershell
$env:MINI_SWE_AGENT_ROOT = 'D:\path\to\mini-swe-agent'
& '.\.venv\Scripts\streamlit.exe' run app/control_panel.py
```

The UI only offers tasks from `config/console/tasks.yaml`; it does not accept arbitrary shell commands. Run artifacts
are written under the ignored `artifacts/console/` directory. See
[`docs/registry/experiment-console.md`](docs/registry/experiment-console.md) for the state model and safety limits.

## Giao diện Explorer (bộ GR1)

Cài một lần (Windows cmd, trong thư mục repo):

```bat
python -m venv .venv
.venv\Scripts\activate
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -e ".[dev,embed,app]"
```

Tính sẵn (lần đầu tải Qwen3-Embedding-0.6B khoảng 1.2 GB; các lần sau chạy offline, không gọi API):

```bat
python -m skill_selection index gr1
python -m skill_selection select gr1 --seed 0 --ram-mode fixed:8192 --os windows --k 3
streamlit run app/explorer.py
```

Ba khu vực: nhiệm vụ (kèm trạng thái cổng kiểm định), thư viện skill (tìm kiếm, xem SKILL.md), kết quả chọn
(hạng, điểm cosine, bị loại ở tầng 1 và lý do, 3 skill được chọn). Giao diện chỉ đọc
`artifacts/explorer/skill_index.json` và `selection_cache.json`; `select` chạy lại cho tệp giống hệt từng byte.

## Kết quả baseline (SkillRet test, %)

| Phiên bản | Selector                | NDCG@10 | Recall@10 | Completeness@10 |
| --------- | ----------------------- | ------: | --------: | --------------: |
| v1.0      | BM25 (bài báo, Table 3) |   48.86 |     56.55 |           41.09 |
| v1.0      | BM25 (repo này)         |   48.86 |     56.55 |           41.08 |
| v1.1      | BM25 (repo này)         |   51.69 |     59.41 |           44.56 |
| v1.1      | Random                  |    0.12 |      0.20 |            0.09 |
