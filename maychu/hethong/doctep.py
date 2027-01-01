"""Việc đọc hiểu 01 lô ở Cổng nạp: bản nhìn rút gọn → AI viết cách tách → máy chép số từ tệp gốc theo cách tách rồi tự kiểm (0.12.9
T129-H2, H3, H4, H5; QĐ903, QĐ905, QĐ35). Tệp cùng bố cục đã xác nhận (`bocuc`) thì máy tự tách, không gọi AI.

Chạy nền, mỗi lô 01 việc. Mỗi lượt AI tối đa 180 giây, mỗi lần đọc tối đa 03 lượt. Lỗi, hết hạn mức, câu trả lời hỏng thì giữ lô, nêu
lý do, đọc lại được. Không ghi số liệu nào ở đây: kết quả là cách tách, câu máy cần hỏi và số dòng, lưu ở `ketqua_json` của dòng G02 kèm
mã băm của tệp (số hàng trong đó chỉ đúng cho đúng tệp này); lúc ghi số thì chép lại từ tệp gốc. Nhật ký chỉ có mã lô, số lượt, khóa lý do; không có chữ trong tệp, chữ của AI."""
from __future__ import annotations

import functools
import hashlib
import json
import logging
import re
import threading
from datetime import timedelta
from pathlib import Path

from maychu.dulieu import bomachung, dsmorong, ketnoi, maso, muigio
from maychu.hethong import bocuc, capnhat, congnap, ghiso, loaitep, tinhthu, xemso
from maychu.hethong.congnap import LoiNap
from maychu.hethong.mohinh import apcach, bannhin, cachtach, congai, docchu, docgia, luot, traloi, tudogop, tukiem
from maychu.hethong.taikhoan import quyen

log = logging.getLogger(__name__)
LOAI = "doctep"
GIAY_AI = 180        # QĐ905: 01 lượt AI đọc tệp; việc khác giữ `congai.GIAY_TOIDA`
LUOT_TOIDA = 3       # QĐ905: lượt AI cho 01 lần đọc, gồm cả lượt sửa; lượt trả lời câu hỏi tính riêng, tối đa `traloi.LUOT_TOIDA` (QĐ935)
# CTO đặt: trần token câu trả lời, chỉ cho lượt đọc tệp (việc khác giữ 4.096). Trần của các mô hình đang dùng là 128.000, Haiku 4.5 là 64.000
# (platform.claude.com/docs/en/models/overview, đọc 22/12/2026); phần suy nghĩ tính chung trong trần. 21.333 là ngưỡng bộ thư viện
# của hãng tự từ chối khi chờ trọn câu trả lời; API không có luật này. Phần mềm gọi thẳng API nhưng vẫn giữ dưới ngưỡng đó: 01 lượt chỉ
# chờ `GIAY_AI`, trần cao hơn cũng không kịp viết. Chạm trần thì xin viết gọn 01 lần (`_GON`).
TRA_TOIDA = 21_000
MUC_TOIDA = 200      # CTO đặt: số hàng, số giá trị giữ cho mỗi câu hỏi, mỗi điều báo; số đếm đủ ở `so_dong`, `so_hang`
_GON = ("câu trả lời dài quá nên bị cắt giữa chừng: viết JSON trên 01 dòng, không thụt lề; bỏ mọi mục không bắt buộc; mỗi chỗ giải thích tối đa 05 từ;"
        " các hàng cùng điều kiện gộp vào 01 vùng bỏ")
LOAI_VIEC = "viecnen_chung"
_KHONG_DOC = ("qua_dai", "qua_lon", "cham_tran")   # có phần tệp AI không nhìn thấy bố cục: giữ lô, không đọc thiếu
_LUONG: set[threading.Thread] = set()
_KHOA = threading.Lock()


class _Giu(Exception):
    """Dừng đọc, giữ lô: `ly_do`, `loi_ma` là khóa để giao diện đổi ra chữ."""

    def __init__(self, ly_do: str, loi_ma: str | None = None):
        super().__init__(ly_do)
        self.ly_do, self.loi_ma = ly_do, loi_ma


# ------------------------------------------------------------------ bắt đầu, xem kết quả
def bat_dau(lo: str, p: dict, thumuc: Path | None = None, bo_nho: bool = False) -> dict:
    """Bấm Đọc: kiểm rồi chạy nền → {trangthai: "dangdoc"}. Lô đang đọc thì không chạy thêm. Lỗi: 404 khong_co · 409 chua_co_bangoc,
    khong_phai_bang, da_xong, dang_capnhat · 409 / 507 của Google Drive, ổ trống. `bo_nho` = AI đọc lại từ đầu, không dùng bố cục đã nhớ.
    Lô đã ghi chỉ đọc lại khi kết quả đọc cũ không còn dùng được (sau khi cập nhật bản): máy chép lại từ tệp gốc theo cách tách đã lưu, 0 lượt AI →
    {trangthai: "da_ghi"}; cách tách cũ cũng không dùng được thì đọc lại từ đầu. Số trong Kho sạch giữ nguyên."""
    fg = congnap._tep_cua_lo(lo, p, thumuc)
    if loaitep.nhom(fg["dinhdang"]) != "a":
        raise LoiNap(409, "khong_phai_bang")
    if capnhat.dang_cho():
        raise LoiNap(409, "dang_capnhat")
    congnap.kiem_truoc(p, fg["ten"] or "", thumuc)

    def nhan(cn):
        tt = cn.execute("SELECT trangthai FROM lonap WHERE id = ?", (lo,)).fetchone()[0]
        if tt in ("moi", "cho_xuly"):
            cn.execute("UPDATE lonap SET trangthai = 'dangdoc' WHERE id = ?", (lo,))
        return tt
    cu = congnap._giao_dich("Dulieu_Chinh", thumuc, nhan)
    if cu == "dangdoc":
        return {"trangthai": "dangdoc"}
    truoc = nguoi = None
    if cu in ("moi", "cho_xuly"):          # `moi` = cả lô có lần đọc bị cắt giữa chừng
        nguoi = _cau_nguoi(lo, fg["bam"], thumuc)
    if cu == "xong":
        r = _doc_viec(lo, thumuc)
        kq = json.loads(r[1] or "{}") if r else {}
        if r and r[0] == "dangchay":
            return {"trangthai": "dangdoc"}
        if _con_dung(kq, fg["bam"]):
            raise LoiNap(409, "da_xong")
        if _chep_lai(lo, r, kq, fg["bam"], p, thumuc):
            return {"trangthai": "da_ghi"}
        truoc = {k: kq[k] for k in ("ghi", "traloi", "tl_cu", "ten_mo", "tudo") if k in kq}
    elif cu not in ("moi", "cho_xuly"):
        raise LoiNap(409, "da_xong")
    viec = maso.tao()
    try:
        _mo_viec(viec, lo, fg["bam"], thumuc, truoc or _giu_cau(nguoi))
        t = threading.Thread(target=_chay, args=(viec, lo, fg, p, thumuc, bo_nho, truoc, nguoi), name=f"doctep-{lo}", daemon=True)
        with _KHOA:
            t.start()
            _LUONG.add(t)
    except BaseException:
        _lat_lo(lo, cu, thumuc)
        _dong_viec(viec, "hong", None, thumuc)
        raise
    return {"trangthai": "dangdoc"}


def _cau_nguoi(lo: str, bam: str, thumuc) -> dict | None:
    """Đọc lại tệp: các câu người nạp đã trả lời (`traloi`), đã bấm Đổi (`mo`) ở lần đọc trước. AI không trả lời lại, không đổi các câu đó (QĐ935)."""
    r = _doc_viec(lo, thumuc)
    kq = json.loads(r[1] or "{}") if r else {}
    if kq.get("bam") != bam:
        return None
    return {"traloi": {i: x for i, x in (kq.get("traloi") or {}).items() if x.get("boi") != "ai"}, **_da_mo(kq), "tudo": kq.get("tudo")}


def _da_mo(kq: dict) -> dict:
    mo = (kq.get("tra_loi") or {}).get(xemso.MO_LAI) or {}
    return {"mo": mo.get("ds") or [], "mo_giu": mo.get("giu")}


def _giu_cau(nguoi: dict | None) -> dict:
    """Câu của người nạp, ghi sẵn vào lần đọc mới: lần đọc đó lỗi hoặc bị cắt giữa chừng thì lần sau vẫn còn."""
    if not nguoi:
        return {}
    return {"traloi": nguoi["traloi"]} | ({"tudo": nguoi["tudo"]} if nguoi.get("tudo") else {}) | ({"tra_loi": xemso.mo_lai(None, nguoi["mo"], nguoi.get("mo_giu"))} if nguoi["mo"] else {})


def _chep_lai(lo: str, r: tuple | None, kq: dict, bam: str, p: dict, thumuc) -> bool:
    """Lô đã ghi, kết quả đọc lưu theo bản cũ: chép lại từ tệp gốc bằng cách tách và câu trả lời đã lưu, 0 lượt AI → được không."""
    if not kq.get("cach_tach") or kq.get("bam") != bam or kq.get("ly_do") not in ("cho_chu", "da_hieu") or kq.get("che") != bannhin.BAN_CHE and not kq.get("khuon_id"):
        return False           # tên tạm của trang, cột trong cách tách chỉ đúng với bản che đã dùng
    shop = _shop(thumuc)
    try:
        so = tinh_tu_tep(lo, kq, kq.get("traloi") or {}, shop, p, thumuc)
    except LoiNap:
        raise
    except Exception as e:  # noqa: BLE001 - cách tách theo khuôn cũ: đọc lại từ đầu
        log.warning("cách tách đã lưu không còn dùng được: %s", type(e).__name__)
        return False
    if not _luu_lai(r[2], _phan_luu(so, kq, shop) | {"goi": so["goi"], "goi_thu": so["goi_thu"], "che": bannhin.BAN_CHE}, kq.get("lan", 0), thumuc):
        raise LoiNap(409, "cau_da_doi")
    congnap._f04("chep_lai", f"lô {lo}", p, thumuc=thumuc)
    return True


def _lo(lo: str, p: dict, thumuc) -> tuple:
    """(trạng thái, mã băm, tên tệp, đuôi tệp) của lô người này được xem."""
    dk, ts = congnap._loc(p, thumuc)
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        r = cn.execute(f"SELECT l.trangthai, l.khoa_chongtrung FROM lonap l WHERE l.id = ? AND {dk}", [lo, *ts]).fetchone()
    finally:
        cn.close()
    if not r:
        raise LoiNap(404, "khong_co")
    fg = congnap._b02(r[1], thumuc) or {}
    return *r, fg.get("ten") or "", fg.get("dinhdang") or ""


def _viec_moi(cn, lo: str, cot: str) -> tuple | None:
    """Lần đọc mới nhất của lô ở G02."""
    return cn.execute(f"SELECT {cot} FROM viecnen WHERE loai = ? AND khoa_chongtrung = ? AND trangthai <> 'huy' ORDER BY tao_luc DESC, rowid DESC LIMIT 1",
                      (LOAI, f"{LOAI}:{lo}")).fetchone()


def _tinh_trang(tt: str, bam: str, v: dict | None, p: dict) -> tuple[str, str | None]:
    """Trạng thái đọc của 01 lô, dùng chung cho danh sách và màn 01 lô. `tt`, `bam` = trạng thái lô, mã băm tệp; `v` = phần tóm tắt lần đọc mới nhất
    (`_TOM`)."""
    if tt in ("dangdoc", "loaibo", "xong"):
        return {"dangdoc": "dangdoc", "loaibo": "bo", "xong": "da_ghi"}[tt], None
    if not v:
        return "chua_doc", None
    if v["viec"] != "xong" or v["bam"] != bam:
        return "giu", "bi_ngat"
    if v["che"] != bannhin.BAN_CHE or v["ly_do"] in ("cho_chu", "da_hieu") and v["ban"] != xemso.BAN_GOI:
        return "chua_doc", None
    if v["ly_do"] not in ("cho_chu", "da_hieu"):
        return "giu", v["ly_do"]
    con = v["con"] or []
    if con and (set(con) - {"CH8", "CH9"} or quyen.duoc_phep(p, "man", "06", "sua")):
        return "hoi", "cho_chu"
    # tên shop chưa khai, bố cục mới: chỉ Chủ xác nhận
    return "cho_xacnhan" if con or not v["khuon"] and not quyen.la_chu(p) else "xem", "cho_chu" if con else "da_hieu"


_TOM = ("bam", "che", "ly_do", "ban", "khuon", "con", "shop", "cho")
_COT_TOM = "trangthai, " + ", ".join(f"json_extract(ketqua_json, '$.{x}')" for x in ("bam", "che", "ly_do", "goi.ban", "khuon_id", "con", "shop", "ghi[0].cho"))


def _tom(kq: dict, viec: str) -> dict:
    return {"viec": viec, "bam": kq.get("bam"), "che": kq.get("che"), "ly_do": kq.get("ly_do"), "ban": (kq.get("goi") or {}).get("ban"),
            "khuon": kq.get("khuon_id"), "con": kq.get("con"), "shop": kq.get("shop"), "cho": (next(iter(kq.get("ghi") or ()), None) or {}).get("cho")}


