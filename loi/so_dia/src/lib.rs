//! Sổ nhật ký trên đĩa: mở, ghi thêm, cứu đuôi bị cụt khi mất điện, che nội dung.
//!
//! Khối nào cũng qua `Duoi::nhan` trước khi chạm đĩa. Phần này chỉ được chứng minh là không sập; hành vi do `thu_dia.py` thử.
//! Khác bản Python: giữ khoá suốt lúc mở, và sổ đứt ở giữa thì từ chối ghi tiếp chứ không nối thêm vào chỗ hỏng.

use bam::{bam, chu_hex};
use chuoi::Duoi;
use chuoi::dong::{doc_khoi, soan};
use chuoi::json::{Json, doc, viet};
use std::fs::{File, OpenOptions};
use std::io::{Read, Seek, SeekFrom, Write};

/// Hai loại khối chỉ sổ tự ghi, người ngoài không ghi được.
const CHE: &str = "che";
const MAT_DIEN: &str = "mat-dien";
/// Chép sổ xong thì đĩa còn phải dư chừng này cho sổ thật. Không đủ thì thôi, không chép.
const CHUA_LAI: usize = 32;
const MOT_MB: usize = 1_048_576;
/// Chữ do người hay AI viết. Che được.
pub const CHU: &str = "chu";
/// Một bước của một việc. Không che được, vì thiếu nó thì không dựng lại được việc.
pub const VIEC: &str = "viec";
/// Người vào, người được duyệt, trần và lượt gọi AI. Không che được.
pub const NHAN_SU: &str = "nhan-su";
/// Việc mỗi ngày một lần: nhắc nhở, duyệt nhật ký, xét thêm người. Không che được.
pub const HANG_NGAY: &str = "hang-ngay";

pub enum Loi {
    /// Đĩa báo lỗi. Sổ không nhận thêm gì cho tới khi mở lại.
    Dia(String),
    /// Đang ghi thì đĩa báo lỗi. Dòng đó có thể đã nằm trong sổ, cũng có thể chưa. Đừng nói với ai là chưa làm.
    ChuaRo(String),
    /// Chương trình khác đang giữ sổ.
    DangBan,
    /// Sổ đứt ở khối này.
    Dut(u64),
    /// Khối này nối đúng nhưng nội dung trái luật giao việc.
    TraiLuat(u64),
    /// Tệp khối đầu không đọc được.
    KhoiDau,
    /// Bản sao lưu này còn tốt mà sổ thì không nối tiếp nó: sổ bị mất, bị cắt ngắn, hay bị thay.
    BanSao(String),
    /// Yêu cầu sai: nội dung không hợp, che khối đầu, hoặc thiếu lý do.
    Sai,
}

impl Loi {
    pub fn noi(&self) -> String {
        match self {
            Loi::Dia(l) => format!("Đĩa báo lỗi: {l}"),
            Loi::ChuaRo(l) => format!("Chưa rõ đã ghi được hay chưa, mở lại sổ rồi xem, đừng bấm lần hai. Đĩa báo: {l}"),
            Loi::DangBan => String::from("Chương trình khác đang mở sổ."),
            Loi::Dut(n) => format!("Sổ đứt ở khối {n}, không ghi tiếp."),
            Loi::TraiLuat(n) => format!("Sổ có dòng trái luật ở khối {n}, không mở."),
            Loi::KhoiDau => String::from("Tệp khối đầu hỏng."),
            Loi::BanSao(t) => format!("Sổ ngắn hơn hoặc khác bản sao lưu {t}. Không đè lên bản đó. Hãy so hai tệp trước khi làm gì tiếp."),
            Loi::Sai => String::from("Yêu cầu không hợp lệ."),
        }
    }
}

pub struct So {
    duong: String,
    /// Giữ tệp này mở là giữ khoá. Hệ điều hành tự nhả khi chương trình tắt.
    _khoa: File,
    tep: File,
    duoi: Duoi,
    /// Một lần ghi hỏng thì không biết đĩa đang chứa gì, nên ngừng hẳn cho tới khi mở lại.
    hong: bool,
}

/// Lỗi xảy ra sau khi đã bắt đầu ghi.
fn chua_ro(l: Loi) -> Loi {
    match l {
        Loi::Dia(l) => Loi::ChuaRo(l),
        l => l,
    }
}

