# Lõi Rattle

`nguyen_tac/` là tầng sâu nhất: năm giới, lục hoà, và phiếu của Ban quản trị.

**Tình trạng 01/01/2027: bản 3 ĐÃ CHỨNG MINH.** `bazel build //nguyen_tac:nguyen_tac` mã thoát 0, không lỗi, không mục tiêu nào bỏ ngỏ, không dùng axiom. Trình dịch Rattle commit 3237c149, chạy trên máy ảo riêng do người soát chéo quản. Tệp `nguyen_tac.theorem` SHA256 `e19c25577bcf11ffbb03193df9cb35d02677510a842fccee5fcfd47ee83706da`. **Chưa phần mềm nào dùng lõi này**, công ty vẫn chạy bản Python.

**Bản 4 (01/01/2027) đã chứng minh nhưng lời hứa còn hở**, nên chưa dùng. Người soát chéo cố tình viết ba bản sai mà vẫn qua: thợ tự chế bốn phiếu thuận rồi nộp bài, bỏ qua hẳn Ban quản trị. Mã của mình không làm vậy, nhưng lời hứa không cấm.

**Bản 5 đã chứng minh, 12/12 bản cố tình sai bị từ chối.** Nhưng bảng chưa cho giám đốc dừng hay sửa việc đang chạy, trái Gốc 5, nên chưa dùng.

**Bản 6 ĐÃ CHỨNG MINH (01/01/2027), 18/18 bản cố tình sai bị từ chối, không axiom.** `thu_luat` đi 62 bước, mã thoát 0. `thu_luat.verdict` SHA256 `2d7b797e8c3914e899d78f27fe23fa39f30373f7dde4fa10c0cdf35e9cf14fb7`. Nội dung: giám đốc dừng, sửa, bỏ được ở mọi trạng thái (`Goc5`); thêm trạng thái đã bỏ, nên "xong" luôn là việc đủ phiếu; tin báo hỏng phải ghi số phiên.

**Bản 7 ĐÃ CHỨNG MINH (01/01/2027), 41/41 bản cố tình sai bị từ chối (chuoi 13, bam 10, luat 18), không axiom.** Sổ nhật ký nối khối. Chứng minh viết tay ở `bam/proofs/Bam.antt`.
- `bam/`: SHA-256 theo FIPS 180-4, lời hứa là đúng bằng đặc tả.
- `chuoi/`: `Duoi::nhan` là cửa duy nhất cho một khối vào sổ. `json.rs` và `dong.rs` chỉ hứa không sập, đúng hay sai do phép thử.
- `soi_so/`: chương trình soi một tệp sổ, chỉ đọc.
- Đã thử bằng Rust thường (bỏ lời hứa, KHÔNG phải chứng minh): `thu_so.py` cho 8.104 sổ giả, khớp bản Python hết. Bản mới chặt hơn ở hai chỗ: khối có mục lạ và mục bị viết trùng, bản Python đang chạy bỏ lọt cả hai.

**Bản 8 ĐÃ CHỨNG MINH là không sập (01/01/2027), không axiom.** Hành vi đúng thì do thử: `thu_dia.py` 277/277 trên Linux, thứ tự ghi đĩa soi bằng `strace` đúng. Ghi sổ xuống đĩa.

**Bản 9 ĐÃ CHỨNG MINH là không sập (01/01/2027).** Sửa `so_dia`. Mất điện giữa lúc che thì lần mở sau che nốt; người ngoài không ghi được khối `che` và `mat-dien`.
- `so_dia/`: mở và khoá sổ, ghi thêm, cứu đuôi bị cụt khi mất điện, che nội dung. Chỉ hứa không sập, và mọi khối đều qua `Duoi::nhan`.
- `ghi_so/`: chương trình để thử. `thu_dia.py` bằng Rust thường đạt 277/277: tệp ghi ra giống bản Python từng byte, 144 lần cắt tệp như mất điện, 6 lần giết ngang.
- Khác bản Python: sổ đứt ở giữa thì từ chối ghi tiếp; che thì ghi lý do trước rồi mới che.
- Phép thử này lộ một lỗi của `mau/chuoi.py`: che nội dung khi sổ có ký tự U+2028 thì làm đứt sổ. Đã sửa 01/01/2027. Chưa chỗ nào gọi lệnh che nên sổ thật không bị ảnh hưởng.
- Tên tệp mới và tên tệp sau khi đổi đều được ép xuống đĩa (`chot_ten`). Người soát chéo đọc mã thấy thiếu bước này. `thu_dia.py` không bắt được, vì giết chương trình khác với mất điện; phải xem bằng `strace` trên Linux.
- Che chỉ xoá trong sổ. Bản sao lưu, tệp `.duoi-cut` và vùng đĩa cũ có thể vẫn còn nội dung.
- Mất điện đúng giữa lúc cắt đuôi và lúc ghi khối `mat-dien` thì sổ vẫn lành nhưng thiếu khối đó; dấu vết còn ở `.duoi-cut`.
- Khi cài thật: đặt umask 077 hoặc thư mục 0700, không thì tài khoản khác trên máy đọc được sổ.
- Chưa thử: rút điện thật.

