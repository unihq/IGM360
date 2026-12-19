"""Kho tài liệu project – nạp 01 tệp (0.12.1a T121a-06; QĐ812, QĐ813, QĐ506, QĐ810; CDA phiếu 24 K4, K5, K7, K8,
mục 6.7.7 S1–S8).

Thứ tự:
- Trước khi đọc thân yêu cầu (`kiem_truoc`): project của mình (không → 404, K7) → Google Drive bật + đã nối (QĐ812) →
  ổ trống: (ổ trống − 300 MB − byte các lượt đang nhận) < 5 GB → từ chối (QĐ813, S4, S7).
- Nhận (`TepNhan`): ghi theo khối ra tệp tạm 600 trong `tam_kho/` (ngoài `bonao/`, `hoso/`, `chiase_tep/` – S6), băm
  cùng lúc, vượt 300 MB → dừng, xóa tệp tạm, 413 `qua_lon` (không tin `Content-Length`).
- `bat_dau`: trùng băm cùng project đã xong → "giống hệt", dừng (QĐ506, S1); ghi H16 `cho`; phần sau chạy nền (K5).
- `xu_ly` (nền): khóa theo băm bao bước đẩy Drive + ghi B02 (S3); có B02 sẵn → không đẩy lần 2 (S1); đẩy ngay, không qua
  hàng chờ M01 (QĐ812) → B02 `drive_file_id` → H16 `filegoc_id` (S5) → bóc (`docchu.boc`) → `.md` có tiêu đề do máy chủ
  đặt, chữ tài liệu đã thoát (K4) → 01 commit `kho:` (QĐ810) → H16 `xong` → chỉ mục (T121a-03) → xóa tệp tạm.
- Lỗi giữa chừng → H16 `loi` (giữ dòng – S8), `.md` chưa xong thì xóa, tệp tạm xóa. Khởi động: H16 kho `cho` / `dang`
  → `loi`, tệp tạm còn sót → xóa (S2).
- F04 ghi mã H16, cỡ; không ghi chữ tài liệu, không ghi tên tệp.
"""
import contextlib
import hashlib
import logging
import os
import re
import shutil
import sqlite3
import tempfile
import threading
from pathlib import Path

from maychu.dulieu import bonao, chimuc, ketnoi, maso, muigio

log = logging.getLogger(__name__)

MB = 1024 * 1024
GB = 1024 * MB
TRAN_TEP = 300 * MB           # QĐ813: 01 tệp ≤ 300 MB
O_TRONG_TOITHIEU = 5 * GB     # QĐ813: sau khi ghi còn < 5 GB → từ chối
SO_LAN_DAY = 3                # TẠM (Kehoach 3b.10 bước 4): thử đẩy Drive 03 lần trong lượt
THUMUC_TAM = "tam_kho"        # S6: ngoài bonao/, hoso/, chiase_tep/
TRAN_KYTU = 2_000_000          # QĐ815 (anh 10/12 18:24 "Chọn B", ảnh 503): trần ký tự / tệp nạp kho, dừng bóc khi đủ trần → H16 cat
HANG_MOI_KHOI = 100           # Excel: 01 tiêu đề `## trang tính <tên>, hàng a–b` mỗi 100 hàng (CTO đặt – QĐ723)
LOAI = "kho"

# Chữ người dùng thấy – bảng CDO 151.Chu_0121a, anh duyệt QĐ816 (10/12 20:25, ảnh 504 cột xanh; qua_lon dòng 11 theo hướng B):
# mục 1 B, mục 2 A, mục 3 A dòng 1–2; mục 6 cột A: mã lỗi qua_lon, o_day, sai_loai, ghi chú H16 loi_giua_chung, may_dung; mục 7 cat_tran.
CHU = {
    "can_drive_chu": "Kết nối Google Drive trước khi nạp tài liệu.",
    "can_drive_khac": "Kho chỉ nhận tài liệu khi tài khoản Chủ đã kết nối Google Drive.",
    "chua_day": "{ten} chưa đẩy được lên Google Drive nên kho chưa nhận. Nạp lại tệp này.",
    "giong_het": "{ten} giống hệt bản đang có, không nạp lại.",
    "giong_het_ten_khac": "{ten} giống hệt tài liệu \"{ten_cu}\" đã có trong kho, không nạp lại.",
    "qua_lon": "{ten} quá lớn: mỗi tệp tối đa 300\u00a0MB. Tách nhỏ tệp rồi nạp lại.",                       # QĐ816 dòng 11
    "o_day": "Ổ trống máy chủ không đủ để nhận {ten} (luôn giữ 5\u00a0GB trống). Dọn bớt rồi nạp lại.",          # QĐ816
    "sai_loai": "{ten}: kho chỉ nhận PDF, Word, Excel.",                                                    # QĐ816
    "loi_giua_chung": "Đọc chữ dừng giữa chừng. Nạp lại tệp này.",                                         # QĐ816
    "may_dung": "Máy chủ khởi động lại khi đang đọc tệp. Nạp lại tệp này.",                                # QĐ816
    "cat_tran": "{ten}: chỉ đọc 2.000.000\u00a0ký\u00a0tự đầu. Tách tệp để nạp phần còn lại.",   # CDO 151 mục 7 (QĐ815), duyệt QĐ816
    "da_go": "Đã gỡ {ten} khỏi kho.",                                                       # QĐ819 K15
    "dang_boc": "AI đang đọc {ten}. Chờ đọc xong rồi thử lại.",                             # QĐ822 #11
    "duong_sai": "Không tìm thấy bản chữ của {ten} trong kho. Báo người quản trị phần mềm để kiểm tra.",   # QĐ822 #12
    "loi_go": "Chưa gỡ được {ten}. Thử lại sau.",                                            # QĐ822 #13
    "da_go_thay": "{ten} đã gỡ khỏi kho nên không thay được. Bấm Nạp tài liệu để nạp tệp mới.",   # QĐ822 #14
    "dang_thay": "{ten} đang được thay bằng bản mới. Chờ đọc xong bản mới rồi thử lại.",     # QĐ822 #15
    "da_thay": "{ten} đã được thay bằng bản mới. Chọn bản mới trong danh sách.",             # QĐ822 #16
    "dang_dung": "{ten} đang là bản AI dùng, không cần khôi phục.",                          # QĐ822 #17
    "mat_tep_drive": "Tệp gốc của {ten} không còn trên Google Drive nên không khôi phục được.",  # QĐ822 #18
    "loi_drive": "Chưa tải được {ten} từ Google Drive. Thử lại sau.",                        # QĐ822 #19
    "lech_bam": "Tệp gốc của {ten} trên Google Drive đã bị sửa sau lần nạp nên không khôi phục được.",   # QĐ822 #20
}


def chu_loi(ma: str, ten: str) -> str | None:
    """Câu báo cho mã lỗi nạp kho (413 / 415 / 507) – None khi mã không có câu riêng."""
    return CHU[ma].format(ten=ten) if ma in ("qua_lon", "o_day", "sai_loai") else None


class LoiKho(Exception):
    """Lỗi trả về giao diện: `ma_http`, `ma` (mã lỗi), `chu` (câu đã duyệt hoặc None khi chữ chờ CDO)."""

    def __init__(self, ma_http: int, ma: str, chu: str | None = None):
        super().__init__(ma)
        self.ma_http, self.ma, self.chu = ma_http, ma, chu


_KHOA_DEM = threading.Lock()
_DANG_NHAN = 0                                   # S7: tổng byte các lượt nạp đang nhận (01 tiến trình)
_KHOA_BAM: dict[str, threading.Lock] = {}        # S3: 01 khóa / băm
_DANG_NAP: set[tuple[str, str]] = set()          # (mã H15, băm) đang nạp – 02 lượt cùng tệp cùng project
_LUONG: set[threading.Thread] = set()


def _khoa_bam(mabam: str) -> threading.Lock:
    with _KHOA_DEM:
        return _KHOA_BAM.setdefault(mabam, threading.Lock())


def dang_nhan() -> int:
    with _KHOA_DEM:
        return _DANG_NHAN


def _cong_dang_nhan(n: int) -> None:
    global _DANG_NHAN
    with _KHOA_DEM:
        _DANG_NHAN = max(0, _DANG_NHAN + n)


def thumuc_tam(thumuc: Path | None = None) -> Path:
    p = (thumuc or ketnoi.thumuc_dulieu()) / THUMUC_TAM
    p.mkdir(parents=True, exist_ok=True)
    os.chmod(p, 0o700)
    return p


def _o_trong(thumuc: Path | None) -> int:
    return shutil.disk_usage(thumuc or ketnoi.thumuc_dulieu()).free


def kiem_truoc(nhom_id: str, p: dict, ten: str, thumuc: Path | None = None) -> dict:
    """Trước khi đọc thân yêu cầu. Trả {nhom_id, bonao (mã bộ não)}. Lỗi → LoiKho (0 byte ghi đĩa, 0 dòng)."""
    nguoi = p["nguoidung_id"]
    cn = ketnoi.mo("Bot", thumuc)
    try:
        r = cn.execute("SELECT nguoidung_id, bonao FROM nhom_trochuyen WHERE id = ? AND (trangthai IS NULL OR trangthai != 'daxoa')",
                       (nhom_id,)).fetchone() if isinstance(nhom_id, str) else None
    finally:
        cn.close()
    if not r or r[0] != nguoi:
        raise LoiKho(404, "khong_co")                                  # K7: không lộ project có tồn tại
    from maychu.hethong.mohinh import docchu
    if not docchu.la_tep_boc(Path(ten)):
        raise LoiKho(415, "sai_loai", chu_loi("sai_loai", ten))        # chỉ Word / Excel / PDF bóc được
    kiem_cho_nhan(p, ten, thumuc)
    return {"nhom_id": nhom_id, "bonao": bonao.ma_cua_project(r[1])}


