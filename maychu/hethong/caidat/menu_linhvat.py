"""0.11.0 T10-07 – menu linh vật, phần máy chủ (QĐ428, QĐ454, QĐ546 (9), QĐ692; CDA PTD-23 mục 81, 84 (5), 90.1 M1–M17,
94.1 H1–H9; hợp đồng 02 đầu Dauvao_Cum10_CTO mục 2.2; CPO HC-C10-14, HC-C10-12 A).

Phần lấy từ mã nguồn bên thứ ba (commit 40774792 server/pet_menu.py: read / check_save – rev chống ghi đè, mặc định khi
chưa lưu, chỉ thêm được mã đã biết, mã đã lưu thì giữ; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md),
viết lại theo khuôn IGM360: 04 loại mục, P01, giao dịch SQLite thay khóa luồng.

- P01 `menu_linhvat` = {"phienban": 1, "rev": n, "muc": [...]}; thứ tự mảng = thứ tự menu; chỉ đổi qua `luu_tho` / `luu`
  (thongso.CHI_DUONG_RIENG), không hiện ở ngăn Thông số (AN_O_THONGSO), không khởi tạo dòng mặc định.
- 04 loại mục: man {ma} · hanhdong {ma} · cauhoi {nhan, chu, cach} · loitat {nhan, man, boloc}. Lối tắt chỉ trỏ màn có
  sẵn, không có trường đường dẫn (CPO HC-C10-14; QĐ428 "mục thêm được chỉ là màn đã có trong IGM360").
- Mã màn / hành động mới thêm phải có trong MAN_CO / HANHDONG_CO; mã đã có trong menu đang lưu thì giữ dù bản sau bỏ mã đó.
- So rev và ghi trong CÙNG 01 giao dịch BEGIN IMMEDIATE (`thongso.ghi_doc_sua`, CDA M3); rev lệch → 409 kèm menu đang lưu.
- Lưu y nguyên (so danh sách mục đã chuẩn hóa, không so cả chuỗi P01 – CDA M6) → 0 dòng P01, 0 dòng F04.
- Giá trị P01 hỏng → "hong" + mục mặc định; lưu với đúng rev GET trả thì đè được (CDA M7, H3).
- Mã lỗi đặt ở "ma" (CDA M15): lech_rev 409 · sai_loai · thieu_truong · qua_nhieu · qua_lon · trung (400; "o" = chỉ số mục,
  đếm từ 0). Chữ cho người dùng do giao diện đặt (T10-09).
"""
import json
import math
import re
import unicodedata
from pathlib import Path

from maychu.hethong.caidat import thongso

TEN_P01 = "menu_linhvat"
PHIENBAN = 1
TOIDA_MUC = 30                         # CDA 81 T20
TOIDA_BYTE = 196_608                   # đo trên chuỗi lưu ensure_ascii=False, mã UTF-8 (CDA 84 (5) (e))
TOIDA_THAN = TOIDA_BYTE + 4_096        # thân thô: trần nội dung + phần bọc {"muc":…,"rev_goc":…} (CDA H5)
TOIDA_NHAN = 40
TOIDA_CHU = 2_000                      # QĐ569 (5)
TOIDA_BOLOC = 8
TOIDA_GT_BOLOC = 64

# Màn có sẵn (id="pNN" của index.html, trừ 01 – 02 màn đăng nhập); bài test_t1007 đối chiếu với index.html
MAN_CO = ("03", "04", "05", "06", "07", "08", "09", "10", "11", "12", "13", "14", "15", "27")
# Hành động theo bản vẽ QĐ692 (lv_noi.js MUC, lv_cd.js chonMuc): Thông báo, Cài đặt linh vật, Tắt linh vật, Bật mic,
# Gọi bằng giọng, Trò chuyện mới, Tìm hội thoại, Trả lời nhanh, Chế độ màu, Cập nhật (ngăn của Cài đặt)
HANHDONG_CO = ("thong_bao", "caidat_linhvat", "tat_linhvat", "bat_mic", "goi_giong", "tc_moi", "tim_hoithoai",
               "tra_loi_nhanh", "che_do_mau", "mo_capnhat")
