//! Soi một tệp sổ nhật ký: `soi_so TEP_SO KHOI_DAU`. Chỉ đọc, không ghi gì.
//!
//! In một dòng cùng dạng với `Chuoi.kiem()` của bản Python. Mã thoát 0 là nguyên vẹn, 1 là đứt, 2 là không đọc được tệp.
//! Thêm `--soan` thì soạn lại từng khối từ nội dung của nó và so từng byte với dòng trong tệp.

use chuoi::Duoi;
use chuoi::dong::{doc_khoi, soan};
use chuoi::json::{Json, doc};
use std::process::ExitCode;

fn chu(x: &Json, khoa: &[u8]) -> Option<Vec<u8>> {
    match x.lay(khoa)? {
        Json::Chu(c) => Some(c.clone()),
        _ => None,
    }
}

/// Soạn lại khối từ nội dung, ra đúng dòng cũ thì cách ghi của lõi trùng với bản Python.
fn soan_trung(duoi: &Duoi, dong: &[u8]) -> Option<bool> {
    let x = doc(dong)?;
    let noi = x.lay(b"noi")?;
    let muoi = chu(&x, b"muoi")?;
    if matches!(noi, Json::Rong) && muoi.is_empty() {
        return Some(true);
    }
    let (k, ra) = soan(duoi, &chu(&x, b"luc")?, &chu(&x, b"loai")?, noi, &muoi);
    Some(duoi.nhan(&k).is_some() && ra.len() == dong.len() + 1 && &ra[..dong.len()] == dong)
}

fn main() -> ExitCode {
    let ts: Vec<String> = std::env::args().collect();
    if ts.len() < 3 {
        println!("Cách dùng: soi_so TEP_SO KHOI_DAU [--soan]");
        return ExitCode::from(2);
    }
    let (Ok(so), Ok(dau)) = (std::fs::read(&ts[1]), std::fs::read(&ts[2])) else {
        println!("Không đọc được tệp.");
        return ExitCode::from(2);
    };
    let Some(goc) = doc(&dau).and_then(|x| chu(&x, b"ma")) else {
        println!("Tệp khối đầu hỏng.");
        return ExitCode::from(2);
    };
    let thu_soan = ts.len() > 3 && ts[3] == "--soan";

    let mut het = so.len();
    while het > 0 && so[het - 1] == b'\n' {
        het -= 1;
    }
    let mut duoi = Duoi::dau(goc);
    let mut dau_dong = 0;
    loop {
        let mut cuoi = dau_dong;
        while cuoi < het && so[cuoi] != b'\n' {
            cuoi += 1;
        }
        let dong = &so[dau_dong..cuoi];
        let moi = match doc_khoi(dong) {
            Some(k) => duoi.nhan(&k),
            None => None,
        };
        let Some(moi) = moi else {
            println!("{{\"nguyen\": false, \"khoi\": {}, \"dut\": {}}}", duoi.so(), duoi.so());
            return ExitCode::from(1);
        };
        if thu_soan && soan_trung(&duoi, dong) != Some(true) {
            println!("Soạn lại khối {} ra khác dòng trong tệp.", duoi.so());
            return ExitCode::from(1);
        }
        duoi = moi;
        if cuoi >= het {
            break;
        }
        dau_dong = cuoi + 1;
    }
    println!(
        "{{\"nguyen\": true, \"khoi\": {}, \"cuoi\": \"{}\"}}",
        duoi.so(),
        std::str::from_utf8(duoi.ma()).unwrap_or("")
    );
    ExitCode::SUCCESS
}
