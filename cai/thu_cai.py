"""Thử công cụ cài với một công ty cũ giả và máy chủ lõi thật. Chỉ ở 127.0.0.1, không tốn lượt AI nào.

    python -X utf8 thu_cai.py TEP_MAY_CHU
    python -X utf8 thu_cai.py --rust RUSTC     # dịch tạm bằng Rust thường, KHÔNG phải chứng minh
"""
from __future__ import annotations
import hashlib, http.server, json, os, shutil, signal, socket, subprocess, sys, tempfile, threading, time
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(GOC / x) for x in ("tho", "loi", "mau")]
import chuoi, thu_so, tho
from thu_http import HOM_NAY, MayChu
from thu_tho import GIA, AiGia

MA_CU = "Ab3dEfGh1jKlMn0pQrStUvWxYz-_9876"
VIEC = [("V-0001", "xong", "Viết lời chào cũ đã xong"), ("V-0002", "cho-phieu", "Viết lời chào khách mới"), ("V-0003", "cho-giam-doc", "Việc đang chờ giám đốc nhận"), ("V-0004", "dung", "Việc đã dừng từ trước"), ("V-0005", "cho-claude", "Sửa trang web cho gọn")]


def may_co_san(chay: Path, d: Path):
    """Như MayChu nhưng chạy đúng thư mục công cụ vừa dựng, không tự tạo tệp nào."""
    m = MayChu.__new__(MayChu); m.chay, m.thu, m.cong = chay, d, 0; m.mo(); return m
def cong_trong() -> int:
    with socket.socket() as s: s.bind(("127.0.0.1", 0)); return s.getsockname()[1]
