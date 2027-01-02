"""Sổ bị xoá hay bị thay lúc máy đang chạy, đúng lúc thư mục sao lưu cũng không ghi được.

    python -X utf8 thu_mat_so.py --rust RUSTC     # dịch tạm bằng Rust thường, KHÔNG phải chứng minh

Không đợi được 10 phút mỗi lần, nên bài này dịch một bản chỉ khác ba con số về giờ. Bản thật thì thử bằng giờ giả trên Linux.
"""
from __future__ import annotations
import json, shutil, sys, tempfile, time, traceback
from pathlib import Path

import thu_so
from thu_cong_ty import LAP
from thu_http import DAU, GD, MayChu

GIO = (("may_chu/src/tiem.rs", "const SAO_LAI: u64 = 600;", "const SAO_LAI: u64 = 2;"), ("may_chu/src/dem.rs", '"02:00"', '"00:00"'), ("may_chu/src/main.rs", "Duration::from_secs(60)", "Duration::from_millis(200)"))

def dich(rustc: str, tam: Path) -> Path:
    ma = tam / "loi"; shutil.copytree(thu_so.GOC, ma, ignore=shutil.ignore_patterns("bazel-*", "__pycache__"))
    for tep, cu, moi in GIO:
        s = (ma / tep).read_text("utf-8"); assert s.count(cu) == 1, (tep, cu, s.count(cu)); (ma / tep).write_text(s.replace(cu, moi), "utf-8", newline="\n")
    (tam / "ra").mkdir(); thu_so.GOC = ma; return thu_so.dich_rust(rustc, tam / "ra", "may_chu")

