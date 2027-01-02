//! Một dòng "viec" trong sổ: ai ra lệnh gì cho việc nào.
//!
//! Chữ do người hay AI viết không nằm ở đây mà nằm ở khối "chu" riêng, dòng này chỉ ghi số khối.
//! Nhờ vậy che chữ đi rồi vẫn dựng lại được mọi việc.

use chuoi::json::Json;
use luat::{Ai, Lenh};
use nguyen_tac::Phieu;

pub enum SuKien {
    /// Việc mới. Số phải đúng bằng số việc đang có.
    Giao { ma: u64, chu: u64 },
    Lam { ma: u64, ai: Ai, lenh: Lenh, chu: Option<u64>, nguoi: Option<u64> },
    /// Claude ở máy khác báo kết quả của việc đang chờ nó. Trạng thái của việc không đổi, vẫn đợi giám đốc.
    Bao { ma: u64, phien: u64, chu: u64 },
}

pub(crate) fn so(n: u64) -> Json {
    Json::So(n.to_string().into_bytes())
}

pub(crate) fn chu(c: &str) -> Json {
    Json::Chu(c.as_bytes().to_vec())
}

pub(crate) fn lay_so(x: &Json, khoa: &str) -> Option<u64> {
    match x.lay(khoa.as_bytes())? {
        Json::So(c) => std::str::from_utf8(c).ok()?.parse().ok(),
        _ => None,
    }
}

pub(crate) fn lay_chu<'a>(x: &'a Json, khoa: &str) -> Option<&'a str> {
    match x.lay(khoa.as_bytes())? {
        Json::Chu(c) => std::str::from_utf8(c).ok(),
        _ => None,
    }
}

pub(crate) fn dung_sai(x: &Json) -> Option<bool> {
    match x {
        Json::DungSai(b) => Some(*b),
        _ => None,
    }
}

/// Bốn phiếu theo thứ tự Minh An, Kosalla, Diệu Âm, Trí Quang.
pub fn doc_phieu(x: &Json) -> Option<Phieu> {
    let Json::Mang(ds) = x else {
        return None;
    };
    if ds.len() != 4 {
        return None;
    }
    Some(Phieu {
        minh_an: dung_sai(&ds[0])?,
        kosalla: dung_sai(&ds[1])?,
        dieu_am: dung_sai(&ds[2])?,
        tri_quang: dung_sai(&ds[3])?,
    })
}

pub(crate) fn viet_phieu(p: Phieu) -> Json {
    let mut b = Vec::new();
    b.push(Json::DungSai(p.minh_an));
    b.push(Json::DungSai(p.kosalla));
    b.push(Json::DungSai(p.dieu_am));
    b.push(Json::DungSai(p.tri_quang));
    Json::Mang(b)
}

pub fn doc_ai(c: &str) -> Option<Ai> {
    if c == "giam-doc" {
        Some(Ai::GiamDoc)
    } else if c == "tho" {
        Some(Ai::Tho)
    } else if c == "ban" {
        Some(Ai::BanQuanTri)
    } else if c == "may" {
        Some(Ai::MayChu)
    } else {
        None
    }
}

fn ten_ai(ai: Ai) -> &'static str {
    match ai {
        Ai::GiamDoc => "giam-doc",
        Ai::Tho => "tho",
        Ai::BanQuanTri => "ban",
        Ai::MayChu => "may",
    }
}

pub fn doc_lenh(x: &Json) -> Option<Lenh> {
    let ten = lay_chu(x, "lenh")?;
    Some(if ten == "chia" {
        Lenh::Chia
    } else if ten == "bo-phieu" {
        Lenh::BoPhieu(lay_so(x, "phien")?, doc_phieu(x.lay(b"phieu")?)?)
    } else if ten == "theo-phep" {
        Lenh::TheoPhep(lay_so(x, "phien")?, doc_phieu(x.lay(b"phieu")?)?)
    } else if ten == "xin-rieng" {
        Lenh::XinRieng(lay_so(x, "phien")?)
    } else if ten == "nop" {
        Lenh::Nop(lay_so(x, "phien")?, dung_sai(x.lay(b"ngoai")?)?)
    } else if ten == "hong" {
        Lenh::Hong(lay_so(x, "phien")?)
    } else if ten == "nhan" {
        Lenh::Nhan
    } else if ten == "sua" {
        Lenh::Sua(u32::try_from(lay_so(x, "so_chu")?).ok()?)
    } else if ten == "dung" {
        Lenh::DungLai
    } else if ten == "bo" {
        Lenh::Bo
    } else {
        return None;
    })
}

