//! Việc mỗi ngày một lần: Ban Đạo đức nhắc nhở, cả công ty duyệt nhật ký hôm trước, và xét có cần thêm người không.
//!
//! Mỗi việc là một khối "hang-ngay", không che được. Lời nhắc và lý do nằm ở khối "chu" riêng nên che được.
//! Cả công ty thuận hay chưa thì đếm từ từng lá phiếu, không tin một con số ai đó ghi sẵn.

use crate::su_kien::{chu, dung_sai, lay_chu, lay_so, so};
use chuoi::json::Json;

/// Năm giới rồi tới lục hoà, theo đúng thứ tự trong nguyên tắc.
pub const DIEU: [(&str, &str); 11] = [
    ("Giới 1", "Không sát sinh"),
    ("Giới 2", "Không trộm cắp"),
    ("Giới 3", "Không tà hạnh"),
    ("Giới 4", "Không nói dối"),
    ("Giới 5", "Không dùng chất say"),
    ("Hoà 1", "Thân hoà"),
    ("Hoà 2", "Khẩu hoà"),
    ("Hoà 3", "Ý hoà"),
    ("Hoà 4", "Giới hoà"),
    ("Hoà 5", "Kiến hoà"),
    ("Hoà 6", "Lợi hoà"),
];
/// Một ngày nhắc nhiều nhất chừng này lần.
pub const NHAC_NHIEU_NHAT: usize = 5;

/// Nhắc một người về bài họ nộp trong ngày. Chỉ là lời nhắc, không đổi gì ở việc hay ở người đó.
pub struct Nhac {
    pub ma: u64,
    pub nguoi: u64,
    /// Số thứ tự trong `DIEU`.
    pub dieu: u64,
}

pub enum Dem {
    /// Trống là đã đọc hết bài và không có gì phải nhắc.
    Nhac(Vec<Nhac>),
    /// Mỗi nhân viên một phiếu, theo thứ tự trong danh sách, và khối cuối của sổ lúc nộp phiếu.
    Duyet(Vec<bool>, u64),
    /// Đã xét việc thêm người. Đơn xin, nếu có, là một bước nhân sự riêng.
    Xin,
}

impl Dem {
    pub fn ten(&self) -> &'static str {
        match self {
            Dem::Nhac(_) => "nhac",
            Dem::Duyet(..) => "duyet-ngay",
            Dem::Xin => "xet-nguoi",
        }
    }

    /// Lời nhắc thì phải có lời. Duyệt nhật ký thì phải ghi ai nói gì.
    pub fn can_chu(&self) -> bool {
        match self {
            Dem::Nhac(ds) => !ds.is_empty(),
            Dem::Duyet(..) => true,
            Dem::Xin => false,
        }
    }
}

/// Một việc hằng ngày đã làm xong.
pub struct MotDem {
    /// Ngày được xét, tức hôm trước của ngày làm.
    pub ngay: String,
    /// Lúc ghi vào sổ.
    pub luc: String,
    pub viec: Dem,
    pub khoi: Option<u64>,
    /// Trống là không có chữ, hoặc đã bị che.
    pub chu: Option<String>,
}

pub fn so_thuan(p: &[bool]) -> usize {
    let mut n = 0usize;
    for x in p {
        if *x {
            n = n.saturating_add(1);
        }
    }
    n
}

pub fn viet_dem(ngay: &str, d: &Dem, chu_khoi: Option<u64>) -> Json {
    let mut ds: Vec<(Vec<u8>, Json)> = Vec::new();
    let mut them = |khoa: &str, x: Json| ds.push((khoa.as_bytes().to_vec(), x));
    them("ai", chu("tho"));
    them("lenh", chu(d.ten()));
    them("ngay", chu(ngay));
    match d {
        Dem::Nhac(nhac) => {
            let mut m = Vec::new();
            for n in nhac {
                let mut mot = Vec::new();
                mot.push((b"ma".to_vec(), so(n.ma)));
                mot.push((b"nguoi".to_vec(), so(n.nguoi)));
                mot.push((b"dieu".to_vec(), so(n.dieu)));
                m.push(Json::Bo(mot));
            }
            them("nhac", Json::Mang(m));
        }
        Dem::Duyet(phieu, den) => {
            let mut m = Vec::new();
            for p in phieu {
                m.push(Json::DungSai(*p));
            }
            them("phieu", Json::Mang(m));
            them("den_khoi", so(*den));
        }
        Dem::Xin => {}
    }
    if let Some(k) = chu_khoi {
        them("chu", so(k));
    }
    Json::Bo(ds)
}

/// Ngày, việc, và khối chữ đi kèm.
pub fn doc_dem(x: &Json) -> Option<(String, Dem, Option<u64>)> {
    if lay_chu(x, "ai")? != "tho" {
        return None;
    }
    let ten = lay_chu(x, "lenh")?;
    let d = if ten == "nhac" {
        let Json::Mang(ds) = x.lay(b"nhac")? else {
            return None;
        };
        let mut m = Vec::new();
        for n in ds {
            m.push(Nhac { ma: lay_so(n, "ma")?, nguoi: lay_so(n, "nguoi")?, dieu: lay_so(n, "dieu")? });
        }
        Dem::Nhac(m)
    } else if ten == "duyet-ngay" {
        let Json::Mang(ds) = x.lay(b"phieu")? else {
            return None;
        };
        let mut m = Vec::new();
        for p in ds {
            m.push(dung_sai(p)?);
        }
        Dem::Duyet(m, lay_so(x, "den_khoi")?)
    } else if ten == "xet-nguoi" {
        Dem::Xin
    } else {
        return None;
    };
    let khoi = match x.lay(b"chu") {
        Some(_) => Some(lay_so(x, "chu")?),
        None => None,
    };
    Some((String::from(lay_chu(x, "ngay")?), d, khoi))
}
