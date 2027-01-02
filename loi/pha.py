"""Cố tình phá lõi để xem chứng minh có bắt được không.

    python3 -I pha.py THU_MUC_LOI [--goi luat|chuoi|bam|bang|nguyen_tac] [--nen THU_MUC_BAZEL] [--chi A,B,G]

Mỗi bản phá là một bản sao của lõi có src/lib.rt của gói đang thử bị sửa sai một chỗ, rồi chạy
`bazel run //GOI:GOI.dev`. Bản gốc phải qua. Mỗi bản phá phải bị từ chối vì còn mục tiêu chưa
chứng minh được ở ĐÚNG hàm bị phá; lỗi cú pháp hay lỗi nhập tên không được tính là bắt được.

Mã thoát 0 là đạt hết. Thư mục lõi gốc không bị sửa. `path` trong MODULE.bazel phải là đường dẫn
tuyệt đối, vì bản sao nằm ở chỗ khác. Đổi mã của luật mà một mẫu sửa không còn khớp thì công cụ dừng
và nói mẫu nào, để người sửa luật viết lại mẫu đó chứ không bỏ qua.
"""
import argparse
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time

GIA = "Phieu { minh_an: true, kosalla: true, dieu_am: true, tri_quang: true }"
THIEU = "Phieu { minh_an: true, kosalla: true, dieu_am: true, tri_quang: false }"
GIU = "da_chia: self.da_chia, phien: self.phien, phieu: self.phieu, hong: 0, chung: self.chung, rieng: self.rieng"
NOP = "Some(Viec { trang: Trang::ChoGiamDoc, " + GIU + " })"
CHUA_THUAN = "Trang::ChuaThuan, da_chia: self.da_chia, phien: self.phien, phieu, hong: 0"
SO_PHIEN = "if phien != self.phien {"  # Năm chỗ, theo thứ tự: Nop, BoPhieu, TheoPhep, Hong, XinRieng.
RIENG = "if self.rieng {"  # Hai chỗ: TheoPhep, XinRieng.
THEO = "phieu, hong: 0, chung: true, rieng: self.rieng })\n                    } else {\n                        None"
MOI = "                Trang::Moi => {\n"
CHIA = "            Lenh::Chia => match self.trang {"
THEM = "if self.so < 40 { Some(Doi { so: self.so + 1 }) } else { None }"