def main() -> int:
    tam = Path(tempfile.mkdtemp(prefix="thu-so-mat-")); loi: list[str] = []; dem: dict = {}; may: list[MayChu] = []; bat_dau = time.time(); chay = dich(sys.argv[2], tam)
    def xet(ten, dung, noi=""):
        dem[ten] = dem.get(ten, 0) + 1
        if not dung: loi.append(f"{ten} (dòng {sys._getframe(1).f_lineno}): {str(noi)[:500]}")
    def doi(h, dung, lau=12):
        """Hỏi trang tới khi câu trả lời đúng ý, hoặc hết giờ. Trả về lần hỏi cuối."""
        han = time.time() + lau
        while True:
            x = h.goi("/api/tinh-trang", None, GD)
            if dung(x) or time.time() > han: return x
            time.sleep(.1)
    def cong_ty(ten, co_cho):
        h = MayChu(chay, tam / ten); may.append(h); h.tat(); cho = h.thu / "sao-luu"; [p.unlink() for p in cho.iterdir()]
        if not co_cho: cho.rmdir()
        h.mo(); h.goi("/api/lap", {"nguoi": LAP[1]}, GD); return h, cho, h.thu / "so.jsonl"
    giao = lambda h, n: [x["ma"] for so, x in (h.goi("/api/giao", {"noi": f"việc đã báo nhận số {i}"}, GD) for i in range(n)) if so == 200]
    dung = lambda x: x[0] == 503
    try:
        # 1. Không có chỗ sao lưu, rồi sổ mất. Mỗi kiểu mất một công ty.
        for ten, mat in (("xoa", lambda t: t.unlink()), ("trong", lambda t: (t.unlink(), t.write_bytes(b""))), ("cung-dai", lambda t: (n := t.stat().st_size, t.unlink(), t.write_bytes(b"x" * n)))):
            h, cho, tep = cong_ty(ten, False); ma = giao(h, 8); x = doi(h, lambda x: x[0] == 200 and x[1]["sao_luu"]["loi"]); xet("chưa có chỗ sao thì báo mà vẫn chạy", len(ma) == 8 and x[0] == 200 and "Đĩa báo lỗi" in x[1]["sao_luu"]["loi"], (ten, ma, x))
            b = tep.read_bytes(); mat(tep); x = doi(h, lambda x: dung(x) and "Lý do" in x[1]["loi"]); xet("sổ mất thì dừng và dặn đừng tắt", dung(x) and "ĐỪNG tắt máy" in x[1]["loi"] and "Đĩa báo lỗi" in x[1]["loi"], (ten, x)); xet("dừng thì không nhận thêm", giao(h, 1) == [] and h.goi("/api/suc-khoe")[0] == 503, ten)
            time.sleep(5); cho.mkdir(); x = doi(h, lambda x: "nằm đủ trong bản sao" in x[1].get("loi", "")); ds = list(cho.iterdir()); xet("có chỗ lại thì chép đủ", len(ds) == 1 and ds[0].read_bytes() == b and ds[0].name in x[1]["loi"] and "ĐỪNG" not in x[1]["loi"], (ten, x, ds)); xet("vẫn dừng tới khi có người lấy sổ về", dung(h.goi("/api/tinh-trang", None, GD)) and (not tep.exists() or tep.read_bytes() != b), ten)
            if not ds: continue
            h.tat(); shutil.copy(ds[0], tep); h.mo(); xet("lấy bản sao về thì đủ việc", [h.goi(f"/api/viec/{m}", None, GD)[0] for m in ma] == [200] * 8 and len(giao(h, 1)) == 1 and thu_so.python_noi(tep, DAU)["nguyen"], ten)
        # 1b. Hôm nay sao lưu xong rồi, giữa ngày sổ mới mất: phải thấy ngay trong phút đó, không đợi đêm sau.
        h, cho, tep = cong_ty("giua-ngay", True); doi(h, lambda x: x[0] == 200 and x[1]["sao_luu"]["ngay"]); ma = giao(h, 5); time.sleep(1); xet("giữa ngày", h.goi("/api/tinh-trang", None, GD)[0] == 200); b = tep.read_bytes(); tep.unlink(); x = doi(h, lambda x: "nằm đủ trong bản sao" in x[1].get("loi", "")); ds = list(cho.iterdir()); xet("giữa ngày", len(ma) == 5 and dung(x) and len(ds) == 1 and ds[0].read_bytes() == b and ds[0].name in x[1]["loi"], (x, ds))
        # 2. Sổ còn nguyên mà chỗ sao lưu hỏng rồi có lại: không được dừng.
        h, cho, tep = cong_ty("lanh", False); ma = giao(h, 3); doi(h, lambda x: x[0] == 200 and x[1]["sao_luu"]["loi"]); cho.mkdir(); x = doi(h, lambda x: x[0] == 200 and x[1]["sao_luu"]["ngay"]); xet("sổ lành thì không dừng", x[0] == 200 and x[1]["sao_luu"]["loi"] == "" and len(giao(h, 1)) == 1 and len(list(cho.iterdir())) == 1, x)
        # 3. Sổ mất và đĩa báo lỗi lúc ghi: không được bỏ phần đang giữ. Chỉ Linux mới đặt được mức đĩa giả.
        if sys.platform == "linux":
            import resource, signal
            h, cho, tep = cong_ty("day", True); h.tat(); vo = resource.RLIM_INFINITY
            h.mo(preexec_fn=lambda: signal.signal(signal.SIGXFSZ, signal.SIG_IGN), restore_signals=False); x = doi(h, lambda x: x[0] == 200 and x[1]["sao_luu"]["ngay"]); xet("hôm nay đã sao lưu", x[0] == 200 and x[1]["sao_luu"]["ngay"], x)
            ma = giao(h, 2); resource.prlimit(h.p.pid, resource.RLIMIT_FSIZE, (tep.stat().st_size + 3000, vo)); tep.unlink(); ma += giao(h, 30); x = h.goi("/api/tinh-trang", None, GD); xet("ghi hỏng khi sổ đã mất", 2 <= len(ma) < 32 and dung(x) and "ĐỪNG tắt máy" in x[1]["loi"], (ma, x))
            time.sleep(3); resource.prlimit(h.p.pid, resource.RLIMIT_FSIZE, (vo, vo)); x = doi(h, lambda x: "nằm đủ trong bản sao" in x[1].get("loi", "")); ten = [p for p in cho.iterdir() if p.name in x[1]["loi"]]; xet("ghi hỏng khi sổ đã mất", len(ten) == 1, x)
            if ten: h.tat(); shutil.copy(ten[0], tep); h.mo(); xet("ghi hỏng khi sổ đã mất", [h.goi(f"/api/viec/{m}", None, GD)[0] for m in ma] == [200] * len(ma) and thu_so.python_noi(tep, DAU)["nguyen"], ma)
            # Đĩa đầy mà sổ còn nguyên thì không được coi là mất sổ: dọn đĩa xong là chạy tiếp.
            h, cho, tep = cong_ty("day-lanh", True); h.tat(); h.mo(preexec_fn=lambda: signal.signal(signal.SIGXFSZ, signal.SIG_IGN), restore_signals=False); resource.prlimit(h.p.pid, resource.RLIMIT_FSIZE, (tep.stat().st_size + 1500, vo)); ma = giao(h, 12); xet("đĩa đầy mà sổ còn", 0 < len(ma) < 12, ma)
            resource.prlimit(h.p.pid, resource.RLIMIT_FSIZE, (vo, vo)); x = doi(h, lambda x: x[0] == 200, 20); xet("đĩa đầy mà sổ còn", x[0] == 200 and len(giao(h, 1)) == 1 and all(h.goi(f"/api/viec/{m}", None, GD)[0] == 200 for m in ma), x)
    except Exception as e: xet("chạy hết bộ thử", False, f"{type(e).__name__}: {e}, từ dòng {[x.lineno for x in traceback.extract_tb(e.__traceback__)]}")
    finally:
        for x in may: x.tat()
    print("Đã thử:", json.dumps(dem, ensure_ascii=False)); print(*loi[:12], sep="\n"); print(f"{'ĐẠT' if not loi else 'HỎNG'}: {sum(dem.values()) - len(loi)}/{sum(dem.values())}, {time.time() - bat_dau:.0f} giây. Sổ giả ở {tam}"); return bool(loi)

if __name__ == "__main__": sys.exit(main())
