"""Kỹ năng (G13 `kynang`) và điều phối màn 27 "Kỹ năng, quy tắc" (0.11.0 P7: PD27, PD28, PD30; A10–A15; QĐ623, QĐ629,
QĐ630, QĐ637, QĐ640, QĐ641, QĐ697; CDA phiếu 18 mục 9.3–9.6).

- Kỹ năng theo phiên bản ở G13 (`Viecnen.sql` 196–211, 0 cột mới): tải lên = đóng dòng đang dùng (`hieuluc_den`), thêm
  dòng `phienban + 1` qua `phienban.them`; không bao giờ sửa `noidung` của dòng cũ. Tải giống bản đang dùng → không tạo
  bản (QĐ641 (17)). Trả về bản N = dòng mới chép nội dung bản N. Ngừng / Bật lại = `trangthai` của dòng đang dùng
  (`phienban.sua` – cột trạng thái sửa tại chỗ, AGENTS dulieu). `mota` + `khinao` → `mota_khinao` (JSON), thân → `noidung`.
- 03 loại quy tắc (lõi, phụ lục, bản nền quy tắc học) ghi tệp `bonao/` + commit `quytac:` ở `quytac.py`.
- Mỗi lần tải lên / Ngừng / Bật lại / Trả về: 01 dòng F04 qua `maychu.hethong.nhatky.ghi` (`congcu` = 'kynang' hoặc
  'quytac', `thamso_tomtat` = '<ma>@<bản>'). Số lần dùng đọc F04 `lenhcon = 'dung'` (PD33 – CDA SOAT-PD-0110c-CDA).
- Cả việc tải lên giữ `bonao.KHOA_GIT` (kiểm `ma` trùng trên 04 loại + ghi trong 01 khóa).
"""
import hashlib
import json
import logging
import math
import os
import re
import time
import unicodedata
from datetime import datetime
from pathlib import Path

from maychu.dulieu import aibam, bonao, ketnoi, maso, muigio, phienban
from maychu.hethong import nhatky
from maychu.hethong.mohinh import quytac

log = logging.getLogger("igm360.kynang")

BANG = "kynang"
# D1 (CDA phiếu 18 mục 12.5, CPO SOAT-PD0110f-NHAN): G13 `nguon` – tải tệp lên 'chuyen', tạo trong Trò chuyện 'vietmoi',
# bản nâng cấp 'caitien' (P21); "Trả về bản N" giữ `nguon` của bản được chép (`tra_ve`)
NGUON_TAI_LEN = "chuyen"
# QĐ641 cột A (anh "Duyệt cột A") – bảng chữ Bangdulieu_Manhinh_GD2.md dòng 105; ghim từng ký tự
CHU = {
    "khong_doi": "{ten}: nội dung giống bản {n} đang dùng, không tạo bản mới.",   # (17)
    "tai_xong": "Đã tải lên {ten} – bản {n}. AI dùng từ lượt sau.",              # (18)  – {ten} = `ten_hien` (N1)
}
# Câu báo của đường gọi màn 27 – Q16–Q20 cột A gom chữ 0.11.0 (QĐ780 đóng bản; anh duyệt QĐ781)
CHU_PHULUC = "Phụ lục: {chu_de}"   # QĐ640 (22) – trùng `CHU_KN['22']` của giao diện (N1)
CHU_TAM = {
    "khong_co": "Không còn kỹ năng, quy tắc này – tải lại màn để xem danh sách mới.",   # Q16
    "khong_co_ban": "Không còn bản này – tải lại để xem các bản.",   # Q17
    "ban_dang_dung": "Bản này đang dùng – chọn bản khác để trả về.",   # Q18
    "khong_ngung": "Bộ quy tắc chung và bản nền quy tắc học luôn dùng, không có Ngừng.",   # Q19
    "thieu_git": "Máy chủ chưa lưu được tệp quy tắc. Bản đang dùng giữ nguyên.",   # Q20
}
_COT = ("id", "ma", "ten", "phienban", "trangthai", "hieuluc_tu", "hieuluc_den", "tao_luc", "mota_khinao", "noidung",
        "nguon")


def _mo(thumuc):
    return ketnoi.mo("Viecnen", thumuc)


def _dong(r) -> dict:
    return dict(zip(_COT, r))


def _sql_cot() -> str:
    return ", ".join(_COT)


# ---------------- Đọc G13 ----------------
def ban_dang_dung(ma: str, thumuc: Path | None = None) -> dict | None:
    """Dòng G13 đang dùng của 01 kỹ năng = dòng chưa đóng (`hieuluc_den` trống), bản lớn nhất."""
    cn = _mo(thumuc)
    try:
        r = cn.execute(f"SELECT {_sql_cot()} FROM {BANG} WHERE ma = ? AND hieuluc_den IS NULL"
                       " ORDER BY phienban DESC LIMIT 1", (ma,)).fetchone()
    finally:
        cn.close()
    return _dong(r) if r else None


def _cac_ban_kynang(ma: str, thumuc) -> list[dict]:
    cn = _mo(thumuc)
    try:
        return [_dong(r) for r in cn.execute(f"SELECT {_sql_cot()} FROM {BANG} WHERE ma = ? ORDER BY phienban", (ma,))]
    finally:
        cn.close()


def _ds_kynang(thumuc) -> list[dict]:
    cn = _mo(thumuc)
    try:
        return [_dong(r) for r in cn.execute(f"SELECT {_sql_cot()} FROM {BANG} WHERE hieuluc_den IS NULL"
                                             " ORDER BY ten, ma")]
    finally:
        cn.close()


def ma_dang_co(thumuc: Path | None = None) -> dict:
    """{ma: kieu} trên cả 04 loại (QĐ630 luật 4) – kỹ năng mọi bản ở G13 + mọi tệp quy tắc đang có (gồm `.ngung/`)."""
    cn = _mo(thumuc)
    try:
        ra = {r[0]: "kynang" for r in cn.execute(f"SELECT DISTINCT ma FROM {BANG}")}
    finally:
        cn.close()
    for t in quytac.ds_tep(thumuc):
        if t["ma"]:
            ra.setdefault(t["ma"], t["kieu"])
    return ra


def dem_dung(thumuc: Path | None = None, congcu: str = "kynang") -> dict:
    """PD33 (CDA SOAT-PD-0110c-CDA, câu đã xác nhận): {ma: (lan_gannhat, so_lan)} từ F04 – nguồn duy nhất.
    E1 (CDA 15.8): `congcu` "kynang" → theo mã kỹ năng; "quytac" → phụ lục theo stem tệp."""
    cn = ketnoi.mo("Nhatky", thumuc)
    try:
        return {r[0]: (r[1], r[2]) for r in cn.execute(
            "SELECT substr(thamso_tomtat, 1, instr(thamso_tomtat, '@') - 1) AS ma, MAX(luc) AS lan_gannhat,"
            " COUNT(*) AS so_lan FROM nhatky_thaotac WHERE congcu = ? AND lenhcon = 'dung'"
            " AND instr(thamso_tomtat, '@') > 1 GROUP BY ma", (congcu,))}
    finally:
        cn.close()


def _ngung_tu_f04(ma: str, thumuc) -> str | None:
    cn = ketnoi.mo("Nhatky", thumuc)
    try:
        r = cn.execute("SELECT MAX(luc) FROM nhatky_thaotac WHERE congcu = 'kynang' AND lenhcon = 'ngung'"
                       " AND substr(thamso_tomtat, 1, instr(thamso_tomtat, '@') - 1) = ?", (ma,)).fetchone()
    finally:
        cn.close()
    return r[0] if r else None


def _gio(luc: str | None) -> str | None:
    """Giờ commit git (ISO có múi) → chuỗi giờ lưu như mọi cột giờ khác."""
    if not luc:
        return None
    try:
        return muigio.gio_luu(datetime.fromisoformat(luc))
    except ValueError:
        return luc


# ---------------- A10, A11, A12 ----------------
def danh_sach(thumuc: Path | None = None) -> dict:
    """A10: {quytac: [...], kynang: [...], muc_canhbao}. Mỗi dòng {kieu, ma, ten, ban, luc, trangthai, so_lan_dung,
    lan_gannhat}; nhóm Quy tắc: lõi → phụ lục → bản nền quy tắc học; lõi có `so_kytu` = len(cat_phan_gui(lõi)) (G09).
    Số lần dùng / lần gần nhất từ F04 (PD33). Tên khóa khớp giao diện màn 27 (`app.js` veDsKynang)."""
    dung, dung_qt = dem_dung(thumuc), dem_dung(thumuc, "quytac")
    qt = []
    for t in quytac.ds_tep(thumuc):
        ds = quytac.cac_ban(t["khoa"], thumuc)
        dq = dung_qt.get(t["ma"], (None, 0)) if t["kieu"] == "phuluc" else (None, 0)   # E1: phụ lục theo quytac + stem
        dong = {"kieu": t["kieu"], "ma": t["ma"], "ten": t["ten"], "ban": ds[-1]["ban"] if ds else None,
                "luc": _gio(ds[-1]["luc"]) if ds else None, "trangthai": "ngung" if t["ngung"] else "dung",
                "so_lan_dung": dq[1], "lan_gannhat": dq[0]}
        if t["kieu"] == "quytac_chung":
            dong["so_kytu"] = quytac.do_dai_gui(quytac.doc_loi(thumuc) or "")
        qt.append(dong)
    kn = [{"kieu": "kynang", "ma": d["ma"], "ten": d["ten"], "ban": d["phienban"], "luc": d["tao_luc"],
           "trangthai": d["trangthai"], "so_lan_dung": dung.get(d["ma"], (None, 0))[1],
           "lan_gannhat": dung.get(d["ma"], (None, 0))[0]} for d in _ds_kynang(thumuc)]
    return {"quytac": qt, "kynang": kn, "muc_canhbao": quytac.muc_canh_bao(thumuc)}


def _tim(ma: str, thumuc) -> tuple[str, dict] | None:
    """('kynang', dòng G13 đang dùng) hoặc (kieu, tệp quy tắc) theo `ma`."""
    d = ban_dang_dung(ma, thumuc)
    if d:
        return "kynang", d
    t = next((x for x in quytac.ds_tep(thumuc) if x["ma"] == ma), None)
    return (t["kieu"], t) if t else None


def chi_tiet(ma: str, thumuc: Path | None = None) -> dict | None:
    """A11: {kieu, ma, ten, mota, khinao, so_lan_dung, lan_gannhat, cac_ban: [{ban, luc, dang_dung}], trangthai,
    ngung_luc, tra_ve_duoc}; lõi thêm `so_kytu`, `muc_canhbao`. Không có → None."""
    tim = _tim(ma, thumuc)
    if not tim:
        return None
    kieu, d = tim
    dem = dem_dung(thumuc) if kieu == "kynang" else dem_dung(thumuc, "quytac") if kieu == "phuluc" else {}
    lan, so = dem.get(ma, (None, 0))   # E1: phụ lục theo quytac + stem; lõi, quy tắc học không có lần dùng
    if kieu == "kynang":
        mota, khinao = quytac.tach_mota_khinao(d["mota_khinao"])
        ds = _cac_ban_kynang(ma, thumuc)
        return {"kieu": kieu, "ma": ma, "ten": d["ten"], "mota": mota, "khinao": khinao, "so_lan_dung": so,
                "lan_gannhat": lan, "trangthai": d["trangthai"],
                "ngung_luc": _ngung_tu_f04(ma, thumuc) if d["trangthai"] == "ngung" else None, "tra_ve_duoc": True,
                "cac_ban": [{"ban": x["phienban"], "luc": x["tao_luc"], "dang_dung": x["id"] == d["id"]} for x in ds]}
    chu = quytac.chuan_chu(d["duong"].read_bytes())
    t = quytac.doc_dau_tep(chu)["truong"]
    ds = quytac.cac_ban(d["khoa"], thumuc)
    ra = {"kieu": kieu, "ma": ma, "ten": d["ten"], "mota": (t.get("mota") or ("",))[0],
          "khinao": (t.get("khinao") or ("",))[0], "so_lan_dung": so, "lan_gannhat": lan,
          "trangthai": "ngung" if d["ngung"] else "dung",
          "ngung_luc": _gio(quytac.ngung_tu(d["khoa"], thumuc)) if d["ngung"] else None, "tra_ve_duoc": True,
          "cac_ban": [{"ban": x["ban"], "luc": _gio(x["luc"]), "dang_dung": i == len(ds) - 1} for i, x in enumerate(ds)]}
    if kieu == "quytac_chung":
        tt = quytac.trang_thai_loi(thumuc)
        ra.update(so_kytu=tt["do_dai"], muc_canhbao=tt["muc"])
    return ra


def tep_dang_dung(ma: str, thumuc: Path | None = None) -> tuple[str, bytes] | None:
    """A12 "Tải bản đang dùng": (tên tệp, byte). Kỹ năng: dựng lại khối đầu tệp 05 trường (QĐ630) + thân G13.
    Quy tắc: nguyên tệp đang lưu."""
    tim = _tim(ma, thumuc)
    if not tim:
        return None
    kieu, d = tim
    if kieu == "kynang":
        mota, khinao = quytac.tach_mota_khinao(d["mota_khinao"])
        dau = "\n".join(("---", "kieu: kynang", f"ma: {ma}", f"ten: {d['ten'] or ''}", f"mota: {mota}",
                         f"khinao: {khinao}", "---"))
        return f"{ma}.md", (dau + "\n" + (d["noidung"] or "")).encode("utf-8")
    return f"{ma}.md", d["duong"].read_bytes()


