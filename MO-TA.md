# Đề bài: Công ty Lục Hoà Agent

## Các phần

```
Trình duyệt ──> Lõi (Rattle, máy chủ x86) <── Thợ (Python, DGX Spark) ──> Opus, Qwen
   3D, giao,        giữ sổ, giữ luật,            xin việc, gọi AI,
   duyệt            phục vụ trang                nộp bài
```

- **Lõi** quyết định mọi chuyển trạng thái, giữ dữ liệu, trả lời trình duyệt. Không gọi AI, không chạy chương trình khác.
- **Thợ** hỏi lõi "có việc gì cho tôi", gọi AI, nộp kết quả. Thợ là bên không đáng tin: nộp gì lõi cũng kiểm lại.
- **Giao diện** giữ nguyên, chỉ nói chuyện với lõi.

Vì sao phải có thợ: thư viện Rattle hiện không mở được chương trình khác (nên không gọi được `claude`) và không có TLS. Đường ra internet thì đặt Cloudflare Tunnel hoặc máy chủ web phía trước lo mã hoá.

## Trạng thái của một việc

| Từ | Ai | Làm gì | Tới |
|---|---|---|---|
| (chưa có) | giám đốc | giao | `chua_chia` |
| `chua_chia` | thợ, vai Minh An | chia cho một người | `cho-phieu` |
| `cho-phieu` | ban quản trị | 100% thuận (4/4) | `moi` |
| `cho-phieu` | ban quản trị | chưa đủ 100% | `chua-thuan` |
| `cho-phieu` | ban quản trị, qua phép chung | việc thường, phép chung đang đủ 4/4 phiếu, việc chưa bị đánh dấu phải xin riêng | `moi`, ghi là làm theo phép chung |
| `cho-phieu`, `moi` | máy chủ, theo lời Minh An hoặc người làm; hoặc khi phép chung bị rút | phải xin riêng, từ đó phép chung không dùng được cho việc này nữa | `cho-phieu`, sang phiên mới |
| `moi` | thợ | nộp bài đã soát, việc làm được trong sổ | `cho-giam-doc` |
| `moi` | thợ | nộp phiếu, việc phải làm bên ngoài; đang làm theo phép chung thì không được | `cho-claude` |
| `cho-phieu`, `moi` | lõi | hỏng 3 lần liền | `dung` |
| `cho-giam-doc`, `cho-claude` | giám đốc | nhận | `xong` |
| bất kỳ | giám đốc | sửa đề, nói thêm, trả lại; phải có chữ | `cho-phieu` (chưa chia thì `chua_chia`) |
| bất kỳ, trừ `xong`, `da-bo`, `dung` | giám đốc | dừng lại | `dung` |
| bất kỳ, trừ `da-bo` | giám đốc | bỏ | `da-bo` |

**Phép chung.** Giám đốc bảo hỏi, bốn người bỏ phiếu một lần cho cả loại việc thường. Đủ 4/4 thì có hiệu lực, và mỗi việc làm theo phép mang theo đúng bốn lá phiếu đó. Giám đốc hoặc bất kỳ ai trong Ban quản trị rút lúc nào cũng được; rút thì việc đang làm dở quay về chờ phiếu riêng. Văn bản bốn người bỏ phiếu nằm ở `PHEP_CHUNG` trong `loi/may_chu/src/xem.rs`, phải khớp Phần Bổ sung của sách trắng.

Ba dòng cuối là Gốc 5: giám đốc luôn có quyền dừng, sửa hoặc bỏ mọi việc. Bảng chính xác nằm ở `loi/luat/specs/Bang.antt`, lệch nhau thì theo bảng đó.

Ngoài bảng này không có đường nào khác.

## Nguyên tắc tối thượng
Nguyên văn lục hoà và năm giới là một **hằng số** trong lõi Rattle, đúng từng byte như `mau/nguyen_tac.py`. Dấu niêm SHA256: `6fb1716e4bda4aeeef16b47afcd72a55c6d8bbd3e77aa450d18d4d04ba69f733`.
Phải chứng minh: không có hàm nào, đường API nào, sự kiện nào đổi được hằng số này; mọi đề bài giao cho thợ đều mang theo nó; dấu niêm của máy khác gửi tới mà lệch thì từ chối làm việc với máy đó.

