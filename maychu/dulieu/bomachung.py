"""Bộ mã chung – lớp ghi màn 06 (0.12.6 T126-01).

Căn cứ: QĐ38 (mã đã phát sinh giao dịch chỉ ngừng dùng), QĐ41 (barcode nội bộ), QĐ43 (giá vốn tạm), QĐ48 (loại SKU khai khi
đăng ký mã), QĐ52 (vòng đời shop thuộc module 4 – màn 06 không ghi A04), QĐ108 (Sổ người A18), QĐ142 (mã là khóa bền),
QĐ863 (mã hiển thị số tăng dần), QĐ864 (thêm – sửa – xóa linh hoạt; phiếu tác động 25 mục 9, 12, 16).

- Tên danh mục trên đường gọi ánh xạ CỐ ĐỊNH sang bảng (`DM`, `GHEP`, `GIAVON`); tên lạ → `danhmuc_la`. Chữ người dùng gửi
  không bao giờ ghép vào câu SQL (S5, S9).
- Mã: số tăng dần riêng từng danh mục, độ rộng cố định; số kế = lớn nhất trong bảng và trong C20 dòng xóa + 1 → không cấp lại
  số đã xóa (S12). Hết độ rộng → `het_so`.
- Sửa 02 kiểu: `loigo` sửa tại chỗ (`phienban.sua`), `tungay` mở phiên bản mới (`phienban.phienban_moi`). Gửi kèm `phienban`
  đang xem, lệch → `da_doi`.
- Xóa hẳn chỉ khi 0 chỗ trỏ (khóa ngoại cùng tệp + cột loại K + tệp Ketnoi); đã dùng → `da_dung`, người dùng bấm "Ngừng dùng".
- Mỗi thao tác ghi đúng 01 dòng C20 (`truong`: them / loigo:<cột> / tungay:<cột> / ngung / dunglai / xoa / boghep / giavon /
  hoantac); F04 ghi ở đường gọi.
- Mọi thao tác ghi nằm trong 01 `BEGIN IMMEDIATE`.
"""
import json
import re
import sqlite3
import threading
import time
import unicodedata
from collections import Counter

from maychu.dulieu import dsmorong, ketnoi, maso, muigio, phienban, songuoi


class LoiBMC(Exception):
    """Lỗi trả về giao diện: `ma` là khóa lỗi của hợp đồng, `http` là mã trả về, `them` là trường đi kèm."""

    def __init__(self, ma: str, http: int, **them):
        super().__init__(ma)
        self.ma, self.http, self.them = ma, http, them


# Danh mục có mã: tên đường gọi → (bảng, độ rộng số, cột sửa lỗi gõ, cột thay đổi từ ngày).
# Độ rộng là thông số kỹ thuật của CTO (phiếu 25 H4: "CTO ghi độ rộng trong phiếu dựng"; ngoài QĐ – không chặn).
DM = {
    "congty": ("congty", 2, ("ten",), ("tien_goc",)),
    "kenh": ("kenh", 2, ("ten",), ("loai",)),
    "shop": ("shop", 3, ("ten", "ma_trensan"), ("congty_id", "kenh_id", "thitruong", "tien_ma", "ky_tcong", "taikhoan_ban_id")),
    "lydo_shopchet": ("lydo_shopchet", 2, ("ten",), ("nhom",)),
    "kho": ("kho", 2, ("ten", "ma_kho_pancake"), ("quocgia",)),
    "sku": ("sku", 5, ("ten", "nganhhang"), ("donvi", "vongdoi", "loai", "dinhmuc_baobi", "ngay_batdau_ban")),
    "taikhoan": ("taikhoan", 3, ("ten", "sotk_4socuoi"), ("loai", "shop_id", "tien_ma", "phapnhan_dungten_id")),
    "nhacungcap": ("nhacungcap", 4, ("ten",), ("dieukhoan_tra", "songay_no", "tien_ma")),
    "khoanchi": ("khoanchi", 3, ("ten",), ("nhom",)),
    "khuvuc": ("khuvuc", 3, ("ten",), ("thitruong", "tinh_bang", "nhom_vung")),
    "nhanvien": ("nhanvien", 4, ("ten", "tinhtrang", "ngay_nghiviec"),
                 ("phongban", "module_phutrach", "kenh_chinh", "kenh_duphong")),
}
# Bảng ghép A08–A10: tên → (bảng, cột nhận khi thêm, cột không chồng lấn hiệu lực).
GHEP = {
    "barcode": ("barcode", ("sku_id", "barcode"), ("barcode",)),
    "combo": ("combo_thanhphan", ("combo_id", "sku_id", "so_chiec"), ("combo_id", "sku_id")),
    "mangoai": ("ghep_mangoai", ("nguon", "shop_id", "ma_ngoai", "doituong_loai", "doituong_id"), ("nguon", "shop_id", "ma_ngoai")),
}
GIAVON = "giavon_tam"   # C19 `giavon_chiec` loai_gia = tam (QĐ43; CDA L2): theo SKU, không mã, không xóa hẳn
CAC_TEN = (*DM, *GHEP, GIAVON)

LOAI_SKU = ("hang", "combo", "qua_kemdieukien", "qua_khongdieukien", "baobi")   # QĐ48, CDA L6
VONGDOI_SKU = ("thu", "chuluc", "ngung")
LOAI_TK = ("banhang", "quangcao", "nganhang")
DOITUONG_A10 = ("sku", "combo", "taikhoan", "kho", "shop", "nguoi")
CAM_SUA = ("id", "ma", "ma_hienthi", "hieuluc_tu", "hieuluc_den", "phienban", "trangthai", "nguoi_khai", "tao_luc", "nguoi_id")
TEN_TOIDA = 200

# Cột loại K (không có khóa ngoại) có thể trỏ vào danh mục – phiếu tác động 03 mục 10.3 a; JSON thì dò chuỗi có nháy.
# A10 `doituong_id` dò riêng theo `doituong_loai`. Tệp Ketnoi (K01 `shop_id`) mở kết nối riêng.
LOAI_K = (("kehoach_nguong", "phamvi_id", False), ("ketqua_chiso", "phamvi_id", False),
          ("chiphi_chung", "phanbo_json", True), ("luong_nhansu", "phanbo_json", True),
          ("banxuat", "boloc_json", True), ("quytac_kiemdu", "boloc_json", True), ("thieu_dulieu", "doituong_json", True))
A10_THEO = {"sku": ("sku", "combo"), "shop": ("shop",), "kho": ("kho",), "taikhoan": ("taikhoan",)}
# A10 `doituong_id` lưu khóa bền (QĐ142): `ma` của danh mục; riêng `nguoi` lưu id A18 (Sổ người chung, 01 id / người).
A10_BANG = {"sku": "sku", "combo": "sku", "taikhoan": "taikhoan", "kho": "kho", "shop": "shop"}
# Tệp Viecnen trỏ danh mục theo id (QĐ864 S11: 0 chỗ trỏ, gồm cả khác tệp) – mở kết nối riêng như Ketnoi.
VIECNEN_TRO = {"shop": (("bn_suviec", "shop_id"),), "kenh": (("bn_suviec", "kenh_id"),),
               "lydo_shopchet": (("baihoc", "lydo_shopchet_id"),)}


def _bay_gio() -> str:
    return muigio.gio_luu()


def bang_cua(ten: str) -> str:
    if ten in DM:
        return DM[ten][0]
    if ten in GHEP:
        return GHEP[ten][0]
    if ten == GIAVON:
        return "giavon_chiec"
    raise LoiBMC("danhmuc_la", 404)