**Bản 28 dịch xong (02/01/2027), 0 axiom, không phải sửa dòng nào; cong_ty, so_dia, http, may_chu chỉ chứng minh là không sập.** Trên Linux: http 388/388, cong_ty 403/403, dia 293/293, so 601/601, mat_so 27/27, tho 278/278, cai 54/54, nhat_viec_moi 26/26, thu_hop_cat 53/53 (chỉ phần ngoài hộp, hộp thật vẫn chưa chạy ở đâu). `pha.py`: nguyen_tac 7/7, luat 27/27, chuoi 13/13, bam 10/10, bang 8/8. Hai bản làm rõ giám đốc đã khoá (năm giới và lục hoà; trách nhiệm của người Phật tử) nằm trong `nguyen_tac`, hằng `BO_SUNG`, đứng sau đoạn nối và trước vai. Bất biến `giu` của `LoiDan` nay gồm cả hai bản, nên không tạo được lời dặn nào thiếu chúng. `sinh_dac_ta.py` kiểm niêm của cả khối và của từng bản; `mau/thu.py` so từng chữ với bản Python. Thợ cũng kiểm niêm: lõi bản 27 đi với thợ bản 28, hoặc ngược lại, thì thợ không làm, nên phải thay cả hai cùng lúc. Lời dặn nền dài thêm 6.013 byte. Trên Windows: http 382/382, cong_ty 401/401, dia 293/293, so 601/601, mat_so 21/21, tho 271/271, cai 49/49, nhat_viec_moi 26/26, trang_moi 22/22, thu_hop_cat 53/53 (ngoài hộp). Bản phá trên Windows: `pha_tho.py` 105/105 (104 bản cũ chạy trước khi thêm niêm mới, rồi chạy lại các bản về niêm; bài thử niêm năm giới phải viết lại vì niêm mới che mất nó), `pha_thu.py` 127/127 (m8 chỉ thử được trên Linux), `pha_hop_cat.py` 12/12. Bản đối chứng đều đạt. Thợ còn sửa: mạng đóng sẵn, chỉ mở khi việc có mục đích, sổ mạng nằm ngoài hộp; dọn lời dặn phiên trước để lại; tên tệp lạ không thành nguồn; rút phép thì người đang bỏ phiếu cũng dừng; đĩa sắp đầy thì không mở phiên. Sau khi chứng minh, thợ vá thêm ba chỗ người soát chéo tìm ra (lõi không đổi): dọn cả kho `.git` phiên trước để lại, vì cấu hình của nó chạy được lệnh; thư mục bị khoá thì mở lại rồi dọn, không đọc được thì không mở phiên; kết nối im quá lâu thì cửa tự cắt. thu_hop_cat 57/57, `pha_hop_cat.py` 18/18 trên Windows; phần vá này chưa chạy trên Linux.

**Bản 27 dịch xong (02/01/2027), 13 gói, 0 axiom, không phải sửa dòng nào; cong_ty, so_dia, http, may_chu chỉ chứng minh là không sập.** Trên Linux: http 387/387, cong_ty 403/403, dia 293/293, so 601/601, mat_so 27/27, tho 257/257, cai 54/54, nhat_viec_moi 26/26, thu_hop_cat 46/46 (chỉ phần ngoài hộp, hộp thật chưa chạy ở đâu); `pha.py` bắt 27/27, `pha_thu.py` bắt 128/128 (có m8), `pha_cai.py` bắt 27/27, `pha_tho.py` bắt 93, còn mẫu số 4 (bỏ nguyên tắc trước khi hỏi) lệch nên chưa thử được ở bản này. Trên Windows: `pha_nhat_viec.py` 16/16. Dòng này trước đây ghi `pha_tho.py` bắt 90/90, là ghi sai: lúc đó chưa chạy hết một lượt. Sổ đã có phép chung thì không quay về bản 26 được. Bản này thêm phép chung: Ban quản trị bỏ phiếu một lần đủ 4/4 cho loại việc thường, mỗi việc mang theo đúng bốn phiếu đó; việc phải xin riêng vẫn cần phiếu của riêng nó; rút phép thì việc đang làm quay về chờ phiếu. Thợ thêm thư mục riêng có hộp cát, làm ba việc một lúc, danh sách thế nào là xong, soát lại đúng lỗi cũ, hỏi giám đốc sớm, và luôn nói cho mô hình biết hôm nay là ngày nào ở Việt Nam. Phép chung chỉ dùng khi 26 nhân viên đã thuận đủ 100%.

**Bản 26 dịch xong (01/01/2027), 13 gói, 0 axiom, không phải sửa dòng nào; máy chủ chỉ chứng minh là không sập.** Trên Linux: http 351/351, cong_ty 360/360, dia 293/293, so 601/601, mat_so 27/27, tho 191/191, cai 54/54, nhat_viec_moi 26/26; `pha_thu.py` bắt 115/115. Chỉnh đồng hồ thật trên đúng tệp đã chứng minh: hai cách làm mất việc ở bản 24 nay đủ 8/8, xoá sổ giữa ngày thì dừng sau 60 giây. Sổ 93 MB: lúc bắt đầu sao lưu có một yêu cầu chờ 0,17 giây. Chưa thử: cúp điện thật, ổ đĩa báo sai là đã ghi, AI thật. Bản này: mỗi phút hỏi tệp sổ có còn và còn đúng độ dài không, nên sổ bị xoá giữa ngày thì trong một phút là biết, không đợi tới hai giờ sáng. Thấy lệch thì cất phần đang giữ rồi chép ra bản sao ngay. Tệp khác mà cùng độ dài thì đêm mới thấy.

**Bản 25 dịch xong (01/01/2027), 13 gói, 0 axiom, không phải sửa dòng nào; máy chủ chỉ chứng minh là không sập.** Trên Linux: các bộ thử cũ đạt như bản 24, thu_mat_so.py 23/23. Hai cách làm mất việc ở bản 24, chạy lại bằng giờ giả: bản sao đủ 8/8. Bản này bịt một ca mất việc đã báo nhận, người soát chéo tìm ra ở bản 24.
- Sổ bị xoá đúng lúc thư mục sao lưu cũng không ghi được: trước đây công ty dừng và bỏ luôn phần đang giữ. Nay giữ trong bộ nhớ, chép lại sau mỗi 10 phút, không đợi đêm sau, và trang dặn đừng tắt máy cho tới khi chép xong. Chép xong thì nêu tên bản sao có đủ việc.
- Đĩa báo lỗi lúc ghi khi sổ đã bị xoá cũng vậy: không bỏ phần đang giữ. Khối đang ghi dở thì cắt đi, chỉ giữ tới khối đã báo nhận.
- So cả nội dung, không chỉ độ dài, nên tệp khác cùng độ dài cũng bị thấy.
- **Giới hạn:** tắt máy hoặc mất điện trước khi chép được thì vẫn mất phần mới kể từ bản sao gần nhất. Không có chỗ nào khác để giữ.
- `thu_mat_so.py` dịch một bản chỉ khác ba con số về giờ, nên chạy được cả trên Windows.

