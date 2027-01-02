"""Hộp cát của một việc: phiên Claude chỉ thấy thư mục riêng của việc đó, và chỉ ra được trang công khai qua https.

Ba lớp, lớp nào cũng phải có:
1. `bwrap`: trong hộp chỉ có chương trình của máy (chỉ đọc) và thư mục của việc. Sổ, mã, khoá, thư mục nhà, việc khác không có ở đó.
2. Hộp không có mạng. Chỉ có một cửa do thợ giữ. Việc không ghi mục đích vào mạng thì cửa chỉ nối tới máy chủ của Claude.
   Có mục đích thì nối tới địa chỉ công khai, cổng 443. Nơi nào cũng ghi vào sổ ngoài hộp trước khi nối, không ghi được thì không nối.
3. Khoá của chính Claude: lệnh không có mạng, công cụ tệp không ra khỏi thư mục, không hỏi được ai thì là không được.

Thiếu lớp nào thì `vuong` nói ra, thợ không mở hộp, và người đó làm bằng chữ như trước. Chỉ chạy trên Linux.
Đây chỉ là cái hộp. Việc nào được vào hộp do lõi Rattle quyết: lõi báo `chung` thì mới được.
"""
from __future__ import annotations
import ipaddress, json, os, re, select, shutil, socket, stat, threading, time
from pathlib import Path

VIEC, NHA, O_CUA, CONG_CU, CONG = "/viec", "/nha", "/cua.sock", "/cong-cu", 3128
LON_NHAT = 1_000_000_000  # một tệp, và mỗi chỗ tạm trong hộp, tính bằng byte
KET_NOI = 64  # số kết nối cùng lúc qua cửa
IM_LANG, NUA_DONG = 600, 60  # kết nối im bấy nhiêu giây thì cắt; một bên đã đóng thì chỉ đợi bên kia ngắn hơn. Không cắt thì bên kia giữ hết chỗ
TAO, TAO_MANG = "Read,Edit,Write,Glob,Grep,Bash", ",WebFetch,WebSearch"
CUA_CLAUDE = (".anthropic.com", ".claude.com", ".claude.ai")  # phiên nào cũng phải tới được, không thì Claude không trả lời
GHI_NHIEU = 500  # một phiên nối tới nhiều nơi hơn thế thì cửa thôi mở nơi mới, vì sổ không ghi nữa
CAI_DAT = {
    "permissions": {"defaultMode": "dontAsk", "blockReadsOutsideWorkingDirectories": True, "allow": [f"Read(/{VIEC}/**)", f"Edit(/{VIEC}/**)", "Glob", "Grep", "Bash", "WebFetch", "WebSearch"],
                    "deny": [f"{x}(/{y}/**)" for x in ("Read", "Edit") for y in ("/proc", "/sys", "/etc", "/run", NHA, CONG_CU)]},
    "sandbox": {"enabled": True, "failIfUnavailable": True, "allowUnsandboxedCommands": False, "autoAllowBashIfSandboxed": True,
                "filesystem": {"allowWrite": [VIEC, "/tmp"], "denyRead": [NHA, O_CUA]}, "network": {"allowedDomains": [], "strictAllowlist": True}},
}
# Những tệp của máy mà chương trình thường cần. Không đưa cả /etc vào.
ETC = ("alternatives", "ca-certificates", "ca-certificates.conf", "ssl", "fonts", "ld.so.cache", "ld.so.conf", "ld.so.conf.d", "localtime", "mime.types", "nsswitch.conf", "libreoffice", "ImageMagick-6")
# Mở đường cho cửa trước, rồi mới gọi Claude. `ulimit -f` tính bằng khối 512 byte.
MO = f'ulimit -f {LON_NHAT // 512}; socat TCP-LISTEN:{CONG},bind=127.0.0.1,fork,reuseaddr UNIX-CONNECT:{O_CUA} & sleep 0.3; exec "$0" "$@"'


def tim(ten: str) -> str: return os.path.realpath(x) if (x := shutil.which(os.path.expanduser(ten))) else ""
def vuong(claude: str, khoa: Path) -> str:
    """Vì sao chưa mở hộp được. Trống là được."""
    if os.name == "nt" or not hasattr(socket, "AF_UNIX"): return "máy này không phải Linux"
    for x in ("bwrap", "socat"):
        if not tim(x): return f"máy chưa cài {x}"
    if not tim(claude): return "máy chưa cài claude"
    with open(tim(claude), "rb") as f:
        if f.read(4) != b"\x7fELF": return "claude trên máy không phải bản cài gốc, cần cài lại bằng claude install"
    try: q, k = khoa.stat(), khoa.read_text("utf-8").strip()
    except (OSError, ValueError): return f"chưa có {khoa.name}"
    if stat.S_IMODE(q.st_mode) & 0o077: return f"{khoa.name} người khác trên máy đọc được"
    return "" if re.fullmatch(r"[\w.-]{40,}", k) else f"{khoa.name} không đúng khuôn"