def kiem_cho_nhan(p: dict, ten: str, thumuc: Path | None = None) -> None:
    """Google Drive đã nối (QĐ812) và ổ còn chỗ (QĐ813) – dùng chung cho kho và Cổng nạp (0.12.8 T128-02); không xét loại tệp."""
    from maychu.hethong.caidat import thongso
    from maychu.ketnoi import drive
    if not (thongso.drive_bat(thumuc) and drive.dang_noi(thumuc)):     # QĐ812 – cùng điều kiện `saoluu.py` 120
        raise LoiKho(409, "can_drive", CHU["can_drive_chu" if p.get("vaitro") == "chu" else "can_drive_khac"])
    if _o_trong(thumuc) - TRAN_TEP - dang_nhan() < O_TRONG_TOITHIEU:  # QĐ813, S4, S7
        raise LoiKho(507, "o_day", chu_loi("o_day", ten))


class TepNhan:
    """Nhận thân yêu cầu theo khối ra 01 tệp tạm 600; băm cùng lúc; vượt 300 MB → LoiKho 413 (đã xóa tệp tạm)."""

    def __init__(self, duoi: str = "", thumuc: Path | None = None):
        # đuôi tệp giữ theo tên gốc: `docchu.boc` chọn cách bóc theo đuôi
        fd, ten = tempfile.mkstemp(prefix=".nap_", suffix=duoi if re.fullmatch(r"\.[a-z0-9]{1,10}", duoi or "") else "",
                                   dir=thumuc_tam(thumuc))
        os.chmod(ten, 0o600)
        self.f, self.tam, self.bam, self.co = os.fdopen(fd, "wb"), Path(ten), hashlib.sha256(), 0

    def ghi(self, khoi: bytes) -> None:
        if not khoi:
            return
        if self.co + len(khoi) > TRAN_TEP:
            self.huy()
            raise LoiKho(413, "qua_lon")                               # câu: api ghép tên (chu_loi)
        self.f.write(khoi)
        self.bam.update(khoi)
        self.co += len(khoi)
        _cong_dang_nhan(len(khoi))

    def xong(self) -> tuple[Path, str, int]:
        self.f.close()
        _cong_dang_nhan(-self.co)
        return self.tam, self.bam.hexdigest(), self.co

    def huy(self) -> None:
        if not self.f.closed:
            self.f.close()
            _cong_dang_nhan(-self.co)
        self.tam.unlink(missing_ok=True)


def _h16(cn, h16: str, **cot) -> None:
    cn.execute(f"UPDATE tailieu_gan SET {', '.join(f'{k} = ?' for k in cot)} WHERE id = ?", [*cot.values(), h16])


def _sua_h16(thumuc, h16: str, **cot) -> None:
    cn = ketnoi.mo("Bot", thumuc)
    try:
        _h16(cn, h16, **cot)
    finally:
        cn.close()


def _b02_theo_bam(thumuc, mabam: str):
    cn = ketnoi.mo("Hotho", thumuc)
    try:
        return cn.execute("SELECT id, ten_file FROM filegoc WHERE mabam_sha256 = ?", (mabam,)).fetchone()
    finally:
        cn.close()


def _b02_da_day(thumuc, mabam: str):
    """B02 cùng băm ĐÃ có bản gốc trên Drive. Dòng của Cổng nạp đẩy lỗi (`loi`, chưa có mã Drive) không tính (0.12.8 T128-02)."""
    cn = ketnoi.mo("Hotho", thumuc)
    try:
        return cn.execute("SELECT id, ten_file FROM filegoc WHERE mabam_sha256 = ? AND trangthai_day = 'da_day'"
                          " AND drive_file_id IS NOT NULL", (mabam,)).fetchone()
    finally:
        cn.close()


def ghi_da_day(cn, mabam: str, drive_id: str) -> None:
    """Điền bản gốc vừa đẩy vào dòng B02 sẵn có (kho và Cổng nạp dùng chung, gọi trong khóa băm)."""
    cn.execute("UPDATE filegoc SET drive_file_id = ?, noi_luu = 'drive', trangthai_day = 'da_day', day_luc = ? WHERE mabam_sha256 = ?",
               (drive_id, muigio.gio_luu(), mabam))


def _f04(lenhcon: str, tomtat: str, ketqua: str = "dat", nguoi_id: str | None = None, thumuc=None) -> None:
    try:
        from maychu.hethong import nhatky
        nhatky.ghi(LOAI, lenhcon, tomtat, ketqua=ketqua, nguoi_id=nguoi_id, thumuc=thumuc)
    except Exception:  # noqa: BLE001 - ghi nhật ký lỗi không chặn nạp
        log.exception("ghi F04 kho lỗi")


def bat_dau(truoc: dict, p: dict, ten: str, tep: Path, mabam: str, co: int, thumuc: Path | None = None,
            nen: bool = True, thay_cho: str | None = None) -> dict:
    """Sau khi nhận đủ thân. Trùng → {ketqua: giong_het, chu} (tệp tạm đã xóa). Không trùng → ghi H16 `cho`, chạy nền
    `xu_ly`, trả {ketqua: dang_nap, tailieu_id}."""
    nhom, nguoi = truoc["nhom_id"], p["nguoidung_id"]
    with _khoa_bam(mabam):
        fg = _b02_theo_bam(thumuc, mabam)
        trung = None
        if fg:
            cn = ketnoi.mo("Bot", thumuc)
            try:
                trung = cn.execute("SELECT id, mota FROM tailieu_gan WHERE loai = ? AND nhom_id = ? AND filegoc_id = ? AND go_luc IS NULL"
                                   " AND boc_trangthai IN " + chimuc.SQL_DA_VAO_KHO, (LOAI, nhom, fg[0])).fetchone()
            finally:
                cn.close()
        if trung or (nhom, mabam) in _DANG_NAP:
            Path(tep).unlink(missing_ok=True)
            ten_cu = (trung[1] if trung else None) or ten
            chu = CHU["giong_het"].format(ten=ten) if ten_cu == ten else CHU["giong_het_ten_khac"].format(ten=ten, ten_cu=ten_cu)
            _f04("nap", f"tệp trùng bản đã có ({co} byte)", nguoi_id=nguoi, thumuc=thumuc)
            return {"ketqua": "giong_het", "tailieu_id": trung[0] if trung else None, "chu": chu}
        _DANG_NAP.add((nhom, mabam))
    h16 = maso.tao()
    try:
        with (_khoa_h16(thay_cho) if thay_cho else contextlib.nullcontext()):   # T121b-04 P5 (b): xét lại trong khóa H16 cũ
            if thay_cho:
                kiem_ban_cu(nhom, thay_cho, p, thumuc)
            cn = ketnoi.mo("Bot", thumuc)
            try:
                cn.execute("INSERT INTO tailieu_gan (id, nhom_id, loai, mota, them_luc, boc_trangthai, thay_cho_id)"
                           " VALUES (?, ?, ?, ?, ?, 'cho', ?)", (h16, nhom, LOAI, ten, muigio.gio_luu(), thay_cho))
            finally:
                cn.close()
    except Exception:
        _DANG_NAP.discard((nhom, mabam))
        Path(tep).unlink(missing_ok=True)
        raise
    _f04("nap", f"nhận 01 tệp vào kho (H16 {h16}, {co} byte)", nguoi_id=nguoi, thumuc=thumuc)
    viec = dict(h16=h16, nhom=nhom, ma_bonao=truoc["bonao"], ten=ten, tep=Path(tep), mabam=mabam, co=co, nguoi=nguoi, thumuc=thumuc,
                thay_cho=thay_cho)
    if nen:
        t = threading.Thread(target=xu_ly, kwargs=viec, name=f"kho-{h16}", daemon=True)
        with _KHOA_DEM:
            _LUONG.add(t)
        t.start()
    else:
        xu_ly(**viec)
    return {"ketqua": "dang_nap", "tailieu_id": h16}


def cho_nen(giay: float | None = None) -> None:
    """Bài kiểm / tắt máy: chờ các lượt nạp nền xong."""
    with _KHOA_DEM:
        ds = list(_LUONG)
    for t in ds:
        t.join(giay)


def _day_drive(tep: Path, ten: str, nhom: str, thumuc) -> str:
    from maychu.ketnoi import drive
    loi = None
    for _ in range(SO_LAN_DAY):
        try:
            return drive.day_tep_kho(tep, ten, nhom, thumuc)
        except PermissionError:
            raise                                                      # mất quyền: thử lại không có ích
        except Exception as e:  # noqa: BLE001
            loi = e
    raise loi or RuntimeError("đẩy Drive lỗi")


