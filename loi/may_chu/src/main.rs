//! Máy chủ của Công ty Lục Hoà Agent: `may_chu THU_MUC`.
//!
//! Trong thư mục phải có `web.json`, `khoi-dau.json`, `ma-vao.txt` (mã giám đốc), `ma-tho.txt` (mã của thợ) và thư mục `web`.
//! Có thêm `ma-claude.txt` thì Claude ở máy khác lấy và báo được việc đang chờ nó. Không có thì đường đó đóng.
//! Sổ là `so.jsonl`. Mỗi đêm chép một bản vào `sao-luu/`, hoặc vào thư mục ghi ở mục `sao_luu` của `web.json`. Thư mục đó phải có sẵn.
//! Không có TLS: chỉ nghe trong máy, đường ra ngoài đi qua Cloudflare Tunnel.

mod dem;
mod gio;
mod tiem;
mod xem;

use crate::tiem::{CauHinh, DANG_KHOA, THAN_NGUOI, THAN_THO, Tiem, TraLoi, Vai, doc_than, lam_ve, loi};
use crate::xem::{lay_chu, lay_dung_sai, lay_so};
use bam::bam;
use chuoi::json::{Json, doc};
use http::{DAU_DAI_NHAT, YeuCau, doc_dau, het_dau, viet_tra_loi};
use std::io::{Read, Write};
use std::net::{Shutdown, TcpListener, TcpStream};
use std::process::ExitCode;
use std::sync::Arc;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::thread;
use std::time::{Duration, Instant};

const KET_NOI_NHIEU_NHAT: usize = 128;
/// Cả yêu cầu phải tới đủ trong chừng này, dù gửi nhỏ giọt.
const DOI_DOC: u64 = 15;
const DOI_VIET: u64 = 60;
/// Mã thợ đúng thì qua cả khi địa chỉ đang bị khoá, nên độ dài này là hàng rào chính.
const MA_NGAN_NHAT: usize = 24;

/// Một chỗ trong số kết nối cho phép. Bỏ đi là trả chỗ, dù luồng kết thúc kiểu gì.
struct Cho(Arc<AtomicUsize>);

impl Drop for Cho {
    fn drop(&mut self) {
        self.0.fetch_sub(1, Ordering::SeqCst);
    }
}

fn nhan_them(s: &mut TcpStream, b: &mut Vec<u8>, han: Instant) -> Result<(), u16> {
    let con = han.saturating_duration_since(Instant::now());
    if con.is_zero() || s.set_read_timeout(Some(con)).is_err() {
        return Err(408);
    }
    let mut khuc = [0u8; 16_384];
    match s.read(&mut khuc) {
        Ok(0) => Err(0),
        Ok(n) => {
            b.extend_from_slice(&khuc[..n.min(khuc.len())]);
            Ok(())
        }
        Err(l) if matches!(l.kind(), std::io::ErrorKind::Interrupted) => Ok(()),
        Err(l) if matches!(l.kind(), std::io::ErrorKind::WouldBlock | std::io::ErrorKind::TimedOut) => Err(408),
        Err(_) => Err(0),
    }
}

/// `Err(0)` là bên kia đã bỏ đi, không cần trả lời.
fn doc_yeu_cau(s: &mut TcpStream, tt: &Tiem, ip: &str) -> Result<(YeuCau, Vec<u8>, Vai, String), u16> {
    let han = Instant::now() + Duration::from_secs(DOI_DOC);
    let mut b: Vec<u8> = Vec::new();
    let het = loop {
        let n = b.len().min(DAU_DAI_NHAT);
        if let Some(h) = het_dau(&b[..n]) {
            break h;
        }
        if b.len() >= DAU_DAI_NHAT {
            return Err(431);
        }
        nhan_them(s, &mut b, han)?;
    };
    let y = doc_dau(&b[..het]).map_err(|l| l.so())?;
    // Biết ai gửi rồi mới nhận thân dài, để người lạ không bắt máy nhớ hộ.
    // Dấu của Cloudflare thì ai cũng tự đặt được, nên chỉ tin khi cấu hình nói trang đứng sau Cloudflare.
    let cf = y.dau("cf-connecting-ip");
    let ai = String::from(if tt.ch.sau_cloudflare && !cf.is_empty() && cf.len() <= 64 { cf } else { ip });
    let vai = tt.vai(&y, &ai);
    let nhieu_nhat = if matches!(vai, Vai::Tho | Vai::Claude) { THAN_THO } else { THAN_NGUOI };
    if y.dai > nhieu_nhat {
        return Err(413);
    }
    let can = het.saturating_add(y.dai);
    while b.len() < can {
        nhan_them(s, &mut b, han)?;
    }
    let than = b[het..can].to_vec();
    Ok((y, than, vai, ai))
}