def _mo():
    return ketnoi.mo("Dulieu_Chinh")


def _dict(cn, sql: str, ts=()) -> list[dict]:
    cur = cn.execute(sql, ts)
    ten = [c[0] for c in cur.description]
    return [dict(zip(ten, r)) for r in cur.fetchall()]


def _ngay(gt, khoa="tu_ngay_sai") -> str:
    from datetime import date
    try:
        return date.fromisoformat(str(gt)).isoformat()
    except (TypeError, ValueError):
        raise LoiBMC(khoa, 422) from None


def nguoi_tu_phien(p: dict) -> dict:
    """{loai, id, khai}: A18 của tài khoản đang đăng nhập (F01 `nguoi_id`) để ghi C20 `nguoi_sua_id`; Chủ → `anh`."""
    nid = None
    bm = ketnoi.mo("Baomat")
    try:
        d = bm.execute("SELECT nguoi_id FROM nguoidung WHERE id = ?", (p.get("nguoidung_id"),)).fetchone()
        nid = d[0] if d else None
    finally:
        bm.close()
    if not nid and p.get("vaitro") == "chu":
        cn = _mo()
        try:
            nid = songuoi.id_cua_anh(cn)
        finally:
            cn.close()
    return {"loai": "anh" if p.get("vaitro") == "chu" else "nhanvien", "id": nid, "khai": p.get("nguoidung_id")}


def _c20(cn, nguoi: dict, bang: str, dong_id: str, truong: str, cu, moi, lydo=None) -> str:
    return phienban.ghi_c20(cn, bang, dong_id, truong, cu, moi, lydo, nguoi["loai"], nguoi["id"])


# ---------- kiểm giá trị ----------

def _kiem_ten(ten, bang: str) -> str:
    if not isinstance(ten, str) or not ten.strip() or len(ten.strip()) > TEN_TOIDA:
        raise LoiBMC("sai_truong", 422, truong="ten")
    if bang == "taikhoan" and re.search(r"\d{8,}", ten):   # S7 (QĐ39): chỉ áp A11 `ten`
        raise LoiBMC("sotk_qua_dai", 422, truong="ten")
    return ten.strip()


def _kiem_dong(cn, bang: str, dl: dict) -> dict:
    """Kiểm giá trị từng cột theo bảng; trả bản đã chuẩn hóa. Cột trỏ danh mục khác phải có dòng thật."""
    dl = dict(dl)
    for k, v in list(dl.items()):
        if isinstance(v, str):
            v = v.strip()
            dl[k] = v or None
    if "ten" in dl:
        dl["ten"] = _kiem_ten(dl["ten"], bang)
    if bang == "sku":
        if "loai" in dl and dl["loai"] not in LOAI_SKU:
            raise LoiBMC("sai_truong", 422, truong="loai")
        if dl.get("vongdoi") not in (None, *VONGDOI_SKU):
            raise LoiBMC("sai_truong", 422, truong="vongdoi")
        if dl.get("ngay_batdau_ban"):
            dl["ngay_batdau_ban"] = _ngay(dl["ngay_batdau_ban"], "sai_truong")
    if bang == "taikhoan":
        if dl.get("sotk_4socuoi") is not None and not re.fullmatch(r"\d{4}", str(dl["sotk_4socuoi"])):
            raise LoiBMC("sai_truong", 422, truong="sotk_4socuoi")
        if dl.get("loai") not in (None, *LOAI_TK):
            raise LoiBMC("sai_truong", 422, truong="loai")
    if bang == "nhanvien":
        if dl.get("tinhtrang") not in (None, "danglam", "danghi"):
            raise LoiBMC("sai_truong", 422, truong="tinhtrang")
        if dl.get("ngay_nghiviec"):
            dl["ngay_nghiviec"] = _ngay(dl["ngay_nghiviec"], "sai_truong")
    for k in ("ky_tcong", "dinhmuc_baobi", "songay_no"):
        if dl.get(k) is not None:
            if not isinstance(dl[k], int) or isinstance(dl[k], bool) or dl[k] < 0:
                raise LoiBMC("sai_truong", 422, truong=k)
    tro = {"congty_id": "congty", "kenh_id": "kenh", "taikhoan_ban_id": "taikhoan", "shop_id": "shop",
           "phapnhan_dungten_id": "congty", "sku_id": "sku", "combo_id": "sku"}
    for k, b in tro.items():
        if dl.get(k) is not None and not cn.execute(f"SELECT 1 FROM {b} WHERE id = ?", (dl[k],)).fetchone():
            raise LoiBMC("sai_truong", 422, truong=k)
    return dl


def _shop_trung(cn, moi: dict, ma: str | None = None) -> None:
    """QĐ1036: không có 02 shop trùng cả tên, kênh, tiền tệ. So với mọi bản còn hiệu lực hoặc sẽ có hiệu lực của mã khác, gồm cả shop đã ngừng dùng."""
    gon = lambda s: " ".join(unicodedata.normalize("NFC", s or "").split())          # như lúc tìm shop theo tên trong tệp
    kenh = lambda k: (r := cn.execute("SELECT ma FROM kenh WHERE id = ?", (k,)).fetchone()) and r[0]          # kênh có nhiều bản, mỗi bản 01 id
    nay = (gon(moi["ten"]), kenh(moi.get("kenh_id")), moi.get("tien_ma"))
    for ten, k, tien in cn.execute("SELECT ten, kenh_id, tien_ma FROM shop WHERE ma <> ? AND (hieuluc_den IS NULL OR hieuluc_den >= ?)", (ma or "", muigio.hom_nay())).fetchall():
        if (gon(ten), kenh(k), tien) == nay:
            raise LoiBMC("shop_trung", 409, ten=nay[0])


# ---------- so chữ, so theo mã (0.12.10 T1210-11; QĐ874, QĐ1094, QĐ1095, QĐ1116) ----------
# Màn dùng cùng quy tắc: `bmcGap`, `bmcGapTen` trong khối <BMC> của app.js.

def _bo_dau(s) -> str:
    s = unicodedata.normalize("NFD", str(s or "").lower().replace("đ", "d"))
    return unicodedata.normalize("NFC", "".join(c for c in s if not "\u0300" <= c <= "\u036f"))


def _gap(s) -> str:
    return "".join(c for c in _bo_dau(s) if unicodedata.category(c)[0] in "LNM")


def gap_ma(s) -> str:
    """Mã, barcode: bỏ dấu câu, khoảng trắng, hoa thường, dấu tiếng Việt; giữ chữ, số của mọi thứ tiếng. Bỏ xong ra rỗng thì giữ nguyên chữ."""
    return _gap(s) or str(s or "")


def _tu(s) -> Counter:
    """Các từ của 01 tên: chữ và số tách riêng, số lẻ giữ nguyên."""
    s = "".join(c if c in ".," or unicodedata.category(c)[0] in "LNM" else " " for c in _bo_dau(s))
    return Counter(x.replace(",", ".") for x in re.findall(r"\d+(?:[.,]\d+)*|[^\s\d.,]+", s))


def ten_gan_giong(a, b) -> bool:
    """QĐ874: 02 tên giống hệt sau khi gập như mã, hoặc tên ngắn có từ 02 từ, đủ mặt trong tên dài, tên dài thừa tối đa 01 từ (không kể thứ tự)."""
    if gap_ma(a) == gap_ma(b):
        return True
    ngan, dai = sorted((_tu(a), _tu(b)), key=lambda t: t.total())
    return ngan.total() >= 2 and dai.total() - ngan.total() <= 1 and not ngan - dai


