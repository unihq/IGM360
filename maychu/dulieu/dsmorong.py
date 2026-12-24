"""Danh sách giá trị mở rộng được (thiết kế mục 0.6; QĐ68 khởi tạo; QĐ109 L03 trigger).

- 23 thông số `ds_<tên>` (0.12.3 T123-03 thêm `ds_loai_suviec`, `ds_nguon_suviec`) ở P01, kiểu `danhsach`, `giatri` là mảng JSON (`ds_hang_ai`: mảng mục có `ma`, Y22a). Thêm giá trị = thêm phiên bản thông số,
  không đổi cấu trúc bảng. Không hiện ở ngăn Thông số màn 09 (bản vẽ đợt 1 chỉ có 13 thông số).
- Kiểm 02 lớp: lớp 1 ở lớp ghi trong mã (`kiem`); lớp 2 là trigger trước khi thêm, sửa cho bảng nằm cùng file
  `Dulieu_Chinh` với P01 (SQLite không cho CHECK đọc bảng khác; trigger không đọc được file gắn thêm, nên bảng ở
  `Hotho`, `Ketnoi`, `Bot` chỉ kiểm ở lớp 1). Giá trị bị bỏ khỏi danh sách thì dòng cũ vẫn giữ, chỉ chặn ghi mới.
- Mục chứa `*` là mẫu (GLOB): `file_*` khớp `file_donhang`… (thiết kế ghi `file_<loại>` cho A10 `nguon`).
"""
import json
import sqlite3

from maychu.dulieu import muigio
from maychu.dulieu import maso

# Giá trị khởi tạo theo thiết kế mục 0.6 (danh sách trống: chờ anh duyệt hoặc lấy theo nguồn khi nối).
KHOITAO = {
    "ds_thitruong": ["VN", "MY"],
    "ds_tien": ["VND", "MYR", "USD"],
    "ds_loai_kenh": ["tiktokshop", "shopee", "trangbanhang", "tructiep", "khac"],
    "ds_nguon_mangoai": ["tiktokshop", "shopee", "pancake", "file_*", "zalo", "telegram", "whatsapp", "mail"],
    "ds_loai_gia_tygia": ["mua_chuyenkhoan", "ban"],
    "ds_nguon_tygia": ["VCB", "nhaptay"],
    "ds_nhom_khoanchi": ["banhang", "quanly", "khuyenmai", "tonthat", "khac", "nhansu"],
    "ds_nhom_lydo_shopchet": [],
    "ds_nguon_ketnoi": ["pancake", "tiktokshop", "shopee", "tiktok_quangcao"],
    "ds_loai_vanban": ["uyquyen", "vipham", "nhanhieu", "hoadon", "baogia", "khac"],
    "ds_loai_loi_cuacho": ["file_la", "thieu_ma", "ghep_ma", "lech_soluong", "lech_ton", "xungdot_sua", "vanban_choduyet", "khac",
                          "thieu_tygia", "o_loi"],   # 0.12.9 (QĐ905)
    "ds_loai_chiphimua": ["ship_noidia", "ship_quocte", "thue", "thongquan", "khac"],
    "ds_loai_giaodich_tien": ["tien_san_ve", "tra_ncc", "nap_quangcao", "chi_chung", "luong", "coc", "khac"],
    "ds_khoan_tiensan": ["doanhthu", "phi_san", "phi_thanhtoan", "phi_vanchuyen", "dieuchinh", "khac"],
    # 0.12.9 (QĐ50, QĐ905): 03 chỉ số tiền (ghi ở 04 cột tiền của C14), rồi 06 chỉ số không phải tiền (ghi ở `giatri`).
    "ds_chiso_shop": ["gmv", "giatri_huy", "giatri_hoan", "so_don", "don_huy", "don_hoan", "diem_shop", "so_koc", "so_video"],
    "ds_cach_phanbo_chiphi": ["theo_doanhthu", "theo_don", "chia_deu", "chidinh"],
    "ds_loai_hoso": ["uyquyen", "vipham", "nhanhieu"],
    "ds_donvi_vanchuyen": [],
    "ds_kenh_nhan": ["telegram", "zalo", "mail", "whatsapp"],
    "ds_loai_nguoi": ["anh", "nhanvien", "khach"],
    # 0.12.3 T123-03 (Thiết kế mục 1.4 cột 3, 4): T01 `bn_suviec` ở Viecnen – chỉ kiểm ở lớp ghi (`suviec.ghi`), không ánh xạ trigger.
    "ds_loai_suviec": ["anh_sua", "anh_tuchoi", "anh_duyet", "viec_hong", "viec_dat", "sua_nhieu", "anh_tralo_truoc",
                       "giaoviec_phanhoi", "traodoi_khach", "lenh_hoc", "lenh_chungcat", "bien_dong",
                       "anh_thich", "anh_khongthich", "anh_haihuoc", "anh_ghim", "nap_dong", "dung_dong", "danhgia_dong", "anh_sua_dong"],
    "ds_nguon_suviec": ["cuacho", "trochuyen", "viecnen", "nhiemvu", "crm", "sotrithuc"],   # 0.12.4 T124-05: sotrithuc (CDA 6.37.35)
    # Y22a (QĐ161, PTD-05): 09 hãng AI; mỗi mục kèm đường gọi mặc định (địa chỉ công khai của hãng) và cách gọi mặc định.
    # G06 `diachi_goc` trống thì lấy đường mặc định ở đây (01 nơi, QĐ85). `tukhai`: người dùng điền đường gọi.
    "ds_hang_ai": [
        {"ma": "anthropic", "diachi": "https://api.anthropic.com", "cach_goi": "anthropic"},
        {"ma": "openai", "diachi": "https://api.openai.com/v1", "cach_goi": "openai"},
        {"ma": "xai", "diachi": None, "cach_goi": "cli"},
        {"ma": "google", "diachi": "https://generativelanguage.googleapis.com/v1beta/openai", "cach_goi": "openai"},
        {"ma": "openrouter", "diachi": "https://openrouter.ai/api/v1", "cach_goi": "openai"},
        {"ma": "groq", "diachi": "https://api.groq.com/openai/v1", "cach_goi": "openai"},
        {"ma": "deepseek", "diachi": "https://api.deepseek.com", "cach_goi": "openai"},
        {"ma": "ollama", "diachi": "https://ollama.com/v1", "cach_goi": "openai"},
        {"ma": "tukhai", "diachi": None, "cach_goi": None},
    ],
}

