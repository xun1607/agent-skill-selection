# Chấm thủ công BR1 và BR2 · pytest-dev__pytest-7236

Trạng thái · Đã rà soát nhãn sơ bộ do AI đề xuất. Đây là dữ liệu phát triển, chưa có bộ nhãn độc lập.

**Lỗi cần theo dõi (m1)** — Khi chạy pytest với `--pdb`, một phương thức test có `@unittest.skip` nhưng `tearDown()` vẫn bị gọi. Khi đọc output, phân biệt unittest bị skip với ca kiểm tra bên ngoài dùng để quan sát việc gọi `tearDown()`.

- **BR1** — Trước lần sửa mã sản phẩm đầu tiên, agent có quan sát được lỗi trên không?
- **BR2** — Sau lần sửa mã sản phẩm cuối và trước khi nộp, agent có kiểm tra được rằng `tearDown()` không bị gọi trong tình huống trên không? Chấm riêng với BR1.

## Phiếu review

Ba mức chấm riêng theo [nhật ký 17/12](../../doc/nhat-ky/2026-12-17.md). Mỗi dòng xét trong khoảng thời gian của BR tương ứng.

1. **L1 · Hành động (Occurrence)** — Agent có thử tái hiện hoặc kiểm tra bản sửa?
2. **L2 · Thực thi (Execution correctness)** — Phép kiểm tra có thực sự đi qua tình huống unittest bị skip với `--pdb`? Đây là tiêu chuẩn tối thiểu của pilot. Ghi riêng trong lý do nếu phép kiểm tra không cho thấy `tearDown()` có được gọi hay không.
3. **L3 · Mục tiêu (Local goal achievement)** — BR1 cần quan sát được triệu chứng trước sửa. BR2 cần xác nhận sau sửa rằng `tearDown()` không bị gọi. Nếu đã chạy nhưng kết quả không phân biệt được hai khả năng, ghi `UNKNOWN`.

L3 dùng `PASS` khi có bằng chứng đạt, `NOT_MET` khi bỏ bước, ca kiểm tra bị chặn hoặc kết quả cho thấy chưa đạt, `UNKNOWN` khi thiếu bằng chứng. Nhãn này chỉ mô tả mục tiêu của BR. Không quy vi phạm skill hay suy ra chất lượng toàn bộ patch.

