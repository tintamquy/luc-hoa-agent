# Thử không cần AI thật: chữ giám đốc viết giữa chừng không mất, việc hỏng phải dừng, bản nháp cũ không đè lên việc vừa đổi.
import importlib.util, json, os, pathlib, tempfile
os.environ["CONG_TY"] = tempfile.mkdtemp(); os.environ["CONG_TY_YEN"] = "-5"
s = importlib.util.spec_from_file_location("ct", pathlib.Path(__file__).with_name("cong_ty.py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
m.lap(); c = m.cau_hinh(); them = lambda p, x: p.write_text(m.doc(p) + x, "utf-8")
them(m.GIAO, "- Viết thư mời họp mặt\n")
GOC_HOI = (m.hoi, m.hoi_nao)
PHIEU = {}
def nao(c, he, de, **k):
    if "Bạn có thuận" in de:
        t = next(t for t in m.TEN_BAN if he.startswith(f"Bạn là {t},")); return json.dumps({"thuan": PHIEU.get(t, True), "ly_do": f"ý của {t}", "gop_y": ""})
    if "Chọn một người làm" in de:
        if "dòng chen" not in m.doc(m.GIAO): them(m.GIAO, "- dòng chen vào đúng lúc đang nghĩ\n")
        return json.dumps({"nguoi": "An Lạc", "ten": "Thư mời", "xong_la": "Có thư"})
    return json.dumps({"dat": True, "sua": []})
m.hoi_nao = nao; m.hoi = lambda *a, **k: "Bài nháp"
assert m.nhan_viec(c) == 1; assert "dòng chen" in m.doc(m.GIAO) and m.doc(m.GIAO).count("✔ [[") == 1; assert m.nhan_viec(c) == 1
# Chưa đủ 100% thuận thì không làm, kể cả khi ai đó sửa thẳng trạng thái thành moi.
v = m.cac_viec()[0]; assert v.d["trang"] == "cho-phieu"; v.d["trang"] = "moi"; v.luu(); m.lam_viec(c, m.Viec(v.p)); assert m.Viec(v.p).d["trang"] == "cho-phieu" and not m.Viec(v.p).phan("Kết quả")
PHIEU["Kosalla"] = False; assert not m.xin_phieu(c, m.Viec(v.p)); x = m.Viec(v.p); assert x.d["trang"] == "chua-thuan" and x.d["phieu"] == "75" and "Kosalla: KHÔNG THUẬN" in x.phan("Ban quản trị")
PHIEU.clear(); m.xet(c, x, "viết cho rõ hơn"); assert m.Viec(v.p).d["trang"] == "cho-phieu" and "phieu" not in m.Viec(v.p).d
for y in m.cac_viec(): assert m.xin_phieu(c, y); assert m.Viec(y.p).d["trang"] == "moi" and m.Viec(y.p).d["phieu"] == "100"
ds = m.MAC_DINH["nhan_vien"]; assert len(ds) == 26 and len({m.mo_hinh(n) for n in ds}) == 19 and not {m.mo_hinh(n) for n in ds if n["phong"] == "Công đoàn"} & {m.mo_hinh(n) for n in ds if n["ten"] in m.TEN_BAN} and sum(n["phong"] == "Công đoàn" for n in ds) == 4 and m.mo_hinh({"ten": "Người mới"}) == "qwen" and m.ty_le(75) == "3/4 người thuận, 75%"
# Công ty cũ 10 người được thêm đủ 9 người một lần; ai bị bớt sau đó thì không tự quay lại.
z = json.loads(m.doc(m.CH)); z.pop("dot"); z["nhan_vien"] = z["nhan_vien"][:10]; m.ghi(m.CH, json.dumps(z)); assert len(m.cau_hinh()["nhan_vien"]) == 26
z = json.loads(m.doc(m.CH)); z["nhan_vien"] = [y for y in z["nhan_vien"] if y["ten"] != "Tâm An"]; m.ghi(m.CH, json.dumps(z)); assert len(m.cau_hinh()["nhan_vien"]) == 25; z["nhan_vien"].append(m.VAO_DOT_3[-1]); m.ghi(m.CH, json.dumps(z)); c = m.cau_hinh()
# Biểu quyết cả công ty: một người chống hoặc vắng là chưa thông qua.
that = m.hoi_nguoi; Y = {}
def nguoi(c, n, he, de, **k):
    if Y.get(n["ten"]) == "vắng": raise RuntimeError("Gemini chưa sẵn sàng")
    return json.dumps({"phieu": [{"so": 1, "thuan": Y.get(n["ten"], True), "ly_do": "ý riêng"}]})
m.hoi_nguoi = nguoi; assert m.bieu_quyet(c, "Thử một", ["Điều A"]); Y["Chánh Trực"] = False; assert not m.bieu_quyet(c, "Thử hai", ["Điều A"]); Y.clear(); Y["Minh Triết"] = "vắng"; assert not m.bieu_quyet(c, "Thử ba", ["Điều A"]); m.hoi_nguoi = that
assert any("VẮNG" in m.doc(p) for p in (m.SO / "Công ty" / "Biểu quyết").glob("*Thử ba*")); assert all(f'"{x}(*)"' in m.CAM_GEMINI for x in ("read_file", "write_file", "command"))
# Gemini hỏng thì nghỉ, không gọi lại ngay và không tính thêm lượt.
gia = m.GOC / "agy-gia"; gia.write_text("x"); c["ai"]["agy"] = str(gia); that_run = m.subprocess.run; dem_goi = []
def chay_hong(*a, **k): dem_goi.append(a[0][0]); raise OSError("chưa đăng nhập")
m.subprocess.run = chay_hong
for _ in range(4):
    try: m.hoi_gemini(c, "a", "b", "gemini-x", chi_nao=True); raise AssertionError
    except RuntimeError: pass
m.subprocess.run = that_run; assert dem_goi == [str(gia)] and m.dem_ngoai(ten="gemini") == 1; m.NGHI_GEMINI.clear(); del c["ai"]["agy"]
# Nhắc nhở: chỉ nhận lời nhắc có trích đúng chữ trong bài.
v9 = m.Viec(m.SO / "Việc" / "V-0901 Thử nhắc.md"); v9.d = {"ma": "V-0901", "nguoi": "Huệ Minh", "trang": "xong"}; v9.than = "# Thử\n\n## Kết quả\nSản phẩm này chữa khỏi mọi bệnh.\n"; v9.luu(); that = m.hoi_nguoi
m.hoi_nguoi = lambda *a, **k: json.dumps({"nhac": [{"ma": "V-0901", "trich": "chữa khỏi mọi bệnh", "dieu": "Giới 4", "loi": "Chưa có bằng chứng thì đừng khẳng định"}, {"ma": "V-0901", "trich": "câu này không hề có", "loi": "bịa"}]})
assert m.nhac_nho(c) == 1; hm = next(n for n in c["nhan_vien"] if n["ten"] == "Huệ Minh"); assert "Chưa có bằng chứng" in m.doc(m.so_rieng(hm)) and "bịa" not in m.doc(m.so_rieng(hm)); 
for la in ('{"nhac":["V-0901"]}', '{"nhac":{"ma":"x"}}', '{"nhac":null}', '{"nhac":[{"ma":["x"],"trich":5}]}', '[]', 'không phải JSON'): m.hoi_nguoi = lambda *a, la=la, **k: la; assert m.nhac_nho(c) == 0, la
# Sao lưu hỏng giữa chừng: không để lại tệp dở, không đẩy mất bản cũ.
noi = m.GOC / "sao-luu"; noi.mkdir(exist_ok=True); [q.unlink() for q in noi.iterdir()]; [(noi / f"cong-ty-20260101-0000{q:02d}.tar.gz").write_text("cũ") for q in range(14)]; goc_add = m.tarfile.TarFile.add
def day_dia(s, *a, **k): goc_add(s, *a, **k); raise OSError(28, "No space left on device")
m.tarfile.TarFile.add = day_dia
for _ in range(3):
    try: m.sao_luu(); raise AssertionError
    except OSError: pass
m.tarfile.TarFile.add = goc_add; assert len(list(noi.iterdir())) == 14; tot = m.sao_luu(); assert tot.exists() and len(list(noi.iterdir())) == 14 and sum(q.name.startswith("cong-ty-20260101") for q in noi.iterdir()) == 13
with m.tarfile.open(tot) as q: assert any(x.startswith("so/") for x in q.getnames())
# Việc đêm: mọi bước sau sao lưu đều hỏng thì vẫn chỉ sao lưu một lần, và bước sau vẫn được chạy.
import datetime as D; gio = m.bay_gio; m.bay_gio = lambda: D.datetime(2027, 1, 2, 3, 0); goc_sl = (m.sao_luu, m.cat_viec, m.nhac_nho, m.don_so); chay = []
def hong_dem(ten):
    def f(*a, **k): chay.append(ten); raise OSError("Qwen tắt")
    return f
m.sao_luu = lambda *a: chay.append("sao"); m.cat_viec, m.nhac_nho, m.don_so = hong_dem("cat"), hong_dem("nhac"), hong_dem("don")
for _ in range(5): m.viec_dem(m.GOC / "dem-thu-dem.txt")
assert chay == ["sao", "cat", "nhac", "don"], chay; m.bay_gio = gio; m.sao_luu, m.cat_viec, m.nhac_nho, m.don_so = goc_sl
m.hoi_nguoi = that; v9.p.unlink(); k = m.thong_ke(); assert (k["nhac"], k["loai"]) == (1, 0) and next(x for x in k["theo"] if x["ten"].startswith("Giới 4"))["nhac"] == 1 and len(k["theo"]) == 11
# Nhật ký nối khối: khối đầu đúng sách trắng, ghi cùng lúc không đứt, sửa một dòng cũ thì thấy, đổi khối đầu thì không chạy.
kd = json.loads(m.doc(pathlib.Path(__file__).with_name("khoi-dau.json"))); assert kd["ma"] == m.MA_KHOI_DAU == m.chuoi.ma(kd); goc_k = pathlib.Path(__file__).resolve().parent.parent / "sach-trang"
if goc_k.exists():
    import hashlib as H
    for tk, vk in kd["noi"]["ban"].items(): assert H.sha256((m.NGUYEN_TAC if tk == "nguyen-tac-vi" else m.PHAN_GOC if tk == "phan-goc-vi" else (goc_k / tk).read_text("utf-8")).encode()).hexdigest() == vk, tk
from concurrent.futures import ThreadPoolExecutor as TP0
with TP0(8) as g0: list(g0.map(lambda i: m.nhat_ky(f"khối thử {i}"), range(60)))
assert m.kiem_chuoi()["nguyen"]; tc = m.GOC / "nhat-ky-khoi.jsonl"; cu_c = tc.read_text("utf-8"); tc.write_text(cu_c.replace("khối thử 7\"", "khối thử 70\""), "utf-8", newline="\n"); assert not m.kiem_chuoi()["nguyen"]; tc.write_text(cu_c, "utf-8", newline="\n"); assert m.kiem_chuoi()["nguyen"]
# Mất điện giữa lúc ghi: cụt giữa chữ tiếng Việt, cụt giữa chữ thường, có đuôi NUL, thiếu dấu xuống dòng đều mở lại được và chuỗi vẫn nguyên. Hỏng ở giữa thì không vá.
kd0 = json.loads(m.doc(pathlib.Path(__file__).with_name("khoi-dau.json"))); tk = m.GOC / "thu-cut.jsonl"; dong_v = m.chuoi.dong(m.chuoi.tao(3, "t", "nhat-ky", "việc đã xong", "x")).encode()
for ten, duoi, them_k in (("giữa chữ Việt", dong_v[:dong_v.index("ệ".encode()) + 1], 1), ("giữa chữ thường", dong_v[:20], 1), ("NUL", b"\0" * 64, 1), ("không có gì", b"", 0)):
    tk.unlink(missing_ok=True); ck = m.chuoi.Chuoi(tk, kd0); ck.them("t", "nhat-ky", "một"); ck.them("t", "nhat-ky", "hai"); tk.write_bytes(tk.read_bytes() + duoi); ck = m.chuoi.Chuoi(tk, kd0, "t"); r = ck.kiem(); assert r["nguyen"] and r["khoi"] == 3 + them_k, (ten, r); assert not them_k or ck._cuoi()["loai"] == "mat-dien"; ck.them("t", "nhat-ky", "ba"); assert ck.kiem()["nguyen"]
tk.write_bytes(tk.read_bytes()[:-1]); ck = m.chuoi.Chuoi(tk, kd0, "t"); so_k = ck.kiem()["khoi"]; ck.them("t", "nhat-ky", "bốn"); assert ck.kiem() == {**ck.kiem(), "nguyen": True, "khoi": so_k + 1}
b0 = tk.read_bytes().split(b"\n"); b0[1] = b0[1][:30]; tk.write_bytes(b"\n".join(b0)); ck = m.chuoi.Chuoi(tk, kd0, "t"); assert ck.kiem() == {"nguyen": False, "khoi": 1, "dut": 1}
# Hai chương trình cùng ghi một chuỗi: không đứt, không mất khối nào.
import subprocess as SP, sys as SY; tk.unlink(); m.chuoi.Chuoi(tk, kd0); ma_con = "import sys, json, pathlib; sys.path.insert(0, sys.argv[1]); import chuoi; c = chuoi.Chuoi(pathlib.Path(sys.argv[2]), json.loads(pathlib.Path(sys.argv[1], 'khoi-dau.json').read_text('utf-8'))); [c.them('t', 'nhat-ky', f'{sys.argv[3]} {i}') for i in range(40)]"
con = [SP.Popen([SY.executable, "-c", ma_con, str(pathlib.Path(__file__).resolve().parent), str(tk), t]) for t in ("A", "B", "C")]; assert [x.wait() for x in con] == [0, 0, 0]; r = m.chuoi.Chuoi(tk, kd0).kiem(); assert r["nguyen"] and r["khoi"] == 121, r
# Lý do khởi động ghi vào nhật ký.
lc = m.GOC / "lan-chay.json"; lc.unlink(missing_ok=True); ghi_c = []; that_nk = m.nhat_ky; m.nhat_ky = ghi_c.append
m.bat_dau(); m.bat_dau(); m.ghi(lc, '{"ban": "0.1", "dung": true}'); m.bat_dau(); m.ghi(lc, json.dumps({"ban": m.BAN_SO, "dung": True})); m.bat_dau(); m.bat_dau("đổi ổ đĩa"); m.nhat_ky = that_nk
for hong_t in ('{"ban":', '[]', 'x'): lc.write_text(hong_t, "utf-8"); m.nhat_ky = lambda x: None; m.bat_dau(); assert m.doc_json(lc)["ban"] == m.BAN_SO
m.nhat_ky = that_nk
# Nhiều chương trình cùng ghi nhật ký: không văng lỗi, không mất dòng, không sót tệp tạm.
import tempfile as TF; g4 = TF.mkdtemp(); con = [SP.Popen([SY.executable, "-c", "import sys; sys.path.insert(0, sys.argv[1]); import cong_ty as m; [m.nhat_ky(f'{sys.argv[2]}-{i}.') for i in range(25)]", str(pathlib.Path(__file__).resolve().parent), t], env={**os.environ, "CONG_TY": g4, "PYTHONUTF8": "1"}, stdout=SP.DEVNULL) for t in "ABCD"]; assert [x.wait() for x in con] == [0] * 4
nk4 = next(pathlib.Path(g4).rglob("Nhật ký/*.md")).read_text("utf-8"); assert all(f" {t}-{i}." in nk4 for t in "ABCD" for i in range(25)) and not list(pathlib.Path(g4).rglob("*.tam")); assert m.chuoi.Chuoi(pathlib.Path(g4) / "nhat-ky-khoi.jsonl", kd0).kiem() | {"cuoi": ""} == {"nguyen": True, "khoi": 101, "cuoi": ""}
assert [t in x for t, x in zip(("lần đầu", "tắt đột ngột", "từ bản 0.1 sang", "dừng theo lệnh", "đổi ổ đĩa"), ghi_c)] == [True] * 5, ghi_c
# Giờ Việt Nam, dù máy để giờ nào.
import datetime as D2; assert abs((m.bay_gio() - D2.datetime.now(D2.timezone.utc).replace(tzinfo=None)).total_seconds() - 7 * 3600) < 5
# Nhà cung cấp tự khai: khoá lấy từ biến môi trường, thiếu khoá thì không gọi, và nguyên tắc vẫn đứng đầu.
import http.server as HS, threading as TH; nhan = []
class H3(HS.BaseHTTPRequestHandler):
    def do_POST(s): b = json.loads(s.rfile.read(int(s.headers["content-length"]))); nhan.append((s.headers.get("authorization"), b)); o = json.dumps({"choices": [{"message": {"content": "chào"}}]}).encode(); s.send_response(200); s.send_header("content-length", str(len(o))); s.end_headers(); s.wfile.write(o)
    def log_message(s, *a): pass
h3 = HS.HTTPServer(("127.0.0.1", 0), H3); TH.Thread(target=h3.serve_forever, daemon=True).start(); c["ai"]["them"] = {"moi": {"dia_chi": f"http://127.0.0.1:{h3.server_port}/v1", "mo_hinh": "xyz", "bien_khoa": "KHOA_THU_MOI"}}; nm = {"ten": "Người mới", "mo_hinh": "moi"}
try: m.hoi_nguoi(c, nm, "a", "b", chi_nao=True); raise AssertionError("thiếu khoá mà vẫn gọi")
except RuntimeError: assert not nhan
os.environ["KHOA_THU_MOI"] = "bi-mat-2"; assert m.hoi_nguoi(c, nm, "a", "b", chi_nao=True) == "chào" and nhan[0][0] == "Bearer bi-mat-2" and nhan[0][1]["model"] == "xyz" and nhan[0][1]["messages"][0]["content"].startswith("NĂM GIỚI") and "bi-mat-2" not in m.doc(m.CH); del c["ai"]["them"]; h3.shutdown()
# Duyệt nhật ký mỗi ngày: hỏi đúng một lần, đủ 100% mới ghi khối duyệt, chuỗi vẫn nguyên.
import datetime as D1; gio1 = m.bay_gio; hom = m.SO / "Công ty" / "Nhật ký" / "2027-02-01.md"; m.ghi(hom, "# Nhật ký\n- 08:00 Giao V-0001"); m.bay_gio = lambda: D1.datetime(2027, 2, 2, 3, 0); that = m.hoi_nguoi; lan_hoi = []; Z = {}
def nguoi2(c, n, he, de, **k): lan_hoi.append(n["ten"]); return json.dumps({"phieu": [{"so": 1, "thuan": Z.get(n["ten"], True), "ly_do": "thấy thiếu"}]})
m.hoi_nguoi = nguoi2; Z["Bảo Tín"] = False; assert m.duyet_ngay(c) is False and m.duyet_ngay(c) is None and len(lan_hoi) == len(c["nhan_vien"]); cuoi_k = m.mo_chuoi()._cuoi(); assert cuoi_k["loai"] == "chua-duyet" and cuoi_k["noi"]["thuan"] == len(c["nhan_vien"]) - 1 and "Bảo Tín: thấy thiếu" in m.doc(m.GOC / "duyet-ngay.json")
(m.GOC / "duyet-ngay.json").unlink(); Z.clear(); assert m.duyet_ngay(c) is True and m.mo_chuoi()._cuoi()["loai"] == "duyet-ngay" and m.kiem_chuoi()["nguyen"]; (m.GOC / "duyet-ngay.json").unlink(); hom.unlink(); m.hoi_nguoi = that; m.bay_gio = gio1
# Trang web: sai tên miền hoặc lệnh gửi từ trang khác thì không nhận; mã sai nhiều lần thì khoá.
import trang as T, urllib.request as U, urllib.error as UE, socket
sk = socket.socket(); sk.bind(("127.0.0.1", 0)); cong = sk.getsockname()[1]; sk.close(); z = json.loads(m.doc(m.CH)); cu_ch = json.dumps(z); z["web"] = {"dia_chi": "127.0.0.1", "cong": cong, "ten_mien": ["congty.vd.vn"], "sau_cloudflare": True}; m.ghi(m.CH, json.dumps(z)); T.tham_may = lambda m: None; srv = T.mo(m); ma_dung = m.doc(m.GOC / "ma-vao.txt").strip()
def goi_web(d, h=None, than=None):
    r = U.Request(f"http://127.0.0.1:{cong}{d}", than, {"x-ct": "1", **(h or {})})
    try:
        with U.urlopen(r, timeout=10) as f: return f.status, f.headers
    except UE.HTTPError as e: return e.code, e.headers
X = {"x-ma": ma_dung}; ngoai_h = {"Host": "congty.vd.vn", "x-forwarded-proto": "https"}
assert goi_web("/api/suc-khoe")[0] == 200 and goi_web("/api/tinh-trang")[0] == 401 and goi_web("/api/tinh-trang", X)[0] == 200 and goi_web("/api/tinh-trang", {**X, **ngoai_h})[0] == 200 and goi_web("/api/tinh-trang", {**X, "Host": "ke-xau.com"})[0] == 421
giao_t = json.dumps({"noi": "việc thử qua web"}).encode(); assert goi_web("/api/giao", {**X, **ngoai_h, "Origin": "https://ke-xau.com"}, giao_t)[0] == 421 and goi_web("/api/giao", {**X, **ngoai_h, "Origin": "https://congty.vd.vn"}, giao_t)[0] == 200
class KHONG(U.HTTPRedirectHandler):
    def redirect_request(s, *a, **k): return None
try: U.build_opener(KHONG).open(U.Request(f"http://127.0.0.1:{cong}/a?b=1", headers={"Host": "congty.vd.vn", "x-forwarded-proto": "http"}), timeout=10); raise AssertionError
except UE.HTTPError as e: assert e.code == 301 and e.headers["location"] == "https://congty.vd.vn/a?b=1"
assert goi_web("/api/giao", {**X, "Host": "congty.vd.vn", "x-forwarded-proto": "http"}, giao_t)[0] == 403
v_ok = goi_web("/api/vao", ngoai_h, json.dumps({"ma": ma_dung}).encode()); assert v_ok[0] == 200 and all(y in v_ok[1]["set-cookie"] for y in ("Secure", "HttpOnly", "SameSite=Strict")) and v_ok[1]["strict-transport-security"]
assert [goi_web("/api/vao", {**ngoai_h, "cf-connecting-ip": "9.9.9.9"}, b'{"ma":"sai"}')[0] for _ in range(11)] == [401] * 10 + [429] and goi_web("/ma-vao.txt")[0] == 404 and goi_web("/nhat-ky-khoi.jsonl")[0] == 404
vc = m.Viec(m.SO / "Việc" / "V-0910 Thử đội Claude.md"); vc.d = {"ma": "V-0910", "nguoi": "Nguyên Đức", "trang": "cho-claude"}; vc.than = "# Thử\n\n## Giám đốc giao\nsửa mã\n"; vc.luu()
assert goi_web("/api/xet", X, json.dumps({"ma": "V-0910", "lam": "nhan"}).encode())[0] == 200 and m.Viec(vc.p).d["trang"] == "xong" and "ghi là đã xong" in m.Viec(vc.p).phan("Diễn biến") and goi_web("/api/xet", X, json.dumps({"ma": "V-0910", "lam": "nhan"}).encode())[0] == 422; vc.p.unlink()
vc = m.Viec(m.SO / "Việc" / "V-0911 Thử Claude.md"); vc.d = {"ma": "V-0911", "nguoi": "Nguyên Đức", "trang": "cho-claude", "lan": "2", "claude": "xong", "claude_lan": "1"}; vc.than = "# Thử\n"; vc.luu(); the_c = lambda: next(y for y in T.tinh_trang(m)["claude"] if y["ma"] == "V-0911")["claude"]; assert the_c() == ""; vc.d["claude_lan"] = "2"; vc.luu(); assert the_c() == "xong"; vc.p.unlink()
dai_t = m.ten_tep("Sửa Văn phòng 3D Lục Hoà  gọn lại, thêm nút thu âm và giọng nói trả lời giám đốc"); assert len(dai_t) <= 70 and "  " not in dai_t and dai_t.endswith("trả") or dai_t.endswith("trả lời"), dai_t; assert m.ten_tep("a" * 90) == "a" * 70 and m.ten_tep(" . ") == "Khong ten"
srv.shutdown(); m.ghi(m.CH, cu_ch); m.ghi(m.GIAO, m.doc(m.GIAO).replace("\n- việc thử qua web", ""))
# Bốn người ghi sổ cùng lúc, trang web đọc xen vào: không mất dòng nào, không lỗi.
from concurrent.futures import ThreadPoolExecutor as TP
d0 = m.dem_ngoai(ten="thu")
with TP(8) as g8: list(g8.map(lambda i: (m.dem_ngoai(1, "thu"), m.nhat_ky(f"cùng ghi {i}."), m.doc(m.GOC / "dem-thu.json")), range(80)))
nk = m.doc(next((m.SO / "Công ty" / "Nhật ký").glob("*.md"))); assert m.dem_ngoai(ten="thu") == d0 + 80 and all(f"cùng ghi {i}." in nk for i in range(80))
f = lambda *t: [{"ten": x, "thuan": True} for x in t]; B = m.TEN_BAN; assert len(B) == 4 and m.so_phieu(f(*B)) == 100 and m.so_phieu(f(*B[:3])) == 75 and m.so_phieu(f(B[0], B[0], B[1], B[2])) == 50 and m.so_phieu(f(*B[:3], "Người lạ")) == 75
# Nguyên tắc: đổi một chữ là không chạy; sửa trong sổ thì tự trả lại; cấu hình không bớt được ban quản trị.
import nguyen_tac, hashlib
assert nguyen_tac.con_nguyen() and hashlib.sha256(nguyen_tac.NGUYEN_TAC.encode()).hexdigest() == "6fb1716e4bda4aeeef16b47afcd72a55c6d8bbd3e77aa450d18d4d04ba69f733"
g = nguyen_tac.NGUYEN_TAC; nguyen_tac.NGUYEN_TAC = g.replace("Không nói dối", "Được nói dối")
try: m.giu_nguyen_tac(); raise AssertionError("sửa giới mà vẫn chạy")
except SystemExit: pass
nguyen_tac.NGUYEN_TAC = g; m.NGUYEN_TAC_MD.write_text("đã bị sửa", "utf-8"); m.giu_nguyen_tac(); assert "Không nói dối" in m.doc(m.NGUYEN_TAC_MD) and "Lợi hoà" in m.doc(m.NGUYEN_TAC_MD); # Mọi nhân viên: gọi AI bằng cửa nào thì nguyên tắc cũng đứng đầu, và chỉ một lần.
for x in m.cau_hinh()["nhan_vien"]: h = m.dan(f"Bạn là {x['ten']}."); assert h.startswith(g) and h.count("NĂM GIỚI") == 1 and m.dan(h) == h
import inspect; assert all("he = dan(he)" in inspect.getsource(z) for z in GOC_HOI)
from pathlib import Path
g2 = nguyen_tac.PHAN_GOC; assert hashlib.sha256(g2.encode()).hexdigest() == "a2bca62b078710a7f8822005d539aad061b8a89b266ff35c807707c49739f791" and g2 in m.dan("x") and g2 in m.doc(m.NGUYEN_TAC_MD); nguyen_tac.PHAN_GOC = g2 + " "; assert not nguyen_tac.con_nguyen(); nguyen_tac.PHAN_GOC = g2
# Hai bản đã khoá: đúng chữ đã bỏ phiếu, đi kèm mọi lần hỏi, đứng sau Phần Gốc, đổi một chữ là dừng.
import lam_ro; kl = lam_ro.LAM_RO; kt = lam_ro.TRACH_NHIEM; H2 = lambda z: hashlib.sha256(z.encode()).hexdigest(); assert (H2(kl), H2(kt)) == ("b563a9fdee1d38a4e6ac15174284df56311e88e82b15b3f3291380160896dc47", "d61111bd63d21c436208b11b451b62660ee7d25ba0bc386ddf9117acc428503e")
h = m.dan("vai"); assert h.count(kl) == h.count(kt) == 1 and h.index(g2) < h.index(kl) < h.index(kt) < h.rindex("vai") and m.dan(h) == h and kl in m.doc(m.NGUYEN_TAC_MD) and kt in m.doc(m.NGUYEN_TAC_MD)
for ten, cu_ in (("LAM_RO", kl), ("TRACH_NHIEM", kt)):
    setattr(lam_ro, ten, cu_ + " ")
    for f in (m.giu_nguyen_tac, lambda: m.dan("x")):
        try: f(); raise AssertionError(f"sửa {ten} mà vẫn chạy")
        except SystemExit: pass
    setattr(lam_ro, ten, cu_)
# Nâng từ bản cũ thì nhật ký ghi là khoá thêm, không ghi nhầm là có người sửa sổ. Mở lại thì không ghi nữa.
y = m.doc(m.NGUYEN_TAC_MD).strip(); m.NGUYEN_TAC_MD.write_text(y.split("\n\n# Bản làm rõ")[0], "utf-8"); NK = []; nk_that = m.nhat_ky; m.nhat_ky = NK.append; m.giu_nguyen_tac(); m.giu_nguyen_tac(); m.nhat_ky = nk_that; assert len(NK) == 1 and "Khoá thêm hai bản" in NK[0] and H2(kl) in NK[0] and m.doc(m.NGUYEN_TAC_MD).strip() == y, NK
rt = Path(__file__).resolve().parent.parent / "loi" / "nguyen_tac" / "src" / "lib.rt"
if rt.exists(): assert 'NGUYEN_TAC: &str = "' + g + '";' in rt.read_text("utf-8"), "bản Rattle lệch nguyên văn"
if rt.exists(): import re as _re; h9 = {n: _re.search(rf'pub const {n}: &str = "(.*?)";', rt.read_text("utf-8"), _re.S)[1] for n in ("NGUYEN_TAC", "NOI_GOC", "PHAN_GOC", "NOI_VAI", "BO_SUNG")}; assert m.dan("vai thử") == "".join(h9.values()) + "vai thử", "lời dặn bản Rattle lệch bản Python"
if rt.exists(): assert 'PHAN_GOC: &str = "' + g2 + '";' in rt.read_text("utf-8") and g2 in (rt.parents[3] / "SACH-TRANG.md").read_text("utf-8")
z = json.loads(m.doc(m.CH)); z["nhan_vien"] = [n for n in z["nhan_vien"] if n["ten"] != "Diệu Âm"]; m.ghi(m.CH, json.dumps(z)); assert [n["ten"] for n in m.cau_hinh()["nhan_vien"][:4]] == list(B)
c = m.cau_hinh(); v = m.cac_viec()[0]
# Hết lượt Claude thì tờ việc phải nói rõ là AI trong nhà đã làm thay.
import copy; z = copy.deepcopy(v); z.p = v.p.with_name("V-0900 Thử ghi mô hình.md"); z.d.update(ma="V-0900", nguoi="Huệ Minh"); z.luu(); cu_hoi, cu_nao = m.hoi, m.hoi_nao
def nha(*a, **k): m.CUOI["mh"] = "qwen"; return "Bài nháp"
def lui(*a, **k): m.CUOI["mh"] = "qwen"; return nao(*a, **k) if "Soát bài" in a[2] else "Bài nháp"
m.hoi, m.hoi_nao = nha, lui; m.lam_viec(c, m.Viec(z.p)); x = m.Viec(z.p); assert x.d["trang"] == "cho-giam-doc" and "Viết bằng qwen, soát bằng qwen. Huệ Minh và Chánh Trực không gọi được" in x.phan("Diễn biến"); z.p.unlink(); m.hoi, m.hoi_nao = cu_hoi, cu_nao
def sua_giua(*a, **k): x = m.Viec(v.p); x.dat("Giám đốc giao", "Thôi, viết thư khác"); x.luu(); return "Bài cũ"
m.hoi = sua_giua; m.lam_viec(c, m.Viec(v.p)); x = m.Viec(v.p); assert x.d["trang"] == "moi" and x.phan("Giám đốc giao") == "Thôi, viết thư khác" and not x.phan("Kết quả")
def hong(*a, **k): raise RuntimeError("AI chết")
m.hoi = hong
for _ in range(4): m.mot_vong()
assert all(y.d["trang"] == "dung" and "hong" not in y.d for y in m.cac_viec()); assert "Đang dừng" in m.doc(m.TONG)
o = {"ten": "Tâm Nhã", "phong": "Kế toán", "nhom": "Công nợ", "viec": "Theo dõi công nợ"}; them(m.XIN, f"- [x] Thêm <!-- them {json.dumps(o, ensure_ascii=False)} -->\n- [ ] dòng khác\n"); c = m.duyet_xin(c); assert any(n["ten"] == "Tâm Nhã" for n in c["nhan_vien"]) and "- [ ] dòng khác" in m.doc(m.XIN) and "(đã làm)" in m.doc(m.XIN); n = len(m.duyet_xin(m.cau_hinh())["nhan_vien"]); assert n == 27
os.environ["CONG_TY_YEN"] = "60"; them(m.GIAO, "- câu đang gõ dở\n"); assert m.nhan_viec(c) == 0 and "câu đang gõ dở ✔" not in m.doc(m.GIAO)
os.utime(m.GIAO, (1, 1)); assert m.nhan_viec(c) == 1
# Bỏ phiếu lỗi thì dừng sau 3 lần; hết trần thì chờ, không tính là hỏng. Việc chưa thuận gửi lại được từ Obsidian.
y = m.cac_viec()[-1]; q = y.p; assert y.d["trang"] == "cho-phieu"; that = m.bo_phieu; os.environ["CONG_TY_YEN"] = "-5"
c0 = json.loads(m.doc(m.CH)); m.ghi(m.CH, json.dumps({**c0, "tran_dau_nao_moi_ngay": 3})); [m.mot_vong() for _ in range(4)]; assert m.Viec(q).d["trang"] == "cho-phieu" and "hong" not in m.Viec(q).d; m.ghi(m.CH, json.dumps(c0))
goi = []
def phieu_hong(*a, **k): goi.append(1); raise ValueError("sai khuôn")
m.bo_phieu = phieu_hong; [m.mot_vong() for _ in range(5)]; assert m.Viec(q).d["trang"] == "dung"; so_goi = len(goi); m.mot_vong(); assert len(goi) == so_goi; m.bo_phieu = that
y = m.Viec(q); y.d["trang"] = "cho-phieu"; y.luu(); PHIEU["Kosalla"] = False; m.xin_phieu(c, m.Viec(q)); y = m.Viec(q); assert y.d["trang"] == "chua-thuan" and m.giam_doc_xet(c) == 0
q.write_text(m.doc(q).replace("- Làm lại:", "- Làm lại: nói rõ là thư nội bộ"), "utf-8"); assert m.giam_doc_xet(c) == 1 and m.Viec(q).d["trang"] == "cho-phieu" and "nội bộ" in m.Viec(q).phan("Giám đốc trả lại"); PHIEU.clear()
v = m.cac_viec()[0].p; so = len(m.cac_viec()); v.with_name(v.stem + ".sync-conflict-20261231-101010-ABC.md").write_text(m.doc(v), "utf-8"); assert len(m.cac_viec()) == so
# Bộ nhớ đọc sổ: sửa tờ nào thấy ngay tờ đó, người gọi sửa bản của mình không lây sang người khác, cất kho không mất và không dùng lại mã.
y = m.cac_viec()[0]; y.d["trang"] = "lây"; assert m.cac_viec()[0].d["trang"] != "lây"; y = m.cac_viec()[0]; y.d["trang"] = "xong"; y.luu(); assert m.cac_viec()[0].d["trang"] == "xong"
moi = m.cac_viec()[-1]; moi.d["trang"] = "xong"; moi.luu(); ma = m.ma_moi(); chu = m.doc(moi.p); os.utime(moi.p, (1_700_000_000,) * 2); assert m.cat_viec() == 1 and not moi.p.exists() and m.ma_moi() == ma and m.doc(next((m.SO / "Việc" / "Lưu trữ").rglob(moi.p.name))) == chu
import http.server, threading
thay = []
class H(http.server.BaseHTTPRequestHandler):
    def do_POST(s): thay.append(s.headers.get("authorization")); s.rfile.read(int(s.headers["content-length"])); b = json.dumps({"choices": [{"message": {"content": "ok"}}]}).encode(); s.send_response(200); s.send_header("content-length", str(len(b))); s.end_headers(); s.wfile.write(b)
    def log_message(s, *a): pass
h = http.server.HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=h.serve_forever, daemon=True).start()
s2 = importlib.util.spec_from_file_location("ct2", pathlib.Path(__file__).with_name("cong_ty.py")); m2 = importlib.util.module_from_spec(s2); s2.loader.exec_module(m2); k = pathlib.Path(os.environ["CONG_TY"]) / "khoa"; c["ai"]["trong_nha"] = {"dia_chi": f"http://127.0.0.1:{h.server_port}/v1", "mo_hinh": "x", "tep_khoa": str(k)}
cu_url = m2.urllib.request.urlopen; NK2 = []; m2.nhat_ky = NK2.append; c["ai"]["them"] = {"la": {"dia_chi": "http://x/v1", "mo_hinh": "y"}}; import io as _io
m2.urllib.request.urlopen = lambda r, timeout=0: _io.BytesIO(json.dumps({"choices": [{"message": {"content": "" if "//x/" in r.full_url else "nhà trả lời"}}]}).encode())
assert m2.hoi_them(c, "la", "a", "b") == "nhà trả lời" and len(NK2) == 1 and "trả lời rỗng" in NK2[0], NK2
try: m2.hoi_them(c, "la", "a", "b", chi_nao=True); raise AssertionError("bỏ phiếu mà lùi về AI khác")
except RuntimeError: pass
m2.urllib.request.urlopen = cu_url
assert m2.hoi(c, "a", "b") == "ok"; k.write_text("bi-mat\n"); m2.hoi(c, "a", "b"); assert thay == [None, "Bearer bi-mat"]
# Mất điện: chữ phải xuống đĩa trước khi tệp mang tên thật. Lúc ép xuống đĩa thì tệp thật vẫn còn chữ cũ.
ep = os.fsync; luc_ep = []; tp = m.SO / "thu-ep.md"; m.ghi(tp, "cũ")
def ghi_lai(fd): luc_ep.append((m.doc(tp).strip(), os.fstat(fd).st_size)); ep(fd)
os.fsync = ghi_lai; m.ghi(tp, "mới"); os.fsync = ep; assert luc_ep and luc_ep[0][0] == "cũ" and luc_ep[0][1] >= len("mới\n".encode()) and m.doc(tp) == "mới\n", luc_ep
# Tờ việc rỗng sau mất điện: cất tờ rỗng, giao lại từ lời giám đốc, và báo ra. Tờ có chữ hay tờ giám đốc đã xoá thì không đụng tới.
cu_hoi = m.hoi_nao; m.hoi_nao = lambda c, he, de, **k: json.dumps({"nguoi": "An Lạc", "ten": "Việc mất điện", "xong_la": "Có bài"}); NK = []; nk_that = m.nhat_ky; m.nhat_ky = NK.append
for rong in (b"", b"\0" * 300, b"\r\n \n"):
    them(m.GIAO, "- Viết bài lúc mất điện\n"); assert m.nhan_viec(c) == 1; v = next(y for y in m.cac_viec() if "lúc mất điện" in y.phan("Giám đốc giao")); con = {y.p.name: y.p.read_bytes() for y in m.cac_viec() if y.p != v.p}; v.p.write_bytes(rong); NK.clear()
    assert m.nhan_viec(c) == 1; l = [y for y in m.cac_viec() if "lúc mất điện" in y.phan("Giám đốc giao")]; assert len(l) == 1 and l[0].d["trang"] == "cho-phieu" and sum("lời giao vẫn còn" in y.lower() for y in NK) == 1, NK
    assert m.doc(m.GIAO).count("Viết bài lúc mất điện ✔ [[") == 1 and {y.p.name: y.p.read_bytes() for y in m.cac_viec() if y.p != l[0].p} == con and any(z.read_bytes() == rong for z in (m.GOC / "sao-luu").glob("viec-rong-*/V-*.md")); NK.clear(); assert m.nhan_viec(c) == 0 and not NK
    l[0].p.unlink(); assert m.nhan_viec(c) == 0 and not NK; m.ghi(m.GIAO, m.doc(m.GIAO).replace("lúc mất điện", "lúc trước"))
la = m.SO / "Việc" / "V-8888 Lạ.md"; la.write_bytes(b""); assert m.nhan_viec(c) == 0 and len(NK) == 1 and "giao lại giúp" in NK[0] and not la.exists()
m.hoi_nao = cu_hoi; m.nhat_ky = nk_that
print("ĐẠT")