# QĐ428: mặc định 05 mục Trò chuyện AI, Thông báo, Mô hình AI, Cài đặt linh vật, Tắt linh vật (bản vẽ QĐ692 lv_noi.js MAC)
MAC_DINH = ({"loai": "man", "ma": "08"}, {"loai": "hanhdong", "ma": "thong_bao"}, {"loai": "man", "ma": "13"},
            {"loai": "hanhdong", "ma": "caidat_linhvat"}, {"loai": "hanhdong", "ma": "tat_linhvat"})

_KHOA_LOAI = {"man": ({"loai", "ma"}, set()), "hanhdong": ({"loai", "ma"}, set()),
              "cauhoi": ({"loai", "nhan", "chu"}, {"cach"}), "loitat": ({"loai", "nhan", "man"}, {"boloc"})}
_MAU_MAN = re.compile(r"[0-9]{2}")
_MAU_MA = re.compile(r"[a-z0-9_]{1,32}")
_MAU_DUONG = re.compile(r"(?i)(?:[a-z][a-z0-9+.-]*://|(?:javascript|data|vbscript|file):)")


class LoiMenu(ValueError):
    """Lưu menu không được: `ma` (mã lỗi), `o` (chỉ số mục, có thể None), `menu` (bản đang lưu – chỉ khi lech_rev)."""

    def __init__(self, ma: str, o: int | None = None, menu: dict | None = None):
        super().__init__(ma)
        self.ma, self.o, self.menu = ma, o, menu

    @property
    def http(self) -> int:
        return 409 if self.ma == "lech_rev" else 400

    def chi_tiet(self) -> dict:
        d = {"ma": self.ma}
        if self.o is not None:
            d["o"] = self.o
        if self.menu is not None:
            d["menu"] = self.menu
        return d


def _chuoi(x, o: int, toida: int, xuongdong: bool = False) -> str:
    """Chuỗi 1..toida ký tự, mã hóa UTF-8 được (chặn nửa cặp thay thế – CDA H9), không ký tự điều khiển (chu cho \\n, \\t)."""
    if not isinstance(x, str) or not x.strip() or len(x) > toida:
        raise LoiMenu("sai_loai", o)
    try:
        x.encode("utf-8")
    except UnicodeEncodeError:
        raise LoiMenu("sai_loai", o) from None
    if any(unicodedata.category(k) == "Cc" and not (xuongdong and k in "\n\t") for k in x):
        raise LoiMenu("sai_loai", o)
    return x


def _ma(x, mau: re.Pattern, o: int) -> str:
    if not isinstance(x, str) or not mau.fullmatch(x):   # fullmatch: "08\n" không lọt (CDA M9)
        raise LoiMenu("sai_loai", o)
    return x


def _boloc(x, o: int) -> dict:
    if not isinstance(x, dict) or len(x) > TOIDA_BOLOC:
        raise LoiMenu("sai_loai", o)
    kq = {}
    for k, v in x.items():
        _ma(k, _MAU_MA, o)
        if isinstance(v, bool) or not isinstance(v, (str, int)):   # không bool, null, số thực, lồng (CDA H8)
            raise LoiMenu("sai_loai", o)
        if isinstance(v, str):
            if len(v) > TOIDA_GT_BOLOC or _MAU_DUONG.search(v):   # không link ngoài (CPO HC-C10-14)
                raise LoiMenu("sai_loai", o)
            try:
                v.encode("utf-8")
            except UnicodeEncodeError:
                raise LoiMenu("sai_loai", o) from None
            if any(unicodedata.category(c) == "Cc" for c in v):
                raise LoiMenu("sai_loai", o)
        kq[k] = v
    return kq