# ---------------- A13 tải lên ----------------
def tai_len(du_lieu, nguoi_id: str, thumuc: Path | None = None) -> dict:
    """A13 (PD26, PD27, PD28): kiểm khuôn → kỹ năng vào G13 / quy tắc vào `bonao/` + commit `quytac:`.
    Trả {loi: [...]} (422) · {loi_git: chữ} (máy chưa có git – không ghi nửa chừng) ·
    {kieu, ma, ban, chu} (tải xong, QĐ641 (18)) · {khong_doi: True, kieu, ma, ban, chu} (QĐ641 (17))."""
    aibam.kiem(nguoi_id)
    try:
        chu = quytac.chuan_chu(du_lieu)
    except ValueError:
        return {"loi": [{"dong": quytac.DAU_TEP, "ma_loi": "khong_doc_duoc", "chu": quytac.CHU_KHUON_TAM["khong_doc_duoc"]}]}
    with bonao.KHOA_GIT:
        ma_co, ma_chuan, chan = ma_dang_co(thumuc), ma_chuan_dang_co(thumuc), quytac.muc_chan(thumuc)   # QĐ717: mức đọc mỗi lần tải
        loi = quytac.kiem_khuon(chu, ma_co, chan, ma_chuan)   # P12 D1: chặn trùng mã sau chuẩn hóa ngay lúc tải
        if loi:   # P12 PD39 (QĐ644 (1), (2)): mỗi dòng lỗi kèm "Cách sửa:" + cách máy sửa; lõi trong trần → mục tách được
            gy = quytac.goi_y_sua(chu, loi, ma_co, ma_chuan, quytac.muc_canh_bao(thumuc), chan)
            ra = {"loi": [{k: v for k, v in x.items() if v is not None or k == "cach_sua"} for x in gy["loi"]]}
            ra.update({k: gy[k] for k in ("tach", "tu_dong") if gy[k]})
            return ra
        t = quytac.doc_dau_tep(chu)
        kieu, ma, ten = t["truong"]["kieu"][0], t["truong"]["ma"][0], t["truong"]["ten"][0]
        if kieu == "kynang":
            kq = _tai_kynang(ma, ten, t, nguoi_id, thumuc)
        else:
            try:
                kq = quytac.ghi(kieu, ma, chu, thumuc)
            except quytac.LoiGit:
                log.exception("ghi tệp quy tắc lỗi")
                return {"loi_git": CHU_TAM["thieu_git"]}
    if not kq["khong_doi"]:
        nhatky.ghi("kynang" if kieu == "kynang" else "quytac", "tai_len", f"{ma}@{kq['ban']}", nguoi_id=nguoi_id,
                   thumuc=thumuc)
    if kieu == "quytac_chung":
        _quet_chuong(thumuc)
    mau = CHU["khong_doi"] if kq["khong_doi"] else CHU["tai_xong"]
    ra = {"kieu": kieu, "ma": ma, "ban": kq["ban"], "chu": mau.format(ten=ten_hien(kieu, ten, ma), n=kq["ban"])}
    if kq["khong_doi"]:
        ra["khong_doi"] = True
    if kieu == "quytac_chung":   # P12 PD39 (CDA 15.7 (2)): lõi trong khoảng cảnh báo – có mục tách ra phụ lục (Chủ chọn)
        tach = quytac.goi_y_sua(chu, [], ma_co, ma_chuan, quytac.muc_canh_bao(thumuc), chan)["tach"]
        if tach:
            ra["tach"] = tach
    return ra


def ten_hien(kieu: str, ten: str | None, ma: str | None) -> str:
    """N1 (QA lượt A P7 / P8, CDO L-P7-1-KL): tên hiện trong câu (17), (18) dùng CÙNG luật với `knTen` của giao diện –
    phụ lục "Phụ lục: {chủ đề}" (QĐ640 (22)), lõi / bản nền quy tắc học tên loại (TẠM như `CHU_KN_TAM` giao diện), kỹ năng
    tên tệp."""
    if kieu == "phuluc":
        return CHU_PHULUC.format(chu_de=ten or ma or "")
    if kieu in ("quytac_chung", "quytac_hoc"):
        return quytac.TEN_LOAI[kieu]
    return ten or ma or ""


def _tai_kynang(ma: str, ten: str, t: dict, nguoi_id: str, thumuc, nguon: str = NGUON_TAI_LEN) -> dict:
    """`nguon` (D1): 'chuyen' tải tệp lên (mặc định) · P21 'vietmoi' / 'caitien' (Lưu từ Trò chuyện – `luu_de_xuat_trochuyen`)."""
    mk = quytac.gop_mota_khinao(t["truong"]["mota"][0], t["truong"]["khinao"][0])
    noidung = t["than"]
    cn = _mo(thumuc)
    try:
        with phienban.giao_dich(cn):
            dang = cn.execute(f"SELECT {_sql_cot()} FROM {BANG} WHERE ma = ? AND hieuluc_den IS NULL"
                              " ORDER BY phienban DESC LIMIT 1", (ma,)).fetchone()
            dang = _dong(dang) if dang else None
            if dang and (dang["ten"], dang["mota_khinao"], dang["noidung"]) == (ten, mk, noidung):
                return {"ban": dang["phienban"], "khong_doi": True}
            ban = _them_ban(cn, ma, dang, {"ten": ten, "mota_khinao": mk, "noidung": noidung, "nguon": nguon},
                            nguoi_id, thumuc)
    finally:
        cn.close()
    return {"ban": ban, "khong_doi": False}


def _them_ban(cn, ma: str, dang: dict | None, noi_dung: dict, nguoi_id: str, thumuc) -> int:
    """Đóng dòng đang dùng (`hieuluc_den` = hôm nay) rồi thêm dòng `phienban` lớn nhất + 1 qua `phienban.them`.
    Không dùng `phienban.phienban_moi`: tải 02 lần trong 01 ngày là việc thường (sửa tệp rồi tải lại), còn
    `phienban_moi` chỉ nhận ngày áp dụng sau ngày bắt đầu bản đang có. Dòng cũ chỉ đổi `hieuluc_den`, không đổi nội dung."""
    hom_nay = muigio.hom_nay(thumuc)
    if dang:
        cn.execute(f"UPDATE {BANG} SET hieuluc_den = ? WHERE id = ?", (hom_nay, dang["id"]))
    lon = cn.execute(f"SELECT max(phienban) FROM {BANG} WHERE ma = ?", (ma,)).fetchone()[0] or 0
    phienban.them(cn, BANG, {"ma": ma, **noi_dung, "phienban": lon + 1, "hieuluc_tu": hom_nay,
                             "trangthai": dang["trangthai"] if dang else "dung", "nguoi_khai": nguoi_id})
    return lon + 1


def _quet_chuong(thumuc) -> None:
    """PD30: quét chuông (07), (08) ngay sau khi lõi đổi; lỗi chuông không làm hỏng việc tải (chuông là phụ)."""
    try:
        from maychu.hethong.giamsat import thongbao
        thongbao.quet_quytac(thumuc)
    except Exception:  # noqa: BLE001
        log.warning("Chưa quét được chuông bộ quy tắc chung", exc_info=True)


# ---------------- A14 Ngừng / Bật lại ----------------
def ngung(ma: str, nguoi_id: str, thumuc: Path | None = None, bat_lai: bool = False) -> dict:
    """A14: kỹ năng → `trangthai` 'ngung' / 'dung' trên dòng đang dùng; phụ lục → chuyển vào / ra `.ngung/` (QĐ697).
    Lõi và bản nền quy tắc học không có Ngừng (QĐ617, phiếu 18 9.6 (1)). Trả {trangthai} · {khong_co} · {khong_ngung} ·
    {loi_git}."""
    aibam.kiem(nguoi_id)
    moi = "dung" if bat_lai else "ngung"
    with bonao.KHOA_GIT:
        tim = _tim(ma, thumuc)
        if not tim:
            return {"khong_co": True}
        kieu, d = tim
        if kieu in ("quytac_chung", "quytac_hoc"):
            return {"khong_ngung": True}
        if kieu == "kynang":
            if d["trangthai"] == moi:
                return {"trangthai": moi}
            cn = _mo(thumuc)
            try:
                phienban.sua(cn, BANG, d["id"], {"trangthai": moi})
            finally:
                cn.close()
            ban = d["phienban"]
        else:
            if ("ngung" if d["ngung"] else "dung") == moi:
                return {"trangthai": moi}
            try:
                quytac.doi_ngung_phuluc(ma, not bat_lai, thumuc)
            except quytac.LoiGit:
                log.exception("Ngừng / Bật lại phụ lục lỗi")
                return {"loi_git": CHU_TAM["thieu_git"]}
            ds = quytac.cac_ban(d["khoa"], thumuc)
            ban = ds[-1]["ban"] if ds else 0
    nhatky.ghi("kynang" if kieu == "kynang" else "quytac", "bat_lai" if bat_lai else "ngung", f"{ma}@{ban}",
               nguoi_id=nguoi_id, thumuc=thumuc)
    return {"trangthai": moi}


# ---------------- A15 Trả về bản N ----------------
def tra_ve(ma: str, ban: int, nguoi_id: str, thumuc: Path | None = None) -> dict:
    """A15: bản mới chép nội dung bản N (không sửa dòng / commit cũ). Trả {ban_moi} · {khong_co} (mã hoặc bản không có,
    404) · {trung} (bản N là bản đang dùng / nội dung giống, 409) · {loi_git}."""
    aibam.kiem(nguoi_id)
    with bonao.KHOA_GIT:
        tim = _tim(ma, thumuc)
        if not tim:
            return {"khong_co": True}
        kieu, d = tim
        if kieu == "kynang":
            cn = _mo(thumuc)
            try:
                with phienban.giao_dich(cn):
                    r = cn.execute(f"SELECT {_sql_cot()} FROM {BANG} WHERE ma = ? AND phienban = ?", (ma, ban)).fetchone()
                    if not r:
                        return {"khong_co": True}
                    goc = _dong(r)
                    if goc["id"] == d["id"] or (goc["ten"], goc["mota_khinao"], goc["noidung"]) == (
                            d["ten"], d["mota_khinao"], d["noidung"]):
                        return {"trung": True}
                    moi = _them_ban(cn, ma, d, {"ten": goc["ten"], "mota_khinao": goc["mota_khinao"],
                                                "noidung": goc["noidung"], "nguon": goc["nguon"]}, nguoi_id, thumuc)
            finally:
                cn.close()
            kq = {"ban_moi": moi}
        else:
            try:
                kq = quytac.tra_ve(kieu, ma, ban, thumuc)
            except quytac.LoiGit:
                log.exception("Trả về bản quy tắc lỗi")
                return {"loi_git": CHU_TAM["thieu_git"]}
            if "ban_moi" not in kq:
                return kq
    nhatky.ghi("kynang" if kieu == "kynang" else "quytac", "tra_ve", f"{ma}@{kq['ban_moi']}", nguoi_id=nguoi_id,
               thumuc=thumuc)
    if kieu == "quytac_chung":
        _quet_chuong(thumuc)
    return kq


# ================= 0.11.0 P8 – F39 lõi D + A (T29; QĐ615, QĐ616 + Bổ sung; CDA phiếu 18 mục 8; PD31–PD34) =================
# (D) Claude lượt trò chuyện: máy chủ chép kỹ năng `dung` vào `<thư mục lượt>/_kynang/<slug>.md` (thân, KHÔNG khối đầu
#     tệp); lời dặn lớp (1) có danh sách 01 dòng / kỹ năng; Claude tự mở bằng `Read` trong khuôn PD18 / PD75 (không nới).
# (A) Codex + việc nền (không có công cụ đọc tệp – QĐ374): máy chủ chấm BM25 / IDF, chèn thân 01 kỹ năng vào câu gửi.
# Đếm lần dùng (PD33): 01 dòng F04 `kynang` / `dung` / `<ma>@<phienban>`, `nguoi_id` trống, mỗi lượt mỗi kỹ năng 01 dòng.
THUMUC_KN = "_kynang"
MOTA_DS_TOIDA = quytac.MOTA_TOIDA   # 150 – PD32 "slug + mô tả ≤ 150"
# TẠM – Q27–Q31 cột A, chờ anh (QĐ648) – CDO Danhsach_Chu_Tam_0110.md mục 1h; CDA SOAT-Q27-CDA ĐẠT, CPO Q27-DAT (29/11);
# chép nguyên văn. Chữ cố định gửi AI (không hiện trên màn; không đại từ làm nhãn – G04); Q27 nằm ở phần cố định – giữ
# từng byte giữa các lượt (PD32, QĐ560).
CHU_AI = {
    # Q27 mới – CDO CHU-T202 mục 1j cột A (thay Q27 mục 1h; CDA SOAT-Q27b ĐẠT nghĩa) – TẠM, chờ anh (QĐ648)
    "ds_dau": "Kỹ năng và phụ lục có sẵn – mỗi dòng 01 mục: mã (tên): mô tả; phụ lục có tên \"Phụ lục: …\"; dòng chỉ có"
              " mã vẫn mở được. Mỗi câu hỏi dùng tối đa 01 kỹ năng và 01 phụ lục, mỗi mục chỉ khi chắc chắn khớp; không"
              " chắc thì không dùng, trả lời như thường. Câu gửi đã có thân mục thì theo thân đó; chưa có mà đọc được tệp"
              " thì đọc _kynang/<mã>.md trong thư mục làm việc. Kỹ năng: làm theo các bước trong thân. Phụ lục: phần thêm"
              " của bộ quy tắc chung, áp như quy tắc.",   # Q27 (mục 1j)
    "chen_dau": "Kỹ năng máy chủ chọn cho câu hỏi này: {ma} ({ten}). Làm theo thân kỹ năng dưới đây.",   # Q28
    "thamso": "Tham số lấy từ câu hỏi: {ds}.",   # Q29
    "than_dau": "Thân kỹ năng:",   # Q30
    # PL02 – CDO mục 1j cột A – TẠM (QĐ648): khối phụ lục máy chủ chèn (đứng SAU khối kỹ năng – CDA 15.9 C1)
    "chen_dau_pl": "Phụ lục máy chủ chọn cho câu hỏi này: {ma} ({ten}). Áp như quy tắc chung.",
    "than_dau_pl": "Nội dung phụ lục:",
}
# TẠM – Q31 cột A "kỳ · so sánh · shop": tên tham số trong dòng Q29
TEN_THAMSO = {"ky": "kỳ", "so_sanh": "so sánh", "shop": "shop"}
# TAM P11 (đã chốt dời 0.12.0): 02 phép tính máy chủ của kỹ năng 1 chưa làm – thân kỹ năng giữ nguyên, AI tự ghi
# "chưa có dữ liệu" theo Phần 2 bộ quy tắc chung (chống bịa). 0.12.0 thêm phép tính vào hằng này.
PHEP_TINH_KN1 = ()