def _ghi_b02(thumuc, ten: str, mabam: str, co: int, drive_id: str, nguoi: str) -> str:
    """S5: ghi B02 (đã đẩy Drive). Trùng băm (lượt khác ghi trước – S3) → dùng dòng có sẵn, F04 ghi mã Drive thừa."""
    ma, bay = maso.tao(), muigio.gio_luu()
    cn = ketnoi.mo("Hotho", thumuc)
    try:
        cn.execute("INSERT INTO filegoc (id, ten_file, mabam_sha256, dungluong_byte, dinhdang, noi_luu, drive_file_id, trangthai_day,"
                   " nhan_luc, day_luc, nguoi_gui) VALUES (?, ?, ?, ?, ?, 'drive', ?, 'da_day', ?, ?, ?)",
                   (ma, ten, mabam, co, Path(ten).suffix.lower().lstrip(".") or None, drive_id, bay, bay, nguoi))
        return ma
    except sqlite3.IntegrityError:
        r = cn.execute("SELECT id, drive_file_id, trangthai_day FROM filegoc WHERE mabam_sha256 = ?", (mabam,)).fetchone()
        if not r:
            raise
        if r[1] and r[2] == "da_day":
            _f04("nap", f"tệp Drive thừa {drive_id} (B02 đã có)", ketqua="loi", thumuc=thumuc)
        else:
            ghi_da_day(cn, mabam, drive_id)                            # dòng của Cổng nạp chưa có bản gốc → điền vào dòng đó
        return r[0]
    finally:
        cn.close()


_THOAT_DONG = re.compile(r"^(\s*)(#|---)", re.M)


def thoat(chu: str) -> str:
    """K4: chữ tài liệu không tạo được tiêu đề, liên kết `[[…]]`, khối đầu `---` trong `.md`."""
    chu = chu.replace("\r\n", "\n").replace("\r", "\n")
    chu = chu.replace("[[", "[​[").replace("]]", "]​]")
    return _THOAT_DONG.sub(lambda m: m.group(1) + "\\" + m.group(2), chu)


def _ten_tieude(s: str) -> str:
    return re.sub(r"\s+", " ", thoat(s)).strip()[:100] or "?"


DONG_TACH = 1000   # CDA M14 (B2): dòng bản chữ mới tối đa 1.000 ký tự (Read của Claude Code cắt dòng dài; công cụ đọc theo dòng)


def tach_dong(chu: str, n: int = DONG_TACH) -> str:
    """CDA M14 (B2): tách mỗi dòng dài hơn `n` ký tự – cắt ở dấu cách gần nhất trước `n` (bỏ đúng 01 dấu cách đó), dòng không
    có dấu cách thì cắt cứng. Chạy TRƯỚC `thoat` nên dòng mới bắt đầu bằng "#" vẫn được thoát (không thành tiêu đề giả).
    Chỉ áp lúc dựng bản chữ mới – bản chữ đã lưu giữ nguyên (QĐ817)."""
    ra = []
    for d in chu.replace("\r\n", "\n").replace("\r", "\n").split("\n"):
        while len(d) > n:
            k = d.rfind(" ", 1, n + 1)
            if k > 0:
                ra.append(d[:k])
                d = d[k + 1:]
            else:
                ra.append(d[:n])
                d = d[n:]
        ra.append(d)
    return "\n".join(ra)


_TRANG = re.compile(r"\[Trang (\d+)\]\n")
_SHEET = re.compile(r"\[([^\n\]]*)\]\n")


def dung_md(chu: str, ten_tep: str) -> str:
    """Bước 7: tiêu đề chỉ máy chủ đặt. PDF `## trang N`; Excel `## trang tính <tên>, hàng a–b`; Word `## văn bản` (cả tệp 01 khối) – chữ anh duyệt QĐ816 dòng 16, 18."""
    duoi = Path(ten_tep).suffix.lower()
    ra: list[str] = []
    if duoi == ".pdf":
        khoi, truoc, vt = [], 0, 0
        for m in _TRANG.finditer(chu):                                 # mốc `[Trang N]` của docchu: số tăng dần
            n = int(m.group(1))
            if n > truoc and (m.start() == 0 or chu[max(0, m.start() - 2):m.start()] == "\n\n"):
                if khoi:
                    khoi[-1][1] = chu[vt:m.start()]
                khoi.append([n, ""])
                truoc, vt = n, m.end()
        if khoi:
            khoi[-1][1] = chu[vt:]
            for n, s in khoi:
                ra.append(f"## trang {n}\n\n{thoat(tach_dong(s)).strip()}\n")
        else:
            ra.append(f"## trang 1\n\n{thoat(tach_dong(chu)).strip()}\n")
    elif duoi in (".xlsx", ".xlsm"):
        for phan in chu.split("\n\n"):
            m = _SHEET.match(phan)
            ten, dong = (m.group(1), phan[m.end():].split("\n")) if m else ("?", phan.split("\n"))
            dong = [d for d in dong if d.strip()]
            for i in range(0, len(dong), HANG_MOI_KHOI):
                k = dong[i:i + HANG_MOI_KHOI]
                ra.append(f"## trang tính {_ten_tieude(ten)}, hàng {i + 1}–{i + len(k)}\n\n"
                          + thoat(tach_dong("\n\n".join(k))).strip() + "\n")
    else:
        ra.append(f"## văn bản\n\n{thoat(tach_dong(chu)).strip()}\n")
    return "\n".join(ra)


def _gon_ghichu(chu: str, toi_da: int = 500) -> str:
    """Ghi chú H16 tối đa 500 ký tự; dài hơn thì cắt ở chỗ ngắt gần nhất và kết bằng "…" (QA LOI-0121a-QA-1: không cắt giữa số trang)."""
    if len(chu) <= toi_da:
        return chu
    dau = chu[:toi_da - 1]
    k = max(dau.rfind(", "), dau.rfind("; "), dau.rfind(" "))
    return (dau[:k] if k > 0 else dau).rstrip(" ,;") + "…"


def xu_ly(h16: str, nhom: str, ma_bonao: str, ten: str, tep: Path, mabam: str, co: int, nguoi: str,
          thumuc: Path | None = None, thay_cho: str | None = None) -> str:
    """Phần chạy nền (K5). Trả trạng thái H16 cuối: xong | cat | loi. `thay_cho` (T121b-04, QĐ506): bản mới ghi xong mới gỡ
    bản cũ – thêm `.md` mới + xóa `.md` cũ trong CÙNG 01 commit `kho:`, rồi đặt `go_luc` bản cũ; lỗi → bản cũ giữ nguyên."""
    md = None
    try:
        _sua_h16(thumuc, h16, boc_trangthai="dang")
        with _khoa_bam(mabam):                                         # S3: bao bước đẩy Drive + ghi B02
            fg = _b02_da_day(thumuc, mabam)
            if fg:
                fg_id = fg[0]                                          # S1: B02 sẵn bản gốc → không đẩy Drive lần 2
            else:
                try:
                    drive_id = _day_drive(tep, ten, nhom, thumuc)
                except Exception as e:  # noqa: BLE001
                    _sua_h16(thumuc, h16, boc_trangthai="loi", boc_ghichu=CHU["chua_day"].format(ten=ten), boc_luc=muigio.gio_luu())
                    _f04("nap", f"H16 {h16}: chưa đẩy được Drive ({type(e).__name__})", ketqua="loi", nguoi_id=nguoi, thumuc=thumuc)
                    return "loi"
                fg_id = _ghi_b02(thumuc, ten, mabam, co, drive_id, nguoi)
            _sua_h16(thumuc, h16, filegoc_id=fg_id)                    # S5
        from maychu.hethong.mohinh import docchu
        kq = docchu.boc(tep, ten, tran_kytu=TRAN_KYTU)
        if not kq or kq.get("chu") is None:
            bao = "; ".join((kq or {}).get("bao") or []) or docchu.CHU_DINHKEM["loi_doc"].format(ten=ten)
            _sua_h16(thumuc, h16, boc_trangthai="loi", boc_ghichu=_gon_ghichu(bao), boc_luc=muigio.gio_luu())
            _f04("nap", f"H16 {h16}: chưa bóc được chữ", ketqua="loi", nguoi_id=nguoi, thumuc=thumuc)
            return "loi"
        cat = {docchu.CHU_DINHKEM[k].format(ten=ten) for k in ("cat_trang", "cat_hang", "cat_kytu")}
        if kq.get("cat_tran"):
            kq["bao"] = [CHU["cat_tran"].format(ten=ten)] + list(kq.get("bao") or [])   # QA LOI-0121a-QA-1: câu QĐ815 đứng đầu, ghi chú cắt 500 ký tự không mất
        trangthai = "cat" if kq.get("cat_tran") or cat & set(kq.get("bao") or []) else "xong"   # bóc đến mức tối đa (QĐ460); trang ảnh quét: xong + ghi chú
        noidung = dung_md(kq["chu"], ten)
        phan = (bonao.THUMUC_NGUON, nhom, f"{h16}.md")
        md = bonao.duong_trong(ma_bonao, *phan, thumuc_dl=thumuc)
        cot = dict(boc_trangthai=trangthai, boc_ghichu=(_gon_ghichu("; ".join(kq["bao"])) if kq.get("bao") else None),
                   boc_luc=muigio.gio_luu(), duongdan=md.relative_to(bonao.thumuc(ma_bonao, thumuc)).as_posix())
        if _thumuc_daxoa(nhom, thumuc):                                # T124-09 (a): thư mục đã xóa giữa chừng → dừng, 0 commit
            _sua_h16(thumuc, h16, boc_trangthai="loi", boc_ghichu=CHU["loi_giua_chung"], boc_luc=muigio.gio_luu())
            _f04("nap", f"H16 {h16}: thư mục đã xóa, dừng nạp", ketqua="loi", nguoi_id=nguoi, thumuc=thumuc)
            return "loi"
        with (_khoa_h16(thay_cho) if thay_cho else contextlib.nullcontext()):
            if thay_cho:
                cu = _phan_cu(nhom, thay_cho, thumuc)
                c = bonao.thay_va_commit(ma_bonao, phan, noidung, cu, f"kho: thay {thay_cho} bằng {h16}", thumuc_dl=thumuc)
            else:
                c = bonao.ghi_va_commit(ma_bonao, phan, noidung, f"kho: nạp {h16}", thumuc_dl=thumuc)   # QĐ810: 01 commit kho:
            md = None                                                  # CDA N7: đã commit – không xóa tệp ở `finally`
            try:
                _ghi_xong(thumuc, h16, thay_cho, **cot)                # bản mới xong + gỡ bản cũ: 01 giao dịch
            except Exception:
                if c.get("commit"):                                    # bộ não về trạng thái trước: 01 commit hoàn tác
                    try:
                        bonao.hoan_tac_commit(ma_bonao, c["commit"], f"kho: hoàn tác {h16}", thumuc_dl=thumuc)
                    except Exception:  # noqa: BLE001
                        log.exception("hoàn tác commit kho lỗi")
                raise
        if thay_cho:
            _f04("thay", f"H16 {h16} thay H16 {thay_cho}", nguoi_id=nguoi, thumuc=thumuc)
        _f04("nap", f"H16 {h16}: nạp xong ({co} byte)", nguoi_id=nguoi, thumuc=thumuc)
        try:
            from maychu.dulieu import chimuc
            chimuc.dung_lai(ma_bonao, thumuc)
        except Exception:  # noqa: BLE001 - chỉ mục dựng lại ở lần khởi động / lần nạp kế
            log.exception("dựng chỉ mục sau nạp kho lỗi")
        return trangthai
    except Exception as e:  # noqa: BLE001
        log.exception("nạp kho lỗi")
        try:
            _sua_h16(thumuc, h16, boc_trangthai="loi", boc_ghichu=CHU["loi_giua_chung"], boc_luc=muigio.gio_luu())
        except Exception:  # noqa: BLE001
            log.exception("ghi H16 loi lỗi")
        _f04("nap", f"H16 {h16}: lỗi {type(e).__name__}", ketqua="loi", nguoi_id=nguoi, thumuc=thumuc)
        return "loi"
    finally:
        if md is not None:
            _xoa_md_chua_xong(ma_bonao, md, thumuc)
        Path(tep).unlink(missing_ok=True)
        _DANG_NAP.discard((nhom, mabam))
        with _KHOA_DEM:
            _LUONG.discard(threading.current_thread())


