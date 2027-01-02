"""Thử phần ghi sổ xuống đĩa: ghi thêm, che, mất điện ở mọi chỗ, hai chương trình tranh nhau. Chỉ dùng sổ giả.

    python -X utf8 thu_dia.py TEP_CHAY_GHI_SO
    python -X utf8 thu_dia.py --rust RUSTC     # dịch tạm bằng Rust thường, KHÔNG phải chứng minh

Cùng lệnh, cùng muối thì tệp của bản Rattle phải giống tệp của bản Python từng byte.
"""
from __future__ import annotations
import concurrent.futures as cf, json, os, random, subprocess, sys, tempfile, time
from pathlib import Path

import thu_so  # noqa: E402
from thu_so import GOC, chuoi, gia_tri

DAU_TEP = GOC.parent / "mau" / "khoi-dau.json"; DAU = json.loads(DAU_TEP.read_text("utf-8")); LUC, MUOI = "2027-01-01 09:00:00", "ab" * 16
CHAY: list[str] = []

def rattle(tep: Path, lenh: list) -> subprocess.CompletedProcess:
    l = tep.with_suffix(".lenh"); l.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lenh), "utf-8", newline="\n")
    return subprocess.run([*CHAY, str(tep), str(DAU_TEP), LUC, MUOI, str(l)], capture_output=True, text=True, encoding="utf-8", timeout=60)

def python(tep: Path, lenh: list) -> None:
    c = chuoi.Chuoi(tep, DAU, LUC)
    for x in lenh:
        if x[0] == "them": muoi_moi(x[4]); c.them(x[1], x[2], x[3])
        else: muoi_moi(x[4]); c.che(x[1], x[2], x[3])

class _Muoi:
    """Cho bản Python dùng đúng muối mình đưa, để so được từng byte."""
    gia = MUOI
    def token_hex(s, n): return s.gia
chuoi.secrets = _Muoi()
def muoi_moi(x: str) -> None: chuoi.secrets.gia = x

def bo_lenh(r: random.Random, n: int) -> list:
    ds = []; che_duoc = []
    for i in range(1, n + 1):
        m = "%032x" % r.getrandbits(128)
        if che_duoc and r.random() < .15: ds.append(["che", r.choice(che_duoc), f"2027-01-01 {i:02}:00:00", "lỡ ghi \"chuyện riêng\"", m])
        else: che_duoc.append(i); ds.append(["them", f"2027-01-01 {i:02}:00:00", r.choice(["giao", "xong"]), [gia_tri(r)], m])
    return ds