# BM25 (Robertson – Spärck Jones; k1, b chuẩn) + trọng số trường kiểu BM25F đơn giản
BM25_K1, BM25_B = 1.2, 0.75
TRONG_SO = {"ten": 2.0, "bidanh": 2.0, "mota": 1.0, "khinao": 1.0}
NGUONG_CHON = 2.0   # L-P8-1 (CPO NGUONG-CHON 29/11): ước lượng trên bộ mẫu 03 kỹ năng, 15 câu – đo lại trên câu thật ở P10 / lượt B; khớp ngắn ≥ 2,33, không khớp ≤ 1,02 (+ luật cặp tiếng `_co_cap_tieng` cho câu dài)
# đo bằng `cham_bm25` trên 03 kỹ năng mẫu của bài kiểm, 29/11; bản 4,0 cũ đo trên điểm bị cộng đôi 02 dạng chữ


# ---------------- (D) PD31 chép kỹ năng vào thư mục lượt ----------------
def ds_dung(thumuc: Path | None = None) -> list[dict]:
    """Kỹ năng đang dùng (bản đang dùng, `trangthai = 'dung'`), xếp theo mã – thứ tự cố định giữa các lượt (QĐ617)."""
    cn = _mo(thumuc)
    try:
        return [_dong(r) for r in cn.execute(f"SELECT {_sql_cot()} FROM {BANG} WHERE hieuluc_den IS NULL"
                                             " AND trangthai = 'dung' ORDER BY ma")]
    finally:
        cn.close()


def chep_vao_luot(thu_muc_luot: Path, thumuc: Path | None = None) -> dict:
    """PD31: chép thân mọi kỹ năng `dung` ra `<thư mục lượt>/_kynang/<slug>.md` (tệp 600, thư mục 700; không liên kết
    mềm, không `--add-dir`). Không có kỹ năng → không tạo gì. Trả {slug: phienban} để đếm lần dùng (PD33).
    T2-02 (PD37): nguồn là bảng tra chung `bang_tra` – thêm phụ lục đang dùng, tên tệp = mã chuẩn hóa, nội dung = thân
    phụ lục (đã cắt khối đầu tệp), `phienban` None."""
    ds = bang_tra(thumuc)
    if not ds:
        return {}
    from maychu.hethong.mohinh import loidan
    noi = loidan.tao_thumuc(Path(thu_muc_luot) / THUMUC_KN)
    for d in ds:
        p = noi / f"{d['ma']}.md"
        fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(d["noidung"] or "")
    return {d["ma"]: d["phienban"] for d in ds}


# ---------------- PD32 danh sách kỹ năng trong lời dặn lớp (1) ----------------
def danh_sach_loidan(thumuc: Path | None = None) -> str:
    """01 dòng / kỹ năng `- <slug> (<tên>): <mô tả ≤ 150>`; giữ từng byte khi G13 không đổi. Không có kỹ năng → "".
    T2-02 (PD37; CDA phiếu 18 mục 15.7 (1b)): nguồn là bảng tra chung – phụ lục đang dùng đứng TRƯỚC kỹ năng, tên phụ lục
    "Phụ lục: {chủ đề}" (QĐ640 (22)). 01 trần chung K-a: tối đa `DS_TOIDA_MUC` dòng có tên + mô tả và cả danh sách (gồm
    dòng đầu Q27) ≤ `DS_TOIDA_KYTU` ký tự – chừa sẵn chỗ cho các dòng chỉ mã phía sau; từ mục đầu tiên không vừa trở đi
    (cắt đúng ranh giới mục) mỗi mục chỉ ghi `- <mã>` (vẫn mở được). Bảng không đổi → giữ từng byte."""
    ds = bang_tra(thumuc)
    if not ds:
        return ""
    dau = CHU_AI["ds_dau"]
    du = [_dong_ds(d) for d in ds]
    chi_ma = [f"- {d['ma']}" for d in ds]
    con = [0] * (len(ds) + 1)   # con[i] = số ký tự các dòng chỉ mã từ mục i tới hết (mỗi dòng + 01 "\n")
    for i in range(len(ds) - 1, -1, -1):
        con[i] = con[i + 1] + 1 + len(chi_ma[i])
    dong, tong, cat = [dau], len(dau), False
    for i in range(len(ds)):
        if not cat and i < DS_TOIDA_MUC and tong + 1 + len(du[i]) + con[i + 1] <= DS_TOIDA_KYTU:
            dong.append(du[i])
            tong += 1 + len(du[i])
        else:
            cat = True
            dong.append(chi_ma[i])
            tong += 1 + len(chi_ma[i])
    return "\n".join(dong)


def _dong_ds(d: dict) -> str:
    mota = " ".join(quytac.tach_mota_khinao(d["mota_khinao"])[0].split())[:MOTA_DS_TOIDA]
    ten = " ".join((d["ten"] or "").split())
    if d.get("kieu") == "phuluc":
        ten = CHU_PHULUC.format(chu_de=ten)
    return f"- {d['ma']} ({ten}): {mota}"


def _ten_ai(d: dict) -> str:
    """Tên trong câu gửi AI (Q28, K30): kỹ năng = tên G13 (trống → mã) như cũ; phụ lục = "Phụ lục: {chủ đề}" (QĐ640 (22))."""
    if d.get("kieu") == "phuluc":
        return CHU_PHULUC.format(chu_de=" ".join((d.get("ten") or "").split()) or d.get("goc") or d["ma"])
    return d.get("ten") or d["ma"]


# ---------------- PD33 đếm lần dùng ----------------
_RE_TEP_KN = re.compile(r"(?:^|[/\\])" + THUMUC_KN + r"[/\\]([a-z0-9-]+)\.md$")


def slug_tu_duong(duong) -> str | None:
    """`.../_kynang/<slug>.md` (tuyệt đối hoặc tương đối, `/` hoặc `\\`) → slug; đường khác → None."""
    m = _RE_TEP_KN.search(str(duong or ""))
    return m.group(1) if m else None


def doc_read_claude(dong_ra: str) -> list[str]:
    """Cách D: từ đầu ra `stream-json` của Claude – khối `tool_use` tên `Read` có `input.file_path` là `_kynang/<slug>.md`
    VÀ có `tool_result` cùng `tool_use_id` không lỗi (`is_error` khác true) → slug đã dùng. Read lỗi / không có kết quả
    → không tính. Trả slug theo thứ tự lần đầu mở, mỗi slug 01 lần."""
    mo, xong = {}, []
    for dong in (dong_ra or "").splitlines():
        try:
            o = json.loads(dong)
        except ValueError:
            continue
        if not isinstance(o, dict) or o.get("type") not in ("assistant", "user"):
            continue
        for k in ((o.get("message") or {}).get("content") or []):
            if not isinstance(k, dict):
                continue
            if k.get("type") == "tool_use" and k.get("name") == "Read":
                s = slug_tu_duong((k.get("input") or {}).get("file_path"))
                if s:
                    mo[k.get("id")] = s
            elif k.get("type") == "tool_result" and k.get("tool_use_id") in mo and not k.get("is_error"):
                s = mo.pop(k["tool_use_id"])
                if s not in xong:
                    xong.append(s)
    return xong


def ghi_dung(ds: list, thumuc: Path | None = None) -> int:
    """01 dòng F04 / kỹ năng: `nhatky.ghi("kynang", "dung", "<ma>@<phienban>")`, `nguoi_id` trống (→ `nguoi_loai` NULL).
    `ds` = [{ma, phienban, kieu?, goc?}]; trùng mã trong 01 lượt chỉ ghi 01 dòng. Lỗi ghi không làm hỏng lượt AI. Trả số
    dòng ghi. E1 (CDA 15.8): mục `kieu` "phuluc" ghi `nhatky.ghi("quytac", "dung", "<stem gốc>@")` – cùng `congcu` các
    dòng F04 khác của phụ lục; màn 27 đếm phụ lục theo `quytac` + stem (không lẫn với kỹ năng trùng mã chuẩn hóa)."""
    da, so = set(), 0
    for x in ds or []:
        x = x or {}
        pl = x.get("kieu") == "phuluc"
        ma = x.get("goc") if pl else x.get("ma")
        if not ma or (pl, ma) in da or "@" in ma:
            continue
        da.add((pl, ma))
        try:
            nhatky.ghi("quytac" if pl else "kynang", "dung", f"{ma}@{'' if pl else (x.get('phienban') or '')}",
                       thumuc=thumuc)
            so += 1
        except Exception:  # noqa: BLE001 - đếm là phụ
            log.warning("Chưa ghi được lần dùng kỹ năng", exc_info=True)
    return so


# ---------------- (A) PD34 chấm BM25 / IDF + tách tham số ----------------
def bo_dau(chu: str) -> str:
    """Bỏ dấu như `maychu/dulieu/timchu.py` (đ → d trước – BV #10), rồi bỏ dấu thanh, dấu mũ (NFD bỏ ký tự kết hợp)."""
    from maychu.dulieu import timchu
    t = unicodedata.normalize("NFD", timchu.chuanhoa(chu))
    return unicodedata.normalize("NFC", "".join(c for c in t if not unicodedata.combining(c)))


def _tieng(chu: str) -> list[str]:
    return re.findall(r"\w+", (chu or "").lower())


def tu_khoa(chu: str) -> list[str]:
    """Chỉ mục tiếng đơn + cặp tiếng liền nhau trên 01 DẠNG ĐÃ BỎ DẤU (đ → d, `bo_dau`) – câu có dấu và câu không dấu cùng
    nghĩa ra đúng cùng từ khóa, cùng điểm. L-P8-1 (QA lượt A P8): bản đầu giữ 02 dạng (có dấu + không dấu) nên câu có dấu
    khớp cả 02, được cộng đôi ("dòng tiền" 6,75 – chọn; "dong tien" 2,82 – không chọn)."""
    dang = _tieng(bo_dau(chu))
    return dang + [f"{a} {b}" for a, b in zip(dang, dang[1:])]


_KY = re.compile(r"\b(?:th[aá]ng\s*\d{1,2}(?:\s*/\s*\d{4})?|t\d{1,2}(?:/\d{4})?|qu[yý]\s*[1-4]|q[1-4]|n[aă]m\s*\d{4}"
                 r"|tu[aầ]n\s*(?:n[aà]y|tr[uư][oớ]c|sau)|th[aá]ng\s*(?:n[aà]y|tr[uư][oớ]c)|h[oô]m\s*(?:nay|qua)"
                 r"|\d{1,2}/\d{4})\b", re.IGNORECASE)
_SO_SANH = re.compile(r"\b(?:so\s*v[oớ]i|so\s*s[aá]nh|c[uù]ng\s*k[yỳ]|vs\.?)\b", re.IGNORECASE)


def _ten_shop(thumuc) -> list[str]:
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        return [r[0] for r in cn.execute("SELECT DISTINCT ten FROM shop WHERE hieuluc_den IS NULL AND trangthai = 'dung'"
                                         " AND ten IS NOT NULL AND trim(ten) <> ''")]
    finally:
        cn.close()


def tach_thamso(cau: str, thumuc: Path | None = None) -> tuple[dict, str]:
    """Tách hậu tố khi nào / cách so sánh / đối tượng shop bằng quy tắc (QĐ615, QĐ616 (A)): kỳ (tháng 10, T10, quý 3,
    năm 2026, tuần này…), có so sánh ("so với", "so sánh", "cùng kỳ"), tên shop (bảng `shop` đang dùng, so có / không
    dấu, không phân biệt hoa thường). Trả ({ky: [...], so_sanh: bool, shop: [...]}, câu đã bỏ các phần đó – để chấm)."""
    ts = {"ky": [m.group(0).strip() for m in _KY.finditer(cau)], "so_sanh": bool(_SO_SANH.search(cau)), "shop": []}
    con = _SO_SANH.sub(" ", _KY.sub(" ", cau))
    thuong = bo_dau(con).lower()
    for ten in sorted(_ten_shop(thumuc), key=len, reverse=True):
        k = bo_dau(ten).lower().strip()
        i = thuong.find(k) if k else -1
        if i >= 0 and (i == 0 or not thuong[i - 1].isalnum()) and (i + len(k) == len(thuong) or not thuong[i + len(k)].isalnum()):
            ts["shop"].append(ten)
            con, thuong = con[:i] + " " + con[i + len(k):], thuong[:i] + " " + thuong[i + len(k):]
    return ts, con


