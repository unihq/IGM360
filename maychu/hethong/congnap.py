"""Cổng nạp – phần máy chủ (0.12.8 T128-02; QĐ812, QĐ813, QĐ887, QĐ897).

- Nhận mọi loại tệp, không đọc nội dung để chặn. Cùng lối nhận với kho tài liệu (`kho.TepNhan`: ghi theo khối, băm cùng lúc,
  trần 300 MB, luôn giữ 5 GB trống) và cùng khóa băm (`kho._khoa_bam`) khi ghi B02, đẩy Google Drive.
- Thứ tự: nhận diện loại → B02 `cho_day` → B01 lô `moi` → B02 `lonap_id` → đẩy Drive chạy nền → B02 `da_day`. Chạy lại ở
  bất kỳ chỗ nào cũng không sinh dòng đôi.
- Drive lỗi → B02 `loi`, giữ lô, không giữ tệp trên máy chủ; nạp lại cùng tệp thì đẩy lại và sửa đúng dòng đó.
- Nhóm a / b / c và tên loại suy từ B02 `dinhdang`, không gọi Drive khi liệt kê. Chưa ghi B03, chưa nhận khuôn.
- F04 ghi mã lô, cỡ; không ghi tên tệp, không ghi số liệu.
"""
import logging
import threading
from pathlib import Path

from maychu.dulieu import hoso, ketnoi, kho, maso, muigio
from maychu.hethong import loaitep, nhatky
from maychu.hethong.taikhoan import quyen

log = logging.getLogger(__name__)

LOAI = "congnap"
MAN = "04"
THUMUC_DRIVE = "Congnap"     # thư mục con trong thư mục kho trên Google Drive (CTO đặt)
TRANG = 20                   # QĐ685
HANG_XEM = 20                # số hàng xem trước mỗi trang tính
COT_XEM = 100                # CTO đặt: cột xem trước tối đa (báo `cat_cot`)
CHU_XEM = 300                # CTO đặt: ký tự mỗi ô ở xem trước
XEM_SHEET_TOIDA = 100        # CTO đặt: số trang tính trả về
XEM_KYTU_TOIDA = 400_000     # QĐ460: tổng ký tự trả về của cả tệp
_MA_KHO = {"can_drive": "chua_noi_drive", "o_day": "het_cho"}

_KHOA = threading.Lock()
_DANG_DAY: set[str] = set()      # băm đang đẩy Drive (01 tiến trình)
_LUONG: set[threading.Thread] = set()
_KHOA_XEM = threading.Lock()     # đọc bảng: 01 lượt mỗi lúc để giữ bộ nhớ máy chủ


class LoiNap(Exception):
    """Lỗi trả về giao diện: `http`, `ma` (khóa lỗi – giao diện đổi ra chữ), `them` (dữ liệu kèm theo để màn hiện lại)."""

    def __init__(self, http: int, ma: str, them: dict | None = None):
        super().__init__(ma)
        self.http, self.ma, self.them = http, ma, them or {}


def doi_loi(e: "kho.LoiKho") -> LoiNap:
    return LoiNap(e.ma_http, _MA_KHO.get(e.ma, e.ma))


def kiem_quyen(p: dict, thaotac: str) -> None:
    if not quyen.duoc_phep(p, "man", MAN, thaotac):
        raise LoiNap(403, "khong_quyen")


def kiem_truoc(p: dict, ten: str, thumuc: Path | None = None) -> None:
    """Trước khi đọc thân yêu cầu: Google Drive đã nối, ổ còn chỗ (chung điều kiện với kho), không xét loại tệp (QĐ887)."""
    try:
        kho.kiem_cho_nhan(p, ten, thumuc)
    except kho.LoiKho as e:
        raise doi_loi(e) from None


def tep_nhan(thumuc: Path | None = None) -> "kho.TepNhan":
    return kho.TepNhan("", thumuc)   # tên tạm do máy chủ đặt, không lấy đuôi từ người dùng