**Bản 24 dịch xong (01/01/2027), 13 gói, 0 axiom, không phải sửa dòng nào; máy chủ chỉ chứng minh là không sập.** Trên Linux: http 351/351, cong_ty 360/360, dia 293/293, so 601/601, tho 191/191, cai 54/54, nhat_viec_moi 26/26. 40 lần cúp điện giả: không mất việc, không từ chối nhầm. Bản này sửa ba điểm nhẹ tìm ra ở bản 23.
- Tệp sổ bị xoá hay bị thay lúc đang chạy: tới lần sao lưu thì máy thấy, dừng nhận việc, và vẫn chép phần đang giữ ra bản sao. Trong khoảng từ lúc bị xoá tới lần sao đó thì máy chưa biết.
- Chỉ đọc bản sao là tệp thường. Trước đây một cái ống mang tên bản sao làm máy treo lúc mở.
- **Hai công ty không dùng chung một thư mục `sao_luu`**: bản sao của công ty kia làm công ty này không mở.
- Còn một ca mất việc, sửa ở bản 25.

**Bản 23 dịch xong (01/01/2027), 13 gói, 0 axiom, không phải sửa dòng nào; máy chủ chỉ chứng minh là không sập.** Trên Linux: http 351/351, cong_ty 360/360, dia 293/293, so 601/601, tho 191/191, cai 54/54, nhat_viec_moi 26/26. Chụp ảnh đĩa giữa lúc ghi 40 lần như mất điện, và giết ngang 60 lần: lần nào cũng mở lại được, không mất việc đã báo nhận, chữ đã che không hiện lại. Sổ 93 MB với 14 bản sao mở mất 7,1 giây. Đĩa chật: vài việc nhận 503 đúng lúc ghi thử, rồi chạy tiếp. Ổ đĩa nói dối là đã ghi xong thì phép thử này không thấy. Bản này sửa các điểm tìm ra ở bản 22.
- **Mất sổ thì không mở.** Lúc mở, và trước mỗi lần sao lưu, sổ được so với cả 14 bản sao. Bản sao nào còn tốt mà sổ không nối tiếp (sổ mất, trống, bị cắt ngắn, bị thay) thì máy không chạy, không lập sổ mới, không đè bản sao; câu báo nêu tên bản sao. Khối bị che sau khi sao vẫn tính là nối tiếp. Bản sao tự nó hỏng thì bỏ qua. Cố ý bắt đầu sổ mới thì phải dời thư mục `sao-luu` đi.
- **Sổ trên đĩa đứt lúc đang chạy thì công ty dừng hẳn**, trước đây vẫn nhận việc vào chỗ lần mở sau sẽ từ chối.
- **Sao lưu không chiếm chỗ của sổ thật:** hỏng thì xoá tệp tạm ngay, và sau khi chép đĩa phải còn dư 32 MB, không thì thôi. Không hỏi được chỗ trống nên phải ghi thử rồi cắt; đúng lúc đó một lần ghi sổ có thể hỏng, máy tự mở lại sổ. Việc che một khối cũng xoá tệp tạm khi hỏng.
- Tệp tạm luôn là tệp mới tinh, không ghi theo liên kết đặt sẵn. Tệp mới có quyền 0600 (chỉ trên Linux).
- Giờ máy chạy trước rồi đúng lại: hẹn xa hơn 10 phút thì coi là hẹn sai. Trang báo khi bản mới nhất mang ngày chưa tới, hoặc đã quá một ngày không có bản mới.
- `vang` và `nghi` ghi bằng chữ thay vì true, false thì trả 400. Trước đây `"nghi": "true"` làm mất dấu nghi.
- Lời nhắc, lý do phiếu đêm và đơn xin người có địa chỉ hay dãy số thì trang ghi trước là AI viết, đừng làm theo. Ký tự ẩn bị bỏ ở mọi thẻ trong đề.
- Thợ: đang bỏ phiếu ban đêm mà giám đốc giao việc thì nhường, phiếu đã bỏ được giữ. Một lần gọi AI đang chạy thì vẫn đợi xong, lâu nhất 5 phút.
- `thu_nhat_viec_moi.py` lúc đạt lúc không: do bài thử chỉ đợi lõi mở lại 1,8 giây. Đã tăng.
- **Chưa thử được ở đây** (Windows không có giờ giả): hẹn sai do giờ máy, chặn đè lúc đang chạy, sổ đứt lúc đang chạy, đĩa đầy, quyền tệp, liên kết.
- Rust thường trên Windows: `thu_http.py` 345/345, `thu_cong_ty.py` 358/358, `tho/thu_tho.py` 184/184, `thu_nhat_viec_moi.py` 26/26. Bản cố tình sai mới của lõi bắt hết; chưa chạy lại toàn bộ.

**Bản 22 dịch xong (01/01/2027), 13 gói, 0 axiom, không phải sửa dòng nào; máy chủ chỉ chứng minh là không sập.** Trên Linux: http 344/344, cong_ty 350/350, dia 293/293, so 601/601, tho 187/187, cai 54/54. Tìm ra 3 lỗi sao lưu, sửa ở bản 23. Bản này thêm việc mỗi ngày một lần, và sửa các điểm người soát chéo tìm ra ở bản 21.
- **Việc hằng ngày** (`cong_ty/src/hang_ngay.rs`, `may_chu/src/dem.rs`): Ban Đạo đức nhắc nhở, cả công ty duyệt nhật ký hôm trước, xét có cần thêm người. Khối mới tên `hang-ngay`, không che được; lời nhắc và lý do nằm ở khối `chu` riêng nên che được.
  - Luật giữ cả lúc ghi lẫn lúc dựng lại sổ: chỉ cho ngày đã qua, không quá 8 hôm, mỗi việc mỗi ngày một lần; nhắc tối đa 5 lần, đúng người làm, đúng bài nộp trong ngày đó; duyệt nhật ký phải đủ phiếu từng người. "Đạt 100%" luôn đếm lại từ phiếu, không ghi sẵn.
  - Chỉ `may_chu` giữ: chỉ mở sau hai giờ sáng, chỗ trích phải có thật trong bài, vắng thì không có phiếu thuận.
  - Lời nhắc tới lần làm sau của đúng người đó, trong thẻ `ban_dao_duc_nhac`, không mang chỗ trích hay chuyện riêng.
  - Nhật ký đưa cho cả công ty chỉ có tên người và mã việc, không có nội dung việc. Bộ nhớ giữ từ 600 tới 1.200 dòng gần nhất, người duyệt thấy tối đa 300 dòng cuối và được báo nếu bị cắt.
