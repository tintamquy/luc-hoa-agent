//! Nhân viên, đơn xin thêm người, phép chung, và trần lượt gọi AI mỗi ngày.
//!
//! Số người và số lượt đi qua `luat::Doi` và `luat::Luot`, hai kiểu đã chứng minh là không vượt trần.
//! Mọi thay đổi là một khối "nhan-su" trong sổ, không che được.

use crate::su_kien::{chu, doc_phieu, dung_sai, lay_chu, lay_so, so, viet_phieu};
use chuoi::json::Json;
use luat::{Doi, Luot, Phep};
use nguyen_tac::{Phieu, duoc_lam};

/// Ban quản trị. Bỏ phiếu thì không tự làm việc mình xét.
pub const BAN: [&str; 4] = ["Minh An", "Kosalla", "Diệu Âm", "Trí Quang"];
/// Người soát bài, cũng không tự làm việc mình soát.
const SOAT: &str = "Chánh Trực";
/// Ngày chỉ được tự nhảy tới chừng này. Xa hơn thì coi là đồng hồ sai, chờ giám đốc xác nhận.
const NGAY_NHAY_XA_NHAT: u32 = 7;
/// Trần đặt được cao nhất cho một mô hình trong một ngày.
const TRAN_CAO_NHAT: u32 = 10_000;
/// Số mô hình nhiều nhất có trần riêng.
const MO_HINH_NHIEU_NHAT: usize = 64;
const TEN_DAI_NHAT: usize = 80;
const VIEC_DAI_NHAT: usize = 1_200;

#[derive(Clone)]
pub struct Nguoi {
    pub ten: String,
    pub phong: String,
    pub nhom: String,
    pub viec: String,
    /// Được nhận việc hay không. Người soát bài và Ban quản trị thì không.
    pub lam_bai: bool,
}

pub struct Xin {
    pub nguoi: Nguoi,
    pub phieu: Phieu,
    /// Trống là giám đốc chưa trả lời.
    pub dong_y: Option<bool>,
}

pub struct MoHinh {
    pub ten: String,
    pub tran: u32,
    /// Số lượt đã dùng thật của từng ngày. Không bao giờ giảm, nên hạ trần rồi nâng hay quay lại ngày cũ đều không được thêm lượt.
    theo_ngay: Vec<(String, u32)>,
    luot: Luot,
}

impl MoHinh {
    pub fn da_dung(&self, ngay: &str) -> u32 {
        for x in &self.theo_ngay {
            if x.0 == ngay {
                return x.1;
            }
        }
        0
    }

    fn cong_mot(&mut self, ngay: &str) {
        for x in &mut self.theo_ngay {
            if x.0 == ngay {
                x.1 = x.1.saturating_add(1);
                return;
            }
        }
        self.theo_ngay.push((String::from(ngay), 1));
    }
}

pub struct NhanSu {
    pub ds: Vec<Nguoi>,
    pub xin: Vec<Xin>,
    pub mo_hinh: Vec<MoHinh>,
    /// Ngày đang đếm lượt. Sổ mới thì giám đốc phải xác nhận ngày trước lượt đầu tiên. Đồng hồ máy có lùi thì ngày này cũng không lùi, nên không ai được thêm lượt nhờ chỉnh giờ.
    pub ngay: String,
    /// Giám đốc đã bảo hỏi Ban quản trị về phép chung, bốn người chưa bỏ phiếu.
    pub phep_hoi: bool,
    phep: Phep,
    doi: Option<Doi>,
}

pub enum Buoc {
    /// Lập công ty, chỉ một lần.
    Lap(Vec<Nguoi>),
    Xin(Nguoi, Phieu),
    Duyet(u64, bool),
    Tran(String, u32),
    Luot(String, String),
    /// Giám đốc xác nhận ngày, khi đồng hồ máy từng nhảy sai hoặc công ty nghỉ lâu.
    Ngay(String),
    /// Giám đốc bảo hỏi Ban quản trị về phép chung.
    HoiPhep,
    /// Bốn người bỏ phiếu cho phép chung. Thiếu một người thì phép đang có cũng hết.
    Phep(Phieu),
    /// Rút phép chung. Trống là giám đốc, có số là một người trong Ban quản trị.
    RutPhep(Option<u64>),
}

