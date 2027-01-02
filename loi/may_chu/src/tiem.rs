//! Trạng thái chung và mọi đường của API. Chỉ một yêu cầu được chạm vào công ty tại một lúc.

use crate::dem;
use crate::gio::{Gio, bay_gio};
use crate::xem::{KHONG_HOC, PHEP_CHUNG, Tu, XIN_RIENG, bo, can, canh, cat, cho_claude, cho_tho, chu, chua_chia, dem_viec, dem_xong, doc_ma, doi_claude, gon, lay_chu, lay_dung_sai, lay_so, loi_dan, co, ma_viec, mot_viec, rieng, sach, so, ten_nguoi, ten_viec, theo_trang};
use bam::{bam, chu_hex};
use chuoi::json::{Json, doc, viet};
use cong_ty::nhan_su::{BAN, Buoc, doc_ds_nguoi, doc_nguoi, so_ngay};
use cong_ty::su_kien::doc_phieu;
use cong_ty::{CongTy, Muoi, TuChoi};
use http::YeuCau;
use luat::{Ai, Lenh};
use nguyen_tac::LoiDan;
use so_dia::Loi;
use std::sync::{Mutex, MutexGuard};

/// Yêu cầu của người thì ngắn, bài nộp của thợ thì dài.
pub const THAN_NGUOI: usize = 20_000;
pub const THAN_THO: usize = 1_500_000;
const SAI_NHIEU_NHAT: usize = 10;
const KHOA_BAO_LAU: u64 = 600;
const NHO_NHIEU_NHAT: usize = 5_000;
/// Bấy lâu không báo lại thì coi như thợ đã bỏ dở, hoặc máy đã mất liên lạc.
const DANG_LAM: u64 = 900;
const MAT_TIN: u64 = 600;
const BAN_SAO: u32 = 14;
/// Sao lưu hỏng thì bấy lâu sau mới thử lại.
const SAO_LAI: u64 = 600;
const MAT_SO: &str = "Công ty đang dừng. Tệp sổ đã bị xoá hoặc bị thay trong lúc máy đang chạy. ĐỪNG tắt máy: phần mới nhất chỉ còn trong bộ nhớ, CHƯA chép được ra thư mục sao lưu. Máy tự chép lại sau mỗi 10 phút.";
/// Mã Claude chỉ báo được cho đúng máy này, không giả làm máy của thợ.
const MAY_CLAUDE: &str = "Máy Windows";
pub const DANG_KHOA: &str = "Sai nhiều lần quá. Bạn đợi 10 phút.";
const MOI_LAN_LAY: usize = 5;
/// Lệnh đã chạy và trang đã mở, ghi kèm bài nộp.
const DA_LAM_NHIEU_NHAT: usize = 200;
/// Mỗi bảng trên trang hiện nhiều nhất chừng này việc.
const MOI_BANG: usize = 200;

#[derive(Clone, Copy, PartialEq, Eq)]
pub enum Vai {
    La,
    /// Gửi mã sai nhiều lần quá, đang bị khoá.
    Khoa,
    GiamDoc,
    Tho,
    /// Claude ở máy khác. Chỉ lấy và báo việc đang chờ nó, không đi được đường nào khác.
    Claude,
}

pub struct CauHinh {
    pub so: String,
    pub web: String,
    /// Thư mục để bản sao sổ mỗi đêm.
    pub sao_luu: String,
    pub khoi_dau: Vec<u8>,
    pub ten_mien: Vec<String>,
    pub sau_cloudflare: bool,
    /// Chỉ giữ dấu băm của mã, không giữ mã.
    pub ma_giam_doc: Vec<u8>,
    pub ma_tho: Vec<u8>,
    /// Trống là không cho máy khác nhận việc. Không mã nào có dấu băm trống.
    pub ma_claude: Vec<u8>,
    /// Vé vào để trong cookie, và dấu băm của vé.
    pub ve: String,
    pub dau_ve: Vec<u8>,
}

/// Một địa chỉ đã gửi mã sai.
struct Sai {
    ip: String,
    lan: usize,
    luc: u64,
}

struct Dang {
    nguoi: String,
    ma: String,
    buoc: String,
    tu: u64,
}

