"""Thử cả công ty: luật, sổ và việc dựng lại từ sổ. Chỉ dùng sổ giả.

    python -X utf8 thu_cong_ty.py TEP_CHAY_THU
    python -X utf8 thu_cong_ty.py --rust RUSTC     # dịch tạm bằng Rust thường, KHÔNG phải chứng minh

Bảng luật ở đây viết lại từ MO-TA.md, không chép từ mã Rattle, để hai bên soát nhau.
"""
from __future__ import annotations
import concurrent.futures as cf, datetime, json, os, random, re, subprocess, sys, tempfile, time, unicodedata
from pathlib import Path

import thu_so
from thu_so import GOC, chuoi

DAU_TEP = GOC.parent / "mau" / "khoi-dau.json"; DAU = json.loads(DAU_TEP.read_text("utf-8")); CHAY: list[str] = []
LENH = ["chia", "bo-phieu", "nop", "hong", "nhan", "sua", "dung", "bo", "theo-phep", "xin-rieng"]; AI = ["giam-doc", "tho", "ban", "may"]

nv = lambda ten, lam=True, **k: {"ten": ten, "phong": "Phòng", "nhom": "Nhóm", "viec": "Làm việc.", "lam_bai": lam, **k}
BAN = ["Minh An", "Kosalla", "Diệu Âm", "Trí Quang"]; LAP = ["lap", [*(nv(x, False) for x in BAN), nv("Chánh Trực", False), nv("An Lạc"), nv("Huệ Minh")]]; NGUOI = LAP[1]; NGAY = ["ngay", "2027-01-01"]

DAU_THANH = ["", "\u0300", "\u0301", "\u0309", "\u0303", "\u0323"]; CHU_VIET = {unicodedata.normalize("NFC", a + t) for a in "aăâeêioôơuưy" for t in DAU_THANH} | set("đbcdfghjklmnpqrstvwxz0123456789"); CHU_VIET |= {x.upper() for x in CHU_VIET}
def khung(ten: str) -> str | None:
    """Bỏ dấu, chữ thường, i l 1 là một, o 0 là một. Viết bằng bảng Unicode, khác cách viết trong mã Rattle."""
    if not ten or any(not tu or set(tu) - CHU_VIET for tu in ten.split(" ")): return None
    return "".join(x for x in unicodedata.normalize("NFD", ten.lower().replace("đ", "d")) if not unicodedata.combining(x)).translate(str.maketrans("i10", "llo", " ")).replace("rn", "m").replace("vv", "w")
def la_ngay(x: str) -> datetime.date | None:
    try: return datetime.date.fromisoformat(x) if re.fullmatch(r"\d{4}-\d\d-\d\d", x, re.ASCII) else None
    except ValueError: return None
TEN_LENH = {"nhan": "Giám đốc nhận {v}.", "dung": "Giám đốc dừng {v}.", "bo": "Giám đốc bỏ {v}.", "hong": "{v} bị hỏng một lần.", "theo-phep": "Minh An xét {v} là việc thường, làm theo phép chung.", "xin-rieng": "{v} được đưa ra Ban quản trị bỏ phiếu riêng."}
CHI_XET = {khung(x) for x in [*BAN, "Chánh Trực"]}

