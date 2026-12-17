# Tái hiện thực nghiệm — hướng dẫn để hiểu và để trình bày lại

Bản riêng tư (`docs/`). Mục tiêu: (1) bạn chạy lại được mọi con số trong báo cáo, (2) hiểu mỗi bước làm gì và vì sao
tin được, (3) có sẵn câu để giải thích với thầy/cô. Lệnh viết cho **cmd**, trong thư mục repo, `.venv` đã activate.

---

## 0. Ý tưởng chung (nói trong 30 giây)

> "Mọi con số đều sinh ra từ một lệnh, trên dữ liệu đã ghim phiên bản, và được kiểm bằng một 'đáp án biết trước'.
> Số nào em tái lập được thì ghi là tái lập; số nào chỉ lấy từ bài báo thì ghi rõ là số công bố."

Ba nguyên tắc giữ cho kết quả đáng tin:

| Nguyên tắc | Làm thế nào | Kiểm ở đâu |
|---|---|---|
| **Ghim mọi thứ** | Dataset theo commit HuggingFace; 4 mô hình theo commit 40 ký tự; snapshot GR1 có sha256 từng tệp | `MODEL_PROFILES`, `MANIFEST.json`, test `TC-BL-ALL-01`, `TC-W07` |
| **Không lộ đáp án** | Selector chỉ thấy mô tả nhiệm vụ + skill. Nhãn nằm riêng (`labels_draft.json`), chỉ bộ chấm đọc | `load_gr1()` từ chối trường lạ; nhãn tách tệp |
| **Có đáp án biết trước** | So với con số đã biết: bài báo, code GR1, phép tính tay | BM25 = bài báo; tầng 1 + cosine = GR1; lõi đồ thị = GR1 (66×5 trường hợp) |

---

## 1. Chuẩn bị (một lần)

```
python -m venv .venv
.venv\Scripts\activate
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -e ".[dev,embed,app]" scikit-learn openpyxl
python -m skill_selection download skillret --split test
```

Mô hình tự tải về lần đầu (mỗi cái ~1,2 GB): Qwen3-Embedding-0.6B, SkillRet-Embedding-0.6B, SkillRouter-Embedding-0.6B,
SkillRouter-Reranker-0.6B. Revision ghim trong `src/skill_selection/encoders/__init__.py` và `rerankers.py`.

**Máy 8 GB RAM:** đóng bớt trình duyệt khi chạy mô hình. Bộ so sánh chạy bfloat16, lô 1 văn bản (đủ cho 41 skill).
Kho lớn (6.006 skill) chạy trên GPU — mục 5.

---

## 2. Bộ GR1 (DS-1): dữ liệu và tầng lọc

| Bước | Lệnh | Ra cái gì | Vì sao tin được |
|---|---|---|---|
| Snapshot | `<GR1 venv>\python.exe scripts\export_gr1_snapshot.py` | `benchmarks/gr1_internal/` (41 skill, 6 nhiệm vụ, cổng, nhãn nháp) | Đọc qua chính đối tượng GR1; chạy lại `validate()` → 6/6; MANIFEST sha256 |
| Kiểm | `python -m pytest -q` | toàn bộ test | sửa 1 byte snapshot → test hỏng (đã thử) |

Câu giải thích: *"Em không chép tay dữ liệu GR1 mà xuất bằng chính code GR1, kèm dấu vân tay sha256; nếu ai sửa,
bộ nạp từ chối."*

Phát hiện đáng kể khi làm bước này: 1/41 skill GR1 (`custom-imported-skill`) là trang HTML tải nhầm.

---

## 3. Giao diện quan sát (tuần 3)

```
python -m skill_selection index gr1
python -m skill_selection select gr1 --seed 0 --ram-mode fixed:8192 --os windows --k 3
streamlit run app/explorer.py
```

- `index`: tính vector (Qwen3) một lần, lưu cache. `select`: chỉ numpy, không mạng, không mô hình.
- **Tái lập:** chạy `select` hai lần → sha256 giống hệt (`9fb97d88…`).
- **Đối chiếu GR1:** `<GR1 venv>\python.exe scripts\check_gr1_cosine_parity.py --encoder st:Qwen/Qwen3-Embedding-0.6B@97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3`
  → đưa cùng vector vào code GR1 → thứ hạng trùng toàn bộ 38 hạng × 6 nhiệm vụ.

Câu giải thích: *"Cách chọn của GR1 được cài lại và chứng minh trùng 100% với code cũ khi dùng cùng vector; vì vậy
mọi cải tiến sau này so trên cùng một nền."*

---

## 4. So sánh baseline trên GR1 (chạy được trên máy)

```
python -m skill_selection compare gr1
```

Ra `artifacts/compare/gr1.json`: thứ hạng đầy đủ + tập chọn của từng phương pháp, chỉ số, kết quả kiểm tra chấp nhận.