def tom_lo(ds: list[tuple[str, str, str]], p: dict, thumuc: Path | None = None) -> list[dict]:
    """Danh sách lô: mỗi (mã lô, trạng thái lô, mã băm) → {trangthai, ly_do, so_cau, trung_so = True khi số giống hết số đã có, chỉ khác ngày: chờ xác nhận}. Lô đã ghi
    thì theo tin chuông của lô: cả lô không còn dòng nào ở báo cáo là `trung_so`, còn một phần thì câu trùng số nằm ở `cho` như các phần đang chờ khác."""
    from maychu.hethong.giamsat import thongbao
    ra, shop = [], _shop(thumuc)
    bam_shop, mo = _bam_shop(shop), thongbao.lo_trung(thumuc)
    trung = {i: x for i, x in _cho_trung(thumuc).items() if x and x["con"] and i in mo} if any(tt == "xong" and lo in mo for lo, tt, _ in ds) else {}
    cn = ketnoi.mo("Viecnen", thumuc)
    try:
        for lo, tt, bam in ds:
            r = _viec_moi(cn, lo, _COT_TOM) if tt not in ("dangdoc", "loaibo") else None
            v = {"viec": r[0], **dict(zip(_TOM, r[1:]))} if r else None
            if v:
                v["con"], v["cho"] = json.loads(v["con"] or "[]"), json.loads(v["cho"] or "[]")
                if tt == "xong" and any(x["ma"] == "CH2" for x in v["cho"]):
                    v["cho"] = _chua_ghi(v["cho"], *(json.loads(y or "{}") for y in _viec_moi(cn, lo, "json_extract(ketqua_json, '$.ghi[0].tl.traloi'), json_extract(ketqua_json, '$.tudo')")))
            t, ly = _tinh_trang(tt, bam, v, p)
            if v and v["shop"] != bam_shop and tt != "xong" and t in ("hoi", "cho_xacnhan", "xem"):       # Bộ mã chung vừa đổi: đếm lại câu, mỗi lần đổi 01 lượt
                viec, kq = _viec_moi(cn, lo, "id, ketqua_json")
                kq = json.loads(kq) | {"lonap": lo}
                _dem_lai(viec, kq, _xem(kq, shop, (congnap._b02(bam, thumuc) or {}).get("ten") or "", "", lo, thumuc), bam_shop, thumuc)
                v = _tom(kq, v["viec"])
                t, ly = _tinh_trang(tt, bam, v, p)
            ra.append({"trangthai": t, "ly_do": ly, "so_cau": len(v["con"]) if t in ("hoi", "cho_xacnhan") else 0}
                  | ({"trung_so": True} if t in ("hoi", "cho_xacnhan") and "CH15" in v["con"] or t == "da_ghi" and lo in mo and lo not in trung else {})
                      | ({"cho": cho} if tt == "xong" and (cho := [*(v and v["cho"] or ()), *({"ma": "CH15", "ly": "kho", "so_dong": x["so_dong"], "cau": x["cau"]} for x in [trung.get(lo)] if x)]) else {}))
    finally:
        cn.close()
    return ra


def _cho_trung(thumuc) -> dict:
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        return ghiso.cho_hoi(cn, thumuc)
    finally:
        cn.close()


def _dem_lai(viec: str, kq: dict, x: dict, bam_shop: str, thumuc, sua: dict | None = None) -> bool:
    """Khai thêm shop, sang ngày mới: câu hỏi đổi thì phần lưu cho danh sách lô đổi theo → câu có đổi không. `sua` = phần sắp lưu (`luu_xem`): ghi thêm vào đó, chưa lưu."""
    con = [q["ma"] for q in x["cau"]]
    doi = con != kq["con"]
    if doi or kq.get("shop") != bam_shop:
        moi = {"con": con, "ly_do": "cho_chu" if con or kq.get("thieu") else "da_hieu", "shop": bam_shop}
        kq.update(moi)
        if sua is None:
            _luu_lai(viec, moi, kq.get("lan", 0), thumuc)
        else:
            sua |= moi
    if sua is None:
        _chuong(kq["lonap"], "CH15" in con, thumuc)
    else:
        sua["con"] = con
    return doi


def _chuong(lo: str, trung: bool, thumuc) -> None:
    """Tin chuông của lô có số giống hết số đã có: mở khi còn chờ trả lời, đóng khi hết. Chuông hỏng không chặn việc nạp."""
    from maychu.hethong.giamsat import thongbao
    try:
        thongbao.bao_nap_trung(lo, trung, thumuc)
    except Exception as e:  # noqa: BLE001
        log.warning("chưa báo được chuông của lô %s: %s", lo, type(e).__name__)


def chuong_trung(thumuc) -> None:
    """Ghi hoặc loại bỏ 01 tệp có thể làm tệp đã ghi khác có số chưa vào báo cáo mà chưa ai trả lời câu trùng số: báo ở chuông, danh sách lô (QĐ925, QĐ926).
    Lô đang trả lời lại dở thì còn câu trùng số là còn báo."""
    from maychu.hethong.giamsat import thongbao
    try:
        mo = thongbao.lo_trung(thumuc)
        ds = _cho_trung(thumuc)
        cn = ketnoi.mo("Viecnen", thumuc)
        try:
            con = {i: (_viec_moi(cn, i, "json_extract(ketqua_json, '$.con')") or ("",))[0] or "" for i in ds}
        finally:
            cn.close()
    except Exception as e:  # noqa: BLE001 - số đã ghi xong, phần báo hỏng không làm hỏng lượt ghi
        log.warning("chưa xét được các lô chờ xác nhận số trùng: %s", type(e).__name__)
        return
    for i, cho in ds.items():
        if (nay := bool(cho) or "CH15" in con[i]) != (i in mo):
            _chuong(i, nay, thumuc)


def luu_xem(lo: str, viec: str, sua: dict, lan: int, p: dict, thumuc, cau_go: tuple = ()) -> dict:
    """Lưu câu trả lời → màn đọc như `ket_qua`. Dựng màn bằng phần sắp lưu trước, dựng được mới lưu: dựng hỏng thì các câu trước đó còn nguyên, tệp vẫn mở được (QĐ1021).
    Lỗi: 409 cau_da_doi."""
    sua = json.loads(json.dumps(sua))          # đúng dạng sẽ đọc lại từ chỗ lưu
    ra = ket_qua(lo, p, thumuc, sua)
    if not _luu_lai(viec, sua, lan, thumuc, cau_go):
        raise LoiNap(409, "cau_da_doi")
    if "con" in sua and (ra["trangthai"] != "da_ghi" or ra["nhap"]):
        _chuong(lo, "CH15" in sua["con"], thumuc)
    return ra


def ket_qua(lo: str, p: dict, thumuc: Path | None = None, sua: dict | None = None, _da: frozenset = frozenset(), _cam: frozenset = frozenset()) -> dict:
    """Lần đọc mới nhất của lô → {trangthai, doc_lai, …}. `trangthai`: chua_doc · dangdoc (kèm da_chay, buoc) · hoi (chờ người nạp trả lời) · xem (đủ để
    ghi) · cho_xacnhan (chờ Chủ) · da_ghi (đã vào Kho sạch; `nhap` = tình trạng phần trả lời lại chưa ghi, hoặc None) · giu (chưa đọc được, xem `ly_do`) · bo (lô đã loại bỏ). hoi, xem, cho_xacnhan, da_ghi có thêm
    số sẽ ghi, câu hỏi: `xemso.xem`, và phần so với số đang ghi: `ghiso.SoSanh`. `hoi_lai` = lô đã ghi đang chờ trả lời câu trùng số, chưa đổi câu nào.
    `sua` = phần sắp lưu (`luu_xem`): tính như đã lưu, không lưu gì; phần máy phải lưu thêm thì ghi vào đó."""
    from maychu.hethong.giamsat import thongbao
    tt, bam, ten, dinhdang = _lo(lo, p, thumuc)
    cn = ketnoi.mo("Viecnen", thumuc)
    try:
        r = _viec_moi(cn, lo, "trangthai, ketqua_json, batdau_luc, id") if tt != "loaibo" else None
    finally:
        cn.close()
    kq = (json.loads(r[1] or "{}") if r else {}) | (sua or {})
    t, ly = _tinh_trang(tt, bam, _tom(kq, r[0]) if r else None, p)
    dang = {"da_chay": max(0, int((muigio.bay() - muigio.gio_hien(r[2], thumuc)).total_seconds())), "buoc": kq.get("buoc") or "ai_doc"} if r and r[0] == "dangchay" else {}
    if t in ("dangdoc", "bo"):
        return {"trangthai": t, "doc_lai": False} | (dang if t == "dangdoc" else {})
    ra = {"trangthai": t, "doc_lai": tt in ("moi", "cho_xuly")}
    if t == "da_ghi":
        ra["da_ghi"] = _da_ghi(lo, thumuc)
        if not _con_dung(kq, bam):            # kết quả đọc lưu theo bản cũ: vẫn báo đã ghi, bấm Đọc lại thì xem, trả lời lại được
            if dang:
                return ra | {"nhap": "dangdoc"} | dang
            giu = _tinh_trang("cho_xuly", bam, _tom(kq, r[0]), p) if r else (None, None)
            return ra | {"nhap": None, "doc_lai": True} | ({"ly_do": giu[1], "loi_ma": kq.get("loi_ma")} if giu[0] == "giu" else {})
    if t == "chua_doc" or ly == "bi_ngat":
        return ra | ({"ly_do": ly} if ly else {})
    ct = kq.get("cach_tach") or {}
    ra |= {"ly_do": ly} | {k: kq.get(k) for k in ("loi_ma", "luot", "thieu", "chua_doc", "dung_lai_luc")} | {k: ct.get(k) for k in ("tep_la", "loai_tep", "co_thong_tin", "ky", "hoi")}
    if t == "giu":
        return ra
    shop = _shop(thumuc)
    nhap = t == "da_ghi" and _co_nhap(kq, ra["da_ghi"]["luc"])
    x = None
    if t != "da_ghi" and not (cu := _het_dung(kq, shop, lo, thumuc) | _bo_do(kq)):
        x = _xem(kq, shop, ten, dinhdang, lo, thumuc, False)
        cu = _doc_lech(kq["traloi"], x["cau"])
    if t != "da_ghi" and cu:
        _cam |= _da & cu          # máy đã trả lời lại 01 lần mà vẫn không có chỗ dựa: để người nạp trả lời. Mỗi câu bị bỏ nhiều nhất 02 lần nên vòng này luôn dừng
        so = tinh_tu_tep(lo, kq | ({"tra_loi": (kq.get("tra_loi") or {}) | xemso.mo_lai(kq.get("tra_loi"), sorted(_cam))} if _cam else {}), {i: x for i, x in kq["traloi"].items() if i not in cu}, shop, p, thumuc)
        moi = {"goi": so["goi"], "goi_thu": so["goi_thu"]} | _phan_luu(so, kq, shop)
        if sua is None:
            _luu_lai(r[3], moi, kq.get("lan", 0), thumuc)
        else:
            sua |= json.loads(json.dumps(moi))
        return ket_qua(lo, p, thumuc, sua, _da | cu, _cam)
    x = x or _xem(kq, shop, ten, dinhdang, lo, thumuc, t == "da_ghi" and not nhap)
    if (t != "da_ghi" or nhap) and _dem_lai(r[3], kq, x, _bam_shop(shop), thumuc, sua):
        ra["trangthai"], ra["ly_do"] = _tinh_trang(tt, bam, _tom(kq, r[0]), p)
    ra["nhap"] = _tinh_trang("cho_xuly", bam, _tom(kq, r[0]), p)[0] if nhap else None
    if t == "da_ghi" and not nhap and x["cau"] and lo in thongbao.lo_trung(thumuc):          # đang báo có số trùng chưa ai trả lời: mở ra là thấy câu hỏi (QĐ925)
        ra |= {"nhap": "hoi", "hoi_lai": True}
        if (c := _cho_trung(thumuc).get(lo)) and not c["con"]:          # không còn dòng nào của tệp ở báo cáo
            x["phan"] = [y | ({"tinhtrang": "de_cho"} if y["tinhtrang"] == "da_ghi" else {}) for y in x["phan"]]
    if t == "da_ghi" and not ra["nhap"] and x["cau"]:          # câu mới hiện vì sổ đã khác, bảng so chưa đủ: màn cần biết tệp có bị ghi đè không để đưa nút ghi lại (QĐ1031)
        ra["da_ghi"]["bi_de"] = _bi_de(lo, thumuc)
    ra |= x | {"so_cau": len(x["cau"]), "bocuc": _bocuc(kq.get("khuon_id"), thumuc), "da_ghi": ra.get("da_ghi")}
    hoi, tl = {i for q in x["cau"] for i in q.get("cung") or (q["id"],)}, xemso.dang_dung(kq["traloi"])         # đã trả lời mà nay lại hỏi (shop đã chọn bị gỡ): chỉ hiện câu đang hỏi
    da = _gop_da([_cau_da(c, tl[i]) for i, c in kq["xong"].items() if i not in hoi], tl)
    con = [_cau_da(q | {"so_dong": xemso._Xem.dem_hang([kq["xong"][j] for j in q.get("cung") or [i] if j in kq["xong"]])}, t | {"con_lai": q["so_dong"]}, kq["xong"][i]["dulieu"]) if (t := tl.get(i := q["id"]) or {}).get("td") else q | {"con_lai": q["so_dong"]} for q in x["cau"]]
    ra["cau"] = [{"con_lai": 0} | {k: v for k, v in c.items() if k not in ("dau", "dau_cung", "cac_hang")} | {"ai": _y_ai(kq, c)} for c in (*da, *ra.pop("cau_da"), *con)]
    cho = xemso.gop_cho(ra.pop("hang_cho"), ra["cau"], ra["bao"])
    ra["cho"] = luu if t == "da_ghi" and not ra["nhap"] and (luu := (next(iter(kq.get("ghi") or ()), None) or {}).get("cho")) is not None else cho
    ra["cho"] = _chua_ghi(ra["cho"], kq["traloi"], kq.get("tudo"))          # tệp đã ghi: đúng phần chờ của lần ghi đó, như danh sách lần nạp
    if nhap:                                  # câu trả lời lại chưa ghi: kèm câu trả lời của lần ghi trước, để màn nêu cả hai (QĐ926 điểm 2)
        cu = _tl_ghi(kq, ra["da_ghi"]["luc"])["traloi"]
        for c in ra["cau"]:
            t = cu.get(c["id"])
            if t and c.get("traloi") and any(t.get(k) != c["traloi"].get(k) for k in ("chon", "them")):
                c["lan_truoc"] = {k: t.get(k) for k in ("chon", "them")}
    go = hoi | {i for i, t in tl.items() if t.get("giu_trang")}          # trang đang nằm lại vì câu gõ chưa áp dụng: màn phải thấy câu đó, để người nạp bỏ hoặc gõ lại
    ra["tudo"], ra["tudo_cho"] = _cau_go(cau_go(kq), go), [y for d in (kq.get("tudo_cho") or {}).values() if (y := _cau_go(d, go))]
    dung = {y["id"] for t in tl.values() for y in t.get("td") or ()}
    ra["da_go"] = {i: {"goc": y["goc"], "hieu": y["thaotac"]} | ({"so": xemso.so_trong_tep(kq["goi"], y["so"], x["o_lai"])} if y.get("so") else {}) for i, y in (kq.get("tudo") or {}).items() if i in dung}        # chữ người nạp đã gõ ở các câu đang dùng
    if mat := sum(bool(y.get("mat") and y["phan"]) for y in (kq.get("tudo") or {}).values()):      # câu gõ cho 01 câu hỏi thì câu đó đã hỏi lại
        ra["bao"] = [*ra["bao"], {"ma": "cau_go_bo", "so": mat, "them": {}}]
    het = set()
    for i, (go, thay) in tudogop.so_thay([y for t in tl.values() for y in t.get("td") or ()]).items():          # số đã gõ lại, gỡ sau đó: mỗi ô chỉ còn 01 dòng
        if thay and i in ra["da_go"]:
            bo = {(t, r, f) for t, r, _, f in thay}
            so = [y for y in ra["da_go"][i].pop("so", ()) if go - thay and (y["trang"], y["hang"], y["truong"]) not in bo]
            ra["da_go"][i] |= {"so": so} if so else {}
            het |= set() if go - thay or any(y["ma"] != "so" for y in ra["da_go"][i]["hieu"]) else {i}
    ra["da_go"] = xemso._bo_ten_csv(ra["da_go"])
    del ra["o_lai"]
    _cau_sua(kq, tl, ra, het)
    ra["duoc_ghi"] = (ra["nhap"] or ra["trangthai"]) in ("xem", "da_ghi") and not x["cau"] and x["duoc_ghi"] and quyen.duoc_phep(p, "man", "04", "sua")
    return ra