fn dia(l: std::io::Error) -> Loi {
    Loi::Dia(l.to_string())
}

/// `so.jsonl` thành `so.khoa`, như bản Python.
fn doi_duoi(duong: &str, duoi: &str) -> String {
    let b = duong.as_bytes();
    let mut i = b.len();
    while i > 0 && b[i - 1] != b'.' && b[i - 1] != b'/' && b[i - 1] != b'\\' {
        i -= 1;
    }
    let than = if i > 1 && b[i - 1] == b'.' { &duong[..i - 1] } else { duong };
    format!("{than}.{duoi}")
}

fn chu(x: &Json, khoa: &[u8]) -> Option<Vec<u8>> {
    match x.lay(khoa)? {
        Json::Chu(c) => Some(c.clone()),
        _ => None,
    }
}

fn mot_chu(c: &str) -> Json {
    Json::Chu(c.as_bytes().to_vec())
}

fn muc(khoa: &str, x: Json) -> (Vec<u8>, Json) {
    (khoa.as_bytes().to_vec(), x)
}

/// Tệp mới thì chỉ tài khoản đang chạy đọc được.
#[cfg(not(windows))]
fn kieu_mo() -> OpenOptions {
    use std::os::unix::fs::OpenOptionsExt;
    let mut k = OpenOptions::new();
    k.read(true).write(true).mode(0o600);
    k
}

#[cfg(windows)]
fn kieu_mo() -> OpenOptions {
    let mut k = OpenOptions::new();
    k.read(true).write(true);
    k
}

fn mo_de_ghi(duong: &str) -> Result<File, Loi> {
    kieu_mo().create(true).truncate(false).open(duong).map_err(dia)
}

fn doc_het(tep: &mut File) -> Result<Vec<u8>, Loi> {
    let mut b = Vec::new();
    tep.seek(SeekFrom::Start(0)).map_err(dia)?;
    tep.read_to_end(&mut b).map_err(dia)?;
    Ok(b)
}

fn ghi_cuoi(tep: &mut File, b: &[u8]) -> Result<(), Loi> {
    tep.seek(SeekFrom::End(0)).map_err(dia)?;
    tep.write_all(b).map_err(dia)?;
    tep.sync_all().map_err(dia)
}

/// Thư mục chứa tệp.
fn thu_muc(duong: &str) -> &str {
    let b = duong.as_bytes();
    let mut i = b.len();
    while i > 0 && b[i - 1] != b'/' {
        i -= 1;
    }
    if i == 0 {
        "."
    } else if i == 1 {
        "/"
    } else {
        &duong[..i - 1]
    }
}

/// Ép TÊN tệp xuống đĩa. Ghi xong tệp mới mà quên bước này thì mất điện có thể làm mất cả tệp, hoặc trả lại tệp cũ sau khi đổi tên.
#[cfg(not(windows))]
fn chot_ten(duong: &str) -> Result<(), Loi> {
    File::open(thu_muc(duong)).map_err(dia)?.sync_all().map_err(dia)
}

/// Windows không cho mở thư mục kiểu này. Chỉ gặp khi chạy thử, lõi thật chạy trên Linux.
#[cfg(windows)]
fn chot_ten(_duong: &str) -> Result<(), Loi> {
    Ok(())
}

/// Đi qua mọi dòng trọn vẹn. Trả về đuôi sổ, hoặc số của khối hỏng đầu tiên.
fn di(mut duoi: Duoi, b: &[u8]) -> Result<Duoi, Loi> {
    let mut dau = 0;
    while dau < b.len() {
        let mut cuoi = dau;
        while cuoi < b.len() && b[cuoi] != b'\n' {
            cuoi += 1;
        }
        let moi = match doc_khoi(&b[dau..cuoi]) {
            Some(k) => duoi.nhan(&k),
            None => None,
        };
        match moi {
            Some(m) => duoi = m,
            None => return Err(Loi::Dut(duoi.so())),
        }
        dau = cuoi + 1;
    }
    Ok(duoi)
}

