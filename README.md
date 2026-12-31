# Lục Hoà Agent

Một công ty nhỏ gồm 26 nhân viên AI, làm việc trên nền **năm giới và lục hoà** của Phật giáo. Bạn là giám đốc: giao việc bằng một câu, xem ai đang làm gì trên hình 3D, rồi duyệt kết quả.

*A small company of 26 AI agents that works under the Buddhist Five Precepts and Six Harmonies. You are the director: assign a task in one sentence, watch the agents in 3D, and approve the result. [English summary below](#english).*

**Đọc trước:** [Sách trắng, bản PDF 16 trang](Sach-trang-Luc-Hoa.pdf), cùng một ý bằng mười cách ghi: Việt, Pali, Hán, Anh, Tây Ban Nha, Pháp, Ả Rập, Hindi, ký hiệu logic và mã máy.

## Một việc đi qua những ai

```mermaid
flowchart LR
  A[Giám đốc giao] --> B[Minh An chia việc]
  B --> C{Ban quản trị<br>4 người bỏ phiếu}
  C -- đủ 100% --> D[Nhân viên làm]
  C -- chưa đủ --> A
  D --> E{Chánh Trực soát}
  E -- chưa đạt --> D
  E -- đạt --> F[Giám đốc duyệt]
```

## Những ý đáng học
- **Nguyên tắc nằm ở cửa duy nhất tới AI.** Mọi lời gọi đều đi qua hàm `dan()`, nên không nhân viên nào nhận việc mà thiếu năm giới và lục hoà. Ai sửa một chữ thì chương trình không chạy.
- **Đồng thuận 100%.** Mỗi người bỏ phiếu riêng, không thấy phiếu của nhau. Người vắng không được tính là thuận.
- **Mỗi nhân viên một mô hình.** 19 mô hình khác nhau cho 26 người, để không cùng sai một kiểu. Lần bỏ phiếu cho sách trắng, chính các phiếu chống đã tìm ra lỗi thật.
- **Dịch ngược để kiểm nghĩa.** Mỗi bản dịch được mô hình khác dịch trở lại mà không xem bản gốc, rồi so từng điều.
- **Nhật ký nối khối**, bắt đầu từ sách trắng. Sửa một dòng cũ thì cả chuỗi lệch.
- **Trí nhớ là tệp chữ thường.** Mở được bằng Obsidian, chép sang máy khác là chạy tiếp.

## Chạy thử
Cần Python 3.10 trở lên. Không phải cài thư viện nào.

```bash
python3 mau/thu.py            # bài thử, không cần AI
python3 mau/cong_ty.py lap    # lập sổ sách và cau-hinh.json
python3 mau/cong_ty.py chay   # chạy, trang ở http://127.0.0.1:8200
```

Mã vào nằm trong `mau/ma-vao.txt`. Để làm việc thật cần ít nhất:
- **Claude Code** đã đăng nhập, dùng cho Ban quản trị và người soát.
- **Một AI chạy trong nhà** có API kiểu OpenAI, khai trong `cau-hinh.json`.
- Tuỳ chọn: **Antigravity CLI** (`agy`) cho các nhân viên dùng Gemini.

Mỗi việc tốn khoảng 7 lượt Claude trong gói của bạn. Nội dung việc và sổ được gửi tới các nhà cung cấp AI đó.

## Thư mục
| Chỗ | Là gì |
|---|---|
| `mau/` | Chương trình đang chạy, bằng Python, cùng bài thử |
| `loi/` | Tầng nguyên tắc viết bằng Rattle. **Chưa dịch và chưa chứng minh lần nào** |
| `sach-trang/` | Mười bản ngôn ngữ, bản chữ Brahmi, và chương trình dựng PDF |
| `giao-dien/` | Mã trang web để đọc. Phần dựng hình 3D không kèm ở đây; bản đã dựng nằm trong `mau/web` |

## Giới hạn, nói thật
- Đây là bản để học, chưa ai kiểm định an toàn. Đừng giao dữ liệu nhạy cảm.
- Nhật ký nối khối chỉ **phát hiện** việc sửa. Ai nắm trọn máy vẫn viết lại được cả chuỗi. Nó cũng không chứng minh điều được ghi là đúng.
- Mọi bản dịch do AI viết, chưa có người bản ngữ hay học giả nào duyệt. Rất mong được góp ý, nhất là bản Pali.
- Sách trắng có nói tới việc mở hồ sơ và loại agent vi phạm. **Phần đó chưa có trong mã.**
- Antigravity CLI để mặc định thì đọc và ghi được mọi tệp trên máy. Mã ở đây chặn bằng luật `deny`, đã thử với bản 1.6.3 trên Windows. Bản khác thì bạn nên tự thử lại. Tìm kiếm trên mạng thì chưa chặn được.
- Nhiều nhân viên dùng chung mô hình, nên 26 phiếu không phải 26 ý kiến độc lập.

## English
- **What it is:** a 24/7 multi-agent runner in plain Python with no dependencies, a 3D web view, and an Obsidian-readable ledger.
- **How it decides:** four board agents vote privately on each task, and the task runs only with unanimous consent. A separate reviewer checks the work, and a human approves it.
- **What is fixed:** the precepts and the Root Part of the white paper are prepended to every model call and sealed by hash. The program refuses to run if a word changes.
- **What is logged:** a hash-chained log whose genesis block is the white paper in ten versions. It detects edits; it is not a distributed ledger.
- **What is missing:** the Rattle core is written but has never been compiled or proved, removal of agents is described but not implemented, and no native speaker has reviewed the translations.

This is a learning project. It has not been security audited.
