"""T01 Sổ sự việc `bn_suviec` (bản 5; QĐ96, QĐ632; thiết kế mục 1.4).

Sổ chỉ ghi thêm. Ngoại lệ duy nhất (QĐ632): 02 cột `trangthai_xuly`, `xuly_luc` đổi 01 chiều `moi` → `dahoc` hoặc
`boqua` (02 trạng thái cuối, không đổi qua lại). Chặn 02 tầng (QA L14, CDA phiếu 16 mục 9.40): máy chủ chỉ có 01 hàm
ghi, 01 hàm đổi trạng thái; trong tệp có 02 trigger dưới đây làm lưới an toàn. Không chặn xóa dòng (chưa có QĐ xóa
dòng T01). Hàm ghi dùng `INSERT … ON CONFLICT(khoa_chongtrung) DO NOTHING`; cấm `OR REPLACE` với T01 (thay dòng sẽ đi
vòng trigger sửa). Bảng dựng lại thì mất trigger nên `tao_trigger` chạy lại sau mỗi lần tạo, nâng (chạy lại không sao).
"""
import json
import logging
import sqlite3
from pathlib import Path

from maychu.dulieu import bonao as _bonao
from maychu.dulieu import dsmorong, ketnoi, maso, muigio

log = logging.getLogger(__name__)

BANG = "bn_suviec"
# 20 cột sự thật (cột 1–20 thiết kế mục 1.4): chỉ ghi thêm, không sửa.
COT_SUTHAT = ("id", "luc", "loai", "nguon_loai", "bang_nguon", "dong_nguon_id", "khoa_chongtrung", "bonao", "doituong",
              "nguoi_id", "co_dlcn", "shop_id", "kenh_id", "nhatky_ai_id", "lydo_ma", "lydo_chu", "so_lan_sua",
              "trithuc_ma", "danhgia", "moc_json")
TRANGTHAI_CUOI = ("dahoc", "boqua")

# 0.12.3 T123-03: 02 danh sách mở rộng (Thiết kế mục 1.4 cột 3, 4) – khởi tạo ở `dsmorong.KHOITAO`, kiểm ở lớp ghi
# (T01 ở `Viecnen`, trigger không đọc được P01 ở `Dulieu_Chinh` – mục 0.6).
DS_LOAI = dsmorong.KHOITAO["ds_loai_suviec"]
DS_NGUON = dsmorong.KHOITAO["ds_nguon_suviec"]
# QĐ829 (anh: "Wow Cực kỳ bất ngờ vì câu trả lời đúng hoặc thông tin hữu ích"): 06 cảm xúc A25 → 02 loại QĐ492 –
# like, love, wow có lợi; sad, angry có hại. QĐ830 (anh "A. Ghi riêng"; "Haha là hài hước, kiểu vừa bất ngờ, vừa bó tay,
# vừa có lợi - vừa có hại"): haha → 01 loại riêng anh_haihuoc, mẻ học 0.12.4 phân theo lời anh.
CAMXUC_LOAI = {"like": "anh_thich", "love": "anh_thich", "wow": "anh_thich", "sad": "anh_khongthich", "angry": "anh_khongthich",
               "haha": "anh_haihuoc"}
# Khóa khác tệp kiểm ở lớp ghi (Thiết kế 1.4 cột 10, 12, 13, 14): cột → (tệp, bảng)
_KHOA_NGOAI = {"nguoi_id": ("Dulieu_Chinh", "nguoi"), "shop_id": ("Dulieu_Chinh", "shop"),
               "kenh_id": ("Dulieu_Chinh", "kenh"), "nhatky_ai_id": ("Nhatky", "nhatky_ai")}
_COT_GHI = ("loai", "nguon_loai", "bang_nguon", "dong_nguon_id", "bonao", "doituong", "nguoi_id", "co_dlcn", "shop_id",
            "kenh_id", "nhatky_ai_id", "lydo_ma", "lydo_chu", "trithuc_ma", "danhgia", "moc_json")


