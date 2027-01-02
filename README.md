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
- **Nguyên tắc nằm ở cửa duy nhất tới AI.** Mọi lời gọi đều đi qua hàm `dan()`, nên không nhân viên nào nhận việc mà thiếu năm giới và lục hoà. Lỡ sửa một chữ thì chương trình không chạy. Đây là chốt chống sửa nhầm: người cố ý sửa mã thì cũng đổi được cả dấu niêm.
- **Hai bản làm rõ.** Một bản nói cách giữ năm giới và lục hoà trong việc hằng ngày, một bản nói trách nhiệm của người Phật tử lúc rảnh. Cả 26 nhân viên thuận rồi giám đốc mới khoá. Mỗi lần gọi AI đều gửi kèm.
- **Đồng thuận 100%.** Mỗi người bỏ phiếu riêng, không thấy phiếu của nhau. Người vắng không được tính là thuận.
- **Nhiều mô hình khác nhau.** 19 mô hình cho 26 người, bốn người Ban quản trị là bốn mô hình, để bớt cùng sai một kiểu. Lần bỏ phiếu cho sách trắng, chính các phiếu chống đã tìm ra lỗi thật.
- **Dịch ngược để kiểm nghĩa.** Mỗi bản dịch được mô hình khác dịch trở lại mà không xem bản gốc, rồi so từng điều.
- **Nhật ký nối khối**, bắt đầu từ sách trắng. Sửa một dòng cũ thì cả chuỗi lệch.
- **Trí nhớ là tệp chữ thường.** Mở được bằng Obsidian, chép sang máy khác là chạy tiếp.

## Chạy thử
Cần Python 3.10 trở lên. Không phải cài thư viện nào. **Trên Windows, gõ `py` thay cho `python3`.**

```bash
python3 mau/thu.py            # bài thử, không cần AI
python3 mau/cong_ty.py lap    # lập sổ sách và cau-hinh.json
python3 mau/cong_ty.py mot-mo-hinh TÊN-MÔ-HÌNH   # chỉ có một AI thì cho mọi người dùng chung
python3 mau/cong_ty.py kiem   # hỏi thử từng mô hình một câu
python3 mau/cong_ty.py chay   # chạy, trang ở http://127.0.0.1:8200
```

Mở http://127.0.0.1:8200, dán mã trong tệp `mau/ma-vao.txt`, rồi gõ việc vào ô ở cuối trang. Tệp cấu hình là `mau/cau-hinh.json`, có sau khi chạy `lap`. Để làm việc thật cần **ít nhất một** trong các AI này:
- **Claude Code** đã đăng nhập.
- **Một AI chạy trong nhà** có API kiểu OpenAI, như Ollama hay vLLM.
- **Antigravity CLI** (`agy`) đã đăng nhập, cho các mô hình Gemini.
- **Nhà cung cấp khác** có API kiểu OpenAI.

Cách khai và cách giao mô hình cho từng người: [THEM-MO-HINH.md](THEM-MO-HINH.md). Quy định khi dùng và khi góp mã: [QUY-DINH.md](QUY-DINH.md).

Mỗi việc tốn ít nhất 7 lượt gọi AI: 1 lượt chia việc, 4 lá phiếu, 1 lượt viết, 1 lượt soát. Bài bị trả lại thì tốn thêm. Nội dung việc và sổ được gửi tới các nhà cung cấp AI đó.

