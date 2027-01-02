//! Giờ Việt Nam từ đồng hồ máy. Máy phải bật đồng bộ giờ qua mạng (NTP).

use std::time::{SystemTime, UNIX_EPOCH};

const LECH: u64 = 7 * 3600;
/// Cuối năm 9999.
const XA_NHAT: u64 = 253_402_214_400;

pub struct Gio {
    /// Giây từ 1970, giờ quốc tế.
    pub giay: u64,
    /// `NNNN-TT-NN`
    pub ngay: String,
    /// `GG:PP`
    pub phut: String,
    /// Ghi vào sổ.
    pub luc: String,
}

/// Ngày trong lịch từ số ngày kể từ 1970.
fn lich(so: u64) -> (u64, u64, u64) {
    let z = so.saturating_add(719_468);
    let (ky, trong) = (z / 146_097, z % 146_097);
    let nam = (trong + trong / 36_524).saturating_sub(trong / 1_460 + trong / 146_096) / 365;
    let thu = (trong + nam / 100).saturating_sub(365 * nam + nam / 4);
    let m = (5 * thu + 2) / 153;
    let ngay = thu.saturating_sub((153 * m + 2) / 5) + 1;
    let thang = if m < 10 { m + 3 } else { m - 9 };
    let qua = if thang <= 2 { 1 } else { 0 };
    (nam + ky.saturating_mul(400).saturating_add(qua), thang, ngay)
}

pub fn bay_gio() -> Gio {
    let giay = match SystemTime::now().duration_since(UNIX_EPOCH) {
        Ok(d) => d.as_secs().min(XA_NHAT),
        Err(_) => 0,
    };
    let s = giay.saturating_add(LECH);
    let (nam, thang, ngay) = lich(s / 86_400);
    let (g, p, x) = (s % 86_400 / 3600, s % 3600 / 60, s % 60);
    let ngay = format!("{nam:04}-{thang:02}-{ngay:02}");
    let luc = format!("{ngay} {g:02}:{p:02}:{x:02}");
    Gio { giay, ngay, phut: format!("{g:02}:{p:02}"), luc }
}