def lenh(cong_cu: str, tham_so: list[str], thu_muc: Path, cua: Path) -> list[str]:
    """Lệnh mở hộp. Khoá đi qua biến môi trường (xem `bien`), không nằm ở đây, vì ai trên máy cũng xem được tham số của lệnh."""
    etc = [y for x in ETC if os.path.exists(f"/etc/{x}") for y in ("--ro-bind", f"/etc/{x}", f"/etc/{x}")]
    return [tim("bwrap") or "bwrap", "--unshare-all", "--die-with-parent", "--new-session", "--hostname", "hop-cat", "--ro-bind", "/usr", "/usr", *(y for x in ("bin", "sbin", "lib", "lib64") for y in ("--symlink", f"usr/{x}", f"/{x}")), *etc,
            "--proc", "/proc", "--dev", "/dev", "--size", str(LON_NHAT), "--tmpfs", "/tmp", "--size", str(LON_NHAT), "--tmpfs", NHA, "--ro-bind", str(cong_cu), f"{CONG_CU}/{Path(cong_cu).name}", "--bind", str(thu_muc), VIEC, "--ro-bind", str(cua), O_CUA,
            "--chdir", VIEC, "/bin/sh", "-c", MO, f"{CONG_CU}/{Path(cong_cu).name}", *tham_so]
# Cấu hình git chạy được lệnh. Claude có thể tự gọi git trong thư mục của việc, nên tắt những chỗ đó, và không nhận kho git trần giấu trong tệp thường.
# Bộ lọc thì mang tên tuỳ ý nên không tắt từng cái được: trỏ GIT_DIR vào chỗ không có, để git không tự nhận kho nào. Người làm cần git thì tự bỏ biến đó trong Bash, nơi đã có khoá riêng.
GIT = {"GIT_DIR": "/khong-co", "GIT_CONFIG_COUNT": "3", "GIT_CONFIG_KEY_0": "safe.bareRepository", "GIT_CONFIG_VALUE_0": "explicit", "GIT_CONFIG_KEY_1": "core.fsmonitor", "GIT_CONFIG_VALUE_1": "false", "GIT_CONFIG_KEY_2": "core.hooksPath", "GIT_CONFIG_VALUE_2": "/dev/null"}
def bien(khoa: str) -> dict[str, str]:
    """Tất cả biến môi trường trong hộp. Không lấy gì của thợ."""
    cua = f"http://127.0.0.1:{CONG}"
    return {"PATH": "/usr/local/bin:/usr/bin:/bin", "HOME": NHA, "USER": "nhan-vien", "LANG": "C.UTF-8", "TERM": "dumb", "TMPDIR": "/tmp", "TZ": "Asia/Ho_Chi_Minh", "CLAUDE_CONFIG_DIR": NHA + "/.claude", "CLAUDE_CODE_OAUTH_TOKEN": khoa,
            "CLAUDE_CODE_SUBPROCESS_ENV_SCRUB": "1", **GIT, "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1", "DISABLE_AUTOUPDATER": "1", "HTTPS_PROXY": cua, "HTTP_PROXY": cua, "https_proxy": cua, "http_proxy": cua}
def tham_so(mh: str, he: str, mang: bool = False) -> list[str]:
    return ["-p", "--model", mh, "--append-system-prompt", he, "--tools", TAO + TAO_MANG * mang, "--restricted", "--strict-mcp-config", "--disable-slash-commands", "--no-session-persistence", "--permission-mode", "dontAsk", "--permission-prompts", "none", "--settings", json.dumps(CAI_DAT), "--output-format", "stream-json", "--verbose"]


def dia_chi(ten: str) -> str:
    """Địa chỉ công khai của một tên. Có một địa chỉ nội bộ lẫn vào thì không nối. Chỉ dùng IPv4, vì IPv6 giấu được địa chỉ nội bộ bên trong."""
    ds = {x[4][0] for x in socket.getaddrinfo(ten, 443, socket.AF_INET, socket.SOCK_STREAM)}
    if not ds or not all((i := ipaddress.ip_address(x)).is_global and not i.is_multicast and not i.is_reserved for x in ds): raise OSError("không phải nơi công khai")
    return sorted(ds)[0]