struct May {
    ten: String,
    ghi: String,
    so: Vec<(&'static str, u64)>,
    luc: u64,
}

/// Sổ trên đĩa đã mất, đây là bản duy nhất còn đủ những việc đã báo nhận. Giữ tới khi chép xong ra bản sao.
struct Giu {
    b: Vec<u8>,
    khoi: u64,
    ma: String,
}

struct Trong {
    ct: Option<CongTy>,
    mat: Option<Giu>,
    /// Vì sao đang dừng.
    loi: String,
    thu_lai: u64,
    can_ngay: bool,
    sai: Vec<Sai>,
    dang: Vec<Dang>,
    may: Vec<May>,
    ke: Vec<String>,
    /// Ngày vừa sao lưu xong. Trống là chưa, từ lúc mở máy.
    sao_ngay: String,
    sao_lai: u64,
    sao_loi: String,
    /// Khối đầu tiên trên đĩa không còn khớp, theo lần soi gần nhất.
    dut: Option<u64>,
}

pub struct Tiem {
    pub ch: CauHinh,
    trong: Mutex<Trong>,
}

pub struct TraLoi {
    pub so: u16,
    pub kieu: &'static str,
    pub dau: Vec<(&'static str, String)>,
    pub than: Vec<u8>,
}

fn json(so: u16, x: &Json) -> TraLoi {
    let mut than = Vec::new();
    viet(x, false, &mut than);
    TraLoi { so, kieu: "application/json; charset=utf-8", dau: Vec::new(), than }
}

pub fn loi(so: u16, c: &str) -> TraLoi {
    json(so, &bo(vec![("loi", chu(c))]))
}

fn duoc() -> Json {
    bo(vec![("ok", Json::DungSai(true))])
}

/// So hai dấu băm. Băm trước rồi mới so, nên đo thời gian cũng không đoán được mã.
pub fn trung_ma(gui: &str, dau: &[u8]) -> bool {
    !gui.is_empty() && bam(gui.as_bytes()).as_slice() == dau
}

/// Máy Windows không có `/dev/urandom`. Chỉ dùng khi chạy thử.
#[cfg(windows)]
fn nguon_muoi() -> Muoi {
    Muoi::Thu(bay_gio().giay.saturating_mul(1_000_000))
}

#[cfg(not(windows))]
fn nguon_muoi() -> Muoi {
    Muoi::May
}

fn can_so(x: &Json, khoa: &str) -> Result<u64, Tu> {
    match lay_so(x, khoa) {
        Some(n) => Ok(n),
        None => Err((400, format!("Thiếu mục {khoa}."))),
    }
}

fn can_ma(x: &Json) -> Result<usize, Tu> {
    match doc_ma(can(x, "ma")?) {
        Some(i) => Ok(i),
        None => Err((404, String::from("Không tìm thấy việc này."))),
    }
}

fn ten_ban_sao(i: u32) -> String {
    format!("so-{i:02}.jsonl")
}

/// Tệp thường thì dài bao nhiêu. Không có, hay không phải tệp thường, thì trống.
fn tep_dai(duong: &str) -> Option<u64> {
    match std::fs::metadata(duong) {
        Ok(m) if m.is_file() => Some(m.len()),
        _ => None,
    }
}

/// Tệp ở chỗ của sổ vẫn đúng là sổ đang giữ. Đĩa lỗi nên không hỏi được thì chưa coi là mất.
fn con_dung(duong: &str, b: &[u8]) -> bool {
    match std::fs::metadata(duong) {
        Ok(m) if m.is_file() && m.len() == b.len() as u64 => match std::fs::read(duong) {
            Ok(x) => x.as_slice() == b,
            Err(_) => true,
        },
        Ok(_) => false,
        Err(l) => !matches!(l.kind(), std::io::ErrorKind::NotFound),
    }
}

/// Bản sao còn tốt mà sổ này không nối tiếp. Chép đè thì mất bản tốt, mở ra làm tiếp thì mất việc đã ghi.
/// Bản sao không đọc được thì bỏ qua, không để một tệp hỏng làm dừng cả công ty.
fn ban_sao_khac(ch: &CauHinh, b: &[u8]) -> Result<(), Loi> {
    for i in 0..BAN_SAO {
        let ten = ten_ban_sao(i);
        let tep = format!("{}/{ten}", ch.sao_luu);
        // Chỉ đọc tệp thường. Một cái ống mang tên này mà đọc thì đợi mãi.
        if tep_dai(&tep).is_none() {
            continue;
        }
        if let Ok(cu) = std::fs::read(&tep) {
            if so_dia::khac_ban_sao(&ch.khoi_dau, &cu, b) {
                return Err(Loi::BanSao(ten));
            }
        }
    }
    Ok(())
}

/// Sổ bị mất hay bị cắt ngắn thì không mở, không tự lập sổ mới.
fn mo_so(ch: &CauHinh) -> Result<CongTy, Loi> {
    let b = match std::fs::read(&ch.so) {
        Ok(b) => b,
        Err(l) if matches!(l.kind(), std::io::ErrorKind::NotFound) => Vec::new(),
        Err(l) => return Err(Loi::Dia(l.to_string())),
    };
    ban_sao_khac(ch, &b)?;
    CongTy::mo(&ch.so, &ch.khoi_dau, &bay_gio().luc, nguon_muoi())
}

/// Người nhận việc, tìm theo đúng tên.
fn tim_nguoi(c: &CongTy, ten: &str) -> Result<u64, Tu> {
    let ds = &c.xem_nhan_su().ds;
    for i in 0..ds.len() {
        if ds[i].ten == ten {
            return Ok(i as u64);
        }
    }
    Err((422, String::from("Không có nhân viên tên này.")))
}

/// Bài nộp của thợ phải đủ mục. Viết lại từ đầu, nên mục lạ không lọt vào sổ.
/// `claude` là điều Claude báo. Bài của Claude không dạy lại cho nhân viên.
fn doc_bai(x: &Json, claude: Option<&str>) -> Result<String, Tu> {
    let Some(b) = x.lay(b"bai") else {
        return Err((400, String::from("Thiếu mục bai.")));
    };
    let (tom, bai) = (can(b, "tom")?, can(b, "bai")?);
    if gon(tom).is_empty() || gon(bai).is_empty() {
        return Err((422, String::from("Bài nộp trống.")));
    }
    let mut de_y = Vec::new();
    if let Some(Json::Mang(ds)) = b.lay(b"de_y") {
        for y in ds {
            match y {
                Json::Chu(c) if de_y.len() < 10 => de_y.push(chu(&cat(&gon(std::str::from_utf8(c).unwrap_or("")), 400))),
                Json::Chu(_) => {}
                _ => return Err((400, String::from("Mục de_y phải là các dòng chữ."))),
            }
        }
    }
    let nghi = co(b, "nghi")?;
    let mut ra = Vec::new();
    // Bài học mang chuyện riêng của việc này thì bỏ luôn, để điều giám đốc thấy đúng là điều sẽ được nhớ.
    let mut bai_hoc = cat(&gon(lay_chu(b, "bai_hoc").unwrap_or("")), 300);
    if claude.is_some() || rieng(&bai_hoc) {
        bai_hoc = String::new();
    }
    let mut muc = vec![("tom", chu(&cat(&gon(tom), 400))), ("de_y", Json::Mang(de_y)), ("nghi", Json::DungSai(nghi)), ("bai_hoc", chu(&bai_hoc))];
    if let Some(k) = claude {
        muc.push(("claude", chu(k)));
    }
    if let Some(l) = x.lay(b"bai").and_then(|b| b.lay(b"da_lam")) {
        let Json::Mang(ds) = l else {
            return Err((400, String::from("Mục da_lam phải là các dòng chữ.")));
        };
        let (mut m, mut thua) = (Vec::new(), 0u64);
        for y in ds {
            let Json::Chu(c) = y else {
                return Err((400, String::from("Mục da_lam phải là các dòng chữ.")));
            };
            if m.len() < DA_LAM_NHIEU_NHAT {
                m.push(chu(&cat(&gon(std::str::from_utf8(c).unwrap_or("")), 300)));
            } else {
                thua = thua.saturating_add(1);
            }
        }
        if thua > 0 {
            m.push(chu(&format!("Còn {thua} dòng nữa không ghi hết.")));
        }
        muc.push(("da_lam", Json::Mang(m)));
    }
    muc.push(("bai", chu(sach(bai).trim())));
    viet(&bo(muc), false, &mut ra);
    String::from_utf8(ra).map_err(|_| (400, String::from("Bài nộp có chữ hỏng.")))
}

/// Mỗi người một dòng: tên, thuận hay không, lý do. Chữ thuận lấy từ lá phiếu, nên lời ghi không nói khác phiếu được.
fn ghi_phieu(x: &Json, p: [bool; 4]) -> Result<String, Tu> {
    let sai = || (400, String::from("Cần đúng bốn lý do, mỗi người một câu."));
    let Some(Json::Mang(ds)) = x.lay(b"y") else {
        return Err(sai());
    };
    if ds.len() != 4 {
        return Err(sai());
    }
    let mut ra = String::new();
    for i in 0..4 {
        let Json::Chu(c) = &ds[i] else {
            return Err(sai());
        };
        let c = gon(std::str::from_utf8(c).unwrap_or(""));
        if c.is_empty() {
            return Err((422, format!("{} chưa ghi lý do.", BAN[i])));
        }
        ra.push_str(&format!("{}: {}. {}\n", BAN[i], if p[i] { "thuận" } else { "KHÔNG THUẬN" }, cat(&c, 600)));
    }
    Ok(ra)
}

impl Trong {
    fn ghi_ke(&mut self, g: &Gio, c: String) {
        self.ke.insert(0, format!("- {} {}", g.phut, c));
        self.ke.truncate(12);
    }

