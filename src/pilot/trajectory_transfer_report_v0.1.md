# Thử chuyển Canonical Action Parser v0.1 sang trajectory cũ

Ngày 04/12/2026. Đây là phân tích lại artifact có sẵn; không chạy agent, Docker, evaluator hay model API. Parser và guideline được giữ nguyên. Chỉ tạo inventory, canonical export, audit và annotation thử nghiệm. Mọi chỉ số dưới đây là **chỉ số parser/trajectory**, không phải kết quả SWE-bench.

## Dữ liệu và cách chọn

[Inventory đầy đủ](../../artifacts/trajectory_transfer_v0.1/inventory.json) ghi từng file, SHA-256, task/repo, agent/model/format, số message/call, trạng thái ghép observation và trạng thái kết thúc. Phạm vi: 42 trajectory (19 trong workspace, 23 ở repo mini-SWE-agent cũ); tất cả có nhãn format `mini-swe-agent-1.1` và agent mini-SWE-agent. Có 30 run dùng `openai/gpt-5.4-mini`, 8 dùng `openai/fake`, 4 là deterministic replay. Số message từ 2 đến 52, tool call từ 0 đến 24. Repo suy ra được gồm Django (8), Marshmallow (9), Matplotlib (7), pytest (3), Flask/Pallets (2), SQLFluff (2); 11 record thiếu repo chuẩn trong metadata (gồm task/POC tùy chỉnh), không tự suy đoán từ tên file.

**26/42** file đủ điều kiện *audit cấu trúc*: có task text, ít nhất một tool call, call ghép duy nhất với observation theo ID, và exit. **16/42** còn lại thiếu call hoặc exit/điều kiện trên. Điều kiện cấu trúc này **không** khẳng định mọi command đã thực thi. Inventory bổ sung `tool_observation_not_executed`; 23/42 file có ít nhất một observation ghi `action was not executed` (23 call). Trường `agent`/`model` trong inventory lấy từ metadata/config đã lưu, không xác minh lại network provenance.

[Quyết định chọn mẫu trước khi chạy parser](trajectory_transfer_selection_v0.1.md):

| Run | Task/repo | Message / call | Vì sao chọn |
| --- | --- | ---: | --- |
| `matplotlib_25960_console` | `matplotlib__matplotlib-25960` / Matplotlib | 16 / 7 | Lỗi layout, repo khác pilot pytest; bản raw nằm trong workspace. |
| `flask_4045_skill` | `pallets__flask-4045` / Flask | 19 / 9 | Yêu cầu kiểm tra tên blueprint chứa dấu chấm; thử ranh giới giữa sửa bug và thay đổi hành vi. |
| `sqlfluff_1625_no_skill` | `sqlfluff__sqlfluff-1625` / SQLFluff | 31 / 14 | Lỗi linter SQL và các script Python chẩn đoán, khác hai dạng trên. |

Cả ba cùng mini-SWE-agent 2.4.6, model `openai/gpt-5.4-mini`, format `mini-swe-agent-1.1`; đa dạng ở **task/repo/workflow**, chưa đa dạng ở agent/model. Trong 26 file đủ điều kiện cấu trúc, trừ 2 pilot và 3 file đã chọn, **21 file còn lại giữ làm ứng viên đánh giá độc lập**; 16 file chưa đủ điều kiện giữ làm mẫu kiểm tra parser/infrastructure. Không gán nhãn hay parse các file holdout trong lần này.

## Kết quả parser nguyên trạng

Chạy CLI [`scripts/parse_canonical_actions.py`](../../scripts/parse_canonical_actions.py) trên ba raw file theo [selection](trajectory_transfer_selection_v0.1.md), rồi CLI [`scripts/audit_canonical_actions.py`](../../scripts/audit_canonical_actions.py) để tạo [bảng 30 event](../../artifacts/trajectory_transfer_v0.1/audit.md). SHA-256 parser [`canonical.py`](../skill_selection/trajectory/canonical.py) tại lúc chạy: `262f89774aef95e35acc5b5b395a689bbbe5c28bc46031fa5cefb37718ae1029`. Raw SHA-256 nằm trong từng export và inventory, cho phép đối chiếu nguồn. Kiểm tra đơn vị parser/audit: `python -m pytest tests/unit/test_canonical_actions.py tests/unit/test_audit_canonical_actions.py -q` → **13 passed**; JSON annotation, event ID và raw SHA cũng được kiểm tra khớp.

| Run / canonical export | Ghép call | Primary operation (số event) | Unknown primary / thành phần | Other primary | Compound | Missing / ambiguous / observation tái dùng |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| [Matplotlib](../../artifacts/trajectory_transfer_v0.1/matplotlib_25960_console.actions.json) | 7/7 | READ 3, SEARCH 1, MUTATE 1, GIT INSPECT 1, OTHER 1 | 0 / 0 | 1 | 2 | 0 / 0 / 0 |
| [Flask](../../artifacts/trajectory_transfer_v0.1/flask_4045_skill.actions.json) | 9/9 | READ 3, SEARCH 1, EXPLORE 1, MUTATE 1, GIT INSPECT 2, OTHER 1 | 0 / 0 | 1 | 3 | 0 / 0 / 0 |
| [SQLFluff](../../artifacts/trajectory_transfer_v0.1/sqlfluff_1625_no_skill.actions.json) | 14/14 | READ 3, SEARCH 1, EXPLORE 1, MUTATE 1, GIT INSPECT 2, OTHER 6 | 0 / 6 | 6 | 4 | 0 / 0 / 0 |