def gio_vn() -> str: return time.strftime("%Y-%m-%d %H:%M", time.gmtime(time.time() + 7 * 3600))
def cua_claude(ten: str) -> bool: return ("." + ten).endswith(CUA_CLAUDE)


class Cua:
    """Cửa mạng duy nhất của hộp. Nhận `CONNECT tên:443`, tự tra tên rồi nối tới đúng địa chỉ vừa kiểm, nên trong hộp không đổi được đích."""
    def __init__(s, o: socket.socket, tra=dia_chi, cong: int = 443, mang: bool = False, so: Path | None = None):
        s.o, s.tra, s.cong, s.mang, s.so, s.khoa = o, tra, cong, mang, so, threading.Lock(); s.da_noi: dict[str, None] = {}; s.da_ghi: set[str] = set(); s.tu_choi: dict[str, None] = {}; s.cho = threading.BoundedSemaphore(KET_NOI); s.het = threading.Event(); s.o.settimeout(0.5); threading.Thread(target=s._nhan, daemon=True).start()
    @classmethod
    def mo(c, tep: Path, mang: bool = False, so: Path | None = None) -> "Cua":
        o = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); o.bind(str(tep)); os.chmod(tep, 0o600); o.listen(KET_NOI); return c(o, mang=mang, so=so)
    def dong(s) -> None: s.het.set(); s.o.close()

    def _duoc(s, ten: str) -> None:
        """Ném lỗi nếu không được nối. Ghi vào sổ trước khi nối, nên không có lần nối nào mà sổ không biết."""
        if not s.mang and not cua_claude(ten): raise OSError("việc này không được cấp mạng")
        with s.khoa:
            if ten in s.da_ghi: return
            if len(s.da_ghi) >= GHI_NHIEU: raise OSError("quá nhiều nơi")
            if s.so:
                with s.so.open("a", encoding="utf-8") as f: f.write(f"{gio_vn()} Nối tới: {ten}\n")
            s.da_ghi.add(ten)
    def _nhan(s) -> None:
        while not s.het.is_set():
            try: k, _ = s.o.accept()
            except TimeoutError: continue
            except OSError: return
            if not s.cho.acquire(blocking=False): k.close(); continue
            threading.Thread(target=s._mot, args=(k,), daemon=True).start()
    def _mot(s, k: socket.socket) -> None:
        r = None
        try:
            k.settimeout(15); b = b""; han = time.time() + 15
            while b"\r\n\r\n" not in b:
                if len(b) > 8192 or time.time() > han or not (x := k.recv(4096)): return
                b += x
            dau, _, du = b.partition(b"\r\n\r\n"); m = re.fullmatch(rb"CONNECT ([A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?)\.?:443 HTTP/1\.[01]", dau.split(b"\r\n")[0])
            if not m: k.sendall(b"HTTP/1.1 403 Chi di https\r\ncontent-length: 0\r\n\r\n"); return
            ten = m[1].decode().lower()
            try: s._duoc(ten); r = socket.create_connection((s.tra(ten), s.cong), 15)
            except (OSError, ValueError):
                if len(s.tu_choi) < 500: s.tu_choi[ten] = None
                k.sendall(b"HTTP/1.1 403 Khong noi duoc\r\ncontent-length: 0\r\n\r\n"); return
            s.da_noi[ten] = None
            k.sendall(b"HTTP/1.1 200 OK\r\n\r\n"); k.settimeout(60); r.settimeout(60)
            if du: r.sendall(du)
            dich = {k: r, r: k}; luc = time.time()
            while dich and not s.het.is_set() and time.time() - luc < (IM_LANG if len(dich) == 2 else NUA_DONG):
                for x in select.select(list(dich), [], [], 1)[0]:
                    luc = time.time()
                    if b := x.recv(65536): (r if x is k else k).sendall(b)
                    else:
                        y = dich.pop(x)
                        try: y.shutdown(socket.SHUT_WR)
                        except OSError: pass
        except (OSError, ValueError): pass
        finally: k.close(); r and r.close(); s.cho.release()


def gon(x) -> str: return " ".join(str(x or "").split())
def chu_trong(x) -> str:
    """Kết quả của một công cụ: là chữ, hoặc là nhiều mảnh chữ."""
    return x if isinstance(x, str) else "\n".join(str(y.get("text") or y.get("url") or "") for y in x if isinstance(y, dict)) if isinstance(x, list) else ""