def _f04(lenhcon: str, tomtat: str, p: dict | None, ketqua: str = "dat", thumuc=None) -> None:
    try:
        nhatky.ghi(LOAI, lenhcon, tomtat, ketqua=ketqua, nguoi_id=(p or {}).get("nguoidung_id"), thumuc=thumuc)
    except Exception:  # noqa: BLE001 - ghi nhật ký lỗi không chặn nạp
        log.exception("ghi F04 Cổng nạp lỗi")


def _giao_dich(ten: str, thumuc, viec):
    cn = ketnoi.mo(ten, thumuc)
    try:
        cn.execute("BEGIN IMMEDIATE")
        try:
            kq = viec(cn)
            cn.execute("COMMIT")
            return kq
        except Exception:
            cn.execute("ROLLBACK")
            raise
    finally:
        cn.close()


def _lo_theo_bam(cn, bam: str) -> str | None:
    # Lô đã loại bỏ thì thôi: nạp lại đúng tệp đó là 01 lô mới, dùng lại bản gốc trên Drive
    r = cn.execute("SELECT id FROM lonap WHERE khoa_chongtrung = ? AND nguon = 'file' AND trangthai <> 'loaibo' ORDER BY tao_luc LIMIT 1", (bam,)).fetchone()
    return r[0] if r else None


def _b02(bam: str, thumuc) -> dict | None:
    cn = ketnoi.mo("Hotho", thumuc)
    try:
        r = cn.execute("SELECT id, drive_file_id, trangthai_day, dinhdang, ten_file, dungluong_byte, lonap_id FROM filegoc"
                       " WHERE mabam_sha256 = ?", (bam,)).fetchone()
    finally:
        cn.close()
    return dict(zip(("id", "drive_id", "day", "dinhdang", "ten", "co", "lo"), r)) if r else None


def _b02_lo(lo: str, thumuc) -> str | None:
    """Mã B02 của tệp gốc thuộc lô."""
    cn = ketnoi.mo("Hotho", thumuc)
    try:
        r = cn.execute("SELECT id FROM filegoc WHERE lonap_id = ?", (lo,)).fetchone()
    finally:
        cn.close()
    return r[0] if r else None


def _da_day(fg: dict | None) -> bool:
    return bool(fg and fg["drive_id"] and fg["day"] == "da_day")


def _nhan_b02(cn, bam: str, ten: str, co: int, loai: str | None, nguoi: str) -> tuple[str, bool]:
    """(mã B02, có phải đẩy Drive không). Dòng của kho đã đẩy → dùng lại; dòng chưa có bản gốc → đẩy lại, sửa đúng dòng đó."""
    r = cn.execute("SELECT id, drive_file_id, trangthai_day FROM filegoc WHERE mabam_sha256 = ?", (bam,)).fetchone()
    if not r:
        ma = maso.tao()
        cn.execute("INSERT INTO filegoc (id, ten_file, mabam_sha256, dungluong_byte, dinhdang, trangthai_day, nhan_luc, nguoi_gui)"
                   " VALUES (?, ?, ?, ?, ?, 'cho_day', ?, ?)", (ma, ten, bam, co, loai, muigio.gio_luu(), nguoi))
        return ma, True
    if r[1] and r[2] == "da_day":
        cn.execute("UPDATE filegoc SET dinhdang = ? WHERE id = ?", (loai, r[0]))
        return r[0], False
    cn.execute("UPDATE filegoc SET dinhdang = ?, trangthai_day = 'cho_day' WHERE id = ?", (loai, r[0]))
    return r[0], True


def _nhan_b01(cn, bam: str, p: dict, nguoi18: str | None) -> tuple[str, bool]:
    """(mã lô, lô mới). Kiểm trùng trong cùng giao dịch ghi (B01 không có ràng buộc không trùng)."""
    ma = _lo_theo_bam(cn, bam)
    if ma:
        return ma, False
    ma = maso.tao()
    if nguoi18 and not cn.execute("SELECT 1 FROM nguoi WHERE id = ?", (nguoi18,)).fetchone():
        nguoi18 = None
    cn.execute("INSERT INTO lonap (id, nguon, nguoi_nap, nguoi_id, khoa_chongtrung, trangthai, tao_luc) VALUES (?, 'file', ?, ?, ?, 'moi', ?)",
               (ma, "anh" if quyen.la_chu(p) else "nhanvien", nguoi18, bam, muigio.gio_luu()))
    return ma, True