    /// Sổ mất thì dừng hẳn. Không tự mở lại, vì mở lại là mở một tệp khác.
    fn dung_vi_mat(&mut self) {
        self.ct = None;
        self.thu_lai = u64::MAX;
        self.loi = String::from(MAT_SO);
    }

    /// Tệp trên đĩa không còn là sổ đang giữ thì cất phần đang giữ vào bộ nhớ rồi dừng. Trả về có mất hay không.
    fn cat_neu_mat(&mut self, ch: &CauHinh) -> bool {
        let Some(c) = &mut self.ct else {
            return false;
        };
        let (khoi, ma) = (c.so_khoi(), c.ma_cuoi());
        let Ok(b) = c.doc_so() else {
            return false;
        };
        if con_dung(&ch.so, &b) {
            return false;
        }
        self.mat = Some(Giu { b: so_dia::phan_dau(&b, khoi), khoi, ma });
        self.sao_lai = 0;
        self.dung_vi_mat();
        true
    }

    /// Hỏi tên và độ dài thôi, nên mỗi phút hỏi một lần cũng nhẹ. Thấy lệch mới đọc cả sổ.
    fn lech_dai(&self, ch: &CauHinh) -> bool {
        match &self.ct {
            Some(c) => c.so_dai() != tep_dai(&ch.so),
            None => false,
        }
    }

    /// Đĩa vừa báo lỗi thì bỏ sổ đang mở, mở lại từ đĩa. Chỉ sổ trên đĩa mới là thật.
    /// Trừ khi tệp trên đĩa không còn là sổ này nữa: bỏ ra là mất luôn những việc đã báo nhận.
    fn mo_lai(&mut self, ch: &CauHinh, g: &Gio) {
        if self.cat_neu_mat(ch) {
            return;
        }
        self.ct = None;
        match mo_so(ch) {
            Ok(c) => {
                self.ct = Some(c);
                self.loi = String::new();
                self.ghi_ke(g, String::from("Máy đã mở lại sổ sau khi đĩa báo lỗi."));
            }
            Err(l) => {
                self.loi = format!("Công ty đang dừng. {}", l.noi());
                self.thu_lai = g.giay.saturating_add(5);
            }
        }
    }

    fn dang_mo(&mut self, ch: &CauHinh, g: &Gio) -> Result<&mut CongTy, Tu> {
        if self.ct.is_none() && g.giay >= self.thu_lai {
            self.mo_lai(ch, g);
        }
        let loi = self.loi.clone();
        match &mut self.ct {
            Some(c) => Ok(c),
            None => Err((503, loi)),
        }
    }

    fn bi_khoa(&mut self, ip: &str, giay: u64) -> bool {
        for s in &self.sai {
            if s.ip == ip {
                return s.lan >= SAI_NHIEU_NHAT && giay.saturating_sub(s.luc) < KHOA_BAO_LAU;
            }
        }
        false
    }

    fn dem_sai(&mut self, ip: &str, giay: u64) {
        for s in &mut self.sai {
            if s.ip == ip {
                s.lan = if giay.saturating_sub(s.luc) < KHOA_BAO_LAU { s.lan.saturating_add(1) } else { 1 };
                s.luc = giay;
                return;
            }
        }
        if self.sai.len() >= NHO_NHIEU_NHAT {
            // Đầy thì bỏ địa chỉ chưa bị khoá trước, để không ai gỡ khoá được bằng cách gửi từ thật nhiều nơi.
            let mut bo = 0;
            for i in 0..self.sai.len() {
                if self.sai[i].lan < SAI_NHIEU_NHAT || giay.saturating_sub(self.sai[i].luc) >= KHOA_BAO_LAU {
                    bo = i;
                    break;
                }
            }
            self.sai.remove(bo);
        }
        self.sai.push(Sai { ip: String::from(ip), lan: 1, luc: giay });
    }
}

/// Việc vừa xảy ra, để ghi một dòng cho giám đốc xem.
type Xong = (Json, String);

fn loi_nhan(ma: usize) -> String {
    format!("việc {}", ma_viec(ma))
}

impl Tiem {
    pub fn mo(ch: CauHinh) -> Result<Tiem, Loi> {
        let ct = mo_so(&ch)?;
        let trong = Trong { ct: Some(ct), mat: None, loi: String::new(), thu_lai: 0, can_ngay: false, sai: Vec::new(), dang: Vec::new(), may: Vec::new(), ke: Vec::new(), sao_ngay: String::new(), sao_lai: 0, sao_loi: String::new(), dut: None };
        Ok(Tiem { ch, trong: Mutex::new(trong) })
    }

    fn giu(&self) -> MutexGuard<'_, Trong> {
        match self.trong.lock() {
            Ok(t) => t,
            Err(l) => l.into_inner(),
        }
    }

    /// Có `x-ma` thì chỉ xét mã đó, và sai cũng bị đếm như ở trang đăng nhập.
    /// Mã thợ hay mã Claude đúng thì luôn qua: người cùng đường mạng gõ sai không được làm cả đội AI dừng.
    pub fn vai(&self, y: &YeuCau, ip: &str) -> Vai {
        let ma = y.dau("x-ma");
        if !ma.is_empty() {
            if trung_ma(ma, &self.ch.ma_tho) {
                return Vai::Tho;
            }
            if trung_ma(ma, &self.ch.ma_claude) {
                return Vai::Claude;
            }
            let giay = bay_gio().giay;
            let mut t = self.giu();
            if t.bi_khoa(ip, giay) {
                return Vai::Khoa;
            }
            if trung_ma(ma, &self.ch.ma_giam_doc) {
                return Vai::GiamDoc;
            }
            t.dem_sai(ip, giay);
            return Vai::La;
        }
        for c in y.dau("cookie").split(';') {
            if let Some(v) = c.trim().strip_prefix("ct=") {
                if trung_ma(v, &self.ch.dau_ve) {
                    return Vai::GiamDoc;
                }
            }
        }
        Vai::La
    }