_COT_CAU_GO = ("id", "cau", "phan", "goc", "chuoi", "trangthai", "hieu", "thu", "tong", "con_lai", "so_doi", "khac_tep", "hoi", "dau_thu", "loi_ma", "dung_lai_luc")


def so_phan(ma) -> int | None:
    """Mã phần trên màn ("p2", "p2q", "p2t", "p2d", "p2k", "p2qk") → thứ tự phần trong tệp."""
    m = re.fullmatch(r"p([0-9]{1,4})(?:[qtd]|q?k)?", ma) if isinstance(ma, str) else None
    return int(m[1]) if m else None


def cac_phan(ma) -> list[int]:
    """01 hàng trên màn gộp nhiều trang tính giống nhau thì gửi đủ mã các phần, cách nhau dấu phẩy; có mã lạ → []."""
    ds = [so_phan(x) for x in ma.split(",")] if isinstance(ma, str) and len(ma) <= 4000 else [None]
    return [] if None in ds else sorted(set(ds))


def _cau_sua(kq: dict, tl: dict, ra: dict, het: set) -> None:
    """`phan[].sua` = mã các câu gõ còn hiệu lực ở phần đó mà không nằm ở câu hỏi nào: gõ ở "Sửa cách hiểu", hoặc gõ ở câu hỏi nay đã đổi câu trả lời mà ý khác
    còn dùng (`da_go[].hieu` khi đó chỉ nêu ý còn dùng). Người nạp thấy và bỏ được từng câu. `het` = các câu chỉ gõ số mà mọi số nay câu sau đã thay: không nêu."""
    o_cau = {y["id"] for i, t in tl.items() if i != tudogop.SUA for y in t.get("td") or ()}
    for y in (kq["traloi"].get(tudogop.SUA) or {}).get("td") or ():
        if y["id"] in o_cau or y["id"] in het:
            continue
        go, dong = (kq.get("tudo") or {}).get(y["id"]) or {}, [(t, a, b) for x in y["ap"] for t, _, khoang in x["dong"] for a, b in khoang]
        dung = [z for z in ra["phan"] if go.get("phan") and z["ma"] in go["phan"].split(",")]
        if not dung:
            so = {*(y.get("phan") or ()), *(c["phan"] for c in y.get("ct") or ())}
            co = {so_phan(z["ma"]): z for z in reversed(ra["phan"]) if so_phan(z["ma"]) in so or not so and (v := z["vung"]) and any(t == v["trang"] and a <= v["den"] and b >= v["tu"] for t, a, b in dong)}
            dung = [*co.values()] or ra["phan"][:1]
        for z in dung:
            z["sua"] = [*(z["sua"] or ()), y["id"]]
        if not go.get("phan") and y["id"] in ra["da_go"]:
            ra["da_go"][y["id"]]["hieu"] = tudogop.y_con(ra["da_go"][y["id"]]["hieu"], y)


def khoa_go(d: dict) -> str:
    """Câu gõ của câu hỏi nào, của phần nào."""
    return f"p:{d['phan']}" if d["phan"] else f"q:{d['cau']}"


def cau_go(kq: dict) -> dict | None:
    """Câu gõ tự do đang làm dở. Máy chủ tắt giữa lúc AI dịch thì câu gõ còn nguyên, gửi lại được."""
    d = kq.get("tudo_dang")
    return d | {"trangthai": "loi", "loi_ma": "ai_loi"} if d and d["trangthai"] == "dang_hieu" and d["boot"] != luot.BOOT_ID else d


def _cau_go(d: dict | None, hoi: set) -> dict | None:
    """01 câu gõ dở cho màn; câu hỏi nay không còn thì không hiện."""
    if not d or not d["phan"] and d["cau"] not in hoi:
        return None
    return xemso._bo_ten_csv({k: d.get(k) for k in _COT_CAU_GO})


def _cau_da(q: dict, t: dict, du: dict | None = None) -> dict:
    """Câu đã trả lời. Câu gõ tự do: `them.tudo` = các câu gõ đã nhận, `con_lai` = số dòng câu gõ chưa nói tới, máy vẫn hỏi."""
    td = [y["id"] for y in t.get("td") or () if y["id"] not in (tinhthu.AI, xemso.KHO)]
    if q["ma"] == "CH11" and t["chon"] != "de_cho" and (rieng := tudogop.cot_cho(t, q["id"])):          # gõ để chờ từng cột: chỉ nêu các cột đó (QĐ956, QĐ1010)
        dl = du or q["dulieu"]
        lech = {x["cot"]: x["truong"] for x in dl.get("cot_lech") or ()}          # GMV/đơn lệch là 02 cột đem chia
        ten = {c: "gmv" if f == "gmv_don" else f for c, f in lech.items()}
        ds = [x | {"truong": ten.get(x["cot"], "so_don" if "gmv_don" in lech.values() else None)} for x in dl.get("cac_cot") or ()]
        if cho := [x for x in ds if x["cot"] in rieng] if {x["cot"] for x in ds} - rieng else []:
            q = q | {"dulieu": q["dulieu"] | {"cho_cot": cho}}
    if td and t["chon"] != xemso.TU_DO and (so_go := q["dulieu"].get("so_go")):          # đã gõ riêng cho vài hàng rồi mới trả lời phần còn lại: câu kết luận chỉ đếm phần còn lại
        da = {z for y in t["td"] for a in y["ap"] for z in tudogop.mo(a["dong"])}
        con = [x for x in so_go if (x["trang"], x["hang"]) not in {z[:2] for z in da}]
        if con:
            q = q | {"dulieu": q["dulieu"] | {"so_go": con, "so_o": q["dulieu"]["so_o"] - len(so_go) + len(con)}}
    return q | {"con_lai": t.get("con_lai", 0), "traloi": {"chon": t["chon"], "them": (t.get("them") or {}) | {"tudo": td} if td else t.get("them")} | {"boi": t.get("boi", "nguoi")}}


def _gop_da(ds: list[dict], tl: dict) -> list[dict]:
    """Câu trùng ở nhiều trang, trả lời 01 lần: hiện 01 câu, đứng ở chỗ câu đầu; bấm Đổi thì hỏi lại cả các trang đó."""
    nhom: dict = {}
    for q in ds:
        t = tl[q["id"]]
        nhom.setdefault((*t["cung"],) if t.get("cung") else q["id"], []).append(q)
    return [x[0] if len(x) == 1 else xemso._Xem.gop_man(x) for x in nhom.values()]


def _doc_lech(tl: dict, cau: list[dict]) -> set[str]:
    """Cách đọc chữ trong ô (dấu số, ô có chữ "nghìn") máy theo lần trước mà nay ra số lệch cỡ: hỏi lại đúng câu đó, thay cho câu số lệch cỡ (QĐ990)."""
    lech = {y["cot"] for q in cau if q["ma"] == "CH11" for y in q["dulieu"].get("cot_lech") or ()}
    return {i for i, x in tl.items() if x.get("can") == "nho" and apcach.doc_o(i) and not i.startswith("CH5:") and i.rpartition(":")[2] in lech}


def _het_dung(kq: dict, shop: list[dict], lo: str, thumuc) -> set[str]:
    """Các câu loại tiền, đơn vị máy đã tự trả lời ở lô chưa ghi mà nay không còn chỗ dựa: shop không còn số nào (lô trước đã loại bỏ), hoặc chưa đủ số cũ để
    theo loại tiền shop khai."""
    tl = {i: x for i, x in kq["traloi"].items() if (x.get("can") in ("nho", "khai") or x.get("nho")) and i.partition(":")[0] in ("CH3", "CH14")}
    if not tl:
        return set()
    co = {x["ma"]: x for x in _muc_thuong(shop, lo, thumuc) if "ma" in x}          # phần tử không có mã shop: các số đã gõ thay ở Kho sạch
    ma = {tukiem.ten_gon(t): s["ma"] for s in _shop_lo(shop, kq) for t in (s["ten"], *(s.get("ten_khac") or ()))}
    ma |= {i.partition("::")[2]: x["chon"] for i, x in kq["traloi"].items() if i.startswith("CH8::") and not x.get("td")}
    ra = set()
    for i, x in tl.items():
        nho = {tukiem.ten_gon(t) for t in x.get("nho") or ()}
        can = {i.partition("::")[2].partition(":")[0]} if i.startswith("CH3::") else {ma.get(t) for t in nho}
        khai = {s["shop"] for s in kq["xong"].get(i, {}).get("dulieu", {}).get("shop") or () if tukiem.ten_gon(s["ten_tep"] or "") not in nho and (x["chon"] != "theo_shop" or s["ten_tep"] in x["them"])} if x.get("can") == "khai" else ()          # shop còn đang hỏi không phải chỗ dựa
        if any(not (co.get(s) or {}).get("co") for s in can - {*x.get("cho_ct", ())}) or any((co.get(s) or {}).get("so_ngay", 0) < tukiem.NGAY_SO_CU for s in khai):
            ra.add(i)
    return ra


def cau_do(kq: dict) -> list[dict]:
    """Các câu đã gõ mà chưa áp dụng của lô: câu vừa gõ, rồi chuỗi hỏi – đáp dở của câu hỏi, phần khác."""
    return [d for d in (cau_go(kq), *(kq.get("tudo_cho") or {}).values()) if d]


def _bo_do(kq: dict) -> set[str]:
    """Các câu bản trước nhận "để chờ" khi câu đã gõ ở đó chưa áp dụng: hỏi lại, để số không ghi trái câu đã gõ."""
    return {d["cau"] for d in cau_do(kq) if (t := kq["traloi"].get(d["cau"])) and t["chon"] == "de_cho" and not t.get("giu_trang")}


def _trang_giu(kq: dict, cung: list, do: list[dict], shop: list[dict], ten: str, dinhdang: str, lo: str, thumuc) -> list[str]:
    """Để chờ các câu `cung` khi câu đã gõ ở đó (`do`) chưa áp dụng → các trang phải nằm lại cả; rỗng = chưa nhận: đang chờ người nạp áp dụng, đáp AI, hoặc ngoài trang đó không còn số đã rõ."""
    if any(d["trangthai"] != "loi" for d in do):
        return []
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        x = dung_xem(cn, kq, shop, ten, dinhdang, lo, thumuc).x
    finally:
        cn.close()
    trang = {z[0] for q in x.kq["cau"] if q["id"] in cung for z in x.khoa_cua(q)}
    return sorted(trang) if trang and any(k["trang"] not in trang and d["so"] for k, d in x.nhan) else []


