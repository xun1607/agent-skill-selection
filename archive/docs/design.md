# Định hướng thiết kế v0.2 (30/09/2026)

Bản này ghi lại các quyết định sau vòng góp ý thứ hai, tổng hợp đề án ChatGPT v2 và nhận xét của Claude. Code hiện tại (v0.1) **chưa** làm theo các quyết định dưới đây; mục 7 là thứ tự chuyển đổi.

## 1. Trọng tâm nghiên cứu

| Vai trò | Phương pháp |
|---|---|
| **Hướng chính 1: cấu trúc** | Graph: phân rã task thành trạng thái, skill thành precondition → effect, chọn theo từng stage (ý tưởng SkillReranker, arXiv 2607.06283, đổi sang miền SE) |
| **Hướng chính 2: học từ feedback** | Beta-TS (bản GR1) và **LinTS** (Thompson Sampling tuyến tính trên feature dùng chung) |
| Kết hợp | Graph + LinTS |
| Đối chứng | Random, BM25, dense, hybrid, MMR, cross-encoder rerank, "model tự chọn" (LLM-as-selector, kiểu Claude Code) |

Cả hai hướng chính đều là **giả thuyết cần kiểm tra**: dataset lớn là nơi kiểm tra, không phải đảm bảo chúng thắng.

## 2. Ba tầng dữ liệu

| Dataset | Vai trò | Không dùng để |
|---|---|---|
| SkillRet (ghim revision; chính v1.1, đối chiếu v1.0) | Retrieval quy mô lớn; mô phỏng học online từ relevance | Kết luận về thực thi thật. SkillRet có nhãn relevance, không có nhãn "đường đi thực thi đúng" |
| `se_skills_v1` (tự gán nhãn theo rubric 0/1/2) | Đánh giá chuyên sâu miền SE: contract của skill, context, khả năng phối hợp; kiểm chứng riêng cho Graph | Đại diện cho quy mô lớn. Pilot 60 query chỉ để kiểm tra rubric và pipeline |
| Tập E2E nhỏ (sửa lỗi) | Kiểm chứng chọn skill tốt hơn thì thực thi tốt hơn | Tính regret |

Quy mô SkillRet: query test được đánh giá trên **corpus test** (v1.1 có 6,006 skill), không phải 16k. Con số 16k là tổng hai split. Pool skill train và test tách rời.

## 3. Giao diện selector (thay `Selector` hiện tại)

```python
class Selector:                                   # tĩnh: baseline, Graph
    def fit(self, catalog, train=None): ...       # đánh chỉ mục, huấn luyện, warm-start
    def select(self, query, budget, candidates=None, rng=None) -> SelectionResult: ...

class OnlineSelector(Selector):                   # Beta-TS, LinTS, Graph + LinTS
    def update(self, interaction, feedback): ...
    def state_dict(self) -> dict: ...             # checkpoint / resume luồng
    def load_state_dict(self, state): ...
```

- `candidates`: giới hạn tập ứng viên, cho pipeline hai tầng (lấy top-M rồi Graph/rerank). `None` nghĩa là toàn catalog.
- `Budget`: `max_skills` (k), `max_tokens` (tùy chọn), `adaptive` (được tự chọn số lượng hay không).
- `rng` do runner truyền vào, suy ra từ seed của luồng. Selector offline vẫn phải cho kết quả tất định theo (seed, query id).
- Baseline tĩnh không cần `update()`.

## 4. Interaction và Feedback

```text
Interaction: step t, query_id, candidate_ids, selected_ids (có thứ tự), scores,
             propensities (tùy chọn: xác suất chọn, để sau này đánh giá off-policy)
Feedback:    source       ∈ {relevance, synthetic, execution}
             granularity  ∈ {per_skill, set}
             per_skill    {skill_id: reward}, chỉ cho các skill thực sự quan sát được
             set_reward   float | None   (ví dụ: task thành công = 1)
             observed_ids skill nào có feedback
             delay        số bước trễ (0 = ngay); feedback có thể thiếu
```

