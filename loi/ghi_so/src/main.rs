//! Chương trình thử phần ghi sổ: `ghi_so TEP_SO KHOI_DAU LUC MUOI TEP_LENH`.
//!
//! Mỗi dòng lệnh là một bộ JSON: `["them", luc, loai, noi, muoi]` hoặc `["che", so, luc, ly_do, muoi]`, thêm `["giu"]` để giữ khoá chờ bàn phím.
//! Muối do người gọi đưa vào để so được từng byte với bản Python. Chỉ dùng với sổ giả.

use chuoi::json::{Json, doc};
use so_dia::{Loi, So};
use std::process::ExitCode;

fn chu(x: &Json) -> Option<String> {
    match x {
        Json::Chu(c) => String::from_utf8(c.clone()).ok(),
        _ => None,
    }
}

fn so_nguyen(x: &Json) -> Option<u64> {
    match x {
        Json::So(c) => std::str::from_utf8(c).ok()?.parse().ok(),
        _ => None,
    }
}

fn lam(so: &mut So, ds: &[Json]) -> Option<Result<(), Loi>> {
    let ten = chu(ds.first()?)?;
    if ten == "giu" {
        let mut dong = String::new();
        println!("đang giữ");
        let _ = std::io::stdin().read_line(&mut dong);
        return Some(Ok(()));
    }
    if ds.len() != 5 {
        return None;
    }
    if ten == "them" {
        return Some(so.them(&chu(&ds[1])?, &chu(&ds[2])?, &ds[3], &chu(&ds[4])?));
    }
    Some(so.che(so_nguyen(&ds[1])?, &chu(&ds[2])?, &chu(&ds[3])?, &chu(&ds[4])?))
}

fn main() -> ExitCode {
    let ts: Vec<String> = std::env::args().collect();
    if ts.len() != 6 {
        println!("Cách dùng: ghi_so TEP_SO KHOI_DAU LUC MUOI TEP_LENH");
        return ExitCode::from(2);
    }
    let (Ok(dau), Ok(lenh)) = (std::fs::read(&ts[2]), std::fs::read(&ts[5])) else {
        println!("Không đọc được tệp.");
        return ExitCode::from(2);
    };
    let mut so = match So::mo(&ts[1], &dau, &ts[3], &ts[4]) {
        Ok(so) => so,
        Err(l) => {
            println!("{}", l.noi());
            return ExitCode::from(1);
        }
    };
    for dong in lenh.split(|c| *c == b'\n') {
        if dong.is_empty() {
            continue;
        }
        let ket = match doc(dong) {
            Some(Json::Mang(ds)) => lam(&mut so, &ds),
            _ => None,
        };
        match ket {
            Some(Ok(())) => {}
            Some(Err(l)) => println!("{}", l.noi()),
            None => {
                println!("Lệnh không hiểu.");
                return ExitCode::from(2);
            }
        }
    }
    println!("{} {}", so.so_khoi(), so.ma_cuoi());
    ExitCode::SUCCESS
}