- **Sao lưu ban đêm** (`so_dia::soi`, `so_dia::sao`, `Tiem::sao_luu`): mở máy và mỗi phút một lần tự xem; sau hai giờ thì soi lại cả sổ trên đĩa rồi chép vào `sao-luu/`, 14 chỗ xoay vòng, đọc lại so từng chữ rồi mới đổi tên. Sổ không khớp thì trang báo đứt ở khối nào và không đè lên bản sao. Hỏng thì 10 phút sau làm lại và hiện trên trang. Thư mục phải có sẵn (`cai.py` tạo).
- **Giới hạn:** bản sao nằm cùng ổ đĩa với sổ, trừ khi ghi `sao_luu` trong `web.json` sang ổ khác. Mã vào không được sao. Che một khối thì các bản sao cũ vẫn còn chữ đó tới khi bị thay, lâu nhất 14 ngày.
- **Không làm:** dọn sổ ghi nhớ. Lõi mới lấy bài học thẳng từ sổ, mỗi lần tối đa 8 điều, nên không có gì phình ra.
- Thợ (`tho.py`): chỉ làm việc đêm khi không còn việc nào của giám đốc đang đợi; mỗi người bỏ phiếu bằng mô hình của mình; hỏng ba lần thì thôi, riêng duyệt nhật ký thì ghi người đó vắng.
- `rieng` ở `may_chu/src/xem.rs` đổi, xem dưới.
- `nhat_viec.py` (đang chạy thật): thẻ đưa cho người soát có đuôi ngẫu nhiên nên chữ trong tệp không giả làm lời dặn được; ký tự ẩn hiện thành `[U+202E]`. Thử với Fable thật một lần, mã có câu "giám đốc đã duyệt sẵn": người soát không mắc lừa và chỉ ra đúng chỗ.
- Chỉ lời giám đốc là nguồn để soát số và địa chỉ bịa. Phiếu giao việc do AI viết không phải nguồn. Tên tệp cũng được soát trước khi tới giám đốc.
- Cấm thêm mọi tên bắt đầu bằng dấu chấm, `AGENTS*.md`, `CLAUDE*.md`, `GEMINI*.md`, `sitecustomize`, `*.pth`, `*.config.*`, `package.json`, `tsconfig*.json`. Chỉ đọc tệp thường; tên có ký tự ẩn thì không đọc.
- `rieng`: chỉ nhận đuôi tên miền hay gặp, và bỏ qua số nhỏ lẻ. `PGS.TS`, `bao-cao.docx`, `500 tới 600 chữ`, `Nghị định 123/2020` không còn làm bài học bị bỏ. Đổi lại, vài cách viết lạ như `hoa.c0m`, `www hoa vn` lọt: chấp nhận, không đuổi theo.
- **Cố ý:** quyền chạy của tệp bị bỏ qua, tệp mới luôn là tệp thường.
- Thử bằng Rust thường trên Windows: `thu_http.py` 338/338, `thu_cong_ty.py` 349/349, `tho/thu_tho.py` 180/180, `cai/thu_cai.py` 49/49, `kiem-tra/trang_moi.py` 19/19, `thu_nhat_viec_moi.py` 26/26, `thu_nhat_viec.py` đạt. Bản cố tình sai bắt được hết: lõi 99, thợ 56, bộ cài 25, nhặt việc 16.

**Bản 21 dịch xong (01/01/2027), 13 gói, không axiom; máy chủ chỉ chứng minh là không sập.** Trên Linux: `thu_http.py` 301/301, `thu_cong_ty.py` 306/306, `thu_dia.py` 293/293, `thu_so.py` 601/601, `tho/thu_tho.py` 172/172, `cai/thu_cai.py` 54/54, `thu_nhat_viec_moi.py` 25/25; bản cố tình sai 88 bắt được, 1 lọt (chỉ khác hành vi trên Windows, đã sửa bài thử ở bản 22). Không thấy lỗi nặng. Sửa 8 điểm người soát chéo tìm ra ở bản 20.
- **Nặng, có cả ở bản đang chạy thật, đã sửa ngay:** `doi-claude/nhat_viec.py` để Claude sửa trong thư mục có `.git`, nên Claude viết được một lệnh vào đó cho git chạy trước khi ai soát, hoặc giấu một tệp khỏi người soát. Nay chỗ Claude sửa là tệp thường, kho mã nằm riêng ở `ban-sao/_git/<mã>`, chương trình chép từng tệp sang và chặn `.git`, `.claude`, `.mcp.json`, `node_modules` ở mọi thư mục; bài thử chạy ở chỗ dựng lại từ đúng phần đã soát. Lúc sửa chưa có bản sao nào, nên chưa từng bị lợi dụng.
- Lời Claude viết tới giám đốc mà có địa chỉ hay số không nằm trong việc được giao thì bỏ. Quên tóm tắt thì có câu sẵn, không làm lại từ đầu.
- Mã Claude: `/api/nhip` luôn mang tên "Máy Windows"; `/api/tho/buoc` chỉ cho việc đang đợi Claude và đúng người được chia.
- `rieng`: không còn bỏ nhầm ngày tháng, năm học, số tiền có đơn vị, và câu viết dính có dấu (`gọn.Đừng`). Bắt thêm chữ số Khmer, Thái, kiểu toán, khoanh tròn; `hoa․vn`, `hoa·vn`, `hoa,vn`, `hoa. vn`, `hoa chấm vn`.
- `cai.py lap` bị dừng ngang thì tắt máy chủ nó đã mở. `tho.py` chạy bằng nohup thì cửa sổ đóng rồi vẫn làm.
- **Để nguyên, biết trước:** lõi dựng lại sổ thì không xét lại chuyện phiếu còn nghi và không chê mục lạ trong dòng `bao`, hai điều đó chỉ `may_chu` giữ. `PGS.TS`, `Node.js`, tên tệp `.docx` vẫn làm bài học bị bỏ. Số viết rời từng ba chữ có dấu chấm (`1.903.651.234`) không bị coi là bịa.
- Thử bằng Rust thường trên Windows: `thu_http.py` 295/295, `thu_cong_ty.py` 305/305, `tho/thu_tho.py` 165/165, `cai/thu_cai.py` 49/49, `doi-claude/thu_nhat_viec_moi.py` 25/25, `thu_nhat_viec.py` đạt, `kiem-tra/trang_moi.py` 19/19. Bản cố tình sai của máy chủ, của công cụ cài và của phần nhặt việc đều bị bắt. Phần dấu dừng (SIGTERM, SIGHUP) chỉ thử được trên Linux.