def _hoi_ten(cn, bang: str, ten: str, da_hoi) -> None:
    """Tên gần giống mã đã có, kể cả mã ngừng dùng: hỏi, người thêm quyết. `da_hoi` = các mã người thêm đã thấy ở câu hỏi trước."""
    ds = {}
    for ma, cu in cn.execute(f"SELECT ma, ten FROM {bang} WHERE hieuluc_den IS NULL OR hieuluc_den > ? ORDER BY ma, phienban", (muigio.hom_nay(),)):
        if ma not in ds and ten_gan_giong(ten, cu):
            ds[ma] = cu
    if set(ds) - {str(x) for x in (da_hoi if isinstance(da_hoi, list) else ())}:
        raise LoiBMC("ten_gan_giong", 409, ds=[{"ma": m, "ten": t} for m, t in ds.items()])


_TRO_MA = {"shop_id": "shop", "combo_id": "sku", "sku_id": "sku"}


def _cung_ma(cot: str, gt) -> tuple[str, list]:
    """Điều kiện "cùng mã": mỗi lần "Thay đổi từ ngày" mã có thêm 01 `id`, nên cột trỏ danh mục so theo mã, không so theo `id`."""
    if gt is None or cot not in _TRO_MA:
        return f"{cot} IS ?", [gt]
    b = _TRO_MA[cot]
    return f"{cot} IN (SELECT id FROM {b} WHERE ma = (SELECT ma FROM {b} WHERE id = ?))", [gt]


def _hoi_ma_ngoai(cn, dong: dict, da_hoi) -> None:
    """Mã ngoài chỉ khác cách viết với mã đang ghép (hoặc ghép từ ngày sau) mặt hàng khác, cùng nguồn, cùng shop: hỏi. Không hỏi khi 02 mã đã từng cùng hiệu lực
    mà ghép khác nhau (người dùng đã trả lời), khi ghép cùng mặt hàng, với loại shop. `da_hoi` = các [mã ngoài, loại, mã] đã thấy ở câu hỏi trước."""
    if dong["doituong_loai"] == "shop":
        return
    dk, ts = _cung_ma("shop_id", dong.get("shop_id"))
    goc, hn = gap_ma(dong["ma_ngoai"]), muigio.hom_nay()
    vat = lambda d: (A10_BANG.get(d["doituong_loai"], "nguoi"), d["doituong_id"])
    ds = [d for d in _dict(cn, f"SELECT * FROM ghep_mangoai WHERE nguon IS ? AND {dk} AND doituong_id IS NOT NULL AND doituong_loai <> 'shop' ORDER BY hieuluc_tu, rowid", (dong["nguon"], *ts))
          if gap_ma(d["ma_ngoai"]) == goc]
    minh = [d for d in ds if d["ma_ngoai"] == dong["ma_ngoai"]]
    chung = lambda a, b: (b["hieuluc_den"] is None or a["hieuluc_tu"] < b["hieuluc_den"]) and (a["hieuluc_den"] is None or b["hieuluc_tu"] < a["hieuluc_den"])
    da_tra = {d["ma_ngoai"] for d in ds for m in minh if vat(d) != vat(m) and chung(d, m)}
    gan = [d for d in ds if d["ma_ngoai"] != dong["ma_ngoai"] and d["ma_ngoai"] not in da_tra and vat(d) != vat(dong)
           and (d["hieuluc_den"] is None or d["hieuluc_den"] > max(hn, dong["hieuluc_tu"]))]
    thay = {tuple(map(str, x)) for x in (da_hoi if isinstance(da_hoi, list) else ()) if isinstance(x, list)}
    if any((d["ma_ngoai"], d["doituong_loai"], d["doituong_id"]) not in thay for d in gan):
        ten = lambda d: _ten_ma(cn, "nguoi", d["doituong_id"]) if d["doituong_loai"] == "nguoi" else _ten_theo_ma(cn, A10_BANG[d["doituong_loai"]], d["doituong_id"])
        raise LoiBMC("ma_gan_giong", 409, ma_ngoai=dong["ma_ngoai"], chon=ten(dong)[0], ds=[
            {"ma_ngoai": d["ma_ngoai"], "loai": d["doituong_loai"], "id": d["doituong_id"], "ma": ten(d)[0], "ten": ten(d)[1],
             "tu": d["hieuluc_tu"] if d["hieuluc_tu"] > hn else None} for d in gan])


def _loi_csdl(e: Exception) -> LoiBMC:
    """Lưới an toàn trong lược đồ (danh sách mở rộng, CHECK) chặn → 422; chồng lấn hiệu lực → 409."""
    if isinstance(e, phienban.LoiPhienBan) and "chồng lấn" in str(e):
        return LoiBMC("chong_lan_hieuluc", 409)
    return LoiBMC("sai_truong", 422)


# ---------- số tăng dần, barcode ----------

def _so_ke(cn, bang: str, rong: int) -> str:
    a = cn.execute(f"SELECT max(CAST(ma AS INTEGER)) FROM {bang} WHERE ma GLOB '[0-9]*'").fetchone()[0] or 0
    b = cn.execute("SELECT max(CAST(json_extract(giatri_cu, '$.ma') AS INTEGER)) FROM dieuchinh"
                   " WHERE bang = ? AND truong = 'xoa'", (bang,)).fetchone()[0] or 0
    so = max(int(a), int(b)) + 1
    if so >= 10 ** rong:
        raise LoiBMC("het_so", 409)
    return f"{so:0{rong}d}"


def so_kiem_ean13(dau12: str) -> str:
    """Số kiểm EAN-13 (GS1): vị trí lẻ × 1, vị trí chẵn × 3, tính từ trái 12 số đầu."""
    if not re.fullmatch(r"\d{12}", dau12):
        raise ValueError("cần đúng 12 chữ số")
    tong = sum(int(c) * (1 if i % 2 == 0 else 3) for i, c in enumerate(dau12))
    return str((10 - tong % 10) % 10)


def _barcode_ke(cn) -> str:
    """Barcode nội bộ EAN-13 đầu `20` (dải lưu hành nội bộ GS1 – QĐ41, P2 CPO tự áp): `20` + 10 số tăng + 01 số kiểm."""
    a = cn.execute("SELECT max(CAST(substr(barcode, 3, 10) AS INTEGER)) FROM barcode WHERE nguon = 'noibo'"
                   " AND barcode GLOB '20[0-9]*' AND length(barcode) = 13").fetchone()[0] or 0
    b = cn.execute("SELECT max(CAST(substr(json_extract(giatri_cu, '$.dong[0].barcode'), 3, 10) AS INTEGER)) FROM dieuchinh"
                   " WHERE bang = 'barcode' AND truong = 'xoa'").fetchone()[0] or 0
    so = max(int(a), int(b)) + 1
    if so >= 10 ** 10:
        raise LoiBMC("het_so", 409)
    dau = f"20{so:010d}"
    return dau + so_kiem_ean13(dau)


# ---------- đọc ----------

def _dang(cn, bang: str, ma: str) -> dict | None:
    """Phiên bản đang dùng của mã: hiệu lực hôm nay, không có thì phiên bản lớn nhất."""
    hn = muigio.hom_nay()
    ds = _dict(cn, f"SELECT * FROM {bang} WHERE ma = ? ORDER BY phienban DESC", (ma,))
    for d in ds:
        if (d["hieuluc_tu"] or "") <= hn and (d["hieuluc_den"] is None or d["hieuluc_den"] > hn):
            return d
    return ds[0] if ds else None