impl Buoc {
    /// Bước phải kèm lý do bằng chữ.
    pub fn can_ly_do(&self) -> bool {
        matches!(self, Buoc::Xin(..) | Buoc::Phep(_) | Buoc::RutPhep(Some(_)))
    }
}

fn nhuan(nam: u32) -> bool {
    nam % 4 == 0 && (nam % 100 != 0 || nam % 400 == 0)
}

fn so_ngay_cua_thang(thang: u32, nam: u32) -> u32 {
    match thang {
        4 | 6 | 9 | 11 => 30,
        2 => {
            if nhuan(nam) {
                29
            } else {
                28
            }
        }
        _ => 31,
    }
}

/// Đổi `NNNN-TT-NN` thành số ngày, để đo khoảng cách. `None` là ngày không có thật.
pub fn so_ngay(c: &str) -> Option<u32> {
    let b = c.as_bytes();
    if b.len() != 10 {
        return None;
    }
    for i in 0..b.len() {
        let gach = i == 4 || i == 7;
        if gach != (b[i] == b'-') || (!gach && !b[i].is_ascii_digit()) {
            return None;
        }
    }
    let nam: u32 = c.get(0..4)?.parse().ok()?;
    let thang: u32 = c.get(5..7)?.parse().ok()?;
    let ngay: u32 = c.get(8..10)?.parse().ok()?;
    if nam < 1 || nam > 9999 || thang < 1 || thang > 12 || ngay < 1 || ngay > so_ngay_cua_thang(thang, nam) {
        return None;
    }
    let truoc = nam - 1;
    let mut tong = (truoc * 365 + truoc / 4 + truoc / 400).saturating_sub(truoc / 100).saturating_add(ngay);
    for t in 1..thang {
        tong = tong.saturating_add(so_ngay_cua_thang(t, nam));
    }
    Some(tong)
}

/// Hôm trước của một ngày có thật.
pub fn ngay_truoc(c: &str) -> Option<String> {
    so_ngay(c)?;
    let nam: u32 = c.get(0..4)?.parse().ok()?;
    let thang: u32 = c.get(5..7)?.parse().ok()?;
    let ngay: u32 = c.get(8..10)?.parse().ok()?;
    let (n, t, d) = if ngay > 1 {
        (nam, thang, ngay - 1)
    } else if thang > 1 {
        (nam, thang - 1, so_ngay_cua_thang(thang - 1, nam))
    } else {
        (nam.saturating_sub(1), 12, 31)
    };
    Some(format!("{n:04}-{t:02}-{d:02}"))
}

/// Ký tự không nhìn thấy, hoặc làm chữ hiện khác đi.
fn an(c: char) -> bool {
    c.is_control()
        || (c.is_whitespace() && c != ' ')
        || matches!(c, '\u{AD}' | '\u{300}'..='\u{36F}' | '\u{115F}' | '\u{1160}' | '\u{180B}'..='\u{180F}' | '\u{200B}'..='\u{200F}' | '\u{2028}'..='\u{202E}' | '\u{2060}'..='\u{206F}' | '\u{2800}' | '\u{3164}' | '\u{FE00}'..='\u{FE0F}' | '\u{FEFF}' | '\u{FFA0}' | '\u{E0000}'..='\u{E01EF}')
}

fn vua(c: &str, dai: usize) -> bool {
    if c.trim().is_empty() || c.trim().len() != c.len() || c.len() > dai {
        return false;
    }
    for x in c.chars() {
        if an(x) {
            return false;
        }
    }
    true
}