    /// Mỗi đêm sau hai giờ: soi lại cả sổ trên đĩa rồi chép ra một bản. Gọi mỗi phút cũng được, tự biết hôm nay làm chưa.
    /// Mười bốn chỗ xoay vòng, nên bản cũ nhất tự bị thay. Sổ không khớp thì báo, và không đè lên bản sao tốt.
    /// Sổ trên đĩa đứt thì công ty dừng hẳn: ghi tiếp vào đó là ghi vào chỗ lần mở sau sẽ từ chối.
    /// Sổ bị xoá hay bị thay thì mỗi phút đều xem: dừng, giữ phần đang có trong bộ nhớ, chép lại tới khi được, không đợi đêm.
    pub fn sao_luu(&self) {
        let g = bay_gio();
        let Some(n) = so_ngay(&g.ngay) else {
            return;
        };
        let (b, khoi, ma, mat) = {
            let mut t = self.giu();
            // Ban ngày chỉ hỏi độ dài, nên tệp khác cùng độ dài thì đêm mới thấy.
            if t.lech_dai(&self.ch) {
                t.cat_neu_mat(&self.ch);
            }
            if con_nghi(g.giay, t.sao_lai) || (t.mat.is_none() && (g.phut.as_bytes() < dem::TU_GIO.as_bytes() || t.sao_ngay == g.ngay)) {
                return;
            }
            t.sao_lai = g.giay.saturating_add(SAO_LAI);
            match t.mat.take() {
                Some(x) => (Ok(x.b), x.khoi, x.ma, true),
                None => {
                    let Ok(c) = t.dang_mo(&self.ch, &g) else {
                        return;
                    };
                    let (khoi, ma) = (c.so_khoi(), c.ma_cuoi());
                    let b = c.doc_so();
                    // Tệp đang mở vẫn đọc ghi được dù ai đó đã xoá hay thay nó, nhưng tắt máy là mất. Dừng nhận việc, rồi chép phần đang giữ ra bản sao.
                    let mat = match &b {
                        Ok(x) => !con_dung(&self.ch.so, x),
                        Err(_) => false,
                    };
                    if mat {
                        t.dung_vi_mat();
                    }
                    (b, khoi, ma, mat)
                }
            }
        };
        // Phần lâu thì làm khi đã nhả công ty ra cho người khác dùng.
        let ten = ten_ban_sao(n % BAN_SAO);
        let tep = format!("{}/{ten}", self.ch.sao_luu);
        let (kq, b) = match b {
            Ok(b) => {
                let kq = match so_dia::soi(&self.ch.khoi_dau, &b, khoi, &ma) {
                    Ok(()) => ban_sao_khac(&self.ch, &b).and_then(|_| so_dia::sao(&tep, &b)),
                    Err(l) => Err(l),
                };
                (kq, b)
            }
            Err(l) => (Err(l), Vec::new()),
        };
        let mut t = self.giu();
        match kq {
            Ok(()) => {
                t.sao_ngay = g.ngay.clone();
                t.sao_lai = 0;
                t.sao_loi = String::new();
                t.dut = None;
                if mat {
                    t.loi = format!("Công ty đang dừng. Tệp sổ đã bị xoá hoặc bị thay trong lúc máy đang chạy. Mọi việc đã nhận nằm đủ trong bản sao {ten} ở thư mục sao lưu. Hãy chép bản đó về làm sổ rồi mở lại máy.");
                }
                t.ghi_ke(&g, format!("Đã soi và sao lưu sổ, {khoi} khối."));
            }
            Err(l) => {
                if mat {
                    t.loi = format!("{MAT_SO} Lý do chưa chép được: {}", l.noi());
                    t.mat = Some(Giu { b, khoi, ma });
                } else if let Loi::Dut(k) = &l {
                    t.dut = Some(*k);
                    t.ct = None;
                    t.thu_lai = u64::MAX;
                    t.loi = format!("Công ty đang dừng. Sổ trên đĩa đứt ở khối {k}, không ghi tiếp để khỏi mất thêm. Hãy so với thư mục sao lưu trước khi mở lại.");
                }
                t.sao_loi = l.noi();
                let c = format!("CHƯA sao lưu được sổ. {}", t.sao_loi);
                t.ghi_ke(&g, c);
            }
        }
    }

    pub fn suc_khoe(&self) -> TraLoi {
        let g = bay_gio();
        let mut t = self.giu();
        match t.dang_mo(&self.ch, &g) {
            Ok(_) => json(200, &duoc()),
            // Ai cũng hỏi được đường này nên không nói rõ lỗi gì.
            Err(_) => loi(503, "Công ty đang dừng."),
        }
    }

    pub fn vao(&self, x: &Json, ip: &str, ma_hoa: bool) -> TraLoi {
        let g = bay_gio();
        let mut t = self.giu();
        if t.bi_khoa(ip, g.giay) {
            return loi(429, DANG_KHOA);
        }
        if !trung_ma(lay_chu(x, "ma").unwrap_or("").trim(), &self.ch.ma_giam_doc) {
            t.dem_sai(ip, g.giay);
            return loi(401, "Mã chưa đúng.");
        }
        let mut r = json(200, &duoc());
        r.dau.push(("set-cookie", format!("ct={}; Path=/; HttpOnly; SameSite=Strict; Max-Age=7776000{}", self.ch.ve, if ma_hoa { "; Secure" } else { "" })));
        r
    }

    pub fn xem(&self, duong: &str) -> TraLoi {
        let g = bay_gio();
        let mut t = self.giu();
        if let Err((n, l)) = t.dang_mo(&self.ch, &g) {
            return loi(n, &l);
        }
        if duong == "/api/tinh-trang" {
            return json(200, &tinh_trang(&t, &g));
        }
        let (Some(c), Some(i)) = (&t.ct, duong.strip_prefix("/api/viec/").and_then(doc_ma)) else {
            return loi(404, "Không tìm thấy việc này.");
        };
        match mot_viec(c, i) {
            Some(x) => json(200, &x),
            None => loi(404, "Không tìm thấy việc này."),
        }
    }