def _truong(d: dict) -> dict:
    mota, khinao = quytac.tach_mota_khinao(d.get("mota_khinao"))
    return {"ten": d.get("ten") or "", "bidanh": (d.get("ma") or "").replace("-", " "), "mota": mota, "khinao": khinao}


def cham_bm25(cau: str, ds: list[dict]) -> list[tuple[float, dict]]:
    """BM25 / IDF trên tên + bí danh (mã viết tách tiếng) + mô tả + "Khi nào dùng"; mỗi trường nhân trọng số `TRONG_SO`
    vào tần suất (BM25F đơn giản). Trả [(điểm, dòng)] giảm dần, chỉ dòng có điểm > 0."""
    if not ds:
        return []
    van = []
    for d in ds:
        tf, dai = {}, 0.0
        for ten, gt in _truong(d).items():
            for t in tu_khoa(gt):
                tf[t] = tf.get(t, 0.0) + TRONG_SO[ten]
                dai += TRONG_SO[ten]
        van.append((tf, dai))
    n = len(van)
    tb = sum(x[1] for x in van) / n or 1.0
    hoi = set(tu_khoa(cau))
    ra = []
    for d, (tf, dai) in zip(ds, van):
        diem = 0.0
        for t in hoi:
            f = tf.get(t)
            if not f:
                continue
            co = sum(1 for x in van if t in x[0])
            idf = math.log((n - co + 0.5) / (co + 0.5) + 1.0)
            diem += idf * f * (BM25_K1 + 1) / (f + BM25_K1 * (1 - BM25_B + BM25_B * dai / tb))
        if diem > 0:
            ra.append((diem, d))
    ra.sort(key=lambda x: (-x[0], x[1].get("ma") or ""))
    return ra


def _co_cap_tieng(cau: str, d: dict) -> bool:
    """Câu khớp ít nhất 01 cặp tiếng liền nhau (dạng bỏ dấu) với tên / bí danh / mô tả / khi nào dùng của kỹ năng. Bộ mẫu
    29/11: 13 câu khớp đều ≥ 01 cặp, 10 câu không khớp (gồm 04 câu dài điểm tới 2,77) đều 0 cặp."""
    hoi = {x for x in tu_khoa(cau) if " " in x}
    if not hoi:
        return False
    return any(hoi & {x for x in tu_khoa(gt) if " " in x} for gt in _truong(d).values())


def _qua_nguong(diem: list, kieu: str, con: str) -> dict | None:
    """Mục cao nhất của 01 loại trong danh sách điểm đã chấm 01 lần trên bảng chung; phải qua `NGUONG_CHON` + cặp tiếng."""
    x = next((x for x in diem if x[1].get("kieu", "kynang") == kieu), None)
    if x is None or x[0] < NGUONG_CHON or not _co_cap_tieng(con, x[1]):
        return None
    return x[1]


def chon_cho_codex(cau: str, thumuc: Path | None = None) -> dict | None:
    """(A) PD34: tách tham số → chấm BM25 phần còn lại → kỹ năng điểm cao nhất ≥ `NGUONG_CHON` (không khớp → None).
    T2-02 (PD37; QĐ617, QĐ720 (2)) + CPO T2-02-HOI-TL cách B + CDA 15.9 C1: chấm BM25 01 lần trên bảng tra chung (giữ IDF
    như lúc đo ngưỡng), lấy mục cao nhất của TỪNG loại – tối đa 01 kỹ năng + 01 phụ lục, mỗi mục tự qua `NGUONG_CHON` +
    `_co_cap_tieng` (CDA NGUONG-CAU-DAI-KQ (a): câu dài lạ chỉ khớp tiếng rời). Khối phụ lục (PL02) đứng SAU khối kỹ năng;
    dòng tham số Q29 chỉ đi với khối kỹ năng. Trả {ma, phienban, ten, than, thamso, chen, dung}: `ma`… của mục đầu
    (kỹ năng nếu có, không thì phụ lục); `dung` = 01–02 mục {ma, phienban, kieu, goc} để đếm lần dùng (E1)."""
    ds = bang_tra(thumuc)
    if not ds or not (cau or "").strip():
        return None
    ts, con = tach_thamso(cau, thumuc)
    diem = cham_bm25(con, ds)
    chon = [d for d in (_qua_nguong(diem, "kynang", con), _qua_nguong(diem, "phuluc", con)) if d is not None]
    if not chon:
        return None
    phan = []
    for d in chon:
        if phan:
            phan.append("")
        if d.get("kieu") == "phuluc":
            phan += [CHU_AI["chen_dau_pl"].format(ma=d["ma"], ten=_ten_ai(d)), CHU_AI["than_dau_pl"], d["noidung"] or ""]
            continue
        phan.append(CHU_AI["chen_dau"].format(ma=d["ma"], ten=_ten_ai(d)))
        gt = [f"{TEN_THAMSO['ky']} = {', '.join(ts['ky'])}"] if ts["ky"] else []
        gt += [f"{TEN_THAMSO['so_sanh']} = có"] if ts["so_sanh"] else []
        gt += [f"{TEN_THAMSO['shop']} = {', '.join(ts['shop'])}"] if ts["shop"] else []
        if gt:
            phan.append(CHU_AI["thamso"].format(ds="; ".join(gt)))
        phan += [CHU_AI["than_dau"], d["noidung"] or ""]
    d = chon[0]
    return {"ma": d["ma"], "phienban": d["phienban"], "ten": d["ten"], "than": d["noidung"] or "", "thamso": ts,
            "chen": "\n".join(phan), "dung": [muc_dung(x) for x in chon]}


def muc_dung(d: dict) -> dict:
    """01 mục `kynang_dung` (E1, CDA 15.8): {ma, phienban, kieu, goc} – `goc` = stem tệp phụ lục (None với kỹ năng)."""
    return {"ma": d["ma"], "phienban": d.get("phienban"), "kieu": d.get("kieu") or "kynang", "goc": d.get("goc")}


def gan_loai(slug: list, thumuc: Path | None = None) -> list[dict]:
    """E1 cách D (CDA 15.8): slug Claude đã `Read` → [{ma, phienban, kieu, goc}] tra trong bảng tra chung (thay `ds_dung` –
    slug phụ lục không có ở G13). Slug không còn trong bảng → giữ như kỹ năng, phienban None (như cũ)."""
    bang = {d["ma"]: d for d in bang_tra(thumuc, doc_than=False)} if slug else {}
    return [muc_dung(bang.get(x) or {"ma": x}) for x in slug]


# ================= 0.11.0 P22 – Codex lượt trò chuyện tự đọc kỹ năng qua 01 công cụ máy chủ khai (QĐ720) =================
# CDA PT-QD720 (phiếu 18 mục 15): app-server lượt có người nghe – máy chủ khai 01 công cụ (`dynamicTools`), AI tự gọi với
# tham số `ma`, máy chủ trả thân bản đang dùng từ G13 (`ds_dung` – chỉ đang dùng, chỉ đọc; T2-02 PD37 – CPO N-C2-1: thêm
# phụ lục đang dùng qua bảng tra chung `bang_tra`, lõi / quy tắc học vẫn KHÔNG trả). Học cách
# làm công cụ đọc kỹ năng của mã tham khảo QĐ721 (mô tả công cụ chỉ cách gọi; đếm khi thành công, đếm mã đã kiểm) –
# không chép mã (khung giao thức khác: dynamicTools Codex rust-v0.172.0, không phải máy chủ MCP).
# Chữ gửi AI K23–K31: CDO cột A (Danhsach_Chu_Tam_0110 mục 1g), chép nguyên văn; `{tên}` của bảng chữ viết `{ten}`
# trong mã (như Q28). Phần cố định Q27 KHÔNG sửa (K6 – câu chỉ cách gọi nằm ở `description`).
CC_TEN = "igm360_doc_kynang"   # K23 – TAM P22-CHU – chờ anh chốt (QĐ648)
CC_MOTA = ("Đọc thân 01 kỹ năng hoặc 01 phụ lục của IGM360 theo mã trong danh sách Kỹ năng và phụ lục có sẵn. Chỉ gọi khi"
           " câu hỏi chắc chắn khớp; truyền ma = mã, chép đúng như trong danh sách. Kỹ năng: đọc xong làm theo các bước"
           " trong thân – trừ khi người dùng nhờ tạo hoặc nâng cấp kỹ năng: khi đó chỉ đọc để soạn bản mới. Phụ lục: áp như"
           " quy tắc chung. Mỗi lượt đọc tối đa 01 kỹ năng và 01 phụ lục.")   # K24 = PL03 (CDO mục 1j cột A) – TAM P22-CHU – chờ anh chốt (QĐ648)
CC_MOTA_MA = "Mã kỹ năng, chép đúng như trong danh sách Kỹ năng có sẵn"   # K25 – TAM P22-CHU – chờ anh chốt (QĐ648)
CC_KHONG_CO = "Không có mục mã này. Chỉ dùng mã có trong danh sách Kỹ năng và phụ lục có sẵn."   # K26 = PL04 (mục 1j) – TAM P22-CHU – chờ anh chốt (QĐ648)
CC_GIOI_HAN = ("Đã đạt giới hạn đọc kỹ năng của lượt này (02 mục, 05 lần gọi). Trả lời tiếp bằng nội dung đã"
               " có.")   # K27 – PL03 ghi chú mục 1j ("02 mục") – TAM P22-CHU – chờ anh chốt (QĐ648)
CC_LOI_DOC = ("Chưa đọc được kỹ năng này. Trả lời tiếp không theo kỹ năng và nói rõ với người dùng là kỹ năng chưa dùng"
              " được.")   # K28 – TAM P22-CHU – chờ anh chốt (QĐ648)
CC_DA_GUI = "Kỹ năng này đã gửi ở lần gọi trước trong lượt, dùng lại nội dung đó."   # K29 – TAM P22-CHU – chờ anh chốt (QĐ648)
CC_DAU_THAN = "Kỹ năng {ma} ({ten}). Thân kỹ năng:"   # K30 – TAM P22-CHU – chờ anh chốt (QĐ648)
CC_DAU_THAN_PL = "Phụ lục {ma} ({ten}). Nội dung phụ lục:"   # K30 phụ lục = PL04 (mục 1j cột A) – TAM P22-CHU – chờ anh chốt (QĐ648)
CC_BUOC = ("đọc kỹ năng {ten}", "đọc kỹ năng")   # K31 (có tên · không lấy được tên) – TAM P22-CHU – chờ anh chốt (QĐ648)
# A3: tham số chỉ là mã – a–z 0–9 nối bằng 01 dấu '-', tối đa 64 ký tự (K3 `maxLength`)
MA_CC_TOIDA = 64
_RE_MA_CC = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def khai_congcu() -> list[dict]:
    """K2, K3: `dynamicTools` của `thread/start` – 01 công cụ kiểu `function` (khuôn `DynamicToolFunctionSpec`
    rust-v0.172.0: name, description, inputSchema, deferLoading)."""
    return [{"type": "function", "name": CC_TEN, "description": CC_MOTA,
             "inputSchema": {"type": "object",
                             "properties": {"ma": {"type": "string", "maxLength": MA_CC_TOIDA, "description": CC_MOTA_MA}},
                             "required": ["ma"], "additionalProperties": False},
             "deferLoading": False}]


def ma_cong_cu(thamso) -> str | None:
    """A3 (1)–(2): `arguments` (JSON AI tự sinh – app-server không kiểm theo `inputSchema`) phải là object có ĐÚNG 01 khóa
    `ma` kiểu chữ, khớp luật mã, ≤ 64 ký tự → mã; mọi lệch → None. Không đọc đĩa, không ghép đường."""
    if not isinstance(thamso, dict) or list(thamso) != ["ma"]:
        return None
    ma = thamso["ma"]
    if not isinstance(ma, str) or len(ma) > MA_CC_TOIDA or not _RE_MA_CC.fullmatch(ma):
        return None
    return ma


def doc_cho_congcu(ma, thumuc: Path | None = None) -> dict:
    """A1, A3 (3), A4: đọc thân 01 kỹ năng cho công cụ K23. `ma` đã qua `ma_cong_cu` hoặc chuỗi thô (kiểm lại luật mã).
    So BẰNG với mã trong bảng tra chung `bang_tra` (kỹ năng: bản đang dùng, `trangthai = 'dung'`; T2-02: thêm phụ lục đang
    dùng, mã chuẩn hóa) – 0 ghép đường tệp từ chữ AI; kỹ năng 0 đọc tệp, phụ lục đọc đúng 01 tệp máy chủ giữ. Trả {ok: True,
    ma, phienban, ten, chu: K30 + thân} · {ok: False, loai: 'khong_co', chu: K26} (mã sai / ngừng / không có / lõi / quy
    tắc học – cùng 01 câu, A1) · {ok: False, loai: 'loi_doc', chu: K28} (đọc lỗi – không đưa đường tệp, câu lỗi máy)."""
    if not isinstance(ma, str) or len(ma) > MA_CC_TOIDA or not _RE_MA_CC.fullmatch(ma):
        return {"ok": False, "loai": "khong_co", "chu": CC_KHONG_CO}
    try:
        # T2-02 (PD37, CPO N-C2-1, CDA 15.7 (1a)): so BẰNG với khóa bảng tra chung (kỹ năng G13 đang dùng + phụ lục đang
        # dùng); phụ lục đọc ở đường máy chủ giữ trong bảng (liệt kê `Quytac_Chung_AI/*.md`, không `.ngung/`) – 0 ghép
        # đường từ chữ AI; lõi, bản nền quy tắc học, phụ lục ngừng không có trong bảng → K26
        d = next((x for x in bang_tra(thumuc, doc_than=False) if x["ma"] == ma), None)
        if d is not None and d["kieu"] == "phuluc":
            t = quytac.doc_phuluc(d["duong"])
            d = {**d, "ten": t["ten"], "noidung": t["than"]}
    except Exception:  # noqa: BLE001 - A4: AI chỉ nhận câu K28, chi tiết lỗi ghi nhật ký máy chủ
        log.warning("Chưa đọc được kỹ năng cho công cụ đọc kỹ năng", exc_info=True)
        return {"ok": False, "loai": "loi_doc", "chu": CC_LOI_DOC}
    if d is None:
        return {"ok": False, "loai": "khong_co", "chu": CC_KHONG_CO}
    dau = CC_DAU_THAN_PL if d["kieu"] == "phuluc" else CC_DAU_THAN
    return {"ok": True, "ma": d["ma"], "phienban": d["phienban"], "ten": d["ten"], "kieu": d["kieu"], "goc": d.get("goc"),
            "chu": dau.format(ma=d["ma"], ten=_ten_ai(d)) + "\n" + (d["noidung"] or "")}


