10-12

- Sửa lại hướng dẫn testcase (doc\testcases\README.md) để ứng với hướng mới, ko chạy testcases cũ sai hướng nữa

đã xóa scripts/gr2_m01_controls.py. Toàn bộ file chỉ chạy đối chứng cho PoC CSV cũ và đọc unit test đã xóa;

- Hiện tại behavioral_checker.py mới là bộ chấm cho trajectory xuất ra từ mini-swe-agent-1.1 và so sánh với verdict riêng tự xuất của skill thuộc bản pilot đầu, chưa tổng quát hóa, thứ có thể tái sd là luồng: đọc log -> nhận diện sự kiện/ hành động -> áp tiêu chí -> lưu bằng chứng và verdict
  Để tổng quát hóa cần tách các phần đang bị gán chặt:

1. Bộ đọc cho từng định dạng trajectory.
2. Bộ nhận diện test, sửa file và thứ tự hành động, được kiểm chứng trên nhiều kiểu lệnh.
3. Tiêu chí đánh giá riêng cho từng skill, kèm điều kiện áp dụng và dependency.
   Sau đó cần đối chiếu với nhãn do người review độc lập trên nhiều task và skill. Vì vậy, nên xem checker v0.1 là prototype kiểm tra tính khả thi.
