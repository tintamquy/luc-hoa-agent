"""Cố tình viết sai những gói chỉ hứa không sập (cong_ty), xem phép thử có bắt được không.

    python -X utf8 pha_thu.py RUSTC [--chi 1,5]     # --chi http là riêng phần máy chủ

pha.py hỏi bộ chứng minh, tệp này hỏi thu_cong_ty.py và thu_http.py. Bản nào sai mà phép thử vẫn đạt là phép thử còn thiếu.
"""
from __future__ import annotations
import concurrent.futures as cf, os, shutil, subprocess, sys, tempfile
from pathlib import Path

GOC = Path(__file__).resolve().parent
L, N, S = "cong_ty/src/lib.rs", "cong_ty/src/nhan_su.rs", "cong_ty/src/su_kien.rs"; M, T, X, K = "may_chu/src/main.rs", "may_chu/src/tiem.rs", "may_chu/src/xem.rs", "http/src/lib.rs"; Q, D, O = "cong_ty/src/hang_ngay.rs", "may_chu/src/dem.rs", "so_dia/src/lib.rs"
PHA = [
    ("1", "chia việc cho người bỏ phiếu", N, "i < self.ds.len() && self.ds[i].lam_bai", "i < self.ds.len()"),
    ("2", "Ban quản trị tự nhận việc", N, "\n        && !(n.lam_bai && chi_xet(&n.ten))", ""),
    ("3", "xin người mà thiếu phiếu", N, "con_cho && duoc_lam(*phieu) &&", "con_cho &&"),
    ("4", "hai người trùng tên", N, " && !co_ten(&self.ds, &n.ten)", ""),
    ("5", "chỉnh giờ lùi để thêm lượt", L, "if ngay.as_bytes() < self.nhan_su.ngay.as_bytes() {", "if false {"),
    ("6", "đổi trần thì quên lượt đã dùng", N, "doi_tran(da_dung, tran)", "doi_tran(0, tran)"),
    ("7", "sang ngày mới không đếm lại", N, "                if ngay != self.ngay {", "                if false {"),
    ("8", "ai cũng lập được công ty", N, "    if ai != can {", "    if false {"),
    ("9", "nhiều đơn xin cùng chờ", N, "if x.dong_y.is_none() {\n                        return false;", "if false {\n                        return false;"),
    ("10", "từ chối mà vẫn nhận người", N, "                if dong_y {", "                if true {"),
    ("11", "quên ghi người nhận việc vào sổ", S, "if let Some(n) = nguoi {\n                them", "if let (Some(n), true) = (nguoi, false) {\n                them"),
    ("12", "sửa đề mà không cần chữ", L, "(Lenh::Sua(_) | Lenh::XinRieng(_), None) => return Err(TuChoi::Chu),", "(Lenh::Sua(_), None) => Lenh::Sua(1), (Lenh::XinRieng(_), None) => return Err(TuChoi::Chu),"),
    ("12b", "xin phiếu riêng mà không cần nói vì sao", L, "(Lenh::Sua(_) | Lenh::XinRieng(_), None) => return Err(TuChoi::Chu),", "(Lenh::Sua(_), None) => return Err(TuChoi::Chu),"),
    ("13", "che mà bộ nhớ vẫn giữ chữ", L, "self.ho_so[i].kem[j].chu = None;", ""),
    ("14", "quên dấu đã từng xong", L, "h.da_tung_xong = true;", ""),
    ("15", "hạ trần rồi nâng thì được thêm lượt", N, "let da_dung = self.mo_hinh[i].da_dung(&self.ngay);", "let da_dung = self.mo_hinh[i].luot.da_dung();"),
    ("16", "đồng hồ nhảy xa vẫn nhận", N, " && moi <= cu.saturating_add(NGAY_NHAY_XA_NHAT)", ""),
    ("17", "ngày không có thật vẫn nhận", N, "ngay > so_ngay_cua_thang(thang, nam)", "ngay > 31"),
    ("18", "quay lại ngày cũ thì được thêm lượt", N, "m.luot = doi_tran(m.da_dung(&ngay), m.tran);", "m.luot = Luot::dau_ngay(m.tran);"),
    ("19", "tên khác dấu không coi là trùng", N, "(Some(a), Some(b)) => a == b,", "(Some(_), Some(_)) => a == b,"),
    ("20", "tên có chữ lạ vẫn nhận", N, "            _ => return None,\n        };\n        if g", "            _ => c,\n        };\n        if g"),
    ("21", "đổi việc sang người bỏ phiếu", L, "c as u64 != n && self.nhan_su.nhan_viec_duoc(n)", "c as u64 != n"),
    ("22", "người soát tự nhận việc", N, "    giong(SOAT, ten)\n", "    false\n"),
    ("23", "lượt đầu không cần giám đốc xác nhận ngày", N, "            None => false,\n        }\n    }\n\n    /// Đơn xin", "            None => true,\n        }\n    }\n\n    /// Đơn xin"),
    ("24", "tên chỉ khác dấu cách vẫn nhận", N, "if g != ' ' {", "if true {"),
    ("25", "rn nhìn như m vẫn nhận", N, ".replace(\"rn\", \"m\")", ""),
    ("26", "chữ ẩn trong tên phòng vẫn nhận", N, "if an(x) {", "if false {"),
    ("27", "Claude báo nhiều lần một phiên", L, " && h.bao != Some(phien)", ""),
    ("28", "Claude báo việc không chờ nó", L, "matches!(v.trang(), Trang::ChoClaude) && v.phien()", "v.phien()"),
    ("29", "Claude báo nhầm phiên", L, " && v.phien() == phien && h.bao", " && h.bao"),
    ("30", "dòng báo của Claude mang vai khác", S, 'if lay_chu(x, "ai")? != ten_ai(Ai::Tho) || x.lay', 'if x.lay'),
    ("31", "việc hằng ngày làm hai lần", L, " || ngay.as_bytes() <= self.dem_cuoi(d.ten()).as_bytes()", ""),
    ("32", "nhắc nhầm người", L, " && h.nguoi.map(|n| n as u64) == Some(ds[i].nguoi)", ""),
    ("33", "nhắc về bài ngày khác", L, "h.ngay_nop == ngay && ", ""),
    ("34", "duyệt nhật ký mà thiếu phiếu", L, "p.len() == self.nhan_su.ds.len() && ", ""),
    ("35", "xét ngày chưa qua", L, "a >= b || ", ""),
    ("36", "xét ngày quá cũ", L, " || b > a.saturating_add(TRE_NHAT)", ""),
    ("37", "người mới bị nhắc vì bài người cũ", L, "                h.ngay_nop = String::new();\n", ""),
    ("38", "che lời nhắc mà bộ nhớ vẫn giữ", L, "self.dem[i].chu = None;", ""),
    ("39", "việc hằng ngày mang vai khác", Q, 'if lay_chu(x, "ai")? != "tho" {', "if false {"),
    ("40", "sổ bị cắt mà soi không thấy", O, "if d.so() == so_khoi && d.ma() == ma_cuoi.as_bytes() {", "if true {"),
    ("41", "nhắc quá nhiều lần một ngày", L, "if ds.len() > NHAC_NHIEU_NHAT {", "if false {"),
    ("h51", "nhắc mà chỗ trích là bịa", D, " && gon(&b.2).contains(trich.as_str())", ""),
    ("h52", "vắng mà tính là thuận", D, "if vang && thuan {", "if false {"),
    ("h53", "một người bỏ hai phiếu", D, "if ds.len() != nv.len() {", "if false {"),
    ("h54", "lời nhắc mang chuyện riêng sang việc khác", X, "!l.is_empty() && !rieng(&l)", "!l.is_empty()"),
    ("h55", "nộp kết quả cho ngày khác", D, 'if can(x, "ngay")? != ngay {', "if false {"),
    ("h56", "sao lưu hỏng mà im lặng", T, "                t.sao_loi = l.noi();\n", ""),
    ("h57", "bài giả được thẻ trong đề ban đêm", D, "thoat(&cat(&b.2, 1500))", "cat(&b.2, 1500)"),
    ("h58", "chưa có gì cũng hỏi AI", D, "if dang_lam(c, v, &ngay) {", "if true {"),
    ("h32", "Claude đi được đường của thợ", T, '(Vai::Tho, _) if duong.starts_with("/api/tho/")', '(Vai::Tho | Vai::Claude, _) if duong.starts_with("/api/tho/")'),
    ("h33", "thợ đi được đường của Claude", T, '(Vai::Claude, _) if duong.starts_with("/api/claude/")', '(Vai::Claude | Vai::Tho, _) if duong.starts_with("/api/claude/")'),
    ("h34", "phiếu còn nghi vẫn đưa Claude làm", X, 'Some(b) => !lay_dung_sai(&b, "nghi").unwrap_or(true),', "Some(_) => true,"),
    ("h35", "Claude trả lại mà báo là xong", X, 'Some(b) if lay_chu(&b, "claude") == Some("xong") => "xong",', 'Some(_) => "xong",'),
    ("h36", "mã Claude trùng mã giám đốc", M, "if m == gd || m == tho {", "if false {"),
    ("h37", "Claude dạy bài học cho nhân viên", T, "if claude.is_some() || rieng(&bai_hoc) {", "if rieng(&bai_hoc) {"),
    ("h38", "số viết bằng chữ nước khác thì lọt", X, "0x30, 0x660, ", "0x30, "),
    ("h39", "tên miền viết cách ra thì lọt", X, "if !matches!(o(ds, t), ' ' | '[' | '(' | '{') {", "if true {"),
    ("h40", "v.v. bị coi là trang web", X, "    la_mot_trong(&w, &DUOI)\n}", "    !w.is_empty()\n}"),
    ("h42", "Claude giả làm máy của thợ", T, "nhip(&mut t, x, &g, Some(MAY_CLAUDE))", "nhip(&mut t, x, &g, None)"),
    ("h43", "Claude nói về việc không đợi nó", T, "doi_claude(c, k) && ten_nguoi(c, h) == nguoi", "ten_nguoi(c, h) == nguoi"),
    ("h44", "Claude nói dưới tên người khác", T, "doi_claude(c, k) && ten_nguoi(c, h) == nguoi", "doi_claude(c, k)"),
    ("h45", "ngày tháng bị coi là số riêng", X, "la_ngay(&nhom, &dau) || ", ""),
    ("h46", "số không có đơn vị cũng là tiền", X, " && co_don_vi(ds, sau)", ""),
    ("h47", "số điện thoại kèm chữ đồng thì lọt", X, "(!n.2 || n.1 == 1) && ", ""),
    ("h48", "số nhỏ lẻ bị coi là số riêng", X, "if la && dai >= (if nho { 8 } else { 4 }) {", "if la {"),
    ("h49", "đọc thành chữ chấm thì lọt", X, "if cham && la_mot_trong", "if false && la_mot_trong"),
    ("h50", "năm đứng cạnh số lạ thì lọt", X, "la = la || !(", "la = !("),
    ("h41", "mục nho sai kiểu thì vẫn nhớ", T, 'Some(_) => return Err((400, String::from("Mục nho phải là true hoặc false."))),', "Some(_) => true,"),
    ("h1", "giám đốc đi được đường của thợ", T, 'if !duong.starts_with("/api/tho/") && !duong.starts_with("/api/claude/") && duong != "/api/nhip" =>', "if true =>"),
    ("h2", "người lạ xem được công ty", M, 'Vai::La => loi(401, "Cần mã vào."),', "Vai::La => tt.xem(d),"),
    ("42", "sổ cắt ngắn vẫn coi là nối tiếp bản sao", O, "        if j >= moi.len() {\n            return false;", "        if j >= moi.len() {\n            return true;"),
    ("43", "khối đã che thì coi là sổ khác", O, "if a.so == b.so && a.ma == b.ma => {}", "if false && a.ma == b.ma => {}"),
    ("44", "bản sao hỏng mà chặn cả công ty", O, "Some(goc) => di(Duoi::dau(goc), cu).is_ok(),", "Some(_) => true,"),
    ("45", "chép hỏng để lại tệp tạm", O, "duong) {\n        bo_tam(&tam)?;", "duong) {"),
    ("h59", "vắng ghi bằng chữ mà tính là thuận", D, 'co(p, "vang")?', 'lay_dung_sai(p, "vang").unwrap_or(false)'),
    ("h60", "nghi ghi bằng chữ thì mất dấu nghi", T, 'co(b, "nghi")?', 'lay_dung_sai(b, "nghi").unwrap_or(false)'),
    ("h61", "mất sổ thì tự lập sổ mới", T, "    ban_sao_khac(ch, &b)?;\n", ""),
    ("h62", "lời AI có địa chỉ mà không báo", X, "if rieng(c) { format!(", "if false { format!("),
    ("m1", "sổ mất mà chép hỏng thì bỏ luôn bản đang giữ", T, "                    t.mat = Some(Giu { b, khoi, ma });\n", ""),
    ("m2", "sổ mất mà không báo đừng tắt máy", T, '                    t.loi = format!("{MAT_SO} Lý do chưa chép được: {}", l.noi());\n', "                    t.loi = String::new();\n"),
    ("m3", "sổ bị thay bằng tệp cùng độ dài mà không thấy", T, "Ok(x) => x.as_slice() == b,", "Ok(_) => true,"),
    ("m4", "sổ mất mà vẫn nhận việc", T, "                    if mat {\n                        t.dung_vi_mat();\n                    }\n", ""),
    ("m5", "chép xong mà không nói bản nào đủ", T, "                if mat {\n                    t.loi = format!(\"Công ty", "                if false {\n                    t.loi = format!(\"Công ty"),
    ("m6", "sổ mất thì đợi đêm sau mới chép lại", T, "(t.mat.is_none() && (", "(true && ("),
    ("m7", "giữa ngày sổ mất mà đêm mới thấy", T, "if t.lech_dai(&self.ch) {", "if false {"),
    ("m8", "chưa mất mà cũng dừng", T, "        if con_dung(&ch.so, &b) {\n            return false;\n        }\n", ""),
    ("46", "rút phép mà việc đang làm vẫn chạy", L, "if cua_phep && self.nhan_su.phep_co().is_none() {", "if false {"),
    ("47", "người ngoài Ban quản trị rút được phép", N, "Some(i) => self.trong_ban(*i),", "Some(_) => true,"),
    ("48", "tự bỏ phiếu phép khi giám đốc chưa bảo hỏi", N, "Buoc::Phep(_) => self.phep_hoi,", "Buoc::Phep(_) => true,"),
    ("49", "rút phép mà không cần nói vì sao", N, "Buoc::Xin(..) | Buoc::Phep(_) | Buoc::RutPhep(Some(_)))", "Buoc::Xin(..) | Buoc::Phep(_))"),
    ("50", "che lời về phép mà bộ nhớ vẫn giữ", L, "self.ly_do_phep[i].1 = None;", ""),
    ("h63", "chia xong rồi mới báo thiếu lý do", T, "if xet == Some(true) {", "if false {"),
    ("h64", "việc phải xin riêng mà vẫn hỏi xét lại", X, "Trang::ChoPhieu if !v.rieng() && c.", "Trang::ChoPhieu if c."),
    ("h65", "chưa có phép mà đã bỏ qua phiếu", X, "if !v.rieng() && c.xem_nhan_su().phep_co().is_some() =>", "if !v.rieng() =>"),
    ("h66", "giám đốc chưa bảo mà thợ đã hỏi phép", T, "if ns.phep_hoi {", "if true {"),
    ("h67", "lệnh đã chạy bị cắt mà không nói", T, "if thua > 0 {", "if false {"),
    ("h68", "ban không biết vì sao phải bỏ phiếu riêng", X, '                mot_the(&mut ra, "vi_sao_phai_bo_phieu_rieng", vi);\n', ""),
    ("h69", "giấu lệnh đã chạy với giám đốc", X, "            da_lam = Json::Mang(m);\n", ""),
    ("h3", "bỏ dấu x-ct", M, 'if y.dau("x-ct") != "1" {', "if false {"),
    ("h4", "trang khác gửi hộ được", M, "if !goc.is_empty() &&", "if false &&"),
    ("h5", "tên miền nào cũng nhận", M, 'if !ngoai && ten != "127.0.0.1"', 'if false && ten != "127.0.0.1"'),
    ("h6", "hai content-length", K, '"content-length", "transfer-encoding", "origin"', '"khong-dung", "transfer-encoding", "origin"'),
    ("h7", "nhận gửi từng khúc", K, 'if !y.dau("transfer-encoding").is_empty() {', "if false {"),
    ("h8", "ai nộp hộ cũng được", T, "if !ten.is_empty() && ten_nguoi(c, h) == ten => {}", "=> {}"),
    ("h9", "sai mã bao nhiêu lần cũng được", T, "return s.lan >= SAI_NHIEU_NHAT &&", "return false &&"),
    ("h10", "gửi nhỏ giọt giữ máy mãi", M, "Duration::from_secs(DOI_DOC)", "Duration::from_secs(100)"),
    ("h11", "lấy được tệp ẩn", M, " || doan.starts_with('.')", ""),
    ("h12", "người lạ gửi được thân dài", M, "{ THAN_THO } else { THAN_NGUOI }", "{ THAN_THO } else { THAN_THO }"),
    ("h13", "tin ngày thợ gửi", T, "c.xin_luot(luc, &g.ngay, ten)", 'c.xin_luot(luc, lay_chu(x, "ngay").unwrap_or(&g.ngay), ten)'),
    ("h14", "tin dấu Cloudflare giả", M, "if tt.ch.sau_cloudflare && ", "if "),
    ("h15", "kết nối xong không trả chỗ", M, "self.0.fetch_sub(1,", "self.0.fetch_sub(0,"),
    ("h16", "không giới hạn số kết nối", M, "if truoc >= KET_NOI_NHIEU_NHAT {", "if false {"),
    ("h17", "việc trả lại vẫn khoe bài cũ", "may_chu/src/xem.rs", "let bai = if co_bai(v.trang()) {", "let bai = if true {"),
    ("h18", "mục lạ của thợ lọt vào sổ", T, "    String::from_utf8(ra).map_err(", "    ra.clear();\n    viet(b, false, &mut ra);\n    String::from_utf8(ra).map_err("),
    ("h19", "bài nộp giả được lời giám đốc", "may_chu/src/xem.rs", """</{ten}>\\n", thoat(c))""", """</{ten}>\\n", c)"""),
    ("h20", "mã sai ở x-ma không bị đếm", T, "            t.dem_sai(ip, giay);\n            return Vai::La;", "            return Vai::La;"),
    ("h21", "gửi từ nhiều nơi thì gỡ được khoá", T, "if self.sai[i].lan < SAI_NHIEU_NHAT ||", "if true ||"),
    ("h22", "JSON nhiều mục chiếm máy", "chuoi/src/json.rs", "if ds.len() >= MUC {", "if false {"),
    ("h24", "người gõ sai làm thợ bị khoá lây", T, "            if trung_ma(ma, &self.ch.ma_tho) {\n                return Vai::Tho;\n            }\n            if trung_ma(ma, &self.ch.ma_claude) {\n                return Vai::Claude;\n            }\n            let giay = bay_gio().giay;\n            let mut t = self.giu();\n            if t.bi_khoa(ip, giay) {\n                return Vai::Khoa;\n            }\n", "            let giay = bay_gio().giay;\n            let mut t = self.giu();\n            if t.bi_khoa(ip, giay) {\n                return Vai::Khoa;\n            }\n            if trung_ma(ma, &self.ch.ma_tho) {\n                return Vai::Tho;\n            }\n            if trung_ma(ma, &self.ch.ma_claude) {\n                return Vai::Claude;\n            }\n"),
    ("h25", "bài bị bỏ vẫn dạy cho bài sau", X, " || !matches!(v.trang(), Trang::Xong) {", " {"),
    ("h28", "chuyện riêng của việc này sang việc kia", X, "x != DA_CHE && !rieng(x)", "x != DA_CHE"),
    ("h29", "bài học mang địa chỉ vẫn được nhớ", T, "if claude.is_some() || rieng(&bai_hoc) {", "if claude.is_some() {"),
    ("h30", "giám đốc bảo đừng nhớ mà vẫn nhớ", X, " && !khong_hoc {", " {"),
    ("h31", "giấu bài học với giám đốc", X, "        hoc = String::from(bai_hoc(b));\n", ""),
    ("h27", "ký tự ẩn lọt vào sổ", X, "        if !an {", "        if true {"),
    ("h26", "mã ngắn vẫn chạy", M, "const MA_NGAN_NHAT: usize = 24;", "const MA_NGAN_NHAT: usize = 20;"),
    ("h23", "quên sau_cloudflare vẫn chạy", M, "None if ten_mien.is_empty() => false,", "None if true => false,"),
]

