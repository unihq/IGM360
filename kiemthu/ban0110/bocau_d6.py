"""Bộ câu kiểm trí nhớ Đ6 – 0.11.0 P13 T3-08 (QĐ725 (4); CDA PTD-23 mục 3 (6), mục 7; CTO A7) – không phải tệp bài kiểm.

Dựng dữ liệu, 0 lượt AI: `dung(thumuc, nguoidung_id)` ghi 02 cuộc mẫu × 60 lượt (120 tin) dữ liệu TỔNG HỢP
(`bocau_d6.json`) vào H08 của thư mục dữ liệu THỬ; từ chối thư mục dữ liệu mặc định `/dulieu` và thư mục trống.
20 câu hỏi lại phần đầu cuộc (08 số · 04 quyết định · 04 tệp / mã · 02 việc dở · 02 cách xưng), có đáp án; chấm bằng so
khớp chuỗi sau khi chuẩn chữ (`cham`), 0 AI chấm.

Lượt B (thử AI thật – anh duyệt hạn mức; KHÔNG chạy ở bài kiểm): `chay(...)` hỏi 20 câu theo 01 cấu hình trong
`CAU_HINH` – "gui_du" (gửi đủ lịch sử), "hien_nay" (cờ nén TẮT, trần 24.000 ký tự của bản trước – bỏ trọn lượt cũ, gần
đúng cách cắt 24.000 cuối của 0.10.1), "nen" (cờ `lichsu.NEN_BAT` BẬT trong lúc chạy); mỗi câu hỏi trên 01 bản sao của
cuộc gốc (`sao_cuoc`) để câu trước không lẫn vào câu sau; cấu hình "nen" tóm cuộc gốc 01 lần trước khi sao. Chạy 03
cấu hình × 02 CLI = 06 lần (chọn CLI bằng `mohinh_id` ghim; mô hình tóm theo "Việc nền chung" ở màn Mô hình AI).
Dòng lệnh: python -m kiemthu.ban0110.bocau_d6 dung --thumuc <thư mục thử> --nguoidung <mã F01>
           python -m kiemthu.ban0110.bocau_d6 chay --thumuc … --nguoidung … --cuoc <mã cuộc A>,<mã cuộc B>
                  --cau-hinh nen [--mohinh <mã G08>] --dong-y-goi-ai
Học cách làm bộ câu kiểm có nguồn đúng (dữ liệu tổng hợp) của mã tham khảo – không chép tệp câu của mã đó (QĐ721).
"""
import argparse
import contextlib
import json
import os
import re
import sys
import unicodedata
from pathlib import Path
from unittest import mock

from maychu.dulieu import ketnoi, maso
from maychu.hethong.mohinh import congai, lichsu, trochuyen

TEP_DULIEU = Path(__file__).with_name("bocau_d6.json")
CAU_HINH = ("gui_du", "hien_nay", "nen")
LOAI_CAU = {"so": 8, "quyetdinh": 4, "tep_ma": 4, "viecdo": 2, "xungho": 2}
DULIEU_MACDINH = "/dulieu"
TRAN_GUI_DU = 10 ** 12


def nap() -> dict:
    return json.loads(TEP_DULIEU.read_text(encoding="utf-8"))


def kiem_thumuc(thumuc) -> Path:
    """Chỉ nhận thư mục dữ liệu THỬ ghi rõ; `/dulieu` (mặc định của máy chủ thật) và thư mục con của nó → ValueError."""
    if not thumuc or not str(thumuc).strip():
        raise ValueError("Phải ghi rõ thư mục dữ liệu thử")
    p = Path(thumuc)
    a = os.path.normcase(os.path.abspath(str(p)))
    goc = os.path.normcase(os.path.abspath(DULIEU_MACDINH))
    if a == goc or a.startswith(goc + os.sep):
        raise ValueError("Không ghi vào thư mục dữ liệu thật " + DULIEU_MACDINH)
    return p