def tao_trigger(cn: sqlite3.Connection) -> None:
    """02 trigger T01 (QĐ632, L14). `IS NOT 'moi'` để dòng có trạng thái trống cũng bị chặn (CDA L14 sửa 1).
    Tệp chưa có T01 (tệp bản cũ đang chờ nâng, bài kiểm dựng bản cũ): bỏ qua, như `phienban.tao_trigger` chỉ chạy
    trên bảng đang có."""
    if not cn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (BANG,)).fetchone():
        return
    cn.execute(f"CREATE TRIGGER IF NOT EXISTS sv__suthat BEFORE UPDATE OF {', '.join(COT_SUTHAT)} ON {BANG}"
               " BEGIN SELECT RAISE(ABORT, 'bn_suviec: phần sự thật chỉ ghi thêm, không sửa (QĐ96, QĐ632)'); END")
    cuoi = ", ".join(f"'{g}'" for g in TRANGTHAI_CUOI)
    cn.execute(f"CREATE TRIGGER IF NOT EXISTS sv__xuly BEFORE UPDATE OF trangthai_xuly, xuly_luc ON {BANG}"
               f" WHEN OLD.trangthai_xuly IS NOT 'moi' OR NEW.trangthai_xuly NOT IN ({cuoi}) OR NEW.xuly_luc IS NULL"
               " BEGIN SELECT RAISE(ABORT, 'bn_suviec: trạng thái xử lý chỉ đi 01 chiều moi → dahoc / boqua (QĐ632)'); END")


def khoa(loai: str, bang_nguon: str, dong_nguon_id: str, nguoi_id: str | None = None) -> str:
    """Khóa chống trùng tất định (CDA 6.31 điểm 03-1): loại + bảng + mã dòng nguồn (+ người khi cần)."""
    return ":".join(x for x in (loai, bang_nguon, dong_nguon_id, nguoi_id) if x)


def ghi(loai: str, nguon_loai: str, bang_nguon: str, dong_nguon_id: str, *, khoa_chongtrung: str | None = None,
        bonao: str | None = None, doituong: str | None = None, nguoi_id: str | None = None, co_dlcn: int = 0,
        shop_id: str | None = None, kenh_id: str | None = None, nhatky_ai_id: str | None = None,
        lydo_ma: str | None = None, trithuc_ma: str | None = None, danhgia: str | None = None,
        moc_json: dict | None = None, lydo_chu: str | None = None, thumuc: Path | None = None) -> str | None:
    """Hàm ghi DUY NHẤT của T01 (DC05; QĐ632; L14): `INSERT … ON CONFLICT(khoa_chongtrung) DO NOTHING` – ghi lại cùng
    khóa thì 0 dòng thêm, không thay dòng cũ. Trả mã dòng mới hoặc None khi đã có. Chỉ mã bảng + mã dòng, 0 chữ tin (QĐ98):
    `lydo_chu` chỉ nhận chữ NGƯỜI DÙNG tự gõ ở ô lý do (0.12.4 T124-05, QĐ839; CDA 6.37.1 P4) – bên gọi đã quét khóa bí
    mật + câu chèn lệnh, cắt trần; chữ rỗng → NULL. `bonao` = mã bộ não; `chung` / trống → NULL
    (Thiết kế 1.4 cột 8). Loại / nguồn ngoài danh sách, khóa khác tệp không có → ValueError."""
    for ten, gt in (("loai", loai), ("nguon_loai", nguon_loai), ("bang_nguon", bang_nguon), ("dong_nguon_id", dong_nguon_id)):
        if not isinstance(gt, str) or not gt or len(gt) > 80:
            raise ValueError(f"{ten} không hợp lệ")
    if bonao is not None and bonao != _bonao.CHUNG and not _bonao.ma_hop_le(bonao):
        raise ValueError("mã bộ não không hợp lệ")
    bonao = None if bonao in (None, "", _bonao.CHUNG) else bonao
    if co_dlcn not in (0, 1):
        raise ValueError("co_dlcn không hợp lệ")
    if lydo_chu is not None and not isinstance(lydo_chu, str):
        raise ValueError("lydo_chu không hợp lệ")
    lydo_chu = lydo_chu or None
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        dsmorong.kiem(cn, "ds_loai_suviec", loai)
        dsmorong.kiem(cn, "ds_nguon_suviec", nguon_loai)
    finally:
        cn.close()
    gt_khoa = {"nguoi_id": nguoi_id, "shop_id": shop_id, "kenh_id": kenh_id, "nhatky_ai_id": nhatky_ai_id}
    for cot, gt in gt_khoa.items():
        if gt is None:
            continue
        tep, bang = _KHOA_NGOAI[cot]
        cn = ketnoi.mo(tep, thumuc)
        try:
            if not cn.execute(f"SELECT 1 FROM {bang} WHERE id = ?", (gt,)).fetchone():
                raise ValueError(f"{cot} không có")
        finally:
            cn.close()
    gt = {"loai": loai, "nguon_loai": nguon_loai, "bang_nguon": bang_nguon, "dong_nguon_id": dong_nguon_id,
          "bonao": bonao, "doituong": doituong, "co_dlcn": co_dlcn, "lydo_ma": lydo_ma, "lydo_chu": lydo_chu,
          "trithuc_ma": trithuc_ma,
          "danhgia": danhgia, "moc_json": json.dumps(moc_json, ensure_ascii=False) if moc_json is not None else None,
          **gt_khoa}
    ma = maso.tao()
    cot = ("id", "luc", "khoa_chongtrung") + _COT_GHI
    cn = ketnoi.mo("Viecnen", thumuc)
    try:
        cn.execute("BEGIN IMMEDIATE")
        try:
            so = cn.execute(f"INSERT INTO {BANG} ({', '.join(cot)}) VALUES ({', '.join('?' * len(cot))})"
                            " ON CONFLICT(khoa_chongtrung) DO NOTHING",
                            (ma, muigio.gio_luu(), khoa_chongtrung or khoa(loai, bang_nguon, dong_nguon_id, nguoi_id),
                             *(gt[c] for c in _COT_GHI))).rowcount
            cn.execute("COMMIT")
        except BaseException:
            if cn.in_transaction:
                cn.execute("ROLLBACK")
            raise
    finally:
        cn.close()
    return ma if so == 1 else None


