//! Cả công ty: sổ nhật ký trên đĩa và bảng việc trong bộ nhớ.
//!
//! Sổ là gốc, bảng chỉ là bản dựng lại từ sổ. Thứ tự luôn là: xét luật, ghi sổ xuống đĩa, rồi mới đổi bảng.
//! Ghi hỏng thì bảng không đổi. Dòng nào trong sổ trái luật thì từ chối mở, chứ không bỏ qua.

pub mod hang_ngay;
pub mod nhan_su;
pub mod su_kien;

use crate::hang_ngay::{DIEU, Dem, MotDem, NHAC_NHIEU_NHAT, doc_dem, so_thuan, viet_dem};
use crate::nhan_su::{Buoc, NhanSu, doc_buoc, so_ngay, viet_buoc};
use crate::su_kien::{SuKien, doc_su_kien, lay_chu, lay_so, viet_su_kien};
use bang::Bang;
use chuoi::json::{Json, doc};
use luat::{Ai, Lenh, Trang, Viec};
use so_dia::{CHU, HANG_NGAY, Loi, NHAN_SU, So, VIEC};
use std::fs::File;
use std::io::Read;

/// Đề bài của giám đốc dài từ 6 tới 600 chữ cái.
const DE_IT_NHAT: usize = 6;
const DE_NHIEU_NHAT: usize = 600;
/// Một bài nộp không dài quá thế này, tính bằng byte.
const BAI_NHIEU_NHAT: usize = 400_000;
/// Tên việc và lý do xin người, tính bằng chữ cái.
const TEN_NHIEU_NHAT: usize = 120;
const LY_DO_NHIEU_NHAT: usize = 1_000;
/// Lời của cả bốn người về phép chung.
const LY_DO_PHEP: usize = 4_000;
/// Nhớ sẵn chừng này dòng nhật ký gần nhất. Dòng cũ hơn vẫn nằm trong sổ.
const NHAT_KY: usize = 600;
/// Việc hằng ngày chỉ làm cho mấy ngày gần đây.
const TRE_NHAT: u32 = 8;

/// Việc đầu tiên là `V-0001`.
pub fn ma_viec(i: usize) -> String {
    format!("V-{:04}", i.saturating_add(1))
}

pub enum Muoi {
    /// Lấy ngẫu nhiên từ hệ điều hành.
    May,
    /// Đếm lên, chỉ để thử.
    Thu(u64),
}

impl Muoi {
    fn moi(&mut self) -> Result<String, Loi> {
        match self {
            Muoi::Thu(n) => {
                *n = n.wrapping_add(1);
                Ok(format!("{:032x}", *n))
            }
            Muoi::May => {
                let mut b = [0u8; 16];
                let doc = |b: &mut [u8]| File::open("/dev/urandom")?.read_exact(b);
                doc(&mut b).map_err(|l: std::io::Error| Loi::Dia(l.to_string()))?;
                let mut ra = String::new();
                for x in b {
                    ra.push_str(&format!("{x:02x}"));
                }
                Ok(ra)
            }
        }
    }
}

/// Chữ đi kèm một việc, xếp theo thứ tự ghi.
pub struct Kem {
    pub khoi: u64,
    pub ai: Ai,
    /// Trống là đã bị che.
    pub chu: Option<String>,
}

pub struct HoSo {
    pub kem: Vec<Kem>,
    /// Đã có lúc được giám đốc nhận. Bỏ việc sau đó thì dấu này vẫn còn.
    pub da_tung_xong: bool,
    /// Số thứ tự của nhân viên nhận việc.
    pub nguoi: Option<usize>,
    /// Phiên gần nhất mà Claude ở máy khác đã báo kết quả.
    pub bao: Option<u64>,
    /// Ngày nhân viên nộp bài gần nhất. Trống là chưa nộp.
    pub ngay_nop: String,
}

pub struct CongTy {
    so: So,
    muoi: Muoi,
    bang: Bang,
    ho_so: Vec<HoSo>,
    nhan_su: NhanSu,
    /// Lý do của từng đơn xin thêm người, cùng thứ tự với đơn.
    ly_do_xin: ChoNhan,
    /// Lời của Ban quản trị mỗi lần bỏ phiếu hay rút phép chung, cũ trước mới sau.
    ly_do_phep: ChoNhan,
    /// Chữ đã nằm trong sổ mà không thuộc việc nào, vì mất điện đúng giữa hai khối. Phải xem được và che được.
    mo_coi: ChoNhan,
    /// Việc hằng ngày đã làm, cũ trước mới sau.
    dem: Vec<MotDem>,
    /// Ngày, và một dòng kể việc gì vừa xảy ra. Chỉ có tên người và mã việc, không có nội dung.
    nhat_ky: Vec<(String, String)>,
}