Áp dụng cho mọi agent: lõi chỉ gửi việc bằng kiểu `LoiDan`, mà kiểu này không tạo ra được nếu thiếu nguyên tắc.

## Luật phải chứng minh
0. Không việc nào tới `moi` khi chưa đủ 100% số người thuận. Bốn người, mỗi người đúng một lần. Trùng người, thiếu người, người lạ đều không được cộng. Trả lại thì phiếu cũ hết hiệu lực.
0b. Không có phép chung nào còn hiệu lực mà thiếu phiếu. Việc phải xin riêng thì không bao giờ chạy bằng phép chung, và việc chạy bằng phép chung không bao giờ ra ngoài.
1. Chỉ giám đốc đưa được một việc tới `xong`. Thợ không bao giờ làm được, dù nộp gì.
2. Trả lại thì phải có lý do, và lý do đó nằm trong sổ của nhóm.
3. Bài của thợ chỉ được nhận nếu việc vẫn ở `moi` và đề bài chưa đổi từ lúc thợ lấy việc.
4. Số lượt Opus trong ngày không vượt trần.
5. Số nhân viên không vượt 40, và nhân viên mới chỉ vào khi giám đốc đồng ý.
6. Mọi thay đổi đều có một dòng trong nhật ký nối chuỗi; sửa dòng cũ thì bị phát hiện.
7. Mọi đường dẫn tệp đều nằm trong thư mục dữ liệu.

Luật 1 tới 5 là hàm thuần trên trạng thái: làm và chứng minh trước. Phần HTTP và tệp dùng kiểu Rust của Rattle, chỉ chứng minh an toàn bộ nhớ.

## API
Mọi POST cần dấu `x-ct: 1`. Vào bằng cookie `ct` sau khi gửi mã, hoặc dấu `x-ma` cho máy. Phải kiểm thêm `Host` và `Origin`.