## Chạy với lõi Rattle
[Rattle](https://github.com/anthropics/rattle) là ngôn ngữ cho phép **chứng minh** luật, không chỉ thử. Ở bản này, máy chứng minh được rằng không việc nào tới bước làm khi chưa đủ 4/4 phiếu, và chỉ con người đưa được việc tới "xong".

Hướng dẫn từng bước: [CHAY-VOI-RATTLE.md](CHAY-VOI-RATTLE.md). Muốn dùng AI khác thì chỉ đổi tên mô hình, lõi và sổ giữ nguyên.

## Thư mục
| Chỗ | Là gì |
|---|---|
| `mau/` | Cả công ty trong một chương trình Python, dễ thử nhất, cùng bài thử |
| `loi/` | **Lõi viết bằng Rattle**: luật, sổ nối khối, máy chủ web. Đã dịch và chứng minh, xem [chứng minh được tới đâu](CHAY-VOI-RATTLE.md#điều-gì-đã-chứng-minh-điều-gì-chưa) |
| `tho/` | Thợ gọi AI cho lõi Rattle, bằng Python. Không quyết định gì |
| `cai/` | Chuyển công ty từ bản Python sang lõi Rattle |
| `sach-trang/` | Mười bản ngôn ngữ, bản chữ Brahmi, và chương trình dựng PDF |
| `giao-dien/` | Mã trang web để đọc. Phần dựng hình 3D không kèm ở đây; bản đã dựng nằm trong `mau/web` |

## Giới hạn, nói thật
- Đây là bản đầu, đang thử. **Chưa có người ngoài nhóm làm ra nó dùng thử**, và chưa ai kiểm định an toàn. Đừng giao dữ liệu nhạy cảm.
- Bài thử của bản này đạt trên Windows 11. Bản Python 0.8.3 đang chạy thật trên Ubuntu 24.04 (ARM64) từ ngày 02/01/2027. **Chưa thử trên macOS.** Chưa chạy liên tục nhiều ngày.
- Lõi Rattle mới chạy trong bài thử, **chưa chạy công ty thật ngày nào**.
- Nhật ký nối khối chỉ **phát hiện** việc sửa. Ai nắm trọn máy vẫn viết lại được cả chuỗi. Nó cũng không chứng minh điều được ghi là đúng.
- Cho nhân viên mở tệp, chạy lệnh và vào mạng trong thư mục riêng: mã đã có trong `tho/`, **đang để tắt**. Phần chặn chưa được thử thật trên Linux.
- Việc giờ rảnh (học kinh điển, chia sẻ Phật pháp): mới là lời đã khoá, **chưa có mã tự khởi động**.
- Mọi bản dịch do AI viết, chưa có người bản ngữ hay học giả nào duyệt. Rất mong được góp ý, nhất là bản Pali.
- Sách trắng có nói tới việc mở hồ sơ và loại agent vi phạm. **Phần đó chưa có trong mã.**
- Antigravity CLI để mặc định thì đọc và ghi được mọi tệp trên máy. Mã ở đây chặn bằng luật `deny`, đã thử với bản 1.6.3 trên Windows và 1.6.7 trên Linux. Bản khác thì bạn nên tự thử lại. Tìm kiếm trên mạng thì chưa chặn được.
- Nhiều nhân viên dùng chung mô hình, nên 26 phiếu không phải 26 ý kiến độc lập.

## English
- **What it is:** a multi-agent runner meant to stay on (not yet tested over many days) in plain Python with no dependencies, a 3D web view, and an Obsidian-readable ledger.
- **How it decides:** four board agents vote privately on each task, and the task runs only with unanimous consent. A separate reviewer checks the work, and a human approves it.
- **What is fixed:** the precepts and the Root Part of the white paper are prepended to every model call and sealed by hash. The program refuses to run if a word changes. This guards against accidents, not against someone who edits the code and the hash together.
- **What is logged:** a hash-chained log whose genesis block is the white paper in ten versions. It detects edits; it is not a distributed ledger.
- **What leaves your machine:** tasks and ledgers are sent to the AI providers you configure. Antigravity CLI can read and write any file by default; this code blocks that with `deny` rules, tested on versions 1.6.3 (Windows) and 1.6.7 (Linux), but web search stays open.
- **What is tested:** this version passes its tests on Windows 11. The Python version 0.8.3 has been running for real on Ubuntu 24.04 ARM64 since 2 January 2027. Not tested on macOS. Nobody outside the team has tried it yet. Several agents share a model, so 26 votes are not 26 independent opinions.
- **What is missing:** the Rattle core is proved but has not replaced the Python version in daily use yet, removal of agents is described but not implemented, and no native speaker has reviewed the translations.

**Rattle core:** the task rules, unanimous consent, and the sealed preamble are machine-checked. The web server and disk layer are proved crash-free only. To use another model you change one name. Steps: [CHAY-VOI-RATTLE.md](CHAY-VOI-RATTLE.md#english-steps).

**Getting started:** Python 3.10 or later and at least one AI (Claude Code, a local OpenAI-compatible server, Antigravity CLI, or any OpenAI-compatible provider). Run `lap`, then `mot-mo-hinh <model>` to give every agent the same model, `kiem` to test it, and `chay` to start. On Windows use `py` instead of `python3`. See [THEM-MO-HINH.md](THEM-MO-HINH.md).

This is a learning project. It has not been security audited.

## Giấy phép
[MIT](LICENSE). Phần của bên khác: [THIRD-PARTY.md](THIRD-PARTY.md).
