# Giao thức đánh giá (bản khung, v0.1 — 2026-09-30)

Tài liệu này chốt *cái gì được đo và đo thế nào*, trước khi so sánh thuật toán. Mục đánh dấu **TODO** là việc còn mở.

## 1. Bài toán

- **Query**: yêu cầu công việc + context được phép quan sát *tại thời điểm chọn skill*.
- **Selector**: nhận query và catalog, trả về danh sách skill có thứ tự (có thể kèm số lượng tự chọn — adaptive-k).
- Giai đoạn đầu: chọn skill **một lần trước khi agent chạy**. Chọn lại theo từng bước là mở rộng sau.
- **Tool** (đọc file, chạy test...) khác **skill** (quy trình/hướng dẫn cho một loại công việc, có thể dùng nhiều tool).

## 2. Dữ liệu

| Dataset | Vai trò | Ghi chú |
|---|---|---|
| SkillRet v1.1 (`6583d7d`) | Benchmark chính cho retrieval quy mô lớn | 6,006 skill, 4,392 query, 7,187 qrels nhị phân. v1.1 lọc bỏ skill gần trùng nghĩa khỏi tập test |
| SkillRet v1.0 (`3d0be4d`) | So sánh với số liệu đã công bố | 6,660 skill, 4,997 query, 8,347 qrels. Điểm số v1.0 và v1.1 **không so trực tiếp được** |
| Catalog GR1 (39 SKILL.md) | Miền SWE nội bộ | Chưa có query/nhãn đã duyệt; `oracle_labels.json` cũ chỉ là nhãn nháp |

Đặc điểm cần nhớ của SkillRet:
- Query do LLM sinh (test: Claude Opus 4.6; train: Qwen3.5-122B-A10B) → kết luận là về retrieval trên query tổng hợp, chưa phải agent thật.
- Pool skill train và test **tách rời**: phương pháp học theo từng skill (Beta-TS mỗi skill một phân phối) không chuyển được từ train sang test; chỉ phương pháp dựa trên feature mới chuyển được.
- Mỗi query cần 1–3 skill (v1.1: 2143 / 1703 / 546 query) → phù hợp để đánh giá adaptive-k và Completeness@k.
- Mỗi query một nhóm (`original_id` không lặp), nên chưa có vấn đề paraphrase rò rỉ giữa các split.

## 3. Biểu diễn skill

Văn bản truy xuất = `name | description | body` (body = `skill_md`; rỗng thì dùng description), giống evaluation tham chiếu của SkillRet. Cách biểu diễn khác (chỉ metadata, cắt ngắn body, trạng thái tiền/hậu điều kiện) phải được báo cáo như một biến thể riêng.

## 4. Chống rò rỉ nhãn

- Selector chỉ nhận `SkillRecord` và `QueryRecord`. `QueryRecord` **không** chứa: `skill_ids`, `skill_names`, `k` (số skill vàng — lộ đáp án cho adaptive-k). Có test kiểm tra (`tests/unit/test_datasets.py`).
- Chỉ evaluator đọc qrels.
- Thuật toán không được dùng gold artifact (gold patch, file đích) lúc chọn skill. `task_graph.py` ở GR1 đang vi phạm điểm này và phải sửa khi chuyển sang.
- Tuning và chọn thuật toán trên train/dev; tập test chỉ chạy cấu hình đã khóa. **TODO**: chốt dev split (tách từ SkillRet train theo `original_id`).

## 5. Metric

Ngữ nghĩa trec_eval (như `pytrec_eval` mà SkillRet dùng), k ∈ {5, 10, 15}:

| Metric | Định nghĩa |
|---|---|
| NDCG@k | gain = relevance, discount log2(rank+1), ideal từ qrels |
| Recall@k | số skill relevant trong top k / tổng relevant |
| Precision@k | số relevant trong top k / k (chia k kể cả khi trả về ít hơn k) |
| MAP@k | tổng precision tại các vị trí relevant trong top k / tổng relevant |
| Completeness@k | 1 nếu **mọi** skill relevant nằm trong top k |
| n_selected | số skill trả về (ngân sách) |

- Query không có skill relevant: bỏ qua và đếm, không tính điểm.
- Query có trong qrels nhưng selector không trả gì: điểm 0.
- Đã kiểm chứng: BM25 của repo trên v1.0 khớp Table 3 của bài báo đến ±0.02 điểm.

## 6. Chế độ so sánh

1. **Cùng k**: so chất lượng xếp hạng (bảng trên).
2. **Cùng ngân sách**: **TODO** — đo tổng token của skill được cấp, vẽ đường chất lượng–chi phí; bắt buộc khi so adaptive-k (Graph) với top-k cố định. Với phương pháp có bước tiền xử lý bằng LLM (Graph), báo cáo tách chi phí tiền xử lý và chi phí mỗi query; nếu chỉ xử lý top-M ứng viên thì báo cả Recall@M của bước lấy ứng viên.
3. Báo cáo kết quả theo từng query (`per_query.csv`) để làm paired test / bootstrap. **TODO**: thêm khoảng tin cậy.

## 7. Học online (Thompson Sampling / LinTS)

Thiết kế chi tiết (giao diện `OnlineSelector`, `Interaction`, `Feedback`, ba chế độ chạy, định nghĩa regret): xem [design.md](design.md), mục 3–7. Tóm tắt các quy tắc đánh giá:

- Có ba chế độ: `retrieval` (held-out, không cập nhật bằng nhãn test), `online_simulation` (chọn → feedback → **đánh giá trước khi cập nhật** → update), `e2e`. Kết quả held-out và kết quả thích nghi theo luồng được **báo cáo ở hai bảng riêng**.
- Feedback lấy từ nhãn relevance thì kết luận là *học chọn theo relevance*, không phải xác suất agent thực hiện thành công.
- Regret chỉ báo cáo khi r* xác định được trên cùng tập ứng viên và cùng ngân sách: trong mô phỏng (synthetic, relevance). Log thực thi của chính sách tất định **không** cho regret không chệch.
- Reward chính dự kiến trên SkillRet: semi-bandit, r = số skill relevant trong tập chọn, r* = min(k, |relevant ∩ candidates|). Reward phụ: Completeness.
- Cách chia credit khi chỉ có feedback cấp tập (task thành công hay không) là một cấu hình có tên, phải ghi trong manifest của run.
- Nếu feedback lấy từ log thực thi thì lịch sử dùng để học phải tách khỏi tập test.
- Hiện code v0.1 vẫn để `update()` trong `Selector`; sẽ tách thành `OnlineSelector` ở tuần 3.

## 8. Tái lập

- Dataset ghim theo commit trên Hugging Face (`--revision v1.0 | v1.1 | <hash>`).
- Mỗi run ghi `artifacts/runs/<dataset>-<rev>-<split>_<selector>_<hash cấu hình>/` gồm `manifest.json`, `run.jsonl`, `per_query.csv`, `metrics.json`, `report.md`. Cùng cấu hình thì ghi đè cùng thư mục.
- Tie-break ổn định: điểm bằng nhau giữ thứ tự catalog; Random seed theo (seed, query id).