def _trung(bam: str, thumuc) -> tuple[str, bool] | None:
    """(mã lô, đang đẩy) khi cùng tệp đã có lô và đã có, hoặc đang đẩy, bản gốc lên Drive. Dòng B02 chưa nối với lô (máy dừng giữa
    chừng) → không tính trùng, để lượt nạp này nối lại."""
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        lo = _lo_theo_bam(cn, bam)
    finally:
        cn.close()
    if not lo:
        return None
    with _KHOA:
        dang = bam in _DANG_DAY
    fg = _b02(bam, thumuc)
    return (lo, dang) if dang or (_da_day(fg) and fg["lo"] == lo) else None


def bat_dau(p: dict, ten: str, tep: Path, bam: str, co: int, thumuc: Path | None = None) -> dict:
    """Sau khi nhận đủ thân tệp → {lonap_id, trung, trangthai, nhom, trangthai_day[, tao_luc, lo_cu]}. `trung`: cùng tệp đã có lô và đã có (hoặc đang đẩy)
    bản gốc trên Drive. Phần đẩy Drive chạy nền."""
    tep, giu, khoa, co_khoa, hong = Path(tep), False, kho._khoa_bam(bam), False, False
    try:
        loai = loaitep.nhan_dien(tep, ten)
        # Khóa băm giữ suốt lúc đẩy Drive (kho, Cổng nạp): vừa chờ khóa vừa xét trùng để không giữ người dùng chờ; lấy được
        # khóa thì xét trùng thêm 01 lần rồi mới ghi.
        while not (tr := _trung(bam, thumuc)) and not co_khoa:
            co_khoa = khoa.acquire(timeout=0.2)
        if tr:
            lo, moi, can_day, dang = tr[0], False, False, tr[1]
        else:
            fg, can_day = _giao_dich("Hotho", thumuc, lambda c: _nhan_b02(c, bam, ten, co, loai, p["nguoidung_id"]))
            lo, moi = _giao_dich("Dulieu_Chinh", thumuc, lambda c: _nhan_b01(c, bam, p, hoso.ma_a18(p["nguoidung_id"], thumuc)))
            # Lô mới: ghi tên vừa nạp (dòng của kho có thể mang tên khác; kho không đọc cột này)
            _giao_dich("Hotho", thumuc, lambda c: c.execute("UPDATE filegoc SET lonap_id = ?, ten_file = iif(?, ?, ten_file) WHERE id = ?",
                                                            (lo, moi, ten, fg)))
            dang = can_day
            if can_day:
                t = threading.Thread(target=_day, args=(bam, tep, ten, co, lo, p, thumuc), name=f"congnap-{lo}", daemon=True)
                with _KHOA:
                    _DANG_DAY.add(bam)
                    _LUONG.add(t)
                try:
                    giu = True
                    t.start()
                except RuntimeError:                          # máy hết luồng: giữ lô, nạp lại thì đẩy lại
                    log.exception("Cổng nạp chưa mở được luồng đẩy Drive")
                    giu, dang, hong = False, False, True
                    with _KHOA:
                        _DANG_DAY.discard(bam)
                        _LUONG.discard(t)
                    _dat_loi(bam, None, thumuc)
    finally:
        if co_khoa:
            khoa.release()
        if not giu:
            tep.unlink(missing_ok=True)
    _f04("nap", f"lô {lo}: {'nhận' if moi else 'đẩy lại' if can_day else 'trùng lô đã có'} ({co} byte)", p, thumuc=thumuc)
    kq = {"lonap_id": lo, "trung": not moi and not can_day, "trangthai": "moi", "nhom": loaitep.nhom(loai),
          "trangthai_day": "loi" if hong else "cho_day" if dang else "da_day"}
    if kq["trung"] and (cu := _lo_cu(lo, p, thumuc)):
        kq["tao_luc"], kq["lo_cu"] = cu["tao_luc"], cu
    return kq


