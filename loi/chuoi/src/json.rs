//! Đọc và viết JSON đúng như `json` của Python đã ghi ra sổ.
//!
//! Chặt hơn Python ở vài chỗ: không nhận NaN, số viết lệch dạng thì giữ nguyên chữ nên mã băm sẽ lệch, và chỉ lồng tới `SAU` tầng.

/// Lồng sâu hơn thế này thì từ chối, để không tràn ngăn xếp.
const SAU: usize = 100;
/// Một bộ nhiều mục hơn thế này thì từ chối. Tìm khoá trùng phải so từng cặp, nên bộ quá lớn sẽ chiếm máy rất lâu.
const MUC: usize = 200;

pub enum Json {
    Rong,
    DungSai(bool),
    /// Số giữ nguyên dạng chữ.
    So(Vec<u8>),
    Chu(Vec<u8>),
    Mang(Vec<Json>),
    Bo(Vec<(Vec<u8>, Json)>),
}

impl Json {
    pub fn lay(&self, khoa: &[u8]) -> Option<&Json> {
        if let Json::Bo(ds) = self {
            for muc in ds {
                if muc.0.as_slice() == khoa {
                    return Some(&muc.1);
                }
            }
        }
        None
    }
}

/// Đọc trọn một giá trị. Còn thừa chữ nào phía sau cũng là hỏng.
pub fn doc(b: &[u8]) -> Option<Json> {
    if std::str::from_utf8(b).is_err() {
        return None;
    }
    let mut may = May { b, i: 0 };
    may.trang();
    let x = may.gia_tri(0)?;
    may.trang();
    if may.i == b.len() { Some(x) } else { None }
}

struct May<'a> {
    b: &'a [u8],
    i: usize,
}

impl<'a> May<'a> {
    fn nhin(&self) -> u8 {
        if self.i < self.b.len() { self.b[self.i] } else { 0 }
    }

    fn trang(&mut self) {
        while self.i < self.b.len() && matches!(self.b[self.i], b' ' | b'\t' | b'\n' | b'\r') {
            self.i += 1;
        }
    }

    fn an(&mut self, c: u8) -> Option<()> {
        if self.i < self.b.len() && self.b[self.i] == c {
            self.i += 1;
            Some(())
        } else {
            None
        }
    }

    fn chu_co_san(&mut self, chu: &[u8], x: Json) -> Option<Json> {
        for &c in chu {
            self.an(c)?;
        }
        Some(x)
    }

    fn gia_tri(&mut self, sau: usize) -> Option<Json> {
        if sau > SAU {
            return None;
        }
        match self.nhin() {
            b'n' => self.chu_co_san(b"null", Json::Rong),
            b't' => self.chu_co_san(b"true", Json::DungSai(true)),
            b'f' => self.chu_co_san(b"false", Json::DungSai(false)),
            b'"' => Some(Json::Chu(self.chu()?)),
            b'[' => self.mang(sau),
            b'{' => self.bo(sau),
            _ => self.so(),
        }
    }

    fn mang(&mut self, sau: usize) -> Option<Json> {
        self.an(b'[')?;
        let mut ds = Vec::new();
        self.trang();
        if self.nhin() == b']' {
            self.i += 1;
            return Some(Json::Mang(ds));
        }
        loop {
            self.trang();
            let x = self.gia_tri(sau + 1)?;
            ds.push(x);
            self.trang();
            if self.nhin() == b',' {
                self.i += 1;
            } else {
                self.an(b']')?;
                return Some(Json::Mang(ds));
            }
        }
    }

    fn bo(&mut self, sau: usize) -> Option<Json> {
        self.an(b'{')?;
        let mut ds: Vec<(Vec<u8>, Json)> = Vec::new();
        self.trang();
        if self.nhin() == b'}' {
            self.i += 1;
            return Some(Json::Bo(ds));
        }
        loop {
            self.trang();
            if ds.len() >= MUC {
                return None;
            }
            let khoa = self.chu()?;
            // Khoá trùng: Python lặng lẽ lấy cái sau. Sổ không bao giờ ghi vậy, nên coi là có người sửa.
            for muc in &ds {
                if muc.0 == khoa {
                    return None;
                }
            }
            self.trang();
            self.an(b':')?;
            self.trang();
            let x = self.gia_tri(sau + 1)?;
            ds.push((khoa, x));
            self.trang();
            if self.nhin() == b',' {
                self.i += 1;
            } else {
                self.an(b'}')?;
                return Some(Json::Bo(ds));
            }
        }
    }

    fn cac_chu_so(&mut self) -> Option<()> {
        let dau = self.i;
        while self.nhin().is_ascii_digit() {
            self.i += 1;
        }
        if self.i > dau { Some(()) } else { None }
    }