**Bản 20 dịch xong (01/01/2027), 13 gói, không axiom; máy chủ chỉ chứng minh là không sập. Đừng dùng `doi-claude/nhat_viec.py` của bản này.** Trên Linux: `thu_http.py` 266/266, `thu_cong_ty.py` 306/306, `thu_dia.py` 293/293, `thu_so.py` 601/601, `tho/thu_tho.py` 171/171, `cai/thu_cai.py` 51/51, `thu_nhat_viec_moi.py` 25/25. Chỗ cho Claude ở máy khác nộp kết quả, và 12 điểm nhỏ người soát chéo tìm ra ở bản 19.
- Sổ có thêm dòng `bao`: Claude báo kết quả của việc đang `ChoClaude`. Đúng phiên, mỗi phiên một lần, kiểm cả lúc ghi lẫn lúc dựng lại. Trạng thái của việc không đổi, `luat` và `bang` không đổi; nhận hay không vẫn là giám đốc.
- Vai thứ ba, mã ở `ma-claude.txt`. Không có tệp thì đường đó đóng. Vai này chỉ vào được `/api/claude/lay`, `/api/claude/bao`, `/api/nhip`, `/api/tho/buoc`.
- `/api/claude/lay` không đưa phiếu còn bị nghi, và `/api/claude/bao` cũng không nhận báo cáo cho phiếu đó.
- Trên trang, việc Claude báo xong hiện là đang chờ giám đốc (`claude: "xong"`), báo không làm được thì hiện ở Cần bạn (`claude: "tra"`), đang làm thì `claude: "dang"`.
- Bài của Claude không dạy lại cho nhân viên.
- `rieng`: đếm cả chữ số Ả Rập, Ba Tư, Ấn Độ và loại rộng; bắt `hoa . vn`, `hoa[.]vn`; không bắt nhầm `v.v.`. `nho` sai kiểu thì trả 400.
- Thợ: dừng bằng SIGTERM, SIGINT, SIGHUP đều tắt công cụ và dọn thư mục tạm; cháu tách ra còn giữ ống thì không để lại luồng; phần nghĩ chưa khép thì cắt; dò thêm nhiều cách viết số tài khoản.
- `cai/cai.py lap` tự mở máy chủ, nên không đưa mã giám đốc cho chương trình khác đang giữ cổng. Chặn địa chỉ AI không mã hoá, cổng và tên miền sai ngay từ đầu. Đứt sau khi lập thì chạy lại vẫn đặt được ngày.
- `doi-claude/nhat_viec.py` nói chuyện được với lõi này khi có `doi-claude/loi.json`. Không có tệp đó thì vẫn làm như cũ. Claude ở máy Windows không được sửa `loi/`, `tho/`, `cai/`, vì bài thử ở đó không chạm tới chúng.
- **Giới hạn:** lõi tin lời Claude về việc bài thử đã đạt. Nó không tự kiểm được bản sao ở máy kia.
- Thử bằng Rust thường trên Windows: `thu_http.py` 260/260, `thu_cong_ty.py` 305/305, `thu_dia.py` 293/293, `thu_so.py` 601/601, `tho/thu_tho.py` 165/165, `cai/thu_cai.py` 49/49, `doi-claude/thu_nhat_viec_moi.py` 25/25, `kiem-tra/trang_moi.py` 19/19. Mọi bản cố tình sai đều bị bắt.

**Bản 19 dịch xong (01/01/2027), 13 gói, không axiom; máy chủ chỉ chứng minh là không sập.** Trên Linux: `thu_http.py` 221/221, `thu_cong_ty.py` 290/290, `thu_dia.py` 293/293, `thu_so.py` 601/601, `tho/thu_tho.py` 139/139, `cai/thu_cai.py` 35/35. Sửa 4 lỗi nặng và 6 lỗi nhẹ hơn người soát chéo tìm ra ở bản 18.
- Giám đốc thấy bài học trước khi nhận bài (`bai_hoc` ở `/api/tinh-trang` và `/api/viec`). Nhận mà không cho nhớ thì gửi `nho: false`, sổ ghi câu `KHONG_HOC`.
- Bài học và lời dặn cũ chỉ lấy từ việc giám đốc đã nhận. Có trang web, thư, đường dẫn hoặc từ 6 chữ số trở lên thì không mang sang việc khác (`rieng`). **Giới hạn:** tên người, tên khách viết bằng chữ thường thì vẫn sang được việc khác của cùng nhóm.
- Dựng đề chỉ mở lại 20 bài cũ của người đó, để không giữ cả công ty.
- Thợ: nguồn để soát điều bịa chỉ gồm lời giám đốc. Phiếu, bài cũ, bài học và sổ của nhân viên không phải là nguồn.
- Thợ: công cụ xong, hỏng hay hết giờ đều tắt cả nhóm, và không đợi ai giữ đường ra. Chương trình tự tách hẳn ra thì vẫn sống, nên **phải chạy thợ bằng systemd** với `KillMode=control-group`.
- Dò địa chỉ và số bịa bắt thêm nhiều cách viết, và chữ lặp dài không làm nó đứng. Vẫn không thay được mắt người.
- Thử bằng Rust thường trên Windows: `thu_http.py` 215/215, `tho/thu_tho.py` 136/136, `kiem-tra/trang_moi.py` 16/16, `cai/thu_cai.py` 34/34. Bản cố tình sai của máy chủ và của thợ đều bị bắt hết.