def _dong(cn, bang: str, id_: str) -> dict:
    ds = _dict(cn, f"SELECT * FROM {bang} WHERE id = ?", (id_,))
    if not ds:
        raise LoiBMC("khong_co", 404)
    return ds[0]


def chua_ghep(cn) -> list[dict]:
    """Mã ngoài chưa ghép (QĐ873 (2), CPO tự quyết; CDA phiếu 26 mục 5): bộ (nguồn, mã shop, mã ngoài) có trong A10 mà không
    còn dòng nào đang hiệu lực hôm nay có `doituong_id`; mỗi bộ 01 dòng (dòng mới nhất). Từ 0.12.8 cộng mã B03 chưa có ở A10."""
    hn, shop = muigio.hom_nay(), dict(cn.execute("SELECT id, ma FROM shop"))
    moi, co = {}, set()
    for d in _dict(cn, "SELECT * FROM ghep_mangoai ORDER BY hieuluc_tu DESC, tao_luc DESC"):
        k = d["nguon"], shop.get(d["shop_id"]), d["ma_ngoai"]
        moi.setdefault(k, d)
        if d["doituong_id"] is not None and d["hieuluc_tu"] <= hn and (d["hieuluc_den"] is None or d["hieuluc_den"] > hn):
            co.add(k)
    return sorted((d for k, d in moi.items() if k not in co), key=lambda d: d["ma_ngoai"] or "")


_BANG_DT = {"sku": "sku", "combo": "sku", "taikhoan": "taikhoan", "kho": "kho", "shop": "shop", "nguoi": "nguoi"}


def _ten_ma(cn, bang: str, id_) -> tuple:
    """(mã, tên) của 01 dòng danh mục theo `id` – để giao diện hiện mã + tên, không hiện `id` (T126-02)."""
    if not id_:
        return None, None
    r = cn.execute(f"SELECT ma, ten FROM {bang} WHERE id = ?", (id_,)).fetchone()
    return (r[0], r[1]) if r else (None, None)


def _ten_theo_ma(cn, bang: str, ma) -> tuple:
    """(mã, tên) theo khóa bền `ma` (A10, QĐ142): ưu tiên phiên bản đang hiệu lực hôm nay, không có thì phiên bản mới nhất."""
    if not ma:
        return None, None
    hn = muigio.hom_nay()
    r = cn.execute(f"SELECT ma, ten FROM {bang} WHERE ma = ? ORDER BY (hieuluc_tu <= ? AND (hieuluc_den IS NULL OR hieuluc_den > ?))"
                   " DESC, hieuluc_tu DESC LIMIT 1", (ma, hn, hn)).fetchone()
    return (r[0], r[1]) if r else (None, None)


def _kem_ten(cn, ten: str, ds: list[dict]) -> list[dict]:
    """Bảng ghép, giá vốn tạm: thêm mã + tên của dòng được trỏ (0.12.6 T126-02 – màn 06 cột "Ghép với")."""
    for d in ds:
        if ten == "mangoai":
            bang = _BANG_DT.get(d.get("doituong_loai") or "")
            loai = d.get("doituong_loai")
            d["doituong_ma"], d["doituong_ten"] = (_ten_ma(cn, bang, d.get("doituong_id")) if loai == "nguoi"
                                                   else _ten_theo_ma(cn, bang, d.get("doituong_id"))) if bang else (None, None)
            d["shop_ma"], d["shop_ten"] = _ten_ma(cn, "shop", d.get("shop_id"))
        elif ten == "combo":
            d["combo_ma"], d["combo_ten"] = _ten_ma(cn, "sku", d.get("combo_id"))
            d["sku_ma"], d["sku_ten"] = _ten_ma(cn, "sku", d.get("sku_id"))
        elif ten in ("barcode", GIAVON):
            d["sku_ma"], d["sku_ten"] = _ten_ma(cn, "sku", d.get("sku_id"))
    return ds


def _dang_hl(bang: str) -> str:
    return f"SELECT COUNT(*) FROM {bang} WHERE hieuluc_tu <= ? AND (hieuluc_den IS NULL OR hieuluc_den > ?)"


def combo_thieu(cn) -> list[dict]:
    """SKU loại combo đang dùng mà không có dòng thành phần nào đang hiệu lực hôm nay (bản vẽ GĐ 1: ô "Combo thiếu thành phần")."""
    hn = muigio.hom_nay()
    ma_ds = [r[0] for r in cn.execute("SELECT DISTINCT ma FROM sku WHERE loai = 'combo'")]
    kq = []
    for m in ma_ds:
        d = _dang(cn, "sku", m)
        if not d or d.get("trangthai") != "dung" or d.get("loai") != "combo":
            continue
        ids = _ids_cua_ma(cn, "sku", m)
        co = cn.execute(f"SELECT 1 FROM combo_thanhphan WHERE combo_id IN ({','.join('?' * len(ids))}) AND hieuluc_tu <= ?"
                        " AND (hieuluc_den IS NULL OR hieuluc_den > ?) LIMIT 1", (*ids, hn, hn)).fetchone()
        if not co:
            kq.append({"ma": d["ma"], "ten": d.get("ten")})
    return kq


# Danh sách mở rộng giao diện dùng làm ô chọn (giá trị ngoài danh sách bị trigger chặn → 422); mục có `*` (file_*) bỏ khỏi ô chọn.
DS_CHON = ("ds_tien", "ds_thitruong", "ds_loai_kenh", "ds_nguon_mangoai", "ds_nhom_khoanchi", "ds_nhom_lydo_shopchet")


def tong_hop() -> dict:
    """Số dòng từng danh mục (cột trái) + 03 ô số đầu màn 06 (bản vẽ GĐ 1): SKU đang dùng / tổng, mã ngoài chưa ghép,
    combo thiếu thành phần. Danh mục có mã đếm số mã (mỗi mã 01 dòng, bản đang dùng); bảng ghép đếm dòng đang hiệu lực."""
    cn = _mo()
    hn = muigio.hom_nay()
    try:
        so = {}
        for k, (bang, *_x) in DM.items():
            so[k] = cn.execute(f"SELECT COUNT(DISTINCT ma) FROM {bang}").fetchone()[0]
        for k, (bang, *_x) in GHEP.items():
            so[k] = cn.execute(_dang_hl(bang), (hn, hn)).fetchone()[0]
        so[GIAVON] = cn.execute("SELECT COUNT(DISTINCT s.ma) FROM giavon_chiec g JOIN sku s ON s.id = g.sku_id WHERE g.loai_gia = 'tam'").fetchone()[0]
        sku = [d for d in (_dang(cn, "sku", r[0]) for r in cn.execute("SELECT DISTINCT ma FROM sku")) if d]
        ds = {k: [x for x in dsmorong.doc(cn, k) if isinstance(x, str) and "*" not in x] for k in DS_CHON}
        return {"so": so, "sku_dung": sum(1 for d in sku if d.get("trangthai") == "dung"), "sku_tong": len(sku),
                "chua_ghep": len(chua_ghep(cn)), "combo_thieu": combo_thieu(cn), "ds": ds}
    finally:
        cn.close()