/// Soi lại cả sổ vừa đọc từ đĩa: nối từ khối đầu tới đúng khối cuối mà máy đang nhớ. Sai thì chỉ khối đầu tiên không khớp.
pub fn soi(khoi_dau: &[u8], b: &[u8], so_khoi: u64, ma_cuoi: &str) -> Result<(), Loi> {
    let dau = doc(khoi_dau).ok_or(Loi::KhoiDau)?;
    let goc = chu(&dau, b"ma").ok_or(Loi::KhoiDau)?;
    let d = di(Duoi::dau(goc), b)?;
    if d.so() == so_khoi && d.ma() == ma_cuoi.as_bytes() { Ok(()) } else { Err(Loi::Dut(d.so().min(so_khoi))) }
}

fn cuoi_dong(b: &[u8], dau: usize) -> usize {
    let mut i = dau;
    while i < b.len() && b[i] != b'\n' {
        i += 1;
    }
    i
}

/// Sổ `moi` bắt đầu bằng đúng những khối của `cu`. Khối bị che thì chữ khác nhưng mã vẫn là một.
fn noi_tiep(cu: &[u8], moi: &[u8]) -> bool {
    let (mut i, mut j) = (0, 0);
    while i < cu.len() {
        if j >= moi.len() {
            return false;
        }
        let (x, y) = (cuoi_dong(cu, i), cuoi_dong(moi, j));
        if cu[i..x] != moi[j..y] {
            match (doc_khoi(&cu[i..x]), doc_khoi(&moi[j..y])) {
                (Some(a), Some(b)) if a.so == b.so && a.ma == b.ma => {}
                _ => return false,
            }
        }
        i = x + 1;
        j = y + 1;
    }
    true
}

/// `cu` là một bản sao còn tốt mà sổ `moi` không nối tiếp nó. Bản sao tự nó đã hỏng thì không giữ làm gì.
pub fn khac_ban_sao(khoi_dau: &[u8], cu: &[u8], moi: &[u8]) -> bool {
    if cu.is_empty() || noi_tiep(cu, moi) {
        return false;
    }
    match doc(khoi_dau).and_then(|d| chu(&d, b"ma")) {
        Some(goc) => di(Duoi::dau(goc), cu).is_ok(),
        None => false,
    }
}

/// Bỏ tệp tạm. Không có sẵn cũng không sao.
fn bo_tam(tam: &str) -> Result<(), Loi> {
    match std::fs::remove_file(tam) {
        Ok(()) => Ok(()),
        Err(l) if matches!(l.kind(), std::io::ErrorKind::NotFound) => Ok(()),
        Err(l) => Err(dia(l)),
    }
}

fn do_vao(tam: &str, b: &[u8], chua_lai: usize) -> Result<File, Loi> {
    // Luôn là tệp mới tinh: ai đặt sẵn một liên kết ở đây thì liên kết bị bỏ, tệp nó trỏ tới còn nguyên.
    bo_tam(tam)?;
    let mut t = kieu_mo().create_new(true).open(tam).map_err(dia)?;
    t.write_all(b).map_err(dia)?;
    if chua_lai > 0 {
        // Không hỏi được đĩa còn bao nhiêu, nên ghi thử phần phải chừa lại rồi cắt đi.
        let trong = vec![0u8; MOT_MB];
        for _ in 0..chua_lai {
            t.write_all(&trong).map_err(dia)?;
        }
        t.sync_all().map_err(dia)?;
        t.set_len(b.len() as u64).map_err(dia)?;
    }
    t.sync_all().map_err(dia)?;
    Ok(t)
}

/// Ghi trọn một tệp tạm. Hỏng thì xoá ngay, để nó không chiếm chỗ của sổ thật.
fn ghi_tam(tam: &str, b: &[u8], chua_lai: usize) -> Result<File, Loi> {
    match do_vao(tam, b, chua_lai) {
        Ok(t) => Ok(t),
        Err(l) => {
            bo_tam(tam)?;
            Err(l)
        }
    }
}

/// Chép sổ sang tệp khác. Ghi tệp tạm, ép xuống đĩa, đọc lại so từng chữ, rồi mới đổi tên. Hỏng giữa chừng thì bản sao cũ còn nguyên.
pub fn sao(duong: &str, b: &[u8]) -> Result<(), Loi> {
    let tam = doi_duoi(duong, "tam");
    let mut t = ghi_tam(&tam, b, CHUA_LAI)?;
    if doc_het(&mut t)?.as_slice() != b {
        drop(t);
        bo_tam(&tam)?;
        return Err(Loi::Dia(String::from("bản sao đọc lại không giống bản gốc")));
    }
    drop(t);
    if let Err(l) = std::fs::rename(&tam, duong) {
        bo_tam(&tam)?;
        return Err(dia(l));
    }
    chot_ten(duong)
}

