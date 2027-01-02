//! Chương trình thử cả công ty: `chay_thu TEP_SO KHOI_DAU HAT_MUOI TEP_LENH`. Chỉ dùng với sổ giả.
//!
//! Phép chung: `["hoi-phep"]`, `["phep", phiếu, lời]`, `["rut-phep", người hoặc null, lý do hoặc null]`.
//! Nhân sự: `["lap", [người]]`, `["xin", người, phiếu, lý do]`, `["duyet", số, đồng ý]`, `["tran", tên, số]`, `["luot", ngày, tên]`, `["ngay", ngày]`, `["chia", ma, người, tên việc]`, `["doi", ma, người, lý do]`.
//! Mỗi dòng lệnh là một bộ JSON: `["giao", đề]`, `["bao", ma, phiên, chữ]`, `["lam", ma, ai, {lenh, ...}, chữ hoặc null]` hoặc `["che", khối, lý do]`.
//! Việc hằng ngày: `["dem", {nội dung khối, không có chu}, chữ hoặc null]`. Đổi giờ cho các lệnh sau: `["luc", "NNNN-TT-NN GG:PP:GG"]`.
//! Sao lưu: `["soi", null]` soi sổ trên đĩa, `["soi", n]` soi sau khi làm hỏng byte thứ n, n lớn hơn sổ thì bỏ khối cuối, `["sao", tệp]` chép ra tệp khác, `["khac", tệp]` hỏi sổ đang mở có không nối tiếp bản sao đó.
//! In ra mỗi lệnh một dòng `1` hoặc `0`, rồi một dòng JSON kể mọi việc.

use chuoi::json::{Json, doc, viet};
use cong_ty::hang_ngay::{doc_dem, viet_dem};
use cong_ty::nhan_su::{Buoc, doc_ds_nguoi, doc_nguoi};
use cong_ty::su_kien::{doc_ai, doc_lenh, doc_phieu};
use cong_ty::{CongTy, Muoi};
use luat::Trang;
use std::process::ExitCode;

fn chu(x: &Json) -> Option<&str> {
    match x {
        Json::Chu(c) => std::str::from_utf8(c).ok(),
        _ => None,
    }
}

fn so(x: &Json) -> Option<u64> {
    match x {
        Json::So(c) => std::str::from_utf8(c).ok()?.parse().ok(),
        _ => None,
    }
}