def danh_sach(ten: str, tim: str | None = None, trangthai: str | None = None) -> dict:
    bang = bang_cua(ten)
    cn = _mo()
    them = {}
    try:
        if ten == "mangoai":
            cg = chua_ghep(cn)
            them["chua_ghep"] = len(cg)
        if ten == "mangoai" and trangthai == "chuaghep":
            ds = cg
        elif ten in DM:
            ma_ds = [r[0] for r in cn.execute(f"SELECT DISTINCT ma FROM {bang} ORDER BY ma")]
            ds = [d for d in (_dang(cn, bang, m) for m in ma_ds) if d]
        elif ten == GIAVON:
            ds = _dict(cn, "SELECT * FROM giavon_chiec WHERE loai_gia = 'tam' ORDER BY sku_id, hieuluc_tu DESC")
        else:
            ds = _dict(cn, f"SELECT * FROM {bang} ORDER BY tao_luc DESC")
        if ten in GHEP or ten == GIAVON:
            ds = _kem_ten(cn, ten, ds)
    finally:
        cn.close()
    if trangthai in ("dung", "ngung"):
        ds = [d for d in ds if d.get("trangthai") == trangthai]
    if tim:
        gon = gap_ma if _gap(tim) else str          # chữ tìm toàn dấu câu: so nguyên chữ
        m, t = gon(tim.strip()), _bo_dau(tim.strip())
        ds = [d for d in ds if any(m in gon(d.get(k) or "") for k in ("ma", "barcode", "ma_ngoai", "sku_ma", "doituong_ma", "combo_ma"))
              or any(t in _bo_dau(d.get(k)) for k in ("ten", "sku_ten", "doituong_ten", "combo_ten"))]
    return {"ds": ds, "tong": len(ds), **them}


def _ids_cua_ma(cn, bang: str, ma: str) -> list[str]:
    return [r[0] for r in cn.execute(f"SELECT id FROM {bang} WHERE ma = ?", (ma,))]


def lich_su(ten: str, id_: str) -> dict:
    bang = bang_cua(ten)
    cn = _mo()
    try:
        if ten in DM:
            d = _dict(cn, f"SELECT ma FROM {bang} WHERE id = ?", (id_,))
            ma = d[0]["ma"] if d else None
            if ma is None:
                xoa = cn.execute("SELECT json_extract(giatri_cu, '$.ma') FROM dieuchinh WHERE bang = ? AND dong_id = ?"
                                 " AND truong = 'xoa'", (bang, id_)).fetchone()
                ma = xoa[0] if xoa else None
            if ma is None:
                raise LoiBMC("khong_co", 404)
            ids = _ids_cua_ma(cn, bang, ma)
            pb = _dict(cn, f"SELECT id, phienban, hieuluc_tu, hieuluc_den, trangthai FROM {bang} WHERE ma = ? ORDER BY phienban",
                       (ma,))
            ch = ",".join("?" for _ in ids) or "NULL"
            c20 = _dict(cn, f"SELECT * FROM dieuchinh WHERE bang = ? AND (dong_id IN ({ch}) OR (truong = 'xoa'"
                        " AND json_extract(giatri_cu, '$.ma') = ?)) ORDER BY sua_luc, rowid", (bang, *ids, ma))
            return {"ma": ma, "phienban": pb, "ds": c20}
        c20 = _dict(cn, "SELECT * FROM dieuchinh WHERE bang = ? AND dong_id = ? ORDER BY sua_luc, rowid", (bang, id_))
        return {"phienban": [], "ds": c20}
    finally:
        cn.close()


# ---------- chỗ trỏ (xóa hẳn) ----------

