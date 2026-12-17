# Chọn trajectory để thử chuyển miền v0.1 (chốt trước khi chạy parser)

Ngày 04/12/2026. Nguồn kiểm kê: `artifacts/trajectory_transfer_v0.1/inventory.json`. Đã đọc metadata, số message/call và trạng thái ghép ID; chưa dùng kết quả phân loại action để chọn.

## Ba trajectory được chọn

| Run ID dùng cho export | Task / repo | Raw trajectory | Lý do |
| --- | --- | --- | --- |
| `matplotlib_25960_console` | `matplotlib__matplotlib-25960` / `matplotlib` | `artifacts/console/20261105T074022Z-matplotlib-medium-b588c8/trajectory.json` | Repo và dạng lỗi bố cục khác pytest; 7 tool call, 7 observation, có terminal. Dữ liệu nằm ngay trong workspace. |
| `flask_4045_skill` | `pallets__flask-4045` / Flask | `D:/2026.1/GR/tuan 9/mini-swe-agent/runs/paired_lite_20261127/flask_skill.traj.json` | Task về tên blueprint, khác loại lỗi pytest/matplotlib; 9 tool call, 9 observation, có terminal. Thử trường hợp yêu cầu thay đổi hành vi thay vì sửa lỗi có failing repro rõ ràng. |
| `sqlfluff_1625_no_skill` | `sqlfluff__sqlfluff-1625` / SQLFluff | `D:/2026.1/GR/tuan 9/mini-swe-agent/runs/paired_lite_20261127/sqlfluff_no_skill.traj.json` | Repo SQL parser/linter và mô tả false positive khác hai task trên; 14 tool call, 14 observation, có terminal. |

Cả ba dùng mini-SWE-agent 2.4.6, model `openai/gpt-5.4-mini` và `trajectory_format=mini-swe-agent-1.1`; việc đọc lại artifact không tạo API call. Sự đa dạng ở task/repo và dạng workflow, **không phải** ở model hoặc agent.

## Holdout

Không parse hoặc gán phase cho các trajectory còn lại trong lượt này. Trong inventory có 26 file đủ điều kiện audit parser; trừ 2 trajectory pilot `pair_001_retry1` và 3 file được chọn, còn **21 file tương thích** để dành cho đánh giá độc lập sau này. **16 file còn lại** thiếu tool call hoặc terminal nên chỉ giữ làm dữ liệu kiểm tra định dạng/infrastructure. Các file test fixture và cache trong repo mini-SWE-agent ngoài workspace không nằm trong tập kiểm kê này.

## Ghi chú sau khi chốt mẫu

Khi đọi chiếu raw observation, lệnh hoàn tất cuối của cả ba run đều ghi `action was not executed`. Tiêu chí chọn ban đầu chỉ kiểm tra *có observation ghép theo ID* và *có exit*, không xác nhận mọi lệnh đã chạy. Giữ nguyên ba mẫu đã chọn; chi tiết và tác động được ghi trong [báo cáo](trajectory_transfer_report_v0.1.md).