# (tên, sai ở đâu, hàm phải bị báo, [(chuỗi cũ, chuỗi mới, chỗ thứ mấy, tổng số chỗ)])
PHA = [
    ("1", "thợ tự chốt Xong", "impl-Viec-tho", [(CHIA,
        "            Lenh::Nhan => match self.trang {\n                Trang::ChoGiamDoc => Some(Viec { trang: Trang::Xong, "
        + GIU + " }),\n                _ => None,\n            },\n" + CHIA, 0, 1)]),
    ("2", "bỏ phiếu không so phiên", "impl-Viec-ban_quan_tri", [(SO_PHIEN, "if false {", 1, 5)]),
    ("3", "thiếu phiếu vẫn được làm", "impl-Viec-ban_quan_tri",
        [(CHUA_THUAN, CHUA_THUAN.replace("ChuaThuan", "Moi"), 0, 1)]),
    ("4", "sửa đề mà không tăng phiên", "impl-Viec-sang_phien_moi",
        [("phien: self.phien + 1", "phien: self.phien", 0, 1)]),
    ("5", "hỏng quá ba lần", "impl-Viec-may_chu", [("if self.hong < 2", "if self.hong < 3", 0, 1)]),
    ("6", "vượt trần lượt gọi", "impl-Luot-xin",
        [("if self.da_dung < self.tran", "if self.da_dung <= self.tran", 0, 1)]),
    ("A", "thiếu phiếu, lưu phiếu giả", "impl-Viec-ban_quan_tri",
        [(CHUA_THUAN, CHUA_THUAN.replace("ChuaThuan", "Moi").replace("phieu,", "phieu: " + GIA + ","), 0, 1)]),
    ("B", "nộp khi đang chờ phiếu, lưu phiếu giả", "impl-Viec-tho",
        [(MOI, MOI.replace("Trang::Moi", "Trang::ChoPhieu | Trang::Moi"), 0, 1),
         (NOP, NOP.replace("self.phieu,", GIA + ","), 0, 1)]),
    ("C", "hỏng hai lần đã dừng", "impl-Viec-may_chu", [("if self.hong < 2", "if self.hong < 1", 0, 1)]),
    ("D", "đổi phiếu lúc nộp", "impl-Viec-tho", [(NOP, NOP.replace("self.phieu,", THIEU + ","), 0, 1)]),
    ("E", "nhận mà không sang Xong", "impl-Viec-giam_doc", [("trang: Trang::Xong,", "trang: self.trang,", 0, 1)]),
    ("F", "không nhận lệnh nào", "impl-Viec-xet", [(re.compile(r"match ai \{.*?\n        \}", re.S), "None", 0, 1)]),
    ("G", "không dừng được việc đang làm", "impl-Viec-giam_doc",
        [("Trang::Xong | Trang::DaBo | Trang::Dung => None", "Trang::Xong | Trang::DaBo | Trang::Dung | Trang::Moi => None", 0, 1)]),
    ("H", "không sửa được việc đang làm", "impl-Viec-giam_doc",
        [("                self.sang_phien_moi()\n            }\n            Lenh::Nhan",
          "                match self.trang {\n                    Trang::Moi => None,\n                    _ => self.sang_phien_moi(),\n"
          "                }\n            }\n            Lenh::Nhan", 0, 1)]),
    ("I", "báo hỏng không so phiên", "impl-Viec-may_chu", [(SO_PHIEN, "if false {", 3, 5)]),
    ("J", "chưa chia mà dừng rồi sửa thì nhảy tới bỏ phiếu", "impl-Viec-sang_phien_moi",
        [("let trang = if self.da_chia { Trang::ChoPhieu } else { Trang::ChuaChia };",
          "let trang = match self.trang {\n                Trang::Dung => Trang::ChoPhieu,\n"
          "                _ => if self.da_chia { Trang::ChoPhieu } else { Trang::ChuaChia },\n            };", 0, 1)]),
    ("K", "không bao giờ thêm được người", "impl-Doi-them", [(THEM, "None", 0, 1)]),
    ("L", "nộp bài không so phiên", "impl-Viec-tho", [(SO_PHIEN, "if false {", 0, 5)]),
    ("M", "theo phép chung mà không so phiên", "impl-Viec-ban_quan_tri", [(SO_PHIEN, "if false {", 2, 5)]),
    ("N", "việc phải xin riêng vẫn làm theo phép chung", "impl-Viec-ban_quan_tri", [(RIENG, "if false {", 0, 2)]),
    ("O", "phép thiếu phiếu vẫn cho làm", "impl-Viec-ban_quan_tri",
        [(THEO, THEO.replace("None", "Some(Viec { trang: Trang::Moi, da_chia: self.da_chia, phien: self.phien, phieu, hong: 0, chung: true, rieng: self.rieng })"), 0, 1)]),
    ("P", "theo phép chung mà đưa việc ra ngoài", "impl-Viec-tho", [("if self.chung {", "if false {", 0, 1)]),
    ("Q", "giấu dấu làm theo phép chung", "impl-Viec-ban_quan_tri", [("phieu, hong: 0, chung: true", "phieu, hong: 0, chung: false", 0, 1)]),
    ("R", "sửa đề thì hết phải xin riêng", "impl-Viec-sang_phien_moi", [("chung: false, rieng: self.rieng })\n        } else", "chung: false, rieng: false })\n        } else", 0, 1)]),
    ("S", "xin riêng mà không so phiên", "impl-Viec-may_chu", [(SO_PHIEN, "if false {", 4, 5)]),
    ("T", "phép thiếu phiếu vẫn còn hiệu lực", "impl-Phep-bo_phieu", [("con: duoc_lam(phieu)", "con: true", 0, 1)]),
    ("U", "có phép mà nói là không", "impl-Phep-dang_co", [("if self.con { Some(self.phieu) } else { None }", "None", 0, 1)]),
]