def main() -> int:
    bat_dau = time.time(); tam = Path(tempfile.mkdtemp(prefix="thu-so-dia-")); r = random.Random(int(os.environ.get("HAT", "7"))); loi: list[str] = []; dem = {}
    CHAY[:] = [str(thu_so.dich_rust(sys.argv[2], tam, "ghi_so") if sys.argv[1] == "--rust" else Path(sys.argv[1]).resolve())]
    def xet(ten: str, dung: bool, noi: str = "") -> None:
        dem[ten] = dem.get(ten, 0) + 1
        if not dung: loi.append(f"{ten}: {noi}")

    # 1. Ghi và che: hai tệp giống nhau từng byte. Bản Python chạy trước, tuần tự, vì muối là biến chung.
    viec = []
    for n in range(60):
        a, b, l = tam / f"p{n}.jsonl", tam / f"r{n}.jsonl", bo_lenh(r, r.randrange(1, 14)); python(a, l); viec.append((a, b, l))
    def ghi(v): a, b, l = v; q = rattle(b, l); return q.returncode == 0 and a.read_bytes() == b.read_bytes(), f"{b} {q.stdout[-200:]}{q.stderr[-200:]}"
    with cf.ThreadPoolExecutor(8) as ex:
        for d, t in ex.map(ghi, viec): xet("ghi giống từng byte", d, t)

        # 2. Mất điện: cắt tệp ở một chỗ bất kỳ, có khi kèm rác, rồi mở lại. Phải ra đúng như bản Python, và ghi tiếp được.
        goc = viec[0][0].read_bytes(); them = [["them", "2027-01-02 00:00:00", "giao", {"sau": "mất điện"}, "cd" * 16]]; viec2 = []
        cho = [0, 1, len(goc), len(goc) - 1, *(r.randrange(len(goc)) for _ in range(140))]
        for n, c in enumerate(cho):
            b = goc[:c] + (b"\0" * r.randrange(1, 40) if n % 7 == 6 else b""); a, t = tam / f"cp{n}.jsonl", tam / f"cr{n}.jsonl"; a.write_bytes(b); t.write_bytes(b); muoi_moi(MUOI)
            python(a, them); viec2.append((a, t, them, b))
        def cat(v):
            a, t, l, b = v; q = rattle(t, l); ca, ct = a.with_suffix(".duoi-cut"), t.with_suffix(".duoi-cut")
            cung = a.read_bytes() == t.read_bytes() and (ca.read_bytes() if ca.exists() else b"") == (ct.read_bytes() if ct.exists() else b"")
            return q.returncode == 0 and cung, f"{t} {q.stdout[-200:]}{q.stderr[-200:]}"
        for d, t in ex.map(cat, viec2): xet("mất điện", d, t)

        # 3. Sổ hỏng ở giữa: từ chối, và không đổi một byte nào trên đĩa.
        viec3 = []
        for n in range(60):
            b = bytearray(r.choice(viec[1:])[0].read_bytes()); ds = b.split(b"\n")[:-1]; i = r.randrange(len(ds)); k = json.loads(ds[i]); k["luc"] = "1999"; ds[i] = chuoi.dong(k).encode().rstrip(b"\n")
            t = tam / f"h{n}.jsonl"; t.write_bytes(b"\n".join(ds) + b"\n" + (b'{"cut' if n % 2 else b"")); viec3.append(t)
        def hong(t): b = t.read_bytes(); q = rattle(t, them); return q.returncode == 1 and "đứt" in q.stdout and t.read_bytes() == b and not t.with_suffix(".duoi-cut").exists(), f"{t} {q.stdout}"
        for d, t in ex.map(hong, viec3): xet("hỏng giữa thì từ chối", d, t)

    # 4. Yêu cầu sai: không ghi gì.
    t = tam / "sai.jsonl"; rattle(t, them); b = t.read_bytes()
    for x in (["them", LUC, "che", {"khoi": 1}, MUOI], ["them", LUC, "mat-dien", {}, MUOI], ["che", 0, LUC, "x", MUOI], ["che", 2, LUC, "x", MUOI], ["che", 1, LUC, "  ", MUOI], ["them", LUC, "a", None, ""], ["them", LUC, "a", 1, "muối"]):
        q = rattle(t, [x]); xet("yêu cầu sai", "không hợp lệ" in q.stdout and t.read_bytes() == b, f"{x} {q.stdout}")

    # 4b. Mất điện sau khi ghi lý do che mà chưa kịp che: lần mở sau phải che nốt, chỉ đúng khối đó.
    for n in range(12):
        t = tam / f"chedo{n}.jsonl"; cac = [["them", LUC, "giao", f"chuyện riêng {i}\u2028", MUOI] for i in range(5)]; rattle(t, cac); cu = t.read_bytes().split(b"\n"); dich = 1 + n % 5
        rattle(t, [["che", dich, LUC, "lỡ ghi", MUOI]]); xong = t.read_bytes(); ds = xong.split(b"\n"); ds[dich] = cu[dich]; do = b"\n".join(ds); t.write_bytes(do[:-1] if n % 3 == 1 else do + b'{"cut' if n % 3 == 2 else do)
        q = rattle(t, []); nay = t.read_bytes(); xet("che dở dang", q.returncode == 0 and nay.startswith(xong) and (n % 3 == 2 or nay == xong) and thu_so.python_noi(t, DAU)["nguyen"], q.stdout)

    # 4c. Che nhiều thì mở sổ vẫn nhanh: 1.000 khối che không được làm chậm quá ba lần.
    giay = []
    for so_che in (0, 1000):
        k = DAU; ds = [chuoi.dong(k)]; t = tam / f"nhieu{so_che}.jsonl"
        for i in range(1, 20001):
            che = i > 20000 - so_che; k = chuoi.tao(i, "t", "che" if che else "nhat-ky", {"khoi": i - 2000, "ly_do": "x"} if che else "chữ " * 60, k["ma"]); ds.append(chuoi.dong({**k, "noi": None, "muoi": ""} if so_che and 17000 < i <= 18000 else k))
        t.write_bytes("".join(ds).encode()); b = t.read_bytes(); moc = time.time(); q = rattle(t, []); giay.append(time.time() - moc); xet("che nhiều vẫn nhanh", q.returncode == 0 and t.read_bytes() == b and giay[-1] < 3 * giay[0] + .3, f"{giay}")

    # 5. Hai chương trình: người sau bị từ chối, người trước xong thì mở được.
    t = tam / "sai.jsonl"; b = t.read_bytes(); l = tam / "giu.lenh"; l.write_text('["giu"]\n', "utf-8"); p = subprocess.Popen([*CHAY, str(t), str(DAU_TEP), LUC, MUOI, str(l)], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    p.stdout.readline(); q = rattle(t, them); xet("tranh nhau", q.returncode == 1 and "đang mở" in q.stdout and t.read_bytes() == b, q.stdout)
    p.communicate(b"\n", timeout=30); q = rattle(t, them); xet("tranh nhau", q.returncode == 0 and t.read_bytes() != b, q.stdout)

    # 6. Bị giết ngang khi đang ghi liên tục: mở lại phải nguyên vẹn, và không mất khối nào đã ghi xong.
    for n in range(6):
        t = tam / f"giet{n}.jsonl"; l = t.with_suffix(".lenh2"); l.write_text("".join(json.dumps(["them", LUC, "giao", {"i": i, "chu": "a" * 3000}, MUOI]) + "\n" for i in range(4000)), "utf-8")
        p = subprocess.Popen([*CHAY, str(t), str(DAU_TEP), LUC, MUOI, str(l)], stdout=subprocess.DEVNULL); time.sleep(.15 + n * .1); p.kill(); p.wait()
        truoc = t.read_bytes().count(b"\n") if t.exists() else 0; q = rattle(t, them); k = thu_so.python_noi(t, DAU)
        xet("giết ngang", q.returncode == 0 and k["nguyen"] and k["khoi"] > truoc, f"{truoc} {k} {q.stdout}")

    print("Đã thử:", json.dumps(dem, ensure_ascii=False)); print(*loi[:8], sep="\n")
    print(f"{'ĐẠT' if not loi else 'HỎNG'}: {sum(dem.values()) - len(loi)}/{sum(dem.values())}, {time.time() - bat_dau:.0f} giây. Sổ giả ở {tam}")
    return bool(loi)

if __name__ == "__main__": sys.exit(main())