fn mot_lenh(c: &mut CongTy, dau: &[u8], gio: &mut String, x: &Json) -> Option<bool> {
    let luc = &gio.clone();
    let Json::Mang(ds) = x else {
        return None;
    };
    let ten = chu(ds.first()?)?;
    if ten == "luc" && ds.len() == 2 {
        *gio = String::from(chu(&ds[1])?);
        return Some(true);
    }
    if (ten == "soi" || ten == "sao" || ten == "khac") && ds.len() == 2 {
        let mut b = c.doc_so().ok()?;
        if ten == "sao" {
            return Some(so_dia::sao(chu(&ds[1])?, &b).is_ok());
        }
        if ten == "khac" {
            return Some(so_dia::khac_ban_sao(dau, &std::fs::read(chu(&ds[1])?).ok()?, &b));
        }
        if let Some(n) = so(&ds[1]) {
            let n = usize::try_from(n).ok()?;
            if n >= b.len() {
                // Bỏ trọn khối cuối, nên phần còn lại vẫn nối đúng.
                b.pop();
                while b.last().is_some_and(|x| *x != b'\n') {
                    b.pop();
                }
            } else {
                b[n] = b[n] ^ 1;
            }
        }
        return Some(so_dia::soi(dau, &b, c.so_khoi(), &c.ma_cuoi()).is_ok());
    }
    if ten == "dem" && ds.len() == 3 {
        let (ngay, d, _) = doc_dem(&ds[1])?;
        return Some(c.dem(luc, &ngay, d, chu(&ds[2])).is_ok());
    }
    if ten == "giao" && ds.len() == 2 {
        return Some(c.giao(luc, chu(&ds[1])?).is_ok());
    }
    if ten == "che" && ds.len() == 3 {
        return Some(c.che(luc, so(&ds[1])?, chu(&ds[2])?).is_ok());
    }
    if ten == "chia" && ds.len() == 4 {
        let ma = usize::try_from(so(&ds[1])?).ok()?;
        return Some(c.chia(luc, ma, so(&ds[2])?, chu(&ds[3])?).is_ok());
    }
    if ten == "doi" && ds.len() == 4 {
        let ma = usize::try_from(so(&ds[1])?).ok()?;
        return Some(c.doi_nguoi(luc, ma, so(&ds[2])?, chu(&ds[3])?).is_ok());
    }
    if ten == "bao" && ds.len() == 4 {
        let ma = usize::try_from(so(&ds[1])?).ok()?;
        return Some(c.bao(luc, ma, so(&ds[2])?, chu(&ds[3])?).is_ok());
    }
    if ten == "luot" && ds.len() == 3 {
        return Some(c.xin_luot(luc, chu(&ds[1])?, chu(&ds[2])?).is_ok());
    }
    if ten == "xin" && ds.len() == 4 {
        return Some(c.nhan_su(luc, Buoc::Xin(doc_nguoi(&ds[1])?, doc_phieu(&ds[2])?), chu(&ds[3])).is_ok());
    }
    if ten == "phep" && ds.len() == 3 {
        return Some(c.nhan_su(luc, Buoc::Phep(doc_phieu(&ds[1])?), chu(&ds[2])).is_ok());
    }
    if ten == "rut-phep" && ds.len() == 3 {
        return Some(c.nhan_su(luc, Buoc::RutPhep(so(&ds[1])), chu(&ds[2])).is_ok());
    }
    let b = if ten == "hoi-phep" && ds.len() == 1 {
        Some(Buoc::HoiPhep)
    } else if ten == "lap" && ds.len() == 2 {
        Some(Buoc::Lap(doc_ds_nguoi(&ds[1])?))
    } else if ten == "duyet" && ds.len() == 3 {
        Some(Buoc::Duyet(so(&ds[1])?, matches!(ds[2], Json::DungSai(true))))
    } else if ten == "tran" && ds.len() == 3 {
        Some(Buoc::Tran(String::from(chu(&ds[1])?), u32::try_from(so(&ds[2])?).ok()?))
    } else if ten == "ngay" && ds.len() == 2 {
        Some(Buoc::Ngay(String::from(chu(&ds[1])?)))
    } else {
        None
    };
    if let Some(b) = b {
        return Some(c.nhan_su(luc, b, None).is_ok());
    }
    if ten != "lam" || ds.len() != 5 {
        return None;
    }
    let ma = usize::try_from(so(&ds[1])?).ok()?;
    Some(c.lam(luc, ma, doc_ai(chu(&ds[2])?)?, doc_lenh(&ds[3])?, chu(&ds[4])).is_ok())
}

fn ten_trang(t: Trang) -> &'static str {
    match t {
        Trang::ChuaChia => "ChuaChia",
        Trang::ChoPhieu => "ChoPhieu",
        Trang::ChuaThuan => "ChuaThuan",
        Trang::Moi => "Moi",
        Trang::ChoGiamDoc => "ChoGiamDoc",
        Trang::ChoClaude => "ChoClaude",
        Trang::Xong => "Xong",
        Trang::Dung => "Dung",
        Trang::DaBo => "DaBo",
    }
}

fn so_json(n: u64) -> Json {
    Json::So(n.to_string().into_bytes())
}