_KHOA_H16: dict[str, threading.Lock] = {}     # P5 (b): 01 khóa / H16 – gỡ, thay cùng 01 tài liệu không chạy song song


def _khoa_h16(h16: str) -> threading.Lock:
    with _KHOA_DEM:
        return _KHOA_H16.setdefault(h16, threading.Lock())


def _thumuc_daxoa(nhom_id: str, thumuc) -> bool:
    cn = ketnoi.mo("Bot", thumuc)
    try:
        return cn.execute("SELECT 1 FROM nhom_trochuyen WHERE id = ? AND trangthai = 'daxoa'", (nhom_id,)).fetchone() is not None
    finally:
        cn.close()


def _doc_h16(nhom_id: str, h16: str, p: dict, thumuc) -> dict:
    """P5 (e), K7: H16 kho thuộc project `nhom_id`, project của người gọi, chưa xóa – không thì LoiKho 404 (không lộ có tồn tại)."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        r = cn.execute("SELECT t.id, t.mota, t.boc_trangthai, t.duongdan, t.go_luc, n.bonao FROM tailieu_gan t"
                       " JOIN nhom_trochuyen n ON n.id = t.nhom_id WHERE t.id = ? AND t.nhom_id = ? AND t.loai = ?"
                       " AND n.nguoidung_id = ? AND (n.trangthai IS NULL OR n.trangthai != 'daxoa')",
                       (h16, nhom_id, LOAI, p["nguoidung_id"])).fetchone() if isinstance(h16, str) and isinstance(nhom_id, str) else None
    finally:
        cn.close()
    if not r:
        raise LoiKho(404, "khong_co")
    return {"id": r[0], "ten": r[1] or "", "tt": r[2], "duongdan": r[3], "go_luc": r[4], "bonao": bonao.ma_cua_project(r[5])}


def _phan_md(t: dict, nhom_id: str) -> tuple | None:
    """P5 (f), K1: đường bản chữ lấy từ H16 phải đúng `sources/<H15>/<H16>.md` (không `..`, không tuyệt đối); H16 chưa có
    bản chữ (bóc lỗi) → None; đường sai → LoiKho 409 (0 xóa). `bonao.duong_trong` kiểm thêm phần tên + `resolve()`."""
    if not t["duongdan"]:
        return None
    phan = tuple(str(t["duongdan"]).split("/"))
    if phan != (bonao.THUMUC_NGUON, nhom_id, f"{t['id']}.md"):
        raise LoiKho(409, "duong_sai", CHU["duong_sai"].format(ten=t["ten"]))
    return phan


def _dang_thay(h16: str, thumuc) -> bool:
    cn = ketnoi.mo("Bot", thumuc)
    try:
        return cn.execute("SELECT 1 FROM tailieu_gan WHERE thay_cho_id = ? AND go_luc IS NULL AND boc_trangthai IN ('cho', 'dang')",
                          (h16,)).fetchone() is not None
    finally:
        cn.close()


def kiem_ban_cu(nhom_id: str, h16: str, p: dict, thumuc: Path | None = None) -> dict:
    """T121b-04 (CDA 6.12 P5): bản cũ thay được – của project người gọi (404), chưa thay (409 `da_thay`), chưa gỡ (409 `da_go`),
    không đang bóc (409 `dang_boc`), không có bản mới đang bóc thay cho nó (409 `dang_thay`)."""
    t = _doc_h16(nhom_id, h16, p, thumuc)
    dang = _dang_thay(t["id"], thumuc)
    cn = ketnoi.mo("Bot", thumuc)
    try:
        da_thay = cn.execute("SELECT 1 FROM tailieu_gan WHERE thay_cho_id = ? AND boc_trangthai IN " + chimuc.SQL_DA_VAO_KHO,
                             (t["id"],)).fetchone() if t["go_luc"] else None
    finally:
        cn.close()
    if da_thay:                                                         # P5 (b): lần thay thứ 2 cùng bản cũ
        raise LoiKho(409, "da_thay", CHU["da_thay"].format(ten=t["ten"]))
    if t["go_luc"]:
        raise LoiKho(409, "da_go", CHU["da_go_thay"].format(ten=t["ten"]))
    if t["tt"] in ("cho", "dang"):
        raise LoiKho(409, "dang_boc", CHU["dang_boc"].format(ten=t["ten"]))
    if dang:
        raise LoiKho(409, "dang_thay", CHU["dang_thay"].format(ten=t["ten"]))
    return t


def _phan_cu(nhom_id: str, h16: str, thumuc) -> tuple | None:
    """Phần đường `.md` bản cũ (đọc lại lúc ghi bản mới); bản cũ đã gỡ / chưa có bản chữ / đường sai → None (chỉ ghi bản mới)."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        r = cn.execute("SELECT id, duongdan, go_luc FROM tailieu_gan WHERE id = ? AND nhom_id = ?", (h16, nhom_id)).fetchone()
    finally:
        cn.close()
    if not r or r[2] or not r[1]:
        return None
    phan = tuple(str(r[1]).split("/"))
    return phan if phan == (bonao.THUMUC_NGUON, nhom_id, f"{r[0]}.md") else None


def _ghi_xong(thumuc, h16: str, thay_cho: str | None, **cot) -> None:
    """CDA N7: H16 mới xong (+ gỡ bản cũ khi thay) trong 01 giao dịch – lỗi thì 0 dòng đổi."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        cn.execute("BEGIN IMMEDIATE")
        try:
            _h16(cn, h16, **cot)
            if thay_cho:
                cn.execute("UPDATE tailieu_gan SET go_luc = ? WHERE id = ? AND go_luc IS NULL", (muigio.gio_luu(), thay_cho))
            cn.execute("COMMIT")
        except BaseException:
            cn.execute("ROLLBACK")
            raise
    finally:
        cn.close()


def _ban_hien(h16: str, thumuc) -> str | None:
    """Bản đang dùng thay cho `h16` (đi theo chuỗi `thay_cho_id`, chỉ bản đã vào kho); chuỗi kết thúc ở bản đã gỡ → None."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        cur = h16
        for _ in range(1000):
            r = cn.execute("SELECT id, go_luc FROM tailieu_gan WHERE thay_cho_id = ? AND boc_trangthai IN " + chimuc.SQL_DA_VAO_KHO
                           + " ORDER BY rowid DESC LIMIT 1", (cur,)).fetchone()
            if not r:
                return None
            if r[1] is None:
                return r[0]
            cur = r[0]
        return None
    finally:
        cn.close()


