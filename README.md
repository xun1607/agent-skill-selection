# Đánh giá hành vi sử dụng Agent Skills của coding agent

Hiện tượng Task được đánh giá passed trong benchmark dù agent chưa từng tái hiện lỗi. Repository này dùng log thực thi để kiểm tra **agent đã thử gì, có chạy đúng tình huống và có đạt mục tiêu của bước đó hay không**.

Đọc [mục tiêu và kết quả hiện tại](docs/RESEARCH_SCOPE.md) → [quy tắc chấm BR v0.2](docs/pilot/br-protocol-v0.2.md) → [nhật ký 17/12](doc/nhat-ky/2026-12-17.md).

## Cấu trúc codebase

```text
agent_skill_selection/
├── src/
│   ├── skill_selection/
│   │   ├── trajectory/     # Đọc log, trích bằng chứng và chấm BR1–BR2
│   │   ├── registry/       # Quản lý nguồn và phiên bản skill
│   │   ├── datasets/       # Đọc dữ liệu skill cục bộ
│   │   ├── console/        # Backend cho giao diện React
│   │   └── cli.py          # Lệnh kiểm tra và chấm offline
│   └── pilot/              # Chạy thực nghiệm và lưu phiên bản skill dùng trong pilot
├── scripts/                # Chuẩn bị bằng chứng, chạy checker và verifier
├── config/                 # Cấu hình và thông tin phiên bản công cụ
├── artifacts/              # Log, bằng chứng và kết quả cục bộ, Git bỏ qua
├── docs/
│   ├── RESEARCH_SCOPE.md   # Mục tiêu, kết quả và bước tiếp theo
│   ├── pilot/              # Protocol, phiếu review và bảng so sánh
│   └── registry/           # Tài liệu registry và các bản Behavioral Contract
├── doc/nhat-ky/            # Ghi chú nghiên cứu theo ngày
├── frontend/               # Giao diện React
├── app/                    # Giao diện Streamlit
├── tests/                  # Kiểm thử cho code đang dùng
└── archive/                # Code, test và tài liệu nghiên cứu cũ
```

Đây là các thư mục chính. Để xem kết quả pilot, bắt đầu ở [docs/pilot](docs/pilot/). Để sửa cách chấm, bắt đầu ở [trajectory](src/skill_selection/trajectory/).

### Vì sao có `archive/`?

Một số file cũ đã được chuyển vào thư mục này để giữ lại lịch sử nghiên cứu. Ví dụ, `app/explorer.py` hiện ở [archive/app/explorer.py](archive/app/explorer.py). Với file vẫn dùng như `README.md`, bản ở thư mục gốc mô tả hướng hiện tại, còn [archive/README.md](archive/README.md) giữ nội dung trước refactor.

CLI và bộ test mặc định dùng code bên ngoài `archive/`. Phần lưu trữ gồm Skill Selection, CSV/Harbor và các báo cáo cũ. Các file này có thể phụ thuộc vào môi trường, dữ liệu và đường dẫn cũ. Khi xem lại kết quả, hãy đối chiếu phiên bản protocol và prompt tại thời điểm chạy.

## Xem kết quả offline

Từ thư mục gốc, với môi trường Python hiện có, chạy hai lệnh sau. Mỗi dòng là một trajectory. BR1 (behavioral requirements) xét tái hiện trước sửa, BR2 xét kiểm chứng sau sửa. Mỗi cột hiển thị L1 / L2 / L3. Các lệnh này không gọi model hay chạy lại câu lệnh trong log.

```powershell
.venv/Scripts/python.exe scripts/check_br_protocol.py artifacts/pilot/br-evidence-v01
.venv/Scripts/python.exe scripts/check_br_protocol.py artifacts/pilot/br-transfer-v02
```

- P1–P4 là bốn điều kiện trên pytest. Xem [phiếu review](docs/pilot/manual-evaluation-v0.1.md) và [so sánh ba bên](docs/pilot/br-comparison-v0.1.md).
- P5–P8 là hai cặp Flask và SQLFluff. Xem [bảng cùng dẫn chứng](docs/pilot/br-protocol-v0.2.md).
- Thêm `--preflight-only` để kiểm tra bundle và prompt. Thêm `--checker-output <file-mới.json>` để lưu kết quả kèm lý do. CLI chỉ ghi vào file mới.
- `scripts/run_semantic_bundle.py` là lệnh **có thể gửi log tới API và tính phí**. Dùng `--dry-run` khi chỉ cần tạo prompt.

## Cài và kiểm tra

Python 3.10+ với `python -m pip install -e ".[dev]"`. Sau khi cài, `python -m skill_selection <thư-mục-bundle>` và `skill-selection <thư-mục-bundle>` gọi cùng CLI offline như script trên. Các lệnh retrieval lịch sử đã chuyển vào [archive](archive/).

```powershell
.venv/Scripts/python.exe -m pytest -q
```

Bản clone chỉ có code chưa đủ để tái tạo toàn bộ pilot. Git bỏ qua `artifacts/` và `data/`. Một số test cần snapshot, cấu hình và log cục bộ. Test AgentRx cần checkout `vendor/AgentRx` khớp [source lock](config/agentrx_source_lock.json). Bốn log gốc P5–P8 nằm ngoài repo, xem [hướng dẫn trích xuất](docs/pilot/br-protocol-v0.2.md).

## Tìm code ở đâu?

| Công việc                                           | Vị trí                                                                                                                           |
| --------------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------- |
| Kiểm tra input, các câu hỏi và định nghĩa theo task | [br_protocol.py](src/skill_selection/trajectory/br_protocol.py)                                                                  |
| Xác định hành động và đọc output                    | [canonical.py](src/skill_selection/trajectory/canonical.py), [evidence.py](src/skill_selection/trajectory/evidence.py)           |
| Chấm bằng luật                                      | [br_checker.py](src/skill_selection/trajectory/br_checker.py), [br_scenarios.py](src/skill_selection/trajectory/br_scenarios.py) |
| Tạo prompt và kiểm tra phản hồi                     | [semantic.py](src/skill_selection/trajectory/semantic.py)                                                                        |
| Runner, skill đóng băng và annotation               | [src/pilot](src/pilot/)                                                                                                          |
| Quản lý nguồn skill                                 | [registry](src/skill_selection/registry/), [cấu hình](config/registry/)                                                          |

## Giao diện

- React cần các dependency của `frontend/`. Chạy `powershell -ExecutionPolicy Bypass -File .\scripts\start_console_ui.ps1`. Mở URL Vite in ra, API cục bộ ở `127.0.0.1:8765`. Trong Experiment History, chọn Pilot pair 001 để xem log và annotation. Các tab lịch sử dùng dữ liệu pilot cũ.
- Streamlit cần extra `app`. Chạy `streamlit run app/control_panel.py` để xem Registry và SWE-bench. Launch agent có thể phát sinh chi phí, evaluator cần Docker. Xem [tài liệu console](docs/registry/experiment-console.md).
