# Chạy công ty với lõi Rattle

*The Rattle core keeps the ledger and enforces the rules. The Python worker only calls AI models. To run it with your own model, change one line in the config. [English steps](#english-steps).*

Công ty có hai phần:

| Phần | Viết bằng | Lo việc gì |
|---|---|---|
| **Lõi** `loi/` | Rattle | Giữ luật, giữ sổ nối khối, phục vụ trang web. Không gọi AI |
| **Thợ** `tho/` | Python | Hỏi lõi có việc gì, gọi AI, nộp bài. Không quyết định gì |

Bản Python một mảnh trong `mau/` vẫn chạy được riêng, và dễ thử hơn. Muốn xem qua trước thì dùng bản đó theo [README](README.md).

## 1. Dịch lõi
Cần **Linux x86-64**, [Bazel](https://bazel.build) 9.3.1 và mã nguồn [Rattle](https://github.com/anthropics/rattle). Bản này dịch bằng Rattle commit `3237c149`.

1. Mở `loi/MODULE.bazel`, sửa `path` thành chỗ bạn để mã nguồn Rattle.
2. Chạy:

```bash
cd loi
bazel build //...
```

Lệnh này đạt thì mới được nói là đã chứng minh. Chương trình máy chủ nằm ở `loi/bazel-bin/may_chu/may_chu`.

**Chưa có Rattle mà muốn thử?** Mỗi bài thử nhận `--rust ĐƯỜNG-DẪN-RUSTC` để dịch tạm bằng Rust thường. Cách đó bỏ hết lời hứa, nên **không phải chứng minh**, chỉ để xem chạy thử.

## 2. Lập công ty và chọn mô hình
Chạy ở thư mục gốc của bản tải về:

```bash
python3 mau/cong_ty.py lap
python3 mau/cong_ty.py mot-mo-hinh TÊN-MÔ-HÌNH
```

**Đổi mô hình chỉ cần đổi `TÊN-MÔ-HÌNH`.** Tên nào dùng được, cách nối AI chạy trong nhà, và cách cho mỗi người một mô hình: xem [THEM-MO-HINH.md](THEM-MO-HINH.md).

## 3. Chuyển sang lõi Rattle
`../cong-ty-cua-toi` là thư mục mới, phải trống và nằm ngoài bản tải về.

```bash
python3 cai/cai.py dung mau ../cong-ty-cua-toi
python3 cai/cai.py lap ../cong-ty-cua-toi loi/bazel-bin/may_chu/may_chu
```

## 4. Chạy
Mở hai cửa sổ dòng lệnh:

```bash
loi/bazel-bin/may_chu/may_chu ../cong-ty-cua-toi/loi     # cửa sổ 1: lõi
python3 tho/tho.py ../cong-ty-cua-toi/tho                # cửa sổ 2: thợ
```

Mở http://127.0.0.1:8200 và dán mã trong `cong-ty-cua-toi/loi/ma-vao.txt`.

Muốn hỏi thử mô hình trước: `python3 tho/tho.py ../cong-ty-cua-toi/tho kiem`.

## Đổi mô hình về sau
Sửa `cong-ty-cua-toi/tho/tho.json` rồi mở lại thợ. Lõi và sổ không phải đụng tới.

```json
"mo_hinh": { "Minh An": "claude-opus-5-6", "Kosalla": "qwen" }
```

Người không có tên trong mục này thì dùng AI trong nhà. Mỗi nhóm mô hình có trần lượt gọi một ngày, đặt trên trang.

## Điều gì đã chứng minh, điều gì chưa
- **Đã chứng minh:** việc chưa đủ 4/4 phiếu thì không tới bước làm; chỉ giám đốc đưa được việc tới "xong"; giám đốc luôn dừng, sửa, bỏ được; không vượt trần lượt; mọi lời dặn do lõi soạn đều mở đầu bằng năm giới, lục hoà, Phần Gốc và hai bản làm rõ đã khoá; SHA-256 đúng theo chuẩn.
- **Chỉ chứng minh là không sập:** máy chủ web, ghi đĩa, luật nhân sự, việc hằng ngày. Đúng hay sai do bài thử.
- **Không chứng minh được:** AI có nói đúng không, và lá phiếu có do đúng mô hình đó bỏ không. Lõi tin lời thợ.

Ghi chép đầy đủ từng bản, kể cả lỗi đã gặp: [loi/DOC-TRUOC.md](loi/DOC-TRUOC.md). Đề bài và các đường API: [MO-TA.md](MO-TA.md).

## English steps
1. On Linux x86-64, install Bazel 9.3.1 and clone Rattle. Set `path` in `loi/MODULE.bazel`, then run `bazel build //...` inside `loi`.
2. Run `python3 mau/cong_ty.py lap`, then `python3 mau/cong_ty.py mot-mo-hinh <model>`. This is the only place you choose a model.
3. Run `python3 cai/cai.py dung mau ../my-company`, then `python3 cai/cai.py lap ../my-company loi/bazel-bin/may_chu/may_chu`.
4. Start the core with `loi/bazel-bin/may_chu/may_chu ../my-company/loi` and the worker with `python3 tho/tho.py ../my-company/tho`. Open http://127.0.0.1:8200.

**Proved:** the task rules, unanimous consent, call limits, the sealed preamble, and SHA-256. **Proved crash-free only:** the web server, disk layer, staff rules, and daily jobs. Tests cover their behaviour.
