"""Nhật ký nối khối. Mỗi khối mang mã của khối trước, bắt đầu từ sách trắng, nên sửa hay bỏ một dòng cũ thì mọi khối sau đều lệch.

Điều nó làm được: phát hiện có người sửa. Điều nó không làm được: ai nắm cả máy thì vẫn viết lại được cả chuỗi.
Vì vậy mã khối cuối được ghi vào sổ mỗi đêm, và sổ có bản ở máy khác để đối chiếu.
"""
from __future__ import annotations
import contextlib, hashlib, json, os, secrets, time
from pathlib import Path

def xep(x) -> bytes: return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
def ma(k: dict) -> str: return hashlib.sha256(xep({x: k[x] for x in ("so", "luc", "loai", "noi_ma", "truoc")})).hexdigest()
def ma_noi(noi, muoi: str) -> str: return hashlib.sha256(muoi.encode("ascii") + xep(noi)).hexdigest()
def tao(so: int, luc: str, loai: str, noi, truoc: str, muoi: str | None = None) -> dict:
    # Muối là chuỗi ngẫu nhiên riêng của khối. Che nội dung thì xoá luôn muối, nên không ai đoán ngược được một câu ngắn như mật khẩu.
    muoi = secrets.token_hex(16) if muoi is None else muoi; k = {"so": so, "luc": luc, "loai": loai, "noi": noi, "muoi": muoi, "noi_ma": ma_noi(noi, muoi), "truoc": truoc}; return {**k, "ma": ma(k)}
def dong(k: dict) -> str: return json.dumps(k, ensure_ascii=False, separators=(",", ":")) + "\n"

def doc_dong(b: bytes):
    """Đọc một khối từ byte. Dòng cụt giữa chữ tiếng Việt cũng chỉ là dòng hỏng, không làm sập chương trình."""
    try: k = json.loads(b.decode("utf-8")); return k if isinstance(k, dict) else None
    except ValueError: return None

@contextlib.contextmanager
def khoa_tep(p: Path):
    """Hai chương trình cùng ghi một chuỗi thì phải chờ nhau. Hệ điều hành tự nhả khoá khi chương trình tắt."""
    with p.open("a+b") as f:
        if os.name == "nt":
            import msvcrt; f.seek(0)
            for i in range(600):
                try: msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1); break
                except OSError:
                    if i == 599: raise
                    time.sleep(0.05)
            try: yield
            finally: f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl; fcntl.flock(f, fcntl.LOCK_EX)
            try: yield
            finally: fcntl.flock(f, fcntl.LOCK_UN)

def thay_tep(tam, tep) -> None:
    """Trên Windows, chương trình khác có thể đang giữ tệp trong chốc lát nên việc thay tệp bị từ chối. Thử lại tối đa khoảng hai giây rồi mới báo lỗi."""
    for lan in range(40):
        try: tam.replace(tep); return
        except PermissionError:
            if os.name != "nt" or lan == 39: raise
            time.sleep(.05)

def ep_thu_muc(p) -> None:
    """Tên tệp mới cũng phải xuống đĩa. Windows không mở thư mục kiểu này được, và tự lo phần đó."""
    if os.name == "nt": return
    f = os.open(p, os.O_RDONLY)
    try: os.fsync(f)
    finally: os.close(f)

def ghi_chac(p, x: str) -> None:
    with open(p, "w", encoding="utf-8", newline="\n") as f: f.write(x); f.flush(); os.fsync(f.fileno())

