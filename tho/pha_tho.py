"""Cố tình làm sai thợ từng chỗ một, xem thu_tho.py có bắt được không. Bản nào lọt là bộ thử còn yếu.

    python -X utf8 pha_tho.py RUSTC [--chi 1,5]
"""
import os, re, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

GOC = Path(__file__).resolve().parent; sys.path.insert(0, str(GOC.parent / "loi"))
import thu_so

PHA = [
    ("bỏ phiếu thay người vắng", 'nếu không có\\"}}", xem, dai=400, chi_minh=True)', 'nếu không có\\"}}", xem, dai=400)'),
    ("gọi AI mà không xin lượt", 's.tim("claude", mh); s.luot("opus")', 's.tim("claude", mh)'),
    ("không kiểm dấu niêm", "bam(luat) != NIEM or", ""),
    ("bỏ nguyên tắc trước khi hỏi", 's.niem(ld["he"]) + "\\n\\n" + LUAT + ', 'LUAT + '),
    ("giấu chuyện dùng AI khác", '"nghi": not k["dat"] or bool(luu_y)', '"nghi": not k["dat"]'),
    ("bịa địa chỉ vẫn cho qua", 'if la: k["dat"] = False;', "if False:"),
    ("hỏi lại người đã bỏ phiếu", 'if ten in da: return None\n            s.buoc(ten, "Đang bỏ phiếu", ma)', 's.buoc(ten, "Đang bỏ phiếu", ma)'),
    ("phiếu sai kiểu vẫn nhận", 'if not isinstance(k["thuan"], bool) or not gon(k["ly_do"]): raise SaiKhuon("phiếu thiếu mục")\n            return {"thuan"', 'return {"thuan"'),
    ("gửi mã qua mạng không mã hoá", 'if not u.hostname or u.scheme != "https" and not', "if False and not"),
    ("việc bên ngoài nộp như việc thường", '"ngoai": ngoai,', '"ngoai": False,'),
    ("chưa gọi được thì tính là hỏng", "except ChuaGoiDuoc as e: s.bao(f\"{ma} đang đợi: {e}\");", "except ChuaGoiDuoc as e: s.hong(v, 'x'); s.bao(f\"{ma} đang đợi: {e}\");"),
    ("giám đốc đổi việc thì tính là hỏng", "if e.so != 409: s.hong", "if True: s.hong"),
    ("không báo hỏng cho lõi", 'if v["buoc"] == "chia": s.hong', 'if v["buoc"] != "chia": return\n        if True: s.hong'),
    ("bài giả được thẻ", """\\">\\n{html.escape(bai, quote=False)}""", """\\">\\n{bai}"""),
    ("in nội dung việc ra nhật ký", 'ke(f"{ma}: chia cho {nguoi}.")', 'ke(f"{ma}: {ld[\'de\']}")'),
    ("sai mã mà vẫn chạy", "if so in (401, 403) and", "if False and"),
    ("chọn người lạ thì gửi luôn", 'k["nguoi"] if k["nguoi"] in {n["ten"] for n in tho} else du_phong', 'k["nguoi"]'),
    ("hết cách chia mà không có đường lùi", "s.hong_chia.get(ma, 0) >= 3", "False"),
    ("chữ thêm vào sau nguyên tắc", ' or "\\n" in vai', ""),
    ("thẻ giả khi viết lại", "<ban_vua_viet>\\n{html.escape(bai, quote=False)}", "<ban_vua_viet>\\n{bai}"),
    ("máy nhỏ giọt giữ cả đội", "hen.daemon = True; hen.start()", "hen.daemon = True"),
    ("trả lời dài bao nhiêu cũng nhận", "r.read(TO_NHAT + 1)", "r.read()"),
    ("chưa cài mà vẫn trừ lượt", 'lenh = s.tim("claude", mh); s.luot("opus")', 's.luot("opus"); lenh = s.tim("claude", mh)'),
    ("việc nghỉ che việc mới", "sau = max(n for n, _ in viec)", "return"),
    ("công cụ thấy mọi khoá", "env=mt, ", ""),
    ("hết giờ mà chương trình cháu còn chạy", '["taskkill", "/T", "/F",', '["taskkill", "/F",') if os.name == "nt" else ("hết giờ mà chương trình cháu còn chạy", "os.killpg(p.pid, signal.SIGKILL)", "pass"),
    ("Phần Gốc lệch vẫn làm", " or bam(goc) != NIEM_GOC", ""),
    ("hai bản làm rõ lệch vẫn làm", ' or bam(them + "\\n\\n") != NIEM_BO_SUNG', ""),
    ("phiếu của AI thành nguồn", "(viec|giam_doc_dan_them|loi_dan_chung)", "(viec|giam_doc_dan_them|loi_dan_chung|ban_quan_tri)"),
    ("bài cũ thành nguồn", "(viec|giam_doc_dan_them|loi_dan_chung)", "(viec|giam_doc_dan_them|loi_dan_chung|bai_truoc)"),
    ("sổ riêng thành nguồn", "(viec|giam_doc_dan_them|loi_dan_chung)", "(viec|giam_doc_dan_them|loi_dan_chung|so_rieng)"),
    ("đợi mãi người giữ đường ra", "d.join(2)", "d.join()") if os.name == "nt" else ("để lại luồng giữ ống", "if thoi.is_set(): return False", "if False: return False"),
    *([("bị bảo dừng mà công cụ vẫn chạy", "[s.tat(p) for p, _ in ds]", "pass"), ("xong thì không dọn", "finally: s.tat(p); thoi.set()", "finally: p.poll() is None and s.tat(p); thoi.set()"), ("Ctrl+C thì bỏ mặc công cụ", '"SIGTERM", "SIGINT", "SIGHUP"', '"SIGTERM",'), ("nohup mà vẫn nghỉ", ' and not (x == "SIGHUP" and signal.getsignal(signal.SIGHUP) == signal.SIG_IGN)', "")] if os.name != "nt" else []),
    ("công cụ nói bao nhiêu cũng nghe", "con = to; f", "con = 10 ** 12; f"),
    ("trả lời trống mà cứ hỏi tiếp", 'raise s.nghi(ten, 60, "trả lời trống")', 'raise ChuaGoiDuoc("trống")'),
    ("bốn tên một mô hình mà không biết", 'return (a["dia_chi"].rstrip("/"), a["mo_hinh"]) if a else mh', "return mh"),
    ("cắt bài mà không nói", "if dai: luu_y", "if False: luu_y"),
    ("số viết cách nhóm thì bỏ qua", "and la_so_thuong(y): continue", ": continue"),
    ("giấu chuyện chung mô hình", "if s.that(mv) == s.that(ms):", "if False:"),
    ("hai tên một mô hình mà không nói", "if s.that(mv) == s.that(ms):", "if mv == ms:"),
    ("dừng mà để lại thư mục tạm", "for _, t in ds: shutil.rmtree(t, ignore_errors=True)", "pass"),
    ("nghĩ dở mà vẫn đưa giám đốc", '.partition("<think>")[0]', ""),
    ("số viết rời từng chữ thì lọt", "return len({len(t) for t in n}) > 1 or all(int(a) < int(b) for a, b in zip(n, n[1:]))", "return True"),
    ("số tách bằng chấm thì lọt", "(?:[./_,-]|[ ]{{1,2}})", "[ -]"),
    ("dấu phẩy thay dấu chấm thì lọt", "{{0,2}}|,)(?=", "{{0,2}})(?="),
    ("người soát bịa mà vẫn tới giám đốc", 'if dia_chi_la(k["tom"], nguon):', "if False:"),
    ("dạy điều bịa", 'k["bai_hoc"] if not dia_chi_la(k["bai_hoc"], nguon) else ""', 'k["bai_hoc"]'),
    ("lõi trả lời lạ thì chết", 'except (KeyError, TypeError, ValueError): raise MatLoi("lõi trả lời lạ") from None', "except ZeroDivisionError: raise"),
    ("đêm: bỏ phiếu thay người vắng", "{s.KHUON_RUT if co_rut else ''}}}\", xem, dai=400, chi_minh=True)", "{s.KHUON_RUT if co_rut else ''}}}\", xem, dai=400)"),
    ("đêm: hỏi lại người đã bỏ phiếu", "if ten in da: return None\n            try: nhuong", "try: nhuong"),
    ("đêm: vắng mà ghi là thuận", '"thuan": False, "vang": True,', '"thuan": True,'),
    ("đêm: thiếu người đã chốt ngay", "if loi and (not lan_cuoi or isinstance(loi, (CanNgay, CoViec))): raise loi", "pass"),
    ("đêm: hỏng mãi vẫn hỏi", "if lan >= 3: continue", "pass"),
    ("đêm: ba phiếu cũng xin", "if n == 4:", "if n >= 3:"),
    ("đêm: lõi chê đơn thì kẹt", 'except TuChoi as e: kq = f"Lõi không nhận', 'except ZeroDivisionError as e: kq = f"Lõi không nhận'),
    ("đêm: đang bỏ phiếu thì không nhường", "try: nhuong and s.nhuong()", "try: pass"),
    ("đêm: việc kẹt chắn cả đêm", "not in s.da_xem for nv", "not in () for nv"),
    ("đêm: nhường mà bị tính là hỏng", "            except CoViec: s.dem_lai = 0; return\n            except CanNgay as e", "            except CanNgay as e"),
    ("đêm: chỗ trích còn dấu thoát", 'html.unescape(gon(x.get("trich")))', 'gon(x.get("trich"))'),
    ("phép: xét không được thì cho qua", 'except SaiKhuon: k = {"rieng": True,', 'except SaiKhuon: k = {"rieng": False,'),
    ("phép: chia không được thì cho qua", 'du_phong, ten_cu, {"rieng": True,', 'du_phong, ten_cu, {"rieng": False,'),
    ("phép: rieng là chữ cũng nhận", 'if not isinstance(k["rieng"], bool): raise SaiKhuon("thiếu mục rieng")', 'k["rieng"] = k.get("rieng") is True'),
    ("phép: bỏ phiếu cho người vắng", "        if loi: raise loi\n        if sorted(s.phieu_phep)", "        [s.phieu_phep.setdefault(t, {\"thuan\": True, \"ly_do\": \"x\"}) for t in BAN]\n        if sorted(s.phieu_phep)"),
    ("phép: lần sau dùng lại phiếu cũ", "s.phieu_phep.clear(); ke(", "ke("),
    ("phép: việc ra ngoài vẫn nộp", 'if ngoai and v.get("chung") is True:', "if False:"),
    ("phép: việc không theo phép cũng có máy", 'may = v.get("chung") is True and', "may = True and"),
    ("phép: không có máy mà không nói", "if mat_may: luu_y", "if False: luu_y"),
    ("phép: giấu lệnh đã chạy", 'else "", **({"da_lam": lich} if lich else {})', 'else ""'),
    ("hỏi giám đốc mà giấu lệnh đã chạy", '"bai_hoc": "", **({"da_lam": lich} if lich else {})', '"bai_hoc": ""'),
    ("phép: nơi phiên không kể thì bỏ qua", 'lam += [f"Nối tới: {x}"', 'lam += [] and [f"Nối tới: {x}"'),
    ("phép: người soát không thấy bằng chứng", "s.bang_chung(ma, lich, tep) if may else ''", "''"),
    ("phép: tệp giả được thẻ", """">\\n{o(x)}\\n</tep>'""", """">\\n{x}\\n</tep>'"""),
    ("phép: rút rồi mà phiên vẫn chạy", "[s.nen[ma][2].set() for ma in s.nen if ma not in con and ma != s.PHEP]", "pass"),
    ("phép: việc sang phiên khác mà phiên cũ vẫn chạy", 'if s.nen[ma][1] != v.get("phien"): s.nen[ma][2].set()', "pass"),
    ("phép: bị rút mà tính là hỏng", 'except BiRut: ke(f"{ma}: việc đã đổi, bỏ bản đang làm."); return True', "except BiRut: s.nghi_mh[s.mo_hinh(v['nguoi'])] = time.time() + 99; return True"),
    ("phép: người ngoài ban cũng được hỏi rút", "co_rut = rut and ten in BAN", "co_rut = rut"),
    ("phép: ban đêm nói rút mà không gửi", 'if x.get("rut") and ten in BAN:', "if False:"),
    ("làm một lúc quá nhiều việc", 'elif len(s.nen) < s.c["cung_luc"]:', "elif True:"),
    ("làm từng việc một", "s.be = ThreadPoolExecutor(max(1, int(s.c[\"cung_luc\"])))", "s.be = ThreadPoolExecutor(1)"),
    ("soát một lần rồi thôi", "for lan in range(3):", "for lan in range(1):"),
    ("gợi ý của Minh An tính là nguồn", "        hoi_duoc = ", "        nguon += tieu\n        hoi_duoc = "),
    ("người soát không thấy thế nào là xong", "if may else ''}{tieu}{da_bat}", "if may else ''}{da_bat}"),
    ("người làm không thấy thế nào là xong", "{nho}{lam['de']}{tieu}{gop}\\n\\nLàm việc này. Chỉ viết", "{nho}{lam['de']}{gop}\\n\\nLàm việc này. Chỉ viết"),
    ("gợi ý được thẻ", 'html.escape("\\n".join(f"- {x}" for x in xl), quote=False)', '"\\n".join(f"- {x}" for x in xl)'),
    ("gợi ý sai khuôn thì hỏng", 'if isinstance(k.get("xong_la"), list) else []', ""),
    ("soát lại từ đầu mỗi lần", 'ghi vào de_y." if lan else ""', 'ghi vào de_y." if False else ""'),
    ("ngày theo giờ quốc tế", "+ 7 * 3600))", "+ 0))"),
    ("quên nói hôm nay là ngày nào", '+ LUAT + "\\n\\n" + hom_nay()', "+ LUAT"),
    ("trong máy quên nói ngày", '+ LUAT_MAY + "\\n\\n" + hom_nay()', "+ LUAT_MAY"),
    ("mạng: việc nào cũng mở", "bool(muc), s.so_mang(ma))", "True, s.so_mang(ma))"),
    ("mạng: việc nào cũng có công cụ mạng", "hop_cat.tham_so(mh, he, bool(muc))", "hop_cat.tham_so(mh, he, True)"),
    ("mạng: không nhớ mục đích khi xét việc cũ", 's.ghi_mang(ma, k.pop("mang", ""));', 'k.pop("mang", "");'),
    ("mạng: không nhớ mục đích khi chia", 'if phep: s.ghi_mang(ma, k["mang"])', "pass"),
    ("mạng: giấu mục đích với người soát và giám đốc", '[f"Được vào mạng để: {muc}"] if not lich and (muc := s.mang_cua(ma)) else []', "[]"),
    ("mạng: mục đích được thẻ", "{html.escape(muc, quote=False)}\\n</muc_dich", "{muc}\\n</muc_dich"),
    ("mạng: lấy mục đích cũ", "ds[-1][27:]", "ds[0][27:]"),
    ("tên tệp thành nguồn", '"\\n".join(map(ten_tep, tep))', '"\\n".join(tep)'),
    ("tên tệp lạ tới giám đốc", 'ten_tep(x) or "một tệp có tên lạ"', "x"),
    ("bỏ việc mà vẫn bỏ phiếu", "            s.o.huy = huy\n            try: return f(x)", "            try: return f(x)"),
    ("rút lời hỏi phép mà tính là hỏng", "        except BiRut: return True\n        except Exception as e: s.bao(f\"Hỏi phép", "        except Exception as e: s.bao(f\"Hỏi phép"),
    ("đĩa sắp đầy vẫn mở phiên", "if day(): raise ChuaGoiDuoc(day())", "pass"),
    ("đĩa đầy giữa chừng vẫn chạy", "if x := vuong(): raise OSError(x)", "pass"),
    ("phiên sau đọc lời dặn phiên trước để lại", 'hop_cat.don_cau_hinh(tm); s.luot("opus")', 's.luot("opus")'),
    ("hỏi giám đốc mãi", 'hoi_duoc = "<giam_doc_dan_them>" not in lam["de"]', "hoi_duoc = True"),
    ("câu hỏi mang số lạ", "if not ds or dia_chi_la(x, nguon): return False", "if not ds: return False"),
    ("câu hỏi giả làm bài đã soát", '"tom": DAU_HOI + cau', '"tom": cau'),
]