def chuan_muc(m, o: int) -> dict:
    """01 mục → dạng chuẩn (cauhoi vắng `cach` → "dien", lưu tường minh); sai khuôn → LoiMenu."""
    if not isinstance(m, dict):
        raise LoiMenu("sai_loai", o)
    loai = m.get("loai")
    if not isinstance(loai, str) or loai not in _KHOA_LOAI:
        raise LoiMenu("sai_loai", o)
    can, them = _KHOA_LOAI[loai]
    if set(m) - can - them:
        raise LoiMenu("sai_loai", o)                     # khóa lạ (vd. trường đường dẫn của lối tắt)
    if can - set(m):
        raise LoiMenu("thieu_truong", o)
    if loai in ("man", "hanhdong"):
        return {"loai": loai, "ma": _ma(m["ma"], _MAU_MAN if loai == "man" else _MAU_MA, o)}
    nhan = _chuoi(m["nhan"], o, TOIDA_NHAN)
    if loai == "cauhoi":
        cach = m.get("cach", "dien")
        if not isinstance(cach, str) or cach not in ("dien", "gui"):
            raise LoiMenu("sai_loai", o)
        return {"loai": "cauhoi", "nhan": nhan, "chu": _chuoi(m["chu"], o, TOIDA_CHU, True), "cach": cach}
    d = {"loai": "loitat", "nhan": nhan, "man": _ma(m["man"], _MAU_MAN, o)}
    if "boloc" in m:
        d["boloc"] = _boloc(m["boloc"], o)
    return d


def _ma_dang_co(muc) -> tuple[set, set]:
    man = {m["ma"] for m in muc if m["loai"] == "man"} | {m["man"] for m in muc if m["loai"] == "loitat"}
    return man, {m["ma"] for m in muc if m["loai"] == "hanhdong"}


def _chuoi_luu(rev: int, muc: list) -> str:
    return json.dumps({"phienban": PHIENBAN, "rev": rev, "muc": muc}, ensure_ascii=False, separators=(",", ":"),
                      allow_nan=False)


def kiem_menu(muc, rev: int = 0, cu: list | None = None) -> list:
    """Kiểm cả danh sách → danh sách chuẩn. `cu` = menu đang lưu: có thì mã màn / hành động MỚI phải có trong MAN_CO /
    HANHDONG_CO, mã đã có trong `cu` được giữ (như mã gốc); `cu` = None (đọc P01) thì chỉ kiểm khuôn."""
    if not isinstance(muc, list):
        raise LoiMenu("sai_loai")
    if len(muc) > TOIDA_MUC:
        raise LoiMenu("qua_nhieu")
    da_man, da_hd = _ma_dang_co(cu) if cu is not None else (None, None)
    kq, thay = [], set()
    for i, m in enumerate(muc):
        d = chuan_muc(m, i)
        if da_man is not None:
            if d["loai"] == "hanhdong" and d["ma"] not in HANHDONG_CO and d["ma"] not in da_hd:
                raise LoiMenu("sai_loai", i)
            ma_man = d.get("ma") if d["loai"] == "man" else d.get("man")
            if ma_man is not None and ma_man not in MAN_CO and ma_man not in da_man:
                raise LoiMenu("sai_loai", i)
        # Trùng (CPO HC-C10-14; pet_menu.py 98–101): cùng màn, cùng hành động; câu hỏi mẫu / lối tắt cùng nhãn (không
        # phân biệt hoa thường, bỏ khoảng trắng 02 đầu); câu hỏi cùng nội dung; lối tắt cùng màn + bộ lọc.
        # Chỉ trùng TRONG CÙNG LOẠI (CPO O3 22:31, QĐ723 điểm 7; căn cứ QĐ428 + mã gốc 44–50: trùng = cùng mã mục):
        # 01 câu hỏi mẫu và 01 lối tắt cùng nhãn là 02 mục khác loại → không chặn (CDA 107 N3)
        if d["loai"] in ("man", "hanhdong"):
            khoa = [(d["loai"], d["ma"])]
        else:
            khoa = [(d["loai"], "nhan", d["nhan"].strip().casefold())]
            khoa.append(("chu", d["chu"].strip()) if d["loai"] == "cauhoi"
                        else ("loitat", d["man"], json.dumps(d.get("boloc", {}), sort_keys=True, ensure_ascii=False)))
        if any(k in thay for k in khoa):
            raise LoiMenu("trung", i)
        thay.update(khoa)
        kq.append(d)
    if len(_chuoi_luu(rev, kq).encode("utf-8")) > TOIDA_BYTE:
        raise LoiMenu("qua_lon")
    return kq