class Chuoi:
    def __init__(s, tep: Path, dau: dict, luc: str = ""):
        s.tep, s.dau, s.cuoi, s.co, s.khoa = tep, dau, None, -1, tep.with_suffix(".khoa")
        with khoa_tep(s.khoa):
            if not tep.exists() or not tep.stat().st_size: s._ghi(dong(dau).encode("utf-8"), "wb")
            s.va(luc or dau["luc"])
    def _ghi(s, b: bytes, che_do: str = "ab") -> None:
        with s.tep.open(che_do) as f: f.write(b); f.flush(); os.fsync(f.fileno())
    def va(s, luc: str) -> None:
        """Mất điện giữa lúc ghi thì đuôi tệp bị cụt. Cất phần cụt ra tệp riêng, cắt khỏi chuỗi và ghi một khối nói rõ. Chỉ vá phần đuôi; hỏng ở giữa thì để kiem() báo."""
        b = s.tep.read_bytes(); het = b.rfind(b"\n") + 1; duoi = b[het:]
        if not duoi: return
        if doc_dong(duoi) and not duoi.endswith(b"\0"): s._ghi(b"\n"); return  # khối trọn vẹn, chỉ thiếu dấu xuống dòng
        with s.tep.with_suffix(".duoi-cut").open("ab") as f: f.write(duoi + b"\n"); f.flush(); os.fsync(f.fileno())
        with s.tep.open("rb+") as f: f.truncate(het); f.flush(); os.fsync(f.fileno())
        if not het: s._ghi(dong(s.dau).encode("utf-8"), "wb")
        s.cuoi = None; s._them(luc, "mat-dien", {"byte_cut": len(duoi), "ma_doan_cut": hashlib.sha256(duoi).hexdigest()})
    def _cuoi(s) -> dict:
        # Tệp dài ra mà không phải do mình thì chương trình khác vừa ghi: đọc lại khối cuối.
        if s.cuoi is None or s.co != s.tep.stat().st_size: s.co = s.tep.stat().st_size; s.cuoi = next((k for k in map(doc_dong, reversed(s.tep.read_bytes().split(b"\n"))) if k), None)
        return s.cuoi or s.dau
    def them(s, luc: str, loai: str, noi) -> dict:
        with khoa_tep(s.khoa): return s._them(luc, loai, noi)
    def _them(s, luc: str, loai: str, noi) -> dict:
        c = s._cuoi(); k = tao(c["so"] + 1, luc, loai, noi, c["ma"]); s._ghi(dong(k).encode("utf-8")); s.cuoi = k; s.co = s.tep.stat().st_size; return k
    def che(s, so: int, luc: str, ly_do: str) -> dict:
        """Lỡ ghi chuyện riêng của ai thì giám đốc cho che nội dung khối đó. Mã vẫn giữ nên chuỗi không đứt, và lý do che nằm ở khối mới."""
        if so < 1 or not ly_do.strip(): raise ValueError("Không che được khối đầu, và phải có lý do.")
        with khoa_tep(s.khoa):
            ds = s.tep.read_bytes().decode("utf-8").rstrip("\n").split("\n"); k = json.loads(ds[so]); k["noi"] = None; k["muoi"] = ""; ds[so] = dong(k).rstrip("\n"); tam = s.tep.with_suffix(".tam"); ghi_chac(tam, "\n".join(ds) + "\n"); thay_tep(tam, s.tep); ep_thu_muc(s.tep.parent); s.cuoi = None
            return s._them(luc, "che", {"khoi": so, "ly_do": ly_do})
    def kiem(s) -> dict:
        """Đi lại từ khối đầu. Trả về chỗ đứt đầu tiên nếu có."""
        truoc, so = "0" * 64, 0
        for i, b in enumerate(s.tep.read_bytes().rstrip(b"\n").split(b"\n")):
            k = doc_dong(b)
            try: dung = bool(k) and k["ma"] == ma(k) and (k["noi"] is None and i > 0 or ma_noi(k["noi"], k["muoi"]) == k["noi_ma"]) and k["truoc"] == truoc and k["so"] == so and (i or k == s.dau)
            except (KeyError, TypeError, AttributeError): dung = False
            if not dung: return {"nguyen": False, "khoi": so, "dut": i}
            truoc, so = k["ma"], so + 1
        return {"nguyen": so > 0, "khoi": so, "cuoi": truoc}
