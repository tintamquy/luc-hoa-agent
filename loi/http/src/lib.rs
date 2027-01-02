//! Đọc phần đầu của một yêu cầu HTTP/1.1 và viết câu trả lời.
//!
//! Chặt hơn mức cần: mỗi kết nối một yêu cầu, không nhận gửi từng khúc, dòng nào lệch khuôn thì từ chối cả yêu cầu.
//! Nhờ vậy không có chuyện máy đứng trước hiểu một đằng, lõi hiểu một nẻo.

/// Phần đầu dài nhất, tính cả dòng trống cuối.
pub const DAU_DAI_NHAT: usize = 16_384;
const DAU_NHIEU_NHAT: usize = 64;

/// Những mục chỉ được có một. Hai cái khác nhau thì không biết tin cái nào.
const CHI_MOT: [&str; 9] = ["host", "content-length", "transfer-encoding", "origin", "cookie", "x-ma", "x-ct", "cf-connecting-ip", "x-forwarded-proto"];

pub enum Hong {
    /// Lệch khuôn.
    Sai,
    DauDai,
    ThanDai,
    /// Kiểu gửi hoặc lệnh không nhận.
    KhongNhan,
}

impl Hong {
    pub fn so(&self) -> u16 {
        match self {
            Hong::Sai => 400,
            Hong::DauDai => 431,
            Hong::ThanDai => 413,
            Hong::KhongNhan => 405,
        }
    }
}

pub struct YeuCau {
    /// `true` là POST, `false` là GET.
    pub gui: bool,
    /// Đường dẫn, đã bỏ phần sau dấu hỏi.
    pub duong: String,
    dau: Vec<(String, String)>,
    /// Thân dài bao nhiêu byte.
    pub dai: usize,
}

impl YeuCau {
    pub fn dau(&self, ten: &str) -> &str {
        for x in &self.dau {
            if x.0 == ten {
                return x.1.as_str();
            }
        }
        ""
    }
}

/// Chỗ bắt đầu của thân, nếu phần đầu đã tới đủ.
pub fn het_dau(b: &[u8]) -> Option<usize> {
    let mut i = 3;
    while i < b.len() {
        if b[i] == b'\n' && b[i - 1] == b'\r' && b[i - 2] == b'\n' && b[i - 3] == b'\r' {
            return Some(i + 1);
        }
        i += 1;
    }
    None
}

fn la_ten(c: u8) -> bool {
    c.is_ascii_alphanumeric() || matches!(c, b'-' | b'_' | b'.' | b'!' | b'#' | b'$' | b'%' | b'&' | b'\'' | b'*' | b'+' | b'^' | b'`' | b'|' | b'~')
}

fn thanh_chu(b: &[u8]) -> Option<String> {
    match std::str::from_utf8(b) {
        Ok(c) => Some(String::from(c)),
        Err(_) => None,
    }
}

fn dong_dau(b: &[u8]) -> Result<(bool, String), Hong> {
    let mut cach = Vec::new();
    for i in 0..b.len() {
        if b[i] == b' ' {
            cach.push(i);
        }
    }
    if cach.len() != 2 || cach[0] >= cach[1] || cach[1] >= b.len() {
        return Err(Hong::Sai);
    }
    let (lenh, duong, ban) = (&b[..cach[0]], &b[cach[0] + 1..cach[1]], &b[cach[1] + 1..]);
    if ban != b"HTTP/1.1" && ban != b"HTTP/1.0" {
        return Err(Hong::Sai);
    }
    let gui = if lenh == b"POST" {
        true
    } else if lenh == b"GET" {
        false
    } else {
        return Err(Hong::KhongNhan);
    };
    if duong.is_empty() || duong[0] != b'/' {
        return Err(Hong::Sai);
    }
    let mut het = duong.len();
    for i in 0..duong.len() {
        if duong[i] < 0x21 || duong[i] > 0x7e {
            return Err(Hong::Sai);
        }
        if duong[i] == b'?' && i < het {
            het = i;
        }
    }
    match thanh_chu(&duong[..het]) {
        Some(d) => Ok((gui, d)),
        None => Err(Hong::Sai),
    }
}