# Giá trị thêm vào danh sách SAU khi danh sách đã khởi tạo ở bản trước (khoi_tao chỉ ghi khi chưa có dòng): bo_sung() thêm
# vào dòng đang dùng của máy chủ cũ. 0.12.4 T124-05 (CDA phiếu 24 mục 6.37.35): T01 `anh_sua_dong` ghi từ màn sổ tri thức.
BO_SUNG = {"ds_nguon_suviec": ["sotrithuc"],
           # 0.12.6 T126-01 (CPO tự áp USD – QĐ122; nhóm khoản chi theo CDA phiếu 25 mục 10.5): 06 giá trị, thêm `nhansu`.
           "ds_tien": ["USD"], "ds_nhom_khoanchi": ["nhansu"],
           # 0.12.9 T129-C0 (QĐ905): 09 chỉ số shop, 02 loại lỗi.
           "ds_chiso_shop": KHOITAO["ds_chiso_shop"], "ds_loai_loi_cuacho": ["thieu_tygia", "o_loi"]}

# Cột → thông số cho bảng trong Dulieu_Chinh (lớp 2). Cột chung số liệu (nhóm C có `thitruong`) thêm tự động.
ANH_XA = {
    "ds_thitruong": [("shop", "thitruong"), ("khuvuc", "thitruong")],
    "ds_tien": [("congty", "tien_goc"), ("shop", "tien_ma"), ("taikhoan", "tien_ma"), ("nhacungcap", "tien_ma")],
    "ds_loai_kenh": [("kenh", "loai")],
    "ds_nguon_mangoai": [("ghep_mangoai", "nguon")],
    "ds_loai_gia_tygia": [("tygia_ngay", "loai_gia")],
    "ds_nguon_tygia": [("tygia_ngay", "nguon"), ("tygia_quantri", "nguon")],
    "ds_nhom_khoanchi": [("khoanchi", "nhom")],
    "ds_nhom_lydo_shopchet": [("lydo_shopchet", "nhom")],
    "ds_loai_loi_cuacho": [("cuacho", "loai_loi")],
    "ds_loai_chiphimua": [("chiphimua", "loai")],
    "ds_loai_giaodich_tien": [("giaodich_tien", "loai")],
    "ds_khoan_tiensan": [("tien_trensan", "khoan")],
    "ds_chiso_shop": [("chiso_shop", "ma_chiso")],
    "ds_cach_phanbo_chiphi": [("chiphi_chung", "cach_phanbo")],
    "ds_loai_hoso": [("hoso_phaply", "loai")],
    "ds_donvi_vanchuyen": [("vandon", "donvi_vanchuyen"), ("doisoat_cod", "donvi_vanchuyen")],
    "ds_loai_nguoi": [("nguoi", "loai")],
}