/// Mỗi việc: trạng thái, phiên, bốn phiếu, số lần hỏng, đã từng xong, các khối chữ và chữ.
fn ke(c: &CongTy) -> Vec<u8> {
    let mut ds = Vec::new();
    for ma in 0..c.so_viec() {
        if let Some((v, h)) = c.xem(ma) {
            let p = v.phieu();
            let mut m = Vec::new();
            m.push(Json::Chu(ten_trang(v.trang()).as_bytes().to_vec()));
            m.push(so_json(v.phien()));
            m.push(Json::DungSai(p.minh_an));
            m.push(Json::DungSai(p.kosalla));
            m.push(Json::DungSai(p.dieu_am));
            m.push(Json::DungSai(p.tri_quang));
            m.push(so_json(v.hong() as u64));
            m.push(Json::DungSai(h.da_tung_xong));
            m.push(match h.nguoi {
                Some(n) => so_json(n as u64),
                None => Json::Rong,
            });
            for k in &h.kem {
                m.push(so_json(k.khoi));
                m.push(match &k.chu {
                    Some(c) => Json::Chu(c.as_bytes().to_vec()),
                    None => Json::Rong,
                });
            }
            ds.push(Json::Mang(m));
        }
    }
    let ns = c.xem_nhan_su();
    let (mut nguoi, mut xin, mut luot) = (Vec::new(), Vec::new(), Vec::new());
    for n in &ns.ds {
        nguoi.push(Json::Chu(n.ten.as_bytes().to_vec()));
    }
    for i in 0..ns.xin.len() {
        xin.push(match ns.xin[i].dong_y {
            Some(b) => Json::DungSai(b),
            None => Json::Rong,
        });
        xin.push(match &c.ly_do_xin()[i].1 {
            Some(l) => Json::Chu(l.as_bytes().to_vec()),
            None => Json::Rong,
        });
    }
    for m in &ns.mo_hinh {
        luot.push(so_json(m.tran as u64));
        luot.push(so_json(m.da_dung(&ns.ngay) as u64));
    }
    let mut dem = Vec::new();
    for d in c.xem_dem() {
        dem.push(viet_dem(&d.ngay, &d.viec, d.khoi));
        dem.push(match &d.chu {
            Some(c) => Json::Chu(c.as_bytes().to_vec()),
            None => Json::Rong,
        });
    }
    let mut tat = Vec::new();
    tat.push(Json::Mang(ds));
    tat.push(Json::Mang(nguoi));
    tat.push(Json::Mang(xin));
    tat.push(Json::Mang(luot));
    tat.push(Json::Mang(dem));
    tat.push(Json::Chu(c.nhat_ky_ngay("2027-01-01").as_bytes().to_vec()));
    let (mut phep, mut dau) = (Vec::new(), Vec::new());
    phep.push(Json::DungSai(ns.phep_co().is_some()));
    phep.push(Json::DungSai(ns.phep_hoi));
    for x in c.ly_do_phep() {
        phep.push(so_json(x.0));
        phep.push(match &x.1 {
            Some(l) => Json::Chu(l.as_bytes().to_vec()),
            None => Json::Rong,
        });
    }
    for ma in 0..c.so_viec() {
        if let Some((v, _)) = c.xem(ma) {
            let mut m = Vec::new();
            m.push(Json::DungSai(v.chung()));
            m.push(Json::DungSai(v.rieng()));
            dau.push(Json::Mang(m));
        }
    }
    tat.push(Json::Mang(phep));
    tat.push(Json::Mang(dau));
    let mut ra = Vec::new();
    viet(&Json::Mang(tat), false, &mut ra);
    ra
}

fn main() -> ExitCode {
    let ts: Vec<String> = std::env::args().collect();
    if ts.len() != 5 {
        println!("Cách dùng: chay_thu TEP_SO KHOI_DAU HAT_MUOI TEP_LENH");
        return ExitCode::from(2);
    }
    let (Ok(dau), Ok(lenh)) = (std::fs::read(&ts[2]), std::fs::read(&ts[4])) else {
        println!("Không đọc được tệp.");
        return ExitCode::from(2);
    };
    // "may" là dùng muối ngẫu nhiên thật của máy.
    let muoi = match ts[3].parse() {
        Ok(n) => Muoi::Thu(n),
        Err(_) => Muoi::May,
    };
    let mut c = match CongTy::mo(&ts[1], &dau, "2027-01-01 00:00:00", muoi) {
        Ok(c) => c,
        Err(l) => {
            println!("{}", l.noi());
            return ExitCode::from(1);
        }
    };
    let mut gio = String::from("2027-01-01 00:00:00");
    for dong in lenh.split(|c| *c == b'\n') {
        if dong.is_empty() {
            continue;
        }
        match doc(dong).and_then(|x| mot_lenh(&mut c, &dau, &mut gio, &x)) {
            Some(duoc) => println!("{}", if duoc { 1 } else { 0 }),
            None => {
                println!("Lệnh không hiểu.");
                return ExitCode::from(2);
            }
        }
    }
    println!("{}", String::from_utf8(ke(&c)).unwrap_or_default());
    ExitCode::SUCCESS
}
