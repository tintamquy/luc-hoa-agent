"""Đối chiếu sổ nhật ký viết bằng Rattle với bản Python đang chạy. Chỉ dùng sổ giả sinh tại chỗ, không đụng sổ thật.

    python -X utf8 thu_so.py TEP_CHAY        # bản Rattle đã dịch
    python -X utf8 thu_so.py --rust RUSTC    # dịch tạm bằng Rust thường, chỉ để tìm lỗi sớm, KHÔNG phải chứng minh

Mỗi sổ giả được hỏi cả hai bản. Hai bản phải trả lời y như nhau, trừ vài chỗ bản Rattle cố ý chặt hơn.
"""
from __future__ import annotations
import concurrent.futures as cf, hashlib, json, os, random, re, subprocess, sys, tempfile, time
from pathlib import Path

GOC = Path(__file__).resolve().parent
sys.path.insert(0, str(GOC.parent / "mau"))
import chuoi  # noqa: E402

CHU = ["Nam mô", "việc nhỏ", "a\"b\\c", "dòng\nmới\t\r\b\f", "\x00\x01\x1f\x7f", "😀 chữ Hán 六和", "ا ل", "\u2028\uffff", "", "é", "𑀧𑀸𑀮𑀺", "</script>"]

def gia_tri(r: random.Random, sau: int = 0):
    k = r.randrange(9 if sau < 4 else 6)
    if k == 0: return None
    if k == 1: return r.random() < .5
    if k == 2: return r.choice([0, -1, 7, 10**18, -10**25, r.randrange(10**6)])
    if k == 3: return r.choice([0.5, -1.25, 1e-07, 1e22, 1.5e300, r.random()])
    if k in (4, 5): return r.choice(CHU) + r.choice(CHU)
    if k == 6: return [gia_tri(r, sau + 1) for _ in range(r.randrange(4))]
    return {r.choice(CHU) + str(r.randrange(20)): gia_tri(r, sau + 1) for _ in range(r.randrange(5))}

def mot_so(r: random.Random, dau: dict, n: int) -> list[bytes]:
    ds, k = [dau], dau
    for i in range(1, n):
        noi = gia_tri(r)
        k = chuoi.tao(i, f"2027-01-01 00:00:{i % 60:02}", r.choice(["giao", "xong", "ý kiến \"x\""]), {"x": noi} if noi is None else noi, k["ma"], "%032x" % r.getrandbits(128))
        ds.append(k)
    for i in range(1, n):
        if r.random() < .1: ds[i] = {**ds[i], "noi": None, "muoi": ""}
    return [chuoi.dong(x).encode("utf-8") for x in ds]

def doi(b: bytes, **kw) -> bytes: return chuoi.dong({**json.loads(b), **kw}).encode("utf-8")