def dem_cho_tro(cn, bang: str, ids: list[str], ma: str | None, ten: str | None = None) -> int:
    """Số dòng đang trỏ tới các `id` (mọi phiên bản của mã): khóa ngoại cùng tệp (đọc lược đồ, không ghi tay) + cột loại K
    + A10 `doituong_id` + tệp Ketnoi. Dò JSON theo chuỗi có nháy nên trùng chữ ở danh mục khác cũng tính – nghiêng về an toàn
    (chỉ chặn xóa hẳn, người dùng vẫn Ngừng dùng được)."""
    if not ids:
        return 0
    giatri = [*ids, *([ma] if ma else [])]
    ch_id = ",".join("?" for _ in ids)
    tong = 0
    bang_ds = [r[0] for r in cn.execute("SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'")]
    for t in bang_ds:
        for fk in cn.execute(f"PRAGMA foreign_key_list({t})").fetchall():
            if fk[2] != bang:
                continue
            sql = f"SELECT count(*) FROM {t} WHERE {fk[3]} IN ({ch_id})"
            ts = list(ids)
            if t == bang:
                sql += f" AND id NOT IN ({ch_id})"
                ts += ids
            tong += cn.execute(sql, ts).fetchone()[0]
    for t, c, la_json in LOAI_K:
        for v in giatri:
            if la_json:
                tong += cn.execute(f"SELECT count(*) FROM {t} WHERE {c} LIKE ?", (f'%"{v}"%',)).fetchone()[0]
            else:
                tong += cn.execute(f"SELECT count(*) FROM {t} WHERE {c} = ?", (v,)).fetchone()[0]
    loai = A10_THEO.get(ten or "")
    if loai:
        ch_l = ",".join("?" for _ in loai)
        tong += cn.execute(f"SELECT count(*) FROM ghep_mangoai WHERE doituong_loai IN ({ch_l}) AND doituong_id IN"
                           f" ({','.join('?' for _ in giatri)})", (*loai, *giatri)).fetchone()[0]
    if bang in VIECNEN_TRO:
        vn = ketnoi.mo("Viecnen")
        try:
            co = {r[0] for r in vn.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
            for t, c in VIECNEN_TRO[bang]:
                if t in co:
                    tong += vn.execute(f"SELECT count(*) FROM {t} WHERE {c} IN ({','.join('?' for _ in giatri)})",
                                       giatri).fetchone()[0]
        finally:
            vn.close()
    if bang == "shop":
        kn = ketnoi.mo("Ketnoi")
        try:
            tong += kn.execute(f"SELECT count(*) FROM ketnoi WHERE shop_id IN ({','.join('?' for _ in giatri)})",
                               giatri).fetchone()[0]
        finally:
            kn.close()
    return tong


# ---------- ghi: danh mục có mã ----------

def _nhan(dl: dict, duoc: tuple) -> dict:
    la = sorted(set(dl) - set(duoc))
    if la:
        raise LoiBMC("sai_truong", 422, truong=la[0])
    return {k: dl[k] for k in duoc if k in dl}


def them(ten: str, dl: dict, nguoi: dict) -> dict:
    if ten in GHEP:
        return them_ghep(ten, dl, nguoi)
    if ten == GIAVON:
        return them_giavon(dl, nguoi)
    bang, rong, loigo, tungay = DM.get(ten) or (bang_cua(ten),)
    duoc = (*loigo, *tungay, "hieuluc_tu")
    if ten == "nhanvien":
        duoc += ("nguoi_id",)
    dl = dict(dl or {})
    da_hoi = dl.pop("da_hoi", None)
    dong = _nhan(dl, duoc)
    if "ten" not in dong:
        raise LoiBMC("sai_truong", 422, truong="ten")
    if ten == "sku" and not dong.get("loai"):   # CDA L6 bổ sung (QĐ48): thêm SKU bắt buộc khai loại
        raise LoiBMC("sai_truong", 422, truong="loai")
    cn = _mo()
    try:
        with phienban.giao_dich(cn):
            dong = _kiem_dong(cn, bang, dong)
            dong["hieuluc_tu"] = _ngay(dong["hieuluc_tu"], "sai_truong") if dong.get("hieuluc_tu") else muigio.hom_nay()
            if ten == "shop":
                _shop_trung(cn, dong)
            if dong.get("tinhtrang", "") is None:   # để trống thì theo mặc định của bảng, "Đang làm" (QĐ1129)
                del dong["tinhtrang"]
            _hoi_ten(cn, bang, dong["ten"], da_hoi)
            if ten == "nhanvien":   # CDA L3 (QĐ108, QĐ98): chọn hoặc tạo A18 trong cùng giao dịch, `nguoi_id` bắt buộc
                if dong.get("nguoi_id"):
                    if not cn.execute("SELECT 1 FROM nguoi WHERE id = ?", (dong["nguoi_id"],)).fetchone():
                        raise LoiBMC("sai_truong", 422, truong="nguoi_id")
                else:
                    dong["nguoi_id"] = songuoi.them(cn, dong["ten"], "nhanvien", str(nguoi["khai"]))["id"]
            ma = _so_ke(cn, bang, rong)
            dong.update(ma=ma, nguoi_khai=str(nguoi["khai"]))
            if ten == "sku":
                dong["ma_hienthi"] = ma   # H2: mã hiển thị = mã chuẩn, cùng 01 số
            try:
                id_ = phienban.them(cn, bang, dong)
            except (phienban.LoiPhienBan, sqlite3.IntegrityError) as e:
                raise _loi_csdl(e) from None
            _c20(cn, nguoi, bang, id_, "them", None, {k: v for k, v in dong.items() if k != "id"})
    finally:
        cn.close()
    kq = {"id": id_, "ma": ma}
    if ten == "sku":
        kq["ma_hienthi"] = ma
    return kq


def sua(ten: str, id_: str, dl: dict, nguoi: dict) -> dict:
    if ten not in DM:
        bang_cua(ten)
        raise LoiBMC("sai_truong", 422, truong="kieu")
    bang, _rong, loigo, tungay = DM[ten]
    kieu, thaydoi = dl.get("kieu"), dl.get("thaydoi")
    if kieu not in ("loigo", "tungay") or not isinstance(thaydoi, dict) or not thaydoi:
        raise LoiBMC("sai_truong", 422, truong="kieu")
    cam = sorted(set(thaydoi) & set(CAM_SUA))
    if cam:
        raise LoiBMC("sai_truong", 422, truong=cam[0])
    cn = _mo()
    try:
        with phienban.giao_dich(cn):
            cu = _dong(cn, bang, id_)
            moi_nhat = cn.execute(f"SELECT max(phienban) FROM {bang} WHERE ma = ?", (cu["ma"],)).fetchone()[0]
            if dl.get("phienban") is None or str(dl.get("phienban")) != str(cu["phienban"]) or cu["phienban"] != moi_nhat:
                raise LoiBMC("da_doi", 409)   # H7: 02 người sửa cùng lúc
            duoc = loigo if kieu == "loigo" else tungay
            if ten == "sku" and cu.get("loai") is None:   # CDA L6 dòng cũ: bắt chọn loại ở cả 02 kiểu
                if not thaydoi.get("loai"):
                    raise LoiBMC("sai_truong", 422, truong="loai")
                duoc = (*duoc, "loai")
            doi = _kiem_dong(cn, bang, _nhan(thaydoi, duoc))
            if "ten" in doi and doi["ten"] is None:
                raise LoiBMC("sai_truong", 422, truong="ten")
            if ten == "shop" and any(k in doi and doi[k] != cu[k] for k in ("ten", "kenh_id", "tien_ma")):          # đổi phần khác thì shop trùng đã có từ trước vẫn sửa được
                _shop_trung(cn, cu | doi, cu["ma"])
            truong = f"{kieu}:{','.join(sorted(doi))}"
            try:
                if kieu == "loigo":
                    c20 = phienban.sua(cn, bang, id_, doi, {"truong": truong, "nguoi_loai": nguoi["loai"],
                                                            "nguoi_id": nguoi["id"]})
                    kq_id = id_
                else:
                    tu = _ngay(dl.get("tu_ngay"))
                    if tu <= (cu["hieuluc_tu"] or ""):
                        raise LoiBMC("tu_ngay_sai", 422)
                    kq_id = phienban.phienban_moi(cn, bang, cu["ma"], tu, doi, str(nguoi["khai"]))
                    c20 = _c20(cn, nguoi, bang, kq_id, truong, {k: cu.get(k) for k in doi}, doi, f"từ ngày {tu}")
            except phienban.LoiPhienBan as e:
                raise (LoiBMC("tu_ngay_sai", 422) if kieu == "tungay" else _loi_csdl(e)) from None
            except sqlite3.IntegrityError as e:
                raise _loi_csdl(e) from None
            pb = cn.execute(f"SELECT phienban FROM {bang} WHERE id = ?", (kq_id,)).fetchone()[0]
    finally:
        cn.close()
    return {"id": kq_id, "phienban": pb, "dieuchinh_id": c20}


def doi_trangthai(ten: str, id_: str, moi: str, nguoi: dict) -> dict:
    """Ngừng dùng / Dùng lại: đổi `trangthai` mọi phiên bản của mã (QĐ38). Đã ở trạng thái đó → trả kết quả cũ (H12)."""
    if ten not in DM:
        bang_cua(ten)
        raise LoiBMC("sai_truong", 422, truong="trangthai")
    bang = DM[ten][0]
    cn = _mo()
    try:
        with phienban.giao_dich(cn):
            cu = _dong(cn, bang, id_)
            ids = [r[0] for r in cn.execute(f"SELECT id FROM {bang} WHERE ma = ? AND trangthai <> ?", (cu["ma"], moi))]
            if not ids:
                return {"kq": moi, "trung": True}
            for i in ids:
                phienban.sua(cn, bang, i, {"trangthai": moi})
            c20 = _c20(cn, nguoi, bang, id_, "ngung" if moi == "ngung" else "dunglai", {"trangthai": cu["trangthai"]},
                       {"trangthai": moi})
    finally:
        cn.close()
    return {"kq": moi, "dieuchinh_id": c20}


def xoa(ten: str, id_: str, nguoi: dict) -> dict:
    """Xóa hẳn khi chưa dùng (QĐ864 mục 9.1 A). Đã dùng → 409 `da_dung` + `so_cho_tro`; không tự đổi thành Ngừng (H5)."""
    bang = bang_cua(ten)
    if ten == GIAVON:
        raise LoiBMC("khong_xoa", 422)   # CDA L2: giá vốn tạm không xóa hẳn, đổi giá = dòng mới
    cn = _mo()
    try:
        with phienban.giao_dich(cn):
            if not cn.execute(f"SELECT 1 FROM {bang} WHERE id = ?", (id_,)).fetchone():
                cu = cn.execute("SELECT id FROM dieuchinh WHERE bang = ? AND dong_id = ? AND truong = 'xoa' AND con_hieuluc = 1",
                                (bang, id_)).fetchone()
                if cu:
                    return {"kq": "da_xoa", "dieuchinh_id": cu[0], "trung": True}   # H12: gửi lại lần 2
                raise LoiBMC("khong_co", 404)
            if ten in DM:
                ma = _dong(cn, bang, id_)["ma"]
                dong = _dict(cn, f"SELECT * FROM {bang} WHERE ma = ? ORDER BY phienban", (ma,))
                so = dem_cho_tro(cn, bang, [d["id"] for d in dong], ma, ten)
            else:
                ma = None
                dong = [_dong(cn, bang, id_)]
                # Bảng ghép: xóa hẳn chỉ khi chưa có lô nạp nào xong từ lúc tạo ghép (mục 9.1); có thì "Bỏ ghép"
                so = cn.execute("SELECT count(*) FROM lonap WHERE trangthai = 'xong' AND COALESCE(xong_luc, tao_luc) >= ?",
                                (dong[0]["tao_luc"] or "",)).fetchone()[0]
            if so:
                raise LoiBMC("da_dung", 409, so_cho_tro=so)
            try:
                for d in reversed(dong):
                    cn.execute(f"DELETE FROM {bang} WHERE id = ?", (d["id"],))
            except sqlite3.IntegrityError:
                raise LoiBMC("da_dung", 409, so_cho_tro=1) from None
            c20 = _c20(cn, nguoi, bang, id_, "xoa", {"ma": ma, "dong": dong}, None)
    finally:
        cn.close()
    return {"kq": "da_xoa", "dieuchinh_id": c20}


# ---------- ghi: bảng ghép, giá vốn tạm ----------

def _chong_lan_ghep(cn, bang: str, khoa: dict, tu: str, den: str | None, tru_id: str | None = None) -> bool:
    dk = [_cung_ma(k, v) for k, v in khoa.items()]
    sql = (f"SELECT 1 FROM {bang} WHERE {' AND '.join(x for x, _ in dk)} AND (hieuluc_den IS NULL OR hieuluc_den > ?)"
           " AND (? IS NULL OR hieuluc_tu < ?)")
    ts = [*(v for _, t in dk for v in t), tu, den, den]
    if tru_id:
        sql += " AND id <> ?"
        ts.append(tru_id)
    return bool(cn.execute(sql + " LIMIT 1", ts).fetchone())


def _loai_sku(cn, sku_id: str) -> str | None:
    d = cn.execute("SELECT ma FROM sku WHERE id = ?", (sku_id,)).fetchone()
    dang = _dang(cn, "sku", d[0]) if d else None
    return dang["loai"] if dang else None


def _khoa_ben(cn, loai: str, gt) -> str:
    """A10: đổi chỗ trỏ về khóa bền (QĐ142) – `ma` của danh mục (nhận `ma`, hoặc id 01 phiên bản bất kỳ thì đổi ra `ma`);
    `nguoi` → id A18. Không có dòng nào → 422 sai_truong (QĐ864 S5: không ghi chỗ trỏ rỗng)."""
    gt = str(gt)
    if loai == "nguoi":
        if cn.execute("SELECT 1 FROM nguoi WHERE id = ? LIMIT 1", (gt,)).fetchone():
            return gt
        raise LoiBMC("sai_truong", 422, truong="doituong_id")
    bang = A10_BANG[loai]
    d = cn.execute(f"SELECT ma FROM {bang} WHERE ma = ? LIMIT 1", (gt,)).fetchone() \
        or cn.execute(f"SELECT ma FROM {bang} WHERE id = ? LIMIT 1", (gt,)).fetchone()
    if not d:
        raise LoiBMC("sai_truong", 422, truong="doituong_id")
    return d[0]


def them_ghep(ten: str, dl: dict, nguoi: dict) -> dict:
    bang, duoc, khoa = GHEP[ten]
    tu_sinh = bool((dl or {}).get("tu_sinh")) if ten == "barcode" else False
    dong = _nhan({k: v for k, v in (dl or {}).items() if k not in ("tu_sinh", "da_hoi")}, (*duoc, "hieuluc_tu"))
    cn = _mo()
    try:
        with phienban.giao_dich(cn):
            dong = _kiem_dong(cn, bang, dong)
            dong["hieuluc_tu"] = _ngay(dong["hieuluc_tu"], "sai_truong") if dong.get("hieuluc_tu") else muigio.hom_nay()
            if ten == "barcode":
                if not dong.get("sku_id"):
                    raise LoiBMC("sai_truong", 422, truong="sku_id")
                if tu_sinh:
                    dong["barcode"], dong["nguon"] = _barcode_ke(cn), "noibo"
                else:
                    if not re.fullmatch(r"\d{8,14}", str(dong.get("barcode") or "")):
                        raise LoiBMC("sai_truong", 422, truong="barcode")
                    dong["nguon"] = "nhacungcap"
                dk, ts = _cung_ma("sku_id", dong["sku_id"])
                khac = cn.execute(f"SELECT 1 FROM barcode WHERE barcode = ? AND NOT {dk} AND (hieuluc_den IS NULL"
                                  " OR hieuluc_den > ?) LIMIT 1", (dong["barcode"], *ts, dong["hieuluc_tu"])).fetchone()
                if khac:
                    raise LoiBMC("barcode_trung", 409)
            elif ten == "combo":
                if not dong.get("combo_id") or not dong.get("sku_id") or dong["combo_id"] == dong["sku_id"]:
                    raise LoiBMC("sai_truong", 422, truong="sku_id")
                if _loai_sku(cn, dong["combo_id"]) != "combo":
                    raise LoiBMC("sai_truong", 422, truong="combo_id")
                if _loai_sku(cn, dong["sku_id"]) == "combo":   # combo chứa combo → từ chối (Bangdulieu màn 06)
                    raise LoiBMC("sai_truong", 422, truong="sku_id")
                if not isinstance(dong.get("so_chiec"), int) or isinstance(dong["so_chiec"], bool) or dong["so_chiec"] < 1:
                    raise LoiBMC("sai_truong", 422, truong="so_chiec")
            else:
                for k in ("nguon", "ma_ngoai", "doituong_loai", "doituong_id"):
                    if not dong.get(k):
                        raise LoiBMC("sai_truong", 422, truong=k)
                if dong["doituong_loai"] not in DOITUONG_A10:
                    raise LoiBMC("sai_truong", 422, truong="doituong_loai")
                dong["doituong_id"] = _khoa_ben(cn, dong["doituong_loai"], dong["doituong_id"])
            k = {c: dong.get(c) for c in khoa}
            if _chong_lan_ghep(cn, bang, k, dong["hieuluc_tu"], None):
                raise LoiBMC("chong_lan_hieuluc", 409)
            if ten == "mangoai":
                _hoi_ma_ngoai(cn, dong, (dl or {}).get("da_hoi"))
            dong.update(id=maso.tao(), nguoi_khai=str(nguoi["khai"]), tao_luc=_bay_gio())
            cot = list(dong)
            try:
                cn.execute(f"INSERT INTO {bang} ({', '.join(cot)}) VALUES ({', '.join('?' for _ in cot)})", [dong[c] for c in cot])
            except sqlite3.IntegrityError as e:
                raise _loi_csdl(e) from None
            _c20(cn, nguoi, bang, dong["id"], "them", None, {c: v for c, v in dong.items() if c != "id"})
    finally:
        cn.close()
    kq = {"id": dong["id"]}
    if ten == "barcode":
        kq["barcode"] = dong["barcode"]
    return kq


def bo_ghep(ten: str, id_: str, den_ngay, nguoi: dict) -> dict:
    """"Bỏ ghép" = đóng `hieuluc_den` (giữ dòng – số đã nạp có thể đã khớp qua ghép này; mục 9.1, H8)."""
    if ten not in GHEP:
        bang_cua(ten)
        raise LoiBMC("sai_truong", 422, truong="den_ngay")
    bang = GHEP[ten][0]
    den = _ngay(den_ngay) if den_ngay else muigio.hom_nay()
    cn = _mo()
    try:
        with phienban.giao_dich(cn):
            cu = _dong(cn, bang, id_)
            if cu["hieuluc_den"] is not None and cu["hieuluc_den"] <= den:
                return {"kq": "da_bo", "trung": True}
            if den <= cu["hieuluc_tu"]:
                raise LoiBMC("tu_ngay_sai", 422)
            cn.execute(f"UPDATE {bang} SET hieuluc_den = ? WHERE id = ?", (den, id_))
            c20 = _c20(cn, nguoi, bang, id_, "boghep", {"hieuluc_den": cu["hieuluc_den"]}, {"hieuluc_den": den})
    finally:
        cn.close()
    return {"kq": "da_bo", "dieuchinh_id": c20}


def them_giavon(dl: dict, nguoi: dict) -> dict:
    """C19 giá vốn tạm (QĐ43, CDA L2): theo `sku_id`, `loai_gia` = tam; đổi giá = dòng mới từ ngày, đóng dòng trước."""
    dong = _nhan(dl or {}, ("sku_id", "gia_chiec", "tien_ma", "hieuluc_tu"))
    g = dong.get("gia_chiec")
    if not isinstance(g, int) or isinstance(g, bool) or g < 0:
        raise LoiBMC("sai_truong", 422, truong="gia_chiec")
    cn = _mo()
    try:
        with phienban.giao_dich(cn):
            dong = _kiem_dong(cn, "giavon_chiec", dong)
            if not dong.get("sku_id"):
                raise LoiBMC("sai_truong", 422, truong="sku_id")
            from maychu.dulieu import dsmorong
            try:
                dsmorong.kiem(cn, "ds_tien", dong.get("tien_ma"))
            except ValueError:
                raise LoiBMC("sai_truong", 422, truong="tien_ma") from None
            tu = _ngay(dong["hieuluc_tu"], "sai_truong") if dong.get("hieuluc_tu") else muigio.hom_nay()
            dk, ts = _cung_ma("sku_id", dong["sku_id"])
            chua_dong = cn.execute(f"SELECT id, hieuluc_tu, gia_chiec FROM giavon_chiec WHERE {dk} AND loai_gia = 'tam'"
                                   " AND hieuluc_den IS NULL ORDER BY hieuluc_tu DESC", ts).fetchall()          # dữ liệu cũ có thể còn 02 giá chưa đóng: đóng hết
            dang = chua_dong[0] if chua_dong else None
            if dang and (dang[1] or "") >= tu:
                raise LoiBMC("tu_ngay_sai", 422)
            for d in chua_dong:
                cn.execute("UPDATE giavon_chiec SET hieuluc_den = ? WHERE id = ?", (tu, d[0]))
            moi = {"id": maso.tao(), "sku_id": dong["sku_id"], "loai_gia": "tam", "phuongphap": "nhaptay", "gia_chiec": g,
                   "tien_ma": dong.get("tien_ma"), "nguoi_khai": str(nguoi["khai"]), "hieuluc_tu": tu, "tinh_luc": _bay_gio()}
            cot = list(moi)
            cn.execute(f"INSERT INTO giavon_chiec ({', '.join(cot)}) VALUES ({', '.join('?' for _ in cot)})", [moi[c] for c in cot])
            c20 = _c20(cn, nguoi, "giavon_chiec", moi["id"], "giavon", {"gia_chiec": dang[2] if dang else None},
                       {"gia_chiec": g, "hieuluc_tu": tu})
    finally:
        cn.close()
    return {"id": moi["id"], "dieuchinh_id": c20}


# ---------- hoàn tác ----------

def hoan_tac(ten: str, dieuchinh_id: str, nguoi: dict) -> dict:
    """Hoàn tác 01 thao tác theo dòng C20 (H6): xóa → trả đúng các dòng cũ (S13, `so_da_cap` nếu mã đã có lại); sửa lỗi gõ,
    ngừng / dùng lại, bỏ ghép → trả giá trị cũ. Thêm, đổi từ ngày, giá vốn: không hoàn tác ở đây (Xóa / đổi tiếp)."""
    bang = bang_cua(ten)
    cn = _mo()
    try:
        with phienban.giao_dich(cn):
            c = _dict(cn, "SELECT * FROM dieuchinh WHERE id = ? AND bang = ?", (dieuchinh_id, bang))
            if not c:
                raise LoiBMC("khong_co", 404)
            c = c[0]
            if c["hoantac_boi_id"]:
                raise LoiBMC("da_hoantac", 409)
            truong = c["truong"] or ""
            cu = json.loads(c["giatri_cu"]) if c["giatri_cu"] else None
            moi = json.loads(c["giatri_moi"]) if c["giatri_moi"] else None
            if truong == "xoa":
                if cu.get("ma") and cn.execute(f"SELECT 1 FROM {bang} WHERE ma = ?", (cu["ma"],)).fetchone():
                    raise LoiBMC("so_da_cap", 409)
                for d in cu["dong"]:
                    if cn.execute(f"SELECT 1 FROM {bang} WHERE id = ?", (d["id"],)).fetchone():
                        raise LoiBMC("so_da_cap", 409)
                    if ten in DM:
                        phienban.them(cn, bang, d)
                    else:
                        if _chong_lan_ghep(cn, bang, {x: d.get(x) for x in GHEP[ten][2]}, d["hieuluc_tu"], d["hieuluc_den"]):          # mã đã được ghép lại sau khi xóa
                            raise LoiBMC("chong_lan_hieuluc", 409)
                        cot = list(d)
                        cn.execute(f"INSERT INTO {bang} ({', '.join(cot)}) VALUES ({', '.join('?' for _ in cot)})",
                                   [d[k] for k in cot])
            elif truong in ("ngung", "dunglai") and ten in DM:
                ma = _dong(cn, bang, c["dong_id"])["ma"]
                for i in _ids_cua_ma(cn, bang, ma):
                    phienban.sua(cn, bang, i, {"trangthai": cu["trangthai"]})
            elif truong.startswith("loigo:") and ten in DM:
                hien = _dong(cn, bang, c["dong_id"])
                if any(hien.get(k) != v for k, v in moi.items()):
                    raise LoiBMC("da_doi", 409)
                phienban.sua(cn, bang, c["dong_id"], cu)
            elif truong == "boghep" and ten in GHEP:
                hien = _dong(cn, bang, c["dong_id"])
                k = {x: hien.get(x) for x in GHEP[ten][2]}
                if _chong_lan_ghep(cn, bang, k, hien["hieuluc_tu"], cu["hieuluc_den"], c["dong_id"]):
                    raise LoiBMC("chong_lan_hieuluc", 409)
                cn.execute(f"UPDATE {bang} SET hieuluc_den = ? WHERE id = ?", (cu["hieuluc_den"], c["dong_id"]))
            else:
                raise LoiBMC("khong_hoantac", 422)
            moi_id = _c20(cn, nguoi, bang, c["dong_id"], "hoantac", {"dieuchinh_id": dieuchinh_id}, None)
            cn.execute("UPDATE dieuchinh SET hoantac_boi_id = ?, con_hieuluc = 0 WHERE id = ?", (moi_id, dieuchinh_id))
    finally:
        cn.close()
    return {"kq": "da_hoantac", "dieuchinh_id": moi_id}


# ---------- chống gửi trùng (H12) ----------

GIU_GIAY = 600
_DA_GUI: dict = {}
_KHOA_GUI = threading.Lock()


def chong_gui(khoa: str | None, viec: str, ham):
    """`khoa_gui` của giao diện (mỗi lần mở khung 01 chuỗi): gửi lại cùng khóa trong 10 phút → trả kết quả đã có kèm
    `trung: true`, không ghi lần 2. Giữ trong bộ nhớ, không lưu bảng (CDA H12; MRC-ONE K3)."""
    if not khoa:
        return ham()
    k = (viec, str(khoa)[:80])
    with _KHOA_GUI:
        bay = time.monotonic()
        for x in [x for x, (t, _) in _DA_GUI.items() if bay - t > GIU_GIAY]:
            del _DA_GUI[x]
        if k in _DA_GUI:
            return {**_DA_GUI[k][1], "trung": True}
        kq = ham()
        _DA_GUI[k] = (time.monotonic(), kq)
        return kq