fn viet_het(s: &mut TcpStream, b: &[u8]) {
    let han = Instant::now() + Duration::from_secs(DOI_VIET);
    let mut i = 0;
    while i < b.len() {
        let con = han.saturating_duration_since(Instant::now());
        if con.is_zero() || s.set_write_timeout(Some(con)).is_err() {
            return;
        }
        match s.write(&b[i..]) {
            Ok(0) => return,
            Ok(n) => i = i.saturating_add(n),
            Err(l) if matches!(l.kind(), std::io::ErrorKind::Interrupted) => {}
            Err(_) => return,
        }
    }
}

/// Đóng đường gửi rồi đọc nốt một ít, để câu báo lỗi tới nơi trước khi kết nối mất.
fn dong(s: &mut TcpStream) {
    if s.shutdown(Shutdown::Write).is_err() {
        return;
    }
    let han = Instant::now() + Duration::from_secs(2);
    let mut b = Vec::new();
    while b.len() < 262_144 {
        if nhan_them(s, &mut b, han).is_err() {
            return;
        }
    }
}

fn ten_khong_cong(c: &str) -> &str {
    match c.rsplit_once(':') {
        Some((t, _)) => t,
        None => c,
    }
}

fn kieu_tep(d: &str) -> Option<&'static str> {
    if d.ends_with(".html") {
        Some("text/html; charset=utf-8")
    } else if d.ends_with(".js") {
        Some("text/javascript; charset=utf-8")
    } else if d.ends_with(".css") {
        Some("text/css; charset=utf-8")
    } else if d.ends_with(".woff2") {
        Some("font/woff2")
    } else if d.ends_with(".svg") {
        Some("image/svg+xml")
    } else {
        None
    }
}

/// Chỉ chữ cái, số, gạch, chấm. Không đoạn nào bắt đầu bằng dấu chấm, nên không ra khỏi thư mục web được.
fn duong_sach(d: &str) -> bool {
    if d.len() > 200 {
        return false;
    }
    for doan in d.split('/') {
        if doan.is_empty() || doan.starts_with('.') {
            return false;
        }
        for c in doan.as_bytes() {
            if !c.is_ascii_alphanumeric() && !matches!(*c, b'-' | b'_' | b'.') {
                return false;
            }
        }
    }
    true
}

fn tep(tt: &Tiem, duong: &str) -> TraLoi {
    let d = if duong == "/" { "index.html" } else { duong.get(1..).unwrap_or("") };
    if duong_sach(d) {
        if let Some(kieu) = kieu_tep(d) {
            if let Ok(than) = std::fs::read(format!("{}/{}", tt.ch.web, d)) {
                let mut dau = Vec::new();
                if d.starts_with("assets/") {
                    dau.push(("cache-control", String::from("public, max-age=31536000, immutable")));
                }
                return TraLoi { so: 200, kieu, dau, than };
            }
        }
    }
    TraLoi { so: 404, kieu: "text/plain; charset=utf-8", dau: Vec::new(), than: b"Khong co trang nay.".to_vec() }
}