- **Không được** hiểu "task thành công" là mọi skill được chọn đều tốt. Cách chia credit từ `set_reward` cho từng skill là **một cấu hình thử nghiệm có tên** (`none`, `uniform`, `invoked_only`, `graph_stage`), không phải mặc định ngầm.
- Hướng Graph cung cấp một cách chia credit tự nhiên: mỗi stage chọn một skill, reward của stage thuộc về skill đó (`graph_stage`).

## 5. Ba chế độ chạy

| Chế độ | Luồng | Đo | Ghi chú |
|---|---|---|---|
| `retrieval` (held-out) | Chọn trên từng query, **không cập nhật** bằng nhãn test | nDCG, Recall, Completeness, chi phí | Đã có (v0.1) |
| `online_simulation` | Chọn → environment trả feedback được phép → **đánh giá trước khi cập nhật** → `update()` → query tiếp theo | Reward tích lũy, đường học, regret (khi xác định được), độ nhạy theo thứ tự query | Chạy hoàn toàn offline; "online" là học tuần tự |
| `e2e` | Chọn → agent thực hiện → chấm | Tỉ lệ thành công, token, chi phí | Sau cùng |

- Kết quả held-out và kết quả thích nghi theo luồng là **hai protocol khác nhau**, báo cáo ở hai bảng riêng.
- Environment: `SyntheticEnvironment` (θ đã biết, regret chính xác; chuyển từ `sim_ts_mechanism.py`), `RelevanceEnvironment` (SkillRet), `ExecutionEnvironment` (E2E).

## 6. Regret: chỉ báo cáo khi định nghĩa được

- Công thức: R_T = Σ_t [ r*(q_t) − r(q_t, A_t) ], trong đó r* là reward tốt nhất trên **cùng tập ứng viên và cùng ngân sách**.
- **Đề xuất reward chính trên SkillRet:** semi-bandit, nhận feedback cho từng skill đã chọn. r(q, A) = số skill relevant trong A (hits@k), r*(q) = min(k, |relevant ∩ candidates|). Completeness (A chứa đủ mọi skill relevant) là reward phụ. Hai lựa chọn này dẫn tới hai mục tiêu học khác nhau, phải ghi rõ đang dùng cái nào.
- Log thực thi (ví dụ exp1/exp2 của GR1) chỉ cho kết quả của lựa chọn đã chạy. Các chính sách đã log lại tất định, nên **không tính được regret thực thi không chệch**; replay kiểu Li et al. 2010 cần lựa chọn được log ngẫu nhiên. Log cũ chỉ dùng để phân tích hoặc warm-start có kiểm soát.
- E2E nhỏ: báo cáo tỉ lệ thành công và chi phí, không báo cáo regret.

## 7. LinTS

- `ts_core.py` (GR1) = Sim × Beta-TS cho từng skill. **Chưa phải LinTS.**
- LinTS: reward ~ θᵀ x(query, skill), θ có posterior Gauss, lấy mẫu θ̃ rồi chọn theo θ̃ᵀx.
- Feature x(query, skill): điểm BM25 (đã chuẩn hóa), cosine dense, điểm cross-encoder, feature từ Graph (điểm hợp stage, precondition có thỏa không, phần đóng góp vào độ bao phủ), mức khớp nhóm/ngôn ngữ, độ dài skill (chi phí). **Không dùng id skill làm feature**, để chuyển được sang skill chưa thấy.
- Thí nghiệm then chốt: học θ trên luồng query **train** (63k, pool train), đóng băng, rồi đánh giá held-out trên **test** (pool khác). Beta-TS trên test chỉ còn prior vì mọi skill test đều chưa từng quan sát. Đây là phép kiểm tra khả năng chuyển sang skill mới.

## 8. Graph: đầu vào và chi phí