fn dong_thu(b: &[u8], so: u64) -> &[u8] {
    let (mut dau, mut con) = (0, so);
    while con > 0 && dau < b.len() {
        if b[dau] == b'\n' {
            con -= 1;
        }
        dau += 1;
    }
    let mut cuoi = dau;
    while cuoi < b.len() && b[cuoi] != b'\n' {
        cuoi += 1;
    }
    &b[dau..cuoi]
}

/// Chừng này khối đầu của sổ, bỏ phần ghi dở phía sau.
pub fn phan_dau(b: &[u8], so: u64) -> Vec<u8> {
    let (mut dau, mut con) = (0, so);
    while con > 0 && dau < b.len() {
        if b[dau] == b'\n' {
            con -= 1;
        }
        dau += 1;
    }
    b[..dau].to_vec()
}

fn da_che(dong: &[u8]) -> bool {
    match doc_khoi(dong) {
        Some(k) => k.noi.is_none(),
        None => false,
    }
}

/// Những khối đã có lý do che mà nội dung vẫn còn: mất điện giữa hai bước của `che`.
/// Đi đúng một lượt: nhớ chỗ của từng dòng, rồi chỉ đọc lại những khối bị gọi tên.
fn che_do_dang(b: &[u8]) -> Vec<u64> {
    let mut cho: Vec<(usize, usize)> = Vec::new();
    let mut da_xet: Vec<bool> = Vec::new();
    let mut ds = Vec::new();
    let mut dau = 0;
    while dau < b.len() {
        let mut cuoi = dau;
        while cuoi < b.len() && b[cuoi] != b'\n' {
            cuoi += 1;
        }
        if let Some(dich) = dich_che(&b[dau..cuoi]) {
            let i = usize::try_from(dich).unwrap_or(usize::MAX);
            if i > 0 && i < cho.len() && !da_xet[i] {
                da_xet[i] = true;
                if !da_che(&b[cho[i].0..cho[i].1]) {
                    ds.push(dich);
                }
            }
        }
        cho.push((dau, cuoi));
        da_xet.push(false);
        dau = cuoi + 1;
    }
    ds
}

/// Dòng này là khối "che" thì nó che khối nào.
fn dich_che(dong: &[u8]) -> Option<u64> {
    let x = doc(dong)?;
    if chu(&x, b"loai")?.as_slice() != CHE.as_bytes() {
        return None;
    }
    match x.lay(b"noi")?.lay(b"khoi")? {
        Json::So(c) => std::str::from_utf8(c).ok()?.parse().ok(),
        _ => None,
    }
}

impl So {
    /// Mở sổ. Tệp chưa có thì ghi khối đầu từ sách trắng. `luc` và `muoi` dùng cho khối báo mất điện, nếu cần ghi.
    pub fn mo(duong: &str, khoi_dau: &[u8], luc: &str, muoi: &str) -> Result<So, Loi> {
        // Lúc mở thì chưa ai bấm gì, nên lỗi đĩa không được trả lời là "đừng bấm lần hai".
        match So::mo_that(duong, khoi_dau, luc, muoi) {
            Err(Loi::ChuaRo(l)) => Err(Loi::Dia(l)),
            x => x,
        }
    }

    fn mo_that(duong: &str, khoi_dau: &[u8], luc: &str, muoi: &str) -> Result<So, Loi> {
        let dau = doc(khoi_dau).ok_or(Loi::KhoiDau)?;
        let goc = chu(&dau, b"ma").ok_or(Loi::KhoiDau)?;
        let mut dong_dau = Vec::new();
        viet(&dau, false, &mut dong_dau);
        dong_dau.push(b'\n');
        // Khối đầu cũng phải tự đứng vững trước khi dùng nó làm gốc.
        if di(Duoi::dau(goc.clone()), &dong_dau).is_err() {
            return Err(Loi::KhoiDau);
        }

        let khoa = mo_de_ghi(&doi_duoi(duong, "khoa"))?;
        if khoa.try_lock().is_err() {
            return Err(Loi::DangBan);
        }
        let mut tep = mo_de_ghi(duong)?;
        chot_ten(duong)?;
        let b = doc_het(&mut tep)?;
        let mut het = b.len();
        while het > 0 && b[het - 1] != b'\n' {
            het -= 1;
        }
        let duoi_cut = &b[het..];

        // Sổ phải lành tới dòng trọn vẹn cuối cùng rồi mới được sửa gì trên đĩa.
        let truoc = di(Duoi::dau(goc.clone()), &b[..het])?;
        let mut so = So { duong: String::from(duong), _khoa: khoa, tep, duoi: truoc, hong: false };
        so.cuu_duoi(goc, &dong_dau, duoi_cut, het, luc, muoi)?;
        // Đọc lại sau khi cứu đuôi, vì khối "che" có thể chính là khối vừa được cứu.
        let nay = doc_het(&mut so.tep)?;
        for n in che_do_dang(&nay) {
            so.xoa_noi(n)?;
        }
        Ok(so)
    }