class Mau:
    """Bảng chuyển trạng thái theo MO-TA.md, và luật nhân sự."""
    def __init__(s): s.v: list[dict] = []; s.khoi = 1; s.ng: list[dict] = []; s.xin: list = []; s.tr: dict = {}; s.ngay = "0000-00-00"; s.gio = "2027-01-01 00:00:00"; s.nk: list = []; s.de: list = []; s.phep = s.hoi = False; s.lp: list = []
    def noi(s, dong: str) -> bool: s.nk.append((s.gio[:10], f"- {s.gio[11:16]} {dong}\n")); return True
    def luc(s, gio: str) -> bool: s.gio = gio; return True
    def dem(s, x: dict, chu: str | None) -> bool:
        """Việc mỗi ngày một lần: ngày đã qua, không quá tám hôm, mới hơn lần trước cùng loại."""
        loai, ngay = x["lenh"], x["ngay"]; a, b = la_ngay(ngay), la_ngay(s.ngay)
        if bool((chu or "").strip()) != (loai == "duyet-ngay" or bool(x.get("nhac"))) or chu is not None and not chu.strip(): return False
        if not a or not b or not 1 <= (b - a).days <= 8 or not s.ng or any(y["lenh"] == loai and y["ngay"] >= ngay for y, _ in s.de): return False
        if loai == "nhac":
            ds = x["nhac"]
            if len(ds) > 5 or len({y["ma"] for y in ds}) < len(ds) or any(y["ma"] >= len(s.v) or s.v[y["ma"]].get("nop") != ngay or s.v[y["ma"]]["ng"] != y["nguoi"] or y["dieu"] > 10 for y in ds): return False
            s.noi(f"Ban Đạo đức đọc bài ngày {ngay}, nhắc {len(ds)} lần.")
        if loai == "duyet-ngay":
            if len(x["phieu"]) != len(s.ng) or x["den_khoi"] >= s.khoi: return False
            s.noi(f"Cả công ty xét nhật ký ngày {ngay}: {sum(x['phieu'])}/{len(s.ng)} người thuận.")
        y = {**x, **({"chu": s.khoi} if chu else {})}; s.khoi += 1 + bool(chu); s.de.append([y, chu and chu.strip()]); return True
    def lam_lenh(s, c: list) -> bool: return getattr(s, {"xin": "xin_", "ngay": "ngay_", "hoi-phep": "hoi_", "phep": "phep_", "rut-phep": "rut_"}.get(c[0], c[0]))(*c[1:])
    def hop(s, n: dict) -> bool: return khung(n["ten"]) is not None and all(x.strip() == x and x and not any(unicodedata.category(c) in ("Cc", "Cf", "Mn", "Zl", "Zp") or c in "\u2800\u3164\u115f\u1160\uffa0" or c != " " and c.isspace() for c in x) for x in (n["phong"], n["nhom"], n["viec"])) and not (n["lam_bai"] and khung(n["ten"]) in CHI_XET)
    def lap(s, ds: list) -> bool:
        ten = [khung(n["ten"]) for n in ds]
        if s.ng or len(ds) > 40 or len(set(ten)) < len(ten) or not all(map(s.hop, ds)) or not {x for x in BAN} <= {n["ten"] for n in ds}: return False
        s.ng = list(ds); s.khoi += 1; return s.noi(f"Giám đốc lập công ty, {len(ds)} người.")
    def xin_(s, n, p, ly_do) -> bool:
        if not s.ng or len(s.ng) >= 40 or not all(p) or not ly_do.strip() or not s.hop(n) or khung(n["ten"]) in [khung(x["ten"]) for x in s.ng] or any(x[1] is None for x in s.xin): return False
        s.xin.append([n, None, ly_do.strip(), s.khoi]); s.khoi += 2; return s.noi(f"Ban quản trị xin thêm {n['ten']}.")
    def duyet(s, i: int, y: bool) -> bool:
        if i >= len(s.xin) or s.xin[i][1] is not None: return False
        s.xin[i][1] = y; s.khoi += 1; s.ng += [s.xin[i][0]] * y; return s.noi(f"Giám đốc {'' if y else 'không '}đồng ý thêm người.")
    def tran(s, ten: str, n: int) -> bool:
        if not re.fullmatch(r"[A-Za-z0-9._:/-]+", ten) or n > 10000: return False
        s.tr[ten] = [n, s.tr.get(ten, [0, {}])[1]]; s.khoi += 1; return s.noi(f"Giám đốc đặt trần {ten}: {n} lượt mỗi ngày.")
    def luot(s, ngay: str, ten: str) -> bool:
        if ten not in s.tr or not la_ngay(ngay): return False
        ngay = max(ngay, s.ngay)
        if not la_ngay(s.ngay) or (la_ngay(ngay) - la_ngay(s.ngay)).days > 7 or s.tr[ten][1].get(ngay, 0) >= s.tr[ten][0]: return False
        s.ngay = ngay; s.tr[ten][1][ngay] = s.tr[ten][1].get(ngay, 0) + 1; s.khoi += 1; return True
    def ngay_(s, ngay: str) -> bool:
        if not la_ngay(ngay) or ngay == s.ngay: return False
        s.ngay = ngay; s.khoi += 1; return s.noi(f"Giám đốc xác nhận ngày {ngay}.")
    def hoi_(s) -> bool:
        if not s.ng or s.hoi: return False
        s.hoi = True; s.khoi += 1; return s.noi("Giám đốc hỏi Ban quản trị về phép chung.")
    def phep_(s, p: list, loi: str) -> bool:
        if not s.hoi or not (loi or "").strip(): return False
        s.lp.append([s.khoi, loi.strip()]); s.khoi += 2; s.hoi = False; s.phep = all(p); s.noi(f"Ban quản trị bỏ phiếu phép chung: {sum(p)}/4 người thuận."); return s.keo_ve()
    def rut_(s, i: int | None, ly_do: str | None) -> bool:
        co = bool((ly_do or "").strip())
        if not (s.hoi or s.phep) or (i is None) == co or i is None and ly_do is not None or i is not None and (i >= len(s.ng) or s.ng[i]["ten"] not in BAN): return False
        if co: s.lp.append([s.khoi, ly_do.strip()]); s.khoi += 1
        s.khoi += 1; s.hoi = s.phep = False; s.noi("Giám đốc rút phép chung." if i is None else f"{s.ng[i]['ten']} rút phép chung."); return s.keo_ve()
    def keo_ve(s) -> bool:
        """Hết phép thì việc đang làm dở theo phép dừng lại, sang phiên mới, chờ phiếu riêng."""
        for i, v in enumerate(s.v):
            if not s.phep and v["chung"] and v["t"] == "Moi": s.v[i] = {**v, "t": "ChoPhieu", "phien": v["phien"] + 1, "p": [False] * 4, "hong": 0, "chung": False, "rieng": True}; s.noi(f"V-{i + 1:04} quay về chờ phiếu riêng.")
        return True
    def doi(s, ma: int, n: int, ly_do: str) -> bool:
        if ma >= len(s.v) or s.v[ma]["ng"] in (None, n) or n >= len(s.ng) or not s.ng[n]["lam_bai"]: return False
        return s.lam(ma, "giam-doc", {"lenh": "sua"}, ly_do, n)
    def chia(s, ma: int, n: int, ten: str) -> bool:
        if not ten.strip() or len(ten) > 120 or n >= len(s.ng) or not s.ng[n]["lam_bai"]: return False
        return s.lam(ma, "tho", {"lenh": "chia"}, ten, n)
    def giao(s, de: str) -> bool:
        de = de.strip()
        if not 6 <= len(de) <= 600: return False
        s.v.append({"t": "ChuaChia", "chia": False, "phien": 0, "p": [False] * 4, "hong": 0, "xong": False, "chung": False, "rieng": False, "ng": None, "bao": None, "kem": [s.khoi, de]}); s.khoi += 2; return s.noi(f"Giám đốc giao V-{len(s.v):04}.")
    def lam(s, ma: int, ai: str, l: dict, chu: str | None, ng: int | None = None) -> bool:
        chu = (chu or "").strip() or None
        if l["lenh"] in ("sua", "xin-rieng") and not chu: return False
        if ma >= len(s.v): return False
        v = s.v[ma]; t, n = v["t"], dict(v); khop = l.get("phien") == v["phien"]
        def phien_moi(): n.update(t="ChoPhieu" if n["chia"] else "ChuaChia", phien=v["phien"] + 1, p=[False] * 4, hong=0, chung=False)
        match (ai, l["lenh"]):
            case ("tho", "chia") if t == "ChuaChia" and ng is not None: n["chia"] = True; n["ng"] = ng; phien_moi()
            case ("ban", "bo-phieu") if t == "ChoPhieu" and khop: n.update(t="Moi" if all(l["phieu"]) else "ChuaThuan", p=l["phieu"], hong=0, chung=False)
            case ("ban", "theo-phep") if t == "ChoPhieu" and khop and s.phep and all(l["phieu"]) and not v["rieng"]: n.update(t="Moi", p=l["phieu"], hong=0, chung=True)
            case ("may", "xin-rieng") if t in ("ChoPhieu", "Moi") and khop and not v["rieng"]: phien_moi(); n["rieng"] = True
            case ("tho", "nop") if t == "Moi" and khop and not (l["ngoai"] and v["chung"]): n.update(t="ChoClaude" if l["ngoai"] else "ChoGiamDoc", hong=0)
            case ("may", "hong") if t in ("ChoPhieu", "Moi") and khop: n.update(hong=v["hong"] + 1) if v["hong"] < 2 else n.update(t="Dung", hong=0)
            case ("giam-doc", "nhan") if t in ("ChoGiamDoc", "ChoClaude"): n.update(t="Xong", hong=0, xong=True)
            case ("giam-doc", "sua"): phien_moi(); n["ng"] = v["ng"] if ng is None else ng
            case ("giam-doc", "dung") if t not in ("Xong", "DaBo", "Dung"): n.update(t="Dung", hong=0)
            case ("giam-doc", "bo") if t != "DaBo": n.update(t="DaBo", hong=0)
            case _: return False
        if chu: n["kem"] = [*v["kem"], s.khoi, chu]; s.khoi += 1
        # Kể bằng tên người đang giữ việc trước khi đổi.
        ten = lambda i: s.ng[i]["ten"] if i is not None else "Một người"; so, lenh = f"V-{ma + 1:04}", l["lenh"]
        if lenh == "nop": n["nop"] = s.gio[:10]
        if ng is not None: n["nop"] = ""
        s.khoi += 1; s.v[ma] = n
        return s.noi({"chia": lambda: f"Minh An chia {so} cho {ten(ng)}.", "bo-phieu": lambda: f"Ban quản trị bỏ phiếu {so}: {sum(l['phieu'])}/4 người thuận.", "nop": lambda: f"{ten(v['ng'])} nộp {so}{', chuyển đội Claude' if l['ngoai'] else ''}.",
                      "sua": lambda: f"Giám đốc trả lại {so}." if ng is None else f"Giám đốc đổi {so} sang {ten(ng)}."}.get(lenh, lambda: TEN_LENH[lenh].format(v=so))())
    def bao(s, ma: int, phien: int, chu: str) -> bool:
        if not chu.strip() or ma >= len(s.v) or s.v[ma]["t"] != "ChoClaude" or s.v[ma]["phien"] != phien or s.v[ma]["bao"] == phien: return False
        s.v[ma] = {**s.v[ma], "bao": phien, "kem": [*s.v[ma]["kem"], s.khoi, chu.strip()]}; s.khoi += 2; return s.noi(f"Claude báo kết quả V-{ma + 1:04}.")
    def che(s, khoi: int, ly_do: str) -> bool: return s.che_that(khoi, ly_do) and s.noi(f"Giám đốc che khối {khoi}.")
    def che_that(s, khoi: int, ly_do: str) -> bool:
        for x in s.de:
            if x[0].get("chu") == khoi and ly_do.strip(): x[1] = None; s.khoi += 1; return True
        for x in s.lp:
            if x[0] == khoi and ly_do.strip(): x[1] = None; s.khoi += 1; return True
        for x in s.xin:
            if x[3] == khoi and ly_do.strip(): x[2] = None; s.khoi += 1; return True
        for v in s.v:
            for i in range(0, len(v["kem"]), 2):
                if v["kem"][i] == khoi and ly_do.strip(): v["kem"] = [*v["kem"][:i + 1], None, *v["kem"][i + 2:]]; s.khoi += 1; return True
        return False
    def ke(s) -> list: return [[[v["t"], v["phien"], *v["p"], v["hong"], v["xong"], v["ng"], *v["kem"]] for v in s.v], [n["ten"] for n in s.ng], [y for x in s.xin for y in x[1:3]], [y for x in s.tr.values() for y in (x[0], x[1].get(s.ngay, 0))], [y for x in s.de for y in ({"ai": "tho", **x[0]}, x[1])], "".join(d for n, d in s.nk if n == "2027-01-01"), [s.phep, s.hoi, *(y for x in s.lp for y in x)], [[v["chung"], v["rieng"]] for v in s.v]]