- Đầu vào chỉ gồm query và context có sẵn trước khi chạy. **Cấm** dùng gold fix, qrels, `k` (số skill vàng), `skill_ids`, `skill_names`.
- Contract của skill (precondition/effect) được trích xuất một lần và cache theo (hash nội dung skill, phiên bản extractor, model). Phân tích query cũng cache theo phiên bản extractor.
- Báo cáo **tách riêng**: chi phí tiền xử lý (token LLM, USD, thời gian) và chi phí chọn skill mỗi query.
- Nếu Graph chỉ dựng trên top-M ứng viên, phải báo **Recall@M của bước lấy ứng viên**: Graph không khôi phục được skill đã bị loại trước đó.
- Graph coverage chỉ là **phân tích bổ sung**, không dùng làm metric chính để chứng minh Graph tốt hơn.
- Trên SkillRet, Completeness@k của các query cần nhiều skill (54% query test) là phép thử trực tiếp cho khả năng chọn skill bổ sung nhau. Tính đúng của "đường đi" thì cần kiểm chứng riêng trên `se_skills_v1`.

## 9. Ablation chính

| Phương pháp | Thành phần được kiểm tra |
|---|---|
| Dense | Độ tương đồng |
| Graph | Điều kiện và khả năng phối hợp |
| LinTS | Học lựa chọn từ feedback |
| Graph + LinTS | Kết hợp cấu trúc với kinh nghiệm |

Kèm theo: cold-start, so sánh cùng ngân sách, độ nhạy theo thứ tự query (nhiều seed luồng).

## 10. Kiến trúc đích và thứ tự chuyển đổi

```text
src/skill_selection/
  selectors/   baselines/  graph/  bandits/{beta_ts.py, linear_ts.py}  combined/
  environments/  relevance.py  synthetic.py  execution.py
  runners/       retrieval.py  online.py  e2e.py
```

Chỉ tách thư mục khi có code thật cần đặt vào; không tạo sẵn khung rỗng.

| # | Bước | Trạng thái |
|---|---|---|
| 1 | Schema và protocol: `Budget`, `Interaction`, `Feedback`; những gì selector được thấy | Tài liệu: xong (file này). Code: **tuần 3** |
| 2 | Dataset adapter: SkillRet (ghim revision), `se_skills_v1` | SkillRet: xong. `se_skills_v1`: chưa |
| 3 | Retrieval runner: baseline, cache, metric, artifact tái lập được | Xong cho BM25/Random; dense cần cache từ Colab |
| 4 | **Online runner ngay trong MVP**: `select`/`update`, checkpoint, seed của luồng; kiểm tra bằng `SyntheticEnvironment` | Tuần 3 |
| 5 | Chuyển Graph và Beta-TS từ GR1 (giữ ý tưởng và các test hữu ích), viết LinTS đúng mô hình | Graph: sau khi thử xong ở GR1 (tuần 2). LinTS: tuần 4 |
| 6 | Thí nghiệm Graph / LinTS / kết hợp, ablation, cold-start, ngân sách, thứ tự query | Tuần 4 trở đi |
| 7 | E2E adapter nhỏ | Sau khi retrieval và online ổn định |

Codebase GR1 chỉ dùng để **thử nhanh** thuật toán. Kết quả dùng trong luận văn phải chạy lại ở repo này.

### Cập nhật 30/09/2026 (buổi 3): Graph v2 thử trước ở codebase GR1

Quyết định của bạn: tối ưu thuật toán **ưu tiên ở codebase GR1**, vì repo mới còn non. Để sau này chuyển sang dễ, Graph v2 được viết thành package `experiments/skill_graph/`, trong đó các module lõi **không phụ thuộc GR1**:

| Module (GR1 `experiments/skill_graph/`) | Vai trò | Chuyển sang repo này thành |
|---|---|---|
| `core.py` | Công thức (3)–(7) của SkillReranker; các chế độ `full`, `no_split`, `no_edges` | `selectors/graph/` |
| `scorers.py` | r(·,·): embedding (text-embedding-3-small, cache đĩa), TF-IDF; sau này thêm cross-encoder | `representations/` |
| `parsing.py`, `budget.py` | Prompt B.1/B.2 đổi sang miền SE, gpt-4o-mini, cache jsonl theo phiên bản prompt, chặn ngân sách | `representations/parsing` |
| `metrics.py` | Hit@1, Set-Compat, set precision/recall, n_selected | gộp vào `evaluation/metrics.py` |
| `data.py` | Adapter GR1 và SkillRet (bỏ `skill_ids`/`skill_names`/`k`) | `datasets/` |
| `rules.py` + `rules_gr1.json` | Baseline luật GR1 (bảng luật đã chuyển sang dữ liệu) | ở lại GR1 |

