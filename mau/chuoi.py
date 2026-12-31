"""Nhật ký nối khối. Mỗi khối mang mã của khối trước, bắt đầu từ sách trắng, nên sửa hay bỏ một dòng cũ thì mọi khối sau đều lệch.

Điều nó làm được: phát hiện có người sửa. Điều nó không làm được: ai nắm cả máy thì vẫn viết lại được cả chuỗi.
Vì vậy mã khối cuối được ghi vào sổ mỗi đêm, và sổ có bản ở máy khác để đối chiếu.
"""
from __future__ import annotations
import hashlib, json, secrets
from pathlib import Path

def xep(x) -> bytes: return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
def ma(k: dict) -> str: return hashlib.sha256(xep({x: k[x] for x in ("so", "luc", "loai", "noi_ma", "truoc")})).hexdigest()
def ma_noi(noi, muoi: str) -> str: return hashlib.sha256(muoi.encode("ascii") + xep(noi)).hexdigest()
def tao(so: int, luc: str, loai: str, noi, truoc: str, muoi: str | None = None) -> dict:
    # Muối là chuỗi ngẫu nhiên riêng của khối. Che nội dung thì xoá luôn muối, nên không ai đoán ngược được một câu ngắn như mật khẩu.
    muoi = secrets.token_hex(16) if muoi is None else muoi; k = {"so": so, "luc": luc, "loai": loai, "noi": noi, "muoi": muoi, "noi_ma": ma_noi(noi, muoi), "truoc": truoc}; return {**k, "ma": ma(k)}
def dong(k: dict) -> str: return json.dumps(k, ensure_ascii=False, separators=(",", ":")) + "\n"

class Chuoi:
    def __init__(s, tep: Path, dau: dict):
        s.tep, s.dau, s.cuoi = tep, dau, None
        if not tep.exists() or not tep.stat().st_size: tep.write_text(dong(dau), "utf-8", newline="\n")
    def _cuoi(s) -> dict:
        if s.cuoi is None:
            for x in reversed(s.tep.read_text("utf-8").splitlines()):
                # Mất điện giữa lúc ghi có thể để lại một dòng cụt ở cuối.
                try: s.cuoi = json.loads(x); break
                except ValueError: continue
        return s.cuoi or s.dau
    def them(s, luc: str, loai: str, noi) -> dict:
        c = s._cuoi(); k = tao(c["so"] + 1, luc, loai, noi, c["ma"])
        with s.tep.open("rb+") as f:
            f.seek(-1, 2)
            if f.read(1) != b"\n": f.write(b"\n")
            f.write(dong(k).encode("utf-8"))
        s.cuoi = k; return k
    def che(s, so: int, luc: str, ly_do: str) -> dict:
        """Lỡ ghi chuyện riêng của ai thì giám đốc cho che nội dung khối đó. Mã vẫn giữ nên chuỗi không đứt, và lý do che nằm ở khối mới."""
        if so < 1 or not ly_do.strip(): raise ValueError("Không che được khối đầu, và phải có lý do.")
        ds = s.tep.read_text("utf-8").splitlines(); k = json.loads(ds[so]); k["noi"] = None; k["muoi"] = ""; ds[so] = dong(k).rstrip("\n"); tam = s.tep.with_suffix(".tam"); tam.write_text("\n".join(ds) + "\n", "utf-8", newline="\n"); tam.replace(s.tep); s.cuoi = None
        return s.them(luc, "che", {"khoi": so, "ly_do": ly_do})
    def kiem(s) -> dict:
        """Đi lại từ khối đầu. Trả về chỗ đứt đầu tiên nếu có."""
        truoc, so = "0" * 64, 0
        for i, x in enumerate(s.tep.read_text("utf-8").splitlines()):
            try: k = json.loads(x); dung = k["ma"] == ma(k) and (k["noi"] is None and i > 0 or ma_noi(k["noi"], k["muoi"]) == k["noi_ma"]) and k["truoc"] == truoc and k["so"] == so and (i or k == s.dau)
            except (ValueError, KeyError, TypeError): dung = False
            if not dung: return {"nguyen": False, "khoi": so, "dut": i}
            truoc, so = k["ma"], so + 1
        return {"nguyen": so > 0, "khoi": so, "cuoi": truoc}