fn tra_loi(tt: &Tiem, y: &YeuCau, than: &[u8], vai: Vai, ip: &str) -> TraLoi {
    let d = y.duong.as_str();
    if !y.gui && d == "/api/suc-khoe" {
        return tt.suc_khoe();
    }
    // Chỉ trả lời khi được gọi bằng đúng tên miền của mình, và lệnh phải đi từ chính trang này.
    let chu = y.dau("host").to_lowercase();
    let ten = ten_khong_cong(&chu);
    let ngoai = tt.ch.ten_mien.iter().any(|x| x == ten);
    if !ngoai && ten != "127.0.0.1" && ten != "localhost" {
        return loi(421, "Sai địa chỉ.");
    }
    let ma_hoa = y.dau("x-forwarded-proto") == "https";
    let chua_ma_hoa = ngoai && y.dau("x-forwarded-proto") == "http";
    if !y.gui {
        if chua_ma_hoa {
            let toi = if d.starts_with("//") { "/" } else { d };
            return TraLoi { so: 301, kieu: "text/plain; charset=utf-8", dau: vec![("location", format!("https://{ten}{toi}"))], than: Vec::new() };
        }
        if d.starts_with("/api/") {
            return match vai {
                Vai::GiamDoc => tt.xem(d),
                Vai::Tho | Vai::Claude => loi(403, "Mã này không dùng được cho việc này."),
                Vai::Khoa => loi(429, DANG_KHOA),
                Vai::La => loi(401, "Cần mã vào."),
            };
        }
        return tep(tt, d);
    }
    let goc = y.dau("origin").to_lowercase();
    if !goc.is_empty() && goc != format!("https://{chu}") && goc != format!("http://{chu}") {
        return loi(421, "Sai địa chỉ.");
    }
    if chua_ma_hoa {
        return loi(403, "Hãy vào bằng https.");
    }
    // Trang khác không gửi hộ được: bắt buộc có dấu riêng mà chỉ mã của trang này đặt được.
    if y.dau("x-ct") != "1" {
        return loi(403, "Yêu cầu không hợp lệ.");
    }
    if d != "/api/vao" && matches!(vai, Vai::La) {
        return loi(401, "Cần mã vào.");
    }
    let Some(x) = doc_than(than) else {
        return loi(400, "Yêu cầu không đúng khuôn.");
    };
    if d == "/api/vao" { tt.vao(&x, ip, ma_hoa) } else { tt.lam(vai, d, &x) }
}

fn cau_loi(so: u16) -> TraLoi {
    match so {
        405 => loi(405, "Kiểu gọi này không nhận."),
        408 => loi(408, "Đợi lâu quá mà yêu cầu chưa tới đủ."),
        413 => loi(413, "Nội dung dài quá."),
        431 => loi(431, "Phần đầu dài quá."),
        _ => loi(400, "Yêu cầu không đúng khuôn."),
    }
}

fn tiep(s: &mut TcpStream, tt: &Tiem, ip: &str) {
    let mut ma_hoa = false;
    let r = match doc_yeu_cau(s, tt, ip) {
        Ok((y, than, vai, ai)) => {
            ma_hoa = y.dau("x-forwarded-proto") == "https";
            tra_loi(tt, &y, &than, vai, &ai)
        }
        Err(0) => return,
        Err(n) => cau_loi(n),
    };
    let mut dau = vec![
        ("content-type", String::from(r.kieu)),
        ("x-content-type-options", String::from("nosniff")),
        ("referrer-policy", String::from("no-referrer")),
        ("x-frame-options", String::from("DENY")),
        ("content-security-policy", String::from("default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; connect-src 'self'; frame-ancestors 'none'")),
    ];
    if ma_hoa {
        dau.push(("strict-transport-security", String::from("max-age=31536000")));
    }
    let mut co_nho = false;
    for (k, v) in r.dau {
        co_nho = co_nho || k == "cache-control";
        dau.push((k, v));
    }
    if !co_nho {
        dau.push(("cache-control", String::from("no-store")));
    }
    viet_het(s, &viet_tra_loi(r.so, &dau, &r.than));
    dong(s);
}

fn doc_ma_tep(goc: &str, ten: &str) -> Result<String, String> {
    let c = std::fs::read_to_string(format!("{goc}/{ten}")).map_err(|_| format!("Không đọc được {ten}."))?;
    let c = String::from(c.trim());
    if c.len() < MA_NGAN_NHAT {
        return Err(format!("Mã trong {ten} phải dài từ {MA_NGAN_NHAT} ký tự."));
    }
    // Chặn mã gõ tay kiểu lặp đi lặp lại. Mã do máy sinh thì luôn qua.
    let mut khac: Vec<u8> = Vec::new();
    for b in c.as_bytes() {
        if !khac.contains(b) {
            khac.push(*b);
        }
    }
    if khac.len() < 10 {
        return Err(format!("Mã trong {ten} dễ đoán quá. Hãy để máy sinh mã."));
    }
    Ok(c)
}