def khoi_phuc(nhom_id: str, h16: str, p: dict, thumuc: Path | None = None) -> dict:
    """0.12.1b T121b-05 (QĐ504, QĐ506; CDA 6.12 P6): khôi phục 01 bản cũ (đã gỡ / đã bị thay) = tải lại tệp gốc từ Drive theo
    B02 vào tệp tạm `tam_kho/` rồi chạy chuỗi nạp; còn bản đang dùng thay cho nó → 01 lần THAY (T121b-04), không còn → nạp lại.
    Tệp không còn trên Drive → 409 `mat_tep_drive`; Drive lỗi → 502 `loi_drive`; vượt 300 MB → 413; tệp tải về khác mã băm
    B02 đã nạp (CDA M9) → 409 `lech_bam` – bản hiện tại giữ nguyên."""
    t = _doc_h16(nhom_id, h16, p, thumuc)
    if not t["go_luc"]:
        raise LoiKho(409, "dang_dung", CHU["dang_dung"].format(ten=t["ten"]))
    try:
        truoc = kiem_truoc(nhom_id, p, t["ten"], thumuc)
    except LoiKho as e:
        raise LoiKho(e.ma_http, e.ma, e.chu or chu_loi(e.ma, t["ten"])) from None
    cn = ketnoi.mo("Bot", thumuc)
    try:
        (fg,) = cn.execute("SELECT filegoc_id FROM tailieu_gan WHERE id = ?", (t["id"],)).fetchone()
    finally:
        cn.close()
    cn = ketnoi.mo("Hotho", thumuc)
    try:
        r = cn.execute("SELECT drive_file_id, mabam_sha256 FROM filegoc WHERE id = ?", (fg,)).fetchone() if fg else None
    finally:
        cn.close()
    if not r or not r[0]:
        raise LoiKho(409, "mat_tep_drive", CHU["mat_tep_drive"].format(ten=t["ten"]))
    hien = _ban_hien(t["id"], thumuc)
    if hien:
        kiem_ban_cu(nhom_id, hien, p, thumuc)                           # bản đang dùng đang bóc / đang được thay → từ chối
    from maychu.ketnoi import drive
    w = TepNhan(os.path.splitext(t["ten"])[1].lower(), thumuc)
    try:
        drive.tai_tep(r[0], w.ghi, thumuc)
    except LoiKho as e:                                                 # 413 vượt 300 MB (TepNhan đã xóa tệp tạm)
        w.huy()
        raise LoiKho(e.ma_http, e.ma, e.chu or chu_loi(e.ma, t["ten"])) from None
    except FileNotFoundError:
        w.huy()
        _f04("khoiphuc", f"H16 {t['id']}: tệp gốc không còn trên Drive", ketqua="loi", nguoi_id=p["nguoidung_id"], thumuc=thumuc)
        raise LoiKho(409, "mat_tep_drive", CHU["mat_tep_drive"].format(ten=t["ten"])) from None
    except Exception as e:  # noqa: BLE001
        w.huy()
        _f04("khoiphuc", f"H16 {t['id']}: tải Drive lỗi ({type(e).__name__})", ketqua="loi", nguoi_id=p["nguoidung_id"], thumuc=thumuc)
        raise LoiKho(502, "loi_drive", CHU["loi_drive"].format(ten=t["ten"])) from None
    tep, mabam, co = w.xong()
    if r[1] and mabam != r[1]:   # CDA M9 (QĐ504, QĐ506): chỉ khôi phục ĐÚNG bản đã nạp – tệp trên Drive bị sửa → không nạp
        tep.unlink(missing_ok=True)
        _f04("khoiphuc", f"H16 {t['id']}: tệp gốc trên Drive khác mã băm đã nạp", ketqua="loi", nguoi_id=p["nguoidung_id"],
             thumuc=thumuc)
        raise LoiKho(409, "lech_bam", CHU["lech_bam"].format(ten=t["ten"]))
    _f04("khoiphuc", f"khôi phục H16 {t['id']} ({co} byte)" + (f", thay H16 {hien}" if hien else ""), nguoi_id=p["nguoidung_id"],
         thumuc=thumuc)
    return bat_dau(truoc, p, t["ten"], tep, mabam, co, thumuc, True, hien)


def go(nhom_id: str, h16: str, p: dict, thumuc: Path | None = None) -> dict:
    """0.12.1b T121b-03 (QĐ504, QĐ810; CDA 6.12 P5): gỡ 01 tài liệu khỏi kho – xóa bản chữ + 01 commit `kho:`, đặt `go_luc`,
    bỏ đoạn khỏi chỉ mục. Giữ tệp gốc trên Drive và dòng B02 (dùng chung giữa project – CDA 6.10 (a)). Đang bóc → 409.
    Commit lỗi → hoàn tác, không đặt `go_luc` (LoiKho 500). Gỡ rồi → báo đã gỡ, 0 commit."""
    t = _doc_h16(nhom_id, h16, p, thumuc)
    xong = {"ketqua": "da_go", "tailieu_id": t["id"], "chu": CHU["da_go"].format(ten=t["ten"])}
    with _khoa_h16(t["id"]):
        t = _doc_h16(nhom_id, h16, p, thumuc)                           # đọc lại trong khóa
        if t["go_luc"]:
            return xong
        if t["tt"] in ("cho", "dang"):                                 # P5 (a)
            raise LoiKho(409, "dang_boc", CHU["dang_boc"].format(ten=t["ten"]))
        if _dang_thay(t["id"], thumuc):                                # T121b-04: bản mới đang bóc thay bản này
            raise LoiKho(409, "dang_thay", CHU["dang_thay"].format(ten=t["ten"]))
        phan = _phan_md(t, nhom_id)
        if phan is not None:
            try:
                kq = bonao.xoa_va_commit(t["bonao"], phan, f"kho: gỡ {t['id']}", thumuc_dl=thumuc)
            except (bonao.LoiGhi, ValueError) as e:
                _f04("go", f"H16 {t['id']}: chưa gỡ được ({type(e).__name__})", ketqua="loi", nguoi_id=p["nguoidung_id"], thumuc=thumuc)
                raise LoiKho(409 if isinstance(e, ValueError) else 500, "duong_sai" if isinstance(e, ValueError) else "loi_go",
                             CHU["duong_sai" if isinstance(e, ValueError) else "loi_go"].format(ten=t["ten"])) from None
        else:
            kq = {"commit": None}
        _sua_h16(thumuc, t["id"], go_luc=muigio.gio_luu())
    _f04("go", f"gỡ H16 {t['id']} khỏi kho (commit {kq.get('commit') or 'không có'})", nguoi_id=p["nguoidung_id"], thumuc=thumuc)
    _tri_thuc_sau_go(t, p, thumuc)
    try:
        from maychu.dulieu import chimuc
        chimuc.dung_lai(t["bonao"], thumuc)
    except Exception:  # noqa: BLE001 - `tim` đã loại H16 có `go_luc`; chỉ mục dựng lại ở lần sau
        log.exception("dựng chỉ mục sau gỡ kho lỗi")
    return xong


def _tri_thuc_sau_go(t: dict, p: dict, thumuc: Path | None) -> None:
    """0.12.3 T123-06a (QĐ507; CDA 6.30.7 P4): sau commit `kho:` của việc gỡ, mục tri thức của bộ não chỉ còn nguồn đã gỡ →
    hết hiệu lực, commit `hoc:` RIÊNG (hoàn tác từng bước). Lỗi không làm hỏng việc gỡ: gỡ vẫn xong, F04 01 dòng lỗi,
    chỉ mục vẫn lọc mục đó lúc nạp (`chimuc.nguon_dong`), lần gỡ sau ghi bù."""
    _dong_tri_thuc(t["bonao"], f"H16 {t['id']}", p["nguoidung_id"], thumuc)


def _dong_tri_thuc(ma_bonao: str, ly_do: str, nguoi: str | None, thumuc: Path | None) -> None:
    """Đóng hạn tri thức chỉ còn nguồn đã gỡ (QĐ507) – dùng chung cho gỡ 01 tài liệu và gỡ cả thư mục (T124-09)."""
    try:
        from maychu.dulieu import trithuc
        kq = trithuc.dong_theo_nguon_go(ma_bonao, muigio.hom_nay(), ly_do, thumuc)
    except Exception as e:  # noqa: BLE001
        _f04("go", f"{ly_do}: chưa ghi được tri thức hết hiệu lực ({type(e).__name__})", ketqua="loi", nguoi_id=nguoi, thumuc=thumuc)
        return
    if kq["ma"]:
        _f04("go", f"{ly_do}: {len(kq['ma']):02d} mục tri thức hết hiệu lực ({', '.join(kq['ma'])}; commit {kq['commit']})",
             nguoi_id=nguoi, thumuc=thumuc)