def doc_phien(ra: str) -> tuple[str, list[str], str]:
    """Đọc lời kể từng dòng của phiên: bài cuối cùng, những gì đã làm, và chữ đã đọc được trên mạng. Bài trống là phiên hỏng."""
    bai, lam, doc, hoi = "", [], [], {}
    for d in ra.split("\n"):
        try: x = json.loads(d)
        except (ValueError, RecursionError): continue
        if not isinstance(x, dict): continue
        if x.get("type") == "result": bai = x["result"].strip() if x.get("subtype") == "success" and x.get("is_error") is not True and isinstance(x.get("result"), str) else ""; continue
        m = x.get("message"); ds = m.get("content") if isinstance(m, dict) else None
        for y in ds if isinstance(ds, list) else []:
            if not isinstance(y, dict): continue
            if x.get("type") == "assistant" and y.get("type") == "tool_use":
                t, v = y.get("name"), y.get("input") if isinstance(y.get("input"), dict) else {}
                c = {"Bash": ("Chạy", "command"), "WebFetch": ("Mở trang", "url"), "WebSearch": ("Tìm trên mạng", "query"), "Write": ("Ghi tệp", "file_path"), "Edit": ("Sửa tệp", "file_path")}.get(t)
                hoi[y.get("id")] = (t, len(lam) if c else -1)
                if c: lam.append(f"{c[0]}: {gon(v.get(c[1])).replace(VIEC + '/', '')[:280]}")
            elif x.get("type") == "user" and y.get("type") == "tool_result" and y.get("tool_use_id") in hoi:
                t, i = hoi[y["tool_use_id"]]
                if y.get("is_error") is True:
                    if i >= 0: lam[i] += " (không được)"
                elif t in ("WebFetch", "WebSearch"): doc.append(lam[i] + "\n" + chu_trong(y.get("content")))
    return bai, lam, "\n".join(doc)[:300_000]


CAU_HINH = {".git", ".claude", "claude.md", "claude.local.md", ".mcp.json", ".claude.json"}
def don_cau_hinh(thu_muc: Path) -> None:
    """Thư mục của việc giữ lại giữa các phiên. Tệp mà Claude tự đọc như lời dặn thì đổi tên trước mỗi phiên, kẻo phiên trước bị dụ rồi để lại lời dặn cho phiên sau. Kho git cũng vậy, vì cấu hình của nó chạy được lệnh. Không xoá, vì có thể là bài làm.
    Không đọc được hết thư mục thì ném lỗi, không mở phiên."""
    def ket(e: OSError): raise OSError(f"không dọn được thư mục của việc: {type(e).__name__}") from e
    def mo_quyen(p) -> None:
        # Phiên trước có thể khoá thư mục con để giấu. Thư mục là của mình nên mở lại được; đường tắt thì không đụng tới.
        if stat.S_ISDIR(os.lstat(p).st_mode): os.chmod(p, 0o700)
    mo_quyen(thu_muc)
    for g, ds, ts in os.walk(thu_muc, onerror=ket):
        for d in ds: mo_quyen(Path(g) / d)
        for t in [*ds, *ts]:
            if t.lower() in CAU_HINH:
                i = 1
                while os.path.lexists(moi := Path(g) / f"cu-{i}-{t.lstrip('.')}"): i += 1
                os.rename(Path(g) / t, moi)
                if t in ds: ds.remove(t)


def cac_tep(thu_muc: Path, nhieu: int = 50) -> list[str]:
    """Tên những tệp thật trong thư mục, không đi theo đường tắt, vì trong hộp vẽ được đường tắt trỏ ra ngoài."""
    ra = []
    for g, ds, ts in os.walk(thu_muc):
        ds[:] = sorted(d for d in ds if not d.startswith(".") and d not in ("node_modules", "__pycache__"))
        for t in sorted(ts):
            p = Path(g) / t
            if not t.startswith(".") and stat.S_ISREG(os.lstat(p).st_mode): ra.append(p.relative_to(thu_muc).as_posix())
            if len(ra) >= nhieu: return ra
    return ra
def doc_tep(thu_muc: Path, ten: str, dai: int) -> str:
    """Phần đầu của một tệp chữ. Không phải chữ thì trống."""
    try:
        with os.fdopen(os.open(thu_muc / ten, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)), "rb") as f: b = f.read(dai * 4)
    except OSError: return ""
    return "" if b"\x00" in b else b.decode("utf-8", "ignore")[:dai]