def _menu_tu_p01(gt: str | None) -> dict:
    """Giá trị P01 → {trangthai, rev, muc}. GET, POST, 409 dùng chung hàm này (CDA M7, G15)."""
    if gt in (None, ""):
        return {"trangthai": "macdinh", "rev": 0, "muc": [dict(m) for m in MAC_DINH]}
    rev = 0
    try:
        d = json.loads(gt)   # NaN đọc được thành số thực → mục sai khuôn → "hong", rev vẫn lấy được (CDA H3)
        r = d.get("rev") if isinstance(d, dict) else None
        rev = r if type(r) is int and r >= 0 else 0
        if not isinstance(d, dict) or set(d) != {"phienban", "rev", "muc"} or type(d["phienban"]) is not int \
                or d["phienban"] != PHIENBAN or type(d["rev"]) is not int or d["rev"] < 0:
            raise LoiMenu("sai_loai")
        return {"trangthai": "rieng", "rev": rev, "muc": kiem_menu(d["muc"], rev)}
    except (ValueError, TypeError, RecursionError):   # LoiMenu là ValueError
        return {"trangthai": "hong", "rev": rev, "muc": [dict(m) for m in MAC_DINH]}


def doc_menu(thumuc: Path | None = None) -> dict:
    """Menu đang dùng: {trangthai: macdinh | rieng | hong, rev, muc}."""
    return _menu_tu_p01(thongso.doc_mot(TEN_P01, "", thumuc))


def _so_thuc(s: str) -> float:
    f = float(s)
    if not math.isfinite(f):   # 1e400 → inf (CDA M10, H9)
        raise LoiMenu("sai_loai")
    return f


def _khong_nhan_hang(_s: str):
    raise LoiMenu("sai_loai")   # NaN, Infinity, -Infinity (CDA M10)


def doc_than(b: bytes) -> tuple[list, int]:
    """Thân thô (đã cắt trần ở đường gọi) → (muc, rev_goc). Lỗi cấp ngoài → sai_loai không có `o` (CDA H6)."""
    if len(b) > TOIDA_THAN:
        raise LoiMenu("qua_lon")
    try:
        d = json.loads(b.decode("utf-8"), parse_constant=_khong_nhan_hang, parse_float=_so_thuc)
    except LoiMenu:
        raise
    except (ValueError, RecursionError):   # UnicodeDecodeError, JSONDecodeError là ValueError
        raise LoiMenu("sai_loai") from None
    if not isinstance(d, dict) or set(d) != {"muc", "rev_goc"}:
        raise LoiMenu("sai_loai")
    r = d["rev_goc"]
    if type(r) is not int or r < 0:   # StrictInt: true / "1" / 1.0 / -1 không nhận (CDA M5)
        raise LoiMenu("sai_loai")
    if not isinstance(d["muc"], list):
        raise LoiMenu("sai_loai")
    return d["muc"], r


def luu(muc, rev_goc: int, nguoi: str, thumuc: Path | None = None) -> dict:
    """Kiểm khuôn → (01 giao dịch) đọc bản đang lưu, so rev, kiểm mã đã biết, so y nguyên, ghi. Trả {menu, doi}."""
    if type(rev_goc) is not int or rev_goc < 0:
        raise LoiMenu("sai_loai")
    kiem_menu(muc, rev_goc + 1)                          # khuôn, trần, trùng – trước khi giữ khóa ghi (CDA H4)
    kq = {}

    def ham(gt_cu):
        cu = _menu_tu_p01(gt_cu)
        if rev_goc != cu["rev"]:
            raise LoiMenu("lech_rev", menu=cu)           # rev cũ mà nội dung y nguyên vẫn 409 (CDA M6)
        moi = kiem_menu(muc, cu["rev"] + 1, cu["muc"] if cu["trangthai"] == "rieng" else [])
        if cu["trangthai"] != "hong" and moi == cu["muc"]:
            kq.update(menu=cu, doi=False)                # y nguyên: 0 dòng P01 (macdinh gửi đúng mặc định giữ macdinh)
            return None
        kq.update(menu={"trangthai": "rieng", "rev": cu["rev"] + 1, "muc": moi}, doi=True)
        return _chuoi_luu(cu["rev"] + 1, moi)

    thongso.ghi_doc_sua(TEN_P01, ham, nguoi, "Lưu menu linh vật", thumuc)
    return kq


def luu_tho(b: bytes, nguoi: str, thumuc: Path | None = None) -> dict:
    muc, rev_goc = doc_than(b)
    return luu(muc, rev_goc, nguoi, thumuc)
