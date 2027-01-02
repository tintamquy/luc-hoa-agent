"""Trang 3D của Công ty Lục Hoà Agent: nhìn ai đang làm gì, giao việc, duyệt. Chỉ dùng thư viện có sẵn của Python.

Vào bằng mã riêng trong tệp ma-vao.txt. Đường vào nhanh: http://<máy>:8200/#<mã>. Mã nằm sau dấu #, nên không bị gửi trong địa chỉ.
"""
from __future__ import annotations
import hashlib, hmac, http.server, json, os, re, secrets, shutil, threading, time, urllib.request
from pathlib import Path

KIEU = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".woff2": "font/woff2", ".svg": "image/svg+xml"}
NHIP: dict[str, dict] = {}
SAI: dict[str, list[float]] = {}


def ma_vao(goc: Path) -> str:
    p = goc / "ma-vao.txt"
    if not p.exists():
        with os.fdopen(os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w", encoding="utf-8") as f: f.write(secrets.token_urlsafe(24) + "\n")
    return p.read_text("utf-8").strip()

def tuoi_gb(x: int) -> int: return round(x / 1_000_000_000)

def do_day(m) -> dict:
    d = shutil.disk_usage(m.GOC); ra = {"song": True, "dia_trong": tuoi_gb(d.free), "dia_tong": tuoi_gb(d.total)}
    try: ra["tai"] = round(os.getloadavg()[0] / (os.cpu_count() or 1) * 100)
    except (OSError, AttributeError): pass
    try:
        t = {x.split(":")[0]: int(x.split()[1]) for x in Path("/proc/meminfo").read_text().splitlines()}; ra["ram"] = round((1 - t["MemAvailable"] / t["MemTotal"]) * 100)
    except (OSError, KeyError, ValueError, IndexError): pass
    try:
        with urllib.request.urlopen(re.sub(r"/v1/?$", "", m.cau_hinh()["ai"]["trong_nha"]["dia_chi"]) + "/health", timeout=4) as f: ra["ghi"] = "AI miễn phí đang chạy" if f.status == 200 else "AI miễn phí không trả lời"
    except OSError: ra["ghi"] = "AI miễn phí không trả lời"; ra["lo"] = True
    if d.free / d.total < 0.1: ra["lo"] = True
    return ra

def tham_may(m) -> None:
    """Mỗi phút hỏi thăm từng máy. Máy Windows thì tự báo về, vì nó nằm sau tường lửa."""
    while True:
        for x in m.cau_hinh().get("may", m.MAC_DINH["may"]):
            try:
                if x["kieu"] == "day": NHIP[x["ten"]] = {**do_day(m), "luc": time.time()}
                elif x["kieu"] == "nhip" and (d := m.doc_json(m.SO / ".nhip-windows.json")) and isinstance(d.get("luc"), (int, float)):
                    # Máy Windows báo sống qua sổ đồng bộ, năm phút một lần.
                    NHIP[x["ten"]] = {"song": True, "luc": min(d["luc"], time.time()), "ghi": " ".join(str(d.get("ghi", "")).split())[:120], **{k: int(d[k]) for k in ("dia_trong", "dia_tong") if isinstance(d.get(k), (int, float))}}
                elif x["kieu"] == "hoi":
                    l = time.time()
                    try:
                        with urllib.request.urlopen(urllib.request.Request(x["dia_chi"], headers={"user-agent": "cong-ty-agent"}), timeout=10) as f: ok = f.status == 200
                    except OSError: ok = False
                    NHIP[x["ten"]] = {"song": ok, "luc": time.time(), "ghi": ("Web chạy tốt" if time.time() - l < 2 else "Web đang chậm") if ok else "Web không trả lời"}
            except Exception as e: print("Thăm máy:", x.get("ten"), e, flush=True)
        time.sleep(60)

def tinh_trang(m) -> dict:
    c = m.cau_hinh(); nay = time.time()
    with m.KHOA: vs = m.cac_viec(); xin = [x for x in m.doc(m.XIN).splitlines() if x.startswith("- [ ]")]; giao = [x.strip()[1:].strip() for x in m.doc(m.GIAO).splitlines() if x.strip().startswith("-") and "✔" not in x and len(x.strip()) >= 8]
    def the(v) -> dict: return {"ma": v.d.get("ma", ""), "ten": re.sub(r"^V-\d+ ", "", v.p.stem), "nguoi": v.d.get("nguoi", ""), "trang": v.d.get("trang", ""), "claude": v.d.get("claude", "") if v.d.get("claude_lan") == v.d.get("lan") else "", "tom": v.phan("Tóm tắt"), "de_y": [x[2:] for x in v.phan("Cần để ý").splitlines() if x.startswith("- ") and x != "- Không có."], "phieu": int(v.d.get("phieu", "0")), "ban": [x[2:] for x in v.phan("Ban quản trị").splitlines() if x.startswith("- ")], "nghi": "vẫn còn nghi" in (v.phan("Diễn biến").splitlines() or [""])[-1]}
    dem = {t: sum(1 for v in vs if v.d.get("trang") == t) for t in m.TRANG}
    ai = []
    for n in c["nhan_vien"]:
        d = m.DANG.get(n["ten"]); ai.append({"ten": n["ten"], "phong": n["phong"], "nhom": n["nhom"], "viec": n["viec"], "xong": sum(1 for v in vs if v.d.get("nguoi") == n["ten"] and v.d.get("trang") == "xong"), "cho": sum(1 for v in vs if v.d.get("nguoi") == n["ten"] and v.d.get("trang") in ("moi", "cho-phieu")), **({"dang": {**d, "tu": round(nay - d["tu"])}} if d else {})})
    may = [{"ten": x["ten"], "vai": x["vai"], **{k: v for k, v in (NHIP.get(x["ten"]) or {"song": None}).items() if k != "luc"}, "tu": round(nay - NHIP[x["ten"]]["luc"]) if x["ten"] in NHIP else None} for x in c.get("may", m.MAC_DINH["may"])]
    for x in may:
        if x["tu"] is not None and x["tu"] > (900 if x["ten"] == "Máy Windows" else 200): x["song"] = False; x["ghi"] = f"Không thấy tin từ {x['tu'] // 60} phút trước"
    gan = lambda t: [the(v) for v in vs if v.d.get("trang") == t]
    return {"nhan_vien": ai, "may": may, "duyet": gan("cho-giam-doc"), "claude": gan("cho-claude"), "cho": gan("cho-phieu") + gan("moi"), "chua_thuan": gan("chua-thuan"), "nguyen_tac": m.NGUYEN_TAC + "\n\n# Phần Gốc của sách trắng\n" + m.PHAN_GOC + "\n\n" + m.LAM_RO + "\n\n" + m.TRACH_NHIEM, "ky_cuong": m.thong_ke(), "chuoi": {**m.CHUOI.get("kiem", {}), "khoi": m.mo_chuoi()._cuoi()["so"] + 1, "duyet": (m.doc_json(m.GOC / "duyet-ngay.json") or None)}, "dung": gan("dung"), "xong": gan("xong")[-10:][::-1], "chua_chia": giao, "dem": dem,
            "xin": [{"ma": hashlib.sha256(x.encode()).hexdigest()[:16], "noi": re.sub(r"\*\*|^- \[ \] | <!--.*", "", x)} for x in xin],
            "luot": {"opus": m.dem_ngoai(ten="dau-nao"), "tran": c.get("tran_dau_nao_moi_ngay", 150), "nha": m.dem_ngoai(ten="trong-nha"), "gemini": m.dem_ngoai(ten="gemini"), "tran_gemini": c.get("tran_gemini_moi_ngay", 150)}, "ke": m.doc(m.SO / "Công ty" / "Nhật ký" / f"{m.bay_gio():%Y-%m-%d}.md").splitlines()[-12:][::-1]}

def mo(m) -> http.server.ThreadingHTTPServer:
    w = {**m.MAC_DINH["web"], **m.cau_hinh().get("web", {})}; ma = ma_vao(m.GOC); ve = hmac.new(ma.encode(), b"ve-vao-cong-ty", hashlib.sha256).hexdigest(); web = (m.GOC / "web").resolve()

    class Trang(http.server.BaseHTTPRequestHandler):
        server_version = "cong-ty"; sys_version = ""; timeout = 30
        def log_message(s, *a) -> None: pass
        def tra(s, than: bytes, kieu: str = "application/json; charset=utf-8", so: int = 200, dau: dict | None = None) -> None:
            s.send_response(so); s.send_header("content-type", kieu); s.send_header("content-length", str(len(than)))
            for k, v in {"x-content-type-options": "nosniff", "referrer-policy": "no-referrer", "x-frame-options": "DENY", "cache-control": "no-store", "content-security-policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'; frame-ancestors 'none'", **({"strict-transport-security": "max-age=31536000"} if s.headers.get("x-forwarded-proto") == "https" else {}), **(dau or {})}.items(): s.send_header(k, v)
            s.end_headers(); s.wfile.write(than)
        def json(s, x, so: int = 200, dau: dict | None = None) -> None: s.tra(json.dumps(x, ensure_ascii=False).encode(), so=so, dau=dau)
        def vao(s) -> bool:
            b = re.search(r"(?:^|;\s*)ct=([0-9a-f]{64})", s.headers.get("cookie", "")); return bool(b and hmac.compare_digest(b[1], ve)) or hmac.compare_digest(s.headers.get("x-ma", "").encode(), ma.encode())
        def dung_cho(s) -> bool:
            """Chỉ trả lời khi được gọi bằng đúng tên miền của mình, và lệnh phải đi từ chính trang này."""
            chu = s.headers.get("host", "").lower(); ten = chu.rsplit(":", 1)[0]
            if ten not in ("127.0.0.1", "localhost", *w.get("ten_mien", [])): return False
            o = s.headers.get("origin"); return s.command != "POST" or o is None or re.sub(r"^https?://", "", o.lower()) == chu
        def chua_ma_hoa(s) -> bool: return s.headers.get("x-forwarded-proto") == "http" and s.headers.get("host", "").lower().rsplit(":", 1)[0] in w.get("ten_mien", [])
        def ai(s) -> str: # Dấu của Cloudflare thì ai cũng tự đặt được, nên chỉ tin khi cấu hình nói trang đứng sau Cloudflare.
            return (w.get("sau_cloudflare") and s.headers.get("cf-connecting-ip")) or s.client_address[0]

        def do_GET(s) -> None:
            d = s.path.split("?")[0]
            if d == "/api/suc-khoe": return s.json({"ok": True})
            if not s.dung_cho(): return s.json({"loi": "Sai địa chỉ."}, 421)
            if s.chua_ma_hoa(): return s.tra(b"", so=301, dau={"location": f"https://{s.headers['host']}{s.path if re.fullmatch(r'/[!-~]*', s.path) and not s.path.startswith('//') else '/'}"})
            if d == "/api/tinh-trang":
                if not s.vao(): return s.json({"loi": "Cần mã vào."}, 401)
                return s.json(tinh_trang(m))
            if x := re.fullmatch(r"/api/viec/(V-\d+)", d):
                if not s.vao(): return s.json({"loi": "Cần mã vào."}, 401)
                v = next((y for y in m.cac_viec() if y.d.get("ma") == x[1]), None)
                return s.json({"ma": x[1], "ten": re.sub(r"^V-\d+ ", "", v.p.stem), "nguoi": v.d.get("nguoi"), "trang": v.d.get("trang"), "giao": v.phan("Giám đốc giao"), "xong_la": v.phan("Xong là khi"), "ket_qua": v.phan("Kết quả"), "dien_bien": v.phan("Diễn biến")}) if v else s.json({"loi": "Không tìm thấy việc này."}, 404)
            p = (web / (d.lstrip("/") or "index.html")).resolve()
            if not p.is_relative_to(web) or not p.is_file() or p.suffix not in KIEU: return s.tra(b"Khong co trang nay.", "text/plain", 404)
            s.tra(p.read_bytes(), KIEU[p.suffix], dau={"cache-control": "public, max-age=31536000, immutable"} if "/assets/" in d else None)

        def do_POST(s) -> None:
            # Trang khác không gửi hộ được: bắt buộc có dấu riêng mà chỉ mã của trang này đặt được.
            try: dai = int(s.headers.get("content-length", "0"))
            except ValueError: dai = -1
            if not 0 <= dai <= 20_000: s.close_connection = True; return s.json({"loi": "Nội dung dài quá."}, 413)
            than = s.rfile.read(dai)
            if not s.dung_cho(): return s.json({"loi": "Sai địa chỉ."}, 421)
            if s.chua_ma_hoa(): return s.json({"loi": "Hãy vào bằng https."}, 403)
            if s.headers.get("x-ct") != "1": return s.json({"loi": "Yêu cầu không hợp lệ."}, 403)
            try: x = json.loads(than or b"{}"); assert isinstance(x, dict)
            except (ValueError, AssertionError): return s.json({"loi": "Yêu cầu không đúng khuôn."}, 400)
            if s.path == "/api/vao":
                nay = time.time()
                if len(SAI) > 5000: SAI.clear()
                l = SAI[s.ai()] = [t for t in SAI.get(s.ai(), []) if nay - t < 600]
                if len(l) >= 10: return s.json({"loi": "Sai nhiều lần quá. Bạn đợi 10 phút."}, 429)
                if not hmac.compare_digest(str(x.get("ma", "")).strip().encode(), ma.encode()): l.append(nay); return s.json({"loi": "Mã chưa đúng."}, 401)
                an = "; Secure" if s.headers.get("x-forwarded-proto") == "https" else ""
                return s.json({"ok": True}, dau={"set-cookie": f"ct={ve}; Path=/; HttpOnly; SameSite=Strict; Max-Age=7776000{an}"})
            if not s.vao(): return s.json({"loi": "Cần mã vào."}, 401)
            try: return s.json(s.lam(x))
            except ValueError as e: return s.json({"loi": str(e)}, 422)
            except Exception as e: print("Trang:", type(e).__name__, e, flush=True); return s.json({"loi": "Máy gặp lỗi. Bạn thử lại sau ít phút."}, 500)

        def lam(s, x: dict) -> dict:
            if s.path == "/api/nhip":
                t = str(x.get("ten", ""))
                if not any(y["ten"] == t and y["kieu"] == "nhip" for y in m.cau_hinh().get("may", m.MAC_DINH["may"])): raise ValueError("Không có máy này.")
                so = {k: int(x[k]) for k in ("dia_trong", "dia_tong", "ram", "tai") if isinstance(x.get(k), (int, float))}
                NHIP[t] = {"song": True, "luc": time.time(), "ghi": " ".join(str(x.get("ghi", "")).split())[:120], **so, **({"lo": True} if so.get("dia_tong") and so.get("dia_trong", 0) / so["dia_tong"] < 0.1 else {})}; return {"ok": True}
            with m.KHOA:
                if s.path == "/api/giao":
                    n = " ".join(str(x.get("noi", "")).replace("✔", "").replace("<!--", "").split())[:600]
                    if len(n) < 6: raise ValueError("Bạn viết rõ việc hơn một chút giúp tôi.")
                    m.ghi(m.GIAO, m.doc(m.GIAO).rstrip() + f"\n- {n}"); m.THUC.set(); return {"ok": True}
                if s.path == "/api/xet":
                    v = next((y for y in m.cac_viec() if y.d.get("ma") == x.get("ma")), None)
                    if not v or v.d.get("trang") not in ("cho-giam-doc", "chua-thuan", "cho-claude") or (v.d["trang"] == "chua-thuan" and x.get("lam") == "nhan"): raise ValueError("Việc này không còn chờ duyệt.")
                    ly = " ".join(str(x.get("ly_do", "")).split())[:400]
                    if x.get("lam") == "lai" and len(ly) < 4: raise ValueError("Bạn ghi chỗ cần sửa để họ biết và nhớ.")
                    if x.get("lam") not in ("nhan", "lai"): raise ValueError("Chọn nhận hoặc làm lại.")
                    m.xet(m.cau_hinh(), v, ly if x["lam"] == "lai" else ""); m.THUC.set(); return {"ok": True}
                if s.path == "/api/xin":
                    d = next((y for y in m.doc(m.XIN).splitlines() if y.startswith("- [ ]") and hashlib.sha256(y.encode()).hexdigest()[:16] == x.get("ma")), None)
                    if not d: raise ValueError("Lời xin này không còn nữa.")
                    m.doi_dong(m.XIN, d, d.replace("- [ ]", "- [x]" if x.get("dong_y") is True else "- [-]", 1)); m.THUC.set(); return {"ok": True}
            raise ValueError("Không có việc này.")

    srv = http.server.ThreadingHTTPServer((w["dia_chi"], w["cong"]), Trang); srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start(); threading.Thread(target=tham_may, args=(m,), daemon=True).start(); m.nhat_ky(f"Trang 3D mở ở cổng {w['cong']}."); return srv