    /// Xử lý phần sau dấu xuống dòng cuối cùng.
    fn cuu_duoi(&mut self, goc: Vec<u8>, dong_dau: &[u8], duoi_cut: &[u8], het: usize, luc: &str, muoi: &str) -> Result<(), Loi> {
        if duoi_cut.is_empty() {
            if het == 0 {
                self.viet_khoi_dau(goc, dong_dau)?;
            }
            return Ok(());
        }

        // Khối trọn vẹn, chỉ thiếu dấu xuống dòng.
        let tron = match doc_khoi(duoi_cut) {
            Some(k) => self.duoi.nhan(&k),
            None => None,
        };
        if let Some(moi) = tron {
            ghi_cuoi(&mut self.tep, b"\n")?;
            self.duoi = moi;
            return Ok(());
        }

        // Cất phần cụt ra tệp riêng trước, xong xuôi mới cắt khỏi sổ.
        let mut cat = mo_de_ghi(&doi_duoi(&self.duong, "duoi-cut"))?;
        let mut giu = duoi_cut.to_vec();
        giu.push(b'\n');
        ghi_cuoi(&mut cat, &giu)?;
        chot_ten(&self.duong)?;
        self.tep.set_len(het as u64).map_err(dia)?;
        self.tep.sync_all().map_err(dia)?;
        if het == 0 {
            self.viet_khoi_dau(goc, dong_dau)?;
        }
        let mut ds = Vec::new();
        ds.push(muc("byte_cut", Json::So(duoi_cut.len().to_string().into_bytes())));
        ds.push(muc("ma_doan_cut", Json::Chu(chu_hex(&bam(duoi_cut)))));
        self.them_khoi(luc, MAT_DIEN, &Json::Bo(ds), muoi)?;
        Ok(())
    }

    fn viet_khoi_dau(&mut self, goc: Vec<u8>, dong: &[u8]) -> Result<(), Loi> {
        let moi = di(Duoi::dau(goc), dong)?;
        ghi_cuoi(&mut self.tep, dong)?;
        self.duoi = moi;
        Ok(())
    }

    pub fn doc(&mut self) -> Result<Vec<u8>, Loi> {
        doc_het(&mut self.tep)
    }

    /// Tệp đang giữ dài bao nhiêu. Tệp đã bị xoá khỏi thư mục thì vẫn hỏi được.
    pub fn dai(&self) -> Option<u64> {
        match self.tep.metadata() {
            Ok(m) => Some(m.len()),
            Err(_) => None,
        }
    }

    pub fn so_khoi(&self) -> u64 {
        self.duoi.so()
    }

    pub fn ma_cuoi(&self) -> String {
        String::from_utf8(self.duoi.ma().to_vec()).unwrap_or_default()
    }

    /// Ghi thêm một khối. Trả về `Ok` nghĩa là khối đã nằm dưới đĩa.
    pub fn them(&mut self, luc: &str, loai: &str, noi: &Json, muoi: &str) -> Result<(), Loi> {
        if loai == CHE || loai == MAT_DIEN {
            return Err(Loi::Sai);
        }
        self.them_khoi(luc, loai, noi, muoi)
    }