def dau(d: Path) -> dict: return {str(p.relative_to(d)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(d.rglob("*")) if p.is_file()}


def main() -> int:
    bat_dau = time.time(); tam = Path(tempfile.mkdtemp(prefix="thu-so-cai-")); loi: list[str] = []; dem = 0; may = []
    chay = thu_so.dich_rust(sys.argv[2], tam, "may_chu") if sys.argv[1] == "--rust" else Path(sys.argv[1]).resolve()
    def xet(ten, dung, noi=""):
        nonlocal dem; dem += 1
        if not dung: loi.append(f"{ten} (dòng {sys._getframe(1).f_lineno}): {str(noi)[:500]}")
    def cai(*a) -> tuple[int, str]:
        r = subprocess.run([sys.executable, "-X", "utf8", os.environ.get("CAI_THU") or str(GOC / "cai" / "cai.py"), *map(str, a)], capture_output=True, text=True, encoding="utf-8"); return r.returncode, r.stdout + r.stderr
    def cu_moi(ten: str, sua=lambda c: None, ma=MA_CU, viec=VIEC) -> Path:
        d = tam / ten; d.mkdir(); [shutil.copy(GOC / "mau" / x, d) for x in ("cong_ty.py", "chuoi.py", "nguyen_tac.py", "lam_ro.py", "khoi-dau.json")]
        subprocess.run([sys.executable, "-X", "utf8", "-B", str(d / "cong_ty.py"), "lap"], check=True, capture_output=True, env={**os.environ, "CONG_TY": str(d)}); (d / "ma-vao.txt").write_text(ma + "\n")
        for so, trang, noi in viec: (d / "so" / "Việc").mkdir(exist_ok=True); (d / "so" / "Việc" / f"{so} Tên.md").write_text(f"---\nma: {so}\ntrang: {trang}\n---\n# Tên\n\n## Giám đốc giao\n{noi}\n", "utf-8")
        with (d / "so" / "Giao việc.md").open("a", encoding="utf-8") as f: f.write("- Lập bảng kiểm hoá đơn\n- ✔ Việc đã nhặt rồi\n")
        c = json.loads((d / "cau-hinh.json").read_text("utf-8")); sua(c); (d / "cau-hinh.json").write_text(json.dumps(c, ensure_ascii=False), "utf-8"); return d
    try:
        # 1. Dựng thư mục. Công ty cũ không đổi một byte, mã không bị in ra.
        cu = cu_moi("cu"); truoc = dau(cu); moi = tam / "moi"; cong = cong_trong(); so, ra = cai("dung", cu, moi, "--cong", cong, "--ten-mien", "CongTy.thu", "--claude"); xet("dựng", so == 0, ra); xet("cũ còn nguyên", dau(cu) == truoc)
        ma_tho = (moi / "tho" / "ma-tho.txt").read_text().strip(); xet("mã", (moi / "loi" / "ma-vao.txt").read_text().strip() == MA_CU and ma_tho == (moi / "loi" / "ma-tho.txt").read_text().strip() and len(ma_tho) >= 40 and ma_tho != MA_CU); xet("không in mã", MA_CU not in ra and ma_tho not in ra); ma_cl = (moi / "loi" / "ma-claude.txt").read_text().strip(); xet("mã Claude", len(ma_cl) >= 40 and ma_cl not in (MA_CU, ma_tho) and ma_cl not in ra and "ma-claude.txt" in ra, ra); xet("tên miền", json.loads((moi / "loi" / "web.json").read_text())["ten_mien"] == ["congty.thu"])
        if os.name != "nt": xet("quyền tệp", all((p.stat().st_mode & 0o077) == 0 for p in (moi, moi / "loi", moi / "tho", moi / "loi" / "ma-vao.txt", moi / "loi" / "ma-tho.txt", moi / "loi" / "ma-claude.txt", moi / "tho" / "ma-tho.txt", moi / "chuyen.json")))
        x = json.loads((moi / "chuyen.json").read_text("utf-8")); xet("26 người", len(x["nguoi"]) == 26); khong = {n["ten"] for n in x["nguoi"] if not n["lam_bai"]}
        xet("ai không nhận việc", khong == {"Minh An", "Kosalla", "Diệu Âm", "Trí Quang", "Chánh Trực", "Bảo Tín", "Từ Hoà", "Quảng Nghĩa", "Diệu Tâm"}, khong); xet("việc giao lại", [v["cu"] for v in x["giao_lai"]] == ["V-0002", "V-0005", "Giao việc.md"], x["giao_lai"]); xet("nhắc giám đốc", "V-0003" in ra and "V-0004" in ra and "V-0001" not in ra, ra)
        k = [json.loads(y) for y in (cu / "nhat-ky-khoi.jsonl").read_text("utf-8").splitlines()][-1]; xet("dấu sổ cũ", (x["so_cu"]["khoi_cuoi"], x["so_cu"]["ma_cuoi"], x["so_cu"]["sha256"]) == (k["so"], k["ma"], truoc["nhat-ky-khoi.jsonl"]))
        t = json.loads((moi / "tho" / "tho.json").read_text("utf-8")); xet("mô hình từng người", (t["mo_hinh"]["Kosalla"], t["mo_hinh"]["Diệu Hiền"], t["mo_hinh"]["An Lạc"], t["mo_hinh"]["Bảo Tín"], len(t["mo_hinh"])) == ("claude-fable-5-2", "gemini-4-neon-high", "qwen", "claude-opus-5", 26), t["mo_hinh"])

        # 2. Tự mở đúng máy chủ rồi lập. Ai khác giữ cổng đó thì không đưa mã cho họ. Chạy lại không giao trùng.
        so, ra = cai("lap", moi, tam / "khong-co"); xet("không có tệp máy chủ", so == 1 and "Không thấy" in ra, ra)
        nghe: list[bytes] = []
        class Ke(http.server.BaseHTTPRequestHandler):
            def log_message(s, *_): pass
            def do_GET(s): nghe.append(str(s.headers).encode()); s.send_response(200); s.end_headers(); s.wfile.write(b"{}")
            do_POST = do_GET
        ke = http.server.ThreadingHTTPServer(("127.0.0.1", cong), Ke); threading.Thread(target=ke.serve_forever, daemon=True).start(); so, ra = cai("lap", moi, chay); xet("kẻ khác giữ cổng", so == 1 and not nghe and "cổng" in ra, (ra, nghe)); ke.shutdown(); ke.server_close()
        m = may_co_san(chay, moi / "loi"); g = lambda d, t=None: m.goi(d, t, MA_CU); g("/api/lap", {"nguoi": x["nguoi"]}); m.tat()  # lần trước đứt ngay sau khi lập, chưa kịp đặt ngày
        so, ra = cai("lap", moi, chay); xet("lập", so == 0, ra); m.mo(); may.append(m); y = g("/api/tinh-trang")[1]; xet("lập lại sau khi đứt thì có ngày", y["ngay"] == HOM_NAY, y["ngay"]); so, ra = cai("lap", moi, chay); xet("máy chủ đang chạy sẵn", so == 1 and "tắt đi" in ra, ra); m.tat(); xet("đủ người", [n["ten"] for n in y["nhan_vien"]] == [n["ten"] for n in x["nguoi"]]); xet("ba việc", len(y["chua_chia"]) == 3, y["chua_chia"])
        if os.name != "nt":
            # Bị bảo dừng giữa chừng, dù máy chủ đã nói gì hay chưa, thì máy chủ mình mở cũng phải tắt theo.
            for noi, dau_dung in ((True, signal.SIGTERM), (True, signal.SIGHUP), (False, signal.SIGTERM)):
                pid = tam / "pid"; pid.unlink(missing_ok=True); gia = tam / "may-chu-gia"; gia.write_text(f"#!{sys.executable}\nimport os, socket, time\ns = socket.socket(); s.bind(('127.0.0.1', 0)); s.listen()\nif {noi}: print(f'Đang nghe ở 127.0.0.1:{{s.getsockname()[1]}}', flush=True)\nopen({str(pid)!r}, 'w').write(str(os.getpid())); time.sleep(60)\n", "utf-8"); gia.chmod(0o700)
                p = subprocess.Popen([sys.executable, "-X", "utf8", os.environ.get("CAI_THU") or str(GOC / "cai" / "cai.py"), "lap", str(moi), str(gia)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env={**os.environ, "PYTHONUTF8": "1"}, preexec_fn=lambda: signal.signal(signal.SIGHUP, signal.SIG_DFL)); han = time.time() + 20
                while time.time() < han and not (pid.exists() and pid.read_text()): time.sleep(0.1)
                time.sleep(0.5); p.send_signal(dau_dung); ma = p.wait(40); con = int(pid.read_text()); song = True
                try: os.kill(con, 0)
                except ProcessLookupError: song = False
                if song: os.kill(con, signal.SIGKILL)
                xet("bị bảo dừng thì tắt máy chủ", ma == 128 + dau_dung and not song, (noi, dau_dung, ma, song))
        xet("không in mã khi lập", MA_CU not in ra and ma_tho not in ra); n0 = (moi / "loi" / "so.jsonl").read_bytes(); so, ra = cai("lap", moi, chay); xet("chạy lại không đổi gì", so == 0 and (moi / "loi" / "so.jsonl").read_bytes() == n0, ra); xet("cũ vẫn nguyên", dau(cu) == truoc)
        xet("trần lượt", '"opus"' in n0.decode() and '"gemini"' in n0.decode() and '"nha"' in n0.decode()); (tam / "chep.jsonl").write_bytes(n0); k = chuoi.Chuoi(tam / "chep.jsonl", json.loads((moi / "loi" / "khoi-dau.json").read_text("utf-8"))).kiem(); xet("sổ mới nối đúng", k.get("nguyen") is True, k)

        m.mo(); t["loi"] = f"http://127.0.0.1:{m.cong}"
        # 3. Thợ chạy được ngay bằng cấu hình vừa dựng. Chỉ thay AI thật bằng AI giả.
        ai = AiGia(); gia = tam / "gia.py"; gia.write_text(GIA.replace("CONG", ai.goc), "utf-8"); t.update(claude=[sys.executable, str(gia)], agy=[sys.executable, str(gia)]); t["trong_nha"] |= {"dia_chi": ai.goc + "/v1", "tep_khoa": ""}; (moi / "tho" / "tho.json").write_text(json.dumps(t, ensure_ascii=False), "utf-8")
        im, that = open(os.devnull, "w", encoding="utf-8"), sys.stdout; sys.stdout = im
        try: th = tho.Tho(moi / "tho"); [th.vong() for _ in range(3)]
        finally: sys.stdout = that
        y = g("/api/tinh-trang")[1]; xet("thợ làm được", len(y["duyet"]) == 3, (y["duyet"], y["cho"], y["chua_chia"])); xet("bốn mô hình khác nhau bỏ phiếu", {h[0] for h in ai.hoi if "Bạn có thuận" in h[2]} == {"claude-opus-5-6", "claude-fable-5-2", "claude-opus-5-5", "claude-sonnet-5-5"}); xet("vẫn đọc sổ cũ", ai.dem("<loi_dan_chung>") > 0); xet("thợ không sửa sổ cũ", dau(cu) == truoc)

        # 4. Những lúc phải từ chối.
        xet("nơi mới có đồ", cai("dung", cu, moi)[0] == 1); (tam / "co-do").mkdir(); (tam / "co-do" / "la.txt").write_text("của người khác"); xet("không trộn vào đồ của người khác", cai("dung", cu, tam / "co-do")[0] == 1 and len(list((tam / "co-do").iterdir())) == 1); xet("lồng nhau", cai("dung", cu, cu / "moi")[0] == 1 and not (cu / "moi").exists()); xet("không phải công ty", cai("dung", tam, tam.parent / (tam.name + "-x"))[0] == 1)
        d = cu_moi("cu2", lambda c: c["ai"].update(them={"Mô hình lạ": {"dia_chi": "https://vi-du.vn/v1", "mo_hinh": "x"}})); so, ra = cai("dung", d, tam / "m2"); xet("tên mô hình có dấu", so == 1 and not (tam / "m2").exists(), ra)
        for i, (kieu, dc) in enumerate((("trong_nha", "http://10.1.1.9:8101/v1"), ("them", "http://ai.vi-du.vn/v1"))): d = cu_moi(f"cu-ho-{i}", lambda c: c["ai"].update(trong_nha={**c["ai"]["trong_nha"], "dia_chi": dc}) if kieu == "trong_nha" else c["ai"].update(them={"hang-b": {"dia_chi": dc, "mo_hinh": "x"}})); so, ra = cai("dung", d, tam / f"mho{i}"); xet("AI không mã hoá", so == 1 and "https" in ra and not (tam / f"mho{i}").exists(), ra)
        for x in (("--cong", "0"), ("--cong", "70000"), ("--cong", "tám"), ("--ten-mien", "https://a.vn"), ("--ten-mien", "a.vn/b"), ("--ten-mien", "a b.vn")): so, ra = cai("dung", cu, tam / "msai", *x); xet("tham số sai", so == 2 and not (tam / "msai").exists(), (x, ra))
        (tam / "rong").mkdir(mode=0o755); d = cu_moi("cu4", lambda c: c["ai"]["trong_nha"].update(khoa="KHOA-GHI-THANG")); so, ra = cai("dung", d, tam / "rong"); xet("khoá ghi thẳng", so == 0 and "không chép sang" in ra and "KHOA-GHI-THANG" not in ra and not any("KHOA-GHI-THANG" in p.read_text("utf-8", "replace") for p in (tam / "rong" / "tho" / "tho.json", tam / "rong" / "chuyen.json")), ra); xet("không xin thì không có mã Claude", not (tam / "rong" / "loi" / "ma-claude.txt").exists())
        if os.name != "nt": xet("thư mục trống có sẵn cũng đóng lại", (tam / "rong").stat().st_mode & 0o077 == 0)
        d = cu_moi("cu3", lambda c: (c["ai"].update(them={"hang-a": {"dia_chi": "https://vi-du.vn/v1", "mo_hinh": "x", "bien_khoa": "KHOA_A", "tran_moi_ngay": 7}}), c["nhan_vien"].append({"ten": "Huệ  Minh", "phong": "P", "nhom": "N", "viec": "V"})), ma="ngan", viec=[("V-0001", "moi", "x" * 601)]); cong = cong_trong(); so, ra = cai("dung", d, tam / "m3", "--cong", cong); xet("mã yếu, việc dài", so == 0 and "sinh mã mới" in ra and "601" in ra, ra)
        so, ra = cai("lap", tam / "m3", chay); xet("trùng tên thì không lập", so == 1 and "/api/lap" in ra, ra); p = tam / "m3" / "chuyen.json"; x = json.loads(p.read_text("utf-8")); x["nguoi"].pop(); p.write_text(json.dumps(x, ensure_ascii=False), "utf-8")
        so, ra = cai("lap", tam / "m3", chay); x = json.loads(p.read_text("utf-8")); xet("việc dài bị từ chối", so == 1 and "/api/giao" in ra and "moi" not in x["giao_lai"][0] and "hang-a" in x["da_tran"], ra); x["giao_lai"][0].update(noi="Việc đã rút ngắn lại"); p.write_text(json.dumps(x, ensure_ascii=False), "utf-8"); so, ra = cai("lap", tam / "m3", chay); xet("sửa rồi lập tiếp", so == 0, ra)
        x = json.loads(p.read_text("utf-8")); x["giao_lai"][0]["moi"] = "đang gửi"; p.write_text(json.dumps(x, ensure_ascii=False), "utf-8"); so, ra = cai("lap", tam / "m3", chay); xet("đứt giữa chừng thì hỏi", so == 1 and "Lần trước đứt" in ra, ra)
        x["giao_lai"] = []; x["nguoi"][5]["lam_bai"] = not x["nguoi"][5]["lam_bai"]; p.write_text(json.dumps(x, ensure_ascii=False), "utf-8"); so, ra = cai("lap", tam / "m3", chay); xet("lệch người thì dừng", so == 1 and "không giống" in ra, ra)
    finally: [m.tat() for m in may]
    print("\n".join(loi) + ("\nKHÔNG ĐẠT" if loi else "ĐẠT") + f": {dem - len(loi)}/{dem}, {time.time() - bat_dau:.0f} giây. Sổ giả ở {tam}"); return 1 if loi else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    if len(sys.argv) < 2: sys.exit(__doc__)
    sys.exit(main())