pub enum TuChoi {
    /// Luật không cho, hoặc không có việc này.
    Luat,
    /// Chữ quá ngắn, quá dài hoặc trống.
    Chu,
    /// Ngày trên máy không có thật hoặc nhảy quá xa. Khác với hết lượt, nên phải báo riêng.
    Ngay,
    /// Tên có ký tự lạ, hoặc quá giống một tên đã có.
    Ten,
    So(Loi),
}

impl TuChoi {
    pub fn noi(&self) -> String {
        match self {
            TuChoi::Luat => String::from("Luật không cho làm bước này."),
            TuChoi::Chu => String::from("Chữ trống, quá ngắn hoặc quá dài."),
            TuChoi::Ngay => String::from("Chưa có ngày, hoặc ngày trên máy có vẻ sai. Giám đốc xác nhận ngày rồi mới gọi AI tiếp."),
            TuChoi::Ten => String::from("Tên này quá giống một người đã có, hoặc có ký tự lạ. Đổi tên khác, ví dụ thêm họ."),
            TuChoi::So(l) => l.noi(),
        }
    }
}

fn can_chu(lenh: Lenh) -> bool {
    matches!(lenh, Lenh::Sua(_) | Lenh::XinRieng(_))
}

/// Chữ đã đọc từ sổ nhưng chưa có dòng "viec" nào nhận.
pub type ChoNhan = Vec<(u64, Option<String>)>;

fn lay_cho_nhan(cho: &mut ChoNhan, khoi: u64) -> Option<Option<String>> {
    let mut i = cho.len();
    while i > 0 {
        i -= 1;
        if cho[i].0 == khoi {
            return Some(cho.remove(i).1);
        }
    }
    None
}

impl CongTy {
    pub fn mo(duong: &str, khoi_dau: &[u8], luc: &str, mut muoi: Muoi) -> Result<CongTy, Loi> {
        let m = muoi.moi()?;
        let mut so = So::mo(duong, khoi_dau, luc, &m)?;
        let b = so.doc()?;
        let mut ra = CongTy { so, muoi, bang: Bang::moi(), ho_so: Vec::new(), mo_coi: Vec::new(), nhan_su: NhanSu::moi(), ly_do_xin: Vec::new(), ly_do_phep: Vec::new(), dem: Vec::new(), nhat_ky: Vec::new() };
        let mut cho: ChoNhan = Vec::new();
        let (mut dau, mut khoi) = (0, 0u64);
        while dau < b.len() {
            let mut cuoi = dau;
            while cuoi < b.len() && b[cuoi] != b'\n' {
                cuoi += 1;
            }
            if ra.dung_lai(&b[dau..cuoi], khoi, &mut cho).is_none() {
                return Err(Loi::TraiLuat(khoi));
            }
            khoi = khoi.saturating_add(1);
            dau = cuoi + 1;
        }
        ra.mo_coi = cho;
        Ok(ra)
    }