fn cau_hinh(goc: &str) -> Result<(CauHinh, String), String> {
    let w = match std::fs::read(format!("{goc}/web.json")) {
        Ok(b) => doc(&b).ok_or(String::from("Tệp web.json hỏng."))?,
        Err(_) => return Err(String::from("Không đọc được web.json.")),
    };
    let khoi_dau = std::fs::read(format!("{goc}/khoi-dau.json")).map_err(|_| String::from("Không đọc được khoi-dau.json."))?;
    let (gd, tho) = (doc_ma_tep(goc, "ma-vao.txt")?, doc_ma_tep(goc, "ma-tho.txt")?);
    if gd == tho {
        return Err(String::from("Mã của thợ phải khác mã của giám đốc."));
    }
    let ma_claude = match std::fs::read(format!("{goc}/ma-claude.txt")) {
        Err(l) if matches!(l.kind(), std::io::ErrorKind::NotFound) => Vec::new(),
        _ => {
            let m = doc_ma_tep(goc, "ma-claude.txt")?;
            if m == gd || m == tho {
                return Err(String::from("Mã của Claude phải khác mã của giám đốc và của thợ."));
            }
            bam(m.as_bytes())
        }
    };
    let mut ten_mien = Vec::new();
    if let Some(Json::Mang(ds)) = w.lay(b"ten_mien") {
        for t in ds {
            if let Json::Chu(t) = t {
                ten_mien.push(String::from_utf8(t.clone()).unwrap_or_default().to_lowercase());
            }
        }
    }
    // Sau đường hầm thì ai cũng mang địa chỉ của chính máy này. Quên mục này thì người lạ gõ sai là giám đốc bị khoá.
    let sau_cloudflare = match lay_dung_sai(&w, "sau_cloudflare") {
        Some(b) => b,
        None if ten_mien.is_empty() => false,
        None => return Err(String::from("web.json có ten_mien thì phải ghi rõ sau_cloudflare là true hay false.")),
    };
    let cong = lay_so(&w, "cong").unwrap_or(8200);
    let cho = format!("{}:{}", lay_chu(&w, "dia_chi").unwrap_or("127.0.0.1"), cong);
    let ve = lam_ve(&gd);
    let ch = CauHinh {
        so: format!("{goc}/so.jsonl"),
        web: format!("{goc}/web"),
        sao_luu: match lay_chu(&w, "sao_luu") {
            Some(d) if !d.is_empty() => String::from(d),
            _ => format!("{goc}/sao-luu"),
        },
        khoi_dau,
        ten_mien,
        sau_cloudflare,
        ma_giam_doc: bam(gd.as_bytes()),
        ma_tho: bam(tho.as_bytes()),
        ma_claude,
        dau_ve: bam(ve.as_bytes()),
        ve,
    };
    Ok((ch, cho))
}

fn chay() -> Result<(), String> {
    let ts: Vec<String> = std::env::args().collect();
    if ts.len() != 2 {
        return Err(String::from("Cách dùng: may_chu THU_MUC"));
    }
    let (ch, cho) = cau_hinh(&ts[1])?;
    let tt = Arc::new(Tiem::mo(ch).map_err(|l| l.noi())?);
    let nghe = TcpListener::bind(cho.as_str()).map_err(|l| format!("Không mở được cổng {cho}: {l}"))?;
    match nghe.local_addr() {
        Ok(a) => println!("Đang nghe ở {a}"),
        Err(_) => println!("Đang nghe ở {cho}"),
    }
    let sao = tt.clone();
    let canh = move || loop {
        sao.sao_luu();
        thread::sleep(Duration::from_secs(60));
    };
    if thread::Builder::new().spawn(canh).is_err() {
        return Err(String::from("Không mở được luồng sao lưu."));
    }
    let dem = Arc::new(AtomicUsize::new(0));
    loop {
        let (mut s, tu) = match nghe.accept() {
            Ok(x) => x,
            Err(_) => {
                // Hết chỗ mở tệp chẳng hạn. Nghỉ một chút rồi nhận tiếp, đừng quay vòng.
                thread::sleep(Duration::from_millis(50));
                continue;
            }
        };
        let truoc = dem.fetch_add(1, Ordering::SeqCst);
        let giu = Cho(dem.clone());
        if truoc >= KET_NOI_NHIEU_NHAT {
            drop(giu);
            continue;
        }
        let tt = tt.clone();
        let ip = tu.ip().to_string();
        let lam = move || {
            let _giu = giu;
            tiep(&mut s, &tt, &ip);
        };
        if thread::Builder::new().spawn(lam).is_err() {
            thread::sleep(Duration::from_millis(50));
        }
    }
}

fn main() -> ExitCode {
    match chay() {
        Ok(()) => ExitCode::SUCCESS,
        Err(l) => {
            println!("{l}");
            ExitCode::from(1)
        }
    }
}