def main() -> int:
    tam = Path(tempfile.mkdtemp(prefix="pha-thu-tho-")); chay = thu_so.dich_rust(sys.argv[1], tam, "may_chu"); goc = (GOC / "tho.py").read_text("utf-8")
    def mot(i: int) -> str:
        ten, cu, moi = PHA[i] if i >= 0 else ("đối chứng, không đổi gì", goc, goc)
        if goc.count(cu) != 1: return f"LỌT      {i + 1} {ten} → mẫu khớp {goc.count(cu)} chỗ, phải viết lại"
        d = tam / f"b{i}"; d.mkdir(exist_ok=True); (d / "tho.py").write_text(goc.replace(cu, moi), "utf-8"); shutil.copy(GOC / "hop_cat.py", d)
        for _ in range(2):
            # Mỗi lần chạy một chỗ tạm riêng, xong là xoá: rác đầy đĩa thì bài thử sập và mọi bản phá đều tưởng là bị bắt.
            rac = tempfile.mkdtemp(prefix="pt-"); r = subprocess.run([sys.executable, "-X", "utf8", str(GOC / "thu_tho.py"), str(chay)], capture_output=True, text=True, encoding="utf-8", env={**os.environ, "THO_THU": str(d), **dict.fromkeys(("TEMP", "TMP", "TMPDIR"), rac)}, timeout=600); shutil.rmtree(rac, ignore_errors=True); cuoi = r.stdout.strip().split("\n")[-1]
            if cuoi.startswith(("ĐẠT", "HỎNG")): c = cuoi[:60]; break
            # Bài thử sập giữa chừng thì chạy lại một lần: sập cả hai lần mới là bắt được, kẻo lỗi chập chờn tính thành bắt được.
            c = f"sập ở dòng {(re.findall(r'thu_tho.py., line (.*?),', r.stderr) or ['?'])[-1]}: {(r.stderr.strip().splitlines() or ['?'])[-1][:60]}"; print(f"  {ten}: {c}", file=sys.stderr, flush=True)
        if i < 0: return f"{'LỌT      bản đối chứng cũng hỏng, kết quả dưới đây không dùng được' if r.returncode else 'ĐỐI CHỨNG đạt'} → {c}\n{r.stdout if r.returncode else ''}"
        return f"{'BẮT ĐƯỢC' if r.returncode else 'LỌT     '} {i + 1} {ten} → {c}"
    chi = {int(x) - 1 for x in sys.argv[3].split(",")} if len(sys.argv) > 3 else range(len(PHA))
    with ThreadPoolExecutor(4) as f: kq = list(f.map(mot, [-1, *chi]))
    kq.append(mot(-2))  # đối chứng lần nữa ở cuối, phòng máy hỏng giữa chừng
    print("\n".join(kq)); lot = sum(x.startswith("LỌT") for x in kq); print("ĐẠT" if not lot else f"KHÔNG ĐẠT: {lot} bản lọt"); return 1 if lot else 0


if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    sys.exit(main())
