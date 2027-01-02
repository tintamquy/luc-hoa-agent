"""Sinh specs/NguyenTac.antt từ các hằng chữ trong src/lib.rt, rồi đọc ngược lại để đối chiếu dấu niêm.

    python sinh_dac_ta.py          sinh lại tệp
    python sinh_dac_ta.py --kiem   chỉ kiểm, không ghi

Đặc tả Rattle không gọi được hằng chuỗi, nên lời văn phải có thêm một bản dạng byte trong specs/.
Không sửa tệp sinh ra bằng tay: lệch một byte là bằng chứng nói về một văn bản khác.
"""
import hashlib
import pathlib
import re
import sys

GOC = pathlib.Path(__file__).resolve().parent / "nguyen_tac"
NGUON = GOC / "src" / "lib.rt"
DICH = GOC / "specs" / "NguyenTac.antt"

# Tên hằng trong lib.rt, tên trong đặc tả, dấu niêm SHA256. Ba thứ này khoá vĩnh viễn.
MUC = [
    ("NGUYEN_TAC", "nguyen_tac", "6fb1716e4bda4aeeef16b47afcd72a55c6d8bbd3e77aa450d18d4d04ba69f733"),
    ("PHAN_GOC", "phan_goc", "a2bca62b078710a7f8822005d539aad061b8a89b266ff35c807707c49739f791"),
    # Hai đoạn nối không thuộc nguyên tắc nên không có niêm, chỉ phải giống bản Python (`mau/thu.py` kiểm).
    ("NOI_GOC", "noi_goc", None),
    ("NOI_VAI", "noi_vai", None),
    # Hai bản làm rõ đã khoá ngày 02/01/2027, liền một khối với câu mở đầu. Từng bản có niêm riêng ở HAI_BAN.
    ("BO_SUNG", "bo_sung", "774df4379e29bc84861ece5118d741abce812cbe0cce450a906f7dd34b624cdf"),
]
HAI_BAN = ["b563a9fdee1d38a4e6ac15174284df56311e88e82b15b3f3291380160896dc47", "d61111bd63d21c436208b11b451b62660ee7d25ba0bc386ddf9117acc428503e"]


def dung(niem, chu, o_dau):
    co = hashlib.sha256(chu).hexdigest()
    if niem and co != niem:
        sys.exit(f"SAI NIÊM ở {o_dau}: {co}, phải là {niem}")


def doc_hang(ten):
    khop = re.findall(rb'pub const ' + ten.encode() + rb': &str = "(.*?)";', NGUON.read_bytes(), re.S)
    if len(khop) != 1:
        sys.exit(f"Phải có đúng một hằng {ten} trong lib.rt, đang có {len(khop)}")
    if b"\\" in khop[0]:
        sys.exit(f"{ten} có dấu gạch chéo ngược: byte trong mã và byte khi chạy có thể khác nhau")
    return khop[0]


def viet():
    dong = [
        "-- Sinh bởi sinh_dac_ta.py từ src/lib.rt. Không sửa tay.",
        "-- Lời văn của nguyên tắc tối thượng, dạng byte UTF-8.",
        "",
        "from Prim.Native.Nat use ℕ",
        "from std.List use List, [], ◌∷◌",
    ]
    for hang, ten, niem in MUC:
        chu = doc_hang(hang)
        dung(niem, chu, f"lib.rt, {hang}")
        if hang == "BO_SUNG":
            _, *hai = chu.removesuffix(b"\n\n").split(b"\n\n# ")
            if len(hai) != len(HAI_BAN):
                sys.exit(f"BO_SUNG phải có đúng hai bản, đang có {len(hai)}")
            for i, (x, n) in enumerate(zip(hai, HAI_BAN)):
                dung(n, b"# " + x, f"lib.rt, bản thứ {i + 1} trong BO_SUNG")
        so = [str(b) for b in chu]
        hang_so = [", ".join(so[i:i + 20]) for i in range(0, len(so), 20)]
        dong += ["", f"-- {'SHA256 ' + niem if niem else 'Đoạn nối'}, {len(chu)} byte", f"unfoldable pub {ten} : List ℕ", f"{ten} = ["]
        dong += ["    " + d + ("," if i + 1 < len(hang_so) else "") for i, d in enumerate(hang_so)]
        dong += ["  ]"]
    return "\n".join(dong) + "\n"


def doc_lai(van_ban):
    for _, ten, niem in MUC:
        khop = re.findall(rf"^{ten} = \[(.*?)\]", van_ban, re.S | re.M)
        if len(khop) != 1:
            sys.exit(f"Phải có đúng một {ten} trong đặc tả, đang có {len(khop)}")
        dung(niem, bytes(int(x) for x in khop[0].split(",")), f"đặc tả, {ten}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    moi = viet()
    if "--kiem" not in sys.argv:
        DICH.write_bytes(moi.encode())
    co = DICH.read_bytes().decode()
    doc_lai(co)
    if co != moi:
        sys.exit("specs/NguyenTac.antt khác bản sinh từ lib.rt")
    print("ĐẠT")
