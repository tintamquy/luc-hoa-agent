"""Cố tình làm hỏng cai.py từng chỗ một, phép thử phải bắt được hết.

    python -X utf8 pha_cai.py RUSTC
"""
from __future__ import annotations
import os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

GOC = Path(__file__).resolve().parent
SAI = [
    ("giao lại cả việc đã xong", '"moi", "cho-claude")', '"moi", "cho-claude", "xong")'),
    ("không nhắc việc chờ nhận", 'elif t == "cho-giam-doc": nhac.append', 'elif t == "cho-giam-doc": str'),
    ("Công đoàn cũng nhận việc", ' and n["phong"] not in m.KHONG_LAM_BAI', ""),
    ("mã thợ là mã giám đốc", 'tho = secrets.token_urlsafe(32) + "\\n"', 'tho = ma + "\\n"'),
    ("in mã ra màn hình", 'print(f"Đã dựng: ', 'print(f"{ma} Đã dựng: '),
    ("mã yếu vẫn dùng", "giu = len(ma) >= 24 and len(set(ma)) >= 10", "giu = True"),
    ("lấy lại việc đã nhặt", 'and "✔" not in x ', ""),
    ("giao trùng khi chạy lại", 'if v.get("moi"): continue', "pass"),
    ("đứt giữa chừng vẫn giao", 'if v.get("moi") == "đang gửi": sys.exit', 'if v.get("moi") == "đang gửi": str'),
    ("lệch người vẫn làm tiếp", 'if khuon(co) != khuon(x["nguoi"]): sys.exit', 'if khuon(co) != khuon(x["nguoi"]): str'),
    ("ghi vào công ty cũ", "    m = mo_cu(cu); c = json", "    m = mo_cu(cu); m.nhat_ky('chuyển đi'); c = json"),
    ("nơi mới lồng trong nơi cũ", "moi == cu or cu in moi.parents or moi in cu.parents", "moi == cu"),
    ("ghi đè nơi đã có đồ", "if moi.exists() and any(moi.iterdir()): sys.exit", "if moi.exists() and any(moi.iterdir()): str"),
    ("mọi người chung một mô hình", 'gon(n["ten"]): m.mo_hinh(n)', 'gon(n["ten"]): "qwen"'),
    ("quên đặt trần", 'goi("/api/tran", {"ten": t, "tran": n}); ', ""),
    ("quên đặt ngày", 'goi("/api/ngay", {"ngay": a.ngay or ', 'str({"ngay": a.ngay or '),
    ("đưa mã cho kẻ đang giữ cổng", "    if not k: p.kill(); p.wait(); sys.exit(", "    if not k: p.kill(); p.wait(); return p, json.loads((loi / 'web.json').read_text('utf-8'))['cong']\n    if not k: sys.exit("),
    ("AI không mã hoá mà vẫn dựng", '.an_toan(x["dia_chi"]) for x in', '.gon(x["dia_chi"]) for x in'),
    ("chỉ xét AI trong nhà", 'for x in (ai["trong_nha"], *them.values())]', 'for x in (ai["trong_nha"],)]'),
    ("cổng nào cũng nhận", "or not 1 <= int(x) <= 65535", ""),
    ("tên miền nào cũng nhận", "if x and not re.fullmatch", "if False and not re.fullmatch"),
    ("bỏ khoá cũ mà không nói", 'if any(x.get("khoa") for x in', "if any(False for x in"),
    ("mã Claude là mã thợ", '"ma-claude.txt", secrets.token_urlsafe(32) + "\\n")', '"ma-claude.txt", tho)'),
    ("không xin vẫn mở đường cho máy khác", "if a.claude: ghi", "if True: ghi"),
    *([("bị bảo dừng mà máy chủ còn chạy", 'for x in ("SIGTERM", "SIGHUP"):', "for x in ():"), ("dừng lúc máy chủ chưa kịp nói thì bỏ quên nó", "    except BaseException: p.kill(); p.wait(); raise\n", "")] if os.name != "nt" else []),
    ("việc bị từ chối thì kẹt", 'del v["moi"]; thay_json(p, x)', "pass"),
]


def main() -> int:
    goc = (GOC / "cai.py").read_text("utf-8"); tam = Path(tempfile.mkdtemp(prefix="pha-thu-cai-")); sys.path[:0] = [str(GOC.parent / "loi"), str(GOC.parent / "mau")]
    import thu_so
    chay = thu_so.dich_rust(sys.argv[1], tam, "may_chu")
    def mot(i: int) -> tuple[bool, str]:
        ten, cu, moi = SAI[i] if i >= 0 else ("đối chứng", "", "")
        if cu and goc.count(cu) != 1: return False, f"HỎNG MẪU {i + 1} {ten}"
        # Nằm trong cùng độ sâu như bản thật, để tìm thấy mau/web.
        d = tam / str(i) / "cai"; d.mkdir(parents=True); ban = (goc.replace(cu, moi) if cu else goc).replace("GOC = Path(__file__).resolve().parent.parent", f"GOC = Path({str(GOC.parent)!r})"); (d / "cai.py").write_text(ban, "utf-8")
        try: compile(ban, "cai.py", "exec")
        except SyntaxError: return False, f"HỎNG MẪU {i + 1} {ten}: sai cú pháp"
        r = subprocess.run([sys.executable, "-X", "utf8", str(GOC / "thu_cai.py"), str(chay)], capture_output=True, text=True, encoding="utf-8", env={**os.environ, "CAI_THU": str(d / "cai.py")}); dong = (r.stdout.strip() or r.stderr.strip().splitlines()[-1]).splitlines()[0]
        return r.returncode != 0, f"{'BẮT ĐƯỢC' if r.returncode else 'LỌT     '} {i + 1} {ten} → {dong[:110]}"
    # Bản chép không sửa gì phải đạt, không thì mọi chữ BẮT ĐƯỢC đều vô nghĩa.
    hong, noi = mot(-1); print("ĐỐI CHỨNG", "HỎNG" if hong else "đạt", "→", noi.partition(" → ")[2] or noi, flush=True)
    if hong: return 1
    with ThreadPoolExecutor(6) as f: kq = list(f.map(mot, range(len(SAI))))
    print("\n".join(x for _, x in kq)); sai = sum(not b for b, _ in kq); print(f"KHÔNG ĐẠT: {sai} bản lọt" if sai else "ĐẠT"); return 1 if sai else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2: sys.exit(__doc__)
    sys.exit(main())