Lựa chọn đã duyệt: model phân tích contract là **gpt-4o-mini**. Upstream lấy ứng viên dùng cả Qwen3-Embedding-0.6B và SkillRet-Embedding-0.6B (cần Colab). Kho skill E2E mở rộng bằng cách nhập từ SkillRet và SWE-Skills-Bench, không tự crawl.

### Cập nhật 01/10/2026 (buổi 4): bài toán chốt và M0–M6

**Bài toán (theo slide định hướng GR2):** mỗi task là một chuỗi trạng thái, đi từ trạng thái ban đầu s₀ đến đích. Mỗi skill có tiền điều kiện và kết quả, nên mỗi skill là một bước chuyển sᵢ → sⱼ. Hệ thống tìm bộ skill đi được từ s₀ đến đích; số skill bằng số bước cần skill, không cố định k. Hệ thống vẫn xuất ranking đầy đủ để tính metric.

**M5 (phương pháp đề xuất), cài trong GR1 `skill_graph/core.py`, mode `path`:**

```text
W_k(i, j) = log σ(ρ_k) + log σ(A_k(i)) + log σ(B_k(j)) + Σ_{t=i}^{j-1} log σ(F_k(t)) − λ
best[0] = 0;  best[j] = max( best[j-1] − μ ,  max_{i<j, k} best[i] + W_k(i, j) )
```

- A là logit độ khớp tiền điều kiện ↔ sᵢ (bằng 0 nếu skill không có tiền điều kiện), B là logit độ khớp kết quả ↔ sⱼ, F là logit độ khớp skill ↔ sub-task t.
- λ là giá của mỗi skill, μ là giá của một bước không có skill (agent tự làm). λ được phép âm, để bù cho các số hạng log σ mà mỗi skill phải trả.
- Có số hạng F theo từng bước: thiếu nó thì một skill nối thẳng s₀ đến đích luôn rẻ hơn hai skill ngắn. Lỗi này đã thấy trong lần chạy thử đầu tiên, khi M5 luôn chọn đúng 1 skill.

**Bảng phương pháp và chỗ cài:**

| Mã | Mode / chỗ cài | Ghi chú |
|---|---|---|
| M0 | thứ tự retriever, top-k (k chỉnh trên train) | |
| M0-hyb | trộn BM25 với TF-IDF, top-k | **Đối chứng bắt buộc:** cùng tín hiệu từ vựng, không contract, không đồ thị |
| M1 | lọc T1 rồi M0 | Chỉ có nghĩa trên task GR1: SkillRet không có ràng buộc phần cứng/OS |
| M2 | cross-encoder | Colab, chưa làm |
| M3 | GoS-lite (tự cài, rút gọn) | Ngày 02/10 |
| M4 | `state_rank` | ρ + độ khớp tiền điều kiện/kết quả, không đồ thị |
| M4-SR | `full` | SkillReranker gốc, chỉ để tham chiếu |
| M5 | `path` | Đề xuất |
| M5-nc | `path` không dùng contract | Đối chứng: tách tác dụng của contract khỏi tác dụng của đường đi |
| M6 | M5 + LinTS | Chỉ mô phỏng |

**Quy tắc chống overfit test (thêm hôm nay):**
- Mọi tham số (k, λ, μ) chỉnh trên tập train.
- Từ nay, **mọi thay đổi thiết kế** (công thức trọng số, ρ trộn, bộ phân tích…) cũng được đánh giá trên train hoặc dev trước. Không chọn thiết kế bằng cách nhìn bảng test.
- Kết quả S2 trên test ngày 01/10 là lần đánh giá **đầu tiên** của M5 bản đoạn (segment) và được giữ làm mốc. Lỗi "luôn chọn 1 skill" và việc mở lưới sang λ < 0 được phát hiện và sửa khi chạy thử trên 300 truy vấn test. Đây là một lần nhìn test; ghi lại để minh bạch.