def _y_ai(kq: dict, q: dict) -> dict | None:
    """Câu AI, máy đã tự trả lời, hoặc trả lời được một phần (câu loại tiền chỉ còn hỏi shop chưa biết) → {chon, them, can, can_cu}. Câu còn hỏi người mà AI có
    ý kiến thì `can` None, thêm `ly` vì sao phải hỏi, `chon_san` = màn chọn sẵn ý đó, `trai` = chỗ trái với số trong tệp."""
    if q.get("cung"):             # mỗi trang AI trả lời riêng: chỉ nêu khi các trang cùng 01 ý
        ds = [_y_ai(kq, {"id": i, "dau": d}) for i, d in q["dau_cung"].items()]
        return ds[0] if all(ds) and len({str(y["chon"]) for y in ds}) == 1 else None
    t = kq["traloi"].get(q["id"]) or {}
    if t.get("boi") == "ai":
        return {k: t.get(k) for k in ("chon", "them", "can")} | {"can_cu": t.get("can_cu") or []}
    y = (kq.get("ai_hoi") or {}).get(q["id"])
    return {"them": None} | {k: v for k, v in y.items() if k != "dau"} if y and not t and y["dau"] == q.get("dau") else None


def so_sanh(lo: str, trang: int, p: dict, thumuc: Path | None = None) -> dict:
    """Các dòng đổi số của lô, trang thứ `trang` → {dong, con}; chưa so được (còn câu hỏi, chưa đọc) thì rỗng. Lỗi: 404 khong_co."""
    tt, bam, ten, dinhdang = _lo(lo, p, thumuc)
    cn = ketnoi.mo("Viecnen", thumuc)
    try:
        r = _viec_moi(cn, lo, "trangthai, ketqua_json") if tt != "loaibo" else None
    finally:
        cn.close()
    kq = json.loads(r[1] or "{}") if r else {}
    s = None
    if r and _con_dung(kq, bam) and (t := _tinh_trang(tt, bam, _tom(kq, r[0]), p)[0]) in ("hoi", "xem", "cho_xacnhan", "da_ghi"):
        s = _xem(kq, _shop(thumuc), ten, dinhdang, lo, thumuc, t == "da_ghi" and not _co_nhap(kq, _da_ghi(lo, thumuc)["luc"]), trang)["sosanh"]
    return {k: s[k] for k in ("dong", "con")} if s else {"dong": [], "con": False}


def _xem(kq: dict, shop: list[dict], ten: str, dinhdang: str, lo: str, thumuc, da_ghi: bool = False, trang: int = 1) -> dict:
    """Số sẽ ghi và câu hỏi; tệp hết câu hỏi thì so tiếp với Kho sạch. `cau_da` = câu về số cũ đã trả lời."""
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        trung = dung_xem(cn, kq, shop, ten, dinhdang, lo, thumuc)
        san, hoi_trung, da_trung = trung[:3]

        def them(x, ra: dict) -> dict:
            ss = ghiso.SoSanh(cn, x, lo, ten, (kq.get("cach_tach") or {}).get("nguon_tep"), kq.get("tl_cu"), thumuc, trung, lan_truoc(cn, kq, lo, trung))
            if ss.lay_so_sua_tay():
                ra["theo_shop"], ra["theo_shop_tong"] = x.theo_shop(x.nhan)
            hoi, cho = ss.con_hoi, ss.phan_cho()
            ra["phan"] = _phan_cho(ra["phan"], cho)
            da = [q | {"traloi": {"chon": t["chon"], "them": None}} for q in ss.cau if (t := ss._tra(q))]
            return ra | {"cau": hoi, "cau_da": da, "sosanh": ss.so_sanh(trang), "bao": [*ra["bao"], *ss.bao()], "dau_xem": None if hoi else ss.dau(ra["dau_xem"]), "con_ghi": ss.con_ghi}
        ra = {"cau_da": [], "con_ghi": True} | xemso.xem(kq["goi"], _shop_lo(shop, kq), san.tl, muigio.hom_nay(thumuc), ten, dinhdang, da_ghi, khac=kq.get("bocuc_doi") or 0,
                                                        thu=kq["goi_thu"], them=None if hoi_trung else them, san=san)
        tien = {tuple(x) for i, x in (kq.get("phai_hoi") or {}).items() if i.startswith("CH3:")}
        for q in ra["cau"]:          # tệp ghi loại tiền khác lần trước; tệp đầu tiên của shop thì không có lần trước
            u = q["dulieu"]
            if q["ly"] == "khac_khai" and len(y := {a for a, b in tien if b == u["ghi"]}) == 1 and (san.so_cu.get(u["khai"]["shop"]) or {}).get("co"):
                u |= {"truoc": next(iter(y)), "nay": u["ghi"]}
        if hoi_trung:
            ra |= {"cau": [*xemso._bo_ten_csv(hoi_trung), *ra["cau"]], "dau_xem": None, "phan": _phan_cho(ra["phan"], ("chiso_shop", "quangcao_tieu"))}
        return ra | {"cau_da": [*_cau_ten(kq, shop, san), *xemso._bo_ten_csv(da_trung), *ra["cau_da"]]}
    finally:
        cn.close()


def _phan_cho(phan: list[dict], cho) -> list[dict]:
    return [p | {"tinhtrang": "cho_traloi"} if p["tinhtrang"] == "se_ghi" and p["ghi_vao"] in cho else p for p in phan]


def _cau_ten(kq: dict, shop: list[dict], san) -> list[dict]:
    """Câu tên shop của lô đã ghi mà lần đó không phải hỏi, vì tên đã nhớ từ tệp trước: hiện như câu đã trả lời để người nạp đổi được."""
    ten = {s["ma"]: tukiem.ten_gon(s["ten"]) for s in shop}
    dung = {t: ma for t, ma in _ten_dung(kq).items() if ma in ten and ten[ma] != t}
    if not dung:
        return []
    ds = _shop_lo(shop, kq | {"ten_mo": [*(kq.get("ten_mo") or ()), *dung]})
    x = xemso._Xem(kq["goi"], ds, san.tl, san.hom_nay, san.ten_tep, san.dinhdang)
    return xemso._bo_ten_csv([x.cau(q) | {"traloi": {"chon": dung[t], "them": None}} for q in x.kq["cau"] if q["ma"] == "CH8" and (t := q["id"].partition("::")[2]) in dung])


def dung_xem(cn, kq: dict, shop: list[dict], ten: str, dinhdang: str, lo: str, thumuc) -> ghiso.Trung:
    """`xemso._Xem` của lô theo các câu đã trả lời, đã xét số giống hết mà khác ngày: xem `ghiso.xet_trung`."""
    ds, so_cu, hom_nay = _shop_lo(shop, kq), ghiso.muc_thuong(cn, shop, lo), muigio.hom_nay(thumuc)

    san = {}
    goi = lambda nho: xemso._Xem(kq["goi"], ds, xemso.tra_loi_may(nho, kq["traloi"]), hom_nay, ten, dinhdang, so_cu)

    def dung(bo):
        nho = {**(kq.get("tra_loi") or {}), **san, **({tukiem.BO_TRUNG_SO: {"chon": "bo", "dong": [list(x) for x in sorted(bo, key=str)]}} if bo else {})}
        x = goi(nho)
        if du := ghiso.tong_du(cn, x, lo, hom_nay, thumuc):
            san[tukiem.TONG_DU] = {"chon": "bo", "dong": du}
            x = goi(nho | san)
        return x
    r = cn.execute("SELECT xong_luc FROM lonap WHERE id = ? AND trangthai = 'xong'", (lo,)).fetchone()
    lan = next((x for x in kq.get("ghi") or () if r and x["luc"] == r[0]), {})
    return ghiso.xet_trung(cn, dung, lo, kq.get("tl_cu"), thumuc, ghiso.ve_lan(cn, lo, lan))


def _da_chep(tl: dict) -> dict:
    """Các câu trả lời đã nằm trong số vừa chép từ tệp, bước tự kiểm không hỏi lại: câu của bước chép, và câu gỡ số đã gõ (QĐ1005)."""
    return {i: x for i, x in xemso.dang_dung(tl).items() if "::" not in i or xemso.go_so(x)}


def _tinh_lai(kq: dict, tra: dict, truoc: dict, xong: dict, shop: list[dict], lo: str, thumuc) -> dict:
    """Bước tự kiểm trên phần đã lưu với các câu trả lời `tra`. Có ngày đã bỏ vì trùng số thì tính lại khi đã bỏ các ngày đó: câu về số bất thường hỏi trên
    đúng các dòng người nạp thấy."""
    ds, hom_nay = _shop_lo(shop, kq), muigio.hom_nay(thumuc)
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        so_cu = ghiso.muc_thuong(cn, shop, lo)
        so = xemso.tinh_lai(kq["goi"], ds, hom_nay, kq.get("tra_loi"), tra, truoc, xong, so_cu)
        if (kq.get("ghi") or any(i.startswith("CH15::") for i in kq.get("tl_cu") or ())) or any(docgia.la_tong(n) for k in so["so"]["khoi"] for d in k["dong"] if (n := tukiem._Kiem.ngay(d))):
            tl = dung_xem(cn, kq | {"traloi": so["traloi"]}, shop, "", "", lo, thumuc).x.tl
            if them := {i: tl[i] for i in (tukiem.BO_TRUNG_SO, tukiem.TONG_DU) if i in tl}:
                so = xemso.tinh_lai(kq["goi"], ds, hom_nay, (kq.get("tra_loi") or {}) | them, tra, truoc, xong, so_cu)
        return so
    finally:
        cn.close()


def _shop_lo(shop: list[dict], kq: dict) -> list[dict]:
    """Shop để đọc riêng lô này: tên đã được hỏi ở lô thì theo câu trả lời của lô; tên không phải hỏi thì theo đúng shop của lần ghi trước. Tên phần mềm
    nhớ về sau không làm lô đã ghi đổi shop, mở lại lô còn đổi được."""
    hoi, dung = _ten_hoi(kq), _ten_dung(kq)
    if not hoi and not dung:
        return shop
    ra = []
    for s in shop:
        khac = [t for t in s.get("ten_khac") or () if tukiem.ten_gon(t) not in hoi and tukiem.ten_gon(t) not in dung] + [t for t, ma in dung.items() if ma == s["ma"]]
        ra.append({k: v for k, v in s.items() if k != "ten_khac"} | ({"ten_khac": khac} if khac else {}))
    return ra


def _ten_hoi(kq: dict) -> set[str]:
    """Tên shop trong tệp mà lô này đã hỏi người nạp, hoặc người nạp mở ra để chọn lại."""
    return {i.partition("::")[2] for tl in (kq.get("traloi"), *((x.get("tl") or {}).get("traloi") for x in kq.get("ghi") or ())) for i in tl or () if i.startswith("CH8::")} | set(kq.get("ten_mo") or ())


def _ten_dung(kq: dict) -> dict[str, str]:
    """Tên trong tệp → mã shop mà lần ghi gần nhất đã dùng không phải hỏi."""
    hoi = _ten_hoi(kq)
    return {t: ma for t, ma in ((kq.get("ghi") or [{}])[0].get("ten_shop") or {}).items() if t not in hoi}


def tl_nay(kq: dict) -> dict:
    """Mọi câu trả lời đang có của lô, dạng lưu cùng lần ghi."""
    return {"traloi": kq["traloi"], "tl_cu": kq.get("tl_cu") or {}} | ({"ten_mo": kq["ten_mo"]} if kq.get("ten_mo") else {})


def _chua_ghi(cho: list, traloi: dict | None, tudo: dict | None) -> list:
    """Trong các phần đang chờ, đánh dấu `chua_ghi` cho khoản phần mềm chưa có chỗ ghi (QĐ956); còn lại là chờ xác nhận (QĐ957). Màn 01 tệp và danh sách lần nạp dùng chung."""
    tl, ra = xemso.dang_dung(traloi), []
    for x in cho:
        go = [y for t in (tl.get(x["cau"]) or {}).get("td") or () for y in ((tudo or {}).get(t["id"]) or {}).get("thaotac") or () if y["ma"] == "de_cho"] if x["ma"] == "CH2" and x.get("so_cau", 1) == 1 else []
        ra.append(x | ({"chua_ghi": True} if go and all(y.get("ly") == "chua_co_cho" for y in go) and sum(y["so_dong"] for y in go) >= x["so_dong"] else {}))
    return ra


def _tl_ghi(kq: dict, luc: str | None) -> dict | None:
    """Các câu trả lời của lần ghi đang có ở Kho sạch (lần ghi lúc `luc`)."""
    return next((x.get("tl") for x in kq.get("ghi") or () if x["luc"] == luc), None)


