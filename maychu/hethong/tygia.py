"""Tỷ giá – màn 07 và lịch lấy Vietcombank (0.12.6 T126-03).

Căn cứ: QĐ50 (tỷ giá quản trị tháng anh nhập tay, khóa khi chốt kỳ), QĐ66 dòng 14, QĐ93 (lấy Vietcombank 09:00, giờ đổi ở
lịch màn 12), QĐ122 (tỷ giá USD cho tiền AI), QĐ868 C (sửa tỷ giá ngày bị chặn khi kỳ đã khóa sổ); phiếu tác động 25 D5, D6,
S4, S6.

- Địa chỉ Vietcombank cố định trong mã (S4): không nhận địa chỉ từ chữ người dùng / AI. Hạn chờ 20 giây, trần cỡ phản hồi
  512 KB, không nhận DOCTYPE / ENTITY. Nguồn chỉ cho 01 lần gọi / 05 phút → lần gọi cách nhau ≥ 05 phút.
- Cặp MYR/VND, USD/VND; Transfer → `mua_chuyenkhoan`, Sell → `ban`; giá "-" bỏ; đổi số bằng Decimal × 1.000.000, làm tròn
  ROUND_HALF_UP (không dùng số thực). `ngay` = ngày trên bảng Vietcombank.
- Gọi lại trong ngày không thêm dòng (S6): đã có (cặp, loại, ngày) thì bỏ qua; dòng "giá cũ" thì thay bằng giá thật + C20.
- Tới giờ "Báo chưa lấy được tỷ giá" (mặc định 09:30) chưa có giá hôm nay → ghi giá gần nhất `la_giacu` = 1, `ngay_giagoc`.
- Nhập tay / sửa: dòng đã có → sửa + 01 dòng C20 (sửa giá thật bắt buộc `lydo`, thiếu → 422 `thieu_lydo`; thay giá cũ thì
  không cần); kỳ đã khóa sổ (C21 `dachot`) → `da_khoaso`. Không tính lại số đã quy đổi
  ở bản này (QĐ868 – phần tính lại ở 0.12.8).
- Không gửi tin bot, không thêm loại chuông (D6 – tin bot ở 0.13.0).
- "Số lạ" (phiếu tác động 25 mục 14.4; QĐ877): chữ giá chỉ nhận 02 dạng, kiểm trên chữ gốc – kiểu Vietcombank "6,326.47"
  hoặc không ngăn nhóm "6326.47"; ≤ 0 hoặc > 10 triệu là số lạ. Giá lệch quá thông số "Ngưỡng lệch tỷ giá" (Cài đặt,
  `nguong_lech_tygia`) so với giá gần nhất theo ngày cùng (cặp, loại), nguồn nào cũng tính: Vietcombank bỏ ô đó, lần lấy
  "lỗi" kèm (cặp, loại, chữ gốc); nhập tay → 422 `gia_lech`, gửi lại kèm `xacnhan_lech` + lý do thì ghi (C20 có lý do).
  Chưa có giá cùng (cặp, loại) thì bỏ bước so.
"""
import re
import sqlite3
import threading
import time
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta
from decimal import ROUND_CEILING, ROUND_HALF_UP, Decimal, InvalidOperation

from maychu.dulieu import dsmorong, ketnoi, maso, muigio, phienban
from maychu.hethong.caidat import thongso

URL_VCB = "https://portal.vietcombank.com.vn/Usercontrols/TVPortal.TyGia/pXML.aspx"
HAN_CHO_GIAY = 20
CO_TOIDA = 512 * 1024
CACH_GIAY = 300                 # nguồn: "Only one request every 5 minutes"
CAP = {"USD": "USD/VND", "MYR": "MYR/VND"}
CAC_CAP = tuple(CAP.values())
LOAI_VCB = {"Transfer": "mua_chuyenkhoan", "Sell": "ban"}
NHAN = Decimal(1_000_000)
GIA_TOIDA = Decimal(10_000_000)  # 01 đơn vị ngoại tệ ≤ 10 triệu đồng: chặn gõ nhầm (thông số kỹ thuật CTO)
# 02 dạng chữ giá nhận được (phiếu 25 mục 14.4 dòng 1): kiểu Vietcombank – phẩy ngăn nhóm 03 số, chấm ngăn phần lẻ; không ngăn nhóm
DANG_VCB = re.compile(r"[0-9]{1,3}(,[0-9]{3})+(\.[0-9]{1,6})?")   # chỉ chữ số 0–9 (CDA SOLA-UNICODE)
DANG_TRON = re.compile(r"[0-9]{1,12}(\.[0-9]{1,6})?")   # lưu × 1.000.000: tối đa 06 số lẻ (CDA SOAT-T126-03 (a))
TS_NGUONG = "nguong_lech_tygia"
LICH_LAY, LICH_BAO = "lay_tygia_vcb", "bao_chua_lay_tygia"
GIOI_TOIDA = 100