| Baseline | Bài báo | Cài như thế nào | Khác bài báo ở đâu |
|---|---|---|---|
| BM25 | SkillRet | Lucene BM25 trên `name \| description \| body` | Không (đã khớp số bài báo trên SkillRet) |
| SkillRet-base | SkillRet | Qwen3-Embedding-0.6B toàn văn | Prompt mặc định của mô hình (bài báo dùng prompt riêng, chưa công bố trong phần chính) |
| SkillRet-FT | SkillRet | mô hình tinh chỉnh `ThakiCloud/SkillRet-Embedding-0.6B` | Như trên; cắt 4096 token (GR1 không văn bản nào vượt) |
| SkillRouter | SkillRouter | Embedding → top-20 → Reranker, **chép nguyên mã mẫu model card** | Không |
| GoS-lite | Graph of Skills | Hạt giống BM25 + Qwen3 (RRF) → PageRank cá nhân hoá có cạnh ngược → gói ≤ 8 skill / 12k ký tự | Đồ thị không dựng bằng LLM mà lấy từ `sub_skills` + việc SKILL.md nhắc tên skill khác |
| SkillReranker-h | SkillReranker | Lõi GR1 (chế độ `full`) đã chuyển sang, đối chiếu trùng 66×5 trường hợp | Bộ phân rã heuristic thay LLM; scorer Qwen3 thay cross-encoder |
| M1 (GR1), M5-h | GR1 / đề xuất | như trên | — |

**Điều kiện chấp nhận** (tự kiểm trên đầu ra thật, sheet *Testcases*, mã `TC-BL-...`): thứ hạng đủ và không trùng;
điểm không tăng; tập chọn hợp lệ; Recall@5 > ngẫu nhiên (chỉ tham khảo, nhãn nháp); cộng kiểm tra riêng
(SkillRouter chỉ xếp lại top-20; PageRank tổng = 1; gói đúng ngân sách; kế hoạch hợp lệ).

**Cách đọc kết quả GR1 cho đúng:** 6 nhiệm vụ, nhãn còn NHÁP, mô tả tiếng Việt → chỉ thấy xu hướng, **không** kết luận
phương pháp nào tốt hơn. Câu giải thích: *"Bộ GR1 nhỏ dùng để kiểm tra cài đặt chạy đúng và quan sát hành vi; kết luận
về chất lượng lấy từ SkillRet (kho lớn, có nhãn)."*

---

## 5. So sánh trên kho lớn SkillRet (DS-5)

| Loại số | Lệnh | Ghi chú |
|---|---|---|
| Tái lập trên máy | `python -m skill_selection run --selector bm25 --k 15` | 51,69 / 59,41 / 44,56 = bài báo |
| Tái lập trong codebase GR1 | (S2 ngày 01/10) | M0-hyb, SkillReranker-h (TF-IDF), M4, M5 |
| Số công bố | `scripts/collect_skillret_reference.py` gom vào `benchmarks/reference/skillret_v1.1_test.json` | ghi Bảng 3/4 bài báo |
| Tái lập trên GPU (tuần 4) | Colab: `python colab_skillret_dense.py --out runs_skillret` → tải thư mục về → `python -m skill_selection eval-run --run runs_skillret\skillret-base.jsonl` | Mốc kiểm: SkillRet-base ≈ 61,94; SkillRet-FT ≈ 81,12; SkillRouter-Emb ≈ 73,54 |

`eval-run` đã được kiểm: đưa vào tệp thứ hạng BM25 → ra đúng 51,69. Vì vậy số từ Colab sẽ được chấm bằng đúng bộ đo này.

Câu giải thích: *"Em tách ba loại số: tái lập trên máy em, tái lập bằng code GR1, và số bài báo công bố. Bảng có cột
'Nguồn số liệu' để không ai nhầm số bài báo là số em chạy."*

---

## 6. Sinh file Excel

```
python scripts\collect_skillret_reference.py
python scripts\build_testcase_workbook.py
```

Ra `doc/testcases/GR2_testcases_baselines.xlsx`. Script tự chạy pytest, rồi điền "Đầu ra thực tế" / "Kết quả" từ bằng
chứng máy ghi. Muốn sửa câu chữ testcase: sửa `doc/testcases/catalog.yaml`, chạy lại script.

---

## 7. Những câu hỏi có thể bị hỏi

| Câu hỏi | Trả lời ngắn |
|---|---|
| "Số này em chạy hay lấy bài báo?" | Xem cột *Nguồn số liệu*. Xanh lá = em chạy; xanh dương = code GR1; vàng = bài báo |
| "Sao GoS không chạy nguyên bản?" | GoS cần LLM dựng đồ thị + API embedding; giai đoạn đầu chạy offline nên em cài bản rút gọn, ghi rõ khác biệt |
| "SkillReranker của em có giống bài báo?" | Cùng công thức (3)–(7) của bài; khác ở bộ phân rã (heuristic) và scorer (embedding thay cross-encoder) |
| "Sao trên GR1 SkillReranker chỉ chọn 1 skill?" | Bộ phân rã heuristic không tách được câu tiếng Việt → 1 bước (TC-W06). Đây là lý do tuần 7 cần bộ phân rã tốt hơn |
| "Chạy lại có ra y hệt không?" | Có: mô hình và dữ liệu ghim, cache vector, `select` giống từng byte, thứ hạng baseline có sha256 trong file |
| "Sao không chạy hết trên máy?" | 8 GB RAM; mã hoá 6.006 skill cần GPU — đã có script Colab và lệnh chấm offline |