def _dat_loi(bam: str, drive_id: str | None, thumuc) -> None:
    """B02 → `loi`: nạp lại cùng tệp sẽ đẩy lại. `drive_id`: chỉ khi dòng còn trỏ đúng bản gốc hỏng đó (lượt khác có thể vừa chữa)."""
    _giao_dich("Hotho", thumuc, lambda c: c.execute("UPDATE filegoc SET trangthai_day = 'loi' WHERE mabam_sha256 = ?"
                                                    " AND (? IS NULL OR drive_file_id = ?)", (bam, drive_id, drive_id)))


def _day(bam: str, tep: Path, ten: str, co: int, lo: str, p: dict, thumuc) -> None:
    """Chạy nền: đẩy bản gốc lên Drive trong khóa băm (chung với kho), ghi kết quả vào đúng dòng B02, xóa tệp tạm."""
    try:
        with kho._khoa_bam(bam):
            if _da_day(_b02(bam, thumuc)):                    # kho vừa đẩy xong cùng tệp
                return
            try:
                drive_id = kho._day_drive(tep, ten, THUMUC_DRIVE, thumuc)
                if not drive_id:
                    raise RuntimeError("Drive không trả mã tệp")
            except Exception as e:  # noqa: BLE001
                _dat_loi(bam, None, thumuc)
                _f04("day", f"lô {lo}: chưa đẩy được Drive ({type(e).__name__})", p, ketqua="loi", thumuc=thumuc)
                return
            _giao_dich("Hotho", thumuc, lambda c: kho.ghi_da_day(c, bam, drive_id))
            _f04("day", f"lô {lo}: đã lưu bản gốc ({co} byte)", p, thumuc=thumuc)
    except Exception:  # noqa: BLE001
        log.exception("đẩy tệp Cổng nạp lỗi")
    finally:
        tep.unlink(missing_ok=True)
        with _KHOA:
            _DANG_DAY.discard(bam)
            _LUONG.discard(threading.current_thread())


def cho_nen(giay: float | None = None) -> None:
    """Bài kiểm / tắt máy: chờ các lượt đẩy nền xong."""
    with _KHOA:
        ds = list(_LUONG)
    for t in ds:
        t.join(giay)


def _loc(p: dict, thumuc) -> tuple[str, list]:
    """Chủ xem mọi lô; người khác chỉ xem lô của mình."""
    if quyen.la_chu(p):
        return "l.nguon = 'file'", []
    return "l.nguon = 'file' AND l.nguoi_id = ?", [hoso.ma_a18(p["nguoidung_id"], thumuc) or ""]


_DONG_LO = "SELECT l.id, l.trangthai, l.tao_luc, l.khoa_chongtrung, n.ten FROM lonap l LEFT JOIN nguoi n ON n.id = l.nguoi_id WHERE l.id = ?"


def _dong(r: tuple, thumuc) -> dict:
    """01 dòng lô cho màn Cổng nạp, từ 01 hàng của `_DONG_LO`."""
    ma, tt, luc, bam, nguoi = r
    fg = _b02(bam, thumuc) or {}
    return {"lonap_id": ma, "ten_hienthi": fg.get("ten"), "co_byte": fg.get("co"), "trangthai": tt,
            "nhom": loaitep.nhom(fg.get("dinhdang")), "dinhdang": fg.get("dinhdang"), "loai_byte": loaitep.ten_loai(fg.get("dinhdang")),
            "tao_luc": luc, "nguoi": nguoi, "trangthai_day": fg.get("day") or "loi"}


def _ds_dong(ds: list[tuple], p: dict, thumuc) -> list[dict]:
    """Các dòng lô kèm `doc` = tình trạng đọc số liệu, `cho` = các câu còn chờ của lần đã ghi."""
    from maychu.hethong import doctep
    return [_dong(r, thumuc) | ({"cho": d.pop("cho")} if "cho" in d else {}) | {"doc": d} for r, d in zip(ds, doctep.tom_lo([(r[0], r[1], r[3]) for r in ds], p, thumuc))]


