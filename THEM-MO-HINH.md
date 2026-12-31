# Thêm mô hình AI, thêm nhân viên

*To add a model: declare it in `mau/cau-hinh.json` under `ai.them`, give an agent its name, then run `python3 mau/cong_ty.py kiem`. On Windows use `py` instead of `python3`.*

Mọi lệnh dưới đây chạy trong thư mục vừa tải về. **Trên Windows, gõ `py` thay cho `python3`.**

## Tệp cấu hình ở đâu
Lệnh `lap` tạo ra **`mau/cau-hinh.json`**. Mở bằng trình soạn thảo chữ thường nào cũng được. Sửa xong thì tắt chương trình rồi chạy lại.

```bash
python3 mau/cong_ty.py lap
```

## Chỉ có một AI thì dùng cách này
Mọi nhân viên dùng chung một mô hình. Chạy được ngay, nhưng dễ cùng sai một kiểu.

```bash
python3 mau/cong_ty.py mot-mo-hinh TÊN-MÔ-HÌNH
python3 mau/cong_ty.py kiem
```

`kiem` hỏi mỗi mô hình một câu. Dòng cuối ghi **"Mọi mô hình đều gọi được."** là xong. Mô hình nào ghi **"CHƯA ĐƯỢC"** thì xem lại đăng nhập, địa chỉ hoặc khoá của mô hình đó.

Thay `TÊN-MÔ-HÌNH` bằng tên mà tài khoản của bạn gọi được:

| Tên | Gọi bằng | Ví dụ |
|---|---|---|
| `claude-…` | Claude Code đã đăng nhập trên máy | `claude-opus-5-6` |
| `gemini-…` | Antigravity CLI đã đăng nhập, xem tên bằng `agy models` | `gemini-4-neon-high` |
| `qwen` | AI chạy trong nhà, dù thật ra là mô hình gì | `qwen` |
| tên bạn tự khai | API của nơi khác, xem phần dưới | `ten-ban-dat` |

## AI chạy trong nhà
Sửa mục `ai.trong_nha`. Mọi máy chủ có API kiểu OpenAI đều dùng được, như Ollama, vLLM, llama.cpp, LM Studio:

```json
"trong_nha": { "dia_chi": "http://127.0.0.1:11434/v1", "mo_hinh": "tên-mô-hình-của-bạn" }
```

## Thêm một nhà cung cấp mới
Thêm mục `them` vào trong `ai`:

```json
"them": {
  "ten-ban-dat": {
    "dia_chi": "https://dia-chi-api/v1",
    "mo_hinh": "tên mô hình của nơi đó",
    "bien_khoa": "TEN_BIEN_KHOA",
    "tran_moi_ngay": 100
  }
}
```

- `bien_khoa`: tên biến môi trường giữ khoá. **Không ghi khoá vào tệp này.**
- `tran_moi_ngay`: số lượt gọi nhiều nhất trong một ngày, để không tốn quá tay. Hết lượt thì AI trong nhà làm thay.

Đặt khoá trong cùng cửa sổ dòng lệnh, trước khi chạy:

```bash
export TEN_BIEN_KHOA="khoá của bạn"        # Linux, macOS
```

```powershell
$env:TEN_BIEN_KHOA = "khoá của bạn"        # Windows PowerShell
```

Xong thì chạy `kiem` lại.

## Giao mô hình cho từng người
Trong `nhan_vien`, thêm `mo_hinh`:

```json
{ "ten": "Minh Triết", "phong": "Nghiên cứu", "nhom": "Tìm hiểu", "viec": "So sánh các cách làm.", "mo_hinh": "ten-ban-dat" }
```

Bốn người Ban quản trị là **Minh An, Kosalla, Diệu Âm, Trí Quang**. Nên cho họ bốn mô hình khác nhau. Họ luôn có mặt, cấu hình không bớt được.

## Thêm nhân viên
Thêm một dòng như trên vào `nhan_vien` rồi chạy lại.

Người viết bài hết lượt thì AI trong nhà viết thay, và tờ việc ghi rõ điều đó. Khi bỏ phiếu thì không ai bỏ thay ai.
