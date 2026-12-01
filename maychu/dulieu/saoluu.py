"""Sao lưu 07 file dữ liệu (thiết kế cơ sở dữ liệu mục 0.1), ghi kết quả vào N01.

Không bao giờ chép thẳng file đang chạy. Mỗi file 05 bước:
  (1) chụp bằng lệnh sao lưu trực tuyến của SQLite ra file tạm;
  (2) PRAGMA integrity_check trên bản chụp, khác "ok" thì dừng cả lượt;
  (3) đổi tên file tạm thành tên chính thức trong 01 lần;
  (4) mã hóa bản chụp ra tệp `.mahoa` (Fernet), khóa sao lưu suy ra từ khóa chủ (HKDF-SHA256), nên chỉ cần
      01 bản khóa chủ anh đã chép về máy là giải mã được bản trên Drive, kể cả khi mất cả VPS;
  (5) xếp tệp `.mahoa` vào hàng chờ đẩy Drive (M01); việc đẩy chạy theo lịch khi đã kết nối Drive
      (maychu/ketnoi/drive.py), đẩy xong mới xóa tệp `.mahoa` trên máy.
      0.8.3 (QĐ277): công tắc "Sao lưu Google Drive" tắt thì bỏ qua bước (5). QĐ279 (luật C): dòng M01 loại `saoluu` đang
      chờ chỉ tồn tại khi tệp còn trên máy; QĐ283: tắt hoặc bật mà chưa nối Drive thì dọn tệp theo luật 03 ngày / 02 lượt,
      không giữ tệp đang chờ.
Bản chụp chưa mã hóa giữ trên máy 03 ngày để khôi phục nhanh (thư mục quyền 700, tệp quyền 600).

0.11.0 PD72 (QĐ696; CDA DS-SOAT-696 S01–S12, SOAT-PD72-KQ C1–C4): lượt hằng ngày thêm 02 bản nén thư mục `bonao/`, `hoso/`
(`CAC_THUMUC`), chạy SAU 07 tệp, cùng thư mục ngày, cùng mã hóa, cùng hàng chờ Drive, cùng luật dọn 03 ngày. Lượt trước cập
nhật (`truoc_ban`) KHÔNG nén thư mục (S04). Xem `_nen_thumuc`, `khoi_phuc_thumuc`. QĐ741: thêm `chiase_tep/` (03 bản nén).
"""
import hashlib
import io
import json
import os
import shutil
import sqlite3
import tempfile
import time
import zipfile
from datetime import datetime, timedelta
from pathlib import Path

from maychu.dulieu import muigio
from maychu.dulieu import bonao, hoso, ketnoi, maso

DUOI_MAHOA = ".mahoa"

MUIGIO_VN = muigio.MUIGIO_LUU   # tên cũ giữ cho bài kiểm cũ; mã mới dùng `muigio` (QĐ636)
GIU_SO_NGAY = 3  # giữ bản trên máy của 03 ngày gần nhất; bản lâu dài nằm ở Drive

# PD72 S01: 02 thư mục nén mỗi lượt hằng ngày. Chỉ nén đúng cây con `<dữ liệu>/bonao/` và `<dữ liệu>/hoso/`, nên
# `tam_luot/` và `saoluu/` (thư mục ngang hàng) không bao giờ vào bản nén; liên kết mềm bị bỏ qua (C2) nên cũng không
# trỏ được sang 02 thư mục đó.
# QĐ741 (anh "Chọn B" HC-14; CDA phiếu 23 mục 34): thêm `chiase_tep/` (tệp AI tạo giữ cùng link chia sẻ – T6-05). Tên ghi ở lớp
# dữ liệu (N-Q741-3: không nhập `chiase` lớp hệ thống), bằng `chiase.THU_MUC_TEP` – bài `test_qd741_ten_mot_cho` khóa 02 chỗ.
CAC_THUMUC = (bonao.TEN_THUMUC, hoso.TEN_THUMUC, "chiase_tep")
DUOI_NEN = ".zip"            # S12: zipfile thư viện chuẩn, 0 thư viện mới
CHO_KHOA_GIAY = 2.0          # S05: nghỉ giữa 02 lần dò `.git/index.lock`
SO_LAN_THU_KHOA = 15         # S05: tối đa 15 lần (≈ 30 giây) rồi ghi 'loi' – lượt sau (lịch mỗi phút) chạy lại
KHOA_CU_GIAY = 600           # S05: khóa quá 10 phút là khóa sót (git đã dừng, kho không đổi) – nén được, ghi vào bước


def thumuc_saoluu(thumuc: Path | None = None) -> Path:
    return (thumuc or ketnoi.thumuc_dulieu()) / "saoluu"


def _mabam(duong: Path) -> str:
    h = hashlib.sha256()
    with open(duong, "rb") as f:
        for khoi in iter(lambda: f.read(1 << 20), b""):
            h.update(khoi)
    return h.hexdigest()


def da_co_hom_nay(thumuc: Path | None = None, bay_gio: datetime | None = None) -> bool:
    ngay = (bay_gio or muigio.bay()).astimezone(muigio.MUIGIO_LUU).strftime("%Y-%m-%d")   # ① tên tệp theo giờ lưu
    noi = thumuc_saoluu(thumuc) / ngay
    # PD72 S03, C1: xét cả 02 bản nén thư mục – thiếu (thư mục lỗi) thì lượt sau chạy lại
    return _du_07_tep(noi) and all((noi / f"{t}{DUOI_NEN}").exists() for t in CAC_THUMUC)