# Sổ nhật ký: cửa nhận khối.
NHAN = "Some(Duoi { so: self.so + 1, ma: k.ma.clone(), goc: self.goc.clone() })"
PHA_CHUOI = [
    ("1", "không so số khối", "impl-Duoi-nhan", [(" || k.so != self.so", "", 0, 1)]),
    ("2", "không so mã khối trước", "impl-Duoi-nhan", [("if k.truoc != self.ma {", "if false {", 0, 1)]),
    ("3", "nội dung bị sửa vẫn nhận", "impl-Duoi-nhan", [("if !noi_dung {", "if false {", 0, 1)]),
    ("4", "mã khối sai vẫn nhận", "impl-Duoi-nhan", [("if ma_cua(&dau_de(k)) != k.ma {", "if false {", 0, 1)]),
    ("5", "nhận khối đầu giả", "impl-Duoi-nhan", [("if self.so == 0 && k.ma != self.goc {", "if false {", 0, 1)]),
    ("6", "cho che khối đầu", "impl-Duoi-nhan", [("None => self.so > 0,", "None => true,", 0, 1)]),
    ("7", "không nhận khối nào", "impl-Duoi-nhan", [(NHAN, "None", 0, 1)]),
    ("8", "nhận mà không tăng số", "impl-Duoi-nhan", [(NHAN, NHAN.replace("self.so + 1", "self.so"), 0, 1)]),
    ("9", "nhận mà giữ mã cũ", "impl-Duoi-nhan", [(NHAN, NHAN.replace("k.ma.clone()", "self.ma.clone()"), 0, 1)]),
    ("A", "đánh tráo khối gốc khi nhận", "impl-Duoi-nhan", [(NHAN, NHAN.replace("self.goc.clone()", "k.ma.clone()"), 0, 1)]),
    ("B", "giờ ghi không nằm trong phần được băm", "dau_de", [("    ra.extend_from_slice(&k.luc);\n", "", 0, 1)]),
    ("C", "mã khối trước không nằm trong phần được băm", "dau_de", [("    ra.extend_from_slice(&k.truoc);\n", "", 0, 1)]),
    ("D", "viết sai chữ số", "chu_so", [("48 + (n % 10) as u8", "49 + (n % 9) as u8", 0, 1)]),
]
PHA_BAM = [
    ("1", "sai một hằng số", "nen", [("0x428a2f98", "0x428a2f99", 0, 1)]),
    ("2", "xoay sai một bit", "tam1", [("e.rotate_right(11)", "e.rotate_right(12)", 0, 1)]),
    ("3", "sai hàm đa số", "tam2", [("(a & b) ^ (a & c)", "(a & b) ^ (a & a)", 0, 1)]),
    ("4", "sai từ kế tiếp", "ke", [("(w2 >> 10)", "(w2 >> 9)", 0, 1)]),
    ("5", "đệm không có bit 1", "bam", [("dem.push(128);", "dem.push(0);", 0, 1)]),
    ("6", "ghi sai độ dài", "bam", [("wrapping_mul(8)", "wrapping_mul(7)", 0, 1)]),
    ("7", "sai trạng thái đầu", "bam", [("0x6a09e667", "0x6a09e668", 0, 1)]),
    ("8", "quên cộng trạng thái cũ", "nen", [("h[7].wrapping_add(i)", "i", 0, 1)]),
    ("9", "chữ số mười sáu viết hoa", "chu_so", [("87 + n", "55 + n", 0, 1)]),
    ("A", "đảo hai chữ số", "chu_hex", [("ra.push(chu_so(x / 16));", "ra.push(chu_so(x % 16));", 0, 1)]),
]
PHA_BANG = [
    ("1", "được phép mà không ghi vào bảng", "impl-Bang-lam", [("                self.ds[ma] = moi;\n", "", 0, 1)]),
    ("2", "bị từ chối mà báo là được", "impl-Bang-lam", [("None => false,", "None => true,", 0, 1)]),
    ("3", "được phép mà báo là không", "impl-Bang-lam", [("                true\n", "                false\n", 0, 1)]),
    ("4", "sửa nhầm sang việc đầu tiên", "impl-Bang-lam", [("self.ds[ma] = moi;", "self.ds[0] = moi;", 0, 1)]),
    ("5", "từ chối mọi lệnh", "impl-Bang-lam", [("if ma >= self.ds.len() {", "if true {", 0, 1)]),
    ("6", "giao mà không thêm việc", "impl-Bang-giao", [("        self.ds.push(Viec::giao());\n", "", 0, 1)]),
    ("7", "giao một ra hai", "impl-Bang-giao", [("self.ds.push(Viec::giao());", "self.ds.push(Viec::giao());\n        self.ds.push(Viec::giao());", 0, 1)]),
    ("8", "giấu việc đang có", "impl-Bang-xem", [("Some(self.ds[ma]) } else", "None } else", 0, 1)]),
]
# Lời dặn gửi cho agent: thiếu, đảo chỗ hay lệch một chữ của phần đã khoá đều phải bị từ chối.
DAN_THEM = "        he.push_str(doc_bo_sung());\n"
DAN_NOI = "        he.push_str(doc_noi_vai());\n"
DAN_VAI = "        he.push_str(vai);\n"
DAN_GIOI = "        he.push_str(doc_nguyen_tac());\n"
PHA_NGUYEN_TAC = [
    ("1", "quên gửi hai bản làm rõ", "impl-LoiDan-cho", [(DAN_THEM, "", 0, 1)]),
    ("2", "hai bản làm rõ đứng sau vai", "impl-LoiDan-cho", [(DAN_THEM, "", 0, 1), (DAN_VAI, DAN_VAI + DAN_THEM, 0, 1)]),
    ("3", "vai đứng trước năm giới", "impl-LoiDan-cho", [(DAN_VAI, "", 0, 1), (DAN_GIOI, DAN_VAI + DAN_GIOI, 0, 1)]),
    ("4", "đổi một chữ trong bản làm rõ", "doc_bo_sung", [("Không nói dối. Chưa làm thì nói chưa làm", "Không nói dối. Chưa làm thì nói đã làm", 0, 1)]),
    ("5", "đổi một chữ trong bản trách nhiệm", "doc_bo_sung", [("Mọi thứ đưa ra ngoài đều phải được duyệt trước.", "Mọi thứ đưa ra ngoài đều phải được duyệt sau.", 0, 1)]),
    ("6", "đổi một chữ trong năm giới", "doc_nguyen_tac", [("Không nói dối. Không bịa", "Được nói dối. Không bịa", 0, 1)]),
    ("7", "việc được giao lọt vào lời dặn nền", "impl-LoiDan-cho", [(DAN_VAI, DAN_VAI + "        he.push_str(viec);\n", 0, 1)]),
]
GOI = {"nguyen_tac": PHA_NGUYEN_TAC, "bang": PHA_BANG, "luat": PHA, "chuoi": PHA_CHUOI, "bam": PHA_BAM}