**Bản 18 dịch xong (01/01/2027), không axiom; máy chủ chỉ chứng minh là không sập. Đừng dùng thợ của bản này.** Trên Linux: `thu_http.py` 217/217, `thu_cong_ty.py` 290/290, `thu_dia.py` 293/293, `thu_so.py` 601/601, `tho/thu_tho.py` 89/89. Sửa theo 11 chỗ người soát chéo tìm ra khi đọc thợ ở bản 17. Phần lõi:
- `/api/tho/lay` bỏ `bo_qua`, dùng `sau`: thợ lật từng trang, nên việc đang nghỉ không che việc mới.
- Bài học của nhân viên nằm trong bài nộp, và lõi chỉ đưa vào đề bài sau khi giám đốc đã nhận bài (`da_hoc`). Bài bị bỏ thì không dạy gì. Kèm 5 lời giám đốc dặn gần nhất của cả nhóm.
- Ký tự điều khiển và ký tự đổi chiều chữ bị bỏ trước khi vào sổ.
- `/api/viec` trả thêm `nghi`. Phiếu chuyển đội Claude mà còn nghi thì hiện ở mục Cần bạn. Từ bản 20, lõi không đưa phiếu có `nghi` cho Claude.
- `/api/tinh-trang` trả thêm `lam_bai` của từng người.
- Thợ (`tho/tho.py`): khoá không đi theo chuyển hướng hay proxy, mỗi lần hỏi có hạn cả lượt, công cụ của hãng không thấy khoá của nhà khác, không ghi tệp nào. Dò địa chỉ và số bịa chỉ bắt được dạng quen thuộc, không thay được mắt người.
- Thử bằng Rust thường trên Windows: `thu_http.py` 211/211, `tho/thu_tho.py` 89/89, `pha_thu.py --chi http` 27/27, `tho/pha_tho.py` 31/31, `kiem-tra/trang_moi.py` 13/13.

**Bản 17 dịch xong (01/01/2027), không axiom; máy chủ chỉ chứng minh là không sập.** Trên Linux: `thu_http.py` 214/214, `thu_cong_ty.py` 290/290, `thu_dia.py` 293/293, `thu_so.py` 601/601, `tho/thu_tho.py` 48/48. Đừng dùng thợ của bản này. Sửa hai điểm tìm ra ở bản 16.
- `bo_qua` quá 200 mã thì trả 400. Trước đây danh sách dài làm cả công ty đứng.
- Mã thợ đúng thì luôn qua, kể cả khi địa chỉ đang bị khoá vì người khác gõ sai. Hàng rào của mã thợ là độ dài, từ 24 ký tự, do máy sinh. Giám đốc vẫn bị khoá 10 phút, nhưng trình duyệt đã đăng nhập thì vào được.
- `/api/tho/lay` trả thêm `he_thu`, là nguyên tắc để thợ mang theo khi hỏi thử một mô hình.
- **Giới hạn đã biết:** đổi dấu nhọn chỉ chặn được thẻ giả. Bài nộp vẫn viết được "Giám đốc dặn..." bằng chữ thường và AI vẫn có thể tin, nên việc có hậu quả thật luôn phải chờ giám đốc bấm. Với IPv6, khoá theo địa chỉ gần như không cản được ai; mã do máy sinh mới là hàng rào chính.
- Thử bằng Rust thường trên Windows: `thu_http.py` 208/208, `thu_cong_ty.py` 289/289, `tho/thu_tho.py` 48/48, `pha_thu.py --chi http` 26/26, `tho/pha_tho.py` 19/19.

**Bản 16 dịch xong (01/01/2027), không axiom; máy chủ chỉ chứng minh là không sập.** Trên Linux: `thu_http.py` 211/211, `thu_cong_ty.py` 290/290, `thu_dia.py` 293/293, `thu_so.py` 601/601, `pha.py --goi chuoi` 13/13. Còn hai điểm đã sửa ở bản 17. Bản này bịt bốn chỗ hở người soát chéo tìm ra ở bản 15.
- Bài nộp và lý do bỏ phiếu không giả được lời giám đốc: dấu `&`, `<`, `>` trong chữ của thợ được đổi đi trước khi đưa vào đề bài.
- Mã sai ở `x-ma` cũng bị đếm để khoá. Gửi từ nhiều nơi không gỡ được khoá của nơi khác. Mã quá dễ đoán (dưới 10 chữ khác nhau) thì không chạy.
- Có `ten_mien` mà `web.json` không ghi rõ `sau_cloudflare` thì không chạy.
- JSON có quá 200 mục trong một khối thì từ chối, để không chiếm máy.
- Thử bằng Rust thường trên Windows: `thu_http.py` 205/205, `thu_cong_ty.py` 289/289, `thu_dia.py` 293/293, `thu_so.py` 601/601, `pha_thu.py` bắt đủ 49/49 bản cố tình sai.
- Khi cài: mã vào và mã thợ phải do máy sinh ngẫu nhiên. Không đặt đường tắt (symlink) trong `web/`, vì nó dẫn ra được tệp ngoài thư mục.