# ---------------- Dữ liệu tổng hợp ----------------
def chu_tin(cuoc: dict, luot: int, vai: str, dai: int) -> str:
    """01 tin của cuộc mẫu: câu sự kiện của lượt (nếu có) rồi các câu chèn xoay vòng theo lượt, tới khi đủ `dai` ký tự."""
    sk = next((s for s in cuoc["su_kien"] if s["luot"] == luot), None)
    dau = sk[vai] if sk else (cuoc["ai_mo"] if vai == "ai" else "")
    ds = cuoc["chen"]
    i = (luot * 5 + (3 if vai == "ai" else 0)) % len(ds)
    phan = [dau] if dau else []
    while len(" ".join(phan)) < dai:
        phan.append(ds[i % len(ds)])
        i += 1
    return " ".join(phan)


def dung(thumuc, nguoidung_id: str, du_lieu: dict | None = None) -> dict:
    """Ghi 02 cuộc mẫu vào H08 của `thumuc` (thư mục thử) → {"A": mã cuộc, "B": mã cuộc}. 0 lượt AI."""
    p = kiem_thumuc(thumuc)
    d = du_lieu or nap()
    kq = {}
    cn = ketnoi.mo("Bot", p)
    try:
        for ten, cuoc in d["cuoc"].items():
            ht = maso.tao()
            luc = trochuyen._bay_gio()
            cn.execute("INSERT INTO hoithoai (id, loai, nguoidung_id, tieude, trangthai, tao_luc, cap_nhat_luc)"
                       " VALUES (?, 'troly', ?, ?, 'dung', ?, ?)", (ht, nguoidung_id, cuoc["tieude"], luc, luc))
            for luot in range(1, d["so_luot"] + 1):
                for vai in ("nguoi", "ai"):
                    trochuyen._ghi_tin(cn, ht, vai, chu_tin(cuoc, luot, vai, d["dai_tin"]))
            kq[ten] = ht
    finally:
        cn.close()
    return kq


def sao_cuoc(thumuc, hoithoai_id: str) -> str:
    """Bản sao 01 cuộc (H07 gồm bản tóm + mốc đổi theo mã tin mới; H08 tin người dùng / AI theo đúng thứ tự)."""
    p = kiem_thumuc(thumuc)
    cn = ketnoi.mo("Bot", p)
    try:
        r = cn.execute("SELECT nguoidung_id, tieude, tuychon_ghim_json, tomtat, tomtat_den_tin_id FROM hoithoai"
                       " WHERE id = ?", (hoithoai_id,)).fetchone()
        if not r:
            raise LookupError("khong_co")
        moi, luc, doi = maso.tao(), trochuyen._bay_gio(), {}
        cn.execute("INSERT INTO hoithoai (id, loai, nguoidung_id, tieude, trangthai, tao_luc, cap_nhat_luc,"
                   " tuychon_ghim_json) VALUES (?, 'troly', ?, ?, 'dung', ?, ?, ?)", (moi, r[0], r[1], luc, luc, r[2]))
        for i, vai, nd in cn.execute("SELECT id, vai, noidung FROM tinnhan WHERE hoithoai_id = ? AND vai IN ('nguoi', 'ai')"
                                     " ORDER BY luc, rowid", (hoithoai_id,)).fetchall():
            doi[i] = trochuyen._ghi_tin(cn, moi, vai, nd)["id"]
        if r[3] and r[4] in doi:
            cn.execute("UPDATE hoithoai SET tomtat = ?, tomtat_den_tin_id = ? WHERE id = ?", (r[3], doi[r[4]], moi))
    finally:
        cn.close()
    return moi


# ---------------- Chấm ----------------
def chuan(chu: str | None) -> str:
    """Chuẩn chữ trước khi so: NFC, chữ thường, gộp khoảng trắng; bỏ dấu chấm / khoảng trắng ngăn nghìn giữa 02 chữ số
    ("18.450.000" = "18 450 000" = "18450000"); bỏ khoảng trắng trước "%"."""
    c = " ".join(unicodedata.normalize("NFC", str(chu or "")).casefold().split())
    c = re.sub(r"(?<=\d)[. ](?=\d{3}(?!\d))", "", c)
    return re.sub(r"\s+%", "%", c)


def cham(cau: dict, tra_loi: str | None) -> bool:
    """Đúng khi câu trả lời chứa 01 trong các đáp án (sau khi chuẩn chữ)."""
    t = chuan(tra_loi)
    return any(chuan(x) in t for x in cau["dap_an"])