def lan_truoc(cn, kq: dict, lo: str, trung: ghiso.Trung) -> dict | None:
    """Nơi duy nhất quyết định lần ghi tới ghi những ô nào. Trả lần ghi đang có của lô khi người nạp vừa trả lời muộn: chỉ ghi các ô khác lần đó (QĐ956) và
    `o_go`, các ô vừa gõ số hoặc vừa chọn lấy số trong tệp (QĐ915, QĐ1003). None = ghi cả tệp: lần đầu, hoặc chủ động ghi lại (QĐ988).
    Trả lời muộn = câu đã có ở lần ghi đó nay trả lời khác, câu người nạp mới gõ, hoặc câu mới làm đổi số của tệp. Câu máy hỏi thêm chỉ vì sổ đã khác (số
    trùng, số cũ không còn, số lệch cỡ, shop đã ngừng) mà số của tệp không đổi thì vẫn là ghi lại cả tệp."""
    r = cn.execute("SELECT xong_luc FROM lonap WHERE id = ? AND trangthai = 'xong'", (lo,)).fetchone()
    if not r or not (tl := _tl_ghi(kq, r[0])) or (cu := _cau_tep(tl)) == (nay := _cau_tep(tl_nay(kq))):
        return None
    lan = ghiso.ve_lan(cn, lo, next(y for y in kq["ghi"] if y["luc"] == r[0]))
    go = {i for *_, ds in nay.values() for i in ds} - {i for *_, ds in cu.values() for i in ds}
    if not go and not any(i in nay and nay[i] != y for i, y in cu.items()):
        ngoai = {(s, n) for du in (lan.get("du") or {}, trung.du) for s, ds in du.items() for n in ds}          # ngày không ghi vì trùng số: không phải số của tệp đổi
        so = lambda ds: {(s, n, f, *v) for s, n, gt in ds if (s, n) not in ngoai for f, v in gt.items()}
        if so((s, n, gt) for s, ds in (lan.get("so") or {}).items() for n, gt in ds.items()) == so((s, n, o["gt"]) for (s, n), o in ghiso.so_tep(trung.x).items()):
            return None
    return lan | {"o_go": {(z, f) for x in kq["traloi"].values() for y in x.get("td") or () if y["id"] in go for a in y["ap"] for z in tudogop.mo(a["dong"]) for f in tudogop.so_go(a["viec"])}}


def _cau_tep(tl: dict) -> dict:
    """Các câu trả lời về nội dung tệp → {mã câu: (chọn, kèm, các câu người nạp gõ)}. Ở `tl_cu` chỉ có câu 02 bảng của chính tệp này, còn lại hỏi về sổ."""
    ds = {**tl["traloi"], **{i: y for i, y in (tl.get("tl_cu") or {}).items() if i.startswith("CH15::bang:")}}
    return {i: (y.get("chon"), y.get("them"), sorted(z["id"] for z in y.get("td") or () if z["id"] not in (xemso.KHO, tinhthu.AI))) for i, y in ds.items()} \
        | {"ten_mo": (tl.get("ten_mo") or [], None, [])}


def _co_nhap(kq: dict, luc: str | None) -> bool:
    """Lô đã ghi, sau đó có câu được trả lời lại mà chưa ghi."""
    tl = _tl_ghi(kq, luc)
    return bool(tl) and tl != tl_nay(kq)


def _con_dung(kq: dict, bam: str) -> bool:
    return kq.get("bam") == bam and kq.get("che") == bannhin.BAN_CHE and kq.get("ly_do") in ("cho_chu", "da_hieu") and (kq.get("goi") or {}).get("ban") == xemso.BAN_GOI


def _da_ghi(lo: str, thumuc) -> dict:
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        so, luc = cn.execute("SELECT so_dong_nhan, xong_luc FROM lonap WHERE id = ?", (lo,)).fetchone()
        chung = ghiso.tep_chung(cn, lo, thumuc)
        return {"so_dong": so or 0, "luc": luc, "loaibo_duoc": not chung, "tep_chung": chung, "sua_tay": ghiso.sua_tay(cn, lo), "thang": ghiso.thang_bo(cn, lo, thumuc), "ve_lai": ghiso.ve_lai(cn, lo, thumuc)}
    finally:
        cn.close()


def _bi_de(lo: str, thumuc) -> bool:
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        return ghiso.bi_de(cn, lo, thumuc)
    finally:
        cn.close()


def _muc_thuong(shop: list[dict], lo: str, thumuc) -> list[dict]:
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        return ghiso.muc_thuong(cn, shop, lo)
    finally:
        cn.close()


def _bocuc(khuon_id: str | None, thumuc) -> dict:
    """Bố cục mới, hoặc bố cục đã nhớ kèm số lô, số dòng đã ghi bằng bố cục đó."""
    if not khuon_id:
        return {"kieu": "moi", "lo": 0, "dong": 0, "dung_cuoi": None}
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        lo, dong, cuoi = cn.execute("SELECT count(*), coalesce(sum(so_dong_nhan), 0), max(xong_luc) FROM lonap WHERE khuon_id = ? AND trangthai = 'xong'", (khuon_id,)).fetchone()
    finally:
        cn.close()
    return {"kieu": "da_nho", "lo": lo, "dong": dong, "dung_cuoi": cuoi}


def _luu_lai(viec: str, sua: dict, lan: int | None, thumuc, cau_go: tuple = ()) -> bool:
    """Sửa vài trường của kết quả đã lưu, chỉ khi chưa ai sửa từ lần đọc `lan` (None = không xét); đổi câu trả lời thì tăng `lan`. `cau_go` = (mã câu gõ đang làm dở,): chỉ khi vẫn là câu đó."""
    cap = ", ".join(f"'$.{k}', json(?)" for k in sua)
    return congnap._giao_dich("Viecnen", thumuc, lambda c: c.execute(
        f"UPDATE viecnen SET ketqua_json = json_set(ketqua_json, {cap}) WHERE id = ? AND trangthai = 'xong' AND coalesce(json_extract(ketqua_json, '$.lan'), 0) = coalesce(?, json_extract(ketqua_json, '$.lan'), 0)"
        + (" AND json_extract(ketqua_json, '$.tudo_dang.id') IS ?" if cau_go else ""), (*(json.dumps(v, ensure_ascii=False) for v in sua.values()), viec, lan, *cau_go)).rowcount) == 1


# ------------------------------------------------------------------ trả lời câu hỏi, bỏ bố cục đã nhớ
def tra_loi(lo: str, cau: str, chon, them, p: dict, thumuc: Path | None = None, go: tuple | None = None, ca: bool = False) -> dict:
    """Trả lời 01 câu (`chon` = None: đổi lại lần trả lời cuối của câu, `ca` = đổi lại cả câu) → kết quả đã tính lại, đúng khuôn `ket_qua`. Lô đã ghi: câu mới là bản nháp, số trong Kho sạch
    giữ nguyên tới khi ghi lại. `go` = (phần lưu của câu gõ, mã câu gõ) khi câu CH13, CH15 trả lời bằng chữ: lưu cùng 01 lần với câu trả lời. Lỗi: 404 khong_co · 409 da_xong, cau_da_doi ·
    422 chon_la · 403 khong_quyen (câu tên shop, ngày bắt đầu khi không được sửa Bộ mã chung) · 409, 502 khi phải lấy lại tệp ở Google Drive."""
    tt, bam, ten, dinhdang = _lo(lo, p, thumuc)
    if tt == "loaibo":
        raise LoiNap(409, "da_xong")
    r = _doc_viec(lo, thumuc)
    kq = json.loads(r[1] or "{}") if r else {}
    if tt == "dangdoc" or _tinh_trang("cho_xuly", bam, _tom(kq, r[0]) if r else None, p)[0] not in ("hoi", "xem", "cho_xacnhan"):
        raise LoiNap(409, "cau_da_doi")
    shop = _shop(thumuc)
    x = _xem(kq, shop, ten, dinhdang, lo, thumuc)
    q = next((q for q in (*x["cau"], *x["cau_da"]) if q["id"] == cau), None) or kq["xong"].get(cau)
    if not q:
        raise LoiNap(409, "cau_da_doi")
    if q["ma"] in ("CH8", "CH9") and not quyen.duoc_phep(p, "man", "06", "sua"):
        raise LoiNap(403, "khong_quyen")
    nay = any(y["id"] == cau for y in x["cau"])
    cung = [i for i in (q.get("cung") if nay else (kq["traloi"].get(cau) or {}).get("cung")) or (cau,) if nay or i in kq["traloi"]] or [cau]         # câu trùng ở nhiều trang: trả lời, mở lại cùng 01 lần
    tra, mo = {i: x for i, x in kq["traloi"].items() if i not in cung}, {}
    if q["ma"] == "CH8" and (t := cau.partition("::")[2]) in _ten_dung(kq):
        mo = {"ten_mo": [*(kq.get("ten_mo") or ()), t]}
        kq |= mo
    nut = None
    if chon is not None:
        moi = xemso.kiem_chon(q, chon, them)
        if not moi:
            raise LoiNap(422, "chon_la")
        giu = {}
        if chon == "de_cho" and not go and (do := [d for d in cau_do(kq) if d["cau"] in cung]):
            giu = {"giu_trang": _trang_giu(kq, cung, do, shop, ten, dinhdang, lo, thumuc)}
            if not giu["giu_trang"]:
                return ket_qua(lo, p, thumuc)
        if chon in xemso.NUT_GO:
            if not nay:                # đã trả lời: mở lại câu đó rồi trả lời lại, vì câu trả lời cũ đã đổi chính các số đang hỏi
                tra_loi(lo, cau, None, None, p, thumuc, ca=True)
                return tra_loi(lo, cau, chon, them, p, thumuc)
            nut = _nut_so_go(lo, kq, cau, chon, shop, ten, dinhdang, p, thumuc)
            if not nut:
                raise LoiNap(409, "cau_da_doi")
            truoc = xemso.dang_dung(kq["traloi"]).get(cau) or {}          # câu gõ trước mới nói một phần: dấu của câu là lúc hỏi đủ, không phải lúc chỉ còn phần này
            chon, moi, mo = xemso.TU_DO, {"chon": xemso.TU_DO, "them": None, "dau0": truoc["dau0"] if truoc.get("td") else q["dau"], "td": [*((kq["traloi"].get(cau) or {}).get("td") or ()), nut["td"]]} | xemso.cua_go(truoc), {"tudo": (kq.get("tudo") or {}) | {nut["id"]: nut["nho"]}}
        cu, dau = xemso.dang_dung(kq["traloi"]).get(cau) or {}, {"dau": q["dau"]}
        if q["ma"] == "CH3" and cu.get("boi") == "ai" and cu["them"] and any(y["id"] == cau for y in x["cau"]):       # câu chỉ còn hỏi các shop chưa biết: giữ phần đã biết
            moi = {"chon": "theo_shop", "them": cu["them"] | (moi["them"] or {y["ten_tep"]: chon for y in q["dulieu"]["shop"]}), "nho": cu.get("nho") or []}
            dau = {}               # câu của cả bảng có thêm hàng của các shop đã biết: `kiem_chon` vẫn so đúng các tên shop
        elif q["ma"] == "CH3" and cu.get("chon") == "theo_shop" and "de_cho" in cu["them"].values() and not moi["them"]:          # shop để chờ nay mới trả lời: shop đã rõ giữ nguyên
            moi = {"chon": "theo_shop", "them": {t: chon if v == "de_cho" else v for t, v in cu["them"].items()}, "nho": cu.get("nho") or []}
            dau = {}
        if nut:
            dau = {}
        elif cu.get("td") and any(y["id"] == cau for y in x["cau"]):       # câu gõ tự do mới nói một phần: nút chỉ áp phần còn lại
            moi = {"td": cu["td"], "dau0": cu["dau0"]} | xemso.cua_go(cu) | tinhthu.ca_shop(cu["td"], cau, q, moi)
        else:
            for i in cung:
                tra = _doi_y(tra, i, kq)
        if len(cung) > 1:
            rieng = lambda t: {k: t[k] for k in ("td", "dau0")} if "td" in moi and t.get("td") else {}          # câu gõ trước mới nói một phần: mỗi câu giữ phần của mình
            tra |= {i: moi | rieng(kq["traloi"].get(i) or {}) | {"cung": cung, "dau": q["dau_cung"][i] if nay else kq["xong"][i]["dau"]} | giu for i in cung}
        else:
            tra[cau] = moi | dau | giu
    else:                 # người nạp mở lại câu: máy không tự trả lời câu đó nữa
        nho = kq.get("tra_loi") or {}
        cuoi = None if ca else _bo_lan_cuoi({i: kq["traloi"].get(i) or {} for i in cung})
        for i in cung:
            tra = _doi_y(tra, i, kq, cuoi[i][0]) | ({i: cuoi[i][1]} if cuoi[i][1] else {}) if cuoi else _doi_y(tra, i, kq)
        mo["tra_loi"] = nho | xemso.mo_lai(nho, cung, {i: t["giu"] for i in cung if "giu" in (t := kq["traloi"].get(i) or {})})
        kq |= mo
    if q["ma"] == "CH15" and chon == "bo" and q["dulieu"]["ca_tep"]:        # cả tệp là số đã có: bỏ lô, tệp gốc vẫn giữ. Lô đã ghi thì màn mở hộp loại bỏ lô, người nạp xác nhận mới rời báo cáo
        if go and not _luu_lai(r[2], go[0], kq.get("lan", 0), thumuc, (go[1],)):
            raise LoiNap(409, "cau_da_doi")
        if tt == "xong":
            return ket_qua(lo, p, thumuc) | {"mo_loaibo": True}
        from maychu.hethong import napghi
        napghi.loai_bo(lo, p, thumuc=thumuc)
        return ket_qua(lo, p, thumuc)
    if q["ma"] in ("CH13", "CH15"):      # số cũ không còn trong tệp, số giống hết số đã có: không đổi cách đọc tệp
        moi = {"tl_cu": {i: y for i, y in {**(kq.get("tl_cu") or {}), cau: tra.pop(cau, None)}.items() if y}, "lan": kq.get("lan", 0) + 1}
        if q["ma"] == "CH15":
            giu = _da_chep(tra)
            so = _tinh_lai(kq | moi, tra, giu, {i: x for i, x in kq["xong"].items() if i in giu}, shop, lo, thumuc)
            moi |= _phan_luu(so, kq, shop)
        ra = luu_xem(lo, r[2], moi | (go[0] if go else {}), kq.get("lan", 0), p, thumuc, (go[1],) if go else ())
        congnap._f04("traloi", f"lô {lo}: {q['ma']}{'' if chon is not None else ' đổi lại'}", p, thumuc=thumuc)
        return ra
    if chon is not None and not go and not nut:
        kq["vua_bam"] = {i: tra[i] for i in cung if i in tra}          # vừa bấm mà ngay lượt này câu có thêm hàng: cũng là câu phải hỏi lại, không lưu
    if "::" in cau and not nut and not xemso.go_so(kq["traloi"].get(cau)) and tra.get(tudogop.SUA) == kq["traloi"].get(tudogop.SUA):            # câu của bước tự kiểm: đủ dữ liệu ở phần đã lưu
        truoc = _da_chep(tra)
        so = _tinh_lai(kq, tra, truoc, {i: x for i, x in kq["xong"].items() if i in truoc}, shop, lo, thumuc)
        moi = mo
    else:                      # câu đổi cách đọc ô: chép lại từ tệp gốc
        so = tinh_tu_tep(lo, kq, tra, shop, p, thumuc)
        moi = mo | {"goi": so["goi"], "goi_thu": so["goi_thu"]}
        if nut:
            cn = ketnoi.mo("Dulieu_Chinh", thumuc)
            try:
                sau = dung_xem(cn, kq | {"goi": so["goi"], "traloi": so["traloi"]}, shop, ten, dinhdang, lo, thumuc).x
            finally:
                cn.close()
            nut["nho"]["so"] = tinhthu.so_doi(sau, so["traloi"], nut["id"], nut["truoc"])
    if mat := [i for i, y in kq["traloi"].items() if y.get("td") and i != tudogop.SUA and i in tra and i not in so["traloi"]]:          # câu gõ nay phải hỏi lại: ý khác gõ cùng câu, dấu để chờ còn nguyên, như bấm Đổi (QĐ956)
        for i in mat:
            tra = _doi_y({j: y for j, y in tra.items() if j != i}, i, kq)
        so = tinh_tu_tep(lo, kq | _hoi_lai(kq, so["traloi"]), tra, shop, p, thumuc)
        moi = moi | {"goi": so["goi"], "goi_thu": so["goi_thu"]}
    ra = luu_xem(lo, r[2], moi | _phan_luu(so, kq, shop), kq.get("lan", 0), p, thumuc)
    congnap._f04("traloi", f"lô {lo}: {q['ma']}{'' if chon is not None else ' đổi lại'}", p, ketqua="dat", thumuc=thumuc)
    return ra