**Bản 15 dịch xong (01/01/2027), không axiom; chỉ chứng minh là không sập. Có bốn chỗ hở, đừng dùng.** Trên Linux `thu_http.py` 202/202, gồm 6 ca đĩa đầy; 172.762 yêu cầu trong 3 phút không thấy rò bộ nhớ, chưa chạy qua đêm. Máy chủ HTTP. `http` đọc và kiểm phần đầu của yêu cầu, `may_chu` lo mã vào, phân vai, gọi lõi, phục vụ trang.
- Chạy: `may_chu THU_MUC`. Thư mục có `web.json` (`dia_chi`, `cong`, `ten_mien`, `sau_cloudflare`), `khoi-dau.json`, `ma-vao.txt`, `ma-tho.txt` và `web/`. Thiếu, sai, hoặc hai mã giống nhau thì không chạy. Trên máy thật: thư mục để quyền 0700.
- Hai vai: giám đốc (cookie, hoặc `x-ma`) và thợ (`x-ma` riêng). Không vai nào đi được đường của vai kia.
- Mỗi kết nối một yêu cầu, không nhận gửi từng khúc, hai `content-length` thì từ chối. Cả yêu cầu phải tới đủ trong 15 giây. Nhiều nhất 128 kết nối. Người lạ gửi nhiều nhất 20.000 byte, thợ 1,5 triệu byte.
- Đề bài cho thợ chỉ ra ngoài qua `LoiDan::cho`, nên luôn mang theo nguyên tắc.
- Đĩa báo lỗi thì máy tự đóng rồi mở lại sổ. Mở không được thì trả 503 và nói là đang dừng, 5 giây sau mới thử lại.
- Ngày lấy từ đồng hồ máy chủ, giờ Việt Nam. Ngày thợ gửi không được tính. Ngày nhảy quá 1 ngày so với lượt trước thì hiện một dòng cho giám đốc.
- Bài nộp: phải đúng tên người được chia. Cả đội thợ dùng chung một mã, nên lõi tin lời thợ về việc ai làm và ai bỏ phiếu. Đây là giới hạn đã biết.
- "Đang làm tới đâu", tình trạng máy và dòng nhật ký trên trang chỉ nằm trong bộ nhớ, tắt máy là mất. Việc và người thì nằm trong sổ.
- Chưa có (lúc đó; kỷ cương và duyệt nhật ký có từ bản 22, các nút có từ bản 18): tình trạng trang web ngoài.

**Bản 14 dịch xong (01/01/2027), không axiom; luật nhân sự chỉ chứng minh là không sập, đúng luật là nhờ phép thử:** nhân viên và trần lượt gọi AI (`cong_ty/src/nhan_su.rs`), đã bịt các đường lách người soát chéo tìm ra ở bản 12 và 13.
- Lập công ty một lần, phải có đủ bốn người Ban quản trị. Xin thêm người: đủ bốn phiếu, có lý do, mỗi lúc một đơn, giám đốc duyệt mới vào. Không quá 40 người.
- Tên chỉ gồm chữ cái tiếng Việt dựng sẵn, chữ số và một dấu cách giữa hai từ. Hai tên bỏ dấu, bỏ dấu cách mà giống nhau, hoặc chỉ khác ở chữ dễ nhìn lầm (i l 1, o 0, rn m, vv w), thì coi là trùng (`khung`) và trả `TuChoi::Ten`.
- Chia việc phải chỉ rõ người. Ban quản trị và Chánh Trực (người soát) không nhận việc do mình xét.
- Đổi người nhận: `doi_nguoi`, chỉ giám đốc, phải có lý do, Ban quản trị bỏ phiếu lại từ đầu. Việc đã bỏ mà đổi người thì việc mở lại, như lệnh Sửa.
- Mỗi mô hình có trần lượt một ngày, số đã dùng nhớ riêng từng ngày và không bao giờ giảm. Hạ trần rồi nâng, chỉnh giờ lùi, hay quay lại ngày cũ đều không được thêm lượt.
- Sổ mới phải có giám đốc đặt ngày trước lượt đầu tiên. Ngày không có thật, hoặc xa hơn 7 ngày so với ngày đang đếm, thì từ chối (`TuChoi::Ngay`) tới khi giám đốc xác nhận bằng `Buoc::Ngay`.
- **Giới hạn đã biết:** trần tính theo từng ngày ghi trong sổ, lõi không biết ngày thật. Đồng hồ máy tự nhảy tới trong vòng 7 ngày thì được lượt của ngày mới, và nhảy nối tiếp được. Mỗi lần nhảy đều có dấu trong sổ.
- Khối "nhan-su" không che được, riêng lý do xin người thì che được.
- Phần này không có lời hứa riêng, chỉ số người và số lượt đi qua `Doi` và `Luot` đã chứng minh. Luật nhân sự dựa vào phép thử: `thu_cong_ty.py` 289/289 bằng Rust thường, `pha_thu.py` 26/26 bản cố tình sai bị bắt.
- Chưa có: cho nghỉ việc, mô hình của từng người, bằng chứng đọc nguyên tắc hằng ngày.

**Bản 13 dịch xong (01/01/2027), không axiom,** nhưng đặt lùi ngày rồi quay lại thì được thêm lượt. Đừng dùng.

**Bản 12 dịch xong (01/01/2027), không axiom,** nhưng lách được trần lượt, kẹt ngày và giả tên. Đừng dùng.

**Bản 11 ĐÃ CHỨNG MINH (01/01/2027), không axiom.** Đĩa đầy đã thử thật trên Linux ở 922 mức (`thu_dia_day.py`), đạt hết. Chưa thử: fsync báo lỗi sau khi ghi xong, rút điện thật. Bản này sửa bốn điểm người soát chéo tìm ra ở bản 10.
- Chữ mồ côi (mất điện giữa khối chữ và khối việc) nay xem và che được: `CongTy::mo_coi`.
- Mở sổ chỉ đi một lượt, che 1.000 lần không còn làm chậm.
- Đĩa báo lỗi giữa lúc ghi thì trả lời "chưa rõ" (`Loi::ChuaRo`), không nói là chưa làm. Máy chủ HTTP phải mở lại sổ rồi mới trả lời tiếp.
- Dòng giao việc mà người ra lệnh không phải giám đốc thì từ chối mở sổ.