# ================= 0.11.0 P11 – PD37 phụ lục tới AI như kỹ năng (T2-02 [DL]; QĐ617, QĐ640 (22), QĐ720 (1), (2);
# CPO N-C2-1; CDA phiếu 18 mục 15.7 (1a), (1b)) =================
# 01 bảng tra chung dựng mỗi lần dùng (đầu lượt: lời dặn, chép `_kynang/`, chọn chèn; mỗi lần AI gọi công cụ K23):
# phụ lục đang dùng (mã = stem chuẩn hóa) đứng trước kỹ năng G13 đang dùng; 01 không gian tên – không có 02 mục cùng mã.
# Luật A3 (`ma_cong_cu`, `_RE_MA_CC`) giữ nguyên: mã chuẩn hóa luôn khớp A3 hoặc phụ lục bị loại.
DS_TOIDA_MUC = 40       # K-a (QĐ724 cách (3); CPO QĐ723 tự áp 40 mục / 8.000 ký tự): dòng có tên + mô tả tối đa
DS_TOIDA_KYTU = 8_000   # K-a: cả danh sách trong phần cố định (gồm dòng đầu Q27)
_DA_BAO_LOAI: set = set()   # phụ lục đã ghi 01 dòng nhật ký "không vào bảng tra" (không ghi lại mỗi lần dựng)


def ma_chuan_hoa(stem) -> str | None:
    """CDA 15.7 (1a): stem tệp phụ lục → mã: chữ thường, `.` `_` → `-`, gộp `-` liền, bỏ `-` đầu / cuối; rỗng, dài hơn
    64 hoặc không khớp `_RE_MA_CC` → None."""
    if not isinstance(stem, str):
        return None
    ma = re.sub(r"-+", "-", stem.lower().replace(".", "-").replace("_", "-")).strip("-")
    return ma if ma and len(ma) <= MA_CC_TOIDA and _RE_MA_CC.fullmatch(ma) else None


def _bao_loai(thumuc, stem: str, ly_do: str) -> None:
    khoa = (str(quytac.goc(thumuc)), stem, ly_do)
    if khoa in _DA_BAO_LOAI:
        return
    _DA_BAO_LOAI.add(khoa)
    log.warning("Phụ lục %s không vào bảng tra kỹ năng: %s (tệp giữ nguyên)", stem, ly_do)


def bang_tra(thumuc: Path | None = None, doc_than: bool = True) -> list[dict]:
    """Bảng tra chung: [phụ lục đang dùng (theo tên tệp)] + [kỹ năng `ds_dung` (theo mã)]. Mỗi mục có `kieu`, `ma`, `ten`,
    `mota_khinao`, `noidung`, `phienban` như dòng G13; phụ lục thêm `goc` (stem), `duong` (đường máy chủ giữ), `phienban`
    None. Phụ lục có mã chuẩn hóa rỗng / dài quá, trùng mã 01 kỹ năng ở G13 (mọi trạng thái) hoặc trùng 01 phụ lục đang
    dùng khác → không vào bảng + 01 dòng nhật ký máy chủ. `doc_than` False: không mở tệp phụ lục (`ten`, `noidung` None) –
    công cụ K23 chỉ đọc đúng 01 tệp đã khớp mã."""
    kn = ds_dung(thumuc)
    cn = _mo(thumuc)
    try:
        ma_kn = {r[0] for r in cn.execute(f"SELECT DISTINCT ma FROM {BANG}")}
    finally:
        cn.close()
    pl = [(stem, p, ma_chuan_hoa(stem)) for stem, p in quytac.ds_phuluc_dung(thumuc)]
    dem: dict[str, int] = {}
    for _s, _p, ma in pl:
        if ma:
            dem[ma] = dem.get(ma, 0) + 1
    ra = []
    for stem, p, ma in pl:
        if ma is None:
            _bao_loai(thumuc, stem, "mã chuẩn hóa rỗng hoặc dài quá 64 ký tự")
            continue
        if ma in ma_kn:
            _bao_loai(thumuc, stem, f"mã chuẩn hóa {ma} trùng mã kỹ năng")
            continue
        if dem[ma] > 1:
            _bao_loai(thumuc, stem, f"mã chuẩn hóa {ma} trùng phụ lục khác")
            continue
        d = {"kieu": "phuluc", "ma": ma, "goc": stem, "duong": p, "ten": None, "mota_khinao": None, "noidung": None,
             "phienban": None}
        if doc_than:
            try:
                t = quytac.doc_phuluc(p)
            except (OSError, ValueError):
                log.warning("Chưa đọc được phụ lục %s cho bảng tra kỹ năng", stem, exc_info=True)
                continue
            d.update(ten=t["ten"], mota_khinao=quytac.gop_mota_khinao(t["mota"], t["khinao"]), noidung=t["than"])
        ra.append(d)
    return ra + [{**d, "kieu": "kynang"} for d in kn]


def ten_cho_buoc(thamso, thumuc: Path | None = None) -> str | None:
    """C3 (CDA CUA0-P22-KQ): tên hiện ở chữ bước K31 chỉ lấy từ G13 sau khi mã qua kiểm A3; không lấy chữ thô AI gửi.
    Không qua kiểm / không có / không có tên / lỗi đọc → None (chữ bước dùng vế dự phòng)."""
    ma = ma_cong_cu(thamso)
    if ma is None:
        return None
    try:
        d = next((x for x in bang_tra(thumuc, doc_than=False) if x["ma"] == ma), None)   # CDA 15.8 (2): qua bảng tra chung
        if d is not None and d["kieu"] == "phuluc":
            d = {**d, "ten": quytac.doc_phuluc(d["duong"])["ten"]}
    except Exception:  # noqa: BLE001 - chữ bước là phụ
        return None
    ten = " ".join(((d or {}).get("ten") or "").split())
    if ten and d["kieu"] == "phuluc":
        return _ten_ai(d)   # TẠM: K31 chưa có vế phụ lục (CDO) – tên "Phụ lục: {chủ đề}" (QĐ640 (22))
    return ten or None


# ================= 0.11.0 P12 – gợi ý sửa, bản đề xuất 30 phút, AI viết lại mô tả (T2-04 PD39, T2-05 PD40, T2-06 PD41) =========
# Phần khuôn / tệp tạm / so trước – sau ở `quytac.py` (P12); đây là phần cần G13, bảng mã, lượt AI, lưu bản qua `tai_len`.
def ma_chuan_dang_co(thumuc: Path | None = None) -> dict:
    """P12 D1 (CDA 15.8, CPO T2-04-D1): {kynang: {mã G13 – mọi bản, mọi trạng thái}, phuluc: {mã chuẩn hóa: tên tệp}} – phụ lục
    gồm cả `.ngung/` (bật lại thì không bị trùng giữa chừng)."""
    cn = _mo(thumuc)
    try:
        kn = {r[0] for r in cn.execute(f"SELECT DISTINCT ma FROM {BANG}")}
    finally:
        cn.close()
    pl = {}
    for t in quytac.ds_tep(thumuc):
        if t["kieu"] == "phuluc":
            c = ma_chuan_hoa(t["ma"])
            if c:
                pl.setdefault(c, t["ma"])
    return {"kynang": kn, "phuluc": pl}


def _bam_dang(kieu: str, ma: str, thumuc) -> str | None:
    """Băm bản đang dùng (so lúc duyệt – QĐ645 (14), cùng ý "so bản gốc" của CDA QD712-DL): kỹ năng = tên + mô tả + thân + bản
    G13; quy tắc = byte tệp đang lưu. Chưa có → None."""
    import hashlib
    if kieu == "kynang":
        d = ban_dang_dung(ma, thumuc)
        if not d:
            return None
        goc = json.dumps([d["phienban"], d["ten"], d["mota_khinao"], d["noidung"]], ensure_ascii=False)
        return hashlib.sha256(goc.encode("utf-8")).hexdigest()
    try:
        p = quytac.duong_hien(kieu, ma, thumuc)
    except ValueError:
        return None
    return hashlib.sha256(p.read_bytes()).hexdigest() if p else None


def _bo_none(loi: list) -> list:
    return [{k: v for k, v in x.items() if v is not None or k == "cach_sua"} for x in loi]


def tao_de_xuat(du_lieu, nguoi_id: str, kieu: str | None = None, ma: str | None = None, tach=None, thumuc: Path | None = None,
                bay: float | None = None) -> dict:
    """A43 (PD39, PD40): byte tệp sai khuôn (đã đọc TRỌN trong trần – A13 / A43 đọc theo khối, QĐ717) → bản đề xuất máy sửa (06
    loại + lựa chọn của Chủ: `kieu` loại tệp khi `ma` mới, `ma` "Dùng mã này", `tach` các mục tách ra phụ lục) ghi tệp tạm 30 phút.
    Trả dữ liệu xem trước (`quytac.xem_truoc` + `ma_dx`) · {loi, tach?, tu_dong?} khi không có gì để máy sửa / AI viết lại."""
    aibam.kiem(nguoi_id)
    try:
        chu = quytac.chuan_chu(du_lieu)
    except ValueError:
        return {"loi": quytac.cach_sua_som([{"dong": quytac.DAU_TEP, "ma_loi": "khong_doc_duoc",
                                             "chu": quytac.CHU_KHUON_TAM["khong_doc_duoc"]}])}
    ma_co, ma_chuan, chan, canh = ma_dang_co(thumuc), ma_chuan_dang_co(thumuc), quytac.muc_chan(thumuc), quytac.muc_canh_bao(thumuc)
    loi = quytac.kiem_khuon(chu, ma_co, chan, ma_chuan)
    gy = quytac.goi_y_sua(chu, loi, ma_co, ma_chuan, canh, chan)
    tu_choi = {"loi": _bo_none(gy["loi"]), **{k: gy[k] for k in ("tach", "tu_dong") if gy[k]}}
    if any(x["ma_loi"] in ("loi_vuot_chan", "tep_vuot_tran") for x in gy["loi"]):   # E2: gồm lỗi lộ ra sau khi máy đặt kieu
        return tu_choi   # QĐ717: vượt trần – không sửa, không tách
    r = quytac.ap_sua(chu, ma_co, ma_chuan, kieu, ma, chan)
    if tach:
        cho = {x["so"] for x in gy["tach"]} | {x["so"] for x in quytac.goi_y_sua(r["chu"], [], ma_co, ma_chuan, canh, chan)["tach"]}
        try:
            so = sorted({int(x) for x in tach})
            if not so or any(x not in cho for x in so):   # chỉ mục máy đã đưa ra cho Chủ chọn (CDA 15.7 (2); không Phần 1, 2, 6)
                raise ValueError("mục không tách được")
            tep = quytac.tach_phuluc(r["chu"], so, ma_co, ma_chuan, _pl_dang(thumuc))   # E3b: dùng lại phụ lục cùng thân
        except (TypeError, ValueError):
            return tu_choi
        for x in tep:
            if x["goc"] is not None:
                x["goc"] = chu
        da_sua = r["da_sua"] + ["tach"]
    else:
        con = quytac.kiem_khuon(r["chu"], ma_co, chan, ma_chuan)
        if not r["da_sua"] and not any(x["ma_loi"] in quytac.LOI_AI for x in con):
            return tu_choi
        t = quytac.doc_dau_tep(r["chu"])["truong"]
        tep = [{"kieu": (t.get("kieu") or ("",))[0], "ma": (t.get("ma") or ("",))[0], "goc": chu, "moi": r["chu"]}]
        da_sua = r["da_sua"]
    vuot = _vuot_sau_sua(tep, chan)
    if vuot:   # E2 (CDA SOAT-P12-KQ, phiếu 18 mục 15.10): bản đã sửa vượt trần theo LOẠI → như dừng sớm, 0 nút, KHÔNG ghi tệp
        return {"loi": _bo_none(quytac.cach_sua_som(vuot))}
    for x in tep:
        x["bam_dang"] = _bam_dang(x["kieu"], x["ma"], thumuc) if x["kieu"] in quytac.KIEU and x["ma"] else None
    ma_dx = quytac.luu_de_xuat(tep, nguoi_id, da_sua, thumuc, bay)
    return quytac.xem_truoc(quytac.doc_de_xuat(ma_dx, thumuc, bay), ma_co, ma_chuan, chan)