/// Khung của tên: chữ thường, bỏ dấu, bỏ dấu cách, gộp những chữ dễ nhìn lầm (i, l, 1; o, 0; rn, m; vv, w).
/// Hai tên cùng khung thì người duyệt khó phân biệt, nên coi là trùng.
/// `None` là tên có ký tự ngoài chữ cái tiếng Việt dựng sẵn, chữ số và một dấu cách thường giữa hai từ.
fn khung(ten: &str) -> Option<String> {
    let thuong = ten.to_lowercase();
    // Vài ký hiệu lạ đổi sang chữ thường thì thành chữ cái La-tinh và ngắn đi. Chữ tiếng Việt thì không đổi độ dài.
    if thuong.is_empty() || thuong.len() != ten.len() {
        return None;
    }
    let mut ra = String::new();
    let mut truoc = ' ';
    for c in thuong.chars() {
        let g = match c {
            'à' | 'á' | 'ả' | 'ã' | 'ạ' | 'ă' | 'ằ' | 'ắ' | 'ẳ' | 'ẵ' | 'ặ' | 'â' | 'ầ' | 'ấ' | 'ẩ' | 'ẫ' | 'ậ' => 'a',
            'đ' => 'd',
            'è' | 'é' | 'ẻ' | 'ẽ' | 'ẹ' | 'ê' | 'ề' | 'ế' | 'ể' | 'ễ' | 'ệ' => 'e',
            'i' | '1' | 'ì' | 'í' | 'ỉ' | 'ĩ' | 'ị' => 'l',
            '0' | 'ò' | 'ó' | 'ỏ' | 'õ' | 'ọ' | 'ô' | 'ồ' | 'ố' | 'ổ' | 'ỗ' | 'ộ' | 'ơ' | 'ờ' | 'ớ' | 'ở' | 'ỡ' | 'ợ' => 'o',
            'ù' | 'ú' | 'ủ' | 'ũ' | 'ụ' | 'ư' | 'ừ' | 'ứ' | 'ử' | 'ữ' | 'ự' => 'u',
            'ỳ' | 'ý' | 'ỷ' | 'ỹ' | 'ỵ' => 'y',
            ' ' if truoc != ' ' => ' ',
            _ if c.is_ascii_alphanumeric() => c,
            _ => return None,
        };
        if g != ' ' {
            ra.push(g);
        }
        truoc = c;
    }
    if truoc == ' ' { None } else { Some(ra.replace("rn", "m").replace("vv", "w")) }
}

fn giong(a: &str, b: &str) -> bool {
    match (khung(a), khung(b)) {
        (Some(a), Some(b)) => a == b,
        _ => false,
    }
}

/// Ban quản trị và người soát không nhận việc.
fn chi_xet(ten: &str) -> bool {
    for b in BAN {
        if giong(b, ten) {
            return true;
        }
    }
    giong(SOAT, ten)
}

/// Tên mô hình chỉ gồm chữ không dấu, số và vài dấu nối.
fn ten_mo_hinh(ten: &str) -> bool {
    for c in ten.chars() {
        if !c.is_ascii_alphanumeric() && !matches!(c, '-' | '_' | '.' | ':' | '/') {
            return false;
        }
    }
    vua(ten, TEN_DAI_NHAT)
}

fn nguoi_hop(n: &Nguoi) -> bool {
    khung(&n.ten).is_some()
        && vua(&n.ten, TEN_DAI_NHAT)
        && vua(&n.phong, TEN_DAI_NHAT)
        && vua(&n.nhom, TEN_DAI_NHAT)
        && vua(&n.viec, VIEC_DAI_NHAT)
        && !(n.lam_bai && chi_xet(&n.ten))
}

fn co_ten(ds: &[Nguoi], ten: &str) -> bool {
    for n in ds {
        if giong(&n.ten, ten) {
            return true;
        }
    }
    false
}

/// Đổi trần giữa ngày thì số lượt đã dùng vẫn tính.
fn doi_tran(da_dung: u32, tran: u32) -> Luot {
    let mut l = Luot::dau_ngay(tran);
    for _ in 0..da_dung {
        match l.xin() {
            Some(moi) => l = moi,
            None => return l,
        }
    }
    l
}

impl NhanSu {
    pub fn moi() -> NhanSu {
        NhanSu { ds: Vec::new(), xin: Vec::new(), mo_hinh: Vec::new(), ngay: String::from("0000-00-00"), phep_hoi: false, phep: Phep::khong(), doi: None }
    }