fn mot_dau(b: &[u8]) -> Option<(String, String)> {
    let mut hai = 0;
    while hai < b.len() && b[hai] != b':' {
        if !la_ten(b[hai]) {
            return None;
        }
        hai += 1;
    }
    if hai == 0 || hai >= b.len() {
        return None;
    }
    for i in hai + 1..b.len() {
        if (b[i] < 0x20 && b[i] != b'\t') || b[i] == 0x7f {
            return None;
        }
    }
    let ten = thanh_chu(&b[..hai])?.to_lowercase();
    let gia = thanh_chu(&b[hai + 1..])?;
    Some((ten, String::from(gia.trim())))
}

fn doc_dai(c: &str) -> Result<usize, Hong> {
    if c.is_empty() {
        return Err(Hong::Sai);
    }
    for b in c.as_bytes() {
        if !b.is_ascii_digit() {
            return Err(Hong::Sai);
        }
    }
    if c.len() > 9 {
        return Err(Hong::ThanDai);
    }
    c.parse().map_err(|_| Hong::Sai)
}

/// Đọc phần đầu. `b` kết thúc bằng dòng trống.
pub fn doc_dau(b: &[u8]) -> Result<YeuCau, Hong> {
    let mut dong: Vec<(usize, usize)> = Vec::new();
    let mut tu = 0;
    let mut i = 0;
    while i < b.len() {
        if b[i] == b'\n' {
            if i == 0 || b[i - 1] != b'\r' || i - 1 < tu {
                return Err(Hong::Sai);
            }
            dong.push((tu, i - 1));
            tu = i + 1;
        } else if b[i] == b'\r' && (i + 1 >= b.len() || b[i + 1] != b'\n') {
            return Err(Hong::Sai);
        }
        i += 1;
    }
    // Dòng lệnh, các mục, rồi một dòng trống.
    let so = dong.len();
    if so < 2 || dong[so - 1].0 != dong[so - 1].1 {
        return Err(Hong::Sai);
    }
    if so - 2 > DAU_NHIEU_NHAT {
        return Err(Hong::DauDai);
    }
    let (gui, duong) = dong_dau(&b[dong[0].0..dong[0].1])?;
    let mut dau: Vec<(String, String)> = Vec::new();
    for j in 1..so - 1 {
        let Some(x) = mot_dau(&b[dong[j].0..dong[j].1]) else {
            return Err(Hong::Sai);
        };
        for ten in CHI_MOT {
            if x.0 == ten {
                for y in &dau {
                    if y.0 == x.0 {
                        return Err(Hong::Sai);
                    }
                }
            }
        }
        dau.push(x);
    }
    let mut y = YeuCau { gui, duong, dau, dai: 0 };
    for x in &y.dau {
        if x.0 == "transfer-encoding" {
            return Err(Hong::KhongNhan);
        }
        if x.0 == "content-length" {
            y.dai = doc_dai(&x.1)?;
            break;
        }
    }
    // Hai mục trên có cả hai thì mục nào đứng trước cũng vậy: gửi từng khúc là từ chối.
    if !y.dau("transfer-encoding").is_empty() {
        return Err(Hong::KhongNhan);
    }
    Ok(y)
}

fn ly_do(so: u16) -> &'static str {
    match so {
        200 => "OK",
        301 => "Moved Permanently",
        400 => "Bad Request",
        401 => "Unauthorized",
        403 => "Forbidden",
        404 => "Not Found",
        405 => "Method Not Allowed",
        408 => "Request Timeout",
        409 => "Conflict",
        413 => "Content Too Large",
        421 => "Misdirected Request",
        422 => "Unprocessable Content",
        429 => "Too Many Requests",
        431 => "Request Header Fields Too Large",
        503 => "Service Unavailable",
        _ => "Error",
    }
}

fn sach(c: &str) -> bool {
    for b in c.as_bytes() {
        if *b < 0x20 || *b == 0x7f {
            return false;
        }
    }
    true
}

/// Câu trả lời trọn vẹn. Mục nào có ký tự xuống dòng thì bỏ, để không ai chen thêm được mục khác.
pub fn viet_tra_loi(so: u16, dau: &[(&str, String)], than: &[u8]) -> Vec<u8> {
    let mut c = format!("HTTP/1.1 {} {}\r\n", so, ly_do(so));
    for x in dau {
        if sach(x.0) && sach(&x.1) {
            c.push_str(&format!("{}: {}\r\n", x.0, x.1));
        }
    }
    c.push_str(&format!("content-length: {}\r\nconnection: close\r\n\r\n", than.len()));
    let mut ra = c.into_bytes();
    ra.extend_from_slice(than);
    ra
}