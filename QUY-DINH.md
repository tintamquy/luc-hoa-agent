# Quy định

Dành cho người tải về dùng, và người góp mã. *English summary at the end.*

## Khi dùng
1. **Giữ nguyên phần gốc.** Năm giới, lục hoà và Phần Gốc của sách trắng được đóng dấu trong `mau/nguyen_tac.py`. Đổi một chữ thì chương trình không chạy.
2. **Bạn là giám đốc.** Con người quyết sau cùng. Đừng bỏ bước duyệt của mình, và đừng nối công ty với việc gửi tin, chi tiền hay đăng bài mà không có người bấm đồng ý.
3. **Cả bốn người Ban quản trị cùng thuận thì mới làm.** Người vắng không tính là thuận. Có người không thuận thì nghe lý do và sửa đề nghị. Không gây sức ép và không hỏi đi hỏi lại y nguyên một đề nghị.
4. **Đừng giao thứ không muốn lộ.** Nội dung việc và sổ được gửi tới các nhà cung cấp AI bạn chọn. Mật khẩu, khoá, giấy tờ, chuyện riêng của người khác thì không đưa vào.
5. **Khoá để trong biến môi trường**, không ghi vào `cau-hinh.json`, không đưa lên GitHub.
6. **Đừng mở trang thẳng ra internet.** Mặc định trang chỉ nghe trên máy bạn. Muốn vào từ xa thì đi qua đường hầm có mã hoá, và giữ kín mã vào.

## Khi góp mã
1. Chạy `python3 mau/thu.py` (trên Windows gõ `py mau\thu.py`) và phải ra **ĐẠT**. Sửa lỗi thì thêm bài thử tái hiện lỗi đó.
2. Không thêm thư viện ngoài cho phần Python.
3. Không nới quyền cho agent: không thêm đường nào cho AI tự mở, sửa, xoá tệp hay chạy lệnh.
4. Nói thật trong mô tả: chưa thử thì ghi chưa thử.
5. Góp ý vào việc, không công kích người.
6. Sửa bản dịch: mở Issue, nêu điều số mấy, sai ở đâu, và bạn biết ngôn ngữ đó tới mức nào. Khối đầu không sửa được, nên bản đúng sẽ được thêm thành bản đính chính.

## Khi làm bản riêng
Giấy phép MIT cho bạn sửa và dùng tự do, kể cả phần gốc. Chúng tôi chỉ **đề nghị**: nếu bạn đổi năm giới, lục hoà hay Phần Gốc thì đặt tên khác, để người dùng không nhầm.

## English
Keep the sealed core unchanged. Keep a human as the final decision maker. Require unanimous board consent, and never count absence as consent. Do not feed in secrets. Keep API keys in environment variables. Do not expose the page directly to the internet. Pull requests must pass `python3 mau/thu.py`, add no dependencies, and give agents no new file or shell access. If your fork changes the core principles, we ask that you use a different name.