def _pl_dang(thumuc) -> list:
    """E3b: [(mã, chữ tệp)] phụ lục ĐANG DÙNG (không `.ngung/`) – để `quytac.tach_phuluc` dùng lại phụ lục cùng thân."""
    ra = []
    for t in quytac.ds_tep(thumuc):
        if t["kieu"] == "phuluc" and not t["ngung"]:
            try:
                ra.append((t["ma"], quytac.chuan_chu(t["duong"].read_bytes())))
            except (OSError, ValueError):
                continue
    return ra


def _vuot_sau_sua(tep: list, chan: int) -> list:
    """E2: trần xét theo LOẠI của bản đã sửa (kieu máy đặt / Chủ chọn / tách): thân kỹ năng, phụ lục, quy tắc học >
    `THAN_TOIDA` · lõi phần gửi > mức chặn · cả tệp > 02 × mức chặn (mọi loại – như trần đọc của A13 / A43, QĐ717). Trả các
    dòng lỗi vượt (rỗng = đạt)."""
    ra = []
    tran = quytac.HE_SO_TRAN_TEP * chan
    for x in tep:
        ds = [y for y in quytac.kiem_khuon(x["moi"], None, chan) if y["ma_loi"] in ("than_dai", "loi_vuot_chan", "tep_vuot_tran")]
        if len(x["moi"]) > tran and not any(y["ma_loi"] == "tep_vuot_tran" for y in ds):
            ds.append(quytac.loi_vuot_tran(quytac._so(len(x["moi"])), tran, x["moi"]))
        ra += ds
    return ra


def _doc_cua(ma_dx, nguoi_id: str, thumuc, bay) -> dict:
    d = quytac.doc_de_xuat(ma_dx, thumuc, bay, nguoi_id)   # T2-07 (c): so người tạo TRƯỚC khi xét hạn (người khác → 404, không xóa)
    if d is None or (not d.get("qua_han") and d.get("nguoi_id") != nguoi_id):
        return {"khong_co": True}
    return d


def xem_de_xuat(ma_dx, nguoi_id: str, thumuc: Path | None = None, bay: float | None = None) -> dict:
    """A44: dữ liệu xem trước · {khong_co} (404) · {qua_han} (410)."""
    d = _doc_cua(ma_dx, nguoi_id, thumuc, bay)
    if d.get("khong_co") or d.get("qua_han"):
        return d
    return quytac.xem_truoc(d, ma_dang_co(thumuc), ma_chuan_dang_co(thumuc), quytac.muc_chan(thumuc))


def bo_de_xuat(ma_dx, nguoi_id: str, thumuc: Path | None = None) -> dict:
    """A46 "Bỏ bản sửa": xóa tệp đề xuất. Không có / đã hết hạn → {khong_co}."""
    d = _doc_cua(ma_dx, nguoi_id, thumuc, None)
    if d.get("khong_co") or d.get("qua_han"):
        return {"khong_co": True}
    quytac.bo_de_xuat(ma_dx, thumuc)
    return {"bo": True}


def duyet_de_xuat(ma_dx, nguoi_id: str, thumuc: Path | None = None, bay: float | None = None) -> dict:
    """A45 "Duyệt và tải lên" (PD40): hạn theo `het_han` trong tệp (410); bản còn lỗi khuôn → {loi, dx} (422); bản đang dùng đổi
    sau lúc tạo đề xuất → {xung_dot} (409, câu (14)); chống bấm 02 lần (đổi tên tệp trước khi lưu); lưu từng tệp qua `tai_len`
    (G13 bản mới / tệp quy tắc + commit; F04 01 dòng / tệp, không có thân). Trả {ma, chu (18), nhac (14), tep: [{kieu, ma, ban,
    chu}]}."""
    aibam.kiem(nguoi_id)
    d = _doc_cua(ma_dx, nguoi_id, thumuc, bay)
    if d.get("khong_co") or d.get("qua_han"):
        return d
    ma_co, ma_chuan, chan = ma_dang_co(thumuc), ma_chuan_dang_co(thumuc), quytac.muc_chan(thumuc)
    xt = quytac.xem_truoc(d, ma_co, ma_chuan, chan)
    if not xt["duyet_duoc"]:
        return {"loi": next((x["loi"] for x in xt["tep"] if x["loi"]), []), "dx": xt}
    if any(_bam_dang(x["kieu"], x["ma"], thumuc) != x.get("bam_dang") for x in d["tep"]):
        return {"xung_dot": True}
    giu = quytac.giu_de_duyet(ma_dx, thumuc)
    if giu is None:
        return {"khong_co": True}
    ra, ten = [], []
    try:
        # E3 (CDA SOAT-P12-KQ, phiếu 18 mục 15.10): phụ lục trước, bộ quy tắc chung CUỐI – 01 tệp lưu lỗi thì dừng, lõi giữ bản
        # cũ (không cắt mục khỏi AI khi phụ lục chưa lưu được); trả các tệp đã lưu (`da_luu`)
        for x in sorted(d["tep"], key=lambda y: y["kieu"] == "quytac_chung"):
            kq = tai_len(x["moi"].encode("utf-8"), nguoi_id, thumuc)
            if "loi" in kq or "loi_git" in kq:
                return {**kq, "tep": ra, "da_luu": [{**y, "ten": t} for y, t in zip(ra, ten)]}   # PL05: tên để hiện "Phụ lục: {chủ đề}"
            ra.append({k: kq[k] for k in ("kieu", "ma", "ban", "chu")})
            ten.append((quytac.doc_dau_tep(x["moi"])["truong"].get("ten") or ("",))[0])
    finally:
        giu.unlink(missing_ok=True)
    return {"ma": ra[0]["ma"], "chu": ra[0]["chu"], "nhac": quytac.CHU_SUA["14"], "tep": ra}


def ai_viet_lai(ma_dx, nguoi_id: str, so: int = 0, thumuc: Path | None = None, bay: float | None = None) -> dict:
    """A47 "AI viết lại mô tả" (PD41; QĐ644 (3); CDA 15.7 (3)): 01 lượt `congai.goi(loai_viec="viecnen_chung", bo_kynang=True)`
    – không chọn / không chèn thân kỹ năng, không khai công cụ đọc kỹ năng, không chép `_kynang/`; phần cố định giữ nguyên. AI
    chỉ viết `ten`, `mota`, `khinao`; máy ghép + so băm vùng khóa (`quytac.ghep_ai`) – khác / sai khuôn → bỏ kết quả AI, giữ bản
    đề xuất cũ, `loi_ai` = câu QĐ645 (10). Trả {dx, loi_ai} · {khong_co} · {qua_han}."""
    aibam.kiem(nguoi_id)
    d = _doc_cua(ma_dx, nguoi_id, thumuc, bay)
    if d.get("khong_co") or d.get("qua_han"):
        return d
    if not isinstance(so, int) or not 0 <= so < len(d["tep"]):
        return {"khong_co": True}
    from maychu.hethong.mohinh import congai
    goc = d["tep"][so]["moi"]
    kq = congai.goi(quytac.cau_ai_viet(goc), loai_viec="viecnen_chung", nguoi_id=nguoi_id, thumuc=thumuc, bo_kynang=True)
    d = _doc_cua(ma_dx, nguoi_id, thumuc, bay)   # lượt AI có thể lâu: đọc lại (hết hạn / đã bỏ giữa chừng)
    if d.get("khong_co") or d.get("qua_han"):
        return d
    ma_co, ma_chuan, chan = ma_dang_co(thumuc), ma_chuan_dang_co(thumuc), quytac.muc_chan(thumuc)
    mdd = {**ma_co, **{y["ma"]: y["kieu"] for j, y in enumerate(d["tep"]) if j != so and y.get("ma")}}
    loi_ai = None
    if "loi" in kq:
        loi_ai = quytac.CHU_SUA["10"].replace("{lý do}", str(kq["loi"]))
    elif d["tep"][so]["moi"] != goc:
        loi_ai = quytac.CHU_SUA["10"].replace("{lý do}", quytac.CHU_SUA_TAM["ly_do_khuon"])
    else:
        try:
            d["tep"][so]["moi"] = quytac.ghep_ai(goc, kq.get("chu"), mdd, chan, ma_chuan)
            d["da_sua"] = list(d.get("da_sua") or []) + ["ai_viet_lai"]
            quytac.ghi_de_xuat(d, thumuc)
        except quytac.LoiDeXuat as e:
            loi_ai = quytac.CHU_SUA["10"].replace("{lý do}", str(e))
    return {"dx": quytac.xem_truoc(d, ma_co, ma_chuan, chan), "loi_ai": loi_ai}


# ---------------- 0.11.0 P21 T4-02 – đề xuất kỹ năng từ Trò chuyện (QĐ711 cách B, QĐ712; PD101, PD102; D5, D9) ----------------
HAN_DX_KN = 72 * 3600            # QĐ712: giữ tới khi bấm Lưu / Từ chối, tối đa 03 ngày (= `loidan.GIU_GIAY`, vòng dọn PD103)
NGUON_DX_KN = "trochuyen"        # CDA QD712-DL: `nguon_dx` của tệp đề xuất từ Trò chuyện ('man27' ở `quytac.NGUON_DX`)
KIEU_KN = "kynang"
LOI_KIEU_KHAC = "kieu_khong_phai_kynang"   # mã lỗi (không chữ – K14 chỉ đếm số lỗi; không có tệp nên không có danh sách lỗi)

# ---- 0.11.0 P21 T4-03 PD105 (a) – cảnh báo thân kỹ năng AI soạn (K16; QĐ711; D10) ----
# Phần lấy từ mã nguồn bên thứ ba (biểu thức dò đường tệp, thư mục kỹ năng / lệnh, tệp có đuôi chạy được + hàm liệt kê không trùng – sửa lại: tách 03 loại cảnh báo, danh sách đuôi theo PD105, thêm địa chỉ web và đường tuyệt đối kiểu Linux; giấy phép MIT, ghi ở tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): server/improvement_skill_patch.py commit 4f7eb280
DUOI_CHAY = ("py", "sh", "ps1", "exe", "bat", "cmd", "js")   # PD105 (a)
_WEB = re.compile(r"(?i)\b(?:https?://|www\.)[^\s`<>\"'()\[\]{}]+")
_DUONG = re.compile(
    r"(?<![\w/])(?:[A-Za-z]:[\\/][^\s`<>\"'()\[\]{}]+"
    r"|(?:\.{1,2}[\\/])*(?:\.claude[\\/]|\.agents[\\/])?(?:skills|agents|scripts|helpers|references|assets)[\\/][^\s`<>\"'()\[\]{}]+"
    r"|/(?:[\w.-]+/)+[\w.-]+)")
_TEP_CHAY = re.compile(r"(?i)(?<![\w.-])(?:[\w.-]+[\\/])*[\w.-]+\.(" + "|".join(DUOI_CHAY) + r")\b")
CANH_MAU_TOIDA = 5   # số mẫu giữ / loại (thẻ K16 hiện mẫu đầu; số đếm đủ)


def _ds_khong_trung(ds) -> list:
    ra = []
    for x in ds:
        x = x.rstrip(".,;:")
        if x and x not in ra:
            ra.append(x)
    return ra


def quet_than(than: str) -> list:
    """PD105 (a): [{loai, so, mau}] – 'duong_tep' (đường dẫn tệp / thư mục), 'tep_chay' (tệp đuôi chạy được – `mau` là đuôi),
    'dia_chi_web' (`mau` là tên miền). Dò chữ thận trọng (cảnh báo thừa an toàn hơn thiếu – D10), không chứng minh phụ thuộc."""
    chu = than or ""
    web = [m.group(0) for m in _WEB.finditer(chu)]
    con = _WEB.sub(" ", chu)   # địa chỉ web không tính là đường tệp / tệp chạy
    ra = []
    duong = _ds_khong_trung(m.group(0) for m in _DUONG.finditer(con))
    if duong:
        ra.append({"loai": "duong_tep", "so": len(duong), "mau": duong[:CANH_MAU_TOIDA]})
    duoi = _ds_khong_trung("." + m.group(1).lower() for m in _TEP_CHAY.finditer(con))
    if duoi:
        ra.append({"loai": "tep_chay", "so": len(duoi), "mau": duoi[:CANH_MAU_TOIDA]})
    mien = _ds_khong_trung(re.sub(r"(?i)^(?:https?://)?", "", x).split("/")[0].split("?")[0] for x in web)
    if mien:
        ra.append({"loai": "dia_chi_web", "so": len(mien), "mau": mien[:CANH_MAU_TOIDA]})
    return ra


def thumuc_dx_kynang(thumuc: Path | None = None) -> Path:
    from maychu.hethong.mohinh import loidan
    return loidan.thumuc_tam(thumuc) / loidan.DEXUAT_KYNANG


def _duong_dx_kn(ma_dx, thumuc) -> Path | None:
    if not isinstance(ma_dx, str) or not quytac._RE_MA_DX.fullmatch(ma_dx):   # mã ULID – 0 ghép đường từ chữ lạ
        return None
    return thumuc_dx_kynang(thumuc) / f"{ma_dx}.json"


def _bam(chu: str | None) -> str | None:
    return hashlib.sha256(chu.encode("utf-8")).hexdigest() if chu is not None else None


def _dien_tu_ban_dang(chu: str, dang: dict) -> tuple[str, list]:
    """D5 (b): nâng cấp – trường `ten` / `mota` / `khinao` AI bỏ trống (không có dòng hoặc dòng rỗng) → điền từ bản đang dùng,
    TRƯỚC khi kiểm khuôn. Trả (chữ, [trường đã điền])."""
    t = quytac.doc_dau_tep(chu)
    if not t["co_khoi"]:
        return chu, []
    mota, khinao = quytac.tach_mota_khinao(dang.get("mota_khinao"))
    co = {"ten": dang.get("ten") or "", "mota": mota, "khinao": khinao}
    da = []
    for ten in quytac.TRUONG_AI:
        if not (t["truong"].get(ten) or ("",))[0] and co[ten]:
            chu = quytac.dat_truong(chu, ten, co[ten])
            da.append(ten)
    return chu, da