def _nut_so_go(lo: str, kq: dict, cau: str, chon: str, shop: list, ten: str, dinhdang: str, p: dict, thumuc) -> dict | None:
    """Câu gõ máy lập thay cho nút ở câu hỏi lại số đã gõ: {id, td, nho, truoc}; câu nay không còn thì None."""
    from maychu.hethong import napghi          # napghi dùng doctep
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        x = dung_xem(cn, kq, shop, ten, dinhdang, lo, thumuc).x
    finally:
        cn.close()
    if not (q := next((q for q in x.kq["cau"] if q["id"] == cau), None)):
        return None
    ma, nguoi = maso.tao(), bomachung.nguoi_tu_phien(p)
    td, nho = tinhthu.nut_so_go(x, q, chon, kq["traloi"], ma, functools.cache(lambda: napghi._o_tep(tinh_tu_tep(lo, kq, napghi._bo_so_go(kq["traloi"]), shop, p, thumuc)["goi"])), kq.get("tudo") or {})
    return {"id": ma, "td": td, "truoc": x, "nho": {"cau": cau, "phan": None, "chuoi": [{"hoi": None, "goi_y": [], "goc": nho["goc"]}], "nguoi": [nguoi["loai"], nguoi["id"]], "luc": muigio.gio_luu(), **nho}}


def _doi_y(tra: dict, cau: str, kq: dict, bo: list | None = None) -> dict:
    """Câu `cau` đổi câu trả lời: ý khác gõ cùng câu còn nguyên (`tudogop.doi_y`). `bo` = chỉ đổi các câu gõ này, câu gõ khác của `cau` giữ cả ý gõ kèm."""
    cot = {c["cot"] for c in ((kq["xong"].get(cau) or {}).get("dulieu") or {}).get("cac_cot") or ()}
    cu, giu = kq["traloi"].get(cau), []
    if bo is not None:
        ma, sua = {y["id"] for y in bo}, tra.get(tudogop.SUA) or {}
        if giu := [y for y in sua.get("td") or () if y.get("cau") == cau and y["id"] not in ma]:
            con = [y for y in sua["td"] if y not in giu]
            tra = {i: x for i, x in tra.items() if i != tudogop.SUA} | ({tudogop.SUA: sua | {"td": con}} if con else {})
        cu = {"td": bo}
    ra = tudogop.doi_y(tra, cau, cu, xemso.phan_cua(kq["goi"]), kq["cach_tach"]["khoi"], cot)
    if giu:
        s = ra.get(tudogop.SUA) or {"chon": xemso.TU_DO, "them": None}
        ra |= {tudogop.SUA: s | {"td": sorted([*(s.get("td") or ()), *giu], key=lambda y: y["stt"])}}
    return ra


def _bo_lan_cuoi(tl: dict[str, dict]) -> dict[str, tuple[list, dict | None]] | None:
    """Câu được trả lời làm nhiều lần, mỗi lần một số hàng: "Đổi" chỉ mở các hàng của lần cuối (QĐ956). `tl` = câu trả lời của các câu gộp chung 01 câu → {câu: (câu gõ của lần
    cuối, phần trả lời còn lại)}. Trả lời 01 lần, hoặc các lần cùng nói 01 hàng, thì None: mở cả câu."""
    td = {y["id"]: y for t in tl.values() for y in t.get("td") or ()}
    if not td:
        return None
    cuoi = max(td.values(), key=lambda y: y["stt"])          # nút cho phần còn lại luôn là lần sau cùng; câu gõ có `nut` thì gõ và nút là 01 lần
    bo = {cuoi["id"]} if all(t.get("chon") == xemso.TU_DO for t in tl.values() if t) or cuoi.get("nut") else set()
    cua = lambda co: {z for t in tl.values() for y in t.get("td") or () if (y["id"] in bo) is co for a in y["ap"] for z in tudogop.mo(a["dong"])}
    if not {*td} - bo - {tinhthu.AI, xemso.KHO} or any(y.get("tl") for y in td.values()) or cua(True) & cua(False):
        return None
    ra = {}
    for i, t in tl.items():
        con = [y for y in t.get("td") or () if y["id"] not in bo]
        ra[i] = [y for y in t.get("td") or () if y["id"] in bo], {"chon": xemso.TU_DO, "them": None, "boi": t.get("boi", "nguoi"), "dau0": t["dau0"], "td": con} | xemso.cua_go(t) | ({"cung": t["cung"]} if t.get("cung") else {}) if con else None
    return ra


def _doc_viec(lo: str, thumuc) -> tuple | None:
    cn = ketnoi.mo("Viecnen", thumuc)
    try:
        return _viec_moi(cn, lo, "trangthai, ketqua_json, id")
    finally:
        cn.close()


def bo_nhap(lo: str, p: dict, thumuc: Path | None = None) -> dict:
    """Bỏ các câu trả lời lại chưa ghi của lô đã ghi: về đúng câu trả lời của lần ghi trước → như `ket_qua`; không có gì để bỏ cũng trả như vậy.
    Lỗi: 404 khong_co · 409 da_xong (lô đã loại bỏ), cau_da_doi · 409, 502 khi phải lấy lại tệp ở Google Drive."""
    tt, bam, *_ = _lo(lo, p, thumuc)
    if tt == "loaibo":
        raise LoiNap(409, "da_xong")
    r = _doc_viec(lo, thumuc) if tt == "xong" else None
    kq = json.loads(r[1] or "{}") if r else {}
    luc = _da_ghi(lo, thumuc)["luc"]
    if not r or not _con_dung(kq, bam) or not _co_nhap(kq, luc):
        return ket_qua(lo, p, thumuc)
    tl, shop = _tl_ghi(kq, luc), _shop(thumuc)
    cu = {"tl_cu": tl["tl_cu"], "ten_mo": tl.get("ten_mo") or []}
    so = tinh_tu_tep(lo, kq | cu, tl["traloi"], shop, p, thumuc)
    luu_xem(lo, r[2], _phan_luu(so, kq | {"traloi": tl["traloi"]}, shop) | {"goi": so["goi"], "goi_thu": so["goi_thu"], "traloi": tl["traloi"]} | cu, kq.get("lan", 0), p, thumuc)
    congnap._f04("bo_nhap", f"lô {lo}", p, thumuc=thumuc)
    chuong_trung(thumuc)
    return ket_qua(lo, p, thumuc)


def _phan_luu(so: dict, kq: dict, shop: list[dict]) -> dict:
    """Phần của G02 đổi theo câu trả lời."""
    return {"traloi": so["traloi"], "xong": so["xong"], "con": so["con"], "ly_do": "cho_chu" if so["con"] or kq.get("thieu") else "da_hieu", "lan": kq.get("lan", 0) + 1, "shop": _bam_shop(shop)} | _hoi_lai(kq, so["traloi"])


def _hoi_lai(kq: dict, nay: dict) -> dict:
    """Câu người nạp đã trả lời mà nay phải hỏi lại (thêm hàng, đổi số): máy không tự trả lời thay, như câu người nạp bấm Đổi (QĐ935)."""
    mat = sorted(i for i, x in ((kq.get("traloi") or {}) | (kq.get("vua_bam") or {})).items() if x.get("boi") != "ai" and i not in nay and i != tudogop.SUA)
    return {"tra_loi": (kq.get("tra_loi") or {}) | xemso.mo_lai(kq.get("tra_loi"), mat)} if mat else {}


def tinh_tu_tep(lo: str, kq: dict, traloi: dict, shop: list[dict], p: dict, thumuc) -> dict:
    """Tải lại tệp gốc, chép số theo cách tách đã có và các câu đã trả lời → như `xemso.tinh`, thêm `bang`, `bi_danh`, `da_xem` cho lúc ghi."""
    with TepGoc(lo, kq, shop, p, thumuc) as t:
        return t.tinh(traloi) | {"bang": t.bang, "bi_danh": t.nhin and t.nhin[0]["bi_danh"], "da_xem": t.nhin and t.nhin[2]}


class TepGoc:
    """Tệp gốc của lô, tải về 01 lần để chép số nhiều lần; xong thì xóa bản tạm. `kq` = kết quả đọc đã lưu, đổi được giữa 02 lần chép."""

    def __init__(self, lo: str, kq: dict, shop: list[dict], p: dict, thumuc):
        self.lo, self.kq, self.shop, self.p, self.thumuc, self.bang, self.nhin = lo, kq, shop, p, thumuc, None, None

    def __enter__(self) -> "TepGoc":
        self.fg = congnap._tep_cua_lo(self.lo, self.p, self.thumuc)
        self.tep, _ = congnap._tai(self.fg, self.lo, self.p, self.thumuc)
        try:
            self.nhin = _nhin(self.tep, self.fg) if not self.kq.get("khuon_id") else None        # bí danh, số hàng AI đã xem: tính lại từ đúng tệp này
        except BaseException:
            self.tep.unlink(missing_ok=True)
            raise
        return self

    def __exit__(self, *_) -> None:
        self.tep.unlink(missing_ok=True)

    def cho_ai(self, trang=None, cho: int = 0) -> dict:
        """Bản nhìn của tệp gửi AI; tệp dùng bố cục đã nhớ cũng có. `trang` = chỉ các trang này, rút gọn đều để cả nhóm vừa `cho` ký tự."""
        return _nhin(self.tep, self.fg, trang, cho)[0] if trang else (self.nhin or _nhin(self.tep, self.fg))[0]

    def tinh(self, traloi: dict) -> dict:
        kq, lo, shop, thumuc = self.kq, self.lo, self.shop, self.thumuc
        with congnap._KHOA_XEM:
            if self.bang is None:
                self.bang = docchu.doc_bang(self.tep, "." + self.fg["dinhdang"], day_du=True, moi_hang=True)
            if self.bang["loi"]:
                raise LoiNap(409, "cau_da_doi")
            so = xemso.tinh(self.bang, kq["cach_tach"], self.nhin and self.nhin[0]["bi_danh"], _shop_lo(shop, kq), muigio.hom_nay(thumuc), kq.get("tra_loi"), traloi,
                            self.nhin and self.nhin[2], kq.get("phai_hoi"), _muc_thuong(shop, lo, thumuc), xong_cu=kq.get("xong"))
        if (kq.get("ghi") or any(i.startswith("CH15::") for i in kq.get("tl_cu") or ())):
            giu = _da_chep(so["traloi"])
            so |= _tinh_lai(kq | {k: so[k] for k in ("goi", "goi_thu")}, traloi, giu, {i: x for i, x in so["xong"].items() if i in giu}, shop, lo, thumuc)
        return so


def bo_bocuc(lo: str, p: dict, thumuc: Path | None = None) -> dict:
    """Bố cục đã nhớ không đúng với tệp này: tắt bố cục đó, AI đọc lại từ đầu → {trangthai: "dangdoc"}. 403 khong_quyen · 409 bocuc_moi, da_xong."""
    if not quyen.la_chu(p):
        raise LoiNap(403, "khong_quyen")
    tt, *_ = _lo(lo, p, thumuc)
    if tt in ("xong", "loaibo"):
        raise LoiNap(409, "da_xong")
    cn = ketnoi.mo("Viecnen", thumuc)
    try:
        r = _viec_moi(cn, lo, "json_extract(ketqua_json, '$.khuon_id')")
    finally:
        cn.close()
    if tt == "dangdoc" or not r or not r[0]:
        raise LoiNap(409, "bocuc_moi")
    ra = bat_dau(lo, p, thumuc, bo_nho=True)
    bocuc.bo(r[0], thumuc)
    congnap._f04("bo_bocuc", f"lô {lo}", p, ketqua="dat", thumuc=thumuc)
    return ra