def pha(r: random.Random, ds: list[bytes]) -> tuple[str, list[bytes], bool]:
    """Trả về tên kiểu phá, sổ đã phá, và có phải chỗ bản Rattle cố ý chặt hơn không."""
    ds = list(ds); i = r.randrange(len(ds)); k = json.loads(ds[i]); kieu = r.randrange(18)
    if kieu == 0: return "nguyen", ds, False
    if kieu == 1: ds[i] = doi(ds[i], noi={"sua": 1}); return "sua-noi-dung", ds, False
    if kieu == 2: ds[i] = doi(ds[i], luc="2020"); return "sua-gio", ds, False
    if kieu == 3: ds[i] = doi(ds[i], loai="khac"); return "sua-loai", ds, False
    if kieu == 4: del ds[i]; return "bo-mot-khoi", ds, False
    if kieu == 5: ds.insert(i, ds[i]); return "lap-khoi", ds, False
    if kieu == 6 and len(ds) > 1: j = (i + 1) % len(ds); ds[i], ds[j] = ds[j], ds[i]; return "doi-cho", ds, False
    if kieu == 7: x = bytearray(ds[i]); x[r.randrange(len(x) - 1)] ^= 1 << r.randrange(7); ds[i] = bytes(x); return "lat-mot-bit", ds, True
    if kieu == 8: ds[i] = ds[i][:r.randrange(len(ds[i]))]; return "cut-giua", ds, False
    if kieu == 9: ds[i] = doi(ds[i], so=k["so"] + 1); return "sua-so", ds, False
    if kieu == 10: ds[0] = doi(ds[0], noi=None, muoi=""); return "che-khoi-dau", ds, False
    if kieu == 11: ds[i] = chuoi.dong(chuoi.tao(k["so"], k["luc"], k["loai"], {"gia": 1}, k["truoc"])).encode("utf-8"); return "viet-lai-mot-khoi", ds, False
    if kieu == 12:  # viết lại cả sổ từ khối đầu giả
        g = chuoi.tao(0, "2000", "khoi-dau", {"gia": 1}, "0" * 64); ds = [chuoi.dong(x).encode("utf-8") for x in (g, chuoi.tao(1, "2000", "a", 1, g["ma"]))]; return "khoi-dau-gia", ds, False
    if kieu == 13: ds[i] = doi(ds[i], la="them muc"); return "them-muc-la", ds, True
    if kieu == 14: ds[i] = b"\n"; return "dong-trong", ds, False
    if kieu == 15: ds[i] = json.dumps(k, ensure_ascii=True).encode() + b"\n"; return "viet-kieu-khac-cung-y", ds, False
    if kieu == 16: ds[-1] = ds[-1].rstrip(b"\n"); return "thieu-xuong-dong-cuoi", ds, False
    return "hai-muc-trung", [*ds[:i], ds[i].replace(b"{", b'{"so":0,', 1), *ds[i + 1:]], True

def python_noi(tep: Path, dau: dict) -> dict:
    c = object.__new__(chuoi.Chuoi); c.tep, c.dau = tep, dau
    try: return c.kiem()
    except UnicodeError: return {"nguyen": False, "khoi": -1, "dut": -1}  # bản Python sập ở chữ hỏng, tính là đứt

GOI_RUST = {"bam": [], "chuoi": ["bam"], "soi_so": ["chuoi"], "so_dia": ["bam", "chuoi"], "ghi_so": ["chuoi", "so_dia"],
            "nguyen_tac": [], "luat": ["nguyen_tac"], "thu_luat": ["luat", "nguyen_tac"], "bang": ["luat", "nguyen_tac"], "cong_ty": ["bang", "chuoi", "luat", "nguyen_tac", "so_dia"], "chay_thu": ["chuoi", "cong_ty", "luat", "nguyen_tac", "so_dia"],
            "http": [], "may_chu": ["bam", "chuoi", "cong_ty", "http", "luat", "nguyen_tac", "so_dia"]}

def dich_rust(rustc: str, ra: Path, dich: str = "soi_so") -> Path:
    """Bỏ lời hứa khỏi tệp .rt rồi dịch bằng Rust thường. Chỉ để chạy thử."""
    def bo(s: str) -> str:
        s = re.sub(r"^#!\[(targets|total)[^\n]*$|#\[total\]|#\[derive\(Drop\)\]", "", s, flags=re.M); ra, i = [], 0
        for m in re.finditer(r"^[ ]*(ghost|requires|ensures)\b[^\n{]*\{", s, flags=re.M):
            if m.start() < i: continue
            ra.append(s[i:m.start()]); i, sau = m.end(), 1
            while sau: sau += {"{": 1, "}": -1}.get(s[i], 0); i += 1
            if s[i:i + 1] in (",", ";"): i += 1
        # Rust thường không cho main trả về u8.
        return ("".join(ra) + s[i:]).replace("fn main() -> u8 {", "fn main() { std::process::exit(chinh() as i32) }\n\nfn chinh() -> u8 {")
    chung = [rustc, "--edition", "2024", "-O", "-C", "overflow-checks=on", "-A", "warnings", "--out-dir", str(ra), "-L", str(ra)]; xong = set()
    def dung(ten: str) -> None:
        if ten in xong: return
        for c in GOI_RUST[ten]: dung(c)
        (ra / f"ma-{ten}").mkdir(exist_ok=True)
        for f in (GOC / ten / "src").iterdir(): (ra / f"ma-{ten}" / (f.stem + ".rs")).write_text(bo(f.read_text("utf-8")), "utf-8")
        p = ra / f"ma-{ten}" / "main.rs"; chay = p.exists(); p = p if chay else ra / f"ma-{ten}" / "lib.rs"
        subprocess.run([*chung, "--crate-type", "bin" if chay else "rlib", "--crate-name", ten, *(y for c in GOI_RUST[ten] for y in ("--extern", c)), str(p)], check=True); xong.add(ten)
    dung(dich); return next(x for x in (ra / f"{dich}.exe", ra / dich) if x.is_file())