    fn them_khoi(&mut self, luc: &str, loai: &str, noi: &Json, muoi: &str) -> Result<(), Loi> {
        if self.hong {
            return Err(Loi::Dia(String::from("lần ghi trước hỏng, cần mở lại sổ")));
        }
        // Không có nội dung lẫn muối thì trông y như khối đã che. Muối lạ thì đọc lại không được.
        if muoi.is_empty() || !muoi.is_ascii() {
            return Err(Loi::Sai);
        }
        let (k, dong) = soan(&self.duoi, luc.as_bytes(), loai.as_bytes(), noi, muoi.as_bytes());
        let moi = self.duoi.nhan(&k).ok_or(Loi::Sai)?;
        // Đọc lại đúng dòng sắp ghi. Dòng nào chính mình không đọc được thì không bao giờ chạm đĩa.
        if doc_khoi(&dong[..dong.len() - 1]).and_then(|k| self.duoi.nhan(&k)).is_none() {
            return Err(Loi::Sai);
        }
        self.hong = true;
        ghi_cuoi(&mut self.tep, &dong).map_err(chua_ro)?;
        self.hong = false;
        self.duoi = moi;
        Ok(())
    }

    /// Che nội dung một khối. Mã vẫn giữ nên chuỗi không đứt.
    /// Ghi lý do trước, che sau: mất điện ở giữa thì lần mở sau che nốt, chứ không có khối bị che mà không ai biết vì sao.
    /// Chỉ xoá trong sổ. Bản sao lưu, tệp `.duoi-cut` và vùng đĩa cũ có thể vẫn còn nội dung.
    pub fn che(&mut self, so: u64, luc: &str, ly_do: &str, muoi: &str) -> Result<(), Loi> {
        if so < 1 || so >= self.duoi.so() || ly_do.trim().is_empty() {
            return Err(Loi::Sai);
        }
        let mut ds = Vec::new();
        ds.push(muc("khoi", Json::So(so.to_string().into_bytes())));
        ds.push(muc("ly_do", mot_chu(ly_do)));
        let b = self.doc()?;
        let loai = match doc(dong_thu(&b, so)) {
            Some(x) => chu(&x, b"loai").ok_or(Loi::Dut(so))?,
            None => return Err(Loi::Dut(so)),
        };
        // Che các loại này thì mất lý do che, mất dấu mất điện, hoặc không dựng lại được việc.
        if loai.as_slice() == VIEC.as_bytes() || loai.as_slice() == NHAN_SU.as_bytes() || loai.as_slice() == HANG_NGAY.as_bytes() || loai.as_slice() == CHE.as_bytes() || loai.as_slice() == MAT_DIEN.as_bytes() {
            return Err(Loi::Sai);
        }
        self.them_khoi(luc, CHE, &Json::Bo(ds), muoi)?;
        // Lý do che đã nằm trong sổ. Hỏng từ đây thì lần mở sau che nốt.
        self.xoa_noi(so).map_err(chua_ro)
    }

    /// Thay nội dung và muối của một khối bằng chỗ trống. Gọi lại nhiều lần cũng không sao.
    fn xoa_noi(&mut self, so: u64) -> Result<(), Loi> {
        let b = doc_het(&mut self.tep)?;
        let (mut dau, mut con) = (0, so);
        while con > 0 && dau < b.len() {
            if b[dau] == b'\n' {
                con -= 1;
            }
            dau += 1;
        }
        let mut cuoi = dau;
        while cuoi < b.len() && b[cuoi] != b'\n' {
            cuoi += 1;
        }
        let Some(Json::Bo(cu)) = doc(&b[dau..cuoi]) else {
            return Err(Loi::Dut(so));
        };
        let mut ds = Vec::new();
        for (khoa, x) in cu {
            let moi = match khoa.as_slice() {
                b"noi" => Json::Rong,
                b"muoi" => Json::Chu(Vec::new()),
                _ => x,
            };
            ds.push((khoa, moi));
        }
        let mut ra = b[..dau].to_vec();
        viet(&Json::Bo(ds), false, &mut ra);
        ra.extend_from_slice(&b[cuoi..]);

        // Ghi trọn bản mới ra tệp tạm rồi mới đổi tên, nên lúc nào trên đĩa cũng có một sổ đủ.
        let tam = doi_duoi(&self.duong, "tam");
        self.hong = true;
        let moi = ghi_tam(&tam, &ra, 0)?;
        std::fs::rename(&tam, &self.duong).map_err(dia)?;
        self.tep = moi;
        chot_ten(&self.duong)?;
        self.hong = false;
        Ok(())
    }
}