    /// Làm lại một dòng của sổ. `None` là dòng trái luật.
    fn dung_lai(&mut self, dong: &[u8], khoi: u64, cho: &mut ChoNhan) -> Option<()> {
        let x = doc(dong)?;
        let Json::Chu(loai) = x.lay(b"loai")? else {
            return None;
        };
        let noi = x.lay(b"noi")?;
        let luc = lay_chu(&x, "luc")?;
        if loai.as_slice() == CHU.as_bytes() {
            let chu = match noi {
                Json::Chu(c) => Some(String::from_utf8(c.clone()).ok()?),
                Json::Rong => None,
                _ => return None,
            };
            cho.push((khoi, chu));
            return Some(());
        }
        if loai.as_slice() == NHAN_SU.as_bytes() {
            let (b, chu) = doc_buoc(noi)?;
            if b.can_ly_do() != chu.is_some() {
                return None;
            }
            let kem = match chu {
                Some(n) => Some((n, lay_cho_nhan(cho, n)?)),
                None => None,
            };
            return if self.nhan_buoc(luc, b, kem) { Some(()) } else { None };
        }
        if loai.as_slice() == HANG_NGAY.as_bytes() {
            let (ngay, d, chu) = doc_dem(noi)?;
            if d.can_chu() != chu.is_some() || !self.dem_duoc(&ngay, &d, khoi) {
                return None;
            }
            let c = match chu {
                Some(n) => lay_cho_nhan(cho, n)?,
                None => None,
            };
            self.nhan_dem(luc, ngay, d, chu, c);
            return Some(());
        }
        if loai.as_slice() == b"che" {
            self.ke(luc, format!("Giám đốc che khối {}.", lay_so(noi, "khoi")?));
            return Some(());
        }
        if loai.as_slice() != VIEC.as_bytes() {
            return Some(());
        }
        match doc_su_kien(noi)? {
            SuKien::Giao { ma, chu } => {
                let chu = lay_cho_nhan(cho, chu).map(|c| (chu, c))?;
                if ma != self.bang.dai() as u64 {
                    return None;
                }
                self.nhan_giao(luc, chu.0, chu.1);
            }
            SuKien::Lam { ma, ai, lenh, chu, nguoi } => {
                let ma = usize::try_from(ma).ok()?;
                if !self.dung_nguoi(ma, lenh, nguoi) || !self.dung_phep(lenh) {
                    return None;
                }
                let chu = match chu {
                    Some(n) => Some((n, lay_cho_nhan(cho, n)?)),
                    None => None,
                };
                if can_chu(lenh) && chu.is_none() {
                    return None;
                }
                if !self.bang.lam(ma, ai, lenh) {
                    return None;
                }
                self.ghi_ho_so(luc, ma, ai, lenh, nguoi, chu);
            }
            SuKien::Bao { ma, phien, chu } => {
                let ma = usize::try_from(ma).ok()?;
                if !self.bao_duoc(ma, phien) {
                    return None;
                }
                let c = lay_cho_nhan(cho, chu)?;
                self.nhan_bao(luc, ma, phien, chu, c);
            }
        }
        Some(())
    }

    /// Chia việc thì phải chỉ rõ người, và người đó phải được nhận việc.
    /// Sửa việc thì được đổi sang người khác, nếu việc đã chia. Lệnh khác thì không kèm người.
    fn dung_nguoi(&self, ma: usize, lenh: Lenh, nguoi: Option<u64>) -> bool {
        match (lenh, nguoi) {
            (Lenh::Sua(_), Some(n)) => {
                let cu = match self.ho_so.get(ma) {
                    Some(h) => h.nguoi,
                    None => None,
                };
                match cu {
                    Some(c) => c as u64 != n && self.nhan_su.nhan_viec_duoc(n),
                    None => false,
                }
            }
            (Lenh::Chia, Some(n)) => self.nhan_su.nhan_viec_duoc(n),
            (Lenh::Chia, None) => false,
            (_, Some(_)) => false,
            (_, None) => true,
        }
    }

    /// Làm theo phép chung thì phép phải đang có hiệu lực, và việc mang theo đúng bốn lá phiếu của phép.
    fn dung_phep(&self, lenh: Lenh) -> bool {
        match (lenh, self.nhan_su.phep_co()) {
            (Lenh::TheoPhep(_, p), Some(q)) => p.minh_an == q.minh_an && p.kosalla == q.kosalla && p.dieu_am == q.dieu_am && p.tri_quang == q.tri_quang,
            (Lenh::TheoPhep(..), None) => false,
            _ => true,
        }
    }

    /// Một bước nhân sự đã ở trong sổ. `false` là luật không cho.
    /// Phép chung vừa hết thì việc đang làm dở theo phép quay về chờ phiếu riêng, và bài nộp muộn không được nhận.
    fn nhan_buoc(&mut self, luc: &str, b: Buoc, kem: Option<(u64, Option<String>)>) -> bool {
        let (ke, cua_phep) = (self.ke_nhan_su(&b), matches!(b, Buoc::Phep(_) | Buoc::RutPhep(_)));
        if !self.nhan_su.lam(b) {
            return false;
        }
        if let Some(k) = kem {
            if cua_phep {
                self.ly_do_phep.push(k);
            } else {
                self.ly_do_xin.push(k);
            }
        }
        self.ke(luc, ke);
        if cua_phep && self.nhan_su.phep_co().is_none() {
            for ma in 0..self.bang.dai() {
                if let Some(v) = self.bang.xem(ma) {
                    if v.chung() && matches!(v.trang(), Trang::Moi) && self.bang.lam(ma, Ai::MayChu, Lenh::XinRieng(v.phien())) {
                        self.ke(luc, format!("{} quay về chờ phiếu riêng.", ma_viec(ma)));
                    }
                }
            }
        }
        true
    }

