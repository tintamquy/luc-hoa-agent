#!/usr/bin/env python3
"""Chuyển công ty từ bản Python sang lõi Rattle. Chỉ dùng thư viện có sẵn của Python 3.10 trở lên.

    python3 cai.py dung CONG_TY_CU NOI_MOI [--ten-mien TÊN] [--cong SỐ] [--claude]   dựng thư mục mới, chưa ghi gì vào lõi
    python3 cai.py lap NOI_MOI TEP_MAY_CHU                                           tự mở máy chủ, lập công ty, rồi tắt

`lap` tự mở máy chủ để biết chắc mình đang đưa mã giám đốc cho đúng chương trình, không phải cho ai đang giữ cổng đó.
`--claude` sinh thêm mã riêng cho Claude ở máy khác. Không có mã thì đường đó đóng.

`dung` tạo ra:
    NOI_MOI/loi         chạy: may_chu NOI_MOI/loi
    NOI_MOI/tho         chạy: python3 tho.py NOI_MOI/tho
    NOI_MOI/chuyen.json người, trần lượt, việc giao lại. Xem và sửa được trước khi `lap`.

Công ty cũ chỉ được đọc, không bị sửa. Sổ cũ giữ nguyên để tra lại. Việc đã xong không chép sang, vì lõi mới không nhận
phiếu mà nó không tự thấy. Việc còn dở thì giao lại từ đầu và Ban quản trị bỏ phiếu thật.
Đây là công cụ cài một lần, không phải phần của lõi. Luật nằm trong `loi/`.
"""
from __future__ import annotations
import argparse, datetime as dt, hashlib, http.client, importlib.util, json, os, re, secrets, shutil, signal, subprocess, sys, threading, unicodedata
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
SOAT = "Chánh Trực"
TRAN_NHA = 5000  # bản cũ không giới hạn AI trong nhà, lõi mới bắt buộc có một con số
DO = ("cho-phieu", "chua-thuan", "moi", "cho-claude")  # còn dở, giao lại được