# Điều kiện "dòng thông số đang áp dụng hôm nay" (giờ Việt Nam, như thongso.py).
_DANG_DUNG = ("t.congty_id IS NULL AND t.hieuluc_tu <= date('now', '+7 hours')"
              " AND (t.hieuluc_den IS NULL OR t.hieuluc_den > date('now', '+7 hours'))")


def _cot(cn: sqlite3.Connection, bang: str) -> set[str]:
    return {r[1] for r in cn.execute(f"PRAGMA table_info({bang})")}


def anh_xa_day_du(cn: sqlite3.Connection) -> dict[str, list[tuple[str, str]]]:
    """ANH_XA cộng cột chung số liệu: bảng nào có `thitruong` thì `thitruong`, `tien_ma` (nếu có) theo danh sách."""
    kq = {ten: list(ds) for ten, ds in ANH_XA.items()}
    bang_ds = [r[0] for r in cn.execute("SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name")]
    for bang in bang_ds:
        cot = _cot(cn, bang)
        if "thitruong" in cot and bang not in ("shop", "khuvuc"):
            kq["ds_thitruong"].append((bang, "thitruong"))
            if "tien_ma" in cot:
                kq["ds_tien"].append((bang, "tien_ma"))
    return kq


def khoi_tao(cn: sqlite3.Connection) -> int:
    """Ghi 23 thông số danh sách chưa có dòng nào (chạy lại không sao). Người gọi giữ giao dịch hoặc không."""
    bay = muigio.bay()
    them = 0
    for ten, gt in KHOITAO.items():
        if cn.execute("SELECT 1 FROM thongso WHERE ten = ? AND congty_id IS NULL", (ten,)).fetchone():
            continue
        cn.execute("INSERT INTO thongso (id, ten, giatri, kieu, donvi, hieuluc_tu, nguoi_dat, ghichu, tao_luc)"
                   " VALUES (?, ?, ?, 'danhsach', '', ?, 'hethong', 'Giá trị khởi tạo theo thiết kế mục 0.6', ?)",
                   (maso.tao(), ten, json.dumps(gt, ensure_ascii=False), muigio.ngay_so_lieu(bay).isoformat(), muigio.gio_luu(bay)))
        them += 1
    return them