def chay(tep: Path, lenh: list, hat: str) -> tuple[int, list[str]]:
    l = tep.with_suffix(f".lenh{hat}"); l.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lenh), "utf-8", newline="\n")
    q = subprocess.run([*CHAY, str(tep), str(DAU_TEP), hat, str(l)], capture_output=True, text=True, encoding="utf-8", timeout=100); return q.returncode, (q.stdout + q.stderr).rstrip("\n").split("\n")

def bo_lenh(r: random.Random, n: int) -> tuple[list, list, list]:
    """Phần lớn đi đúng đường để tới được mọi trạng thái, còn lại là lệnh bừa."""
    m, ds, kq = Mau(), [LAP, NGAY], ["1", "1"]; m.lap(LAP[1]); m.ngay_(NGAY[1])
    for _ in range(n):
        x = r.random()
        if x < .06:
            c = r.choice([["tran", r.choice(["opus", "gemini", " "]), r.choice([0, 1, 3, 10000, 10001])], ["duyet", r.randrange(len(m.xin) + 1), r.random() < .6], ["xin", nv(r.choice(["Từ Hoà", "từ hoà", "AN LẠC", f"Người {r.randrange(99)}", "Kosalla", "hai\ndòng", "Từ  Hoà", "Ân Lạc", "Chanh Truc"]), r.random() < .8), [r.random() < .9 for _ in range(4)], r.choice(["thiếu người", "thiếu người", " "])], LAP, ["ngay", r.choice(["2027-01-01", "2027-01-02", "2027-01-03", "2026-12-31", "2027-03-15", "2027-02-29"])]])
            d = m.lam_lenh(c)
        elif x < .09: c = r.choice([["hoi-phep"], ["hoi-phep"], ["phep", [r.random() < .97 for _ in range(4)], r.choice(["cả bốn người nói lời này"] * 9 + [" "])], ["phep", [True] * 4, "thuận cả"], ["rut-phep", *r.choice([[None, None], [0, "thấy không ổn"], [3, "lo việc lạ"], [5, "không phải người của ban"], [1, " "], [None, "thừa chữ"], [99, "không có ai"]])] if r.random() < .5 else ["hoi-phep"]]); d = m.lam_lenh(c)
        elif x < .10: c = ["luc", r.choice(["2027-01-01 10:05:00", "2027-01-01 23:59:59", "2027-01-02 02:10:00"])]; d = m.luc(c[1])
        elif x < .14:
            ngay = r.choice(["2026-12-31", "2027-01-01", "2027-01-01", "2027-01-02", "2026-12-20", "2027-02-30"]); loai = r.choice(["nhac", "nhac", "duyet-ngay", "xet-nguoi"]); y: dict = {"ai": "tho", "lenh": loai, "ngay": ngay}
            if loai == "nhac": hop = [i for i, v in enumerate(m.v) if v.get("nop") == ngay]; y["nhac"] = [{"ma": i, "nguoi": m.v[i]["ng"] if r.random() < .9 and m.v[i]["ng"] is not None else 5, "dieu": r.choice([0, 3, 10, 10, 11] if r.random() < .2 else [3])} for i in (r.sample(hop, min(len(hop), r.randrange(1, 7))) if hop and r.random() < .8 else [0] * (r.randrange(0, 3) if m.v else 0))]
            if loai == "duyet-ngay": y["phieu"] = [r.random() < .9 for _ in range(len(m.ng) + (r.random() < .1))]; y["den_khoi"] = m.khoi - r.choice([1, 1, 1, 0])
            c = ["dem", y, (r.choice(["lời nhắc", " hai\ndòng "]) if loai == "duyet-ngay" or y.get("nhac") else None) if r.random() < .93 else r.choice([None, " ", "thừa chữ"])]; d = m.dem(c[1], c[2])
        elif x < .22: c = ["luot", r.choice(["2027-01-01", "2027-01-01", "2027-01-02", "2026-12-31", "2027-1-1", "hôm nay", "2027-01-08", "2027-01-10", "2027-04-31", "9999-12-31", "2026-99-99"][:11 if r.random() < .3 else 2]), r.choice(["opus", "gemini", "lạ"])]; d = m.lam_lenh(c)
        elif x < .29 or not m.v: c = ["giao", r.choice(["việc nhỏ số một", "  đề có khoảng trắng  ", "ngắn", "", "六和敬 六和敬", "a" * 600, "a" * 601, "dòng\u2028lạ \"x\""])]; d = m.giao(c[1])
        elif x < .33: c = ["che", r.randrange(0, m.khoi + 2), r.choice(["lỡ ghi", "lỡ ghi", " "])]; d = m.che(c[1], c[2])
        else:
            ma = r.randrange(len(m.v) + (r.random() < .03)); v = m.v[min(ma, len(m.v) - 1)]; dung = {"ChuaChia": ("tho", "chia"), "ChoPhieu": ("ban", "bo-phieu"), "Moi": ("tho", "nop"), "ChoGiamDoc": ("giam-doc", "nhan"), "ChoClaude": ("giam-doc", "nhan")}.get(v["t"])
            if v["t"] == "ChoPhieu" and m.phep and not v["rieng"] and r.random() < .8: dung = ("ban", "theo-phep")
            if v["t"] in ("ChoPhieu", "Moi") and r.random() < .08: dung = ("may", "xin-rieng")
            ai, ten = dung if dung and r.random() < .6 else ("may", "hong") if r.random() < .3 else ("giam-doc", r.choice(["sua", "dung", "bo"])) if r.random() < .5 else (r.choice(AI), r.choice(LENH))
            if r.random() < (.6 if v["t"] == "ChoClaude" else .03): c = ["bao", ma, v["phien"] if r.random() < .9 else r.choice([0, v["phien"] + 1]), r.choice(["đã sửa trên bản sao", "  chưa làm được ", " "])]; d = m.bao(*c[1:]); ds.append(c); kq.append("1" if d else "0"); continue
            l: dict = {"lenh": ten}; phien = v["phien"] if r.random() < .9 else r.choice([0, v["phien"] + 1, 2**64 - 1])
            if ten in ("bo-phieu", "nop", "hong", "theo-phep", "xin-rieng"): l["phien"] = phien
            if ten in ("bo-phieu", "theo-phep"): l["phieu"] = [True] * 4 if r.random() < .7 else [r.random() < .7 for _ in range(4)]
            if ten == "nop": l["ngoai"] = r.random() < .4
            if ten == "sua": l["so_chu"] = r.choice([0, 1, 99])
            if ten == "sua" and ai == "giam-doc" and r.random() < .4: c = ["doi", ma, r.choice([5, 6, 5, 6, 0, 4, 99]), r.choice(["giao nhầm người", "giao nhầm người", " "])]; d = m.doi(*c[1:]); ds.append(c); kq.append("1" if d else "0"); continue
            if ten == "chia" and r.random() < .9: c = ["chia", ma, r.choice([5, 5, 6, 6, 0, 4, len(m.ng) - 1, 99]), r.choice(["Tên việc", "Tên việc", " ", "x" * 121])]; d = m.chia(*c[1:]); ds.append(c); kq.append("1" if d else "0"); continue
            c = ["lam", ma, ai, l, r.choice([None, "", "  ", "lý do: làm lại", "bài\nnhiều dòng"])]; d = m.lam(ma, ai, l, c[4])
        ds.append(c); kq.append("1" if d else "0")
    return ds, kq, m.ke()