def gon(x) -> str: return unicodedata.normalize("NFC", " ".join(str(x or "").split()))
def ghi(p: Path, x: str) -> None:
    """Chỉ tạo mới, chỉ chủ máy đọc được. Đã có thì báo lỗi chứ không ghi đè."""
    with os.fdopen(os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8", newline="\n") as f: f.write(x)
def ghi_json(p: Path, x) -> None: ghi(p, json.dumps(x, ensure_ascii=False, indent=2) + "\n")
def thay_json(p: Path, x) -> None: t = p.with_suffix(".tam"); t.unlink(missing_ok=True); ghi_json(t, x); t.replace(p)

def nap(ten: str, p: Path):
    sp = importlib.util.spec_from_file_location(ten, p); m = importlib.util.module_from_spec(sp); dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try: sp.loader.exec_module(m)
    finally: sys.dont_write_bytecode = dwb
    return m
def mo_cu(cu: Path):
    """Mở mã của bản cũ để lấy đúng bảng mô hình của nó. Chỉ nạp, không gọi hàm nào có ghi."""
    os.environ["CONG_TY"] = str(cu); return nap("cong_ty_cu", cu / "cong_ty.py")

def so_cu(cu: Path) -> dict:
    """Dấu của sổ cũ lúc chuyển, để sau này biết nó có bị sửa không."""
    p = cu / "nhat-ky-khoi.jsonl"
    if not p.exists(): return {}
    b = p.read_bytes(); k = json.loads(b.rstrip(b"\n").rsplit(b"\n", 1)[-1]); return {"sha256": hashlib.sha256(b).hexdigest(), "khoi_cuoi": k["so"], "ma_cuoi": k["ma"]}

def viec_cu(m) -> tuple[list[dict], list[str]]:
    """Việc giao lại, và những việc giám đốc nên xử ở bản cũ trước khi đổi."""
    lai, nhac = [], []
    for p in sorted((m.SO / "Việc").rglob("V-*.md")):
        if ".sync-conflict-" in p.name: nhac.append(f"{p.name}: tệp bị trùng do đồng bộ, không chuyển."); continue
        v = m.Viec(p); t, ma = v.d.get("trang", ""), v.d.get("ma", p.stem[:6])
        if t in DO: lai.append({"cu": ma, "noi": v.phan("Giám đốc giao").strip()})
        elif t == "cho-giam-doc": nhac.append(f"{ma} đang chờ bạn nhận hoặc trả lại ở bản cũ.")
        elif t != "xong": nhac.append(f"{ma} đang dừng, không chuyển.")
    for x in m.doc(m.GIAO).splitlines():
        if x.strip().startswith("-") and "✔" not in x and len(x.strip()) >= 8: lai.append({"cu": "Giao việc.md", "noi": x.strip()[1:].strip()})
    for x in m.doc(m.XIN).splitlines():
        if x.startswith("- [ ]"): nhac.append("Còn đơn xin thêm người chưa trả lời ở bản cũ, không chuyển.")
    for x in lai:
        if not 6 <= len(x["noi"]) <= 600: nhac.append(f"{x['cu']}: lời giao dài {len(x['noi'])} chữ, lõi mới nhận từ 6 tới 600. Sửa trong chuyen.json.")
    return lai, nhac

def dung(a) -> int:
    cu, moi = Path(a.cu).resolve(), Path(a.moi).resolve()
    if not (cu / "cong_ty.py").is_file() or not (cu / "cau-hinh.json").is_file(): sys.exit("Thư mục cũ phải có cong_ty.py và cau-hinh.json.")
    if moi == cu or cu in moi.parents or moi in cu.parents: sys.exit("Nơi mới phải nằm riêng, không lồng với công ty cũ.")
    if moi.exists() and any(moi.iterdir()): sys.exit("Nơi mới phải là thư mục trống.")
    if not (GOC / "mau" / "web" / "index.html").is_file(): sys.exit("Thiếu mau/web, hãy đóng gói lại cho đủ.")
    m = mo_cu(cu); c = json.loads((cu / "cau-hinh.json").read_text("utf-8"))
    if c.get("dot", 1) < 3: sys.exit("Công ty cũ chưa có đủ nhân viên của đợt 3. Chạy bản 0.8 một lần rồi hãy chuyển.")
    ai, them = c["ai"], c["ai"].get("them") or {}; tran = {"opus": c.get("tran_dau_nao_moi_ngay", 150), "gemini": c.get("tran_gemini_moi_ngay", 150), "nha": TRAN_NHA, **{t: x.get("tran_moi_ngay", 100) for t, x in them.items()}}
    la = [t for t in them if not re.fullmatch(r"[A-Za-z0-9_.:/-]{1,80}", t) or t in ("opus", "gemini", "nha", "qwen")]
    if la: sys.exit(f"Tên mô hình thêm vào không dùng được ở lõi mới: {', '.join(la)}. Chỉ chữ không dấu, số và - _ . : /")
    # Thợ không gửi đề bài và khoá qua đường hở. Biết ngay bây giờ còn hơn để tới lúc thợ không chịu chạy.
    [nap("tho_moi", GOC / "tho" / "tho.py").an_toan(x["dia_chi"]) for x in (ai["trong_nha"], *them.values())]
    nguoi = [{"ten": gon(n["ten"]), "phong": gon(n["phong"]), "nhom": gon(n["nhom"]), "viec": gon(n["viec"]), "lam_bai": n["ten"] not in (*m.TEN_BAN, SOAT) and n["phong"] not in m.KHONG_LAM_BAI} for n in c["nhan_vien"]]
    agy = next((str(p) for p in (*([Path(ai["agy"])] if ai.get("agy") else []), Path(shutil.which("agy") or "~/khong-co"), Path("~/.gemini/bin/agy"), Path("~/.local/bin/agy")) if p.expanduser().is_file()), "agy")
    lai, nhac = viec_cu(m); ma = (cu / "ma-vao.txt").read_text("utf-8").strip() if (cu / "ma-vao.txt").is_file() else ""; giu = len(ma) >= 24 and len(set(ma)) >= 10
    for x in ("", "loi", "loi/sao-luu", "tho"): (moi / x).mkdir(mode=0o700, parents=True, exist_ok=True); os.chmod(moi / x, 0o700)
    ghi(moi / "loi" / "ma-vao.txt", (ma if giu else secrets.token_urlsafe(32)) + "\n"); tho = secrets.token_urlsafe(32) + "\n"; [ghi(moi / x / "ma-tho.txt", tho) for x in ("loi", "tho")]
    if a.claude: ghi(moi / "loi" / "ma-claude.txt", secrets.token_urlsafe(32) + "\n"); nhac.append("Mã cho Claude ở máy khác nằm trong loi/ma-claude.txt. Chép tệp đó sang máy kia, đừng gửi qua tin nhắn.")
    ghi_json(moi / "loi" / "web.json", {"dia_chi": "127.0.0.1", "cong": a.cong, "ten_mien": [a.ten_mien] if a.ten_mien else [], "sau_cloudflare": bool(a.ten_mien)})
    shutil.copyfile(GOC / "mau" / "khoi-dau.json", moi / "loi" / "khoi-dau.json"); shutil.copytree(GOC / "mau" / "web", moi / "loi" / "web")
    ghi_json(moi / "tho" / "tho.json", {"loi": f"http://127.0.0.1:{a.cong}", "ten_may": next((x["ten"] for x in c.get("may", []) if x.get("kieu") == "day"), "DGX Spark"), "so": str(cu / "so"), "trong_nha": {"tep_khoa": "~/ai/api-key", **{k: v for k, v in ai["trong_nha"].items() if k in ("dia_chi", "mo_hinh", "tep_khoa")}}, "agy": [agy],
                                         "them": {t: {k: x[k] for k in ("dia_chi", "mo_hinh", "bien_khoa") if k in x} for t, x in them.items()}, "mo_hinh": {gon(n["ten"]): m.mo_hinh(n) for n in c["nhan_vien"]}})
    ghi_json(moi / "chuyen.json", {"luc": f"{m.bay_gio():%Y-%m-%d %H:%M}", "nguoi": nguoi, "tran": tran, "giao_lai": lai, "so_cu": so_cu(cu)})
    if ai.get("ngoai"): nhac.append("AI ngoài dùng cho việc khó (mục ngoai) không chuyển. Muốn dùng thì khai nó trong mục them.")
    if any(x.get("khoa") for x in (ai["trong_nha"], *them.values())): nhac.append("Khoá ghi thẳng trong cấu hình cũ không chép sang. Để khoá trong tệp (tep_khoa) hoặc biến môi trường (bien_khoa).")
    nhac.append(f"AI trong nhà nay có trần {TRAN_NHA} lượt một ngày. Trước đây không có.")
    if not giu: nhac.append("Mã vào cũ không đủ mạnh, đã sinh mã mới trong loi/ma-vao.txt.")
    print(f"Đã dựng: {len(nguoi)} người, {len(set(m.mo_hinh(n) for n in c['nhan_vien']))} mô hình, {len(lai)} việc giao lại.\n" + "\n".join(f"- {x}" for x in nhac) + "\nXem chuyen.json rồi chạy bước lap."); return 0

def mo_may_chu(tep: Path, loi: Path) -> tuple[subprocess.Popen, int]:
    """Mở đúng chương trình mình chỉ, đợi nó nói đang nghe ở cổng nào. Sổ đang có máy chủ khác mở, hay cổng đang bận, thì nó tự báo và thôi."""
    p = subprocess.Popen([str(tep), str(loi)], stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT); hen = threading.Timer(120, p.kill); hen.start()
    try: d = p.stdout.readline().decode("utf-8", "replace").strip()
    except BaseException: p.kill(); p.wait(); raise
    finally: hen.cancel()
    k = re.fullmatch(r"Đang nghe ở 127\.0\.0\.1:(\d+)", d)
    if not k: p.kill(); p.wait(); sys.exit(f"Máy chủ không mở được: {d or 'không nói gì'} Nếu nó đang chạy sẵn thì tắt đi rồi làm lại.")
    return p, int(k[1])

def lap(a) -> int:
    loi = Path(a.moi).resolve() / "loi"
    if not Path(a.may_chu).is_file(): sys.exit("Không thấy tệp máy chủ.")
    def dung_ngang(so, _) -> None: sys.exit(128 + so)
    # Bị bảo dừng, hay cửa sổ bị đóng, thì vẫn phải tắt máy chủ mình đã mở. Người gọi dặn bỏ qua dấu nào (nohup) thì theo.
    for x in ("SIGTERM", "SIGHUP"):
        if hasattr(signal, x) and signal.getsignal(getattr(signal, x)) != signal.SIG_IGN: signal.signal(getattr(signal, x), dung_ngang)
    p, cong = mo_may_chu(Path(a.may_chu).resolve(), loi)
    try: return lap_voi(a, cong)
    finally: p.terminate(); p.wait(30)

def lap_voi(a, cong: int) -> int:
    moi = Path(a.moi).resolve(); p = moi / "chuyen.json"; x = json.loads(p.read_text("utf-8")); ma = (moi / "loi" / "ma-vao.txt").read_text("utf-8").strip()
    def goi(duong: str, than=None) -> dict:
        # Mã giám đốc chỉ đi trong máy này.
        k = http.client.HTTPConnection("127.0.0.1", cong, timeout=30)
        try: k.request("GET" if than is None else "POST", duong, None if than is None else json.dumps(than, ensure_ascii=False).encode(), {"x-ct": "1", "x-ma": ma, "content-type": "application/json"}); r = k.getresponse(); b = r.read(4_000_000); so = r.status
        except (OSError, http.client.HTTPException) as e: sys.exit(f"Không nói chuyện được với máy chủ ({type(e).__name__}). Chạy lại là làm tiếp.")
        finally: k.close()
        try: y = json.loads(b)
        except ValueError: y = {}
        if so != 200 or not isinstance(y, dict): sys.exit(f"Lõi không nhận {duong}: {gon(y.get('loi') if isinstance(y, dict) else '')[:200] or so}")
        return y
    khuon = lambda ds: [(n["ten"], n["phong"], n["nhom"], n["viec"], n["lam_bai"]) for n in ds]
    if not goi("/api/tinh-trang")["nhan_vien"]: goi("/api/lap", {"nguoi": x["nguoi"]})
    t = goi("/api/tinh-trang"); co = t["nhan_vien"]
    if khuon(co) != khuon(x["nguoi"]): sys.exit("Người trong lõi không giống chuyen.json. Không làm tiếp.")
    if t["ngay"] == "0000-00-00": goi("/api/ngay", {"ngay": a.ngay or f"{dt.datetime.now(dt.timezone(dt.timedelta(hours=7))):%Y-%m-%d}"})
    for t, n in x["tran"].items():
        if t not in x.get("da_tran", []): goi("/api/tran", {"ten": t, "tran": n}); x.setdefault("da_tran", []).append(t); thay_json(p, x)
    for v in x["giao_lai"]:
        # Ghi trước khi gửi. Đứt giữa chừng thì báo để xem lại, không tự giao hai lần.
        if v.get("moi") == "đang gửi": sys.exit(f"Lần trước đứt lúc giao {v['cu']}. Xem trên trang: đã có thì ghi mã mới vào mục moi trong chuyen.json, chưa có thì xoá mục moi, rồi chạy lại.")
        if v.get("moi"): continue
        v["moi"] = "đang gửi"; thay_json(p, x)
        try: v["moi"] = goi("/api/giao", {"noi": v["noi"]})["ma"]
        except SystemExit as e:
            if str(e).startswith("Lõi không nhận"): del v["moi"]; thay_json(p, x)
            raise
        thay_json(p, x); print(f"{v['cu']} → {v['moi']}")
    print(f"Đã lập công ty: {len(co)} người, {len(x['tran'])} trần lượt, {len(x['giao_lai'])} việc giao lại."); return 0


def so_cong(x: str) -> int:
    if not re.fullmatch(r"[0-9]{1,5}", x) or not 1 <= int(x) <= 65535: raise argparse.ArgumentTypeError("cổng là số từ 1 tới 65535")
    return int(x)
def ten_mien(x: str) -> str:
    if x and not re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", x.lower()): raise argparse.ArgumentTypeError("tên miền viết trơn, ví dụ congty.vi-du.vn, không có https:// hay dấu /")
    return x.lower()


if __name__ == "__main__":
    for l in (sys.stdout, sys.stderr): l.reconfigure(encoding="utf-8")
    b = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); s = b.add_subparsers(dest="lenh", required=True)
    d = s.add_parser("dung"); d.add_argument("cu"); d.add_argument("moi"); d.add_argument("--ten-mien", type=ten_mien, default=""); d.add_argument("--cong", type=so_cong, default=8200); d.add_argument("--claude", action="store_true")
    l = s.add_parser("lap"); l.add_argument("moi"); l.add_argument("may_chu"); l.add_argument("--ngay", default="")
    a = b.parse_args(); sys.exit(dung(a) if a.lenh == "dung" else lap(a))