def _lo_cu(lo: str, p: dict, thumuc) -> dict | None:
    """Dòng của lô đã có khi nạp trùng; người không được xem lô → None."""
    dk, ts = _loc(p, thumuc)
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        r = cn.execute(f"{_DONG_LO} AND {dk}", [lo, *ts]).fetchone()
    finally:
        cn.close()
    return _ds_dong([r], p, thumuc)[0] if r else None


def ds_lo(p: dict, trang: int = 1, nhom: str | None = None, thumuc: Path | None = None) -> dict:
    """01 trang lô, mới nhất trước. `dem`: số lô từng nhóm của mọi lô được xem; `tong`: số lô theo bộ lọc `nhom`. Nhóm nằm ở
    Hồ thô (tệp dữ liệu khác) nên ghép theo mã băm ở đây, không nối bảng."""
    dk, ts = _loc(p, thumuc)
    cn = ketnoi.mo("Hotho", thumuc)
    try:
        loai = dict(cn.execute("SELECT mabam_sha256, dinhdang FROM filegoc").fetchall())
    finally:
        cn.close()
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        dem, chon = {"a": 0, "b": 0, "c": 0}, []
        for ma, bam in cn.execute(f"SELECT l.id, l.khoa_chongtrung FROM lonap l WHERE {dk} ORDER BY l.tao_luc DESC, l.rowid DESC", ts):
            nh = loaitep.nhom(loai.get(bam))
            dem[nh] += 1
            if nhom in (None, nh):
                chon.append(ma)
        dau = (max(1, trang) - 1) * TRANG
        ds = [cn.execute(_DONG_LO, (ma,)).fetchone() for ma in chon[dau:dau + TRANG]]
    finally:
        cn.close()
    from maychu.hethong.caidat import thongso
    ra = _ds_dong(ds, p, thumuc)
    from maychu.ketnoi import drive
    # QĐ812: màn chỉ mở chỗ nạp, hỏi AI, tải khi Drive đã nối và công tắc sao lưu đang bật; `drive_lydo` để màn nhắc đúng việc (T129-A3)
    lydo = "chua_noi" if not drive.dang_noi(thumuc) else None if thongso.drive_bat(thumuc) else "tat"
    return {"ds": ra, "tong": len(chon), "dem": dem, "drive": lydo is None, **({"drive_lydo": lydo} if lydo else {})}


def _tep_cua_lo(lo: str, p: dict, thumuc) -> dict:
    dk, ts = _loc(p, thumuc)
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        r = cn.execute(f"SELECT l.khoa_chongtrung FROM lonap l WHERE l.id = ? AND {dk}", [lo, *ts]).fetchone()
    finally:
        cn.close()
    if not r:
        raise LoiNap(404, "khong_co")
    fg = _b02(r[0], thumuc)
    if not _da_day(fg):
        raise LoiNap(409, "chua_co_bangoc")
    return {**fg, "bam": r[0]}


def lay_tep(lo: str, p: dict, thumuc: Path | None = None) -> tuple[Path, str]:
    """Tải bản gốc từ Drive về 01 tệp tạm, đối chiếu băm → (đường tệp tạm, tên). Bên gọi xóa tệp tạm khi dùng xong."""
    return _tai(_tep_cua_lo(lo, p, thumuc), lo, p, thumuc)