# ---- 0.12.4 T124-09 (QĐ835 "A. Gỡ kho"; QĐ504, QĐ507; CDA phiếu 24 mục 6.37.3 điều kiện (a)–(f)): xóa thư mục trò chuyện
# = các cuộc ra ngoài (giữ nguyên) → gỡ mọi tài liệu kho của thư mục (bản chữ + chỉ mục; tệp gốc giữ trên Drive) → tri
# thức chỉ dựa vào các tài liệu đó hết hiệu lực → H15 `daxoa`. 0 bảng, 0 cột.
_SQL_THUMUC = "SELECT nguoidung_id, bonao FROM nhom_trochuyen WHERE id = ? AND (trangthai IS NULL OR trangthai != 'daxoa')"


def dem_xoa_thumuc(nhom_id: str, p: dict, thumuc: Path | None = None) -> dict:
    """0.12.4 T124-09 M6 (QĐ835, chữ T6-04…T6-06): số cho hộp xóa thư mục, chỉ đọc, 0 commit – {so_cuoc (cuộc sẽ ra ngoài,
    như `xoa_thumuc`), so_tailieu (tài liệu kho sẽ gỡ), so_trithuc (mục sẽ hết hiệu lực theo QĐ507)}. Không phải thư mục của
    người gọi / đã xóa → LoiKho 404."""
    from maychu.dulieu import trithuc
    nguoi = p["nguoidung_id"]
    if not isinstance(nhom_id, str):
        raise LoiKho(404, "khong_co")
    cn = ketnoi.mo("Bot", thumuc)
    try:
        r = cn.execute(_SQL_THUMUC, (nhom_id,)).fetchone()
        if not r or r[0] != nguoi:
            raise LoiKho(404, "khong_co")
        so = cn.execute("SELECT COUNT(*) FROM hoithoai WHERE nhom_id = ?", (nhom_id,)).fetchone()[0]
        ds = [x[0] for x in cn.execute("SELECT id FROM tailieu_gan WHERE nhom_id = ? AND loai = ? AND go_luc IS NULL",
                                       (nhom_id, LOAI))]
    finally:
        cn.close()
    k = trithuc.dem_theo_nguon_go(bonao.ma_cua_project(r[1]), ds, muigio.hom_nay(), thumuc) if ds else 0
    return {"so_cuoc": so, "so_tailieu": len(ds), "so_trithuc": k}


def xoa_thumuc(nhom_id: str, p: dict, thumuc: Path | None = None) -> dict:
    """Trả {so_cuoc, so_tailieu (tài liệu đem gỡ), chua_go (tài liệu chưa gỡ được – gỡ bù lúc khởi động)}.
    (f) không phải thư mục của người gọi / đã xóa → LoiKho 404. (b) còn tài liệu đang đọc / đang thay → LoiKho 409
    `dang_boc`, chưa đổi gì. (a) đặt `daxoa` TRƯỚC rồi mới gỡ, trong khóa H16 của mọi tài liệu (lượt gỡ / thay cùng tài liệu
    chờ; lượt nạp mới bị `kiem_truoc` chặn). (c) cả thư mục 01 commit `kho:` + 01 commit `hoc:`. (d) lỗi giữa chừng →
    `daxoa` giữ, F04 ghi tài liệu chưa gỡ, `go_bu` lúc khởi động gỡ lại. (e) không qua `_doc_h16` (đòi thư mục chưa xóa)."""
    nguoi = p["nguoidung_id"]
    if not isinstance(nhom_id, str):
        raise LoiKho(404, "khong_co")
    cn = ketnoi.mo("Bot", thumuc)
    try:
        r = cn.execute(_SQL_THUMUC, (nhom_id,)).fetchone()
        ds = [x[0] for x in cn.execute("SELECT id FROM tailieu_gan WHERE nhom_id = ? AND loai = ? AND go_luc IS NULL",
                                       (nhom_id, LOAI))] if r and r[0] == nguoi else []
    finally:
        cn.close()
    if not r or r[0] != nguoi:
        raise LoiKho(404, "khong_co")
    for _ in range(_LAN_KHOA):
        with contextlib.ExitStack() as khoa:
            for h in sorted(ds):                                       # 01 thứ tự lấy khóa: không khóa chéo
                khoa.enter_context(_khoa_h16(h))
            cn = ketnoi.mo("Bot", thumuc)
            try:
                cn.execute("BEGIN IMMEDIATE")
                try:
                    r = cn.execute(_SQL_THUMUC, (nhom_id,)).fetchone()     # đọc lại trong giao dịch
                    if not r or r[0] != nguoi:
                        raise LoiKho(404, "khong_co")
                    dang = cn.execute("SELECT mota FROM tailieu_gan WHERE nhom_id = ? AND loai = ? AND go_luc IS NULL"
                                      " AND boc_trangthai IN ('cho', 'dang') LIMIT 1", (nhom_id, LOAI)).fetchone()
                    if dang:                                           # (b): bản mới thay bản cũ cũng là dòng `cho` / `dang`
                        raise LoiKho(409, "dang_boc", CHU["dang_boc"].format(ten=dang[0] or ""))
                    moi = [x[0] for x in cn.execute("SELECT id FROM tailieu_gan WHERE nhom_id = ? AND loai = ? AND go_luc IS NULL",
                                                    (nhom_id, LOAI))]
                    if set(moi) != set(ds):                            # CDA SOAT-0124 (2) điểm 1: danh sách đổi giữa 02 lần
                        cn.execute("ROLLBACK")                         # đọc → bỏ khóa, lấy khóa theo danh sách mới, làm lại
                        ds = moi
                        continue
                    so = cn.execute("UPDATE hoithoai SET nhom_id = NULL WHERE nhom_id = ?", (nhom_id,)).rowcount
                    cn.execute("UPDATE nhom_trochuyen SET trangthai = 'daxoa', cap_nhat_luc = ? WHERE id = ?",
                               (muigio.gio_luu(), nhom_id))
                    cn.execute("COMMIT")
                except BaseException:
                    if cn.in_transaction:
                        cn.execute("ROLLBACK")
                    raise
            finally:
                cn.close()
            chua = _go_thumuc(nhom_id, bonao.ma_cua_project(r[1]), ds, nguoi, thumuc)
            break
    else:
        raise LoiKho(409, "dang_boc", CHU["dang_boc"].format(ten=""))
    _f04("xoa", f"xóa thư mục {nhom_id}: {so:02d} cuộc ra ngoài, gỡ {len(ds) - chua:02d}/{len(ds):02d} tài liệu kho",
         nguoi_id=nguoi, thumuc=thumuc)
    return {"so_cuoc": so, "so_tailieu": len(ds), "chua_go": chua}


_LAN_KHOA = 5     # số lần lấy lại khóa H16 khi danh sách tài liệu đổi giữa 02 lần đọc


def _go_thumuc(nhom_id: str, ma_bonao: str, ds: list, nguoi: str | None, thumuc: Path | None) -> int:
    """Gọi trong khóa H16 của `ds`. Gỡ các H16 chưa gỡ: xóa mọi bản chữ trong 01 commit `kho:`, đặt `go_luc` 01 giao dịch,
    đóng hạn tri thức (01 commit `hoc:`), dựng lại chỉ mục. Trả số tài liệu chưa gỡ được (0 khi xong hết)."""
    if not ds:
        return 0
    cn = ketnoi.mo("Bot", thumuc)
    try:
        dau = ",".join("?" for _ in ds)
        dong = cn.execute(f"SELECT id, duongdan FROM tailieu_gan WHERE id IN ({dau}) AND go_luc IS NULL", list(ds)).fetchall()
    finally:
        cn.close()
    if not dong:
        return 0
    phan, duoc, sai = [], [], []
    for h, dd in dong:
        ph = tuple(str(dd).split("/")) if dd else None
        if ph is not None and ph != (bonao.THUMUC_NGUON, nhom_id, f"{h}.md"):   # đường sai (K1): không xóa, giữ chờ xem
            sai.append(h)
            continue
        duoc.append(h)
        if ph is not None:
            phan.append(ph)
    try:
        kq = bonao.xoa_nhieu_va_commit(ma_bonao, phan, f"kho: gỡ thư mục {nhom_id}", thumuc_dl=thumuc) if phan else {"commit": None}
        if duoc:
            luc = muigio.gio_luu()
            cn = ketnoi.mo("Bot", thumuc)
            try:
                cn.execute("BEGIN IMMEDIATE")
                try:
                    cn.executemany("UPDATE tailieu_gan SET go_luc = ? WHERE id = ?", [(luc, h) for h in duoc])
                    cn.execute("COMMIT")
                except BaseException:
                    cn.execute("ROLLBACK")
                    raise
            finally:
                cn.close()
    except Exception as e:  # noqa: BLE001 - (d): thư mục vẫn `daxoa`, gỡ bù lúc khởi động
        log.exception("gỡ kho của thư mục đã xóa lỗi")
        ids = [h for h, _ in dong]
        _f04("go", f"thư mục {nhom_id}: chưa gỡ được {len(ids):02d} tài liệu ({', '.join(ids)}; {type(e).__name__})", ketqua="loi",
             nguoi_id=nguoi, thumuc=thumuc)
        return len(ids)
    if sai:
        _f04("go", f"thư mục {nhom_id}: đường bản chữ sai, chưa gỡ {', '.join(sai)}", ketqua="loi", nguoi_id=nguoi, thumuc=thumuc)
    _f04("go", f"gỡ thư mục {nhom_id} khỏi kho: {len(duoc):02d} tài liệu (commit {kq.get('commit') or 'không có'})",
         nguoi_id=nguoi, thumuc=thumuc)
    _dong_tri_thuc(ma_bonao, f"thư mục {nhom_id}", nguoi, thumuc)
    try:
        chimuc.dung_lai(ma_bonao, thumuc)
    except Exception:  # noqa: BLE001 - `tim` đã loại H16 có `go_luc`; chỉ mục dựng lại ở lần sau
        log.exception("dựng chỉ mục sau gỡ thư mục lỗi")
    return len(sai)