def de_xuat_tu_trochuyen(khoi: str, nguoi_id: str, hoithoai_id: str | None = None, tin_id: str | None = None,
                         canh_bao: list | None = None, thumuc: Path | None = None, bay: float | None = None) -> dict:
    """PD101, PD102 (T4-02): khối `igm360-kynang` AI soạn (chữ đã bóc) → kiểm khuôn như "Tải tệp lên" (PD26) + áp ngay 06 loại
    máy tự sửa (D9 – `quytac.ap_sua`, khối không có `kieu` thì máy đặt `kynang`); `kieu` phải là `kynang` (loại khác → lỗi, KHÔNG
    ghi tệp); `ma` có bản đang dùng ở G13 → nâng cấp (`phienban` gốc + SHA-256 thân gốc, so lúc Lưu – QĐ712), không → tạo mới.
    Ghi `tam_luot/_dexuat_kynang/<ma_dx>.json` (600; `nguon_dx` 'trochuyen', `het_han` = tạo + 72 giờ). Lỗi khuôn còn lại vẫn ghi
    tệp kèm `loi` (thẻ hiện lỗi, nút Lưu tắt, Lưu → 422). 0 lệnh ghi G13, 0 dòng F04.
    Trả {ma_dx (None khi không ghi tệp), ma, ten, kieu_dx ('moi' / 'nangcap' / None), so_loi, loi, da_sua, canh_bao}."""
    chu = quytac.chuan_chu(khoi)
    ma_co, ma_chuan, chan = ma_dang_co(thumuc), ma_chuan_dang_co(thumuc), quytac.muc_chan(thumuc)
    t0 = quytac.doc_dau_tep(chu)["truong"]
    ma0 = (t0.get("ma") or ("",))[0]
    dang = ban_dang_dung(ma0, thumuc) if ma0 and ma_co.get(ma0) == KIEU_KN else None
    goc, dien = chu, []
    if dang:
        chu, dien = _dien_tu_ban_dang(chu, dang)
    r = quytac.ap_sua(chu, ma_co, ma_chuan, kieu=KIEU_KN, muc_chan=chan)   # D9: 06 loại máy tự sửa (không áp lựa chọn của Chủ)
    t = quytac.doc_dau_tep(r["chu"])["truong"]
    kieu, ma, ten = ((t.get(k) or ("",))[0] for k in ("kieu", "ma", "ten"))
    canh = list(canh_bao or []) + quet_than(quytac.doc_dau_tep(r["chu"]).get("than") or "")   # PD105 (b) nguồn + (a) thân
    if kieu != KIEU_KN:   # PD101 (c): chỉ nhận kỹ năng – loại khác (phụ lục, quy tắc…) không đề xuất, không tệp
        dong = (t.get("kieu") or ("", quytac.DAU_TEP))[1]
        loi = [{"dong": dong, "ma_loi": LOI_KIEU_KHAC}]
        return {"ma_dx": None, "ma": ma or None, "ten": ten or None, "kieu_dx": None, "so_loi": len(loi), "loi": loi,
                "da_sua": r["da_sua"], "canh_bao": canh}
    if dang is None:   # mã máy vừa sửa (thiếu mã → máy sinh) cũng có thể trùng 01 kỹ năng đang có
        dang = ban_dang_dung(ma, thumuc) if ma else None
    loi = quytac.kiem_khuon(r["chu"], ma_co, chan, ma_chuan)
    if loi:
        loi = _bo_none(quytac.goi_y_sua(r["chu"], loi, ma_co, ma_chuan, quytac.muc_canh_bao(thumuc), chan)["loi"])
    t_ = time.time() if bay is None else bay
    ma_dx = maso.tao(int(t_ * 1000))
    d = {"ma_dx": ma_dx, "nguon_dx": NGUON_DX_KN, "tao_luc": muigio.tu_so_giay(t_), "het_han": muigio.tu_so_giay(t_ + HAN_DX_KN),
         "nguoi_id": nguoi_id, "hoithoai_id": hoithoai_id, "tin_id": tin_id, "ma": ma, "ten": ten,
         "kieu_dx": "nangcap" if dang else "moi", "phienban_goc": dang["phienban"] if dang else None,
         "bam_goc": _bam(dang["noidung"]) if dang else None, "goc": goc, "chu": r["chu"], "da_sua": r["da_sua"],
         "dien_tu_ban_dang": dien, "loi": loi, "canh_bao": canh}
    quytac._ghi_json(thumuc_dx_kynang(thumuc) / f"{ma_dx}.json", d)
    return {"ma_dx": ma_dx, "ma": ma, "ten": ten, "kieu_dx": d["kieu_dx"], "so_loi": len(loi), "loi": loi,
            "da_sua": r["da_sua"], "canh_bao": canh}


def doc_dx_kynang(ma_dx, thumuc: Path | None = None, bay: float | None = None, nguoi_id: str | None = None) -> dict | None:
    """PD102: đề xuất còn hạn (theo `het_han` TRONG TỆP – khởi động lại / cập nhật vẫn đúng) · {qua_han: True} (quá hạn → xóa
    tệp) · None (mã sai / không có / tệp hỏng / không phải tệp 'trochuyen' / người khác – người khác không xóa tệp)."""
    p = _duong_dx_kn(ma_dx, thumuc)
    if p is None or p.is_symlink() or not p.is_file():
        return None
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(d, dict) or d.get("nguon_dx") != NGUON_DX_KN:
        return None
    if nguoi_id is not None and d.get("nguoi_id") != nguoi_id:
        return None
    if quytac._qua_han(d, bay):
        p.unlink(missing_ok=True)
        return {"qua_han": True}
    return d


# ---------------- 0.11.0 P21 T4-04, T4-05 – xem / Lưu / Từ chối đề xuất từ Trò chuyện (PD106–PD108, PD115; A40–A42) ----------------
# TAM P21-CHU – chờ anh chốt (QĐ648): chữ CDO Danhsach_Chu_Tam_0110 mục 1g cột A (bỏ dấu đậm của bản vẽ – giao diện tự tô)
CHU_P21 = {
    "K10": "Đã lưu kỹ năng {tên} – bản {n}. AI dùng từ lượt sau.",   # TAM P21-CHU
    "K12": "Đề xuất đã hết hạn (quá 03 ngày) và đã xóa · nhờ AI soạn lại nếu vẫn cần.",   # TAM P21-CHU
    "K13": "Chưa lưu: kỹ năng {tên} đã có bản {n} mới hơn từ lúc AI soạn · nhờ AI soạn lại trên bản đang dùng.",   # TAM P21-CHU
    "K17": "Chỉ tài khoản Chủ lưu kỹ năng.",   # TAM P21-CHU
    "K18": "Đề xuất này không còn (đã lưu, đã từ chối hoặc đã xóa) · tải lại cuộc trò chuyện để xem trạng thái mới.",   # TAM P21-CHU
}
DUOI_GIU = ".dang_luu"   # chống bấm 02 lần: tệp đề xuất đổi tên (os.replace – nguyên tử) trước khi ghi G13 / xóa
# N-C4b-5 (CDA phiếu 18 mục 16.8 cách A; CPO N-C4b-5-CHOT): tệp dấu kết quả `<ma_dx>.ket.json` – G13 (Viecnen), F04 (Nhatky),
# H08 (Bot) ở 03 tệp cơ sở dữ liệu, không ghi được trong 01 giao dịch → dấu ghi NGAY sau G13 / sau khi giữ tệp, TRƯỚC F04 và H08;
# ghi tin kết quả xong mới xóa. Còn dấu mà chưa có tin kết quả → đường đọc ghi bù (`trochuyen.bu_ket_dxk`). 0 bảng, 0 cột.
DUOI_KET = ".ket.json"


def _duong_dau_ket(ma_dx, thumuc) -> Path | None:
    if not isinstance(ma_dx, str) or not quytac._RE_MA_DX.fullmatch(ma_dx):   # tên chỉ ghép từ mã đã qua `_RE_MA_DX`
        return None
    return thumuc_dx_kynang(thumuc) / f"{ma_dx}{DUOI_KET}"


def _ghi_dau_ket(d: dict, ket: str, ban: int | None, thumuc) -> None:
    """Ghi tệp dấu (600, `quytac._ghi_json` – tệp tạm rồi đổi tên). Lỗi ghi → chỉ ghi log (kỹ năng đã lưu là sự thật, không
    trả lỗi cho người dùng; vẫn thử ghi tin kết quả ngay sau)."""
    p = _duong_dau_ket(d.get("ma_dx"), thumuc)
    if p is None:
        return
    try:
        quytac._ghi_json(p, {"ma_dx": d["ma_dx"], "ket": ket, "ma": d.get("ma"),
                             "phienban": int(ban) if ban is not None else None,
                             "luc": muigio.tu_so_giay(time.time()), "hoithoai_id": d.get("hoithoai_id")})
    except Exception:  # noqa: BLE001
        log.warning("Chưa ghi được tệp dấu kết quả đề xuất kỹ năng", exc_info=True)


def doc_dau_ket(ma_dx, thumuc: Path | None = None) -> dict | None:
    """Tệp dấu kết quả của `ma_dx` (chỉ đọc): {ma_dx, ket 'luu' | 'tuchoi', ma, phienban, luc, hoithoai_id} · None (không có,
    liên kết mềm, hỏng, sai mã / sai loại kết quả, thiếu `hoithoai_id`)."""
    p = _duong_dau_ket(ma_dx, thumuc)
    if p is None or p.is_symlink() or not p.is_file():
        return None
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(d, dict) or d.get("ma_dx") != ma_dx or d.get("ket") not in ("luu", "tuchoi"):
        return None
    if not isinstance(d.get("hoithoai_id"), str) or not d["hoithoai_id"]:   # N-C4c-2 (CDA 16.9): thiếu cuộc → không ghi bù được
        return None                                                          # → coi hỏng (dọn xóa theo giờ sửa, không giữ mãi)
    return d


def xoa_dau_ket(ma_dx, thumuc: Path | None = None) -> None:
    p = _duong_dau_ket(ma_dx, thumuc)
    if p is not None:
        try:
            p.unlink(missing_ok=True)
        except OSError:   # Windows giữ tệp – lần đọc sau thấy đã có tin kết quả thì xóa lại (G03)
            pass


def _ket_va_tin(d: dict, ket: str, ban: int | None, f04: tuple, nguoidung_id: str, thumuc) -> dict | None:
    """Sau G13 / sau khi giữ tệp: tệp dấu → F04 → H08 → xóa tệp dấu. F04 / H08 lỗi → ghi log, giữ tệp dấu, trả None (không ném
    lỗi – N-C4b-5, CDA 16.8 (1))."""
    from maychu.hethong.mohinh import trochuyen
    _ghi_dau_ket(d, ket, ban, thumuc)
    if f04:
        try:
            nhatky.ghi("kynang", f04[0], f04[1], nguoi_id=nguoidung_id, thumuc=thumuc)
        except Exception:  # noqa: BLE001
            log.warning("Chưa ghi được nhật ký thao tác kết quả đề xuất kỹ năng", exc_info=True)
    try:
        tin = trochuyen.ghi_ket_dxk(d, ket, ban, thumuc)
    except Exception:  # noqa: BLE001
        log.warning("Chưa ghi được tin kết quả đề xuất kỹ năng – giữ tệp dấu, lần đọc sau ghi bù", exc_info=True)
        return None
    xoa_dau_ket(d.get("ma_dx"), thumuc)
    return tin


def dx_con_han(ma_dx, thumuc: Path | None = None, bay: float | None = None) -> bool:
    """T4-07 (K22): đề xuất còn chờ – tệp còn, đúng loại, chưa quá `het_han` (hoặc đang có lần Lưu giữ tệp). Chỉ đọc, KHÔNG xóa
    tệp (đường lịch sử gửi AI không có tác dụng phụ trên đĩa). N-C4b-5: có tệp dấu kết quả → False (đã xử lý)."""
    p = _duong_dx_kn(ma_dx, thumuc)
    if p is None:
        return False
    if doc_dau_ket(ma_dx, thumuc) is not None:
        return False
    if p.with_name(p.name + DUOI_GIU).exists():
        return True
    try:
        d = json.loads(p.read_text(encoding="utf-8")) if p.is_file() and not p.is_symlink() else None
    except (OSError, ValueError):
        return False
    return isinstance(d, dict) and d.get("nguon_dx") == NGUON_DX_KN and not quytac._qua_han(d, bay)


def _chu_k13(dang: dict | None, ten: str) -> str:
    return CHU_P21["K13"].format(tên=(dang or {}).get("ten") or ten, n=(dang or {}).get("phienban") or 0)