def _tai(fg: dict, lo: str, p: dict, thumuc, lai: bool = True) -> tuple[Path, str]:
    """Bản gốc không còn trên Drive, hoặc 02 lần tải đều lệch mã băm → B02 `loi` để nạp lại là chữa được."""
    from maychu.ketnoi import drive
    kiem_truoc(p, fg["ten"] or "", thumuc)
    w = tep_nhan(thumuc)
    try:
        drive.tai_tep(fg["drive_id"], w.ghi, thumuc)
        tep, bam, _ = w.xong()
    except Exception as e:  # noqa: BLE001
        w.huy()
        mat = isinstance(e, FileNotFoundError)
        _f04("lay", f"lô {lo}: {'bản gốc không còn trên Drive' if mat else f'tải Drive lỗi ({type(e).__name__})'}", p, ketqua="loi", thumuc=thumuc)
        if mat:
            _dat_loi(fg["bam"], fg["drive_id"], thumuc)
        raise (LoiNap(409, "mat_tep_drive") if mat else LoiNap(502, "drive_loi")) from None
    if bam != fg["bam"]:
        tep.unlink(missing_ok=True)
        if lai:
            return _tai(fg, lo, p, thumuc, lai=False)
        _dat_loi(fg["bam"], fg["drive_id"], thumuc)
        _f04("lay", f"lô {lo}: bản gốc trên Drive khác mã băm đã nạp", p, ketqua="loi", thumuc=thumuc)
        raise LoiNap(409, "lech_bam")
    return tep, fg["ten"] or ""


def hoi_ai(lo: str, p: dict, thumuc: Path | None = None) -> dict:
    """T128-06 (QĐ888, QĐ891): đưa bản gốc của lô vào chỗ chờ tệp đính kèm của người hỏi → {ma_tep, ten, co}, cùng dạng đường tải
    tệp của Trò chuyện. Không tự gửi câu hỏi, không đổi B01, B02; tệp dọn theo vòng đời tệp đính kèm."""
    from maychu.hethong.mohinh import trochuyen
    fg = _tep_cua_lo(lo, p, thumuc)
    tep, ten = _tai(fg, lo, p, thumuc)
    try:
        kq = trochuyen.dat_tep_cho(trochuyen.thumuc_cho_cua(p["nguoidung_id"], thumuc), tep, fg["bam"], ten, tep.stat().st_size)
    except OSError:
        log.exception("Cổng nạp chưa đặt được tệp vào chỗ chờ của Trò chuyện")
        raise LoiNap(400, "loi_luu") from None
    finally:
        tep.unlink(missing_ok=True)
    _f04("hoi_ai", f"lô {lo}: đưa tệp vào Trò chuyện ({kq['co']} byte)", p, thumuc=thumuc)
    return kq


def thong_tin_nap(ds_bam: list[str], nguoidung_id: str, thumuc: Path | None = None) -> dict[str, dict]:
    """T128-07: {mã băm: {luc, nguoi}} của các tệp từng nạp ở Cổng nạp mà người này được xem. Lỗi đọc sổ → {} (lượt vẫn chạy)."""
    ra = {}
    try:
        cn = ketnoi.mo("Baomat", thumuc)
        try:
            r = cn.execute("SELECT vaitro FROM nguoidung WHERE id = ?", (nguoidung_id,)).fetchone()
        finally:
            cn.close()
        dk, ts = _loc({"nguoidung_id": nguoidung_id, "vaitro": r[0] if r else None}, thumuc)
        cn = ketnoi.mo("Dulieu_Chinh", thumuc)
        try:
            for bam in ds_bam:
                r = cn.execute("SELECT l.tao_luc, n.ten FROM lonap l LEFT JOIN nguoi n ON n.id = l.nguoi_id WHERE l.khoa_chongtrung = ?"
                               f" AND {dk} ORDER BY l.tao_luc LIMIT 1", [bam, *ts]).fetchone()
                if r:
                    ra[bam] = {"luc": muigio.gio_hien(r[0], thumuc).strftime("%H:%M %d/%m/%Y"), "nguoi": r[1]}
        finally:
            cn.close()
    except Exception:  # noqa: BLE001
        log.warning("Chưa đọc được giờ nạp của tệp kèm", exc_info=True)
    return ra