def _du_07_tep(noi: Path) -> bool:
    return all((noi / f"{t}.sqlite3").exists() for t in ketnoi.CAC_FILE)


def _khoa_saoluu(thumuc: Path | None = None):
    """Khóa sao lưu = HKDF-SHA256 của khóa chủ (không cất riêng, không nằm trong bản sao lưu)."""
    import base64
    from cryptography.fernet import Fernet
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    from maychu.hethong.kekhoa import khoachu
    goc = base64.urlsafe_b64decode(khoachu.lay(thumuc))
    return Fernet(base64.urlsafe_b64encode(HKDF(hashes.SHA256(), 32, None, b"igm360-saoluu-v1").derive(goc)))


def ma_hoa_tep(nguon: Path, thumuc: Path | None = None) -> Path:
    dich = nguon.with_name(nguon.name + DUOI_MAHOA)
    tam = dich.with_name(dich.name + ".tam")
    fd = os.open(tam, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(_khoa_saoluu(thumuc).encrypt(nguon.read_bytes()))
    os.replace(tam, dich)
    return dich


def giai_ma_tep(tep_mahoa: Path, tep_khoachu: Path, dich: Path) -> Path:
    """Khôi phục bản tải từ Drive bằng tệp khóa chủ anh giữ (chạy được ở máy bất kỳ có thư viện cryptography)."""
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        Path(d, ".khoa_chu").write_bytes(Path(tep_khoachu).read_bytes())
        du_lieu = _khoa_saoluu(Path(d)).decrypt(Path(tep_mahoa).read_bytes())
    Path(dich).write_bytes(du_lieu)
    return Path(dich)


def _tep_dang_cho(thumuc: Path) -> set[str]:
    cn = ketnoi.mo("Hotho", thumuc)
    try:
        return {r[0] for r in cn.execute("SELECT duongdan_tam FROM cho_day_drive WHERE trangthai IN ('cho', 'dangday', 'loi')")}
    finally:
        cn.close()


def _giu_tep_cho(thumuc: Path) -> bool:
    """QĐ279, QĐ283: chỉ giữ tệp đang chờ đẩy Drive khi công tắc BẬT và Drive ĐÃ NỐI. Không đọc được thì giữ (an toàn:
    không xóa tệp chưa lên Drive)."""
    from maychu.hethong.caidat import thongso
    from maychu.ketnoi import drive
    try:
        return thongso.drive_bat(thumuc) and drive.dang_noi(thumuc)
    except Exception:  # noqa: BLE001
        return True


CHO_DANG = ("cho", "dangday", "loi")   # PTD-15 6.2 điểm 1: chỉ dòng đang chờ; dòng 'xong' là lịch sử đẩy, giữ


def _don_dong_mat_tep(thumuc: Path) -> int:
    """QĐ279 (luật C): xóa dòng M01 loại `saoluu` đang chờ mà tệp không còn trên máy. Không đụng loại `filegoc`,
    `goi_banghigoc` (QĐ54), không đụng dòng `xong`. Trả số dòng đã xóa."""
    cn = ketnoi.mo("Hotho", thumuc)
    try:
        cn.execute("BEGIN IMMEDIATE")
        mat = [r[0] for r in cn.execute("SELECT id, duongdan_tam FROM cho_day_drive WHERE loai = 'saoluu' AND trangthai IN"
                                        " (?, ?, ?)", CHO_DANG).fetchall() if not (r[1] and Path(r[1]).exists())]
        for i in mat:
            cn.execute("DELETE FROM cho_day_drive WHERE id = ? AND loai = 'saoluu'", (i,))
        cn.execute("COMMIT")
    except Exception:
        cn.execute("ROLLBACK")
        raise
    finally:
        cn.close()
    return len(mat)


def _don_ban_cu(goc: Path, thumuc: Path, giu: bool = True) -> None:
    ngay = sorted(p for p in goc.iterdir() if p.is_dir() and len(p.name) == 10)
    cho = _tep_dang_cho(thumuc) if giu else set()
    for p in ngay[:-GIU_SO_NGAY]:
        con = [x for x in p.iterdir() if str(x) in cho]
        if not con:
            shutil.rmtree(p, ignore_errors=True)
            continue
        for x in p.iterdir():  # còn tệp chưa đẩy Drive: giữ tệp đó, xóa phần còn lại
            if x not in con:
                x.unlink(missing_ok=True)


def ten_truoc_capnhat(luc: datetime, ban: str) -> str:
    """Thư mục bản sao trước cập nhật (0.7.9 lớp 5): tên trên Drive thành `<ngày>_truoc_<bản>_<giờ>_<tệp>.mahoa`.
    Y38c R2: thêm giờ phút giây để mỗi lần bấm cập nhật 01 thư mục riêng (không 02 dòng M01 chung 01 tệp)."""
    return f"{luc.strftime('%Y-%m-%d')}_truoc_{ban}_{luc.strftime('%H%M%S')}"


GIU_TRUOC_CAPNHAT = 2   # giữ bản sao trước cập nhật của 02 lần gần nhất trên máy (bản lâu dài ở Drive)


def _don_truoc_capnhat(goc: Path, thumuc: Path, giu: bool = True) -> None:
    cac = sorted((p for p in goc.iterdir() if p.is_dir() and "_truoc_" in p.name), key=lambda p: p.stat().st_mtime)
    cho = _tep_dang_cho(thumuc) if giu else set()
    for p in cac[:-GIU_TRUOC_CAPNHAT]:
        if not any(str(x) in cho for x in p.iterdir()):
            shutil.rmtree(p, ignore_errors=True)


def chay(thumuc: Path | None = None, bay_gio: datetime | None = None, truoc_ban: str | None = None, bao=None) -> dict:
    """Sao lưu lần lượt 07 file. Trả về {'ketqua': 'xong_tren_may' | 'loi', 'file': [...], 'noi': thư mục}.
    `truoc_ban` (0.7.9 lớp 5, QĐ213): lượt chụp ngay trước khi gửi lệnh cập nhật lên bản đó, vào thư mục riêng
    (không đè bản hằng ngày, không làm `da_co_hom_nay` đúng). `bao(i, n)`: 0.8.1 (QĐ251) báo đã chụp xong tệp i/n.
    0.11.0 PD72: lượt hằng ngày nén thêm `CAC_THUMUC` sau 07 tệp (thêm 02 dòng N01); lượt `truoc_ban` giữ 07 tệp."""
    thumuc = thumuc or ketnoi.thumuc_dulieu()
    luc = (bay_gio or muigio.bay()).astimezone(muigio.MUIGIO_LUU)   # ① tên tệp theo giờ lưu
    goc = thumuc_saoluu(thumuc)
    noi = goc / (ten_truoc_capnhat(luc, truoc_ban) if truoc_ban else luc.strftime("%Y-%m-%d"))
    noi.mkdir(parents=True, exist_ok=True)
    os.chmod(goc, 0o700)
    os.chmod(noi, 0o700)
    dong_n01, ketqua_chung = [], "xong_tren_may"
    loai = _loai_n01(thumuc, truoc_ban)
    from maychu.hethong.caidat import thongso
    drive_bat = thongso.drive_bat(thumuc)
    # PD72 C1: lượt trước hỏng ở bản nén thư mục thì lịch chạy lại; 07 tệp hôm nay đã chụp đủ thì KHÔNG chụp lại (chụp
    # lại sẽ thêm dòng M01 thứ 02 cho cùng 01 tệp `.mahoa` → 01 tệp bị đẩy Drive 02 lần – AGENTS ketnoi), chỉ nén lại
    # thư mục còn thiếu. Trước 0.11.0 đủ 07 tệp nghĩa là `da_co_hom_nay` đúng, lịch không gọi lại – nên 07 tệp không đổi.
    bo_07 = not truoc_ban and _du_07_tep(noi)
    for ten in (() if bo_07 else ketnoi.CAC_FILE):
        # Dịp ghi ở `ketqua_tungbuoc_json` khóa "dip" = "truoc_capnhat" (CDA C1, Y38). Từ lược đồ bản 4 (QĐ227) cột `loai`
        # = 'truoc_capnhat'; Nhatky còn lược đồ 3 (chế độ an toàn sau lần nâng hỏng) thì vẫn 'hangngay' + `dip` (V1b).
        buoc = {"dip": "truoc_capnhat", "ban": truoc_ban} if truoc_ban else {}
        tam = noi / f"{ten}.sqlite3.tam"
        chinh = noi / f"{ten}.sqlite3"
        kiemtra = None
        try:
            nguon = ketnoi.mo(ten, thumuc)
            dich = sqlite3.connect(tam)
            try:
                nguon.backup(dich)
            finally:
                dich.close()
                nguon.close()
            os.chmod(tam, 0o600)
            buoc["1_chup"] = "dat"
            cn = sqlite3.connect(tam)
            try:
                kiemtra = cn.execute("PRAGMA integrity_check").fetchone()[0]
            finally:
                cn.close()
            if kiemtra != "ok":
                buoc["2_kiemtra"] = "loi"
                raise RuntimeError(f"integrity_check: {kiemtra}")
            buoc["2_kiemtra"] = "dat"
            os.replace(tam, chinh)
            buoc["3_doiten"] = "dat"
            ma_hoa_tep(chinh, thumuc)
            buoc["4_mahoa"] = "dat"
            buoc["5_day_drive"] = "cho_day" if drive_bat else "bo_qua_drive_tat"   # QĐ277: tắt thì không xếp hàng chờ
            ketqua = "xong_tren_may"
        except Exception as loi:  # ghi lại rồi dừng cả lượt
            tam.unlink(missing_ok=True)
            buoc["loi"] = str(loi)[:300]
            ketqua = ketqua_chung = "loi"
        dong_n01.append({
            "id": maso.tao(), "loai": loai, "file_dulieu": ten,
            "chup_luc": luc.isoformat(timespec="seconds"), "cach_chup": "backup_api",
            "kiemtra": kiemtra, "mabam": _mabam(chinh) if ketqua != "loi" else None,
            "dungluong_byte": chinh.stat().st_size if ketqua != "loi" else None,
            "noi_luu": str(chinh) if ketqua != "loi" else None,
            "ketqua_tungbuoc_json": json.dumps(buoc, ensure_ascii=False), "ketqua": ketqua,
        })
        if bao and ketqua != "loi":
            try:
                bao(len(dong_n01), len(ketnoi.CAC_FILE))
            except Exception:  # noqa: BLE001 - báo tiến độ lỗi không chặn sao lưu
                pass
        if ketqua == "loi":
            break
    if not truoc_ban and ketqua_chung != "loi":   # PD72 S04: lượt trước cập nhật không nén thư mục, `bao(i, n)` giữ n = 07
        for ten in CAC_THUMUC:   # S09: SAU 07 tệp; 07 tệp lỗi thì cả lượt đã dừng (như cũ), không nén thư mục
            if (noi / f"{ten}{DUOI_NEN}").exists():
                continue   # C1: lượt chạy lại chỉ nén thư mục còn thiếu
            d = _nen_thumuc(thumuc, ten, noi, loai, luc, drive_bat)
            dong_n01.append(d)
            if d["ketqua"] == "loi":
                ketqua_chung = "loi"   # C1: thư mục lỗi → CẢ LƯỢT 'loi': giữ bản cũ, không dọn; thư mục kia vẫn nén
    _ghi_n01(thumuc, dong_n01)
    if drive_bat:   # QĐ283: bật mà chưa nối vẫn xếp hàng chờ (nối Drive trong 03 ngày thì bản còn trên máy vẫn lên)
        _xep_cho_drive(thumuc, dong_n01, noi, luc)
    if ketqua_chung != "loi":
        giu = _giu_tep_cho(thumuc)
        _don_ban_cu(goc, thumuc, giu)
        _don_truoc_capnhat(goc, thumuc, giu)
        _don_dong_mat_tep(thumuc)   # QĐ279: xóa tệp nào thì xóa dòng chờ trỏ tệp đó trong cùng lượt
    return {"ketqua": ketqua_chung, "file": dong_n01, "noi": noi}


def _loai_n01(thumuc: Path, truoc_ban: str | None) -> str:
    """QĐ227, V1b: 'truoc_capnhat' chỉ khi tệp Nhatky đã ở lược đồ ≥ 4 (CHECK bản 3 không nhận giá trị này)."""
    if not truoc_ban:
        return "hangngay"
    try:
        cn = ketnoi.mo("Nhatky", thumuc)
        try:
            ban = cn.execute("PRAGMA user_version").fetchone()[0]
        finally:
            cn.close()
    except sqlite3.Error:
        ban = 0
    return "truoc_capnhat" if ban >= 4 else "hangngay"


def _ghi_n01(thumuc: Path, dong: list) -> None:
    cn = ketnoi.mo("Nhatky", thumuc)
    try:
        cn.execute("BEGIN IMMEDIATE")
        cot = list(dong[0].keys()) if dong else []
        for d in dong:
            cn.execute(f"INSERT INTO saoluu ({', '.join(cot)}) VALUES ({', '.join('?' * len(cot))})",
                       [d[c] for c in cot])
        cn.execute("COMMIT")
    finally:
        cn.close()


def _xep_cho_drive(thumuc: Path, dong_n01: list, noi: Path, luc: datetime) -> None:
    """Bước 5: mỗi tệp đã mã hóa 01 dòng M01 trạng thái 'cho'."""
    cn = ketnoi.mo("Hotho", thumuc)
    try:
        cn.execute("BEGIN IMMEDIATE")
        for d in dong_n01:
            # PD72 S03: đường tệp mã hóa lấy từ `noi_luu` (07 tệp `.sqlite3` và 02 bản nén `.zip`), không dựng đuôi cứng
            tep = Path(d["noi_luu"] + DUOI_MAHOA) if d.get("noi_luu") else None
            if d["ketqua"] == "loi" or tep is None or not tep.exists():
                continue
            cn.execute("INSERT INTO cho_day_drive (id, loai, saoluu_id, duongdan_tam, dungluong_byte, trangthai, so_lan_thu, tao_luc)"
                       " VALUES (?, 'saoluu', ?, ?, ?, 'cho', 0, ?)",
                       (maso.tao(), d["id"], str(tep), tep.stat().st_size, luc.isoformat(timespec="seconds")))
        cn.execute("COMMIT")
    finally:
        cn.close()


# ---------------- 0.11.0 PD72 (QĐ696): bản nén thư mục `bonao/`, `hoso/` ----------------
def _la_lienket(p: Path) -> bool:
    """C2: liên kết mềm (và điểm nối thư mục Windows) – bỏ qua MỌI liên kết, trỏ trong hay ngoài thư mục đều vậy."""
    try:
        return p.is_symlink() or bool(getattr(p, "is_junction", lambda: False)())
    except OSError:
        return True


def _ds_muc(goc: Path) -> tuple[list[Path], list[Path], int, int]:
    """Duyệt cây `goc` không theo liên kết (S06, C2). Trả (thư mục, tệp, số liên kết bỏ qua, số mục khác bỏ qua).
    Bỏ thêm tệp ghi dở của hồ sơ (`.<tên>.<pid>.tam` – `hoso._ghi_nguyen_tu`) và mục không phải tệp thường."""
    ds_thumuc, ds_tep, bo_lk, bo_khac = [], [], 0, 0
    for duong, con, tep in os.walk(goc, followlinks=False):
        d = Path(duong)
        giu = []
        for c in sorted(con):
            if _la_lienket(d / c):
                bo_lk += 1
                continue
            giu.append(c)
            ds_thumuc.append(d / c)
        con[:] = giu
        for t in sorted(tep):
            p = d / t
            if _la_lienket(p):
                bo_lk += 1
            elif (t.startswith(".") and t.endswith(".tam")) or not p.is_file():
                bo_khac += 1
            else:
                ds_tep.append(p)
    return ds_thumuc, ds_tep, bo_lk, bo_khac


def _dau_git(goc: Path) -> tuple:
    """S05: dấu trạng thái mọi kho git trong cây (kho cha `bonao/.git` + từng bộ não con) – (đường, giờ sửa, cỡ) của MỌI
    tệp dưới `.git/` trừ `objects/` (PD28 C5 (b), CDA SOAT-PD72-MA-KQ): `index`, `HEAD`, `packed-refs`, `refs/**`,
    `logs/**`, mọi `*.lock`. Commit đổi `refs/heads/<nhánh>` qua `<ref>.lock` mà KHÔNG đổi `HEAD` – nay vẫn nhận ra.
    Trước và sau khi nén phải như nhau – khác là git vừa ghi."""
    dau = []
    for duong, con, _t in os.walk(goc, followlinks=False):
        con[:] = [c for c in con if not _la_lienket(Path(duong) / c)]
        if Path(duong).name != ".git":
            continue
        con[:] = []   # kho con không nằm trong `.git`; phần trong `.git` duyệt riêng dưới đây
        for d2, con2, tep2 in os.walk(duong, followlinks=False):
            if Path(d2) == Path(duong):
                con2[:] = [c for c in con2 if c != "objects"]   # đối tượng chỉ thêm, ref trỏ tới mới là trạng thái
            con2[:] = [c for c in con2 if not _la_lienket(Path(d2) / c)]
            for ten in tep2:
                p = Path(d2) / ten
                try:
                    st = p.lstat()
                except OSError:
                    continue
                dau.append((p.relative_to(goc).as_posix(), st.st_mtime_ns, st.st_size))
    return tuple(sorted(dau))


def _khoa_moi(dau: tuple) -> list[str]:
    """Các tệp khóa `*.lock` trong `.git/` còn mới (git đang ghi – `index.lock`, `<ref>.lock`, `packed-refs.lock`…).
    Khóa quá `KHOA_CU_GIAY` là khóa sót – không chờ."""
    bay = time.time_ns()
    return [d[0] for d in dau if d[0].endswith(".lock") and bay - d[1] < KHOA_CU_GIAY * 1_000_000_000]


def _ghi_nen(goc: Path, tam: Path) -> dict:
    """Nén cây `goc` vào `tam` (quyền 600). Tên mục là đường tương đối kiểu `/`, không có đường tuyệt đối (S06)."""
    ds_thumuc, ds_tep, bo_lk, bo_khac = _ds_muc(goc) if goc.is_dir() else ([], [], 0, 0)
    so_tep = 0
    fd = os.open(tam, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as f, zipfile.ZipFile(f, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as z:
        for p in ds_thumuc:   # giữ thư mục rỗng (git cần `refs/`, `objects/` dù rỗng)
            z.writestr(zipfile.ZipInfo(p.relative_to(goc).as_posix() + "/"), b"")
        for p in ds_tep:
            try:
                z.write(p, p.relative_to(goc).as_posix())
            except FileNotFoundError:   # tệp vừa bị xóa giữa lúc duyệt và lúc đọc: không đưa vào, không đếm
                bo_khac += 1
                continue
            so_tep += 1
    os.chmod(tam, 0o600)
    return {"so_tep": so_tep, "so_thumuc": len(ds_thumuc), "bo_lienket": bo_lk, "bo_khac": bo_khac,
            "khong_co_thumuc": not goc.is_dir()}


def _kiem_nen(tam: Path, so_tep: int, so_thumuc: int) -> str:
    """S02: mở lại bản nén, kiểm CRC từng tệp, đếm đúng số tệp / thư mục đã đưa vào và đường từng mục. 'ok' hoặc lý do."""
    with zipfile.ZipFile(tam) as z:
        ds = z.infolist()
        hong = z.testzip()
    if hong:
        return f"hỏng tệp {hong}"[:200]
    sai = next((m.filename for m in ds if _duong_sai(m)), None)
    if sai:
        return f"đường không hợp lệ {sai}"[:200]
    tep = sum(1 for m in ds if not m.is_dir())
    thumuc = sum(1 for m in ds if m.is_dir())
    if (tep, thumuc) != (so_tep, so_thumuc):
        return f"lệch số mục: tệp {tep}/{so_tep}, thư mục {thumuc}/{so_thumuc}"
    return "ok"


def _nen_thumuc(thumuc: Path, ten: str, noi: Path, loai: str, luc: datetime, drive_bat: bool) -> dict:
    """PD72: 01 thư mục → `<ngày>/<ten>.zip` (600) → `.zip.mahoa` (`ma_hoa_tep`, 0 khóa mới). Trả 01 dòng N01 (S02):
    `cach_chup` NULL, `file_dulieu` = tên thư mục, `kiemtra` = kết quả đọc lại bản nén."""
    goc = thumuc / ten
    tam = noi / f"{ten}{DUOI_NEN}.tam"
    chinh = noi / f"{ten}{DUOI_NEN}"
    buoc, kiemtra, ketqua = {}, None, "xong_tren_may"
    try:
        if ten != bonao.TEN_THUMUC:   # N-Q741-2: chỉ `bonao/` có kho git – thư mục khác nén thẳng 01 lần, KHÔNG giữ KHOA_GIT
            dau, dem = (), _ghi_nen(goc, tam)
        for lan in range(1, SO_LAN_THU_KHOA + 1) if ten == bonao.TEN_THUMUC else ():   # S05: chụp nhất quán
            # PD28 C5 (a): giữ khóa chung với mọi lần ghi git của máy chủ ở `bonao/` suốt lúc dò dấu + nén + dò lại;
            # nghỉ chờ khóa git (`time.sleep`) ở NGOÀI khóa để việc tải quy tắc không phải chờ cả lượt thử
            with bonao.KHOA_GIT:
                dau = _dau_git(goc)
                dang_ghi = bool(_khoa_moi(dau))
                if not dang_ghi:
                    dem = _ghi_nen(goc, tam)
                    if _dau_git(goc) == dau:
                        break
            buoc["cho_khoa"] = lan   # git đang ghi, hoặc git ghi trong lúc nén: nén lại
            if lan == SO_LAN_THU_KHOA:
                raise RuntimeError("kho git đang ghi (index.lock), lượt sau thử lại" if dang_ghi
                                   else "kho git đổi trong lúc nén, lượt sau thử lại")
            time.sleep(CHO_KHOA_GIAY)
        if any(d[0].endswith(".lock") for d in dau):
            buoc["khoa_cu"] = sum(1 for d in dau if d[0].endswith(".lock"))
        buoc.update(dem)   # C2: số liên kết mềm đã bỏ qua ở `bo_lienket`
        buoc["1_nen"] = "dat"
        kiemtra = _kiem_nen(tam, dem["so_tep"], dem["so_thumuc"])
        if kiemtra != "ok":
            buoc["2_kiemtra"] = "loi"
            raise RuntimeError(f"kiểm bản nén: {kiemtra}")
        buoc["2_kiemtra"] = "dat"
        os.replace(tam, chinh)
        buoc["3_doiten"] = "dat"
        ma_hoa_tep(chinh, thumuc)
        buoc["4_mahoa"] = "dat"
        buoc["5_day_drive"] = "cho_day" if drive_bat else "bo_qua_drive_tat"
    except Exception as loi:  # noqa: BLE001 - ghi 'loi' cho thư mục này; lượt thành 'loi' ở `chay` (C1)
        tam.unlink(missing_ok=True)
        buoc["loi"] = str(loi)[:300]
        ketqua = "loi"
    return {
        "id": maso.tao(), "loai": loai, "file_dulieu": ten,
        "chup_luc": luc.isoformat(timespec="seconds"), "cach_chup": None,
        "kiemtra": kiemtra, "mabam": _mabam(chinh) if ketqua != "loi" else None,
        "dungluong_byte": chinh.stat().st_size if ketqua != "loi" else None,
        "noi_luu": str(chinh) if ketqua != "loi" else None,
        "ketqua_tungbuoc_json": json.dumps(buoc, ensure_ascii=False), "ketqua": ketqua,
    }


def _duong_sai(m: zipfile.ZipInfo) -> bool:
    """S08: chặn đường tuyệt đối, ổ đĩa, `\\`, `..`, mục rỗng và liên kết mềm (bit kiểu tệp Unix 0o120000)."""
    ten = m.filename
    if not ten or ten.startswith("/") or "\\" in ten or ":" in ten:
        return True
    phan = ten.rstrip("/").split("/")
    if any(x in ("..", ".", "") for x in phan):
        return True
    return (m.external_attr >> 16) & 0o170000 == 0o120000


def khoi_phuc_thumuc(tep: Path, ten: str, nguoi: dict, thumuc: Path | None = None) -> dict:
    """PD72 S08: khôi phục 01 thư mục (`bonao` / `hoso`) từ bản `.zip.mahoa` (hoặc `.zip` trên máy).
    Giải mã → giải nén vào thư mục tạm CÙNG ổ (cạnh thư mục đích) → kiểm đường từng mục (chặn `..`, đường tuyệt đối,
    liên kết mềm) → đổi tên 01 lần; thư mục 700, tệp 600. Hồ sơ là dữ liệu cá nhân (QĐ598): chỉ Chủ (`nguoi` là phiên
    có `vaitro` = 'chu'), mỗi lần ghi 01 dòng F04. C3: chỉ hàm máy chủ – chưa có đường API, chưa có nút.
    C4: khôi phục `bonao/` xong thì đánh dấu chỉ mục bộ não là cũ (`bonao.danh_dau_chimuc_cu`).
    QĐ741 (CDA phiếu 23 mục 34): khôi phục `chiase_tep/` SAU khi đã khôi phục tệp CSDL Bot (H18) – vòng mỗi giờ `dong_bo_tep` xóa
    thư mục của link không còn sống trong H18 hiện tại; lệch phiên bản tự cân bằng qua `dong_bo_tep` / `chep_tep`."""
    from maychu.hethong import nhatky
    thumuc = thumuc or ketnoi.thumuc_dulieu()
    if ten not in CAC_THUMUC:
        raise ValueError(f"không có thư mục sao lưu tên {ten}")
    nguoi = nguoi or {}
    if nguoi.get("vaitro") != "chu":
        raise PermissionError("chỉ Chủ được khôi phục thư mục")
    nguoi_id = nguoi.get("nguoidung_id")
    tep = Path(tep)
    dich = thumuc / ten
    tam = Path(tempfile.mkdtemp(prefix=f".{ten}_khoiphuc_", dir=thumuc))
    try:
        du_lieu = tep.read_bytes()
        if tep.name.endswith(DUOI_MAHOA):
            du_lieu = _khoa_saoluu(thumuc).decrypt(du_lieu)
        so_tep = 0
        with zipfile.ZipFile(io.BytesIO(du_lieu)) as z:
            ds = z.infolist()
            sai = next((m.filename for m in ds if _duong_sai(m)), None)
            if sai is not None:   # kiểm HẾT trước khi ghi tệp nào
                raise ValueError(f"bản nén có đường không hợp lệ: {sai[:120]}")
            goc_tam = tam.resolve()
            for m in ds:
                ra = (tam / m.filename.rstrip("/")).resolve()
                if goc_tam not in ra.parents:
                    raise ValueError(f"bản nén có đường không hợp lệ: {m.filename[:120]}")
                if m.is_dir():
                    ra.mkdir(parents=True, exist_ok=True)
                    os.chmod(ra, 0o700)
                    continue
                ra.parent.mkdir(parents=True, exist_ok=True)
                fd = os.open(ra, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                with os.fdopen(fd, "wb") as f, z.open(m) as nguon:
                    shutil.copyfileobj(nguon, f)
                os.chmod(ra, 0o600)
                so_tep += 1
        for duong, con, _t in os.walk(tam):   # thư mục cha tạo ngầm cũng 700
            for c in con:
                os.chmod(Path(duong) / c, 0o700)
        os.chmod(tam, 0o700)
        cu = None
        if dich.exists():   # thư mục cũ đổi tên ra chỗ khác trước (đổi tên lên thư mục không rỗng không được)
            cu = thumuc / f".{ten}_truockhoiphuc{DUOI_DANG_XOA}"
            shutil.rmtree(cu, ignore_errors=True)
            os.replace(dich, cu)
        try:
            os.replace(tam, dich)   # đổi tên 01 lần
        except OSError:
            if cu is not None:
                os.replace(cu, dich)   # trả thư mục cũ về nguyên chỗ
            raise
        if cu is not None:
            shutil.rmtree(cu, ignore_errors=True)
    except Exception as loi:
        shutil.rmtree(tam, ignore_errors=True)
        nhatky.ghi("saoluu", "khoi_phuc_thumuc", f"{ten} · từ {tep.name}", "loi", nguoi_id=nguoi_id,
                   lydo=str(loi)[:200], thumuc=thumuc)
        raise
    if ten == bonao.TEN_THUMUC:
        bonao.danh_dau_chimuc_cu(thumuc)   # C4
    nhatky.ghi("saoluu", "khoi_phuc_thumuc", f"{ten} · {so_tep:02d} tệp · từ {tep.name}", nguoi_id=nguoi_id, thumuc=thumuc)
    return {"thumuc": str(dich), "so_tep": so_tep}


def _dem_tep(goc: Path) -> tuple[int, int]:
    so = byte = 0
    if goc.is_dir():
        for duong, _t, ds in os.walk(goc):
            for ten in ds:
                try:
                    byte += (Path(duong) / ten).stat().st_size
                    so += 1
                except OSError:
                    pass
    return so, byte


def don_khi_khoidong(thumuc: Path | None = None) -> dict:
    """QĐ279 lượt dọn 01 lần khi bản mới chạy (PTD-15 6.2 điểm 3): dọn tệp đã dồn theo luật 03 ngày / 02 lượt (QĐ283) và
    các dòng chờ mất tệp. Chạy lại không đổi gì; chỉ ghi 01 dòng F04 khi có dọn. Không gọi ở chế độ an toàn (khoidong)."""
    thumuc = thumuc or ketnoi.thumuc_dulieu()
    goc = thumuc_saoluu(thumuc)
    truoc = _dem_tep(goc)
    if goc.is_dir():
        giu = _giu_tep_cho(thumuc)
        _don_ban_cu(goc, thumuc, giu)
        _don_truoc_capnhat(goc, thumuc, giu)
    dong = _don_dong_mat_tep(thumuc)
    sau = _dem_tep(goc)
    kq = {"dong": dong, "tep": truoc[0] - sau[0], "byte": truoc[1] - sau[1]}
    if dong or kq["tep"]:
        from maychu.hethong import nhatky
        nhatky.ghi("saoluu", "don_tep_don", f"xóa {kq['dong']:02d} dòng chờ mất tệp · {kq['tep']:02d} tệp"
                   f" · giải phóng {kq['byte']} byte", thumuc=thumuc)
    return kq


# ---------------- 0.8.3 D1 (QĐ281, QĐ284; PTD-15 mục 6.3): bản sao trước khi nâng `truoc_nangcap_vNN` ----------------
GIU_TRUOC_NANG_NGAY = 30   # QĐ281: giữ bản của lần nâng gần nhất 30 ngày
DAU_TRUOC_NANG = "truoc_nangcap_v"
DUOI_DANG_XOA = ".dang_xoa"   # CDA Y49b N2: đổi tên trước rồi mới xóa; còn sót thì lượt sau xóa tiếp


def _thumuc_truoc_nang(goc: Path) -> list[tuple[int, Path]]:
    ra = []
    for p in (goc.iterdir() if goc.is_dir() else []):
        so = p.name[len(DAU_TRUOC_NANG):] if p.name.startswith(DAU_TRUOC_NANG) else ""
        if p.is_dir() and so.isdigit():
            ra.append((int(so), p))
    return sorted(ra)


def _kiem_dat(ban: str | None, thumuc: Path) -> bool:
    """D1-2: lượt "Kiểm sau cập nhật" GẦN NHẤT của bản `ban` đã đạt (F04 capnhat / kiem_saunang, như capnhat.lich_su)."""
    if not ban:
        return False
    cn = ketnoi.mo("Nhatky", thumuc)
    try:
        d = cn.execute("SELECT ketqua FROM nhatky_thaotac WHERE congcu = 'capnhat' AND lenhcon = 'kiem_saunang'"
                       " AND thamso_tomtat LIKE ? ORDER BY luc DESC LIMIT 1", (ban + " · %",)).fetchone()
    finally:
        cn.close()
    return bool(d and d[0] == "dat")


def don_truoc_nangcap(thumuc: Path | None = None, bay_gio: datetime | None = None) -> list[dict]:
    """D1 (QĐ281): giữ bản sao trước khi nâng của lần nâng gần nhất 30 ngày, tính từ `nang_luocdo.luc` (D1-1); bản cũ hơn
    chỉ xóa khi lần nâng gần nhất đã "Kiểm sau cập nhật" đạt (D1-2); không chạy ở chế độ an toàn, không chạy khi còn cờ
    quay về hay đang nâng (D1-4); mỗi thư mục xóa ghi 01 dòng F04 (D1-5). Không đọc được giờ nâng thì không xóa bản mới
    nhất."""
    from maychu.hethong import antoan, nhatky
    thumuc = thumuc or ketnoi.thumuc_dulieu()
    tt = antoan.doc(thumuc)
    if antoan.CHE_DO["an_toan"] or tt.get("chay_ban_truoc") or tt.get("dang_nang"):
        return []
    goc = thumuc_saoluu(thumuc)
    for p in (goc.glob(DAU_TRUOC_NANG + "*" + DUOI_DANG_XOA) if goc.is_dir() else []):   # lượt trước xóa dở
        shutil.rmtree(p, ignore_errors=True)
    cac = _thumuc_truoc_nang(goc)
    if not cac:
        return []
    n = tt.get("nang_luocdo") or {}
    moi_nhat = cac[-1][0]
    xoa = []
    if n.get("den") == moi_nhat and _kiem_dat(n.get("ban"), thumuc):
        xoa += [(p, "cũ hơn bản v%02d" % moi_nhat) for _so, p in cac[:-1]]
    try:
        luc = datetime.fromisoformat(n["luc"]) if n.get("den") == moi_nhat and n.get("luc") else None
    except (TypeError, ValueError):
        luc = None
    if luc is not None:
        if luc.tzinfo is None:
            luc = luc.replace(tzinfo=muigio.MUIGIO_LUU)
        if (bay_gio or muigio.bay()) - luc > timedelta(days=GIU_TRUOC_NANG_NGAY):
            xoa.append((cac[-1][1], f"quá {GIU_TRUOC_NANG_NGAY} ngày sau lần nâng"))
    ra = []
    for p, lydo in xoa:
        so, byte = _dem_tep(p)
        bo = p.with_name(p.name + DUOI_DANG_XOA)
        try:   # CDA Y49b N2: đổi tên 01 lần (nguyên tử) → tên cũ mất hẳn thì Quay về khóa, không bao giờ trả 01 phần tệp
            os.replace(p, bo)
        except OSError:
            continue   # đổi tên không được: thư mục còn nguyên, không ghi F04, lượt sau thử lại
        nhatky.ghi("saoluu", "xoa_truoc_nangcap", f"{p.name} · {lydo} · {so:02d} tệp · {byte} byte", thumuc=thumuc)
        ra.append({"thumuc": p.name, "lydo": lydo, "byte": byte})
        shutil.rmtree(bo, ignore_errors=True)   # xóa dở thì lượt sau xóa tiếp (đầu hàm)
    return ra


def ngay_xoa_truoc_nangcap(ten: str, thumuc: Path | None = None) -> str | None:
    """QĐ287: giờ thật lúc xóa thư mục `ten` (dòng F04 do `don_truoc_nangcap` ghi), cho dòng báo `qv_het_han`."""
    cn = ketnoi.mo("Nhatky", thumuc)
    try:
        d = cn.execute("SELECT luc FROM nhatky_thaotac WHERE congcu = 'saoluu' AND lenhcon = 'xoa_truoc_nangcap'"
                       " AND thamso_tomtat LIKE ? ORDER BY luc DESC LIMIT 1", (ten + " · %",)).fetchone()
    finally:
        cn.close()
    return d[0] if d else None