def go_bu(thumuc: Path | None = None) -> int:
    """Lúc khởi động (sau `don_khoi_dong`): tài liệu kho chưa gỡ của thư mục `daxoa` (lỗi giữa chừng, lượt nạp lọt sau
    lúc xóa) → gỡ theo từng thư mục như `xoa_thumuc`. Trả số tài liệu đã gỡ bù."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        dong = cn.execute("SELECT t.id, t.nhom_id, n.bonao FROM tailieu_gan t JOIN nhom_trochuyen n ON n.id = t.nhom_id"
                          " WHERE t.loai = ? AND t.go_luc IS NULL AND n.trangthai = 'daxoa'"
                          " AND (t.boc_trangthai IS NULL OR t.boc_trangthai NOT IN ('cho', 'dang'))", (LOAI,)).fetchall()
    finally:
        cn.close()
    theo: dict[str, tuple] = {}
    for h, nhom, bn in dong:
        theo.setdefault(nhom, (bn, []))[1].append(h)
    so = 0
    for nhom, (bn, ds) in theo.items():
        try:                                                           # CDA SOAT-0124 (2) điểm 2: 01 thư mục lỗi không chặn
            with contextlib.ExitStack() as khoa:                       # thư mục khác và các bước khởi động sau
                for h in sorted(ds):
                    khoa.enter_context(_khoa_h16(h))
                so += len(ds) - _go_thumuc(nhom, bonao.ma_cua_project(bn), ds, None, thumuc)
        except Exception:  # noqa: BLE001
            log.exception("gỡ bù thư mục đã xóa lỗi – lần khởi động sau gỡ lại")
    return so


# ---- 0.12.1b T121b-06 (QĐ818, QĐ819; CDA phiếu 24 K7): 03 đường đọc cho ngăn kho – danh sách, tìm, xem bản chữ.
# Không ghi F04 (chỉ đọc), không trả đường tệp; project không phải của người gọi → LoiKho 404 (không lộ có tồn tại).
BAN_CHU_TOIDA = 2_000_000   # = trần bóc (`cat_tran`): bản chữ xem trên màn trả trọn


def _project_cua(nhom_id: str, p: dict, thumuc) -> tuple[str, str]:
    """(mã bộ não, tên project) khi project của người gọi, chưa xóa; không thì LoiKho 404."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        r = cn.execute("SELECT nguoidung_id, bonao, ten FROM nhom_trochuyen WHERE id = ? AND (trangthai IS NULL OR trangthai != 'daxoa')",
                       (nhom_id,)).fetchone() if isinstance(nhom_id, str) else None
    finally:
        cn.close()
    if not r or r[0] != p["nguoidung_id"]:
        raise LoiKho(404, "khong_co")
    return bonao.ma_cua_project(r[1]), r[2] or ""


_DAI = r"\d{1,6}(?:\u2060?[–-]\u2060?\d{1,6})?"
_RE_QUET = re.compile(r": trang (" + _DAI + r"(?:, " + _DAI + r")*) là ảnh quét, chưa đọc được chữ\.")
TRANG_QUET_TRAN = 300   # PDF chỉ đọc ≤ 300 trang đầu (QĐ460) – dải ngoài trần là ghi chú hỏng, bỏ (CDA QĐ824)


def _trang_quet(ghichu: str | None) -> list[int]:
    """ANH-QUET: trang ảnh quét lấy từ ghi chú bóc có sẵn (câu docchu "… trang 3, 5 là ảnh quét …") – 0 cột mới (QĐ817).
    QĐ824: đọc cả dạng dải "1–40, 42" (tệp bóc mới) lẫn danh sách cũ; bung dải khi 1 ≤ a ≤ b ≤ 300, sai thì bỏ phần đó."""
    m = _RE_QUET.findall(ghichu or "")   # câu cuối: tên tệp không giả được
    ra: set[int] = set()
    for phan in (m[-1].split(", ") if m else []):
        so = [int(x) for x in re.split(r"\u2060?[–-]\u2060?", phan)]
        a, b = so[0], so[-1]
        if 1 <= a <= b <= TRANG_QUET_TRAN:
            ra.update(range(a, b + 1))
    return sorted(ra)


_TRANG_NHO: dict = {}      # M19 (CDA; CPO 11/12): số trang K07 nhớ tạm trong bộ nhớ – 0 cột / bảng mới (QĐ817)
TRANG_NHO_TOIDA = 4096


def _so_trang(md: Path, duoi: str, mabam: str | None) -> int | None:
    """K07 không đọc lại trọn bản chữ mỗi lần mở ngăn kho. Khóa = mã băm tệp gốc (B02) + đuôi + cỡ / giờ sửa bản chữ (stat):
    thay bản mới (mã băm khác), khôi phục / bóc lại (bản chữ ghi lại) → khóa đổi → đếm lại. Đo 11/12/2026 (30 PDF × 1.100
    trang, 100 MB bản chữ): 0,37–1,11 giây / lần mở khi đếm mỗi lần; không đếm 0,05 giây."""
    if duoi not in (".pdf", ".xlsx", ".xlsm"):
        return None
    try:
        st = md.stat()
    except OSError:
        return None
    khoa = (mabam or str(md), duoi, st.st_size, st.st_mtime_ns)
    if khoa in _TRANG_NHO:
        return _TRANG_NHO[khoa]
    n = _dem_trang(md, duoi)
    if len(_TRANG_NHO) >= TRANG_NHO_TOIDA:
        _TRANG_NHO.clear()
    _TRANG_NHO[khoa] = n
    return n


def _dem_trang(md: Path, duoi: str) -> int | None:
    """K07: PDF → số tiêu đề `## trang N`; Excel → số trang tính khác nhau (`## trang tính <tên>, hàng a–b`); Word → None."""
    if duoi not in (".pdf", ".xlsx", ".xlsm"):
        return None
    td, co_chu = [], []                                                # ANH-QUET (QA KB6a; CPO 11/12): chỉ đếm trang có chữ –
    try:                                                               # PDF toàn ảnh quét ghi "## trang 1" rỗng → 0 trang
        with open(md, encoding="utf-8", errors="replace") as f:
            for d in f:
                if d.startswith("## "):
                    td.append(d[3:].rstrip("\n")); co_chu.append(False)
                elif co_chu and d.strip():
                    co_chu[-1] = True
    except OSError:
        return None
    if duoi == ".pdf":
        return sum(1 for t, c in zip(td, co_chu) if c and re.fullmatch(r"trang \d+", t))
    return len({t[len("trang tính "):].rsplit(", hàng ", 1)[0] for t in td if t.startswith("trang tính ")})


def _ngay(luc: str | None) -> str | None:
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})", luc or "")
    return f"{m.group(3)}/{m.group(2)}/{m.group(1)}" if m else None