| Đường | Ai | Việc |
|---|---|---|
| `POST /api/vao {ma}` | mọi người | lấy cookie, sai 10 lần thì khoá 10 phút |
| `GET /api/tinh-trang` | giám đốc | cả công ty trong một lần gọi, xem `mau/trang.py`, hàm `tinh_trang` |
| `GET /api/viec/<mã>` | giám đốc | một việc đầy đủ |
| `POST /api/giao {noi}` | giám đốc | 6 tới 600 chữ |
| `POST /api/xet {ma, lam, ly_do}` | giám đốc | `lam` là `nhan`, `lai`, `dung` hoặc `bo`. Trả lại thì phải có lý do |
| `POST /api/doi {ma, nguoi, ly_do}` | giám đốc | đổi người nhận, Ban quản trị bỏ phiếu lại |
| `POST /api/lap {nguoi}`, `/api/ngay {ngay}`, `/api/tran {ten, tran}`, `/api/che {khoi, ly_do}` | giám đốc | lập công ty, xác nhận ngày, đặt trần lượt AI, che chữ |
| `POST /api/xin {ma, dong_y}` | giám đốc | |
| `POST /api/phep {lam}` | giám đốc | `hoi` là bảo Ban quản trị bỏ phiếu về phép chung, `rut` là rút |
| `POST /api/claude/lay {}`, `/bao {ma, phien, kq, bai}` | Claude ở máy khác | lấy việc đang chờ nó, báo kết quả một lần mỗi phiên. `kq` là `xong` hoặc `tra`. Việc vẫn đợi giám đốc |
| `POST /api/nhip {ten, ...}` | thợ, Claude | báo còn sống. Mã Claude thì tên máy luôn là "Máy Windows" |
| `POST /api/tho/lay {sau}` | thợ | vài việc cũ nhất đang cần làm, đứng sau việc `sau` nếu có, kèm số phiên và lời dặn đã mang nguyên tắc. Bước là `chia`, `xet`, `phieu` hoặc `lam`. Kèm `phep` (đang có phép chung không) và `phep_hoi` (bốn lời hỏi, khi giám đốc bảo hỏi) |
| `POST /api/tho/chia {ma, nguoi, ten, rieng, vi}`, `/phieu {ma, phien, phieu, y}`, `/xin {nguoi, phieu, ly_do}`, `/luot {ten}` | thợ | chia việc, nộp bốn phiếu kèm bốn lý do, xin thêm người, xin một lượt gọi AI |
| `POST /api/tho/xet {ma, phien, rieng, vi}` | thợ, vai Minh An | việc thường thì làm theo phép chung, không thì đưa bỏ phiếu riêng và phải ghi vì sao. `chia` có `rieng` thì làm luôn cả bước này |
| `POST /api/tho/phep {phieu, y}`, `/rut-phep {nguoi, ly_do}` | thợ | bốn phiếu cho phép chung; một người trong Ban quản trị rút phép |
| `POST /api/tho/buoc {ma, nguoi, buoc}` | thợ, Claude | báo đang làm tới đâu, để 3D hiện. Claude chỉ nói được về việc đang đợi nó, dưới tên người được chia việc đó; việc khác thì 409 |
| `POST /api/tho/dem {viec}` | thợ | không ghi `viec` thì kể các việc hằng ngày còn nợ: `nhac`, `duyet-ngay`, `xet-nguoi`. Ghi thì đưa đề và lời dặn. Chỉ mở sau hai giờ sáng, cho ngày hôm trước |
| `POST /api/tho/dem-xong {viec, ngay, nhac, phieu}` | thợ | nộp kết quả, mỗi việc mỗi ngày một lần. `nhac` là `{ma, trich, dieu, loi}`, chỗ trích không có thật trong bài thì bỏ. `phieu` là `{nguoi, thuan, ly_do, vang}`, đúng một phiếu của từng nhân viên, vắng không tính là thuận |
| `POST /api/tho/nop {ma, phien, nguoi, ngoai, bai}`, `/hong {ma, phien, vi}` | thợ | nộp bài, hoặc báo hỏng. `bai.da_lam` là lệnh đã chạy và trang đã mở, tới 200 dòng |

Thợ dùng mã riêng, không dùng được các đường của giám đốc.

## Cách làm học từ các công ty agent khác

Tìm hiểu ngày 02/01/2027 từ tài liệu và mã của superpowers, Paperclip, Multica, Symphony và hướng dẫn của Anthropic. Chỉ học ý, không chép chữ.

- **Thế nào là xong.** Khi chia việc, Minh An viết ba tới năm điều kiểm được. Người làm và Chánh Trực cùng nhìn một danh sách. Đây là gợi ý của Minh An: lệch lời giám đốc thì theo giám đốc, và số liệu trong đó không được coi là nguồn.
- **Soát lại đúng lỗi cũ.** Lần soát sau chỉ xét lỗi lần trước đã sửa chưa. Lỗi mới chỉ chặn bài khi bịa, trái năm giới, lục hoà, hoặc chỗ vừa sửa làm hỏng bài.
- **Hỏi sớm.** Thiếu một điều mà đoán sai thì cả bài bỏ đi, người làm hỏi giám đốc một câu kèm cách định làm. Mỗi việc chỉ hỏi một lần.

Danh sách "thế nào là xong" chỉ nằm trong bộ nhớ của thợ. Thợ tắt giữa chừng thì làm như không có.

Đã thử với AI giả. Chưa thử với AI thật, nên chưa biết việc nhanh hơn và tốt hơn bao nhiêu.

Chưa làm: sửa bài tiếp ngay trong phiên cũ, người soát tự mở tệp thật, sổ cách làm cho từng loại việc, chia việc nghiên cứu lớn cho nhiều phiên.