def main() -> int:
    tam = Path(tempfile.mkdtemp(prefix="thu-so-")); bat_dau = time.time()
    chay = dich_rust(sys.argv[2], tam) if sys.argv[1] == "--rust" else Path(sys.argv[1]).resolve()
    tep_dau = GOC.parent / "mau" / "khoi-dau.json"; dau = json.loads(tep_dau.read_text("utf-8"))
    r = random.Random(int(os.environ.get("HAT", "20270101"))); so_luong = int(os.environ.get("SO_LUONG", "600"))
    viec = []
    for n in range(so_luong):
        ten, ds, chat = pha(r, mot_so(r, dau, r.randrange(1, 12))); t = tam / f"{n}.jsonl"; t.write_bytes(b"".join(ds)); viec.append((ten, t, chat))
    # Mọi độ dài quanh mép khối 64 byte của SHA-256.
    dai = [dau]
    for n in range(260): dai.append(chuoi.tao(n + 1, "x", "y", "a" * n, dai[-1]["ma"], "0" * 32))
    t = tam / "dai.jsonl"; t.write_bytes(b"".join(chuoi.dong(x).encode() for x in dai)); viec.append(("nguyen", t, False))

    def hoi(v):
        ten, t, chat = v; p = python_noi(t, dau); nguyen = ten in ("nguyen", "thieu-xuong-dong-cuoi")
        q = subprocess.run([str(chay), str(t), str(tep_dau), *(["--soan"] if nguyen else [])], capture_output=True, text=True, encoding="utf-8")
        try: x = json.loads(q.stdout)
        except ValueError: return ten, f"{t.name}: không trả lời được, mã {q.returncode}: {q.stdout[:200]} {q.stderr[:200]}", False
        if q.returncode != (0 if x["nguyen"] else 1): return ten, f"{t.name}: mã thoát {q.returncode} lệch", False
        if x == p: return ten, "", False
        if p.get("dut") == -1 and not x["nguyen"]: return ten, "", False
        # Chặt hơn thì chỉ được theo một chiều: Python cho qua mà Rattle chặn, hoặc Rattle chặn sớm hơn.
        if chat and not x["nguyen"] and (p["nguyen"] or x["khoi"] <= p["khoi"]): return ten, "", True
        return ten, f"{t.name} ({ten}): Python {p}, Rattle {x}", False

    loi, dem, chat_hon = [], {}, {}
    with cf.ThreadPoolExecutor(min(8, os.cpu_count() or 4)) as ex:
        for ten, l, ch in ex.map(hoi, viec):
            dem[ten] = dem.get(ten, 0) + 1
            if ch: chat_hon[ten] = chat_hon.get(ten, 0) + 1
            if l: loi.append(l)
    print("Đã thử:", json.dumps(dem, ensure_ascii=False)); print("Rattle chặt hơn Python ở:", json.dumps(chat_hon, ensure_ascii=False))
    print(*loi[:10], sep="\n")
    print(f"{'ĐẠT' if not loi else 'HỎNG'}: {len(viec) - len(loi)}/{len(viec)} sổ khớp, {time.time() - bat_dau:.0f} giây. Sổ giả ở {tam}")
    return bool(loi)

if __name__ == "__main__": sys.exit(main())