def _dx_da_het(ma_dx: str, nguoidung_id: str, thumuc) -> dict:
    """Tệp đề xuất không còn: tin đề xuất của mã này nằm trong cuộc của người này mà CHƯA có tin kết quả → đã hết hạn và bị
    PD21 dọn (410 – PD115 (2)); đã lưu / đã từ chối / không phải cuộc của mình / mã sai → không có (404).
    CPO SOAT-C4b-CHOT (N-C4b-4): tìm tin theo khóa `loai` (02 loại P21, như N-D12-1) rồi so `ma_dx` sau khi đọc JSON – không dò
    mã đề xuất bằng LIKE trên chữ."""
    from maychu.hethong.mohinh import trochuyen
    cn = ketnoi.mo("Bot", thumuc)
    try:
        ds = cn.execute("SELECT t.phu_json FROM tinnhan t JOIN hoithoai h ON h.id = t.hoithoai_id WHERE h.nguoidung_id = ?"
                        " AND (h.trangthai IS NULL OR h.trangthai != 'daxoa')"   # T5-04 (CDA 16.1 (d)): cuộc 'daxoa' → 404, không 410
                        " AND t.vai = 'hethong' AND (t.phu_json LIKE ? OR t.phu_json LIKE ?)",
                        (nguoidung_id, '%"loai": "' + trochuyen.PHU_DXK + '"%',
                         '%"loai": "' + trochuyen.PHU_KET_DXK + '"%')).fetchall()
    finally:
        cn.close()
    phu = [p for p in (trochuyen._doc_phu(r[0]) for r in ds) if isinstance(p, dict) and p.get("ma_dx") == ma_dx]
    loai = {p.get("loai") for p in phu}
    if trochuyen.PHU_DXK in loai and trochuyen.PHU_KET_DXK not in loai:
        return {"qua_han": True}
    return {"khong_co": True}


def _doc_dx_cuoc(ma_dx, nguoidung_id: str, thumuc, bay) -> dict:
    """Đề xuất của 01 cuộc mà người này là chủ cuộc (`trochuyen._cua`): người khác / mã sai → {khong_co} (404, không lộ có tồn
    tại, không xóa tệp); N-C4a-4: hạn `het_han` xét NGAY sau khi xác định đúng cuộc, TRƯỚC mọi bước khác → {qua_han} (410, xóa
    tệp); đang có lần Lưu khác giữ tệp → {khong_co}. N-C4b-5: có tệp dấu kết quả (đã lưu / đã từ chối mà tin kết quả chưa ghi
    được) → ghi bù tin kết quả rồi {khong_co} (404 K18 như mọi đề xuất đã xử lý – CDA 16.8 (2), (4); không 410)."""
    from maychu.hethong.mohinh import trochuyen
    p = _duong_dx_kn(ma_dx, thumuc)
    if p is None:
        return {"khong_co": True}
    dau = doc_dau_ket(ma_dx, thumuc)
    if dau is not None:
        cn = ketnoi.mo("Bot", thumuc)
        try:
            cua = trochuyen._cua_dung(cn, dau.get("hoithoai_id") or "", nguoidung_id)
        finally:
            cn.close()
        if cua:   # cuộc của người khác: không ghi bù hộ (không lộ có tồn tại) – vẫn 404
            trochuyen.bu_ket_dxk(ma_dx, thumuc, dau)
        return {"khong_co": True}
    if p.with_name(p.name + DUOI_GIU).exists():
        return {"khong_co": True}
    d = None
    if not p.is_symlink() and p.is_file():
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            d = None
    if not isinstance(d, dict) or d.get("nguon_dx") != NGUON_DX_KN:
        return _dx_da_het(ma_dx, nguoidung_id, thumuc)
    cn = ketnoi.mo("Bot", thumuc)
    try:
        cua = trochuyen._cua_dung(cn, d.get("hoithoai_id") or "", nguoidung_id)   # T5-04 (CDA 16.1 (d)): cuộc 'daxoa' → 404
    finally:
        cn.close()
    if not cua:
        return {"khong_co": True}
    if quytac._qua_han(d, bay):
        p.unlink(missing_ok=True)
        return {"qua_han": True}
    return d


def _giu_dx(ma_dx, thumuc) -> Path | None:
    p = _duong_dx_kn(ma_dx, thumuc)
    if p is None:
        return None
    giu = p.with_name(p.name + DUOI_GIU)
    try:
        os.replace(p, giu)
    except OSError:
        return None
    return giu


def _xung_dot(d: dict, dang: dict | None) -> bool:
    """QĐ712 (so băm gốc): nâng cấp – bản đang dùng phải đúng bản + đúng thân lúc AI soạn; tạo mới – mã chưa có bản đang dùng."""
    if d.get("kieu_dx") == "nangcap":
        return not dang or dang["phienban"] != d.get("phienban_goc") or _bam(dang["noidung"]) != d.get("bam_goc")
    return dang is not None


def xem_de_xuat_trochuyen(ma_dx, nguoidung_id: str, thumuc: Path | None = None, bay: float | None = None) -> dict:
    """A40 (PD110, T4-05 PD107): {ma_dx, ma, kieu_dx, ten, mota, khinao, than (tạo mới) | so + than_giu (nâng cấp – hàng trước
    / sau của PD40 `quytac.xem_truoc`, giao diện thoát chữ rồi mới bọc ins / del), loi (kiểm lại, kèm cách sửa), duyet_duoc,
    da_sua, canh_bao, het_han, phienban_goc, trangthai 'cho'} · {khong_co} · {qua_han}."""
    d = _doc_dx_cuoc(ma_dx, nguoidung_id, thumuc, bay)
    if d.get("khong_co") or d.get("qua_han"):
        return d
    t = quytac.doc_dau_tep(d["chu"])
    truong = {k: (t["truong"].get(k) or ("",))[0] for k in ("ma", "ten", "mota", "khinao")}
    goc = None
    if d.get("kieu_dx") == "nangcap" and d.get("ma"):
        tep = tep_dang_dung(d["ma"], thumuc)
        goc = tep[1].decode("utf-8") if tep else None
    ma_co, ma_chuan, chan = ma_dang_co(thumuc), ma_chuan_dang_co(thumuc), quytac.muc_chan(thumuc)
    xt = quytac.xem_truoc({"ma_dx": d["ma_dx"], "het_han": d["het_han"],
                           "tep": [{"kieu": KIEU_KN, "ma": d.get("ma"), "goc": goc, "moi": d["chu"]}]}, ma_co, ma_chuan, chan,
                          tach_khoi=True)   # T4-05 PD107: dòng đổi không liền nhau → khối riêng
    ra = {"ma_dx": d["ma_dx"], **truong, "kieu_dx": d.get("kieu_dx"), "het_han": d["het_han"], "trangthai": "cho",
          "phienban_goc": d.get("phienban_goc"), "da_sua": d.get("da_sua") or [], "dien_tu_ban_dang": d.get("dien_tu_ban_dang") or [],
          "canh_bao": d.get("canh_bao") or [], "loi": _bo_none(xt["tep"][0]["loi"]), "duyet_duoc": xt["duyet_duoc"]}
    if goc is None:
        ra["than"] = t["than"]
    else:
        ra["so"], ra["than_giu"] = xt["tep"][0]["hang"], xt["than_giu"]
    return ra


def luu_de_xuat_trochuyen(ma_dx, nguoidung_id: str, thumuc: Path | None = None, bay: float | None = None) -> dict:
    """A41 "Lưu kỹ năng" (PD106; QĐ711 (1), QĐ712, QĐ641 (17), QĐ645 (14); D1, D6; N-C4a-4). Quyền Chủ xét ở đường gọi (PD22).
    Thứ tự: hạn (410) → kiểm khuôn lại (422 `loi`) → xung đột bản đang dùng (409 `xung_dot` + K13) → giữ tệp (os.replace; lần
    bấm sau → 404) → G13 (`nguon` 'vietmoi' / 'caitien'; trùng bản đang dùng → 0 bản mới) → tệp dấu (N-C4b-5) → F04 → tin kết quả ghi THÊM.
    Trả {ma, ban, chu (K10 / QĐ641 (17)), nhac (QĐ645 (14)), tin, khong_doi?}."""
    aibam.kiem(nguoidung_id)
    d = _doc_dx_cuoc(ma_dx, nguoidung_id, thumuc, bay)
    if d.get("khong_co") or d.get("qua_han"):
        return d
    ma_co, ma_chuan, chan = ma_dang_co(thumuc), ma_chuan_dang_co(thumuc), quytac.muc_chan(thumuc)
    loi = quytac.kiem_khuon(d["chu"], ma_co, chan, ma_chuan)
    if loi:
        return {"loi": _bo_none(quytac.goi_y_sua(d["chu"], loi, ma_co, ma_chuan, quytac.muc_canh_bao(thumuc), chan)["loi"])}
    t = quytac.doc_dau_tep(d["chu"])
    ma, ten = t["truong"]["ma"][0], t["truong"]["ten"][0]
    # CPO C4B-GOC-CHOT (CDA C4B-GOC; lỗi GitHub run 46412788656): KHÔNG xét xung đột ngoài khóa. Giữ tệp đề xuất TRƯỚC (lần bấm
    # khác đã lấy → 404), rồi mới xét xung đột TRONG khóa – 01 đường duy nhất (N-C4b-1). Trước đây lần bấm 02 đọc đề xuất xong,
    # lần bấm 01 tạo kỹ năng, lần bấm 02 xét sớm thấy mã đã có → 409 sai (đáng là 404)
    giu = _giu_dx(ma_dx, thumuc)
    if giu is None:
        return {"khong_co": True}
    p = giu.with_name(giu.name[:-len(DUOI_GIU)])
    try:
        with bonao.KHOA_GIT:   # cùng khóa với "Tải tệp lên" (kiểm mã + ghi trong 01 khóa)
            # CDA N-C4b-1 (phiếu 18 mục 16.5): đọc bản đang dùng + xét xung đột TRONG khóa – "Tải tệp lên" chen vào không bị
            # Lưu ghi đè (QĐ712)
            dang = ban_dang_dung(ma, thumuc)
            if _xung_dot(d, dang):
                os.replace(giu, p)   # trả tệp đề xuất về tên cũ: đề xuất còn, thẻ vẫn chờ
                return {"xung_dot": True, "chu": _chu_k13(dang, ten)}
            kq = _tai_kynang(ma, ten, t, nguoidung_id, thumuc, nguon="caitien" if dang else "vietmoi")
            # N-C4b-5 (CDA 16.8 (1)): tệp dấu ghi NGAY sau G13, còn trong khóa, TRƯỚC F04 / H08 (máy tắt giữa chừng vẫn còn dấu)
            _ghi_dau_ket(d, "luu", kq["ban"], thumuc)
    except BaseException:
        try:   # ghi G13 lỗi → trả tệp đề xuất về (không mất đề xuất, bấm lại được)
            os.replace(giu, p)
        except OSError:
            pass
        raise
    try:   # tệp `.dang_luu` giữ tới khi đã ghi tin kết quả: lần bấm khác trong khe này ra 404 (không 410 – tin kết quả chưa có)
        # F04 / H08 lỗi → 200 + K10, `tin` null, giữ tệp dấu (lần đọc sau ghi bù) – N-C4b-5
        tin = _ket_va_tin(d, "luu", kq["ban"], () if kq["khong_doi"] else ("luu_tu_trochuyen", f"{ma}@{kq['ban']}"),
                          nguoidung_id, thumuc)
    finally:
        giu.unlink(missing_ok=True)
    chu = (CHU["khong_doi"].format(ten=ten_hien(KIEU_KN, ten, ma), n=kq["ban"]) if kq["khong_doi"]
           else CHU_P21["K10"].format(tên=ten_hien(KIEU_KN, ten, ma), n=kq["ban"]))
    ra = {"ma": ma, "ban": kq["ban"], "chu": chu, "nhac": quytac.CHU_SUA["14"], "tin": tin}
    if kq["khong_doi"]:
        ra["khong_doi"] = True
    return ra


def _ban_giu(d: dict, thumuc) -> int | None:
    """CPO KT-C4C-01 (QA 30/11 23:05; D7): bản đang dùng của kỹ năng lúc Từ chối (nâng cấp: "giữ bản {n}" – K11) ghi vào tin
    kết quả để đọc lại cuộc vẫn đúng số; tạo mới chưa có bản → None (K11b)."""
    try:   # CDA N-KT1 (phiếu 18 mục 16.12): chạy TRƯỚC tệp dấu, trong khe `.dang_luu` – đọc G13 lỗi không được làm hỏng Từ chối
        dang = ban_dang_dung(d["ma"], thumuc) if d.get("ma") else None
    except Exception:  # noqa: BLE001
        log.warning("Chưa đọc được bản đang dùng khi Từ chối đề xuất kỹ năng – tin kết quả không ghi số bản", exc_info=True)
        return None
    return dang["phienban"] if dang else None


def tuchoi_de_xuat_trochuyen(ma_dx, nguoidung_id: str, thumuc: Path | None = None, bay: float | None = None) -> dict:
    """A42 "Từ chối" (PD108): xóa tệp đề xuất, tin kết quả 'tuchoi', F04 `tuchoi_tu_trochuyen` '<ma>'; 0 đổi G13. Trả {tin} ·
    {khong_co} · {qua_han}."""
    aibam.kiem(nguoidung_id)
    d = _doc_dx_cuoc(ma_dx, nguoidung_id, thumuc, bay)
    if d.get("khong_co") or d.get("qua_han"):
        return d
    giu = _giu_dx(ma_dx, thumuc)
    if giu is None:
        return {"khong_co": True}
    try:   # như Lưu: giữ `.dang_luu` tới khi đã ghi tin kết quả (lần bấm khác trong khe → 404, không 410)
        # N-C4b-5: tệp dấu 'tuchoi' sau khi giữ tệp, trước F04 / H08; lỗi → {tin: None}, giữ tệp dấu
        return {"tin": _ket_va_tin(d, "tuchoi", _ban_giu(d, thumuc), ("tuchoi_tu_trochuyen", str(d.get("ma") or "-")),
                                     nguoidung_id, thumuc)}
    finally:
        giu.unlink(missing_ok=True)
