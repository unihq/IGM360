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
import logging
from datetime import datetime
from pathlib import Path

from maychu.dulieu import aibam, bonao, ketnoi, muigio, phienban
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
    "tai_xong": "Đã tải lên {ten} – bản {n}. AI dùng từ lượt sau.",              # (18)
}
# TẠM – chưa có ở QĐ (P7): câu báo của đường gọi màn 27
CHU_TAM = {
    "khong_co": "Không có kỹ năng, quy tắc này",
    "khong_co_ban": "Không có bản này",
    "ban_dang_dung": "Bản này đang dùng",
    "khong_ngung": "Bộ quy tắc chung và bản nền quy tắc học không có Ngừng",
    "thieu_git": "Máy chủ chưa lưu được tệp quy tắc (thiếu git hoặc kho lỗi). Bản đang dùng giữ nguyên.",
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


def dem_dung(thumuc: Path | None = None) -> dict:
    """PD33 (CDA SOAT-PD-0110c-CDA, câu đã xác nhận): {ma: (lan_gannhat, so_lan)} từ F04 – nguồn duy nhất."""
    cn = ketnoi.mo("Nhatky", thumuc)
    try:
        return {r[0]: (r[1], r[2]) for r in cn.execute(
            "SELECT substr(thamso_tomtat, 1, instr(thamso_tomtat, '@') - 1) AS ma, MAX(luc) AS lan_gannhat,"
            " COUNT(*) AS so_lan FROM nhatky_thaotac WHERE congcu = 'kynang' AND lenhcon = 'dung'"
            " AND instr(thamso_tomtat, '@') > 1 GROUP BY ma")}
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
    dung = dem_dung(thumuc)
    qt = []
    for t in quytac.ds_tep(thumuc):
        ds = quytac.cac_ban(t["khoa"], thumuc)
        dong = {"kieu": t["kieu"], "ma": t["ma"], "ten": t["ten"], "ban": ds[-1]["ban"] if ds else None,
                "luc": _gio(ds[-1]["luc"]) if ds else None, "trangthai": "ngung" if t["ngung"] else "dung",
                "so_lan_dung": dung.get(t["ma"], (None, 0))[1], "lan_gannhat": dung.get(t["ma"], (None, 0))[0]}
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
    lan, so = dem_dung(thumuc).get(ma, (None, 0))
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
        loi = quytac.kiem_khuon(chu, ma_dang_co(thumuc))
        if loi:
            return {"loi": loi}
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
    ra = {"kieu": kieu, "ma": ma, "ban": kq["ban"], "chu": mau.format(ten=ten, n=kq["ban"])}
    if kq["khong_doi"]:
        ra["khong_doi"] = True
    return ra


def _tai_kynang(ma: str, ten: str, t: dict, nguoi_id: str, thumuc) -> dict:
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
            ban = _them_ban(cn, ma, dang, {"ten": ten, "mota_khinao": mk, "noidung": noidung, "nguon": NGUON_TAI_LEN},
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