    /// Mọi lệnh đổi sổ. Vai đã được kiểm theo mã, ở đây chỉ cho đúng vai vào đúng đường.
    pub fn lam(&self, vai: Vai, duong: &str, x: &Json) -> TraLoi {
        let g = bay_gio();
        let mut t = self.giu();
        let kq = match (vai, duong) {
            (Vai::Tho, "/api/nhip") => nhip(&mut t, x, &g, None),
            (Vai::Claude, "/api/nhip") => nhip(&mut t, x, &g, Some(MAY_CLAUDE)),
            (Vai::Tho | Vai::Claude, "/api/tho/buoc") => buoc(&mut t, x, &g, vai == Vai::Claude),
            (Vai::GiamDoc, _) if !duong.starts_with("/api/tho/") && !duong.starts_with("/api/claude/") && duong != "/api/nhip" => t.dang_mo(&self.ch, &g).and_then(|c| giam_doc(c, duong, x, &g)),
            (Vai::Tho, _) if duong.starts_with("/api/tho/") => t.dang_mo(&self.ch, &g).and_then(|c| tho(c, duong, x, &g)),
            (Vai::Claude, _) if duong.starts_with("/api/claude/") => t.dang_mo(&self.ch, &g).and_then(|c| claude(c, duong, x, &g)),
            (Vai::Khoa, _) => Err((429, String::from(DANG_KHOA))),
            (Vai::La, _) => Err((401, String::from("Cần mã vào."))),
            _ => Err((403, String::from("Mã này không dùng được cho việc này."))),
        };
        match kq {
            Ok((ra, ke)) => {
                if duong == "/api/ngay" || duong == "/api/tho/luot" {
                    t.can_ngay = false;
                }
                if !ke.is_empty() {
                    t.ghi_ke(&g, ke);
                }
                json(200, &ra)
            }
            Err((CAN_MO_LAI, l)) => {
                t.mo_lai(&self.ch, &g);
                if t.ct.is_some() {
                    loi(503, &format!("{l} Máy đã mở lại sổ, bạn xem lại rồi hãy bấm."))
                } else {
                    loi(503, &t.loi)
                }
            }
            Err((CAN_NGAY, l)) => {
                t.can_ngay = true;
                json(409, &bo(vec![("loi", chu(&l)), ("can_ngay", Json::DungSai(true))]))
            }
            Err((n, l)) => loi(n, &l),
        }
    }
}

/// Hai số riêng, không bao giờ ra tới người dùng.
const CAN_MO_LAI: u16 = 1;
const CAN_NGAY: u16 = 2;

fn doi_loi(l: TuChoi) -> Tu {
    let c = l.noi();
    match l {
        TuChoi::Luat => (409, String::from("Luật không cho làm bước này, hoặc việc vừa đổi. Bạn xem lại.")),
        TuChoi::Chu | TuChoi::Ten => (422, c),
        TuChoi::Ngay => (CAN_NGAY, c),
        TuChoi::So(Loi::Sai) => (422, c),
        TuChoi::So(_) => (CAN_MO_LAI, c),
    }
}

fn vi_sao(x: &Json) -> Result<String, Tu> {
    let vi = cat(&gon(lay_chu(x, "vi").unwrap_or("")), 400);
    if vi.is_empty() {
        return Err((422, String::from("Ghi vì sao việc này phải bỏ phiếu riêng.")));
    }
    Ok(vi)
}

/// Minh An xét một việc: việc thường thì làm theo phép chung, không thì đưa Ban quản trị bỏ phiếu riêng.
fn xet_thuong(c: &mut CongTy, luc: &str, i: usize, phien: u64, rieng: bool, x: &Json) -> Result<String, Tu> {
    if rieng {
        let vi = vi_sao(x)?;
        c.lam(luc, i, Ai::MayChu, Lenh::XinRieng(phien), Some(&format!("{XIN_RIENG}{vi}"))).map_err(doi_loi)?;
        return Ok(format!("Đưa {} ra bỏ phiếu riêng.", loi_nhan(i)));
    }
    let Some(p) = c.xem_nhan_su().phep_co() else {
        return Err((409, String::from("Chưa có phép chung, việc này phải bỏ phiếu.")));
    };
    c.lam(luc, i, Ai::BanQuanTri, Lenh::TheoPhep(phien, p), None).map_err(doi_loi)?;
    Ok(format!("Làm {} theo phép chung.", loi_nhan(i)))
}

fn giam_doc(c: &mut CongTy, duong: &str, x: &Json, g: &Gio) -> Result<Xong, Tu> {
    let luc = g.luc.as_str();
    match duong {
        "/api/giao" => {
            let i = c.giao(luc, &gon(can(x, "noi")?)).map_err(|l| match l {
                TuChoi::Chu => (422, String::from("Việc viết từ 6 tới 600 chữ. Bạn viết rõ hơn, hoặc gọn hơn, giúp tôi.")),
                l => doi_loi(l),
            })?;
            Ok((bo(vec![("ok", Json::DungSai(true)), ("ma", chu(&ma_viec(i)))]), format!("Giám đốc giao {}.", loi_nhan(i))))
        }
        "/api/xet" => {
            let i = can_ma(x)?;
            let mut ly_do = gon(lay_chu(x, "ly_do").unwrap_or(""));
            let (lenh, ke) = match can(x, "lam")? {
                "nhan" => (Lenh::Nhan, "nhận"),
                "lai" => (Lenh::Sua(0), "trả lại"),
                "dung" => (Lenh::DungLai, "dừng"),
                "bo" => (Lenh::Bo, "bỏ"),
                _ => return Err((400, String::from("Chọn nhận, làm lại, dừng hoặc bỏ."))),
            };
            if matches!(lenh, Lenh::Sua(_)) && ly_do.chars().count() < 4 {
                return Err((422, String::from("Bạn ghi chỗ cần sửa để họ biết và nhớ.")));
            }
            let nho = match x.lay(b"nho") {
                None => true,
                Some(Json::DungSai(b)) => *b,
                Some(_) => return Err((400, String::from("Mục nho phải là true hoặc false."))),
            };
            if matches!(lenh, Lenh::Nhan) && !nho {
                ly_do = String::from(KHONG_HOC);
            }
            c.lam(luc, i, Ai::GiamDoc, lenh, Some(&ly_do)).map_err(doi_loi)?;
            Ok((duoc(), format!("Giám đốc {ke} {}.", loi_nhan(i))))
        }
        "/api/doi" => {
            let i = can_ma(x)?;
            let ten = can(x, "nguoi")?;
            let n = tim_nguoi(c, ten)?;
            c.doi_nguoi(luc, i, n, &gon(can(x, "ly_do")?)).map_err(doi_loi)?;
            Ok((duoc(), format!("Giám đốc đổi {} sang {ten}.", loi_nhan(i))))
        }
        "/api/xin" => {
            let n: u64 = match can(x, "ma")?.parse() {
                Ok(n) => n,
                Err(_) => return Err((404, String::from("Lời xin này không còn nữa."))),
            };
            let Some(y) = lay_dung_sai(x, "dong_y") else {
                return Err((400, String::from("Thiếu mục dong_y.")));
            };
            c.nhan_su(luc, Buoc::Duyet(n, y), None).map_err(doi_loi)?;
            Ok((duoc(), format!("Giám đốc {} thêm người.", if y { "đồng ý" } else { "không đồng ý" })))
        }
        "/api/phep" => {
            let (b, ke) = match can(x, "lam")? {
                "hoi" => (Buoc::HoiPhep, "hỏi Ban quản trị về phép chung"),
                "rut" => (Buoc::RutPhep(None), "rút phép chung"),
                _ => return Err((400, String::from("Chọn hỏi hoặc rút."))),
            };
            c.nhan_su(luc, b, None).map_err(doi_loi)?;
            Ok((duoc(), format!("Giám đốc {ke}.")))
        }
        "/api/ngay" => {
            let ngay = can(x, "ngay")?;
            c.nhan_su(luc, Buoc::Ngay(String::from(ngay)), None).map_err(doi_loi)?;
            Ok((duoc(), format!("Giám đốc xác nhận ngày {ngay}.")))
        }
        "/api/tran" => {
            let (ten, n) = (can(x, "ten")?, can_so(x, "tran")?);
            let n = u32::try_from(n).map_err(|_| (422, String::from("Trần lớn quá.")))?;
            c.nhan_su(luc, Buoc::Tran(String::from(ten), n), None).map_err(doi_loi)?;
            Ok((duoc(), format!("Giám đốc đặt trần {ten}: {n} lượt mỗi ngày.")))
        }
        "/api/lap" => {
            let Some(ds) = x.lay(b"nguoi").and_then(doc_ds_nguoi) else {
                return Err((400, String::from("Danh sách người không đúng khuôn.")));
            };
            c.nhan_su(luc, Buoc::Lap(ds), None).map_err(doi_loi)?;
            Ok((duoc(), String::from("Giám đốc lập công ty.")))
        }
        "/api/che" => {
            let n = can_so(x, "khoi")?;
            c.che(luc, n, can(x, "ly_do")?).map_err(doi_loi)?;
            Ok((duoc(), format!("Giám đốc che khối {n}.")))
        }
        _ => Err((404, String::from("Không có đường này."))),
    }
}

fn tho(c: &mut CongTy, duong: &str, x: &Json, g: &Gio) -> Result<Xong, Tu> {
    let luc = g.luc.as_str();
    let im = String::new();
    match duong {
        "/api/tho/lay" => Ok((lay_viec(c, x)?, im)),
        "/api/tho/chia" => {
            let i = can_ma(x)?;
            let ten = can(x, "nguoi")?;
            let n = tim_nguoi(c, ten)?;
            // Chia và xét luôn một lần. Mất điện giữa chừng thì việc nằm chờ, thợ xét lại sau.
            let xet = match x.lay(b"rieng") {
                Some(_) => Some(co(x, "rieng")?),
                None => None,
            };
            // Xem trước, để không chia xong rồi mới báo thiếu lý do.
            if xet == Some(true) {
                vi_sao(x)?;
            }
            c.chia(luc, i, n, &gon(can(x, "ten")?)).map_err(doi_loi)?;
            let mut ke = format!("Minh An chia {} cho {ten}.", loi_nhan(i));
            let phien = match c.xem(i) {
                Some((v, _)) => v.phien(),
                None => 0,
            };
            if let Some(rieng) = xet {
                if rieng || c.xem_nhan_su().phep_co().is_some() {
                    ke = format!("{ke} {}", xet_thuong(c, luc, i, phien, rieng, x)?);
                }
            }
            Ok((duoc(), ke))
        }
        "/api/tho/xet" => {
            let i = can_ma(x)?;
            let Some(rieng) = lay_dung_sai(x, "rieng") else {
                return Err((400, String::from("Thiếu mục rieng.")));
            };
            let ke = xet_thuong(c, luc, i, can_so(x, "phien")?, rieng, x)?;
            Ok((duoc(), ke))
        }
        "/api/tho/phep" => {
            let Some(p) = x.lay(b"phieu").and_then(doc_phieu) else {
                return Err((400, String::from("Cần đúng bốn phiếu.")));
            };
            let y = ghi_phieu(x, [p.minh_an, p.kosalla, p.dieu_am, p.tri_quang])?;
            c.nhan_su(luc, Buoc::Phep(p), Some(&y)).map_err(doi_loi)?;
            Ok((duoc(), String::from(if c.xem_nhan_su().phep_co().is_some() { "Ban quản trị thuận phép chung, đủ bốn phiếu." } else { "Ban quản trị chưa thuận phép chung." })))
        }
        "/api/tho/rut-phep" => {
            let ten = can(x, "nguoi")?;
            let n = tim_nguoi(c, ten)?;
            c.nhan_su(luc, Buoc::RutPhep(Some(n)), Some(&cat(&gon(can(x, "ly_do")?), 600))).map_err(doi_loi)?;
            Ok((duoc(), format!("{ten} rút phép chung.")))
        }
        "/api/tho/phieu" => {
            let i = can_ma(x)?;
            let Some(p) = x.lay(b"phieu").and_then(doc_phieu) else {
                return Err((400, String::from("Cần đúng bốn phiếu.")));
            };
            let y = ghi_phieu(x, [p.minh_an, p.kosalla, p.dieu_am, p.tri_quang])?;
            c.lam(luc, i, Ai::BanQuanTri, Lenh::BoPhieu(can_so(x, "phien")?, p), Some(&y)).map_err(doi_loi)?;
            Ok((duoc(), format!("Ban quản trị bỏ phiếu {}.", loi_nhan(i))))
        }
        "/api/tho/nop" => {
            let i = can_ma(x)?;
            let bai = doc_bai(x, None)?;
            let Some(ngoai) = lay_dung_sai(x, "ngoai") else {
                return Err((400, String::from("Thiếu mục ngoai.")));
            };
            // Lõi chỉ biết là thợ nộp. Ai nộp thì kiểm ở đây: phải đúng người được chia.
            let ten = can(x, "nguoi")?;
            match c.xem(i) {
                Some((_, h)) if !ten.is_empty() && ten_nguoi(c, h) == ten => {}
                Some(_) => return Err((403, String::from("Việc này không chia cho người nộp."))),
                None => return Err((404, String::from("Không tìm thấy việc này."))),
            }
            c.lam(luc, i, Ai::Tho, Lenh::Nop(can_so(x, "phien")?, ngoai), Some(&bai)).map_err(doi_loi)?;
            Ok((duoc(), format!("{ten} nộp {}.", loi_nhan(i))))
        }
        "/api/tho/hong" => {
            let i = can_ma(x)?;
            c.lam(luc, i, Ai::MayChu, Lenh::Hong(can_so(x, "phien")?), Some(&cat(&gon(can(x, "vi")?), 400))).map_err(doi_loi)?;
            Ok((duoc(), format!("Một lần làm hỏng ở {}.", loi_nhan(i))))
        }
        "/api/tho/luot" => {
            // Ngày lấy từ đồng hồ máy chủ. Thợ gửi ngày nào cũng không tính.
            let ten = can(x, "ten")?;
            let cu = so_ngay(&c.xem_nhan_su().ngay);
            match c.xin_luot(luc, &g.ngay, ten) {
                Ok(()) => {}
                Err(TuChoi::Luat) => return Err((429, String::from("Hết lượt hôm nay, hoặc mô hình này chưa được đặt trần."))),
                Err(l) => return Err(doi_loi(l)),
            }
            let ke = match (cu, so_ngay(&g.ngay)) {
                (Some(a), Some(b)) if b > a.saturating_add(1) => format!("Chú ý: ngày nhảy {} ngày so với lượt gọi AI trước.", b - a),
                _ => String::new(),
            };
            Ok((duoc(), ke))
        }
        "/api/tho/xin" => {
            let (Some(n), Some(p)) = (x.lay(b"nguoi").and_then(doc_nguoi), x.lay(b"phieu").and_then(doc_phieu)) else {
                return Err((400, String::from("Cần một người đủ mục và bốn phiếu.")));
            };
            let ke = format!("Ban quản trị xin thêm {}.", n.ten);
            c.nhan_su(luc, Buoc::Xin(n, p), Some(&gon(can(x, "ly_do")?))).map_err(doi_loi)?;
            Ok((duoc(), ke))
        }
        "/api/tho/dem" => Ok((dem::hoi(c, x, g)?, im)),
        "/api/tho/dem-xong" => {
            let (ngay, d, kem, ke) = dem::soat(c, x, g)?;
            c.dem(luc, &ngay, d, kem.as_deref()).map_err(doi_loi)?;
            Ok((duoc(), ke))
        }
        _ => Err((404, String::from("Không có đường này."))),
    }
}

/// Đường của Claude ở máy khác: lấy việc đang chờ nó, và báo kết quả. Nhận hay không vẫn là giám đốc.
fn claude(c: &mut CongTy, duong: &str, x: &Json, g: &Gio) -> Result<Xong, Tu> {
    match duong {
        "/api/claude/lay" => {
            let mut viec = Vec::new();
            let mut i = 0;
            while i < c.so_viec() && viec.len() < MOI_LAN_LAY {
                if let Some(v) = cho_claude(c, i) {
                    viec.push(v);
                }
                i += 1;
            }
            Ok((bo(vec![("viec", Json::Mang(viec))]), String::new()))
        }
        "/api/claude/bao" => {
            let i = can_ma(x)?;
            let (kq, ke) = match can(x, "kq")? {
                "xong" => ("xong", "làm xong"),
                "tra" => ("tra", "trả lại"),
                _ => return Err((400, String::from("Mục kq phải là xong hoặc tra."))),
            };
            let bai = doc_bai(x, Some(kq))?;
            // Chỉ nhận báo cáo cho việc đã đưa. Phiếu giao còn bị nghi thì giám đốc xem trước, Claude không được làm vượt.
            if !doi_claude(c, i) {
                return Err((409, String::from("Việc này không đợi Claude, hoặc đã báo rồi.")));
            }
            c.bao(g.luc.as_str(), i, can_so(x, "phien")?, &bai).map_err(doi_loi)?;
            Ok((duoc(), format!("Claude {ke} {}.", loi_nhan(i))))
        }
        _ => Err((404, String::from("Không có đường này."))),
    }
}

/// Vài việc cũ nhất đang cần thợ, đứng sau việc `sau` nếu có. Thợ lật từng trang, nên việc đang nghỉ không che việc mới.
fn lay_viec(c: &CongTy, x: &Json) -> Result<Json, Tu> {
    let mut i = 0;
    if x.lay(b"sau").is_some() {
        i = match lay_chu(x, "sau").and_then(doc_ma) {
            Some(n) => n.saturating_add(1),
            None => return Err((400, String::from("Mục sau không đúng."))),
        };
    }
    let mut viec = Vec::new();
    while i < c.so_viec() && viec.len() < MOI_LAN_LAY {
        if let Some(v) = cho_tho(c, i) {
            viec.push(v);
        }
        i += 1;
    }
    let mut nguoi = Vec::new();
    for n in &c.xem_nhan_su().ds {
        nguoi.push(bo(vec![("ten", chu(&n.ten)), ("phong", chu(&n.phong)), ("nhom", chu(&n.nhom)), ("viec", chu(&n.viec)), ("lam_bai", Json::DungSai(n.lam_bai))]));
    }
    // Thợ hỏi thử một mô hình thì cũng phải mang theo nguyên tắc, như mọi lần khác.
    let thu = LoiDan::cho("Đang thử xem gọi được không.", "");
    let ns = c.xem_nhan_su();
    let mut hoi = Vec::new();
    if ns.phep_hoi {
        for t in BAN {
            if let Some(l) = loi_dan(c, t, PHEP_CHUNG) {
                hoi.push(l);
            }
        }
    }
    Ok(bo(vec![("viec", Json::Mang(viec)), ("nhan_vien", Json::Mang(nguoi)), ("he_thu", chu(thu.he())), ("phep", Json::DungSai(ns.phep_co().is_some())), ("phep_hoi", Json::Mang(hoi))]))
}

/// Đang làm tới đâu. Chỉ để 3D hiện, không vào sổ.
/// Claude chỉ nói được về việc đang đợi nó, và chỉ dưới tên người được chia việc đó. Việc vừa bị đóng thì còn được gỡ dòng của chính việc đó.
fn buoc(t: &mut Trong, x: &Json, g: &Gio, claude: bool) -> Result<Xong, Tu> {
    let (nguoi, b) = (cat(can(x, "nguoi")?, 80), cat(&gon(can(x, "buoc")?), 80));
    let ma = cat(lay_chu(x, "ma").unwrap_or(""), 20);
    let Some(c) = &t.ct else {
        return Err((503, t.loi.clone()));
    };
    tim_nguoi(c, &nguoi)?;
    if claude {
        let mut duoc = match doc_ma(&ma) {
            Some(k) => match c.xem(k) {
                Some((_, h)) => doi_claude(c, k) && ten_nguoi(c, h) == nguoi,
                None => false,
            },
            None => false,
        };
        for d in &t.dang {
            if b.is_empty() && d.nguoi == nguoi && d.ma == ma {
                duoc = true;
            }
        }
        if !duoc {
            return Err((409, String::from("Việc này không đợi Claude.")));
        }
    }
    let mut i = 0;
    while i < t.dang.len() {
        if t.dang[i].nguoi == nguoi || g.giay.saturating_sub(t.dang[i].tu) > DANG_LAM {
            t.dang.remove(i);
        } else {
            i += 1;
        }
    }
    if !b.is_empty() {
        t.dang.push(Dang { nguoi, ma, buoc: b, tu: g.giay });
    }
    Ok((duoc(), String::new()))
}

fn nhip(t: &mut Trong, x: &Json, g: &Gio, ten_san: Option<&str>) -> Result<Xong, Tu> {
    let ten = match ten_san {
        Some(k) => String::from(k),
        None => cat(&gon(can(x, "ten")?), 40),
    };
    if ten.is_empty() {
        return Err((400, String::from("Thiếu tên máy.")));
    }
    let mut so = Vec::new();
    for k in ["dia_trong", "dia_tong", "ram", "tai"] {
        if let Some(n) = lay_so(x, k) {
            so.push((k, n));
        }
    }
    let m = May { ten, ghi: cat(&gon(lay_chu(x, "ghi").unwrap_or("")), 120), so, luc: g.giay };
    for i in 0..t.may.len() {
        if t.may[i].ten == m.ten {
            t.may[i] = m;
            return Ok((duoc(), String::new()));
        }
    }
    if t.may.len() >= 16 {
        return Err((409, String::from("Nhiều máy quá.")));
    }
    t.may.push(m);
    Ok((duoc(), String::new()))
}

/// Giờ máy từng chạy trước rồi đúng lại thì hẹn cũ nằm tít sau này. Hẹn xa hơn mức đó là hẹn sai, không đợi.
fn con_nghi(giay: u64, hen: u64) -> bool {
    giay < hen && hen - giay <= SAO_LAI
}

/// Điều giám đốc cần biết về sao lưu. Trống là ổn.
fn loi_sao(t: &Trong, g: &Gio) -> String {
    if !t.sao_loi.is_empty() {
        return t.sao_loi.clone();
    }
    match (so_ngay(&t.sao_ngay), so_ngay(&g.ngay)) {
        (Some(a), Some(b)) if a > b => String::from("Bản mới nhất mang ngày chưa tới. Xem lại giờ của máy."),
        (Some(a), Some(b)) if b - a > 1 => format!("Đã {} ngày không có bản mới.", b - a),
        _ => String::new(),
    }
}

fn mot_may(m: &May, g: &Gio) -> Json {
    let tu = g.giay.saturating_sub(m.luc);
    let song = tu <= MAT_TIN;
    let ghi = if song { m.ghi.clone() } else { format!("Không thấy tin từ {} phút trước", tu / 60) };
    let mut ds = vec![("ten", chu(&m.ten)), ("vai", chu("")), ("song", Json::DungSai(song)), ("ghi", chu(&ghi)), ("tu", so(tu))];
    let (mut trong, mut tong) = (0, 0);
    for x in &m.so {
        if x.0 == "dia_trong" {
            trong = x.1;
        }
        if x.0 == "dia_tong" {
            tong = x.1;
        }
        ds.push((x.0, so(x.1)));
    }
    if tong > 0 && trong < tong / 10 {
        ds.push(("lo", Json::DungSai(true)));
    }
    bo(ds)
}

/// Phép chung đang có không, có đang hỏi không, và lời của Ban quản trị lần gần nhất.
fn phep(c: &CongTy) -> Json {
    let ns = c.xem_nhan_su();
    let mut y = Vec::new();
    if let Some((_, l)) = c.ly_do_phep().last() {
        match l {
            Some(l) => {
                for d in l.split('\n') {
                    if !d.trim().is_empty() {
                        y.push(chu(&canh(d.trim())));
                    }
                }
            }
            None => y.push(chu("(đã che)")),
        }
    }
    bo(vec![("con", Json::DungSai(ns.phep_co().is_some())), ("hoi", Json::DungSai(ns.phep_hoi)), ("y", Json::Mang(y)), ("van", chu(PHEP_CHUNG))])
}

fn tinh_trang(t: &Trong, g: &Gio) -> Json {
    let Some(c) = &t.ct else {
        return bo(Vec::new());
    };
    let ns = c.xem_nhan_su();
    let dem = dem_viec(c);
    let mut nguoi = Vec::new();
    for i in 0..ns.ds.len() {
        let n = &ns.ds[i];
        let mut m = vec![("ten", chu(&n.ten)), ("phong", chu(&n.phong)), ("nhom", chu(&n.nhom)), ("viec", chu(&n.viec)), ("lam_bai", Json::DungSai(n.lam_bai))];
        if i < dem.len() {
            m.push(("xong", so(dem[i].0)));
            m.push(("cho", so(dem[i].1)));
        }
        for d in &t.dang {
            let tu = g.giay.saturating_sub(d.tu);
            if d.nguoi == n.ten && tu <= DANG_LAM {
                m.push(("dang", bo(vec![("ma", chu(&d.ma)), ("buoc", chu(&d.buoc)), ("tu", so(tu))])));
            }
        }
        nguoi.push(bo(m));
    }
    let mut may = Vec::new();
    for m in &t.may {
        may.push(mot_may(m, g));
    }
    let mut xin = Vec::new();
    for i in 0..ns.xin.len() {
        if ns.xin[i].dong_y.is_none() {
            let n = &ns.xin[i].nguoi;
            let vi = match c.ly_do_xin().get(i) {
                Some((_, Some(l))) => canh(l),
                _ => String::from("(đã che)"),
            };
            xin.push(bo(vec![("ma", chu(&i.to_string())), ("noi", chu(&format!("Thêm {}, phòng {}: {} Lý do: {vi}", n.ten, n.phong, canh(&n.viec))))]));
        }
    }
    let mut mo_hinh = Vec::new();
    for m in &ns.mo_hinh {
        mo_hinh.push(bo(vec![("ten", chu(&m.ten)), ("tran", so(m.tran as u64)), ("dung", so(m.da_dung(&ns.ngay) as u64))]));
    }
    let hai = |ten: &str| {
        for m in &ns.mo_hinh {
            if m.ten == ten {
                return (m.da_dung(&ns.ngay) as u64, m.tran as u64);
            }
        }
        (0, 0)
    };
    let (opus, gemini, nha) = (hai("opus"), hai("gemini"), hai("nha"));
    let mut mo_coi = Vec::new();
    for x in c.mo_coi() {
        if let Some(l) = &x.1 {
            mo_coi.push(bo(vec![("khoi", so(x.0)), ("chu", chu(l))]));
        }
    }
    let mut ke = Vec::new();
    for k in &t.ke {
        ke.push(chu(k));
    }
    let mut dang = Vec::new();
    for d in &t.dang {
        if g.giay.saturating_sub(d.tu) <= DANG_LAM {
            dang.push(d.ma.clone());
        }
    }
    // Việc đang chờ thì cũ đứng trước, ai tới trước làm trước.
    let cu_truoc = |trang: &str| {
        let mut ds = theo_trang(c, trang, MOI_BANG, &dang);
        ds.reverse();
        ds
    };
    let mut cho = cu_truoc("cho-phieu");
    cho.extend(cu_truoc("moi"));
    bo(vec![
        ("nhan_vien", Json::Mang(nguoi)),
        ("may", Json::Mang(may)),
        ("duyet", Json::Mang(cu_truoc("cho-giam-doc"))),
        ("claude", Json::Mang(cu_truoc("cho-claude"))),
        ("cho", Json::Mang(cho)),
        ("chua_thuan", Json::Mang(cu_truoc("chua-thuan"))),
        ("dung", Json::Mang(cu_truoc("dung"))),
        ("da_bo", Json::Mang(theo_trang(c, "da-bo", 10, &dang))),
        ("xong", Json::Mang(theo_trang(c, "xong", 10, &dang))),
        ("so_xong", so(dem_xong(c))),
        ("chua_chia", chua_chia(c)),
        ("xin", Json::Mang(xin)),
        ("nguyen_tac", chu(&format!("{}\n\n# Phần Gốc của sách trắng\n{}\n\n{}", nguyen_tac::doc_nguyen_tac(), nguyen_tac::doc_phan_goc(), nguyen_tac::doc_bo_sung()))),
        ("ky_cuong", dem::ky_cuong(c)),
        ("chuoi", bo(vec![("nguyen", Json::DungSai(t.dut.is_none())), ("dut", so(t.dut.unwrap_or(0))), ("khoi", so(c.so_khoi())), ("duyet", dem::duyet_cuoi(c))])),
        ("sao_luu", bo(vec![("ngay", chu(&t.sao_ngay)), ("loi", chu(&loi_sao(t, g)))])),
        ("luot", bo(vec![("opus", so(opus.0)), ("tran", so(opus.1)), ("nha", so(nha.0)), ("gemini", so(gemini.0)), ("tran_gemini", so(gemini.1))])),
        ("mo_hinh", Json::Mang(mo_hinh)),
        ("phep", phep(c)),
        ("ngay", chu(&ns.ngay)),
        ("hom_nay", chu(&g.ngay)),
        ("can_ngay", Json::DungSai(t.can_ngay)),
        ("da_lap", Json::DungSai(!ns.ds.is_empty())),
        ("mo_coi", Json::Mang(mo_coi)),
        ("ke", Json::Mang(ke)),
    ])
}

/// Mã vé vào suy từ mã của giám đốc. Đổi mã là mọi vé cũ hết hiệu lực.
pub fn lam_ve(ma: &str) -> String {
    let b = chu_hex(&bam(format!("ve-vao-cong-ty|{ma}").as_bytes()));
    String::from_utf8(b).unwrap_or_default()
}

pub fn doc_than(b: &[u8]) -> Option<Json> {
    if b.is_empty() {
        return Some(Json::Bo(Vec::new()));
    }
    match doc(b) {
        Some(Json::Bo(x)) => Some(Json::Bo(x)),
        _ => None,
    }
}