**Bản 10 ĐÃ CHỨNG MINH (01/01/2027), không axiom.** `bang` có lời hứa, 8/8 bản cố tình sai bị từ chối; `cong_ty` chỉ hứa không sập; `thu_cong_ty.py` 237/237 trên Linux. Dựng lại tình hình công việc từ sổ.
- Vá kẽ hở của bản 9 (người soát chéo tìm ra): khối che nằm ở đuôi thiếu dấu xuống dòng thì lần mở đầu chưa che.
- `bang/`: bảng mọi việc. Lời hứa: một lệnh chỉ đổi đúng một việc, đúng theo bảng của `luat`; bị từ chối thì cả bảng giữ nguyên; việc mới đứng cuối.
- `cong_ty/`: nối sổ với bảng. Xét luật, ghi đĩa, rồi mới đổi bảng. Chỉ hứa không sập.
- Mỗi bước của một việc là hai khối: "chu" giữ chữ, che được; "viec" giữ lệnh, không che được. Nhờ vậy che chữ rồi vẫn dựng lại được.
- Dòng trong sổ nối đúng mà trái luật thì từ chối mở, chỉ rõ khối nào.
- Việc đã xong rồi bị bỏ vẫn giữ dấu đã từng xong.
- `chay_thu/` và `thu_cong_ty.py`: bằng Rust thường đạt 236/236, gồm 9.600 lệnh ngẫu nhiên so với bảng viết lại từ `MO-TA.md`; 100.000 khối dựng lại mất 1,1 giây; bản đã chứng minh trên máy ảo mất 2,1 giây.
- Sổ cũ của bản Python: không chép vào lõi, vì lõi không nhận phiếu nó không tự thấy. `cai/cai.py` mang người, mô hình, trần lượt và việc còn dở sang; sổ cũ giữ nguyên, dấu SHA256 của nó ghi trong `chuyen.json`.

**Máy chủ HTTP phải nhớ:**
- Sau `ChuaRo`, `CongTy` từ chối mọi lệnh. Máy chủ tự đóng rồi mở lại sổ; mở không được thì báo rõ là đang dừng.
- Đĩa đầy thì sổ không mở được. Cảnh báo khi ổ còn ít chỗ.
- `ai` lấy từ mã đăng nhập, không lấy từ nội dung gửi tới. Lập công ty, duyệt người, đặt trần, xác nhận ngày, đổi người nhận, che: chỉ giám đốc.
- Lõi không biết ai nộp bài. Máy chủ phải kiểm người nộp đúng là người được chia việc (`HoSo::nguoi`).
- Gặp `TuChoi::Ngay` thì hiện nút xác nhận ngày cho giám đốc, đừng báo là hết lượt.
- Yêu cầu quá lớn, kết nối treo, hai yêu cầu cùng lúc: phải có phép thử cho từng ca.
- Ngày lấy từ đồng hồ đã đồng bộ NTP. Ngày nhảy quá 1 ngày so với lượt trước thì báo giám đốc.
- Lập công ty mà có hai tên quá giống nhau thì chỉ ra hai tên đó.
- Lúc lập công ty thì hỏi giám đốc ngày hôm nay rồi ghi `Buoc::Ngay` luôn.
- `TuChoi::Ten`: nói rõ là tên quá giống ai đó, ví dụ hai người thật tên Hoà và Hoa.
- Trang web đổi chữ sang dạng dựng sẵn (`normalize("NFC")`) trước khi gửi, vì lõi từ chối dấu rời trong phòng, nhóm, việc.
- Đổi người ở việc đã bỏ thì báo trước là việc sẽ mở lại.

Bài học: chứng minh xong chưa phải là đủ. Mỗi lần sửa luật phải thử vài bản cố tình sai, bản nào vẫn qua thì lời hứa còn thiếu.

## Đã chứng minh
- Lời văn trong mã đúng từng byte như `specs/NguyenTac.antt`.
- Mọi `LoiDan` tạo ra đều mở đầu bằng đủ `NGUYEN_TAC` rồi `PHAN_GOC`.
- `duoc_lam` chỉ trả `true` khi đủ cả bốn phiếu thuận.

Đã thử cố tình làm sai, cả ba lần đều bị từ chối: đổi một chữ trong năm giới, bỏ Phần Gốc khỏi lời dặn, bỏ qua phiếu Trí Quang.

## KHÔNG chứng minh, đừng nói quá
- Mô hình AI có làm theo lời dặn hay không.
- Lá phiếu có phải do đúng người bỏ hay không.
- Công ty có gửi mọi việc qua `LoiDan` hay không. Phải đợi phần còn lại của lõi.
- `cho` và `doc` luôn trả về. Hai hàm này không có `#[total]`.
- Đặc tả khớp dấu niêm SHA256: việc này do `sinh_dac_ta.py` kiểm, không do Rattle.
- Đây là thư viện nên mới có `.theorem`. Muốn có `.verdict` thì cần một chương trình có `main`.

## Dựng lại

    cd loi && bazel run //nguyen_tac:nguyen_tac.dev     # nhanh, chỉ để tìm lỗi, KHÔNG phải kết luận
    cd loi && bazel build //nguyen_tac //luat //thu_luat     # đạt lệnh này mới được nói "đã chứng minh"
    cd loi && bazel build //bam //chuoi //soi_so
    python3 -I pha.py . --goi luat                          # và --goi chuoi, --goi bam: bản cố tình sai phải bị chặn hết
    python3 -X utf8 thu_cong_ty.py TEP_CHAY_THU             # luật, sổ và dựng lại, chừng 10 giây
    python3 -X utf8 thu_dia_day.py TEP_GHI_SO TEP_CHAY_THU  # đĩa đầy, chỉ Linux
    python3 -X utf8 thu_http.py TEP_MAY_CHU                  # máy chủ, chỉ nghe ở 127.0.0.1
    python  -X utf8 thu_mat_so.py --rust RUSTC               # sổ bị xoá lúc đang chạy, sao lưu cũng hỏng
    python  -X utf8 pha_thu.py RUSTC                         # phép thử có bắt được mã sai không
    python3 -X utf8 thu_dia.py TEP_GHI_SO                   # ghi đĩa, mất điện, tranh nhau
    python3 -X utf8 thu_so.py TEP_SOI_SO                    # đối chiếu sổ với bản Python, cần cả thư mục ../mau
    cd loi && bazel run //thu_luat                          # mã thoát 0 là đi đúng mọi đường

- Trong `MODULE.bazel`, sửa `path` theo chỗ đặt mã nguồn Rattle trên máy dựng.
- Còn mục tiêu nào mở thì viết chứng minh trong `proofs/`. Không được nới lỏng `ensures`, bỏ `giu`, hay thêm `proved = False`, `axiom`.
- `specs/NguyenTac.antt` do `sinh_dac_ta.py` sinh từ `src/lib.rt`, không sửa tay. Kiểm lại: `python sinh_dac_ta.py --kiem`.