def cho_nen(giay: float | None = None) -> None:
    """Bài kiểm / tắt máy: chờ các việc đọc xong."""
    with _KHOA:
        ds = list(_LUONG)
    for t in ds:
        t.join(giay)


def don_khoi_dong(thumuc: Path | None = None) -> int:
    """Việc đọc bị cắt do máy chủ tắt → `hong`; lô của nó do `congnap.don_khoi_dong` trả về `moi`. Chạy lại không đổi gì."""
    return congnap._giao_dich("Viecnen", thumuc, lambda c: c.execute(
        "UPDATE viecnen SET trangthai = 'hong', xong_luc = ?, loi = 'khoi_dong_lai' WHERE loai = ? AND trangthai = 'dangchay'",
        (luot.bay_gio(), LOAI)).rowcount)


# ------------------------------------------------------------------ dòng việc G02, trạng thái lô B01
def _mo_viec(viec: str, lo: str, bam: str, thumuc, giu: dict | None = None) -> None:
    """`giu` = các câu, các lần ghi của lần đọc trước, còn nguyên khi lần đọc này không tới cuối."""
    bd = muigio.bay()
    luc, den = (x.isoformat(timespec="seconds") for x in (bd, bd + timedelta(seconds=GIAY_AI * (LUOT_TOIDA + traloi.LUOT_TOIDA))))
    congnap._giao_dich("Viecnen", thumuc, lambda c: c.execute(
        "INSERT INTO viecnen (id, loai, goi_ai, trangthai, khoa_chongtrung, giu_boi, giu_den, ketqua_json, tao_luc, batdau_luc)"
        " VALUES (?, ?, 1, 'dangchay', ?, ?, ?, ?, ?, ?)",
        (viec, LOAI, f"{LOAI}:{lo}", luot.BOOT_ID, den, json.dumps({"lonap": lo, "bam": bam} | (giu or {}), ensure_ascii=False), luc, luc)))


def _dong_viec(viec: str, trangthai: str, kq: dict | None, thumuc, tu: str = "dangchay") -> bool:
    chu = json.dumps(kq, ensure_ascii=False) if kq else None
    return congnap._giao_dich("Viecnen", thumuc, lambda c: c.execute(
        "UPDATE viecnen SET trangthai = ?, xong_luc = ?, ketqua_json = coalesce(?, ketqua_json) WHERE id = ? AND trangthai = ?",
        (trangthai, luot.bay_gio(), chu, viec, tu)).rowcount) == 1


def _buoc(viec: str, buoc: str, thumuc) -> None:
    """Bước đang chạy, để màn hiện: `ai_doc` · `kiem_so`."""
    congnap._giao_dich("Viecnen", thumuc, lambda c: c.execute(
        "UPDATE viecnen SET ketqua_json = json_set(ketqua_json, '$.buoc', ?) WHERE id = ? AND trangthai = 'dangchay'", (buoc, viec)))


def _lat_lo(lo: str, sang: str, thumuc) -> bool:
    """Chỉ lật lô đang đọc: lô đã loại bỏ trong lúc AI chạy thì giữ nguyên."""
    return congnap._giao_dich("Dulieu_Chinh", thumuc, lambda c: c.execute(
        "UPDATE lonap SET trangthai = ? WHERE id = ? AND trangthai = 'dangdoc'", (sang, lo)).rowcount) == 1


# ------------------------------------------------------------------ việc đọc
def _chay(viec: str, lo: str, fg: dict, p: dict, thumuc, bo_nho: bool = False, truoc: dict | None = None, nguoi: dict | None = None) -> None:
    """`truoc` = câu trả lời, các lần ghi của lô đã ghi được đọc lại; lô đó giữ trạng thái đã ghi. `nguoi` = `_cau_nguoi` của lô chưa ghi."""
    kq = {**(truoc or _giu_cau(nguoi)), "lonap": lo, "bam": fg["bam"], "che": bannhin.BAN_CHE, "ly_do": "ai_loi", "loi_ma": "loi", "luot": 0}
    try:
        try:
            kq["ly_do"], kq["loi_ma"] = _doc(viec, lo, fg, p, thumuc, kq, bo_nho, nguoi), None
            kq["con"] = [q["ma"] for q in _xem(kq, _shop(thumuc), fg["ten"] or "", "", lo, thumuc)["cau"]]      # thêm câu so với số đang ghi
            kq["ly_do"] = "cho_chu" if kq["con"] or kq["thieu"] else "da_hieu"
        except _Giu as e:
            kq.update(ly_do=e.ly_do, loi_ma=e.loi_ma)
        except Exception as e:  # noqa: BLE001 - chỉ ghi loại lỗi, không ghi chữ trong tệp
            log.error("việc đọc tệp lỗi: %s", type(e).__name__)
        # G02 trước, B01 sau. Dòng việc đã bị đóng (máy chủ khởi động lại) hoặc lô đã loại bỏ: kết quả về muộn, không dùng.
        if not _dong_viec(viec, "xong", kq, thumuc):
            return
        if truoc is None and not _lat_lo(lo, "cho_xuly", thumuc):
            _dong_viec(viec, "huy", {"lonap": lo, "bam": fg["bam"]}, thumuc, tu="xong")
            return
        _chuong(lo, "CH15" in (kq.get("con") or ()), thumuc)
        congnap._f04("doc", f"lô {lo}: {kq['ly_do']}{' · ' + kq['loi_ma'] if kq['loi_ma'] else ''} ({kq['luot']} lượt AI)", p,
                     ketqua="loi" if kq["ly_do"] in ("ai_loi", "het_hanmuc", "tep_loi") else "dat", thumuc=thumuc)
    except Exception as e:  # noqa: BLE001 - lỗi ghi dữ liệu: trả lô về để đọc lại được
        log.error("việc đọc tệp chưa ghi được kết quả: %s", type(e).__name__)
        try:
            _dong_viec(viec, "hong", None, thumuc)
            _lat_lo(lo, "moi", thumuc)
        except Exception as e2:  # noqa: BLE001 - lần khởi động sau dọn
            log.error("việc đọc tệp chưa trả được lô: %s", type(e2).__name__)
    finally:
        with _KHOA:
            _LUONG.discard(threading.current_thread())


def _doc(viec: str, lo: str, fg: dict, p: dict, thumuc, kq: dict, bo_nho: bool, nguoi: dict | None = None) -> str:
    """Đọc 01 tệp, ghi dần vào `kq`; trả lý do dừng: `da_hieu` hoặc `cho_chu`. Bản gốc nằm ở tệp tạm tới khi xong: mỗi câu trả lời của AI
    đều được máy chép thử từ tệp gốc."""
    try:
        tep, _ = congnap._tai(fg, lo, p, thumuc)
    except LoiNap as e:
        raise _Giu("tep_loi", e.ma) from None
    try:
        return _doc_tep(viec, tep, fg, thumuc, kq, bo_nho, nguoi)
    finally:
        tep.unlink(missing_ok=True)


def _doc_tep(viec: str, tep: Path, fg: dict, thumuc, kq: dict, bo_nho: bool, nguoi: dict | None = None) -> str:
    shop = _shop(thumuc)
    nguoi = nguoi or {"traloi": {i: x for i, x in (kq.get("traloi") or {}).items() if x.get("boi") != "ai"},
                      **_da_mo(kq)}
    kq["shop"] = _bam_shop(shop)
    if not bo_nho and (so := _theo_bocuc(tep, fg, shop, thumuc, kq)):
        return _xong(_ai_tra_loi(viec, tep, fg, None, None, None, shop, nguoi, thumuc, kq, so), [], kq)
    nhin, khung, da_xem, tong = _nhin(tep, fg)
    ten_de = {that: ten for ten, that in nhin["bi_danh"].items() if not bannhin.MAU_BI_DANH.fullmatch(ten)}
    kq["chua_doc"] = [x | {"sheet": ten_de.get(x["sheet"], x["sheet"])} for x in nhin["chua_doc"]]
    if any(x["lydo"] in _KHONG_DOC for x in nhin["chua_doc"]):
        raise _Giu("tep_loi", "qua_dai")
    if not nhin["de"]:
        raise _Giu("tep_loi", "tep_rong")
    if len(nhin["de"]) > LUOT_TOIDA:
        raise _Giu("tep_loi", "nhieu_phan")

    so_cu = _muc_thuong(shop, kq["lonap"], thumuc)

    def thu(ct: dict, trang=None) -> dict:
        return _chep(tep, fg, ct, nhin["bi_danh"], shop, da_xem, trang, thumuc, so_cu)
    phan, thieu = [], []
    _buoc(viec, "ai_doc", thumuc)
    for i, de in enumerate(nhin["de"]):
        cho_sau = len(nhin["de"]) - i - 1      # dành đủ lượt cho các phần sau
        ct, con, so = _hoi_ai(viec, de, fg, khung, cachtach.trong_de(nhin["bi_danh"], de["chu"]), thumuc, kq, cho_sau, thu, ten_de)
        phan.append(ct)
        thieu += con
    ct = _gop(phan)
    _buoc(viec, "kiem_so", thumuc)
    if not bo_nho and bocuc.co(thumuc):    # phần có tiêu đề đã xác nhận ở tệp trước: không hỏi lại câu đã trả lời
        so = _chep(tep, fg, ct, nhin["bi_danh"], shop, da_xem, None, thumuc, so_cu, nho=True)
        kq["tra_loi"], kq["phai_hoi"] = so["tra_loi"], so["phai_hoi"]
    elif len(phan) > 1:     # so chéo giữa các phần: trùng dòng, cả lô theo shop
        so = thu(ct)
    so = _ai_tra_loi(viec, tep, fg, ct, nhin, da_xem, shop, nguoi, thumuc, kq, so, not thieu)
    for ct, de in zip(phan, nhin["de"]):
        bi_danh = cachtach.trong_de(nhin["bi_danh"], de["chu"])
        for y, khoa in ((ct, ("tep_la", "co_thong_tin", "ky", "hoi")), *((k, ("ten", "ly_do")) for k in (*ct.get("khoi", ()), *ct.get("vung_bo", ())))):
            y.update({k: cachtach.hien(y[k], bi_danh, nhin["kin"]) for k in khoa if k in y})
    kq["cach_tach"] = _gop(phan)
    kq["thieu"] = thieu
    kq["chua_doc"] = [x for x in kq["chua_doc"] if x["lydo"] != "nhieu_hang"] + [
        {"sheet": ten_de.get(x["trang"], x["trang"]), "lydo": "cham_tran",
         "hang": tong[x["trang"]] - x["da_doc"] if tong.get(x["trang"]) else None} for x in so["so"]["chua_doc"]]
    return _xong(so, thieu, kq)


def _ai_tra_loi(viec: str, tep: Path, fg: dict, ct: dict | None, nhin: dict | None, da_xem: dict | None, shop: list, nguoi: dict, thumuc, kq: dict, so: dict, goi_ai: bool = True) -> dict:
    """Trước khi hỏi người nạp: AI trả lời các câu có căn cứ trong tệp, 01 lượt cho mọi câu; máy kiểm rồi mới nhận (QĐ935) → `so` đã áp các câu nhận
    được. `ct` None = tệp dùng bố cục đã nhớ. Ý của AI ở câu còn phải hỏi lưu ở `ai_hoi`. AI lỗi thì hỏi người, không giữ tệp lại.
    `goi_ai` False = tệp còn thiếu trường bắt buộc: chỉ áp lại câu của người nạp."""
    ds, so_cu, hom_nay, nho = _shop_lo(shop, kq), _muc_thuong(shop, kq["lonap"], thumuc), muigio.hom_nay(thumuc), dict(kq.get("tra_loi") or {})
    if nguoi["mo"]:
        nho |= xemso.mo_lai(None, nguoi["mo"], nguoi.get("mo_giu"))
        kq["tra_loi"] = nho
    bo_cuc, ct, giu, ra = ct is None, kq["cach_tach"] if ct is None else ct, {}, {}
    cuoi = [so]

    def bang() -> dict:
        if not giu:
            with congnap._KHOA_XEM:
                giu["bang"] = docchu.doc_bang(tep, "." + fg["dinhdang"], day_du=True, moi_hang=True)
        return giu["bang"]

    def tinh(tl: dict) -> dict:
        """Tệp to tính lại lâu: giữ kết quả đầu và kết quả vừa tính, hỏi lại đúng các câu đó thì dùng luôn."""
        khoa = json.dumps({i: [x["chon"], x.get("them"), x.get("td")] for i, x in tl.items()}, sort_keys=True)
        if khoa not in ra:
            for cu in [*ra][1:]:
                del ra[cu]
            ra[khoa] = _tinh(tl)
        r = ra[khoa][0]
        ra[khoa] = r | {"traloi": {i: x | {k: v for k, v in tl.get(i, {}).items() if k not in ("dau", "td", "cua", "cua_cot", "con_lai")} for i, x in r["traloi"].items()}}, ra[khoa][1]
        cuoi[0] = ra[khoa][0]
        return ra[khoa][1]

    def _tinh(tl: dict) -> tuple[dict, dict]:
        if not tl and not nguoi["mo"] and ds == shop:
            r = so
        else:
            b = bang()
            with congnap._KHOA_XEM:
                r = xemso.tinh(b, ct, None if bo_cuc else nhin["bi_danh"], ds, hom_nay, nho, tl, da_xem, kq.get("phai_hoi"), so_cu)
        return r, xemso.xem(r["goi"], ds, xemso.tra_loi_may(nho, r["traloi"]), hom_nay, fg["ten"] or "", fg["dinhdang"], thu=r["goi_thu"], so_cu=so_cu, gop=False) | {"tho": r["so"]["cau"]}

    def hoi_ai(de: str) -> str | None:
        giu.clear()            # bảng không giữ trong bộ nhớ lúc chờ AI
        _buoc(viec, "ai_doc", thumuc)
        kq["luot"] += 1
        r = congai.goi(de, loai_viec=LOAI_VIEC, bo_kynang=True, giay=GIAY_AI, chi_chu=True, tra_toida=TRA_TOIDA, viecnen_id=viec, thumuc=thumuc)
        _buoc(viec, "kiem_so", thumuc)
        return r["chu"] if isinstance(r.get("chu"), str) and not r.get("loi") else None
    try:
        if nguoi["traloi"] or nguoi["mo"]:
            tinh(nguoi["traloi"])
            so = cuoi[0]
        if not goi_ai or not any(traloi.duoc_giao(q) and q["id"] not in nguoi["mo"] for q in so["so"]["cau"]):
            return so
        kl = traloi.tra_loi_truoc(bang, nhin or _nhin(tep, fg)[0], fg["ten"] or "", tinh, hoi_ai, nguoi["traloi"], nguoi["mo"])
        x = tinh({**kl["nhan"], **nguoi["traloi"]})
    except Exception as e:  # noqa: BLE001 - bước này hỏng thì hỏi người như khi không có AI
        log.warning("bước AI trả lời câu hỏi lỗi: %s", type(e).__name__)
        return so
    dau = {q["id"]: q["dau"] for q in x["cau"]}
    kq["ai_hoi"] = {i: y["ai"] | {k: y[k] for k in ("ly", "chon_san", "trai")} | {"dau": dau[i]} for i, y in kl["hoi"].items() if y["ai"] and i in dau}
    return cuoi[0]