    /// Thêm một dòng nhật ký. Đầy thì bỏ một nửa cũ.
    fn ke(&mut self, luc: &str, dong: String) {
        let (Some(ngay), Some(gio)) = (luc.get(0..10), luc.get(11..16)) else {
            return;
        };
        if dong.is_empty() {
            return;
        }
        if self.nhat_ky.len() >= NHAT_KY * 2 {
            let mut moi = Vec::new();
            for i in NHAT_KY..self.nhat_ky.len() {
                moi.push(self.nhat_ky[i].clone());
            }
            self.nhat_ky = moi;
        }
        self.nhat_ky.push((String::from(ngay), format!("- {gio} {dong}")));
    }

    fn ten_cua(&self, i: u64) -> String {
        match usize::try_from(i) {
            Ok(i) => match self.nhan_su.ds.get(i) {
                Some(n) => n.ten.clone(),
                None => String::from("Một người"),
            },
            Err(_) => String::from("Một người"),
        }
    }

    fn ke_nhan_su(&self, b: &Buoc) -> String {
        match b {
            Buoc::Lap(ds) => format!("Giám đốc lập công ty, {} người.", ds.len()),
            Buoc::Xin(n, _) => format!("Ban quản trị xin thêm {}.", n.ten),
            Buoc::Duyet(_, y) => format!("Giám đốc {} thêm người.", if *y { "đồng ý" } else { "không đồng ý" }),
            Buoc::Tran(ten, n) => format!("Giám đốc đặt trần {ten}: {n} lượt mỗi ngày."),
            // Mỗi lượt gọi AI một dòng thì che mất việc thật.
            Buoc::Luot(..) => String::new(),
            Buoc::Ngay(n) => format!("Giám đốc xác nhận ngày {n}."),
            Buoc::HoiPhep => String::from("Giám đốc hỏi Ban quản trị về phép chung."),
            Buoc::Phep(p) => format!("Ban quản trị bỏ phiếu phép chung: {}/4 người thuận.", p.minh_an as u64 + p.kosalla as u64 + p.dieu_am as u64 + p.tri_quang as u64),
            Buoc::RutPhep(None) => String::from("Giám đốc rút phép chung."),
            Buoc::RutPhep(Some(n)) => format!("{} rút phép chung.", self.ten_cua(*n)),
        }
    }

    fn nhan_giao(&mut self, luc: &str, khoi: u64, chu: Option<String>) {
        let ma = ma_viec(self.ho_so.len());
        self.ke(luc, format!("Giám đốc giao {ma}."));
        self.bang.giao();
        let mut kem = Vec::new();
        kem.push(Kem { khoi, ai: Ai::GiamDoc, chu });
        self.ho_so.push(HoSo { kem, da_tung_xong: false, nguoi: None, bao: None, ngay_nop: String::new() });
    }

    /// Chỉ báo được cho việc đang chờ Claude, đúng phiên, và mỗi phiên một lần.
    fn bao_duoc(&self, ma: usize, phien: u64) -> bool {
        match self.xem(ma) {
            Some((v, h)) => matches!(v.trang(), Trang::ChoClaude) && v.phien() == phien && h.bao != Some(phien),
            None => false,
        }
    }

    fn nhan_bao(&mut self, luc: &str, ma: usize, phien: u64, khoi: u64, chu: Option<String>) {
        self.ke(luc, format!("Claude báo kết quả {}.", ma_viec(ma)));
        if let Some(h) = self.ho_so.get_mut(ma) {
            h.bao = Some(phien);
            h.kem.push(Kem { khoi, ai: Ai::Tho, chu });
        }
    }