def xem_truoc(lo: str, p: dict, thumuc: Path | None = None) -> dict:
    """(a) 20 hàng đầu mỗi trang tính + danh sách ô lỗi của cả trang; đọc lỗi → `sheet` rỗng + `loi_tep`, không đổi nhóm.
    (b), (c) thông tin tệp; PDF thêm số trang; PDF, Word thêm `chi_hinh`, `co_so` (QĐ971), None = chưa biết."""
    fg = _tep_cua_lo(lo, p, thumuc)
    nhom = loaitep.nhom(fg["dinhdang"])
    if nhom != "a":
        them = _trong_tep(fg, lo, p, thumuc) if fg["dinhdang"] in ("pdf", "docx", "docm") else {}
        return {"nhom": nhom, "loai_byte": loaitep.ten_loai(fg["dinhdang"]), "co_byte": fg["co"], "so_trang": None, **them}
    from maychu.hethong.mohinh import docchu
    tep, ten = _tai(fg, lo, p, thumuc)
    try:
        with _KHOA_XEM:
            kq = docchu.doc_bang(tep, "." + fg["dinhdang"])
            if kq["loi"]:
                return {"nhom": nhom, "sheet": [], "loi_tep": docchu.cau_loi_bang(kq, ten)}
            con = [XEM_KYTU_TOIDA]
            ds = [_xem_trang(t, con) for t in kq["sheet"][:XEM_SHEET_TOIDA]]
            tong = len(kq["sheet"])
            return {"nhom": nhom, "sheet": ds, "tong_sheet": tong, "cat_xem": tong > len(ds) or any(t["cat_xem"] for t in ds)}
    finally:
        tep.unlink(missing_ok=True)


def _xem_trang(t: dict, con: list[int]) -> dict:
    """`con` = [số ký tự còn được trả của cả tệp]; hết thì thôi lấy hàng, `cat_xem` = True. Ô trống tính 01 ký tự."""
    cot = min(t["so_cot"], COT_XEM)
    dau, hang, so_hang = t["hang"][:HANG_XEM], [], []
    for so, o in dau:
        h = [(o[c][0][:CHU_XEM] if c in o else "") for c in range(cot)]
        dai = sum(len(x) or 1 for x in h)
        if dai > con[0]:
            con[0] = 0
            break
        con[0] -= dai
        hang.append(h)
        so_hang.append(so)
    return {"ten": t["ten"][:CHU_XEM], "hang": hang, "so_hang": so_hang, "loi": t["o_loi"], "so_loi": t["so_o_loi"],
            "tong_hang": len(t["hang"]), "so_cot": t["so_cot"], "cat_cot": t["so_cot"] > COT_XEM, "cat": t["cat"], "an": t["an"],
            "loi_trang": t["loi"], "cat_xem": len(hang) < len(dau)}


def _trong_tep(fg: dict, lo: str, p: dict, thumuc) -> dict:
    try:
        tep, _ = _tai(fg, lo, p, thumuc)
    except LoiNap:
        return {"chi_hinh": None, "co_so": None}   # phần phụ: Drive lỗi vẫn xem được thông tin tệp
    from maychu.hethong.mohinh import docchu
    try:
        with _KHOA_XEM:
            return {"so_trang": docchu.pdf_so_trang(tep) if fg["dinhdang"] == "pdf" else None, **docchu.trong_tep_co(tep, fg["dinhdang"])}
    finally:
        tep.unlink(missing_ok=True)


def don_khoi_dong(thumuc: Path | None = None) -> dict:
    """Lô đang đọc dở → `moi`, việc đọc của nó → `hong`; tệp đang đẩy dở → `loi` (tệp tạm đã bị `kho.don_khoi_dong` xóa). Chạy lại
    không đổi gì."""
    from maychu.hethong import doctep
    doctep.don_khoi_dong(thumuc)
    lo = _giao_dich("Dulieu_Chinh", thumuc, lambda c: c.execute("UPDATE lonap SET trangthai = 'moi' WHERE trangthai = 'dangdoc'").rowcount)
    tep = _giao_dich("Hotho", thumuc, lambda c: c.execute("UPDATE filegoc SET trangthai_day = 'loi' WHERE trangthai_day = 'cho_day'").rowcount)
    return {"lo": lo, "tep": tep}