def mot(p, rustc):
    ten, y, tep, cu, moi = p
    with tempfile.TemporaryDirectory(prefix="pha-thu-") as t:
        loi = Path(t) / "loi"; shutil.copytree(GOC, loi, ignore=shutil.ignore_patterns("bazel-*", "__pycache__")); (Path(t) / "mau").mkdir()
        for f in ("chuoi.py", "lam_ro.py", "khoi-dau.json"): shutil.copy(GOC.parent / "mau" / f, Path(t) / "mau" / f)
        s = (loi / tep).read_text("utf-8")
        if cu and s.count(cu) != 1: return p, False, f"mẫu khớp {s.count(cu)} chỗ, phải viết lại"
        (loi / tep).write_text(s.replace(cu, moi) if cu else s, "utf-8", newline="\n"); moi_truong = {**os.environ, "TMP": t, "TEMP": t, "TMPDIR": t, "BO_SO_LON": "1"}
        q = subprocess.run([sys.executable, "-X", "utf8", str(loi / ({"h": "thu_http.py", "m": "thu_mat_so.py"}.get(ten[0], "thu_cong_ty.py"))), "--rust", rustc], capture_output=True, text=True, encoding="utf-8", env=moi_truong); ra = q.stdout.strip().split("\n")
        # Không dịch được thì không tính là bắt được.
        return p, q.returncode == 1 and ra[-1].startswith("HỎNG"), ra[-1][:60] if ra[-1] else q.stderr[-300:]