# ---------------- Lượt B ----------------
@contextlib.contextmanager
def cau_hinh(ten: str):
    """Đặt 01 cấu hình trong lúc chạy (trả lại như cũ khi xong)."""
    if ten not in CAU_HINH:
        raise ValueError("Cấu hình không có: " + str(ten))
    with contextlib.ExitStack() as st:
        st.enter_context(mock.patch.object(lichsu, "NEN_BAT", ten == "nen"))
        if ten == "gui_du":
            st.enter_context(mock.patch.object(lichsu, "tran_cau", lambda *a, **k: TRAN_GUI_DU))
        elif ten == "hien_nay":
            st.enter_context(mock.patch.object(lichsu, "tran_cau", lambda *a, **k: lichsu.SAN_TRAN))
        yield ten


def chay(thumuc, nguoidung_id: str, cuoc: dict, ten_cau_hinh: str, mohinh_id: str | None = None, gui=None, tom=None,
         du_lieu: dict | None = None) -> dict:
    """Hỏi 20 câu theo 01 cấu hình → {cau_hinh, tom, ket_qua[{ma, loai, dung, tra_loi}], dung, tong, ty_le, so_lieu_du}.
    `gui` mặc định `trochuyen.gui` (lượt AI THẬT – chỉ chạy ở lượt B); `tom` mặc định `lichsu.tom`."""
    p = kiem_thumuc(thumuc)
    d = du_lieu or nap()
    gui = gui or trochuyen.gui
    tom = tom or lichsu.tom
    kq = {"cau_hinh": ten_cau_hinh, "tom": {}, "ket_qua": []}
    with cau_hinh(ten_cau_hinh):
        if ten_cau_hinh == "nen":
            dk = congai.lichsu_du_kien(mohinh_id, p) or {}
            n = lichsu.ngan_sach(dk.get("cua_so") or lichsu.CUA_SO_THIEU, lichsu.n_thongso(p))
            for ten, ht in cuoc.items():
                kq["tom"][ten] = tom(ht, n, p)
        for c in d["cau"]:
            ht = sao_cuoc(p, cuoc[c["cuoc"]])
            r = gui(ht, nguoidung_id, c["hoi"], p, mohinh_id=mohinh_id)
            tl = ((r or {}).get("tra_loi") or {}).get("noidung") or ""
            kq["ket_qua"].append({"ma": c["ma"], "loai": c["loai"], "dung": cham(c, tl), "tra_loi": tl[:500]})
    kq["dung"] = sum(1 for x in kq["ket_qua"] if x["dung"])
    kq["tong"] = len(kq["ket_qua"])
    kq["ty_le"] = kq["dung"] / kq["tong"] if kq["tong"] else 0
    kq["so_lieu_du"] = all(x["dung"] for x in kq["ket_qua"] if x["loai"] == "so")
    return kq


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="bocau_d6")
    con = ap.add_subparsers(dest="lenh", required=True)
    a = con.add_parser("dung")
    a.add_argument("--thumuc", required=True)
    a.add_argument("--nguoidung", required=True)
    b = con.add_parser("chay")
    b.add_argument("--thumuc", required=True)
    b.add_argument("--nguoidung", required=True)
    b.add_argument("--cuoc", required=True)
    b.add_argument("--cau-hinh", required=True, choices=CAU_HINH)
    b.add_argument("--mohinh")
    b.add_argument("--dong-y-goi-ai", action="store_true")
    x = ap.parse_args(argv)
    if x.lenh == "dung":
        print(json.dumps(dung(x.thumuc, x.nguoidung), ensure_ascii=False))
        return 0
    if not x.dong_y_goi_ai:
        print("Lệnh chay gọi AI thật (lượt B): thêm --dong-y-goi-ai sau khi đã được duyệt hạn mức.", file=sys.stderr)
        return 2
    ma = x.cuoc.split(",")
    kq = chay(x.thumuc, x.nguoidung, {"A": ma[0], "B": ma[1]}, x.cau_hinh, x.mohinh)
    print(json.dumps(kq, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