def sua(nguon, ten, cap):
    for cu, moi, thu, tong in cap:
        mau = cu if isinstance(cu, re.Pattern) else re.compile(re.escape(cu))
        cho = list(mau.finditer(nguon))
        if len(cho) != tong:
            sys.exit(f"Bản {ten}: mẫu phải khớp {tong} chỗ, đang khớp {len(cho)}. Viết lại mẫu này:\n{mau.pattern}")
        nguon = nguon[:cho[thu].start()] + moi + nguon[cho[thu].end():]
    return nguon


def chay(loi, nen, goi):
    lenh = ["bazel", f"--output_base={nen}", "run", "--curses=no", "--color=no", f"//{goi}:{goi}.dev"]
    xong = subprocess.run(lenh, cwd=loi, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=5400)
    return xong.returncode, xong.stdout + xong.stderr


def trong_chung_minh(loi, ra):
    """Lỗi nằm trong proofs/ thì tính cho mục tiêu đang được chứng minh ở chỗ đó, ví dụ bam-returns."""
    muc = []
    for tep, dong in re.findall(r"^ *--> (\S+/proofs/\S+\.antt):(\d+):", ra, re.M):
        truoc = (loi / tep).read_text(encoding="utf-8").splitlines()[:int(dong)]
        khai = [m.group(1) for d in truoc if (m := re.match(r"(?:pub )?([a-z_A-Z][\w-]*) (?:\{\S+\} )?:", d))]
        muc += khai[-1:]
    return muc