class LoiTyGia(Exception):
    def __init__(self, ma: str, http: int, **them):
        super().__init__(ma)
        self.ma, self.http, self.them = ma, http, them


def _mo(thumuc=None):
    return ketnoi.mo("Dulieu_Chinh", thumuc)


# ---------- đọc phản hồi Vietcombank ----------

def doi_so(chu) -> int | None:
    """Chữ số kiểu VCB ("6,191.69") hoặc người nhập ("5480.25") → số nguyên × 1.000.000; "-", trống, số lạ → None."""
    if not isinstance(chu, str):
        return None
    chu = chu.strip()
    if DANG_VCB.fullmatch(chu):   # kiểm trên chữ gốc, rồi mới bỏ phẩy ngăn nhóm (phiếu 25 mục 14.4: "6.326,47" là số lạ)
        chu = chu.replace(",", "")
    elif not DANG_TRON.fullmatch(chu):
        return None
    try:
        d = Decimal(chu)
    except InvalidOperation:
        return None
    if d <= 0 or d > GIA_TOIDA:
        return None
    return int((d * NHAN).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def doc_xml(than: bytes) -> tuple[str, list[tuple[str, str, int]]]:
    """→ (ngày ISO trên bảng, [(cặp, loại, giá × 10^6)]). Phản hồi hỏng / quá cỡ → ValueError (người gọi ghi "lỗi")."""
    ngay, ds, _ = doc_xml_du(than)
    return ngay, ds


def doc_xml_du(than: bytes) -> tuple[str, list[tuple[str, str, int]], list[dict]]:
    """Như `doc_xml`, kèm danh sách giá số lạ [{cap, loai, chu, ly_do: dang_so}] (giá "-" / trống không tính là số lạ)."""
    if len(than) > CO_TOIDA:
        raise ValueError("phản hồi quá cỡ")
    if b"<!DOCTYPE" in than.upper() or b"<!ENTITY" in than.upper():
        raise ValueError("phản hồi có DOCTYPE / ENTITY")
    i = than.find(b"<ExrateList")   # bỏ dòng chú thích / khai báo đứng trước gốc
    if i < 0:
        raise ValueError("không có bảng tỷ giá")
    goc = ET.fromstring(than[i:])
    gio = (goc.findtext("DateTime") or "").strip()
    try:
        ngay = datetime.strptime(gio, "%m/%d/%Y %I:%M:%S %p").date().isoformat()
    except ValueError:
        raise ValueError("không đọc được ngày trên bảng") from None
    ds, so_la = [], []
    for e in goc.iter("Exrate"):
        cap = CAP.get((e.get("CurrencyCode") or "").strip())
        if not cap:
            continue
        for thuoctinh, loai in LOAI_VCB.items():
            chu = e.get(thuoctinh)
            gia = doi_so(chu)
            if gia is not None:
                ds.append((cap, loai, gia))
            elif chu is not None and chu.strip() not in ("", "-"):
                so_la.append({"cap": cap, "loai": loai, "chu": chu[:40], "ly_do": "dang_so"})
    return ngay, ds, so_la


def _nguong(cn, thumuc=None) -> Decimal:
    """Thông số "Ngưỡng lệch tỷ giá" (%) đang áp dụng hôm nay; trống / sai → giá trị mặc định của thông số (QĐ877 M7-12)."""
    macdinh = Decimal(thongso.THEO_TEN[TS_NGUONG][5])
    d = thongso._dong_dang_dung(cn, TS_NGUONG, muigio.hom_nay(thumuc))
    try:
        n = Decimal(str(d[1]).strip()) if d and d[1] not in (None, "") else macdinh
    except InvalidOperation:
        return macdinh
    a, b = thongso.KHOANG_SO[TS_NGUONG]
    return n if n.is_finite() and a <= n <= b else macdinh


def _lech(cn, cap: str, loai: str, gia: int, moc: str, bo_ngay: str | None = None, nguong: Decimal | None = None,
          thumuc=None) -> dict | None:
    """Giá gần nhất theo ngày cùng (cặp, loại) – gần `moc` nhất, bỏ ngày `bo_ngay`, nguồn nào cũng tính. Lệch quá ngưỡng →
    {gia_gan_nhat, ngay_gan_nhat, gia_moi, lech (% số nguyên, làm tròn lên: vượt ngưỡng phần lẻ thì không hiện bằng ngưỡng)}; trong ngưỡng / chưa có giá → None."""
    g = cn.execute("SELECT tygia, ngay FROM tygia_ngay WHERE cap_tien = ? AND loai_gia = ? AND ngay != ?"
                   " ORDER BY abs(julianday(ngay) - julianday(?)), ngay DESC LIMIT 1",
                   (cap, loai, bo_ngay or "", moc)).fetchone()
    if not g or not g[0]:
        return None
    ty = Decimal(abs(gia - g[0])) * 100 / Decimal(g[0])
    if ty <= (_nguong(cn, thumuc) if nguong is None else nguong):
        return None
    return {"gia_gan_nhat": gia_chu(g[0]), "ngay_gan_nhat": g[1], "gia_moi": gia_chu(gia),
            "lech": int(ty.quantize(Decimal(1), rounding=ROUND_CEILING))}


def _tai() -> bytes:
    yc = urllib.request.Request(URL_VCB, headers={"User-Agent": "IGM360"})
    with urllib.request.urlopen(yc, timeout=HAN_CHO_GIAY) as r:   # noqa: S310 – địa chỉ cố định https
        than = r.read(CO_TOIDA + 1)
    return than


# ---------- ghi ----------

def _c20(cn, bang, dong_id, truong, cu, moi, lydo=None, nguoi=None):
    nguoi = nguoi or {"loai": None, "id": None}
    return phienban.ghi_c20(cn, bang, dong_id, truong, cu, moi, lydo, nguoi.get("loai"), nguoi.get("id"))


def _khoaso(cn, ngay: str) -> bool:
    """Tháng của `ngay` đã có kỳ khóa sổ (bất kỳ công ty) – chỉ để hiện ở màn 07, không dùng để chặn sửa."""
    return bool(cn.execute("SELECT 1 FROM ky_chotso WHERE ky = ? AND trangthai = 'dachot' LIMIT 1", (ngay[:7],)).fetchone())


# QĐ868 C ("Theo khóa sổ"; CDA SOAT-T126-03): tỷ giá đã dùng để quy đổi ở kỳ đã khóa sổ thì giữ nguyên. Danh sách cố định
# 13 bảng có cột tygia_id trỏ tygia_ngay (mỗi bảng có congty_id, ky); bài kiểm đếm REFERENCES trong lược đồ = 13.
BANG_DUNG_TYGIA = ("donhang", "vandon", "chungtukho", "donmua", "chiphimua", "congno_phaitra", "giaodich_tien", "tien_trensan",
                   "doisoat_cod", "quangcao_tieu", "quangcao_nap", "chiphi_chung", "luong_nhansu")


def so_dong_khoaso(cn, tygia_id: str) -> int:
    """Số dòng đang trỏ tới tỷ giá `tygia_id` mà (congty_id, ky) của dòng đó đã khóa sổ (C21 `dachot`)."""
    so = 0
    for b in BANG_DUNG_TYGIA:
        so += cn.execute(f"SELECT count(*) FROM {b} t JOIN ky_chotso k ON k.congty_id = t.congty_id AND k.ky = t.ky"
                         " AND k.trangthai = 'dachot' WHERE t.tygia_id = ?", (tygia_id,)).fetchone()[0]
    return so


def ghi_vcb(cn, ngay: str, ds: list, thumuc=None, bo: list | None = None) -> int:
    """Ghi giá Vietcombank; trả số dòng thêm / thay. Gọi trong giao dịch ghi. Giá lệch quá ngưỡng so với giá gần nhất cùng
    (cặp, loại) không ghi, thêm vào `bo` (phiếu 25 mục 14.4 dòng 3)."""
    so = 0
    nguong = _nguong(cn, thumuc)
    for cap, loai, gia in ds:
        if _lech(cn, cap, loai, gia, ngay, ngay, nguong):
            if bo is not None:
                bo.append({"cap": cap, "loai": loai, "chu": gia_chu(gia), "ly_do": "lech"})
            continue
        d = cn.execute("SELECT id, tygia, la_giacu FROM tygia_ngay WHERE cap_tien = ? AND loai_gia = ? AND ngay = ?",
                       (cap, loai, ngay)).fetchone()
        if d and not d[2]:
            continue   # S6: đã có giá thật (VCB hoặc nhập tay) – không ghi lại
        if d and so_dong_khoaso(cn, d[0]):
            continue   # QĐ868 C: giá cũ đã dùng ở kỳ đã khóa sổ – giữ giá cũ
        if d:
            cn.execute("UPDATE tygia_ngay SET tygia = ?, nguon = 'VCB', la_giacu = 0, ngay_giagoc = NULL WHERE id = ?", (gia, d[0]))
            _c20(cn, "tygia_ngay", d[0], "tygia", {"tygia": d[1], "la_giacu": 1}, {"tygia": gia, "la_giacu": 0},
                 "Vietcombank thay giá cũ")
        else:
            cn.execute("INSERT INTO tygia_ngay (id, cap_tien, loai_gia, ngay, tygia, nguon, la_giacu, nguoi_nhap, tao_luc)"
                       " VALUES (?, ?, ?, ?, ?, 'VCB', 0, 'hethong', ?)", (maso.tao(), cap, loai, ngay, gia, muigio.gio_luu()))
        so += 1
    return so


def ghi_giacu(ngay: str, thumuc=None) -> int:
    """Tới giờ báo mà chưa có giá ngày `ngay`: chép giá gần nhất của từng (cặp, loại) thành dòng `la_giacu` = 1."""
    cn = _mo(thumuc)
    try:
        so = 0
        with phienban.giao_dich(cn):
            for cap in CAC_CAP:
                for loai in LOAI_VCB.values():
                    if cn.execute("SELECT 1 FROM tygia_ngay WHERE cap_tien = ? AND loai_gia = ? AND ngay = ?",
                                  (cap, loai, ngay)).fetchone():
                        continue
                    g = cn.execute("SELECT tygia, nguon, COALESCE(ngay_giagoc, ngay) FROM tygia_ngay WHERE cap_tien = ?"
                                   " AND loai_gia = ? AND ngay < ? ORDER BY ngay DESC LIMIT 1", (cap, loai, ngay)).fetchone()
                    if not g:
                        continue
                    cn.execute("INSERT INTO tygia_ngay (id, cap_tien, loai_gia, ngay, tygia, nguon, la_giacu, ngay_giagoc,"
                               " nguoi_nhap, tao_luc) VALUES (?, ?, ?, ?, ?, ?, 1, ?, 'hethong', ?)",
                               (maso.tao(), cap, loai, ngay, g[0], g[1], g[2], muigio.gio_luu()))
                    so += 1
        return so
    finally:
        cn.close()


_KHOA_LAY = threading.Lock()
_LAN_GOI = {"luc": None}


def lay_tygia_vcb(thumuc=None, ep: bool = False) -> dict:
    """01 lần lấy Vietcombank. Đang lấy → {kq: dang_lay}; chưa đủ 05 phút từ lần gọi trước → {kq: cho, con_giay}
    (`ep` = nút "Lấy lại" vẫn chịu khoảng cách 05 phút của nguồn). Lỗi mạng / phản hồi hỏng → {kq: loi} (không ném)."""
    if not _KHOA_LAY.acquire(blocking=False):
        return {"kq": "dang_lay"}
    try:
        bay = time.monotonic()
        if _LAN_GOI["luc"] is not None and bay - _LAN_GOI["luc"] < CACH_GIAY:
            return {"kq": "cho", "con_giay": int(CACH_GIAY - (bay - _LAN_GOI["luc"]))}
        _LAN_GOI["luc"] = bay
        try:
            ngay, ds, so_la = doc_xml_du(_tai())
        except Exception as e:  # noqa: BLE001 – lỗi mạng, phản hồi hỏng: ghi "lỗi", lịch thử lại sau 05 phút
            return {"kq": "loi", "ly_do": type(e).__name__}
        if not ds:
            return {"kq": "loi", "ly_do": "so_la", "ngay": ngay, "ghi": 0, "so_la": so_la} if so_la \
                else {"kq": "loi", "ly_do": "khong_co_gia"}
        cn = _mo(thumuc)
        try:
            with phienban.giao_dich(cn):
                so = ghi_vcb(cn, ngay, ds, thumuc, so_la)
        finally:
            cn.close()
        if so_la:   # số lạ / lệch quá ngưỡng: ô đó không ghi, lần lấy ghi "lỗi" kèm (cặp, loại, chữ gốc)
            return {"kq": "loi", "ly_do": "so_la", "ngay": ngay, "ghi": so, "so_la": so_la}
        return {"kq": "dat", "ngay": ngay, "ghi": so, "cap": sorted({c for c, _, _ in ds})}
    finally:
        _KHOA_LAY.release()


def _gio_lich(ma: str, thumuc=None) -> str | None:
    """Giờ của lịch `ma` (Bot · `lich_baocao`, phiên bản đang dùng, trạng thái dùng); ngừng / không có → None."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        hn = muigio.hom_nay(thumuc)
        d = cn.execute("SELECT gio_gui, trangthai FROM lich_baocao WHERE ma = ? AND COALESCE(hieuluc_tu, '') <= ?"
                       " AND (hieuluc_den IS NULL OR hieuluc_den > ?) ORDER BY phienban DESC LIMIT 1", (ma, hn, hn)).fetchone()
    finally:
        cn.close()
    return d[0] if d and d[1] == "dung" and d[0] else None


def _co_gia(ngay: str, thumuc=None) -> bool:
    """Ngày `ngay` đã đủ giá: có ≥ 01 dòng và mọi (cặp, loại) từng có giá trước đó đều có dòng ngày này. Vietcombank bỏ 01 ô
    (số lạ / lệch) thì chưa đủ → lịch thử lại tới giờ báo, rồi ghi_giacu điền đúng ô thiếu (QĐ66 dòng 14 B; phiếu 25 D5, 14.4)."""
    cn = _mo(thumuc)
    try:
        if not cn.execute("SELECT 1 FROM tygia_ngay WHERE ngay = ? LIMIT 1", (ngay,)).fetchone():
            return False
        # chỉ xét (cặp, loại) Vietcombank trả về – loại chỉ nhập tay ghi_giacu không điền, xét vào thì lịch gọi cả ngày (CDA SOAT-LAI)
        cap, loai = tuple(CAC_CAP), tuple(LOAI_VCB.values())
        return not cn.execute("SELECT 1 FROM (SELECT DISTINCT cap_tien, loai_gia FROM tygia_ngay WHERE ngay < ?"
                              f" AND cap_tien IN ({','.join('?' * len(cap))}) AND loai_gia IN ({','.join('?' * len(loai))})) t"
                              " WHERE NOT EXISTS (SELECT 1 FROM tygia_ngay h WHERE h.ngay = ? AND h.cap_tien = t.cap_tien"
                              " AND h.loai_gia = t.loai_gia) LIMIT 1", (ngay, *cap, *loai, ngay)).fetchone()
    finally:
        cn.close()


def chay_lich(bay_gio: datetime | None = None, thumuc=None) -> dict | None:
    """Gọi mỗi vòng lịch (60 giây). Từ giờ lấy (09:00) tới giờ báo (09:30): chưa có giá hôm nay → thử lấy (cách ≥ 05 phút);
    từ giờ báo trở đi chưa có → ghi giá cũ (01 lần, sau đó không gọi Vietcombank nữa trong ngày; nút "Lấy lại" vẫn dùng được)."""
    bay_gio = bay_gio or muigio.bay_chon(thumuc)
    hn, gio = bay_gio.date().isoformat(), bay_gio.strftime("%H:%M")
    g_lay = _gio_lich(LICH_LAY, thumuc)
    if not g_lay or gio < g_lay or _co_gia(hn, thumuc):
        return None
    g_bao = _gio_lich(LICH_BAO, thumuc)
    if g_bao and gio >= g_bao:
        return {"kq": "giacu", "ghi": ghi_giacu(hn, thumuc)}
    return lay_tygia_vcb(thumuc)


# ---------- nhập tay ----------

def _ngay(chu, khoa="ngay_sai") -> str:
    try:
        return date.fromisoformat(str(chu)).isoformat()
    except (TypeError, ValueError):
        raise LoiTyGia(khoa, 422) from None


def _thang(chu) -> str:
    if not isinstance(chu, str) or not re.fullmatch(r"[0-9]{4}-(0[1-9]|1[0-2])", chu):
        raise LoiTyGia("thang_sai", 422)
    return chu


def _cap(chu) -> str:
    if chu not in CAC_CAP:
        raise LoiTyGia("cap_la", 422)
    return chu


def _gia(chu) -> int:
    g = doi_so(chu if isinstance(chu, str) else None)
    if g is None:
        raise LoiTyGia("gia_sai", 422)
    return g


def _hoi_lech(lech: dict | None, xacnhan: bool, lydo: str | None) -> None:
    """Giá lệch quá ngưỡng: chưa xác nhận → 422 `gia_lech` (kèm giá, ngày gần nhất); xác nhận mà thiếu lý do → `thieu_lydo`."""
    if lech and not xacnhan:
        raise LoiTyGia("gia_lech", 422, **lech)
    if lech and not lydo:
        raise LoiTyGia("thieu_lydo", 422)


def nhap_ngay(dl: dict, nguoi: dict, thumuc=None) -> dict:
    """Nhập / sửa tỷ giá 01 ngày → {id, kq: them | sua | trung}. Ngày tương lai → 422 `ngay_sai`; sửa tỷ giá đang được dòng
    ở kỳ đã khóa sổ dùng → 409 `da_khoaso` + `so_dong` (QĐ868 C); thêm tỷ giá mới không chặn."""
    ngay = _ngay(dl.get("ngay"))
    if ngay > muigio.hom_nay(thumuc):
        raise LoiTyGia("ngay_sai", 422)
    cap, gia = _cap(dl.get("cap")), _gia(dl.get("gia"))
    loai = dl.get("loai")
    lydo = (dl.get("lydo") or "").strip()[:500] or None
    xacnhan = dl.get("xacnhan_lech") is True
    cn = _mo(thumuc)
    try:
        if loai not in dsmorong.doc(cn, "ds_loai_gia_tygia"):
            raise LoiTyGia("sai_truong", 422, truong="loai")
        with phienban.giao_dich(cn):
            d = cn.execute("SELECT id, tygia, nguon, la_giacu FROM tygia_ngay WHERE cap_tien = ? AND loai_gia = ? AND ngay = ?",
                           (cap, loai, ngay)).fetchone()
            if d:
                if d[1] == gia and d[2] == "nhaptay" and not d[3]:
                    return {"id": d[0], "trung": True, "kq": "trung"}
                so = so_dong_khoaso(cn, d[0])
                if so:
                    raise LoiTyGia("da_khoaso", 409, so_dong=so)
            _hoi_lech(_lech(cn, cap, loai, gia, ngay, ngay, thumuc=thumuc), xacnhan, lydo)
            if d:
                if not d[3] and not lydo:
                    raise LoiTyGia("thieu_lydo", 422)   # QĐ868 C: sửa tỷ giá đã có ghi C20, lý do bắt buộc
                cn.execute("UPDATE tygia_ngay SET tygia = ?, nguon = 'nhaptay', la_giacu = 0, ngay_giagoc = NULL,"
                           " nguoi_nhap = ? WHERE id = ?", (gia, str(nguoi.get("khai")), d[0]))
                c20 = _c20(cn, "tygia_ngay", d[0], "tygia", {"tygia": d[1], "nguon": d[2], "la_giacu": d[3]},
                           {"tygia": gia, "nguon": "nhaptay", "la_giacu": 0}, lydo, nguoi)
                return {"id": d[0], "dieuchinh_id": c20, "kq": "sua"}
            i = maso.tao()
            cn.execute("INSERT INTO tygia_ngay (id, cap_tien, loai_gia, ngay, tygia, nguon, la_giacu, nguoi_nhap, tao_luc)"
                       " VALUES (?, ?, ?, ?, ?, 'nhaptay', 0, ?, ?)", (i, cap, loai, ngay, gia, str(nguoi.get("khai")),
                                                                      muigio.gio_luu()))
            c20 = _c20(cn, "tygia_ngay", i, "them", None, {"cap": cap, "loai": loai, "ngay": ngay, "tygia": gia}, lydo, nguoi)
            return {"id": i, "dieuchinh_id": c20, "kq": "them"}
    finally:
        cn.close()


def nhap_quantri(thang: str, dl: dict, nguoi: dict, thumuc=None) -> dict:
    """A13 tỷ giá quản trị tháng – anh nhập tay (QĐ50). Tháng đã khóa → 409 `da_khoa`."""
    thang, cap, gia = _thang(thang), _cap(dl.get("cap")), _gia(dl.get("gia"))
    lydo = (dl.get("lydo") or "").strip()[:500] or None
    xacnhan = dl.get("xacnhan_lech") is True
    cn = _mo(thumuc)
    try:
        with phienban.giao_dich(cn):
            if cn.execute("SELECT 1 FROM tygia_quantri WHERE thang = ? AND da_khoa = 1 LIMIT 1", (thang,)).fetchone():
                raise LoiTyGia("da_khoa", 409)
            d = cn.execute("SELECT id, tygia FROM tygia_quantri WHERE cap_tien = ? AND thang = ?", (cap, thang)).fetchone()
            if d:
                if d[1] == gia:
                    return {"id": d[0], "trung": True}
            # so giá ngày gần cuối tháng nhất của loại giá dùng để quy đổi (P01), cùng cặp (phiếu 25 mục 14.4 dòng 3)
            cuoi = (date.fromisoformat(thang + "-01").replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
            _hoi_lech(_lech(cn, cap, _loai_chinh(cn), gia, cuoi.isoformat(), thumuc=thumuc), xacnhan, lydo)
            if d:
                cn.execute("UPDATE tygia_quantri SET tygia = ?, nguoi_nhap = ? WHERE id = ?", (gia, str(nguoi.get("khai")), d[0]))
                return {"id": d[0], "dieuchinh_id": _c20(cn, "tygia_quantri", d[0], "tygia", {"tygia": d[1]}, {"tygia": gia},
                                                         lydo, nguoi)}
            i = maso.tao()
            cn.execute("INSERT INTO tygia_quantri (id, cap_tien, thang, tygia, nguon, nguoi_nhap, da_khoa)"
                       " VALUES (?, ?, ?, ?, 'nhaptay', ?, 0)", (i, cap, thang, gia, str(nguoi.get("khai"))))
            return {"id": i, "dieuchinh_id": _c20(cn, "tygia_quantri", i, "them", None, {"cap": cap, "thang": thang,
                                                                                          "tygia": gia}, lydo, nguoi)}
    finally:
        cn.close()


def khoa_thang(thang: str, nguoi: dict, thumuc=None) -> dict:
    """Khóa tỷ giá quản trị tháng: mọi cặp của tháng `da_khoa` = 1. Đã khóa → 409 `da_khoa`; chưa có giá → 422 `chua_co_gia`."""
    thang = _thang(thang)
    cn = _mo(thumuc)
    try:
        with phienban.giao_dich(cn):
            ds = cn.execute("SELECT id, da_khoa FROM tygia_quantri WHERE thang = ?", (thang,)).fetchall()
            if not ds:
                raise LoiTyGia("chua_co_gia", 422)
            if all(d[1] for d in ds):
                raise LoiTyGia("da_khoa", 409)
            cn.execute("UPDATE tygia_quantri SET da_khoa = 1 WHERE thang = ?", (thang,))
            c20 = _c20(cn, "tygia_quantri", ds[0][0], "khoa", {"thang": thang, "da_khoa": 0}, {"thang": thang, "da_khoa": 1},
                       None, nguoi)
        return {"kq": "da_khoa", "dieuchinh_id": c20}
    finally:
        cn.close()


# ---------- đọc ----------

def gia_chu(so: int | None) -> str | None:
    """Số × 10^6 → chữ số thập phân bỏ số 0 thừa ("5480.25")."""
    if so is None:
        return None
    d = (Decimal(so) / NHAN).normalize()
    return format(d, "f")


def _dong_ngay(r) -> dict:
    return {"id": r[0], "ngay": r[1], "cap": r[2], "loai": r[3], "gia": gia_chu(r[4]), "nguon": r[5], "la_giacu": bool(r[6]),
            "ngay_giagoc": r[7]}


_COT_NGAY = "id, ngay, cap_tien, loai_gia, tygia, nguon, la_giacu, ngay_giagoc"


def _loai_chinh(cn) -> str:
    """Thông số P01 `loai_gia_tygia` (Loại tỷ giá dùng để quy đổi)."""
    loai = cn.execute("SELECT giatri FROM thongso WHERE ten = 'loai_gia_tygia' AND congty_id IS NULL AND hieuluc_den IS NULL"
                      " ORDER BY hieuluc_tu DESC LIMIT 1").fetchone()
    return loai[0] if loai and loai[0] else "mua_chuyenkhoan"


def gia_usd_chinh(thumuc=None) -> str | None:
    """H11 (QĐ122): giá USD/VND gần nhất theo loại giá P01 – giao diện quy tiền AI ra đồng Việt lúc hiện, không lưu số quy đổi.
    Chưa có giá (hoặc chưa có bảng) → None: giao diện ghi "chưa có tỷ giá"."""
    try:
        cn = _mo(thumuc)
    except (sqlite3.Error, OSError):
        return None
    try:
        r = cn.execute("SELECT tygia FROM tygia_ngay WHERE cap_tien = 'USD/VND' AND loai_gia = ? ORDER BY ngay DESC LIMIT 1",
                       (_loai_chinh(cn),)).fetchone()
        return gia_chu(r[0]) if r else None
    except sqlite3.Error:
        return None
    finally:
        cn.close()


def doc_thang(thang: str, thumuc=None) -> dict:
    thang = _thang(thang)
    cn = _mo(thumuc)
    try:
        ngay = [_dong_ngay(r) for r in cn.execute(f"SELECT {_COT_NGAY} FROM tygia_ngay WHERE substr(ngay, 1, 7) = ?"
                                                   " ORDER BY ngay DESC, cap_tien, loai_gia", (thang,))]
        qt = [{"id": r[0], "thang": r[1], "cap": r[2], "gia": gia_chu(r[3]), "khoa": bool(r[4])}
              for r in cn.execute("SELECT id, thang, cap_tien, tygia, da_khoa FROM tygia_quantri WHERE thang = ?"
                                  " ORDER BY cap_tien", (thang,))]
        khoaso = _khoaso(cn, thang + "-01")
        loai = _loai_chinh(cn)
    finally:
        cn.close()
    return {"ngay": ngay, "quantri": qt, "khoaso": khoaso, "loai_chinh": loai,
            "gio_lay": _gio_lich(LICH_LAY, thumuc), "gio_bao": _gio_lich(LICH_BAO, thumuc)}


def doc_ngay(tu=None, den=None, truoc=None, gioi=None, thumuc=None) -> dict:
    """Biểu đồ: `tu`, `den` (ISO, gồm 02 đầu). Danh sách cuộn: `truoc` (ngày, không gồm) + `gioi` (mặc định 20, tối đa 100)
    → {ds, con}: `con` = còn ngày cũ hơn."""
    cn = _mo(thumuc)
    try:
        if tu or den:
            tu, den = _ngay(tu), _ngay(den)
            ds = cn.execute(f"SELECT {_COT_NGAY} FROM tygia_ngay WHERE ngay BETWEEN ? AND ? ORDER BY ngay, cap_tien, loai_gia",
                            (tu, den)).fetchall()
            return {"ds": [_dong_ngay(r) for r in ds]}
        try:
            gioi = min(max(int(gioi or 20), 1), GIOI_TOIDA)
        except (TypeError, ValueError):
            raise LoiTyGia("sai_truong", 422, truong="gioi") from None
        moc = _ngay(truoc) if truoc else "9999-12-31"
        ngay_ds = [r[0] for r in cn.execute("SELECT DISTINCT ngay FROM tygia_ngay WHERE ngay < ? ORDER BY ngay DESC LIMIT ?",
                                            (moc, gioi + 1))]
        con = len(ngay_ds) > gioi
        ngay_ds = ngay_ds[:gioi]
        if not ngay_ds:
            return {"ds": [], "con": False}
        ch = ",".join("?" for _ in ngay_ds)
        ds = cn.execute(f"SELECT {_COT_NGAY} FROM tygia_ngay WHERE ngay IN ({ch}) ORDER BY ngay DESC, cap_tien, loai_gia",
                        ngay_ds).fetchall()
        return {"ds": [_dong_ngay(r) for r in ds], "con": con}
    finally:
        cn.close()


def ds_thang(thumuc=None) -> dict:
    """Danh sách tháng (A13 + tháng có giá ngày), mới trước: tỷ giá quản trị từng cặp, khóa chưa, số ngày có giá."""
    cn = _mo(thumuc)
    try:
        thang = sorted({r[0] for r in cn.execute("SELECT thang FROM tygia_quantri")} |
                       {r[0] for r in cn.execute("SELECT DISTINCT substr(ngay, 1, 7) FROM tygia_ngay")}, reverse=True)
        kq = []
        for t in thang:
            qt = [{"cap": r[0], "gia": gia_chu(r[1]), "khoa": bool(r[2])}
                  for r in cn.execute("SELECT cap_tien, tygia, da_khoa FROM tygia_quantri WHERE thang = ? ORDER BY cap_tien", (t,))]
            so = cn.execute("SELECT count(DISTINCT ngay) FROM tygia_ngay WHERE substr(ngay, 1, 7) = ? AND COALESCE(la_giacu, 0) = 0",
                            (t,)).fetchone()[0]
            kq.append({"thang": t, "quantri": qt, "khoa": bool(qt) and all(q["khoa"] for q in qt), "so_ngay": so})
        return {"ds": kq}
    finally:
        cn.close()


def moi_nhat(thumuc=None) -> dict:
    """Giá gần nhất của từng (cặp, loại) – dùng cho cột đồng Việt tham khảo ở tiền AI (H11: quy đổi lúc hiện, không lưu)."""
    cn = _mo(thumuc)
    try:
        kq = {}
        for cap in CAC_CAP:
            for loai in LOAI_VCB.values():
                r = cn.execute(f"SELECT {_COT_NGAY} FROM tygia_ngay WHERE cap_tien = ? AND loai_gia = ? ORDER BY ngay DESC LIMIT 1",
                               (cap, loai)).fetchone()
                if r:
                    kq.setdefault(cap, {})[loai] = _dong_ngay(r)
        return kq
    finally:
        cn.close()