def danh_sach(nhom_id: str, p: dict, thumuc: Path | None = None) -> dict:
    """GET …/kho: {thumuc (tên project), drive {noi, chu (câu khi chưa nối)}, tailieu [{id, ten, duoi, tt, ghichu, ngay,
    so_trang, ban_cu {id, ten} | None}], so_ban_cu}. Chỉ tài liệu chưa gỡ; bản mới đang thay (chờ / đang đọc / lỗi) đứng đầu, còn lại
    theo lúc nạp mới trước. `tt`: cho (đang đẩy Drive – K05) · dang (K06) · xong (K07) · cat (K09) · loi (K08)."""
    ma, ten_pj = _project_cua(nhom_id, p, thumuc)
    cn = ketnoi.mo("Bot", thumuc)
    try:
        hang = cn.execute("SELECT id, mota, boc_trangthai, boc_ghichu, boc_luc, them_luc, thay_cho_id, duongdan, filegoc_id, ghim_luc FROM tailieu_gan"
                          " WHERE nhom_id = ? AND loai = ? AND go_luc IS NULL ORDER BY them_luc DESC, id DESC",
                          (nhom_id, LOAI)).fetchall()
        ten_cu = {}
        cu = [r[6] for r in hang if r[6]]
        if cu:
            dau = ",".join("?" for _ in cu)
            ten_cu = {r[0]: r[1] or "" for r in cn.execute(
                f"SELECT id, mota FROM tailieu_gan WHERE id IN ({dau}) AND go_luc IS NULL", tuple(cu))}
        (so_cu,) = cn.execute(_SQL_BAN_CU.format(cot="COUNT(*)", sau=""), {"n": nhom_id, "l": LOAI}).fetchone()   # M12: dòng "Bản cũ · NN"
    finally:
        cn.close()
    bam = {}                                                           # M19: mã băm tệp gốc (B02 ở Hotho) làm khóa nhớ số trang
    fg = [r[8] for r in hang if r[8]]
    if fg:
        cn = ketnoi.mo("Hotho", thumuc)
        try:
            bam = dict(cn.execute(f"SELECT id, mabam_sha256 FROM filegoc WHERE id IN ({','.join('?' for _ in fg)})", tuple(fg)).fetchall())
        finally:
            cn.close()
    ds = []
    for h16, ten, tt, gc, boc_luc, them_luc, thay, duongdan, fg_id, ghim_luc in hang:
        duoi = Path(ten or "").suffix.lower()
        n = None
        if tt in chimuc.DA_VAO_KHO and duongdan:
            try:
                n = _so_trang(bonao.duong_trong(ma, *str(duongdan).split("/"), thumuc_dl=thumuc), duoi, bam.get(fg_id))
            except (bonao.LoiDuong, ValueError):
                n = None
        quet = _trang_quet(gc) if duoi == ".pdf" and tt in chimuc.DA_VAO_KHO else []
        ds.append({"id": h16, "ten": ten or "", "duoi": duoi.lstrip("."), "tt": tt, "ghichu": gc if tt in ("loi", "cat") else None,
                   "ngay": _ngay(boc_luc or them_luc), "so_trang": n, "trang_quet": quet,
                   "so_trang_tong": n + len(quet) if n is not None and tt == "xong" else None,
                   "ghim": bool(ghim_luc),   # 0.12.4 T124-12 ghim cách C (QĐ841)
                   "ban_cu": {"id": thay, "ten": ten_cu[thay]} if thay in ten_cu else None})
    ds.sort(key=lambda x: 0 if x["ban_cu"] and x["tt"] in ("cho", "dang", "loi") else 1)   # ổn định: giữ thứ tự lúc nạp
    from maychu.hethong.caidat import thongso
    from maychu.ketnoi import drive
    noi = bool(thongso.drive_bat(thumuc) and drive.dang_noi(thumuc))
    return {"thumuc": ten_pj, "drive": {"noi": noi, "chu": None if noi else CHU["can_drive_chu" if p.get("vaitro") == "chu"
                                                                                  else "can_drive_khac"]},
            "tailieu": ds, "so_ban_cu": so_cu}


# M12 Khôi phục (QĐ817 dòng T121b-06; phiếu CDA BAN-CU): bản đã gỡ / đã bị thay từng vào kho – 0 bảng / cột mới
BAN_CU_TOIDA = 200
# CDA KB6-G3 (a) (QA G3): bỏ bản cũ có cùng tệp gốc (B02 01 dòng / mã băm) với 01 dòng chưa gỡ cùng project, mọi trạng thái –
# đã khôi phục / đang khôi phục / bản mới lỗi chưa gỡ; filegoc_id NULL giữ. 01 câu cho cả /kho/cu và so_ban_cu → luôn cùng số.
# CDA M20: NOT IN tập con không tương quan (SQLite dựng tập 01 lần) thay NOT EXISTS (chạy theo bình phương số dòng).
_SQL_BAN_CU = ("SELECT {cot} FROM tailieu_gan WHERE nhom_id = :n AND loai = :l AND go_luc IS NOT NULL AND boc_trangthai IN "
               + chimuc.SQL_DA_VAO_KHO + " AND (filegoc_id IS NULL OR filegoc_id NOT IN (SELECT filegoc_id FROM tailieu_gan"
               " WHERE nhom_id = :n AND loai = :l AND go_luc IS NULL AND filegoc_id IS NOT NULL)){sau}")


def ban_cu(nhom_id: str, p: dict, thumuc: Path | None = None) -> dict:
    """GET …/kho/cu: {thumuc, so_ban_cu, tailieu [{id, ten, duoi, loai: thay | go, ngay, ban_hien {id, ten} | None}]} – go_luc
    mới trước, tối đa BAN_CU_TOIDA dòng. "thay" = có bản khác đã vào kho thay cho nó; `ban_hien` = cuối chuỗi thay như
    `_ban_hien`, tính trong bộ nhớ từ 01 truy vấn (không gọi `_ban_hien` từng dòng). Chỉ đọc, 0 gọi Drive."""
    _, ten_pj = _project_cua(nhom_id, p, thumuc)
    cn = ketnoi.mo("Bot", thumuc)
    try:
        hang = cn.execute(_SQL_BAN_CU.format(cot="id, mota, go_luc", sau=" ORDER BY go_luc DESC, id DESC"), {"n": nhom_id, "l": LOAI}).fetchall()
        tat = cn.execute("SELECT id, mota, go_luc, thay_cho_id FROM tailieu_gan WHERE nhom_id = ? AND loai = ? AND thay_cho_id IS NOT NULL"
                         " AND boc_trangthai IN " + chimuc.SQL_DA_VAO_KHO + " ORDER BY rowid", (nhom_id, LOAI)).fetchall()
    finally:
        cn.close()
    sau = {r[3]: r for r in tat}                                        # như _ban_hien: bản thay mới nhất (rowid lớn nhất) cho mỗi bản
    def hien(h16):
        cur = h16
        for _ in range(1000):
            r = sau.get(cur)
            if not r:
                return None
            if r[2] is None:
                return {"id": r[0], "ten": r[1] or ""}
            cur = r[0]
        return None
    return {"thumuc": ten_pj, "so_ban_cu": len(hang),
            "tailieu": [{"id": h16, "ten": ten or "", "duoi": Path(ten or "").suffix.lower().lstrip("."), "loai": "thay" if h16 in sau else "go",
                         "ngay": _ngay(go), "ban_hien": hien(h16)} for h16, ten, go in hang[:BAN_CU_TOIDA]]}


def tim_kho(nhom_id: str, cau: str, p: dict, thumuc: Path | None = None) -> dict:
    """GET …/kho/tim?q=: {doan [{h16, ten, vitri, noidung}]} – `chimuc.tim` (T121b-01) trong đúng project này."""
    ma, _ = _project_cua(nhom_id, p, thumuc)
    kq = chimuc.tim(ma, str(cau or "")[:500], [nhom_id], thumuc=thumuc)
    ds = [d["h16"] for d in kq["doan"]]
    ten = {}
    if ds:
        cn = ketnoi.mo("Bot", thumuc)
        try:
            dau = ",".join("?" for _ in ds)
            ten = {r[0]: r[1] or "" for r in cn.execute(f"SELECT id, mota FROM tailieu_gan WHERE id IN ({dau})", tuple(ds))}
        finally:
            cn.close()
    return {"doan": [{"h16": d["h16"], "ten": ten.get(d["h16"], ""), "vitri": d["tieude"] or "", "noidung": d["noidung"]}
                     for d in kq["doan"]]}


def ban_chu(nhom_id: str, h16: str, p: dict, thumuc: Path | None = None) -> dict:
    """GET …/kho/{h16}/chu: {id, ten, tt, chu} – bản chữ AI đọc (chưa gỡ, đã vào kho); chưa có bản chữ → 404."""
    t = _doc_h16(nhom_id, h16, p, thumuc)
    if t["go_luc"] or t["tt"] not in chimuc.DA_VAO_KHO:
        raise LoiKho(404, "khong_co")
    phan = _phan_md(t, nhom_id)
    if not phan:
        raise LoiKho(404, "khong_co")
    try:
        with open(bonao.duong_trong(t["bonao"], *phan, thumuc_dl=thumuc), encoding="utf-8", errors="replace") as f:
            chu = f.read(BAN_CHU_TOIDA + 1)
    except (OSError, bonao.LoiDuong):
        raise LoiKho(404, "khong_co") from None
    return {"id": t["id"], "ten": t["ten"], "tt": t["tt"], "chu": chu[:BAN_CHU_TOIDA]}


def _xoa_md_chua_xong(ma_bonao: str, md: Path, thumuc) -> None:
    """`.md` đã ghi mà commit lỗi: bỏ khỏi chỉ mục git và xóa tệp (git không còn tệp lạ)."""
    try:
        goc = bonao.thumuc(ma_bonao, thumuc)
        with bonao.KHOA_GIT:
            if md.exists():
                bonao.chay_git(goc, "rm", "-q", "--cached", "--ignore-unmatch", "--", md.relative_to(goc).as_posix())
                md.unlink(missing_ok=True)
    except Exception:  # noqa: BLE001
        log.exception("xóa .md chưa xong lỗi")


def don_khoi_dong(thumuc: Path | None = None) -> dict:
    """S2: H16 kho `cho` / `dang` → `loi`; tệp tạm kho còn sót → xóa."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        so = cn.execute("UPDATE tailieu_gan SET boc_trangthai = 'loi', boc_ghichu = ?, boc_luc = ?"
                        " WHERE loai = ? AND boc_trangthai IN ('cho', 'dang')", (CHU["may_dung"], muigio.gio_luu(), LOAI)).rowcount
    finally:
        cn.close()
    xoa = 0
    tam = (thumuc or ketnoi.thumuc_dulieu()) / THUMUC_TAM
    if tam.is_dir():
        for p in tam.iterdir():
            if p.is_file() or p.is_symlink():
                p.unlink(missing_ok=True)
                xoa += 1
    return {"h16_loi": so, "tep_tam_xoa": xoa}