def so_lon(tam: Path, xet, ten: str = "to.jsonl") -> tuple[float, int]:
    t = tam / ten; k = chuoi.tao(1, "t", "nhan-su", {"ai": "giam-doc", "lenh": "lap", "nguoi": NGUOI}, DAU["ma"]); to = [chuoi.dong(DAU), chuoi.dong(k)]; n = 2
    for v in range(14286):
        for loai, noi in (("chu", f"Nam mô việc thứ {v}"), ("viec", {"ma": v, "ai": "giam-doc", "lenh": "giao", "chu": n}), ("viec", {"ma": v, "ai": "tho", "lenh": "chia", "nguoi": 5}), ("viec", {"ma": v, "ai": "ban", "lenh": "bo-phieu", "phien": 1, "phieu": [True] * 4}), ("chu", "Bài nộp " * 40), ("viec", {"ma": v, "ai": "tho", "lenh": "nop", "phien": 1, "ngoai": False, "chu": n + 4}), ("viec", {"ma": v, "ai": "giam-doc", "lenh": "nhan"})):
            k = chuoi.tao(k["so"] + 1, "t", loai, noi, k["ma"]); to.append(chuoi.dong(k))
        n += 7
    t.write_bytes("".join(to).encode()); a = time.time()
    if not CHAY: return 0, n
    ma, ra = chay(t, [], "1"); giay = time.time() - a; xet("sổ lớn", ma == 0 and len(json.loads(ra[-1])[0]) == 14286 and json.loads(ra[-1])[0][-1][0] == "Xong", ra[-1][:200]); return giay, n

