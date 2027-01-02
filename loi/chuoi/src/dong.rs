//! Một dòng trong tệp sổ thành một `Khoi`, và ngược lại.

use crate::json::{Json, doc, viet};
use crate::{Duoi, Khoi, dau_de, ma_cua};

/// Khối phải có đúng tám mục này.
const SO_MUC: usize = 8;

fn chu_cua<'a>(x: &'a Json, khoa: &[u8]) -> Option<&'a [u8]> {
    match x.lay(khoa)? {
        Json::Chu(chu) => Some(chu.as_slice()),
        _ => None,
    }
}

/// Mã băm là đúng 64 chữ số mười sáu viết thường. Nhờ vậy ghép vào phần được băm mà không sợ lẫn dấu ngoặc.
fn ma_bam(x: &Json, khoa: &[u8]) -> Option<Vec<u8>> {
    let chu = chu_cua(x, khoa)?;
    if chu.len() != 64 {
        return None;
    }
    for &c in chu {
        if !matches!(c, b'0'..=b'9' | b'a'..=b'f') {
            return None;
        }
    }
    Some(chu.to_vec())
}

fn so_khoi(x: &Json) -> Option<u64> {
    let chu = match x.lay(b"so")? {
        Json::So(chu) => chu,
        _ => return None,
    };
    let mut n: u64 = 0;
    for &c in chu {
        if !c.is_ascii_digit() {
            return None;
        }
        n = n.checked_mul(10)?.checked_add((c - b'0') as u64)?;
    }
    Some(n)
}

fn nguyen_dang(x: &Json) -> Vec<u8> {
    let mut ra = Vec::new();
    viet(x, true, &mut ra);
    ra
}

/// Muối đứng trước, rồi tới nội dung đã xếp khoá.
fn muoi_va_noi(muoi: &[u8], noi: &Json) -> Vec<u8> {
    let mut ra = muoi.to_vec();
    viet(noi, true, &mut ra);
    ra
}

/// Dòng hỏng thì trả về trống, không bao giờ sập.
pub fn doc_khoi(dong: &[u8]) -> Option<Khoi> {
    let x = doc(dong)?;
    if let Json::Bo(ds) = &x {
        if ds.len() != SO_MUC {
            return None;
        }
    }
    let muoi = chu_cua(&x, b"muoi")?;
    if !muoi.is_ascii() {
        return None;
    }
    let noi = x.lay(b"noi")?;
    let bi_che = matches!(noi, Json::Rong) && muoi.is_empty();
    Some(Khoi {
        so: so_khoi(&x)?,
        luc: nguyen_dang(x.lay(b"luc")?),
        loai: nguyen_dang(x.lay(b"loai")?),
        noi_ma: ma_bam(&x, b"noi_ma")?,
        truoc: ma_bam(&x, b"truoc")?,
        ma: ma_bam(&x, b"ma")?,
        noi: if bi_che { None } else { Some(muoi_va_noi(muoi, noi)) },
    })
}

/// Soạn khối kế tiếp sau `duoi`. Trả về khối và dòng để ghi, có dấu xuống dòng ở cuối.
/// Người gọi vẫn phải đưa khối qua `Duoi::nhan` rồi mới được ghi dòng.
pub fn soan(duoi: &Duoi, luc: &[u8], loai: &[u8], noi: &Json, muoi: &[u8]) -> (Khoi, Vec<u8>) {
    let than = muoi_va_noi(muoi, noi);
    let mut k = Khoi {
        so: duoi.so(),
        luc: nguyen_dang(&Json::Chu(luc.to_vec())),
        loai: nguyen_dang(&Json::Chu(loai.to_vec())),
        noi_ma: ma_cua(&than),
        truoc: duoi.ma().to_vec(),
        ma: Vec::new(),
        noi: Some(than),
    };
    k.ma = ma_cua(&dau_de(&k));
    let mut ra = format!("{{\"so\":{},\"luc\":", k.so).into_bytes();
    ra.extend_from_slice(&k.luc);
    ra.extend_from_slice(b",\"loai\":");
    ra.extend_from_slice(&k.loai);
    ra.extend_from_slice(b",\"noi\":");
    viet(noi, false, &mut ra);
    ra.extend_from_slice(b",\"muoi\":");
    viet(&Json::Chu(muoi.to_vec()), false, &mut ra);
    ra.extend_from_slice(b",\"noi_ma\":\"");
    ra.extend_from_slice(&k.noi_ma);
    ra.extend_from_slice(b"\",\"truoc\":\"");
    ra.extend_from_slice(&k.truoc);
    ra.extend_from_slice(b"\",\"ma\":\"");
    ra.extend_from_slice(&k.ma);
    ra.extend_from_slice(b"\"}\n");
    (k, ra)
}