    fn ke_lenh(&self, ma: usize, lenh: Lenh, nguoi: Option<u64>) -> String {
        let (v, lam) = (ma_viec(ma), match self.ho_so.get(ma).and_then(|h| h.nguoi) {
            Some(n) => self.ten_cua(n as u64),
            None => String::from("Một người"),
        });
        match lenh {
            Lenh::Chia => format!("Minh An chia {v} cho {}.", self.ten_cua(nguoi.unwrap_or(u64::MAX))),
            Lenh::BoPhieu(_, p) => format!("Ban quản trị bỏ phiếu {v}: {}/4 người thuận.", p.minh_an as u64 + p.kosalla as u64 + p.dieu_am as u64 + p.tri_quang as u64),
            Lenh::TheoPhep(..) => format!("Minh An xét {v} là việc thường, làm theo phép chung."),
            Lenh::XinRieng(_) => format!("{v} được đưa ra Ban quản trị bỏ phiếu riêng."),
            Lenh::Nop(_, ngoai) => format!("{lam} nộp {v}{}.", if ngoai { ", chuyển đội Claude" } else { "" }),
            Lenh::Hong(_) => format!("{v} bị hỏng một lần."),
            Lenh::Nhan => format!("Giám đốc nhận {v}."),
            Lenh::Sua(_) => match nguoi {
                Some(n) => format!("Giám đốc đổi {v} sang {}.", self.ten_cua(n)),
                None => format!("Giám đốc trả lại {v}."),
            },
            Lenh::DungLai => format!("Giám đốc dừng {v}."),
            Lenh::Bo => format!("Giám đốc bỏ {v}."),
        }
    }

    fn ghi_ho_so(&mut self, luc: &str, ma: usize, ai: Ai, lenh: Lenh, nguoi: Option<u64>, chu: Option<(u64, Option<String>)>) {
        let ke = self.ke_lenh(ma, lenh, nguoi);
        self.ke(luc, ke);
        if let Some(h) = self.ho_so.get_mut(ma) {
            if matches!(lenh, Lenh::Nop(..)) {
                h.ngay_nop = String::from(luc.get(0..10).unwrap_or(""));
            }
            if matches!(lenh, Lenh::Nhan) {
                h.da_tung_xong = true;
            }
            if let Some(n) = nguoi {
                h.nguoi = usize::try_from(n).ok();
                // Bài cũ không phải của người mới nhận.
                h.ngay_nop = String::new();
            }
            if let Some((khoi, chu)) = chu {
                h.kem.push(Kem { khoi, ai, chu });
            }
        }
    }

    fn ghi_chu(&mut self, luc: &str, chu: &str) -> Result<u64, TuChoi> {
        let khoi = self.so.so_khoi();
        let m = self.muoi.moi().map_err(TuChoi::So)?;
        self.so
            .them(luc, CHU, &Json::Chu(chu.as_bytes().to_vec()), &m)
            .map_err(TuChoi::So)?;
        Ok(khoi)
    }

    fn ghi_viec(&mut self, luc: &str, sk: &SuKien) -> Result<(), TuChoi> {
        let m = self.muoi.moi().map_err(TuChoi::So)?;
        self.so.them(luc, VIEC, &viet_su_kien(sk), &m).map_err(TuChoi::So)
    }

    /// Giám đốc giao việc. Trả về số của việc.
    pub fn giao(&mut self, luc: &str, de: &str) -> Result<usize, TuChoi> {
        let de = de.trim();
        let dai = de.chars().count();
        if dai < DE_IT_NHAT || dai > DE_NHIEU_NHAT {
            return Err(TuChoi::Chu);
        }
        let ma = self.bang.dai();
        let khoi = self.ghi_chu(luc, de)?;
        self.ghi_viec(luc, &SuKien::Giao { ma: ma as u64, chu: khoi })?;
        self.nhan_giao(luc, khoi, Some(String::from(de)));
        Ok(ma)
    }

    /// Minh An chia việc cho một nhân viên, kèm tên ngắn của việc.
    pub fn chia(&mut self, luc: &str, ma: usize, nguoi: u64, ten: &str) -> Result<(), TuChoi> {
        if ten.trim().is_empty() || ten.chars().count() > TEN_NHIEU_NHAT {
            return Err(TuChoi::Chu);
        }
        self.lam_voi(luc, ma, Ai::Tho, Lenh::Chia, Some(nguoi), Some(ten))
    }

    /// Giám đốc đổi người nhận việc. Là một lần sửa: phải có lý do, sang phiên mới và Ban quản trị bỏ phiếu lại.
    pub fn doi_nguoi(&mut self, luc: &str, ma: usize, nguoi: u64, ly_do: &str) -> Result<(), TuChoi> {
        self.lam_voi(luc, ma, Ai::GiamDoc, Lenh::Sua(0), Some(nguoi), Some(ly_do))
    }