def main() -> int:
    bat_dau = time.time(); tam = Path(tempfile.mkdtemp(prefix="thu-so-ct-")); r = random.Random(int(os.environ.get("HAT", "11"))); loi: list[str] = []; dem: dict = {}; toi: dict = {}; nhan: dict = {}
    CHAY[:] = [str(thu_so.dich_rust(sys.argv[2], tam, "chay_thu") if sys.argv[1] == "--rust" else Path(sys.argv[1]).resolve())]
    def xet(ten, dung, noi=""):
        dem[ten] = dem.get(ten, 0) + 1
        if not dung: loi.append(f"{ten}: {noi}")

    # 1. Lệnh bừa: trả lời từng lệnh đúng như bảng, bảng cuối đúng, sổ nguyên vẹn, tắt mở lại vẫn y vậy.
    bo = [(tam / f"b{n}.jsonl", *bo_lenh(r, 120)) for n in range(80)]
    def mot(b):
        t, ds, kq, ke = b; ma, ra = chay(t, ds, str(1000)); d1 = ma == 0 and ra[:-1] == kq and json.loads(ra[-1]) == ke
        so = t.read_bytes(); ma2, ra2 = chay(t, [], "2000"); return d1, ma2 == 0 and json.loads(ra2[-1]) == ke and t.read_bytes() == so and thu_so.python_noi(t, DAU)["nguyen"], f"{t} {ra[-1][:150]} {ra2[-1][:150]}"
    with cf.ThreadPoolExecutor(8) as ex:
        for (d1, d2, n), b in zip(ex.map(mot, bo), bo):
            xet("làm theo luật", d1, n); xet("mở lại y nguyên", d2, n)
            for c, k in zip(b[1], b[2]): ten = c[3]["lenh"] if c[0] == "lam" else c[0]; nhan[ten] = nhan.get(ten, 0) + (k == "1")
            for v in b[3][0]: toi[v[0]] = toi.get(v[0], 0) + 1

        # 2. Sổ có dòng trái luật, dù mã nối đúng hết: phải từ chối mở và chỉ đúng khối.
        xau = [{"ma": 0, "ai": "tho", "lenh": "nhan"}, {"ma": 0, "ai": "giam-doc", "lenh": "nhan"}, {"ma": 0, "ai": "ban", "lenh": "bo-phieu", "phien": 9, "phieu": [True] * 4}, {"ma": 7, "ai": "giam-doc", "lenh": "bo"},
               {"ma": 0, "ai": "giam-doc", "lenh": "sua", "so_chu": 5}, {"ma": 0, "ai": "giam-doc", "lenh": "giao", "chu": 1}, {"ma": 5, "ai": "giam-doc", "lenh": "giao", "chu": 3}, {"ma": 0, "ai": "ai đó", "lenh": "bo"}, {"ma": 0, "ai": "tho", "lenh": "xoa"},
               {"ma": 0, "ai": "ban", "lenh": "bo-phieu", "phien": 0, "phieu": [True] * 3}, {"ma": 0, "ai": "giam-doc", "lenh": "bo", "chu": 2}, {"ma": -1, "ai": "giam-doc", "lenh": "bo"}, "rác", None, {"ma": 0, "ai": "tho", "lenh": "chia"}, {"ma": 0, "ai": "tho", "lenh": "chia", "nguoi": 0, "chu": 3}, {"ma": 0, "ai": "giam-doc", "lenh": "bo", "nguoi": 0}, {"ai": "tho", "lenh": "lap", "nguoi": NGUOI}, {"ai": "giam-doc", "lenh": "lap", "nguoi": NGUOI[1:]}, {"ai": "giam-doc", "lenh": "lap", "nguoi": [nv(x) for x in BAN]}, {"ai": "giam-doc", "lenh": "lap", "nguoi": [{**x, "lam_bai": x["lam_bai"] or x["ten"] == "Chánh Trực"} for x in NGUOI]}, {"ai": "ban", "lenh": "xin", "nguoi": nv("Từ Hoà"), "phieu": [True] * 4, "chu": 3}, {"ai": "giam-doc", "lenh": "duyet", "xin": 0, "dong_y": True}, {"ai": "may", "lenh": "luot", "ngay": "2027-01-01", "ten": "opus"}, {"ai": "tho", "lenh": "tran", "ten": "opus", "tran": 9}, {"ai": "may", "lenh": "ngay", "ngay": "2027-01-01"}, {"ai": "giam-doc", "lenh": "ngay", "ngay": "2027-99-99"}, {"ma": 0, "ai": "giam-doc", "lenh": "sua", "so_chu": 5, "chu": 3, "nguoi": 5}, {"ma": 1, "ai": "tho", "lenh": "giao", "chu": 3}, {"ma": 2**64, "ai": "giam-doc", "lenh": "bo"}]
        def trai(n):
            t = tam / f"x{n}.jsonl"; ds = [DAU]
            for loai, noi in (("chu", "đề bài thật"), ("viec", {"ma": 0, "ai": "giam-doc", "lenh": "giao", "chu": 1}), ("chu", "chữ rời"), ("nhan-su" if isinstance(xau[n], dict) and "lenh" in xau[n] and "ma" not in xau[n] else "viec", xau[n]), ("nhat-ky", "sau đó")): ds.append(chuoi.tao(len(ds), "t", loai, noi, ds[-1]["ma"], "%032x" % len(ds)))
            b = "".join(map(chuoi.dong, ds)).encode(); t.write_bytes(b); ma, ra = chay(t, [], "5"); return ma == 1 and "khối 4" in ra[0] and t.read_bytes() == b, f"{xau[n]} {ra}"
        for d, n in ex.map(trai, range(len(xau))): xet("dòng trái luật", d, n)

        # 2b. Như trên nhưng công ty đã lập, có một việc đã chia và đã dùng hết lượt. Dòng đúng luật đứng đầu để biết sổ nền mở được.
        nen = tam / "nen.jsonl"; chay(nen, [LAP, NGAY, ["giao", "việc nhỏ số một"], ["giao", "việc nhỏ số hai"], ["chia", 0, 5, "Tên"], ["tran", "opus", 1], ["luot", "2027-01-01", "opus"]], "1"); dong_nen = nen.read_bytes(); k0 = json.loads(dong_nen.split(b"\n")[-2]); gd, ban, may, P4 = {"ai": "giam-doc"}, {"ai": "ban"}, {"ai": "may"}, [True] * 4; c = k0["so"] + 1
        xn = lambda ten, **k: {**ban, "lenh": "xin", "nguoi": nv(ten), "phieu": P4, "chu": c, **k}
        sau = [(xn("Từ Hoà"), 1), ({**gd, "lenh": "sua", "ma": 0, "so_chu": 3, "nguoi": 6, "chu": c}, 1), ({**may, "lenh": "luot", "ngay": "2027-01-02", "ten": "opus"}, 1), ({**gd, "lenh": "ngay", "ngay": "2026-12-31"}, 1),
               (xn("Huệ Minh"), 0), (xn("HuệMinh"), 0), (xn("Kosa11a"), 0), (xn("Từ Hoà", phieu=[True, True, False, True]), 0), (xn("Từ Hoà", ai="giam-doc"), 0), ({**gd, "lenh": "lap", "nguoi": NGUOI}, 0), ({**may, "lenh": "luot", "ngay": "2027-01-01", "ten": "opus"}, 0), ({**may, "lenh": "luot", "ngay": "2026-12-31", "ten": "opus"}, 0), ({**may, "lenh": "luot", "ngay": "2027-01-09", "ten": "opus"}, 0),
               ({**may, "lenh": "ngay", "ngay": "2027-01-02"}, 0), ({**may, "lenh": "tran", "ten": "opus", "tran": 9}, 0), ({**gd, "lenh": "sua", "ma": 0, "so_chu": 3, "nguoi": 5, "chu": c}, 0), ({**gd, "lenh": "sua", "ma": 0, "so_chu": 3, "nguoi": 0, "chu": c}, 0), ({**gd, "lenh": "sua", "ma": 1, "so_chu": 3, "nguoi": 6, "chu": c}, 0), ({"ai": "tho", "lenh": "chia", "ma": 1, "nguoi": 4, "chu": c}, 0), ({"ai": "tho", "lenh": "sua", "ma": 0, "so_chu": 3, "nguoi": 6, "chu": c}, 0), ({**gd, "lenh": "duyet", "xin": 0, "dong_y": True}, 0), ({**gd, "lenh": "hoi-phep"}, 1), ({**ban, "lenh": "hoi-phep"}, 0), ({**gd, "lenh": "hoi-phep", "chu": c}, 0), ({**ban, "lenh": "phep", "phieu": P4, "chu": c}, 0), ({**gd, "lenh": "rut-phep"}, 0), ({**ban, "lenh": "theo-phep", "ma": 0, "phien": 1, "phieu": P4}, 0), ({**may, "lenh": "xin-rieng", "ma": 0, "phien": 1, "chu": c}, 1), ({**may, "lenh": "xin-rieng", "ma": 0, "phien": 1}, 0), ({"ai": "tho", "lenh": "xin-rieng", "ma": 0, "phien": 1, "chu": c}, 0)]
        def chen(n):
            noi, duoc = sau[n]; t = tam / f"s{n}.jsonl"; k1 = chuoi.tao(c, "t", "chu", "lý do", k0["ma"]); k2 = chuoi.tao(c + 1, "t", "viec" if "ma" in noi else "nhan-su", noi, k1["ma"]); t.write_bytes(dong_nen + (chuoi.dong(k1) + chuoi.dong(k2)).encode()); ma, ra = chay(t, [], "5"); return (ma == 0) if duoc else (ma == 1 and f"khối {c + 1}" in ra[0]), f"{noi} {ra}"
        for d, n in ex.map(chen, range(len(sau))): xet("chèn dòng nhân sự", d, n)

        # 2b'. Phép chung đang hỏi, đang có, hay đã rút: dòng nào được, dòng nào không.
        HP, PH, RU = {**gd, "lenh": "hoi-phep"}, {**ban, "lenh": "phep", "phieu": P4, "chu": "mới"}, {**ban, "lenh": "rut-phep", "nguoi": 1, "chu": "mới"}; TP = {**ban, "lenh": "theo-phep", "ma": 0, "phien": 1, "phieu": P4}; C1 = [["giao", "việc nhỏ số một"], ["chia", 0, 5, "Tên"]]; co = [*C1, ["hoi-phep"], ["phep", P4, "thuận"]]
        cac_phep = [(PH, [*C1, ["hoi-phep"]], 1), ({**PH, "phieu": [True, False, True, True]}, [*C1, ["hoi-phep"]], 1), ({**PH, "ai": "tho"}, [*C1, ["hoi-phep"]], 0), ({**PH, "ai": "giam-doc"}, [*C1, ["hoi-phep"]], 0), ({**PH, "phieu": [True] * 3}, [*C1, ["hoi-phep"]], 0), ({k: x for k, x in PH.items() if k != "chu"}, [*C1, ["hoi-phep"]], 0), (HP, [*C1, ["hoi-phep"]], 0), (HP, co, 1), (PH, co, 0),
                    (TP, co, 1), ({**TP, "ai": "tho"}, co, 0), ({**TP, "ai": "may"}, co, 0), ({**TP, "phien": 0}, co, 0), ({**TP, "phieu": [True, True, True, False]}, co, 0), (TP, [*C1, ["hoi-phep"]], 0), (TP, [*co, ["rut-phep", 0, "lo"]], 0), ({**TP, "phien": 2}, [*co, ["lam", 0, "may", {"lenh": "xin-rieng", "phien": 1}, "lo"]], 0),
                    (RU, co, 1), ({**RU, "nguoi": 4}, co, 0), ({**RU, "nguoi": 99}, co, 0), ({**RU, "ai": "giam-doc"}, co, 0), ({**RU, "ai": "tho"}, co, 0), ({k: x for k, x in RU.items() if k != "nguoi"}, co, 0), ({**gd, "lenh": "rut-phep"}, co, 1), ({**gd, "lenh": "rut-phep", "chu": "mới"}, co, 0), (RU, [*co, ["rut-phep", 0, "lo"]], 0)]
        def chen_phep(n):
            noi, them, duoc = cac_phep[n]; t = tam / f"phep{n}.jsonl"; chay(t, [LAP, NGAY, *them], "1"); d = t.read_bytes(); k0 = json.loads(d.split(b"\n")[-2]); k1 = chuoi.tao(k0["so"] + 1, "t", "chu", "lời", k0["ma"]); noi = {k: k1["so"] if k == "chu" else x for k, x in noi.items()}; k2 = chuoi.tao(k1["so"] + 1, "t", "viec" if "ma" in noi else "nhan-su", noi, k1["ma"])
            t.write_bytes(d + (chuoi.dong(k1) + chuoi.dong(k2)).encode()); ma, ra = chay(t, [], "5"); return (ma == 0) if duoc else (ma == 1 and f"khối {k2['so']}" in ra[0]), f"{noi} {them} {ra}"
        for d, n in ex.map(chen_phep, range(len(cac_phep))): xet("chèn dòng phép chung", d, n)

        # 2c. Dòng Claude báo kết quả: đúng việc đang chờ nó, đúng phiên, một lần, và không mang vai khác.
        BAO = [["giao", "việc nhỏ số một"], ["giao", "việc nhỏ số hai"], ["chia", 0, 5, "Tên"], ["lam", 0, "ban", {"lenh": "bo-phieu", "phien": 1, "phieu": P4}, None], ["lam", 0, "tho", {"lenh": "nop", "phien": 1, "ngoai": True}, "phiếu giao việc"]]; B = {"ai": "tho", "lenh": "bao", "ma": 0, "phien": 1}
        def chen_bao(n):
            noi, them, duoc = cac_bao[n]; t = tam / f"bao{n}.jsonl"; chay(t, [LAP, NGAY, *BAO, *them], "1"); d = t.read_bytes(); k0 = json.loads(d.split(b"\n")[-2]); k1 = chuoi.tao(k0["so"] + 1, "t", "chu", "đã sửa", k0["ma"]); noi = {k: k1["so"] if x == "mới" else x for k, x in noi.items() if x is not None}; k2 = chuoi.tao(k1["so"] + 1, "t", "viec", noi, k1["ma"])
            t.write_bytes(d + (chuoi.dong(k1) + chuoi.dong(k2)).encode()); ma, ra = chay(t, [], "5"); return (ma == 0 and json.loads(ra[0])[0][0][0] == "ChoClaude" and "đã sửa" in ra[0]) if duoc else (ma == 1 and f"khối {k2['so']}" in ra[0]), f"{noi} {ra}"
        cac_bao = [({**B, "chu": "mới"}, [], 1), ({**B, "chu": "mới"}, [["bao", 0, 1, "đã báo"]], 0), ({**B, "chu": "mới"}, [["lam", 0, "giam-doc", {"lenh": "nhan"}, None]], 0), *(({**B, "chu": "mới", **k}, [], 0) for k in ({"ai": "giam-doc"}, {"ai": "may"}, {"ai": None}, {"phien": 0}, {"phien": 2}, {"phien": None}, {"ma": 1}, {"ma": 2}, {"chu": None}, {"chu": 3}, {"nguoi": 5}))]
        for d, n in ex.map(chen_bao, range(len(cac_bao))): xet("chèn dòng Claude báo", d, n)

        # 2d. Dòng việc hằng ngày: đúng ngày, đúng người, đủ phiếu, không lặp, và không mượn vai khác.
        NOP = [["giao", "việc nhỏ số một"], ["chia", 0, 5, "Tên"], ["lam", 0, "ban", {"lenh": "bo-phieu", "phien": 1, "phieu": P4}, None], ["lam", 0, "tho", {"lenh": "nop", "phien": 1, "ngoai": False}, "bài nộp"], ["giao", "việc nhỏ số hai"], ["ngay", "2027-01-02"]]; N1 = {"ma": 0, "nguoi": 5, "dieu": 3}
        NH = {"ai": "tho", "lenh": "nhac", "ngay": "2027-01-01", "nhac": [N1], "chu": "mới"}; DU = {"ai": "tho", "lenh": "duyet-ngay", "ngay": "2027-01-01", "phieu": [True] * 7, "den_khoi": 3, "chu": "mới"}; XE = {"ai": "tho", "lenh": "xet-nguoi", "ngay": "2027-01-01"}; bot = lambda x, k: {a: b for a, b in x.items() if a != k}
        cac_dem = [(NH, [], 1), ({**bot(NH, "chu"), "nhac": []}, [], 1), (DU, [], 1), ({**DU, "phieu": [False] * 7}, [], 1), (XE, [], 1), ({**XE, "ngay": "2026-12-25"}, [], 1), (NH, [["dem", {**bot(NH, "chu"), "nhac": []}, None]], 0), (XE, [["dem", XE, None]], 0), ({**XE, "ngay": "2026-12-31"}, [["dem", XE, None]], 0), (DU, [["dem", bot(DU, "chu"), "phiếu"]], 0), (NH, [["doi", 0, 6, "nhầm"]], 0), ({**NH, "nhac": [{**N1, "nguoi": 6}]}, [["doi", 0, 6, "nhầm"]], 0),
                   *((x, [], 0) for x in ({**NH, "ai": "giam-doc"}, {**DU, "ai": "ban"}, {**XE, "ai": "may"}, bot(XE, "ai"), {**XE, "ngay": "2027-01-02"}, {**XE, "ngay": "2026-12-24"}, {**XE, "ngay": "2027-02-30"}, {**XE, "ngay": 1}, bot(XE, "ngay"), {**XE, "chu": "mới"}, bot(NH, "chu"), {**NH, "nhac": []}, {**NH, "chu": 2}, {**NH, "nhac": [N1, N1]}, {**NH, "nhac": [{**N1, "ma": 1}]}, {**NH, "nhac": [{**N1, "ma": 9}]}, {**NH, "nhac": [{**N1, "nguoi": 6}]}, {**NH, "nhac": [{**N1, "dieu": 11}]}, {**NH, "nhac": [bot(N1, "dieu")]}, {**NH, "nhac": {}},
                       {**NH, "ngay": "2026-12-31"}, {**DU, "phieu": [True] * 6}, {**DU, "phieu": [True] * 8}, {**DU, "phieu": ["true"] * 7}, {**DU, "den_khoi": 99}, bot(DU, "den_khoi"), bot(DU, "chu"), {**XE, "lenh": "khác"}))]
        def chen_dem(n):
            noi, them, duoc = cac_dem[n]; t = tam / f"dem{n}.jsonl"; chay(t, [LAP, NGAY, *NOP, *them], "1"); d = t.read_bytes(); k0 = json.loads(d.split(b"\n")[-2]); k1 = chuoi.tao(k0["so"] + 1, "2027-01-02 02:05:00", "chu", "chữ đêm", k0["ma"]); noi = {k: k1["so"] if k == "chu" and x == "mới" else x for k, x in noi.items()}; k2 = chuoi.tao(k1["so"] + 1, "2027-01-02 02:05:00", "hang-ngay", noi, k1["ma"])
            t.write_bytes(d + (chuoi.dong(k1) + chuoi.dong(k2)).encode()); ma, ra = chay(t, [], "5"); return (ma == 0 and json.loads(ra[0])[4][-2:] == [noi, "chữ đêm" if "chu" in noi else None]) if duoc else (ma == 1 and f"khối {k2['so']}" in ra[0]), f"{noi} {them} {ra}"
        for d, n in ex.map(chen_dem, range(len(cac_dem))): xet("chèn dòng hằng ngày", d, n)

        # 3. Cắt sổ ở chỗ bất kỳ rồi mở lại: việc phải đúng bằng bảng của một số lệnh đầu, không bao giờ nửa vời.
        t0, ds0, kq0, _ = bo[0]; b0 = t0.read_bytes(); mm = Mau(); cac = [mm.ke()]
        for c in ds0: mm.lam_lenh(c); cac.append(mm.ke())
        # Che là viết lại cả sổ, nên chữ đã che thì cắt ở đâu cũng phải mất, kể cả trước dòng "che".
        mat = {v["kem"][i] for v in mm.v for i in range(0, len(v["kem"]), 2) if v["kem"][i + 1] is None}; mat_xin = {2 * i + 1 for i, x in enumerate(mm.xin) if x[2] is None}; mat_dem = {x[0]["chu"] for x in mm.de if "chu" in x[0] and x[1] is None}; mat_phep = {x[0] for x in mm.lp if x[1] is None}
        bo_che = lambda ke: [[v[:9] + v[10::2] for v in ke[0]], *ke[1:]]; hop = [bo_che([[v[:9] + [y for i in range(9, len(v), 2) for y in (v[i], None if v[i] in mat else v[i + 1])] for v in k[0]], k[1], [None if i in mat_xin else y for i, y in enumerate(k[2])], k[3], [None if i % 2 and k[4][i - 1].get("chu") in mat_dem else y for i, y in enumerate(k[4])], k[5], [None if i > 2 and i % 2 and k[6][i - 1] in mat_phep else y for i, y in enumerate(k[6])], k[7]]) for k in cac]
        def cat(n):
            t = tam / f"c{n}.jsonl"; c = r.randrange(len(b0)) if n else len(b0) - 1; t.write_bytes(b0[:c]); ma, ra = chay(t, [["giao", "việc sau mất điện"]], "9000"); k = json.loads(ra[-1]) if ma == 0 else None
            return k is not None and bo_che([k[0][:-1], *k[1:5], "".join(k[5].splitlines(True)[:-1]), k[6], k[7][:-1]]) in hop and ra[-2] == "1", f"cắt ở {c}: {ra[-1][:200]}"
        for d, n in ex.map(cat, range(60)): xet("mất điện", d, n)

    # 3b. Mất điện giữa khối chữ và khối việc: chữ mồ côi vẫn che được, và che xong không còn trong sổ.
    for n in range(4):
        t = tam / f"mc{n}.jsonl"; chay(t, [["giao", "việc nhỏ số một"], ["giao", "chuyện riêng tư"]], "1"); ds = t.read_bytes().split(b"\n"); t.write_bytes(b"\n".join(ds[:4]) + b"\n" + (b'{"cut' if n % 2 else b""))
        ma, ra = chay(t, [["che", 3, "lỡ ghi"]], "50"); ma2, ra2 = chay(t, [["giao", "việc sau đó"]], "90"); xet("chữ mồ côi", ma == ma2 == 0 and ra[0] == "1" and len(json.loads(ra2[-1])[0]) == 2 and "chuyện riêng".encode() not in t.read_bytes() and thu_so.python_noi(t, DAU)["nguyen"], f"{ra} {ra2}")

    # 3c. Những đường lách người soát chéo tìm ra ở bản 12, và các ca gần đó. Kết quả chép tay, không lấy từ Mau.
    L1 = ["luot", "2027-01-01", "opus"]; P4 = [True] * 4; xin = lambda ten, lam=True: ["xin", nv(ten, lam), P4, "thiếu người"]
    ca = [("hạ trần rồi nâng", [["tran", "opus", 3], L1, L1, L1, L1, ["tran", "opus", 0], L1, ["tran", "opus", 3], L1, ["tran", "opus", 4], L1, L1], "1" "1110" "10" "10" "110"),
          ("đồng hồ nhảy xa", [["tran", "opus", 2], L1, ["luot", "9999-12-31", "opus"], L1, L1, ["luot", "2027-01-02", "opus"]], "1" "10101"), ("giám đốc đặt nhầm ngày", [["tran", "opus", 1], ["ngay", "9999-12-31"], ["luot", "9999-12-31", "opus"], L1, NGAY, L1, ["luot", "2027-01-02", "opus"]], "1110111"),
          ("quay lại ngày cũ", [["tran", "opus", 1], L1, ["ngay", "2026-12-31"], L1, ["luot", "2026-12-31", "opus"], ["luot", "2026-12-31", "opus"], NGAY, L1, ["ngay", "2027-01-02"], ["luot", "2027-01-02", "opus"], NGAY, L1, ["luot", "2027-01-02", "opus"]], "1110101011100"),
          ("chưa có ngày", [["tran", "opus", 1], L1, ["luot", "9999-12-31", "opus"], NGAY, L1], "10011"),
          ("nghỉ lâu rồi mở lại", [["tran", "opus", 1], L1, ["luot", "2027-01-09", "opus"], ["ngay", "2027-01-09"], ["luot", "2027-01-09", "opus"]], "11011"), ("đúng 7 ngày", [["tran", "opus", 1], L1, ["luot", "2027-01-08", "opus"]], "111"),
          ("ngày không có thật", [["tran", "opus", 9], *(["luot", x, "opus"] for x in ("2027-99-99", "2027-02-29", "2028-02-30", "2100-02-29", "2027-00-10", "2027-01-00", "2027-04-31", "0000-01-01")), ["ngay", "2028-02-29"]], "1" + "0" * 8 + "1"),
          ("tên giả", [xin(x, y) for y in (True, False) for x in (unicodedata.normalize("NFD", "Diệu Âm"), "Minh  An", "Minh\u00a0An", "Kosalla\u200b", "Kos\u0430lla", "\u212aosalla", "Kosa11a", "KosaIIa", "Trí Ouang\r", "Dieu Am", "minh ân", "Chánh  Trực", "Chanh Truc", " Từ Hoà", "Từ Hoà ", "An Lac", "", "六和", "MinhAn", "Minh A n", "ChánhTrực", "TríQuang", "rninh An", "Rninh Ân")], "0" * 48),
          ("chữ ẩn trong phòng, nhóm, việc", [["xin", nv("Từ Hoà", **{k: "a" + x + "b"}), P4, "thiếu người"] for k in ("phong", "nhom", "viec") for x in "\u3164\u2800\u115f\u034f\ufe0f\u0301\u200b\u202e\r\n\u00a0"], "0" * 33),
          ("tên thật", [xin("Từ Hòa"), ["duyet", 0, True], xin("Từ Hoà"), xin("kosalla2"), ["duyet", 1, True], xin("Nguyễn Thị Ưng Ỷ Đẵ")], "110111"),
          ("mỗi lúc một đơn", [xin("Từ Hoà"), xin("Bảo Tín"), ["duyet", 1, True], ["duyet", 0, False], ["duyet", 0, True], xin("Bảo Tín"), ["duyet", 1, True]], "1001011"),
          ("đổi người nhận", [["giao", "việc nhỏ số một"], ["doi", 0, 5, "nhầm"], ["chia", 0, 5, "Tên"], ["doi", 0, 5, "nhầm"], ["doi", 0, 0, "nhầm"], ["doi", 0, 4, "nhầm"], ["doi", 0, 6, " "], ["lam", 0, "ban", {"lenh": "bo-phieu", "phien": 1, "phieu": P4}, None], ["doi", 0, 6, "nhầm"], ["lam", 0, "tho", {"lenh": "nop", "phien": 1, "ngoai": False}, "bài"], ["lam", 0, "ban", {"lenh": "bo-phieu", "phien": 2, "phieu": P4}, None]], "10100001101")]
    nop = lambda ph, ngoai=True: [["lam", 0, "ban", {"lenh": "bo-phieu", "phien": ph, "phieu": P4}, None], ["lam", 0, "tho", {"lenh": "nop", "phien": ph, "ngoai": ngoai}, "phiếu"]]
    ca.append(("Claude báo", [["giao", "việc nhỏ số một"], ["bao", 0, 0, "x"], ["chia", 0, 5, "Tên"], ["bao", 0, 1, "x"], *nop(1), ["bao", 0, 0, "x"], ["bao", 0, 1, " "], ["bao", 0, 1, "xong"], ["bao", 0, 1, "xong"], ["lam", 0, "giam-doc", {"lenh": "sua", "so_chu": 7}, "sửa lại"], ["bao", 0, 2, "x"], *nop(2), ["bao", 0, 1, "x"], ["bao", 0, 2, "xong"], ["lam", 0, "giam-doc", {"lenh": "nhan"}, None], ["bao", 0, 2, "x"]], "101011" "0010" "1011" "0110"))
    ca.append(("Claude báo việc làm trong nhà", [["giao", "việc nhỏ số một"], ["chia", 0, 5, "Tên"], *nop(1, False), ["bao", 0, 1, "x"]], "11110"))
    XE = {"ai": "tho", "lenh": "xet-nguoi"}; DU = {"ai": "tho", "lenh": "duyet-ngay", "den_khoi": 2}; d_ = lambda x, ngay, chu=None, **k: ["dem", {**x, "ngay": ngay, **k}, chu]; M7 = [True] * 7
    ca.append(("việc hằng ngày", [d_(XE, "2027-01-01"), d_(XE, "2026-12-31"), d_(XE, "2026-12-31"), d_(DU, "2026-12-31", "ai cũng thuận", phieu=M7), d_(DU, "2026-12-31", "ai cũng thuận", phieu=M7), ["ngay", "2027-01-02"], d_(DU, "2027-01-01", "một người không", phieu=[*M7[1:], False]), d_(XE, "2027-01-01", "chữ"), d_(XE, "2027-01-01"), ["ngay", "2027-01-20"], d_(XE, "2027-01-11"), d_(XE, "2027-01-12")], "010101" "101101"))
    ca.append(("che lời ban đêm", [d_(DU, "2026-12-31", "lời lỡ viết", phieu=M7), ["che", 3, "lỡ ghi"], ["che", 4, "lỡ ghi"]], "110"))
    NH = {"ai": "tho", "lenh": "nhac"}; sau = lambda n: [{"ma": i, "nguoi": 5, "dieu": i} for i in range(n)]; ca.append(("nhắc nhiều quá", [*(["giao", f"việc nhỏ số {i}"] for i in range(6)), *(["chia", i, 5, "Tên"] for i in range(6)), *(x for i in range(6) for x in [[y[0], i, *y[2:]] for y in nop(1, False)]), ["ngay", "2027-01-02"], d_(NH, "2027-01-01", "lời", nhac=sau(6)), d_(NH, "2027-01-01", "lời", nhac=sau(5))], "01"))
    # Phép chung. Kết quả chép tay từ MO-TA.md.
    G0, C0 = ["giao", "việc nhỏ số một"], ["chia", 0, 5, "Tên"]; tp = lambda ph, p=P4, ai="ban", ma=0: ["lam", ma, ai, {"lenh": "theo-phep", "phien": ph, "phieu": p}, None]; xr = lambda ph, chu="có gửi tin", ai="may", ma=0: ["lam", ma, ai, {"lenh": "xin-rieng", "phien": ph}, chu]; bp = lambda ph, ma=0: ["lam", ma, "ban", {"lenh": "bo-phieu", "phien": ph, "phieu": P4}, None]; np_ = lambda ph, ngoai=False, ma=0: ["lam", ma, "tho", {"lenh": "nop", "phien": ph, "ngoai": ngoai}, "bài"]; CO = [["hoi-phep"], ["phep", P4, "thuận cả"]]
    ca += [("chưa có phép", [G0, C0, tp(1), ["phep", P4, "chưa ai hỏi"], ["rut-phep", None, None], ["hoi-phep"], ["hoi-phep"], tp(1), ["phep", [True, True, True, False], "một người không"], tp(1), ["phep", P4, "bỏ lại"], bp(1)], "110001001001"),
           ("việc thường làm ngay", [*CO, G0, C0, tp(1, ai="tho"), tp(1, ai="giam-doc"), tp(0), tp(1, [True, True, True, False]), tp(1), tp(1), np_(1, True), np_(1), ["lam", 0, "giam-doc", {"lenh": "nhan"}, None]], "1111" "0000" "10" "011"),
           ("phải xin riêng", [*CO, G0, C0, tp(1), xr(1, None), xr(1, ai="tho"), xr(0), xr(1), np_(1), tp(2), bp(2), xr(2), np_(2, True), ["lam", 0, "giam-doc", {"lenh": "sua", "so_chu": 5}, "sửa lại"], tp(3), bp(3)], "11111" "0001" "001" "01" "101"),
           ("trả lại thì xét lại", [*CO, G0, C0, tp(1), np_(1), ["lam", 0, "giam-doc", {"lenh": "sua", "so_chu": 5}, "sửa lại"], np_(2), tp(2), np_(2)], "1111111" "011"),
           ("rút phép", [*CO, G0, C0, tp(1), ["rut-phep", 4, "không phải người của ban"], ["rut-phep", 5, "cũng không phải"], ["rut-phep", 2, " "], ["rut-phep", None, "thừa chữ"], ["rut-phep", 2, "thấy việc lạ"], np_(1), tp(2), bp(2), np_(2), ["rut-phep", None, None]], "11111" "0000" "1" "00" "11" "0"),
           ("bỏ phiếu lại mà thiếu", [*CO, G0, C0, tp(1), ["hoi-phep"], np_(1), ["lam", 0, "giam-doc", {"lenh": "sua", "so_chu": 5}, "sửa lại"], tp(2), ["phep", [False, True, True, True], "một người đổi ý"], np_(2), bp(3)], "11111" "1111" "1" "01"),
           ("che lời về phép", [*CO, ["che", 4, "lỡ ghi"], ["che", 5, "không phải chữ"]], "1110"), ("phép khi chưa lập", [["hoi-phep"]], "1")]
    for n, (ten, ds, can) in enumerate(ca):
        t = tam / f"ca{n}.jsonl"; ds = [LAP, *([] if ten == "chưa có ngày" else [NGAY]), *ds]; can = "1" * (len(ds) - len(can)) + can; ma, ra = chay(t, ds, "1"); ma2, ra2 = chay(t, [], "90"); mm = Mau(); theo = "".join("01"[mm.lam_lenh(c)] for c in ds); xet("đường lách", ma == ma2 == 0 and "".join(ra[:-1]) == can == theo and ra[-1] == ra2[-1], f"{ten}: {''.join(ra[:-1])} cần {can}, bảng {theo}")

    # 3d. Sao lưu: soi được sổ lành, thấy mọi chỗ bị sửa hay bị cắt, và bản sao giống từng chữ. Chỗ chép hỏng thì nói hỏng.
    t = tam / "sl.jsonl"; chay(t, [LAP, NGAY, ["giao", "việc nhỏ số một"], ["giao", "chuyện riêng tư"], ["che", 5, "lỡ ghi"]], "1"); b = t.read_bytes(); cho = [r.randrange(len(b)) for _ in range(60)] + [len(b) + 5]; ma, ra = chay(t, [["soi", None], *(["soi", n] for n in cho), ["sao", str(tam / "ban-sao.jsonl")], ["sao", str(tam / "khong-co" / "x.jsonl")], ["giao", "việc sau khi sao"], ["soi", None]], "50")
    xet("sao lưu", ma == 0 and ra[:-1] == ["1"] + ["0"] * 61 + ["1", "0", "1", "1"] and (tam / "ban-sao.jsonl").read_bytes() == b and not (tam / "ban-sao.tam").exists() and t.read_bytes().startswith(b), (ma, [n for n, x in zip(cho, ra[1:]) if x == "1"], ra[-5:-1]))

    # Sổ có nối tiếp một bản sao không. Bản sao ngắn hơn, hay có khối nay đã che, thì nối tiếp. Bản sao tự nó hỏng thì không tính.
    k = tam / "khac"; k.mkdir(); D = b.split(b"\n")[:-1]; t2 = tam / "sl2.jsonl"; chay(t2, [LAP, NGAY, ["giao", "một việc khác hẳn"]], "7"); t3 = tam / "sl3.jsonl"; chay(t3, [LAP, NGAY, ["giao", "việc nhỏ số một"], ["giao", "chuyện riêng tư"]], "1"); cu = t3.read_bytes(); chay(t3, [["che", 5, "lỡ ghi"]], "60")
    mau = [("ngắn hơn", t, b"\n".join(D[:4]) + b"\n", "0"), ("y hệt", t, t.read_bytes(), "0"), ("trống", t, b"", "0"), ("nay đã che", t3, cu, "0"), ("dài hơn", tam / "ngan.jsonl", b, "1"), ("sổ khác", t, t2.read_bytes(), "1"), ("dài hơn mà hỏng", tam / "ngan.jsonl", b.replace(b"vi", b"vo", 1), "0"), ("dài hơn mà có rác", tam / "ngan.jsonl", b + b"rac\n", "0")]
    for ten, so, nd, can in mau: (tam / "ngan.jsonl").write_bytes(b"\n".join(D[:4]) + b"\n"); (k / "x").write_bytes(nd); ma, ra = chay(so, [["khac", str(k / "x")]], "3"); xet("sổ nối tiếp bản sao", ma == 0 and ra[0] == can, (ten, ma, ra[:1]))
    # Chép hỏng thì không để lại tệp tạm chiếm chỗ. Liên kết đặt sẵn ở chỗ tệp tạm thì bị bỏ, tệp nó trỏ tới còn nguyên.
    (tam / "thu-muc.jsonl" / "a").mkdir(parents=True); (tam / "tam-cu.tam").write_text("cũ" * 99, "utf-8"); ma, ra = chay(t, [["sao", str(tam / "thu-muc.jsonl")], ["sao", str(tam / "tam-cu.jsonl")]], "4"); xet("tệp tạm", ma == 0 and ra[:2] == ["0", "1"] and not list(tam.glob("*.tam")) and (tam / "tam-cu.jsonl").read_bytes() == t.read_bytes(), (ma, ra[:2], list(tam.glob("*.tam"))))
    if os.name != "nt": (tam / "dich").write_text("quý"); os.symlink(tam / "dich", tam / "lk.tam"); ma, ra = chay(t, [["sao", str(tam / "lk.jsonl")]], "4"); xet("tệp tạm", ra[0] == "1" and (tam / "dich").read_text() == "quý" and not (tam / "lk.jsonl").is_symlink() and [(tam / x).stat().st_mode & 0o77 for x in ("lk.jsonl", "sl.jsonl", "sl3.jsonl")] == [0, 0, 0], (ma, ra[:1]))

    # 4. Muối thật của máy: chỉ Linux có /dev/urandom. Hai khối không bao giờ trùng muối.
    if Path("/dev/urandom").exists():
        t = tam / "muoi.jsonl"; ma, ra = chay(t, [["giao", "việc nhỏ số một"]] * 20, "may"); mu = [json.loads(x)["muoi"] for x in t.read_text("utf-8").split("\n")[1:-1]]; xet("muối thật", ma == 0 and len(mu) == 40 == len(set(mu)) and all(len(x) == 32 for x in mu), ra[-1][:200])

    # 5. Sổ 100.000 khối dựng lại mất bao lâu. pha_thu.py bỏ qua phần này cho nhanh.
    for _ in range(0 if os.environ.get("BO_SO_LON") else 1): giay, n = so_lon(tam, xet); print(f"Dựng lại {n - 1:,} khối mất {giay:.1f} giây")

    print("Đã thử:", json.dumps(dem, ensure_ascii=False)); print("Việc dừng ở:", json.dumps(toi, ensure_ascii=False)); print("Lệnh được nhận:", json.dumps(nhan, ensure_ascii=False)); print(*loi[:8], sep="\n")
    print(f"{'ĐẠT' if not loi else 'HỎNG'}: {sum(dem.values()) - len(loi)}/{sum(dem.values())}, {time.time() - bat_dau:.0f} giây. Sổ giả ở {tam}"); return bool(loi)

if __name__ == "__main__": sys.exit(main())