def _theo_bocuc(tep: Path, fg: dict, shop: list, thumuc, kq: dict) -> dict | None:
    """Tệp có bố cục đã xác nhận: áp luôn cách tách cũ, 0 lượt AI. None = chưa có, hoặc tệp khác bố cục."""
    if not bocuc.co(thumuc):
        return None
    with congnap._KHOA_XEM:
        bang = docchu.doc_bang(tep, "." + fg["dinhdang"], day_du=True, moi_hang=True)
        if bang["loi"] or not (x := bocuc.tim(bang, [s["ten"] for s in shop], thumuc)):
            return None
        so = xemso.tinh(bang, x["ct"], None, _shop_lo(shop, kq), muigio.hom_nay(thumuc), x["tra_loi"], kq.get("traloi"), phai=x["phai_hoi"], so_cu=_muc_thuong(shop, kq["lonap"], thumuc))
    kq.update(khuon_id=x["khuon_id"], bocuc_doi=x["khac"], tra_loi=x["tra_loi"], phai_hoi=x["phai_hoi"], cach_tach=x["ct"], thieu=[],
              chua_doc=[{"sheet": y["trang"], "lydo": "cham_tran", "hang": y["hang"]} for y in so["so"]["chua_doc"]])
    return so


def _xong(so: dict, thieu: list, kq: dict) -> str:
    """Lưu phần máy đã chép (`goi`) để xem lại, trả lời câu hỏi mà không phải tải tệp; `con` = mã các câu còn chờ, cho danh sách lô."""
    go = lambda tl: {y["id"] for x in tl.values() for y in x.get("td") or ()}
    for i in go(kq.get("traloi") or {}) - go(so["traloi"]):
        if i in (kq.get("tudo") or {}):
            kq["tudo"][i]["mat"] = True           # sửa cách hiểu của phần nay AI tách khác: không áp được nữa, báo người nạp gõ lại
    kq.update(_hoi_lai(kq, so["traloi"]))
    kq.update({k: so[k] for k in ("goi", "goi_thu", "traloi", "xong", "con")},
              cau=[_vua(q) for q in so["so"]["cau"]], bao=[_vua(q) for q in so["so"]["bao"]])
    return "cho_chu" if thieu or kq["con"] else "da_hieu"       # AI có câu muốn hỏi mà máy không thấy gì phải hỏi thì không chặn


def _vua(q: dict) -> dict:
    """01 câu hỏi hoặc điều báo để lưu: danh sách dài chỉ giữ phần đầu, số đếm giữ đủ. Giá trị số giữ nguyên chữ số."""
    return json.loads(json.dumps({k: v[:MUC_TOIDA] if isinstance(v, (list, tuple)) else v for k, v in q.items() if k not in ("theo_trang", "ds")}
                                 | {"so_hang": len(q.get("hang") or ())}, ensure_ascii=False, default=str))


def _bam_shop(shop: list[dict]) -> str:
    return hashlib.sha256(json.dumps(shop, ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _shop(thumuc) -> list[dict]:
    """Shop đang khai, bản mới nhất. Loại tiền, công ty lấy theo A03; ngày bắt đầu = ngày hiệu lực đầu tiên có ghi."""
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        ds = cn.execute("SELECT s.ma, s.ten, s.tien_ma, s.congty_id, s.trangthai, s.hieuluc_tu, (SELECT min(x.hieuluc_tu) FROM shop x WHERE x.ma = s.ma),"
                        " (SELECT k.loai FROM kenh k WHERE k.id = s.kenh_id) FROM shop s WHERE s.hieuluc_den IS NULL AND s.ten IS NOT NULL AND trim(s.ten) <> '' ORDER BY s.ma").fetchall()
        khac = {}
        for ma, ten in cn.execute("SELECT doituong_id, ma_ngoai FROM ghep_mangoai WHERE doituong_loai = 'shop' AND hieuluc_den IS NULL AND ma_ngoai IS NOT NULL ORDER BY rowid"):
            khac.setdefault(ma, []).append(ten)
        ds_tien = dsmorong.doc(cn, "ds_tien")
    finally:
        cn.close()
    return [{"ma": ma, "ten": ten, "tien": tien, "congty": ct, "tu": muigio.ngay_cua(dau or "", thumuc) or None, "ngung": muigio.ngay_cua(tu or "", thumuc) or None if tt == "ngung" else None,
             "san": san, "ds_tien": ds_tien} | ({"ten_khac": khac[ma]} if ma in khac else {}) for ma, ten, tien, ct, tt, tu, dau, san in ds]


def _nhin(tep: Path, fg: dict, trang=None, cho: int = 0) -> tuple[dict, dict, dict, dict]:
    """Đọc bảng cho AI xem → (bản nhìn, khung trang tính để kiểm câu trả lời, {trang chỉ xem phần đầu: hàng cuối đã xem},
    {trang: tổng số hàng có chữ, None = không rõ}). Bảng không giữ trong bộ nhớ lúc chờ AI."""
    with congnap._KHOA_XEM:
        bang = docchu.doc_bang(tep, "." + fg["dinhdang"], day_du=True)
        if bang["loi"]:
            raise _Giu("tep_loi", bang["loi"])
        if trang:
            ds = [t for t in bang["sheet"] if (t["ten"] or bannhin.TEN_CSV) in trang or t["ten"] in trang]
            return bannhin.ban_nhin(bang | {"sheet": ds}, cho // max(1, len(ds)) - 2), {}, {}, {}
        tong = {t["ten"] or bannhin.TEN_CSV: None if t["loi"] or t["hang_chua_doc"] is None else len(t["hang"]) + t["hang_chua_doc"] for t in bang["sheet"]}
        return bannhin.ban_nhin(bang), cachtach.khung(bang), {t["ten"]: t["hang"][-1][0] for t in bang["sheet"] if t["cat"] and t["hang"]}, tong


def _chep(tep: Path, fg: dict, ct: dict, bi_danh: dict, shop: list, da_xem: dict, trang, thumuc, so_cu: list, nho: bool = False) -> dict:
    """Chép số theo cách tách rồi tự kiểm. Đọc lại tệp gốc, đủ mọi hàng, không dùng bản đã cắt cho AI xem. `nho` = áp câu trả lời đã nhớ ở tệp trước."""
    with congnap._KHOA_XEM:
        bang = docchu.doc_bang(tep, "." + fg["dinhdang"], day_du=True, moi_hang=True)
        if bang["loi"]:
            raise _Giu("tep_loi", bang["loi"])
        if trang is not None:
            bang = bang | {"sheet": [t for t in bang["sheet"] if (t["ten"] or bannhin.TEN_CSV) in trang]}
        ten = [s["ten"] for s in shop]
        tl, phai = bocuc.nho_lai(bang, ct, bi_danh, ten, da_xem, thumuc) if nho else ({}, {})
        return xemso.tinh(bang, ct, bi_danh, shop, muigio.hom_nay(thumuc), tl, da_xem=da_xem, phai=phai, so_cu=so_cu) | {"tra_loi": tl, "phai_hoi": phai}


def _hoi_ai(viec, de, fg, khung, bi_danh, thumuc, kq, cho_sau, thu, ten_de) -> tuple[dict, list[str], dict]:
    """01 phần của tệp: hỏi AI, máy kiểm rồi chép thử. Câu trả lời hỏng, thiếu trường bắt buộc, hoặc chép ra còn sót hay không khớp thì cho sửa khi
    còn lượt; giữ câu trả lời tốt nhất → (cách tách, trường còn thiếu, kết quả chép). Bảng "để so" có đủ kỳ và shop: nhắc AI khai lại đúng 01 lần."""
    trang = {"sheet": [t for t in khung["sheet"] if (t["ten"] or bannhin.TEN_CSV) in de["sheet"]]}
    ly_do, tam, diem, cat, da_gon, da_nhac = None, None, None, False, False, False
    while kq["luot"] + cho_sau < LUOT_TOIDA:
        kq["luot"] += 1
        r = congai.goi(cachtach.de(de["chu"], fg["ten"] or "", len(khung["sheet"]), ly_do), loai_viec=LOAI_VIEC, bo_kynang=True, giay=GIAY_AI,
                       chi_chu=True, tra_toida=TRA_TOIDA, viecnen_id=viec, thumuc=thumuc)
        cat = bool(r.get("bi_cat") or r.get("loi") and any(x.get("bi_cat") for x in r.get("bo_qua") or ()))
        if (r.get("loi") or not isinstance(r.get("chu"), str)) and not cat:
            if tam:            # câu trả lời trước dùng được: hỏi người nạp phần còn thiếu
                return tam
            _loi_ai(r, thumuc, kq)
        try:
            ct, ly_do, thieu = cachtach.kiem(cachtach.doc_json(r.get("chu") or ""), trang, bi_danh)
        except cachtach.TraLoiHong as e:
            ct, ly_do, thieu = None, [str(e)], []
            if cat:            # hỏi lại y nguyên thì lại bị cắt: xin viết gọn, chỉ 01 lần
                if tam or da_gon:
                    break
                ly_do, da_gon = [_GON], True
        if ct is None:
            continue
        so = thu(ct, de["sheet"])
        nen = cachtach.nen_sua(ct)
        mat = da_nhac and tam and not cachtach.cot_so(tam[0]) <= cachtach.cot_so(ct)
        ly_do = thieu + (nen if not da_nhac else []) + [f"trang {ten_de.get(t, t) or bannhin.TEN_CSV}: {x}" for t, x in tukiem.ly_do_sua(so["so"])]
        da_nhac = da_nhac or bool(nen)
        moi = len(thieu), tukiem.cham_loi(so["so"]), len(nen)
        kem = diem is not None and (mat or moi >= diem)      # khai lại bảng "để so" mà mất cột, trang của bảng số đang có: không nhận
        if not kem:
            tam, diem = (ct, thieu, so), moi
        if not ly_do or kem and not diem[0]:      # hết chỗ sửa, hoặc sửa rồi mà không hơn câu trả lời đang giữ
            break
    if tam:
        return tam
    raise _Giu("ai_loi", "traloi_dai" if cat else "traloi_hong")


def _loi_ai(r: dict, thumuc, kq: dict) -> None:
    """Lời gọi AI không có câu trả lời → khóa lý do; hết hạn mức thì thêm giờ dùng lại sớm nhất khi hãng có báo."""
    ly = [str(x.get("lydo") or "") for x in r.get("bo_qua") or ()] + [str(r.get("loi") or "")]
    if any("quá giờ" in x for x in ly):
        raise _Giu("ai_loi", "qua_gio")
    if any("hết hạn mức" in x for x in ly):
        try:
            kq["dung_lai_luc"] = min((x for d in congai._nguon(thumuc, LOAI_VIEC) if (x := congai.tk_nghi_den(d))), default=None)
        except Exception as e:  # noqa: BLE001 - chưa có giờ thì chỉ báo hết hạn mức
            log.warning("chưa đọc được giờ dùng lại: %s", type(e).__name__)
        raise _Giu("het_hanmuc")
    raise _Giu("ai_loi", "loi")


def _gop(phan: list[dict]) -> dict:
    """Tệp dài chia nhiều phần, mỗi phần trọn các trang tính: ghép các danh sách, câu tả lấy ở phần đầu có ghi."""
    ra: dict = {}
    for ct in phan:
        for k, v in ct.items():
            if isinstance(v, list):
                ra.setdefault(k, []).extend(v)
            else:
                ra.setdefault(k, v)
    return ra