    /// Mọi lệnh khác. `ai` do máy chủ xác định theo mã đăng nhập. Số chữ trong `Sua` được đếm lại ở đây.
    pub fn lam(&mut self, luc: &str, ma: usize, ai: Ai, lenh: Lenh, chu: Option<&str>) -> Result<(), TuChoi> {
        self.lam_voi(luc, ma, ai, lenh, None, chu)
    }

    fn lam_voi(&mut self, luc: &str, ma: usize, ai: Ai, lenh: Lenh, nguoi: Option<u64>, chu: Option<&str>) -> Result<(), TuChoi> {
        let chu = match chu {
            Some(c) if !c.trim().is_empty() => Some(c.trim()),
            _ => None,
        };
        let lenh = match (lenh, chu) {
            (Lenh::Sua(_) | Lenh::XinRieng(_), None) => return Err(TuChoi::Chu),
            (Lenh::Sua(_), Some(c)) => Lenh::Sua(u32::try_from(c.chars().count()).unwrap_or(u32::MAX)),
            (l, _) => l,
        };
        if let Some(c) = chu {
            if c.len() > BAI_NHIEU_NHAT {
                return Err(TuChoi::Chu);
            }
        }
        // Hỏi luật trước khi chạm đĩa.
        let Some(viec) = self.bang.xem(ma) else {
            return Err(TuChoi::Luat);
        };
        if viec.xet(ai, lenh).is_none() || !self.dung_nguoi(ma, lenh, nguoi) || !self.dung_phep(lenh) {
            return Err(TuChoi::Luat);
        }
        let kem = match chu {
            Some(c) => Some((self.ghi_chu(luc, c)?, Some(String::from(c)))),
            None => None,
        };
        let khoi = match &kem {
            Some(k) => Some(k.0),
            None => None,
        };
        self.ghi_viec(luc, &SuKien::Lam { ma: ma as u64, ai, lenh, chu: khoi, nguoi })?;
        if !self.bang.lam(ma, ai, lenh) {
            return Err(TuChoi::Luat);
        }
        self.ghi_ho_so(luc, ma, ai, lenh, nguoi, kem);
        Ok(())
    }

    /// Claude ở máy khác báo kết quả. Việc không đổi trạng thái: nhận, trả lại hay bỏ vẫn là giám đốc.
    pub fn bao(&mut self, luc: &str, ma: usize, phien: u64, chu: &str) -> Result<(), TuChoi> {
        let c = chu.trim();
        if c.is_empty() || c.len() > BAI_NHIEU_NHAT {
            return Err(TuChoi::Chu);
        }
        if !self.bao_duoc(ma, phien) {
            return Err(TuChoi::Luat);
        }
        let khoi = self.ghi_chu(luc, c)?;
        self.ghi_viec(luc, &SuKien::Bao { ma: ma as u64, phien, chu: khoi })?;
        self.nhan_bao(luc, ma, phien, khoi, Some(String::from(c)));
        Ok(())
    }

    /// Một bước về nhân sự. `ly_do` chỉ dùng, và bắt buộc, khi xin thêm người, bỏ phiếu hay rút phép chung.
    /// Máy chủ phải kiểm trước: lập, duyệt, đặt trần, xác nhận ngày và hỏi phép chỉ dành cho giám đốc.
    pub fn nhan_su(&mut self, luc: &str, b: Buoc, ly_do: Option<&str>) -> Result<(), TuChoi> {
        let can = b.can_ly_do();
        let dai = if matches!(b, Buoc::Phep(_)) { LY_DO_PHEP } else { LY_DO_NHIEU_NHAT };
        let ly_do = match ly_do {
            Some(l) if can && !l.trim().is_empty() && l.chars().count() <= dai => Some(l.trim()),
            None if !can => None,
            _ => return Err(TuChoi::Chu),
        };
        if self.nhan_su.vuong_ten(&b) {
            return Err(TuChoi::Ten);
        }
        if !self.nhan_su.duoc(&b) {
            return Err(TuChoi::Luat);
        }
        let khoi = match ly_do {
            Some(l) => Some(self.ghi_chu(luc, l)?),
            None => None,
        };
        let m = self.muoi.moi().map_err(TuChoi::So)?;
        self.so.them(luc, NHAN_SU, &viet_buoc(&b, khoi), &m).map_err(TuChoi::So)?;
        let kem = match (khoi, ly_do) {
            (Some(k), Some(l)) => Some((k, Some(String::from(l)))),
            _ => None,
        };
        if self.nhan_buoc(luc, b, kem) { Ok(()) } else { Err(TuChoi::Luat) }
    }