    fn so(&mut self) -> Option<Json> {
        let dau = self.i;
        if self.nhin() == b'-' {
            self.i += 1;
        }
        if self.nhin() == b'0' {
            self.i += 1;
        } else {
            self.cac_chu_so()?;
        }
        if self.nhin() == b'.' {
            self.i += 1;
            self.cac_chu_so()?;
        }
        if matches!(self.nhin(), b'e' | b'E') {
            self.i += 1;
            if matches!(self.nhin(), b'+' | b'-') {
                self.i += 1;
            }
            self.cac_chu_so()?;
        }
        Some(Json::So(self.b[dau..self.i].to_vec()))
    }

    fn bon_so(&mut self) -> Option<u32> {
        let mut n: u32 = 0;
        for _ in 0..4 {
            let c = self.nhin();
            let x = match c {
                b'0'..=b'9' => c - b'0',
                b'a'..=b'f' => c - b'a' + 10,
                b'A'..=b'F' => c - b'A' + 10,
                _ => return None,
            };
            n = n * 16 + x as u32;
            self.i += 1;
        }
        Some(n)
    }

    /// Đọc phần sau `\u`. Chữ ngoài mặt phẳng đầu thì gồm hai nửa.
    fn chu_ma(&mut self) -> Option<char> {
        let cao = self.bon_so()?;
        if cao < 0xD800 || cao > 0xDFFF {
            return char::from_u32(cao);
        }
        if cao > 0xDBFF {
            return None;
        }
        self.an(b'\\')?;
        self.an(b'u')?;
        let thap = self.bon_so()?;
        if thap < 0xDC00 || thap > 0xDFFF {
            return None;
        }
        char::from_u32(0x10000 + (cao - 0xD800) * 1024 + (thap - 0xDC00))
    }

    fn chu(&mut self) -> Option<Vec<u8>> {
        self.an(b'"')?;
        let mut ra = Vec::new();
        loop {
            if self.i >= self.b.len() {
                return None;
            }
            let c = self.b[self.i];
            self.i += 1;
            match c {
                b'"' => return Some(ra),
                b'\\' => {
                    let d = self.nhin();
                    self.i += 1;
                    match d {
                        b'"' | b'\\' | b'/' => ra.push(d),
                        b'b' => ra.push(8),
                        b'f' => ra.push(12),
                        b'n' => ra.push(10),
                        b'r' => ra.push(13),
                        b't' => ra.push(9),
                        b'u' => {
                            let chu = self.chu_ma()?;
                            let mut dem = [0u8; 4];
                            ra.extend_from_slice(chu.encode_utf8(&mut dem).as_bytes());
                        }
                        _ => return None,
                    }
                }
                0..=31 => return None,
                _ => ra.push(c),
            }
        }
    }
}

pub fn viet_chu(chu: &[u8], ra: &mut Vec<u8>) {
    ra.push(b'"');
    for &c in chu {
        match c {
            b'"' => ra.extend_from_slice(b"\\\""),
            b'\\' => ra.extend_from_slice(b"\\\\"),
            8 => ra.extend_from_slice(b"\\b"),
            12 => ra.extend_from_slice(b"\\f"),
            10 => ra.extend_from_slice(b"\\n"),
            13 => ra.extend_from_slice(b"\\r"),
            9 => ra.extend_from_slice(b"\\t"),
            0..=31 => {
                ra.extend_from_slice(b"\\u00");
                ra.push(b'0' + c / 16);
                let d = c % 16;
                ra.push(if d < 10 { b'0' + d } else { b'a' + d - 10 });
            }
            _ => ra.push(c),
        }
    }
    ra.push(b'"');
}

/// Thứ tự các khoá khi viết. Byte UTF-8 xếp cùng thứ tự với mã chữ mà Python dùng.
fn thu_tu(ds: &[(Vec<u8>, Json)], xep: bool) -> Vec<usize> {
    let mut tt: Vec<usize> = Vec::new();
    for i in 0..ds.len() {
        let mut cho = tt.len();
        while xep && cho > 0 && ds[tt[cho - 1]].0 > ds[i].0 {
            cho -= 1;
        }
        tt.insert(cho, i);
    }
    tt
}

/// Viết liền, không khoảng trắng. `xep` là xếp khoá theo thứ tự, dùng khi băm.
pub fn viet(x: &Json, xep: bool, ra: &mut Vec<u8>) {
    match x {
        Json::Rong => ra.extend_from_slice(b"null"),
        Json::DungSai(true) => ra.extend_from_slice(b"true"),
        Json::DungSai(false) => ra.extend_from_slice(b"false"),
        Json::So(chu) => ra.extend_from_slice(chu),
        Json::Chu(chu) => viet_chu(chu, ra),
        Json::Mang(ds) => {
            ra.push(b'[');
            for i in 0..ds.len() {
                if i > 0 {
                    ra.push(b',');
                }
                viet(&ds[i], xep, ra);
            }
            ra.push(b']');
        }
        Json::Bo(ds) => {
            ra.push(b'{');
            let tt = thu_tu(ds, xep);
            for i in 0..tt.len() {
                if i > 0 {
                    ra.push(b',');
                }
                viet_chu(&ds[tt[i]].0, ra);
                ra.push(b':');
                viet(&ds[tt[i]].1, xep, ra);
            }
            ra.push(b'}');
        }
    }
}