# Chỉ Linux đặt được mức đĩa giả, nên ở máy khác thì bản này không thử được.
CHI_LINUX = {"m8"}

def main() -> int:
    chi = set(sys.argv[3].split(",")) if len(sys.argv) > 3 else set(); sot = 0
    if sys.platform != "linux": print("CHÚ Ý: chưa thử bản", *sorted(CHI_LINUX), "vì chỉ thử được trên Linux.")
    with cf.ThreadPoolExecutor(4) as ex:
        # Bản chép không sửa gì phải đạt. Không đạt thì mọi chữ BẮT ĐƯỢC ở dưới đều vô nghĩa.
        for (ten, *_), _, noi in ex.map(lambda t: mot((t, "đối chứng", X, "", ""), sys.argv[1]), ("c0", "h0", "m0")):
            if not noi.startswith("ĐẠT"): print("ĐỐI CHỨNG HỎNG", ten, noi); return 1
            print("ĐỐI CHỨNG đạt", ten, "→", noi, flush=True)
        for (ten, y, *_), bat, noi in ex.map(lambda p: mot(p, sys.argv[1]), [p for p in PHA if (sys.platform == "linux" or p[0] not in CHI_LINUX) and (not chi or p[0] in chi or ("http" in chi and p[0][0] in "hm"))]): sot += not bat; print("BẮT ĐƯỢC" if bat else "LỌT     ", ten.rjust(2), y, "→", noi, flush=True)
    print("ĐẠT" if not sot else f"KHÔNG ĐẠT: {sot} bản lọt"); return bool(sot)

if __name__ == "__main__": sys.exit(main())