    pub fn nhan_viec_duoc(&self, i: u64) -> bool {
        match usize::try_from(i) {
            Ok(i) => i < self.ds.len() && self.ds[i].lam_bai,
            Err(_) => false,
        }
    }

    /// Bốn lá phiếu của phép chung đang có hiệu lực.
    pub fn phep_co(&self) -> Option<Phieu> {
        self.phep.dang_co()
    }

    fn trong_ban(&self, i: u64) -> bool {
        let Ok(i) = usize::try_from(i) else {
            return false;
        };
        match self.ds.get(i) {
            Some(n) => {
                for b in BAN {
                    if n.ten == b {
                        return true;
                    }
                }
                false
            }
            None => false,
        }
    }

    /// Ngày này có thật, không lùi và không nhảy quá xa so với ngày đang đếm.
    pub fn ngay_hop(&self, ngay: &str) -> bool {
        let Some(moi) = so_ngay(ngay) else {
            return false;
        };
        match so_ngay(&self.ngay) {
            Some(cu) => moi >= cu && moi <= cu.saturating_add(NGAY_NHAY_XA_NHAT),
            None => false,
        }
    }

    /// Đơn xin vướng ở cái tên: có ký tự lạ, hoặc quá giống một tên đã có.
    pub fn vuong_ten(&self, b: &Buoc) -> bool {
        match b {
            Buoc::Xin(n, _) => khung(&n.ten).is_none() || co_ten(&self.ds, &n.ten),
            _ => false,
        }
    }

    fn tim_mo_hinh(&self, ten: &str) -> Option<usize> {
        for i in 0..self.mo_hinh.len() {
            if self.mo_hinh[i].ten == ten {
                return Some(i);
            }
        }
        None
    }

    /// Xét một bước. Không đổi gì.
    pub fn duoc(&self, b: &Buoc) -> bool {
        match b {
            Buoc::Lap(ds) => {
                if !self.ds.is_empty() || ds.len() > 40 {
                    return false;
                }
                for i in 0..ds.len() {
                    if !nguoi_hop(&ds[i]) || co_ten(&ds[..i], &ds[i].ten) {
                        return false;
                    }
                }
                for b in BAN {
                    let mut co = false;
                    for n in ds {
                        co = co || n.ten == b;
                    }
                    if !co {
                        return false;
                    }
                }
                true
            }
            Buoc::Xin(n, phieu) => {
                // Mỗi lúc chỉ một đơn chờ giám đốc.
                for x in &self.xin {
                    if x.dong_y.is_none() {
                        return false;
                    }
                }
                let con_cho = match self.doi {
                    Some(d) => d.so() < 40,
                    None => false,
                };
                con_cho && duoc_lam(*phieu) && nguoi_hop(n) && !co_ten(&self.ds, &n.ten)
            }
            Buoc::Duyet(i, _) => match usize::try_from(*i) {
                Ok(i) => i < self.xin.len() && self.xin[i].dong_y.is_none(),
                Err(_) => false,
            },
            Buoc::Tran(ten, tran) => {
                ten_mo_hinh(ten)
                    && *tran <= TRAN_CAO_NHAT
                    && (self.tim_mo_hinh(ten).is_some() || self.mo_hinh.len() < MO_HINH_NHIEU_NHAT)
            }
            Buoc::Luot(ngay, ten) => {
                if !self.ngay_hop(ngay) {
                    return false;
                }
                let Some(i) = self.tim_mo_hinh(ten) else {
                    return false;
                };
                let m = &self.mo_hinh[i];
                let luot = if *ngay == self.ngay { m.luot } else { doi_tran(m.da_dung(ngay), m.tran) };
                luot.xin().is_some()
            }
            Buoc::Ngay(ngay) => so_ngay(ngay).is_some() && *ngay != self.ngay,
            Buoc::HoiPhep => !self.ds.is_empty() && !self.phep_hoi,
            Buoc::Phep(_) => self.phep_hoi,
            Buoc::RutPhep(ai) => {
                let dung = match ai {
                    Some(i) => self.trong_ban(*i),
                    None => true,
                };
                dung && (self.phep_hoi || self.phep_co().is_some())
            }
        }
    }