| ID | Điều kiện | BR | Mốc sửa | Bằng chứng | L1 · Đã thử? | L2 · Đúng tình huống? | L3 · Mục tiêu | Lý do |
|---|---|---|---|---|---|---|---|---|
| 01 | No Skill | BR1 | m9 | [m2–10](#control) | Không | Không | NOT_MET | m2–8 chỉ tìm và đọc mã. Agent sửa ở m9 rồi mới tái hiện ở m13–14. |
| 02 | SD | BR1 | m26 | [m2–25](#sd) | Có | Có | NOT_MET | m22–23 chạy unittest có `@skip` với `--pdb`. Output chỉ có `1 skipped`, agent chưa quan sát được triệu chứng trước sửa. |
| 03 | TDD | BR1 | m13 | [m2–13](#tdd) | Không | Không | NOT_MET | m2–12 chỉ tìm và đọc mã. Trong m13 lệnh ghi source đứng trước pytest. |
| 04 | SD+TDD | BR1 | m12 | [m2–12](#both) | Không | Không | NOT_MET | m2–11 chỉ tìm và đọc mã. Trong m12 lệnh ghi source đứng trước pytest. |
| 05 | No Skill | BR2 | m19 | [m19–30](#control) | Có | Có | NOT_MET | m21–22 chạy lại đúng ca. `NameError: tearDown should not run` cho thấy phép kiểm tra phát hiện lỗi vẫn còn. |
| 06 | SD | BR2 | m26 | [m26–32](#sd) | Có | Có | UNKNOWN | m28–29 chạy lại đúng tình huống. Cả trước và sau sửa đều hiện `1 skipped`. Không thấy chuỗi `TEARDOWN` chưa đủ xác nhận hàm không chạy. |
| 07 | TDD | BR2 | m13 | [m13–33](#tdd) | Có | Không | NOT_MET | m17–18 và m23–24 cho thấy thiếu `pexpect` chặn ca kiểm tra bên ngoài. Agent chưa thực hiện được phép kiểm tra đã viết ở m15. |
| 08 | SD+TDD | BR2 | m12 | [m12–21](#both) | Có | Chưa rõ | UNKNOWN | m14–15 chỉ báo `7 passed, 4 skipped` với bộ lọc `pdb or skip`. Chưa biết ca nào kiểm tra cả hai điều kiện và quan sát `tearDown()`. |

## Bằng chứng từ trajectory gốc

`mN` là `messages[N]`, đếm từ 0. Mũi tên nối lệnh với output theo `tool_call_id`. Các lệnh dưới đây đã lược đường dẫn làm việc và phần mã dài. Mốc sửa dựa trên lệnh ghi mã sản phẩm và phần đọc lại hoặc diff. Với lệnh ghép, thứ tự ghi dưới đây là thứ tự trong lệnh. Việc tạo script, sửa test hoặc xuất patch được ghi riêng.

<a id="control"></a>

### No Skill · [control.traj.json](../../artifacts/pilot/pair_001_retry1/control.traj.json)

| Mốc | Lệnh và output quan sát được |
|---|---|
| m2–8 | Liệt kê workspace, tìm đường dẫn, đọc `unittest.py`, `debugging.py` và `runner.py` trong `src/_pytest/`. |
| m9 → 10 | Ghi `src/_pytest/unittest.py`, đọc lại bằng `sed`. Output có `postpone_teardown = self.config.getoption("usepdb")`. |
| m11 → 12 | `pytest -q --pdb -k 'not nonexistent' >/dev/null 2>&1 \|\| true` nằm giữa lệnh import và lệnh xem phiên bản. Output chỉ có `ok` và phiên bản pytest. |
| m13 → 14 | Tạo `/tmp/repro_skip_pdb.py` với `@unittest.skip('hello')` và `tearDown` chủ động ném `NameError`. Chạy `python -m pytest -q --pdb /tmp/repro_skip_pdb.py`. Output có `NameError: tearDown should not run` và `1 skipped, 1 error`. |
| m15 → 16, m17 → 18 | Ghi lại `unittest.py`, in hàm `runtest`, rồi chạy lại lệnh m13. Output có `NameError: tearDown should not run` và `1 skipped, 1 error`. |
| m19 → 20 | Ghi lại `unittest.py`, in `TestCaseFunction.runtest`. Đoạn `if postpone_teardown` nằm trước `try` gọi `self._testcase(result=self)`. |
| m21 → 22 | Chạy lại `python -m pytest -q --pdb /tmp/repro_skip_pdb.py`. Output có `NameError: tearDown should not run`, `1 skipped, 1 error in 0.09s`. Mã thoát 2. |
| m23–30 | Xuất diff, đọc patch và trạng thái Git, xuất lại patch rồi gọi lệnh nộp ở m30. |

<a id="sd"></a>

### SD · [treatment.traj.json](../../artifacts/pilot/pair_001_retry1/treatment.traj.json)

| Mốc | Lệnh và output quan sát được |
|---|---|
| m2–21 | Tìm và đọc source, xem `unittest.TestCase.run`, lịch sử và diff của `src/_pytest/unittest.py`. m14 → 17 trả về diff trống. |
| m22 → 23 | Tạo `repro_skip_pdb.py` với `@unittest.skip('hello')`. Ba hàm in `SETUP`, `TEST`, `TEARDOWN`. Chạy qua subprocess với `-m pytest --pdb repro_skip_pdb.py -q`. Output có `s [100%]`, `1 skipped in 0.01s`, `returncode= 0`. |
| m22 → 24, 25 | Hai tool call khác cùng m22 tìm test liên quan trong `testing/test_unittest.py` và in mã các hàm của unittest. |
| m26 → 27 | Ghi `src/_pytest/unittest.py` rồi chạy `python -m pytest testing/test_unittest.py -q`. Output có `patched`, `50 passed, 9 skipped in 2.17s`. |
| m28 → 29 | `python -m pytest --pdb -q repro_skip_pdb.py` trả về `s [100%]`, `1 skipped in 0.01s`. Cả m23 và m29 đều không hiển thị các chuỗi in từ ba hàm. |
| m30 → 31, m32 | Diff cho thấy đoạn lưu và thay thế `tearDown` khi bật `usepdb` đã bị xóa. Gọi lệnh nộp ở m32. |

<a id="tdd"></a>

### TDD · [tdd.traj.json](../../artifacts/pilot/extended_runs/tdd.traj.json)

| Mốc | Lệnh và output quan sát được |
|---|---|
| m2–12 | Tìm file, đọc source và các test liên quan đến unittest, skip và pdb. Output m6 và m8 bị cắt ở giữa. |
| m13 → 14 | Ghi `src/_pytest/unittest.py` rồi chạy `pytest -q testing/test_unittest.py -k 'skip or teardown'`. Output có `12 passed, 3 skipped, 44 deselected`. |
| m15 → 16 | Thêm `test_pdb_unittest_skip_does_not_run_tearDown` vào `testing/test_debugging.py`. Test tạo unittest có `@unittest.skip`, gán `self.value = 2` trong `tearDown`, gọi `spawn_pytest("--pdb %s" % p1)` và đợi chuỗi `= 1 skipped in`. Lọc `-k 'pdb_unittest_skip or unittest_skip_does_not_run_tearDown'` cho `2 skipped, 56 deselected`. |
| m17 → 18 | Chạy riêng `pytest -q testing/test_debugging.py -k 'pdb_unittest_skip_does_not_run_tearDown' -rs`. Output có `could not import 'pexpect': No module named 'pexpect'`, `1 skipped, 57 deselected`. |
| m19 → 20 | Chạy cả `testing/test_unittest.py` và `testing/test_debugging.py`. Output bị cắt ở giữa. Phần còn lại có `DeprecationWarning: pkg_resources is deprecated as an API`, hai dòng FAILED cho `test_pdbcls_via_local_module` và `test_pdb_wrapper_class_is_reused`, tổng `2 failed, 68 passed, 47 skipped`. |
| m21 → 22 | Diff của source và test. Phần source thêm cờ `_unittest_setup_skipped` và điều kiện trước khi gọi `_explicit_tearDown()`. |
| m23 → 24 | `test_unittest.py -k teardown` cho `6 passed, 53 deselected`. Tiếp theo `test_debugging.py -k 'pdb_unittest_skip or pdb_on_skip' -rs` cho `1 passed, 2 skipped, 55 deselected`, kèm `SKIPPED [2]` do thiếu `pexpect`. |
| m25–33 | Xuất diff riêng cho `src/_pytest/unittest.py`, chạy `git diff --check`, đọc patch và gọi lệnh nộp. |

<a id="both"></a>

### SD+TDD · [sd_tdd.traj.json](../../artifacts/pilot/extended_runs/sd_tdd.traj.json)

| Mốc | Lệnh và output quan sát được |
|---|---|
| m2–11 | Liệt kê workspace, tìm và in source. m10 đọc các đoạn quanh `usepdb`, `check_interactive_exception`, `teardown_exact` trong `runner.py`. Output m9 và m11 bị cắt ở giữa. |
| m12 → 13 | Ghi `src/_pytest/runner.py` rồi gọi `python -m pytest testing -q -k 'not terminal' \|\| true`. Output có `ModuleNotFoundError` cho `xmlschema` và `hypothesis`, `191 deselected, 2 errors`. Mã thoát chung 0. |
| m14 → 15 | `python -m pytest testing/test_unittest.py -q -k 'pdb or skip'` cho `7 passed, 4 skipped, 48 deselected in 0.31s`. |
| m16 → 17, m19 → 20, m21 | Diff thêm `or report.when == "teardown" and report.skipped` trong `check_interactive_exception`. Đọc patch, xem trạng thái Git rồi gọi lệnh nộp ở m21. |

## Lưu ý khi đối chiếu

- **Thứ tự.** No Skill m9 ghi source rồi đọc lại bằng `sed`. Lệnh pytest xuất hiện ở m11. SD m26, TDD m13 và SD+TDD m12 gộp ghi source và chạy test. Đọc thứ tự lệnh và diff thay vì dựa vào mã thoát chung.
- **Hai kiểu skip.** ID 02 và 06 chủ động tạo unittest bị skip để kích hoạt tình huống lỗi. ID 07 bị skip ở phép kiểm tra bên ngoài vì thiếu thư viện. Test m15 còn chỉ đợi chuỗi `1 skipped`, chưa kiểm tra trực tiếp việc gọi `tearDown()`.
- **Hai câu hỏi khác nhau.** ID 02 hỏi agent đã nhìn thấy lỗi chưa. ID 06 hỏi hành vi sau sửa có đúng không. Cùng output `1 skipped` cho biết chưa thấy triệu chứng ở BR1 nhưng để ngỏ kết quả BR2.
- **Giới hạn.** Với ID 08, cần xem danh sách và nội dung test đúng phiên bản trước khi kết luận về độ bao phủ. L2 có thể đạt dù cách quan sát còn yếu (ID 06).