    /// Ngày gần nhất đã làm việc này. Trống là chưa làm lần nào.
    pub fn dem_cuoi(&self, ten: &str) -> &str {
        let mut i = self.dem.len();
        while i > 0 {
            i -= 1;
            if self.dem[i].viec.ten() == ten {
                return self.dem[i].ngay.as_str();
            }
        }
        ""
    }

    /// Mỗi việc mỗi ngày một lần, chỉ cho ngày đã qua, và ngày sau phải mới hơn ngày trước.
    /// `khoi` là số của khối sắp ghi.
    fn dem_duoc(&self, ngay: &str, d: &Dem, khoi: u64) -> bool {
        let (Some(a), Some(b)) = (so_ngay(ngay), so_ngay(&self.nhan_su.ngay)) else {
            return false;
        };
        if a >= b || b > a.saturating_add(TRE_NHAT) || ngay.as_bytes() <= self.dem_cuoi(d.ten()).as_bytes() || self.nhan_su.ds.is_empty() {
            return false;
        }
        match d {
            Dem::Nhac(ds) => {
                if ds.len() > NHAC_NHIEU_NHAT {
                    return false;
                }
                for i in 0..ds.len() {
                    for j in 0..i {
                        if ds[j].ma == ds[i].ma {
                            return false;
                        }
                    }
                    let h = match usize::try_from(ds[i].ma) {
                        Ok(m) => self.ho_so.get(m),
                        Err(_) => None,
                    };
                    // Chỉ nhắc đúng người làm, về bài nộp trong đúng ngày đó.
                    let dung = match h {
                        Some(h) => h.ngay_nop == ngay && h.nguoi.map(|n| n as u64) == Some(ds[i].nguoi),
                        None => false,
                    };
                    if !dung || ds[i].dieu >= DIEU.len() as u64 {
                        return false;
                    }
                }
                true
            }
            Dem::Duyet(p, den) => p.len() == self.nhan_su.ds.len() && *den < khoi,
            Dem::Xin => true,
        }
    }

    fn nhan_dem(&mut self, luc: &str, ngay: String, viec: Dem, khoi: Option<u64>, chu: Option<String>) {
        let ke = match &viec {
            Dem::Nhac(ds) => format!("Ban Đạo đức đọc bài ngày {ngay}, nhắc {} lần.", ds.len()),
            Dem::Duyet(p, _) => format!("Cả công ty xét nhật ký ngày {ngay}: {}/{} người thuận.", so_thuan(p), p.len()),
            Dem::Xin => String::new(),
        };
        self.ke(luc, ke);
        self.dem.push(MotDem { ngay, luc: String::from(luc), viec, khoi, chu });
    }

    /// Ghi một việc hằng ngày. Máy chủ phải kiểm trước: lời nhắc trích đúng bài, và đủ phiếu của từng người.
    pub fn dem(&mut self, luc: &str, ngay: &str, d: Dem, chu: Option<&str>) -> Result<(), TuChoi> {
        let chu = match chu {
            Some(c) if d.can_chu() && !c.trim().is_empty() && c.len() <= BAI_NHIEU_NHAT => Some(c.trim()),
            None if !d.can_chu() => None,
            _ => return Err(TuChoi::Chu),
        };
        if !self.dem_duoc(ngay, &d, self.so.so_khoi()) {
            return Err(TuChoi::Luat);
        }
        let khoi = match chu {
            Some(c) => Some(self.ghi_chu(luc, c)?),
            None => None,
        };
        let m = self.muoi.moi().map_err(TuChoi::So)?;
        self.so.them(luc, HANG_NGAY, &viet_dem(ngay, &d, khoi), &m).map_err(TuChoi::So)?;
        self.nhan_dem(luc, String::from(ngay), d, khoi, chu.map(String::from));
        Ok(())
    }

    pub fn xem_dem(&self) -> &[MotDem] {
        &self.dem
    }

    /// Những dòng nhật ký của một ngày, cũ trước mới sau.
    pub fn nhat_ky_ngay(&self, ngay: &str) -> String {
        let mut ra = String::new();
        for x in &self.nhat_ky {
            if x.0 == ngay {
                ra.push_str(&x.1);
                ra.push('\n');
            }
        }
        ra
    }