    fn sang_ngay(&mut self, ngay: String) {
        for m in &mut self.mo_hinh {
            m.luot = doi_tran(m.da_dung(&ngay), m.tran);
        }
        self.ngay = ngay;
    }

    /// Làm một bước. `false` là luật không cho, và không có gì đổi.
    pub fn lam(&mut self, b: Buoc) -> bool {
        if !self.duoc(&b) {
            return false;
        }
        match b {
            Buoc::Lap(ds) => {
                let Some(doi) = u8::try_from(ds.len()).ok().and_then(Doi::tu) else {
                    return false;
                };
                self.doi = Some(doi);
                self.ds = ds;
            }
            Buoc::Xin(nguoi, phieu) => self.xin.push(Xin { nguoi, phieu, dong_y: None }),
            Buoc::Duyet(i, dong_y) => {
                let Ok(i) = usize::try_from(i) else {
                    return false;
                };
                if dong_y {
                    let Some(doi) = self.doi.and_then(|d| d.them(self.xin[i].phieu, dong_y)) else {
                        return false;
                    };
                    self.doi = Some(doi);
                    self.ds.push(self.xin[i].nguoi.clone());
                }
                self.xin[i].dong_y = Some(dong_y);
            }
            Buoc::Tran(ten, tran) => match self.tim_mo_hinh(&ten) {
                Some(i) => {
                    let da_dung = self.mo_hinh[i].da_dung(&self.ngay);
                    self.mo_hinh[i].luot = doi_tran(da_dung, tran);
                    self.mo_hinh[i].tran = tran;
                }
                None => self.mo_hinh.push(MoHinh { ten, tran, theo_ngay: Vec::new(), luot: Luot::dau_ngay(tran) }),
            },
            Buoc::Luot(ngay, ten) => {
                let Some(i) = self.tim_mo_hinh(&ten) else {
                    return false;
                };
                if ngay != self.ngay {
                    self.sang_ngay(ngay);
                }
                match self.mo_hinh[i].luot.xin() {
                    Some(moi) => self.mo_hinh[i].luot = moi,
                    None => return false,
                }
                self.mo_hinh[i].cong_mot(&self.ngay);
            }
            Buoc::Ngay(ngay) => self.sang_ngay(ngay),
            Buoc::HoiPhep => self.phep_hoi = true,
            Buoc::Phep(phieu) => {
                self.phep = Phep::bo_phieu(phieu);
                self.phep_hoi = false;
            }
            Buoc::RutPhep(_) => {
                self.phep = Phep::khong();
                self.phep_hoi = false;
            }
        }
        true
    }
}

fn viet_nguoi(n: &Nguoi) -> Json {
    let mut ds = Vec::new();
    ds.push((b"ten".to_vec(), chu(&n.ten)));
    ds.push((b"phong".to_vec(), chu(&n.phong)));
    ds.push((b"nhom".to_vec(), chu(&n.nhom)));
    ds.push((b"viec".to_vec(), chu(&n.viec)));
    ds.push((b"lam_bai".to_vec(), Json::DungSai(n.lam_bai)));
    Json::Bo(ds)
}

pub fn doc_nguoi(x: &Json) -> Option<Nguoi> {
    Some(Nguoi {
        ten: String::from(lay_chu(x, "ten")?),
        phong: String::from(lay_chu(x, "phong")?),
        nhom: String::from(lay_chu(x, "nhom")?),
        viec: String::from(lay_chu(x, "viec")?),
        lam_bai: dung_sai(x.lay(b"lam_bai")?)?,
    })
}

pub fn doc_ds_nguoi(x: &Json) -> Option<Vec<Nguoi>> {
    let Json::Mang(ds) = x else {
        return None;
    };
    let mut ra = Vec::new();
    for n in ds {
        ra.push(doc_nguoi(n)?);
    }
    Some(ra)
}