## Máy riêng của người làm
Việc theo phép chung, người làm dùng Claude, và `tho.json` bật `lam_may` thì thợ mở một phiên Claude trong hộp cát (`tho/hop_cat.py`): chỉ thấy thư mục `viec/<mã>`, không có mạng trừ một cửa chỉ tới trang công khai qua cổng 443. Thiếu bất kỳ lớp khoá nào thì không mở, người đó làm bằng chữ và nói ra. Lõi vẫn là nơi quyết việc nào được vào. Thử bằng `tho/thu_hop_cat.py`; `--claude` để thử với phiên thật.

Chưa có: tải tệp đã làm về từ trang. Hiện trang chỉ kể tên tệp.

## Dữ liệu
Lõi giữ một tệp nhật ký chỉ ghi thêm, mỗi dòng một sự kiện JSON, kèm mã nối chuỗi. Trạng thái dựng lại từ đó. Sổ Obsidian là bản xuất ra để đọc; giám đốc sửa trong Obsidian thì hai trang `Giao việc.md` và `Xin phép.md` được đọc ngược vào. Mỗi đêm sau hai giờ, lõi soi lại cả sổ rồi chép vào `sao-luu/`, giữ 14 bản. Bản sao nằm cùng ổ đĩa, trừ khi ghi đường khác ở `sao_luu` trong `web.json`.

## Thứ tự làm
1. XONG 01/01/2027: dựng bộ công cụ Rattle trên máy ảo x86, chạy được `cat` và `bank`, chứng minh xong tầng nguyên tắc (`loi/DOC-TRUOC.md`).
2. XONG 01/01/2027: hàm chuyển trạng thái cùng luật 1 tới 5, có chứng minh.
3. XONG 01/01/2027: nhật ký, đọc và viết JSON, ghi đĩa. Dựng lại việc từ sổ và luật nhân sự (`loi/bang`, `loi/cong_ty`) cũng đã xong.
4. XONG 02/01/2027, chỉ chứng minh là không sập: HTTP bằng `std::net::tcp`, phục vụ trang và API (`loi/http`, `loi/may_chu`).
5. XONG 01/01/2027, chưa đưa lên máy thật: phần gọi AI `tho/tho.py`. Thử bằng `tho/thu_tho.py` và `tho/pha_tho.py`. Việc hằng ngày (nhắc nhở, duyệt nhật ký, xét thêm người): XONG. Không làm phần rút gọn sổ vì lõi mới không cần.
6. Nút trên trang cho lõi mới (xác nhận ngày, nói thêm, đổi người, dừng, bỏ, đổi trần lượt): XONG, thử bằng `kiem-tra/trang_moi.py`. Chuyển công ty cũ sang: XONG công cụ `cai/cai.py`, thử bằng `cai/thu_cai.py` và `cai/pha_cai.py`, chưa chạy với công ty thật. Claude ở máy Windows nói chuyện với lõi mới: XONG, thử bằng `doi-claude/thu_nhat_viec_moi.py`, chưa bật. Còn lại: chạy lõi mới cạnh bản đang dùng, với AI thật.
7. Đo: 100.000 sự kiện dựng lại mất bao lâu (Rust thường trên Windows: 1,1 giây), rút điện giữa lúc ghi có mất dòng nào không (mới giả bằng cách cắt tệp).
8. Giám đốc đồng ý thì mới đổi.

## Đã biết, đừng vấp lại
- Qwen soát bài Qwen thì ép nhau bịa ngày giờ, địa điểm. Người soát phải là Opus.
- AI trong nhà từng bịa tên miền và khuyên xoá sạch thư mục máy chủ. Việc kỹ thuật thì chỉ viết phiếu.
- Obsidian tự lưu khi đang gõ. Tệp vừa đổi chưa đầy một phút thì chưa đọc, trừ khi chính máy vừa ghi.
- Syncthing tạo tệp `.sync-conflict-`. Bỏ qua, đừng coi là việc mới.
- Đang gõ trong ô thì trang không được vẽ lại ô đó.