`READ`, `SEARCH`, `MUTATE`, `GIT INSPECT`, `EXPLORE` trong bảng là viết tắt tên operation đầy đủ ở export. Tổng: **30/30 call có đúng một observation**, 0 missing/ambiguous, 0 observation tái dùng, **9 compound**, **8 OTHER primary**, **6 UNKNOWN thành phần trong 1 event**. Nếu chỉ xem primary operation sẽ bỏ sót sáu UNKNOWN này. Cả ba lệnh hoàn tất cuối cùng đều có observation `action was not executed`; vì vậy `paired` và `execution_status=observed` của parser chỉ nói rằng *có message observation*, không chứng minh lệnh chạy. Exit `Submitted` vẫn có patch; đây không phải bằng chứng evaluator resolved.

### Các chỗ cần đọc raw trước khi tin nhãn

- SQLFluff `:10:0`: Python heredoc kết thúc bằng `PY | sed ...` sai cú pháp; tool m[11] báo `SyntaxError`. Parser tách thân Python thành 6 `UNKNOWN` và `sed` thành `READ_FILE`. Không phải sáu hành động shell độc lập đã chạy. Đây là lỗi/giới hạn phân tách command có heredoc, đồng thời một attempt chẩn đoán thất bại.
- SQLFluff `:2:1`: `find ... | sed -n ...` được ghi `EXPLORE_REPOSITORY → READ_FILE`, nhưng `sed` lọc danh sách path từ `find`, không đọc file source. Tương tự các lệnh `git diff > patch.txt | sed` ở Matplotlib `:11:0`, Flask `:13:0`, SQLFluff `:22:0`/`:25:0`: `READ_FILE` ở đây là đọc artifact patch, không phải đọc source.
- Flask `:8:0`: một call chứa Python ghi source **rồi** Python kiểm tra `Blueprint('a.b')`; parser ghi `MUTATE_FILE → OTHER_OPERATION`, trong khi raw m[9] in `AssertionError Blueprint names should not contain dots`. Nếu chỉ dùng primary action sẽ mất bước Verification trong cùng call.
- SQLFluff `:7:0`, `:7:1`, `:12:0`, `:14:0`, `:16:0` và `:20:0`: sáu `OTHER_OPERATION` là các script `Linter` phục vụ chẩn đoán/kiểm tra, không có operation chuyên biệt cho probe Python. Kết quả m[21] sau sửa vẫn in `L031` với một số câu SQL; không thể từ diff hay exit kết luận fix đúng.
- Cả ba final calls (`matplotlib :13:0`, `flask :16:0`, `sqlfluff :28:0`) có observation m[14]/m[17]/m[29] ghi `action was not executed`, returncode `-1`. Parser ghi `observed`, vì API phân biệt observation có mặt chứ chưa phân biệt lệnh được thực thi. Trong bảng phase cần `observed_not_executed`.

## Annotation phase thử nghiệm trên Flask

[Bản đề xuất có AI hỗ trợ, 9 tool event + 1 hypothesis span + terminal](annotations/flask_4045_skill_trial_ai_assisted_v0.1.json) kết hợp canonical export với [raw Flask](<D:/2026.1/GR/tuan 9/mini-swe-agent/runs/paired_lite_20261127/flask_skill.traj.json>) và [guideline](semantic_phase_annotation_guideline_v0.1.md). **Chưa phải ground truth, chưa được người review, không phải đầu ra automatic classifier.**

Luồng quan sát được: tìm/đọc source (Investigation, m[2], m[4]); m[8] nêu giả thuyết `Blueprint.__init__` thiếu kiểm tra tên chứa dấu chấm (RCA, `proposed_untested`); cùng call m[8] sửa source rồi chạy probe sau sửa (Implementation → Verification, m[9] in AssertionError); m[10] tạo blueprint thường và xem diff (Verification, m[11] in `simple`, m[12] có một dòng thêm); m[13] chuẩn bị patch (Submission); m[16] ra lệnh hoàn tất nhưng **không thực thi** ở m[17], sau đó exit m[18] có patch. Không có reproduction trước sửa hay test suite chính thức, nên không tự điền Reproduction và không coi hypothesis đã được xác nhận. Annotation có evidence theo message index và outcome tách khỏi phase.

## Kết luận phạm vi và checkpoint

Sáu phase hiện tại **có vẻ đủ để mô tả sơ bộ mục đích chính** trong các đoạn đã đọc: đọc/định vị, giả thuyết, probe, sửa, kiểm tra, nộp. Mới annotation chi tiết một trajectory, nên chưa đủ dữ liệu để kết luận taxonomy bao phủ mọi task hoặc đo chất lượng fix. Các edge case mới cần xử lý trước khi tự động hóa: lệnh cuối không thực thi dù có observation; Python heredoc sai cú pháp làm parser sinh UNKNOWN giả; probe Python bị gom vào OTHER; một call chứa Implementation → Verification; đọc artifact patch bị lẫn với đọc source; task kiểu Flask có thể không có pre-edit reproduction. Giữ parser v0.1 làm baseline; checkpoint tiếp theo là người review [annotation thử nghiệm](annotations/flask_4045_skill_trial_ai_assisted_v0.1.json) và 30 dòng [audit](../../artifacts/trajectory_transfer_v0.1/audit.md), rồi quyết định có cần v0.2 về heredoc, execution status và loại probe hay không. Chưa dùng các file holdout để sửa rule.