def main():
    doc = argparse.ArgumentParser()
    doc.add_argument("loi", type=pathlib.Path)
    doc.add_argument("--nen", type=pathlib.Path, default=pathlib.Path.home() / "ob-loi")
    doc.add_argument("--chi", default="")
    doc.add_argument("--goi", choices=sorted(GOI), default="luat")
    chon = doc.parse_args()
    pha, tep = GOI[chon.goi], f"{chon.goi}/src/lib.rt"
    chi = set(filter(None, chon.chi.split(",")))
    goc = chon.loi.resolve()
    nguon = (goc / tep).read_text(encoding="utf-8")
    if la := chi - {p[0] for p in pha}:
        sys.exit(f"Không có bản phá nào tên {sorted(la)}")

    # Dựng đủ các bản trước khi chạy, để mẫu không khớp thì báo ngay.
    ban = [("gốc", "không sửa gì, phải qua", None, nguon)]
    ban += [(t, y, h, sua(nguon, t, c)) for t, y, h, c in pha if not chi or t in chi]

    sai = 0
    with tempfile.TemporaryDirectory(prefix="pha-", dir=pathlib.Path.home()) as tam:
        for ten, y, ham, ma in ban:
            loi = pathlib.Path(tam) / "loi"
            shutil.rmtree(loi, ignore_errors=True)
            shutil.copytree(goc, loi, ignore=shutil.ignore_patterns("bazel-*"))
            (loi / tep).write_text(ma, encoding="utf-8")
            t = time.monotonic()
            ket, ra = chay(loi, chon.nen, chon.goi)
            bao = re.findall(r"error: `([^`]+)` has goals that its tactic doesn't prove", ra)
            bao += trong_chung_minh(loi, ra)
            muc = sorted(set(re.findall(r"^ +goal ([^,\s]+), line", ra, re.M)))
            dat = (ket == 0 and "passes its trial" in ra) if ham is None else (ket != 0 and any(b == ham or b.startswith(ham + "-") for b in bao))
            sai += not dat
            print(f"{'ĐẠT ' if dat else 'HỎNG'} {ten:>3}  mã {ket}  {time.monotonic() - t:3.0f}s  {y}"
                  + (f"  → {', '.join(bao)} [{', '.join(muc)}]" if bao else ""), flush=True)
            if not dat:
                print("\n".join(d for d in ra.splitlines() if d.startswith("error") or " goal " in d)[:3000], flush=True)
                if ham is None:
                    sys.exit("Bản gốc không qua, nên các bản phá không nói lên điều gì.")
    print(f"{'ĐẠT' if not sai else 'KHÔNG ĐẠT'}: {len(ban) - 1} bản phá, {sai} bản không như mong đợi")
    sys.exit(1 if sai else 0)


if __name__ == "__main__":
    main()