pub fn doc_su_kien(x: &Json) -> Option<SuKien> {
    let ma = lay_so(x, "ma")?;
    if lay_chu(x, "lenh")? == "giao" {
        // Chỉ giám đốc giao được việc.
        if lay_chu(x, "ai")? != ten_ai(Ai::GiamDoc) {
            return None;
        }
        return Some(SuKien::Giao { ma, chu: lay_so(x, "chu")? });
    }
    if lay_chu(x, "lenh")? == "bao" {
        if lay_chu(x, "ai")? != ten_ai(Ai::Tho) || x.lay(b"nguoi").is_some() {
            return None;
        }
        return Some(SuKien::Bao { ma, phien: lay_so(x, "phien")?, chu: lay_so(x, "chu")? });
    }
    let chu = match x.lay(b"chu") {
        Some(_) => Some(lay_so(x, "chu")?),
        None => None,
    };
    let nguoi = match x.lay(b"nguoi") {
        Some(_) => Some(lay_so(x, "nguoi")?),
        None => None,
    };
    Some(SuKien::Lam { ma, nguoi, ai: doc_ai(lay_chu(x, "ai")?)?, lenh: doc_lenh(x)?, chu })
}

pub fn viet_su_kien(sk: &SuKien) -> Json {
    let mut ds: Vec<(Vec<u8>, Json)> = Vec::new();
    let mut them = |khoa: &str, x: Json| ds.push((khoa.as_bytes().to_vec(), x));
    match sk {
        SuKien::Giao { ma, chu: c } => {
            them("ma", so(*ma));
            them("ai", chu("giam-doc"));
            them("lenh", chu("giao"));
            them("chu", so(*c));
        }
        SuKien::Bao { ma, phien, chu: c } => {
            them("ma", so(*ma));
            them("ai", chu(ten_ai(Ai::Tho)));
            them("lenh", chu("bao"));
            them("phien", so(*phien));
            them("chu", so(*c));
        }
        SuKien::Lam { ma, ai, lenh, chu: c, nguoi } => {
            them("ma", so(*ma));
            them("ai", chu(ten_ai(*ai)));
            match *lenh {
                Lenh::Chia => them("lenh", chu("chia")),
                Lenh::BoPhieu(phien, p) => {
                    them("lenh", chu("bo-phieu"));
                    them("phien", so(phien));
                    them("phieu", viet_phieu(p));
                }
                Lenh::TheoPhep(phien, p) => {
                    them("lenh", chu("theo-phep"));
                    them("phien", so(phien));
                    them("phieu", viet_phieu(p));
                }
                Lenh::XinRieng(phien) => {
                    them("lenh", chu("xin-rieng"));
                    them("phien", so(phien));
                }
                Lenh::Nop(phien, ngoai) => {
                    them("lenh", chu("nop"));
                    them("phien", so(phien));
                    them("ngoai", Json::DungSai(ngoai));
                }
                Lenh::Hong(phien) => {
                    them("lenh", chu("hong"));
                    them("phien", so(phien));
                }
                Lenh::Nhan => them("lenh", chu("nhan")),
                Lenh::Sua(n) => {
                    them("lenh", chu("sua"));
                    them("so_chu", so(n as u64));
                }
                Lenh::DungLai => them("lenh", chu("dung")),
                Lenh::Bo => them("lenh", chu("bo")),
            }
            if let Some(n) = nguoi {
                them("nguoi", so(*n));
            }
            if let Some(c) = c {
                them("chu", so(*c));
            }
        }
    }
    Json::Bo(ds)
}