    pub fn ma_cuoi(&self) -> String {
        self.so.ma_cuoi()
    }

    /// Cả tệp sổ, để sao lưu.
    pub fn doc_so(&mut self) -> Result<Vec<u8>, Loi> {
        self.so.doc()
    }

    /// Xin một lượt gọi AI. Đồng hồ máy lùi thì vẫn tính vào ngày đang đếm.
    pub fn xin_luot(&mut self, luc: &str, ngay: &str, ten: &str) -> Result<(), TuChoi> {
        if so_ngay(ngay).is_none() {
            return Err(TuChoi::Ngay);
        }
        let ngay = if ngay.as_bytes() < self.nhan_su.ngay.as_bytes() { self.nhan_su.ngay.clone() } else { String::from(ngay) };
        if !self.nhan_su.ngay_hop(&ngay) {
            return Err(TuChoi::Ngay);
        }
        self.nhan_su(luc, Buoc::Luot(ngay, String::from(ten)), None)
    }

    pub fn xem_nhan_su(&self) -> &NhanSu {
        &self.nhan_su
    }

    pub fn ly_do_xin(&self) -> &[(u64, Option<String>)] {
        &self.ly_do_xin
    }

    pub fn ly_do_phep(&self) -> &[(u64, Option<String>)] {
        &self.ly_do_phep
    }

    /// Che chữ của một việc. Chỉ giám đốc gọi được, máy chủ phải kiểm trước.
    pub fn che(&mut self, luc: &str, khoi: u64, ly_do: &str) -> Result<(), TuChoi> {
        self.che_that(luc, khoi, ly_do)?;
        self.ke(luc, format!("Giám đốc che khối {khoi}."));
        Ok(())
    }

    fn che_that(&mut self, luc: &str, khoi: u64, ly_do: &str) -> Result<(), TuChoi> {
        for i in 0..self.ho_so.len() {
            for j in 0..self.ho_so[i].kem.len() {
                if self.ho_so[i].kem[j].khoi == khoi {
                    let m = self.muoi.moi().map_err(TuChoi::So)?;
                    self.so.che(khoi, luc, ly_do, &m).map_err(TuChoi::So)?;
                    self.ho_so[i].kem[j].chu = None;
                    return Ok(());
                }
            }
        }
        for i in 0..self.ly_do_xin.len() {
            if self.ly_do_xin[i].0 == khoi {
                let m = self.muoi.moi().map_err(TuChoi::So)?;
                self.so.che(khoi, luc, ly_do, &m).map_err(TuChoi::So)?;
                self.ly_do_xin[i].1 = None;
                return Ok(());
            }
        }
        for i in 0..self.ly_do_phep.len() {
            if self.ly_do_phep[i].0 == khoi {
                let m = self.muoi.moi().map_err(TuChoi::So)?;
                self.so.che(khoi, luc, ly_do, &m).map_err(TuChoi::So)?;
                self.ly_do_phep[i].1 = None;
                return Ok(());
            }
        }
        for i in 0..self.dem.len() {
            if self.dem[i].khoi == Some(khoi) {
                let m = self.muoi.moi().map_err(TuChoi::So)?;
                self.so.che(khoi, luc, ly_do, &m).map_err(TuChoi::So)?;
                self.dem[i].chu = None;
                return Ok(());
            }
        }
        for i in 0..self.mo_coi.len() {
            if self.mo_coi[i].0 == khoi {
                let m = self.muoi.moi().map_err(TuChoi::So)?;
                self.so.che(khoi, luc, ly_do, &m).map_err(TuChoi::So)?;
                self.mo_coi[i].1 = None;
                return Ok(());
            }
        }
        Err(TuChoi::Luat)
    }

    /// Chữ không thuộc việc nào. Giao diện phải cho giám đốc thấy.
    pub fn mo_coi(&self) -> &[(u64, Option<String>)] {
        &self.mo_coi
    }

    pub fn so_viec(&self) -> usize {
        self.bang.dai()
    }

    pub fn xem(&self, ma: usize) -> Option<(Viec, &HoSo)> {
        Some((self.bang.xem(ma)?, self.ho_so.get(ma)?))
    }

    pub fn so_dai(&self) -> Option<u64> {
        self.so.dai()
    }

    pub fn so_khoi(&self) -> u64 {
        self.so.so_khoi()
    }
}