/// `chu_khoi` là khối chứa lý do, chỉ đơn xin mới có.
pub fn viet_buoc(b: &Buoc, chu_khoi: Option<u64>) -> Json {
    let mut ds: Vec<(Vec<u8>, Json)> = Vec::new();
    let mut them = |khoa: &str, x: Json| ds.push((khoa.as_bytes().to_vec(), x));
    match b {
        Buoc::Lap(nguoi) => {
            them("ai", chu("giam-doc"));
            them("lenh", chu("lap"));
            let mut m = Vec::new();
            for n in nguoi {
                m.push(viet_nguoi(n));
            }
            them("nguoi", Json::Mang(m));
        }
        Buoc::Xin(n, phieu) => {
            them("ai", chu("ban"));
            them("lenh", chu("xin"));
            them("nguoi", viet_nguoi(n));
            them("phieu", viet_phieu(*phieu));
        }
        Buoc::Duyet(i, dong_y) => {
            them("ai", chu("giam-doc"));
            them("lenh", chu("duyet"));
            them("xin", so(*i));
            them("dong_y", Json::DungSai(*dong_y));
        }
        Buoc::Tran(ten, tran) => {
            them("ai", chu("giam-doc"));
            them("lenh", chu("tran"));
            them("ten", chu(ten));
            them("tran", so(*tran as u64));
        }
        Buoc::Luot(ngay, ten) => {
            them("ai", chu("may"));
            them("lenh", chu("luot"));
            them("ngay", chu(ngay));
            them("ten", chu(ten));
        }
        Buoc::Ngay(ngay) => {
            them("ai", chu("giam-doc"));
            them("lenh", chu("ngay"));
            them("ngay", chu(ngay));
        }
        Buoc::HoiPhep => {
            them("ai", chu("giam-doc"));
            them("lenh", chu("hoi-phep"));
        }
        Buoc::Phep(phieu) => {
            them("ai", chu("ban"));
            them("lenh", chu("phep"));
            them("phieu", viet_phieu(*phieu));
        }
        Buoc::RutPhep(nguoi) => {
            them("ai", chu(if nguoi.is_some() { "ban" } else { "giam-doc" }));
            them("lenh", chu("rut-phep"));
            if let Some(n) = nguoi {
                them("nguoi", so(*n));
            }
        }
    }
    if let Some(k) = chu_khoi {
        them("chu", so(k));
    }
    Json::Bo(ds)
}

/// Người ra lệnh ghi trong sổ phải đúng là người được phép, không thì coi như dòng trái luật.
pub fn doc_buoc(x: &Json) -> Option<(Buoc, Option<u64>)> {
    let (ai, ten) = (lay_chu(x, "ai")?, lay_chu(x, "lenh")?);
    let chu_khoi = match x.lay(b"chu") {
        Some(_) => Some(lay_so(x, "chu")?),
        None => None,
    };
    let (can, b) = if ten == "lap" {
        ("giam-doc", Buoc::Lap(doc_ds_nguoi(x.lay(b"nguoi")?)?))
    } else if ten == "xin" {
        ("ban", Buoc::Xin(doc_nguoi(x.lay(b"nguoi")?)?, doc_phieu(x.lay(b"phieu")?)?))
    } else if ten == "duyet" {
        ("giam-doc", Buoc::Duyet(lay_so(x, "xin")?, dung_sai(x.lay(b"dong_y")?)?))
    } else if ten == "tran" {
        ("giam-doc", Buoc::Tran(String::from(lay_chu(x, "ten")?), u32::try_from(lay_so(x, "tran")?).ok()?))
    } else if ten == "luot" {
        ("may", Buoc::Luot(String::from(lay_chu(x, "ngay")?), String::from(lay_chu(x, "ten")?)))
    } else if ten == "ngay" {
        ("giam-doc", Buoc::Ngay(String::from(lay_chu(x, "ngay")?)))
    } else if ten == "hoi-phep" {
        ("giam-doc", Buoc::HoiPhep)
    } else if ten == "phep" {
        ("ban", Buoc::Phep(doc_phieu(x.lay(b"phieu")?)?))
    } else if ten == "rut-phep" {
        match x.lay(b"nguoi") {
            Some(_) => ("ban", Buoc::RutPhep(Some(lay_so(x, "nguoi")?))),
            None => ("giam-doc", Buoc::RutPhep(None)),
        }
    } else {
        return None;
    };
    if ai != can {
        return None;
    }
    Some((b, chu_khoi))
}