def xong(ma: str, trangthai: str, thumuc: Path | None = None) -> bool:
    """Hàm đổi trạng thái DUY NHẤT (QĐ632): `moi` → `dahoc` | `boqua` + `xuly_luc`, 01 chiều. Dòng đã ở trạng thái cuối →
    False (0 đổi; trigger `sv__xuly` là lưới thứ 2). Trạng thái khác → ValueError."""
    if trangthai not in TRANGTHAI_CUOI:
        raise ValueError("trạng thái không hợp lệ")
    cn = ketnoi.mo("Viecnen", thumuc)
    try:
        cn.execute("BEGIN IMMEDIATE")
        try:
            so = cn.execute(f"UPDATE {BANG} SET trangthai_xuly = ?, xuly_luc = ? WHERE id = ? AND trangthai_xuly = 'moi'",
                            (trangthai, muigio.gio_luu(), ma)).rowcount
            cn.execute("COMMIT")
        except BaseException:
            if cn.in_transaction:
                cn.execute("ROLLBACK")
            raise
    finally:
        cn.close()
    return so == 1


def bonao_cua_cuoc(hoithoai_id: str | None, thumuc: Path | None = None) -> tuple[str | None, str | None] | None:
    """(mã bộ não, chủ cuộc) của 01 cuộc Trợ lý (H07 `loai = 'troly'`): project có bộ não → mã đó, không → `chung`
    (QĐ584). Cuộc chatbot / khách / không có → None (CDA 6.31 điểm 03-6: 0 dòng)."""
    if not hoithoai_id:
        return None
    cn = ketnoi.mo("Bot", thumuc)
    try:
        r = cn.execute("SELECT h.nguoidung_id, n.bonao, n.nguoidung_id, n.trangthai FROM hoithoai h"
                       " LEFT JOIN nhom_trochuyen n ON n.id = h.nhom_id WHERE h.id = ? AND h.loai = 'troly'",
                       (hoithoai_id,)).fetchone()
    finally:
        cn.close()
    if not r:
        return None
    if r[2] is not None and r[2] == r[0] and r[3] != "daxoa":
        try:
            return _bonao.ma_cua_project(r[1]), r[0]
        except ValueError:
            return _bonao.CHUNG, r[0]
    return _bonao.CHUNG, r[0]


def ghi_nen(loai: str, nguon_loai: str, bang_nguon: str, dong_nguon_id: str, hoithoai_id: str | None,
            thumuc: Path | None = None, **kw) -> str | None:
    """Gắn ghi T01 từ 01 thao tác có sẵn (H21, H13, G02): bộ não theo cuộc; cuộc không phải Trợ lý → 0 dòng; lỗi ghi T01
    chỉ ghi log, không làm hỏng thao tác gốc (CDA 6.31 điểm 03-7)."""
    try:
        bn = bonao_cua_cuoc(hoithoai_id, thumuc)
        if bn is None:
            return None
        return ghi(loai, nguon_loai, bang_nguon, dong_nguon_id, bonao=bn[0], thumuc=thumuc, **kw)
    except Exception:   # noqa: BLE001 – sổ sự việc không chặn việc chính
        log.warning("suviec: không ghi được sự việc %s", loai)
        return None
