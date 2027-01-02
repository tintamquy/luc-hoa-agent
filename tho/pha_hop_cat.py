"""Bản cố tình sai của hop_cat.py: thu_hop_cat.py phải bắt được. Không cần Linux, chỉ thử phần ngoài hộp."""
from concurrent.futures import ThreadPoolExecutor
import os, subprocess, sys, tempfile
from pathlib import Path

GOC = Path(__file__).resolve().parent; sys.stdout.reconfigure(encoding="utf-8")
SAI = [
    ("không mục đích mà vẫn có mạng", "if not s.mang and not cua_claude(ten):", "if False:"),
    ("tên na ná Claude thì cho qua", 'return ("." + ten).endswith(CUA_CLAUDE)', 'return ten.endswith(("anthropic.com", "claude.com", "claude.ai"))'),
    ("Claude cũng bị chặn", 'return ("." + ten).endswith(CUA_CLAUDE)', "return False"),
    ("sổ đầy vẫn nối", "if len(s.da_ghi) >= GHI_NHIEU:", "if False:"),
    ("không ghi được sổ vẫn nối", "            if s.so:\n", "            if s.so and s.so.parent.exists():\n"),
    ("nối rồi mới ghi, hỏng thì sổ không biết", "s._duoc(ten); r = socket.create_connection((s.tra(ten), s.cong), 15)", "r = socket.create_connection((s.tra(ten), s.cong), 15); s._duoc(ten)"),
    ("không có mạng mà vẫn có công cụ mạng", "TAO + TAO_MANG * mang", "TAO + TAO_MANG"),
    ("nối được máy trong nhà", ".is_global and not", ".version and not"),
    ("cổng nào cũng qua", r"\.?:443 HTTP", r"\.?:\d+ HTTP"),
    ("lời dặn cũ viết hoa thì sót", "if t.lower() in CAU_HINH", "if t in CAU_HINH"),
    ("sót kho git", 'CAU_HINH = {".git", ', "CAU_HINH = {"),
    ("git vẫn nhận lệnh cài sẵn", '"CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1", **GIT,', '"CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1", "GIT_CONFIG_COUNT": "0",'),
    ("git vẫn nhận kho có bộ lọc", 'GIT = {"GIT_DIR": "/khong-co", ', "GIT = {"),
    ("không dọn được thì bỏ qua", "os.walk(thu_muc, onerror=ket)", "os.walk(thu_muc)"),
    ("im lặng mãi vẫn giữ chỗ", "IM_LANG if len(dich) == 2 else", "1e9 if len(dich) == 2 else"),
    ("nửa đóng mãi vẫn giữ chỗ", "else NUA_DONG)", "else 1e9)"),
    ("đang nói mà cũng cắt", "                    luc = time.time()\n", ""),
    ("khoá nằm trong lệnh", 'str(thu_muc), VIEC, "--ro-bind"', 'str(thu_muc), VIEC, "--setenv", "K", "khoa-bi-mat-de-thu", "--ro-bind"'),
    ("đi theo đường tắt khi liệt kê", "stat.S_ISREG(os.lstat(p).st_mode)", "stat.S_ISREG(os.stat(p).st_mode)") if os.name != "nt" else ("việc nào cũng mở hộp được", 'if os.name == "nt" or not hasattr(socket, "AF_UNIX"): return', 'if os.name == "nt": return ""\n    if not hasattr(socket, "AF_UNIX"): return'),
]


def mot(y: tuple[str, str, str]) -> tuple[str, bool, str]:
    """Chữ cần thay để trống là bản đối chứng."""
    ten, a, b = y; goc = (GOC / "hop_cat.py").read_text("utf-8")
    if a and goc.count(a) != 1: return ten, True, f"mẫu khớp {goc.count(a)} chỗ, phải viết lại"
    with tempfile.TemporaryDirectory(prefix="pha-thu-hop-", ignore_cleanup_errors=True) as t:
        (Path(t) / "hop_cat.py").write_text(goc.replace(a, b) if a else goc, "utf-8")
        try: r = subprocess.run([sys.executable, "-X", "utf8", str(GOC / "thu_hop_cat.py")], capture_output=True, text=True, encoding="utf-8", env={**os.environ, "THO_THU": t}, timeout=240)
        except subprocess.TimeoutExpired: return ten, True, "treo quá 240 giây, chưa kết luận được"
        cuoi = (r.stdout.strip() or r.stderr.strip() or "?").splitlines()[-1][:110]
        return ten, r.returncode == 0, cuoi


if __name__ == "__main__":
    _, dat, cuoi = mot(("đối chứng", "", "")); print("ĐỐI CHỨNG", "đạt" if dat else "HỎNG", "→", cuoi, flush=True)
    if not dat: sys.exit(1)
    with ThreadPoolExecutor(6) as f: kq = list(f.map(mot, SAI))
    for ten, lot, cuoi in kq: print("LỌT     " if lot else "BẮT ĐƯỢC", ten, "→", cuoi)
    sot = sum(x for _, x, _ in kq); print("ĐẠT" if not sot else f"KHÔNG ĐẠT: {sot} bản lọt"); sys.exit(1 if sot else 0)