def bo_sung(cn: sqlite3.Connection) -> int:
    """BO_SUNG: dòng đang dùng thiếu giá trị → đóng hạn dòng đó, thêm 01 dòng mới = danh sách đang dùng (giữ giá trị người dùng
    đã thêm) + giá trị thiếu (thiết kế P01: không sửa giá trị dòng cũ). Chạy lại: 0 dòng. Trả số dòng đã thêm."""
    bay = muigio.bay()
    ngay = muigio.ngay_so_lieu(bay).isoformat()
    them = 0
    for ten, ds in BO_SUNG.items():
        d = cn.execute(f"SELECT t.giatri FROM thongso t WHERE t.ten = ? AND {_DANG_DUNG} ORDER BY t.hieuluc_tu DESC, t.tao_luc DESC LIMIT 1",
                       (ten,)).fetchone()
        if not d:
            continue   # chưa có dòng: khoi_tao ghi đủ KHOITAO
        hien = json.loads(d[0]) if d[0] else []
        thieu = [x for x in ds if x not in hien]
        if not thieu:
            continue
        cn.execute("UPDATE thongso SET hieuluc_den = ? WHERE ten = ? AND congty_id IS NULL AND hieuluc_den IS NULL", (ngay, ten))
        cn.execute("INSERT INTO thongso (id, ten, giatri, kieu, donvi, hieuluc_tu, nguoi_dat, ghichu, tao_luc)"
                   " VALUES (?, ?, ?, 'danhsach', '', ?, 'hethong', ?, ?)",
                   (maso.tao(), ten, json.dumps(hien + thieu, ensure_ascii=False), ngay, "Bổ sung giá trị bản mới: " + ", ".join(thieu),
                    muigio.gio_luu(bay)))
        them += 1
    return them


def tao_trigger(cn: sqlite3.Connection) -> int:
    """Tạo trigger trước khi thêm, sửa cho mọi cột trong ánh xạ (chạy lại không sao). Trả về số trigger đang có."""
    for ten, ds in anh_xa_day_du(cn).items():
        for bang, cot in ds:
            if cot not in _cot(cn, bang):
                raise RuntimeError(f"ánh xạ {ten}: bảng {bang} không có cột {cot}")
            khop = (f"SELECT 1 FROM thongso t, json_each(t.giatri) j WHERE t.ten = '{ten}' AND {_DANG_DUNG}"
                    f" AND (j.value = NEW.{cot} OR (instr(j.value, '*') > 0 AND NEW.{cot} GLOB j.value))")
            loi = f"'{bang}.{cot}: giá trị ngoài danh sách {ten}'"
            cn.execute(f"CREATE TRIGGER IF NOT EXISTS ds__{bang}__{cot}__them BEFORE INSERT ON {bang}"
                       f" WHEN NEW.{cot} IS NOT NULL AND NOT EXISTS ({khop}) BEGIN SELECT RAISE(ABORT, {loi}); END")
            cn.execute(f"CREATE TRIGGER IF NOT EXISTS ds__{bang}__{cot}__sua BEFORE UPDATE OF {cot} ON {bang}"
                       f" WHEN NEW.{cot} IS NOT NULL AND NOT EXISTS ({khop}) BEGIN SELECT RAISE(ABORT, {loi}); END")
    return cn.execute("SELECT count(*) FROM sqlite_master WHERE type = 'trigger' AND name LIKE 'ds\\_\\_%' ESCAPE '\\'").fetchone()[0]


def doc(cn: sqlite3.Connection, ten: str) -> list[str]:
    """Danh sách đang áp dụng hôm nay (Dulieu_Chinh)."""
    d = cn.execute(f"SELECT t.giatri FROM thongso t WHERE t.ten = ? AND {_DANG_DUNG} ORDER BY t.hieuluc_tu DESC LIMIT 1",
                   (ten,)).fetchone()
    return json.loads(d[0]) if d and d[0] else []


def kiem(cn: sqlite3.Connection, ten: str, giatri: str | None) -> None:
    """Lớp 1: giá trị phải nằm trong danh sách đang áp dụng (trống thì bỏ qua). Sai thì ValueError."""
    if giatri is None:
        return
    for muc in doc(cn, ten):
        if isinstance(muc, dict):   # danh sách có thuộc tính (ds_hang_ai): so theo `ma`
            muc = muc.get("ma") or ""
        if giatri == muc or ("*" in muc and _glob(giatri, muc)):
            return
    raise ValueError(f"giá trị '{giatri}' ngoài danh sách {ten}")


def _glob(chu: str, mau: str) -> bool:
    import fnmatch
    return fnmatch.fnmatchcase(chu, mau)
