"""Giải nén tệp kèm để AI đọc (0.12.8 T128-09; QĐ888, QĐ889, QĐ813) – chỉ chạy khi người dùng hỏi về tệp, không chạy lúc nạp.

- Chỉ thư viện chuẩn: .zip, .tar, .gz, .bz2, .xz (cả tar nén). Giải 01 tầng; mục bên trong là tệp nén thì chỉ liệt kê.
- Kiểm HẾT danh sách mục trước khi ghi: 01 mục có đường ra ngoài, liên kết, tệp thiết bị → không ghi mục nào.
- Tên lưu do máy chủ đặt (`<đầu>.n0001.xlsx`), không dùng tên trong tệp nén để dựng đường.
- Trần: 1.000 mục, 300 MB đếm theo byte thật lúc giải, ổ luôn còn ≥ 5 GB; vượt → dừng, xóa phần đã giải.
- Mật khẩu (kiểu cũ ZipCrypto) chỉ nằm trong bộ nhớ của lượt: không ghi tệp, không vào nhật ký, không vào kết quả trả về. Kiểu AES
  chưa mở được ở đây, chỉ liệt kê.
- Không chạy tệp nào, không ghi B02, không đẩy Drive.
"""
import bz2
import errno
import gzip
import logging
import lzma
import os
import re
import shutil
import tarfile
import time
import zipfile
import zlib
from pathlib import Path
from types import SimpleNamespace

from maychu.dulieu import kho, saoluu
from maychu.hethong import loaitep

log = logging.getLogger("igm360.giainen")
LOAI = frozenset(("zip", "tar", "gz", "bz2", "xz"))
LA_NEN = LOAI | {"rar", "7z", "zst"}   # mục bên trong thuộc loại này: chỉ liệt kê
TONG_TOIDA = kho.TRAN_TEP              # QĐ813
O_TRONG = kho.O_TRONG_TOITHIEU         # QĐ813
MUC_TOIDA = 1_000                      # CTO đặt (QĐ723)
GIAY_TOIDA = 120                       # CTO đặt: quá giờ thì giữ mục đã giải, mục còn lại chỉ liệt kê
XZ_BONHO = 128 * 1024 * 1024           # từ điển .xz khai lớn hơn → không mở
DAU_TAR_TOIDA = 4 * 1024 * 1024        # 01 lần đọc phần đầu mục .tar
KHOI = 256 * 1024
KIEM_O = 16 * 1024 * 1024
_KIEU_ZIP = (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED, zipfile.ZIP_BZIP2)
_AES = 99
_DUOI = re.compile(r"\.[0-9a-z]{1,10}")
_HONG = (zipfile.BadZipFile, tarfile.TarError, zlib.error, lzma.LZMAError, EOFError, NotImplementedError, ValueError, OSError, RuntimeError)


class _Loi(Exception):
    """Cả tệp nén không giải được; `ma`: nhieu_muc | qua_lon | het_cho | duong_sai | hong."""

    def __init__(self, ma: str):
        super().__init__(ma)
        self.ma = ma


class _HetGio(Exception):
    pass


class _Dem:
    """Đếm byte thật, giờ chạy, chỗ trống của 01 lần giải."""

    def __init__(self, thumuc: Path):
        self.thumuc, self.han, self.tong, self._kiem = thumuc, time.monotonic() + GIAY_TOIDA, 0, 0

    def kiem_o(self, them: int = 0) -> None:
        if shutil.disk_usage(self.thumuc).free - them < O_TRONG:
            raise _Loi("het_cho")

    def cong(self, n: int) -> None:
        self.tong += n
        if self.tong > TONG_TOIDA:
            raise _Loi("qua_lon")
        if self.tong - self._kiem >= KIEM_O:
            self._kiem = self.tong
            self.kiem_o()
        if time.monotonic() > self.han:
            raise _HetGio()

    def chep(self, doc, dich: Path) -> int:
        """Chép dần từ `doc(n)` ra tệp mới `dich` (600). Lỗi → xóa phần dở rồi ném tiếp."""
        co = 0
        fd = os.open(dich, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_BINARY", 0), 0o600)
        try:
            with os.fdopen(fd, "wb") as g:
                while k := doc(KHOI):
                    self.cong(len(k))
                    try:
                        g.write(k)
                    except OSError as e:
                        raise _Loi("het_cho" if e.errno in (errno.ENOSPC, errno.EDQUOT) else "hong") from None
                    co += len(k)
        except BaseException:
            dich.unlink(missing_ok=True)
            raise
        return co


def _ten_sach(ten: str) -> str:
    """Tên mục dùng dấu `/`, bỏ `./` đầu (tar của Linux, zip của Windows đời cũ)."""
    ten = ten.replace("\\", "/")
    while ten.startswith("./"):
        ten = ten[2:].lstrip("/") if ten[2:3] != "/" else ten[2:]
    return ten


def _hien(ten: str) -> str:
    """Tên mục để liệt kê: 01 dòng, không ký tự điều khiển."""
    return " ".join("".join(c if c.isprintable() else " " for c in ten).split())[:300]


def _duong_sai(ten: str, lien_ket: bool) -> bool:
    return saoluu._duong_sai(SimpleNamespace(filename=ten, external_attr=0o120777 << 16 if lien_ket else 0))


def _muc(ten: str, co: int) -> dict:
    return {"ten": _hien(ten), "co": co, "tep": None, "loai": None, "ghi": None}


def _ten_luu(dau: str, i: int, ten: str) -> str:
    duoi = Path(ten).suffix.lower()
    return f"{dau}.n{i:04d}" + (duoi if _DUOI.fullmatch(duoi) else "")


def _nhan(m: dict, p: Path) -> None:
    """Mục vừa giải: nhận diện theo nội dung; là tệp nén thì bỏ bản giải, chỉ liệt kê."""
    try:
        m["loai"] = loaitep.nhan_dien(p, m["ten"])
    except Exception:  # noqa: BLE001
        log.warning("Chưa nhận diện được mục trong tệp nén")
    if m["loai"] in LA_NEN:
        p.unlink(missing_ok=True)
        m["ghi"] = "nen_long"
    else:
        m["tep"] = p.name


def _giai_ds(ds: list[tuple[dict, str, object]], mo, dich: Path, dau: str, dem: _Dem) -> None:
    """Giải từng mục; `mo(x)` trả (hàm đọc, hàm đóng) hoặc mã ghi chú. Hết giờ → mục còn lại chỉ liệt kê."""
    for i, (m, ten, x) in enumerate(ds, 1):
        if time.monotonic() > dem.han:
            m["ghi"] = "het_gio"
            continue
        p = dich / _ten_luu(dau, i, ten)
        try:
            f = mo(x)
            if isinstance(f, str):
                m["ghi"] = f
                continue
            with f:
                m["co"] = dem.chep(f.read, p)
        except _HetGio:
            m["ghi"] = "het_gio"
        except _HONG as e:
            log.warning("Chưa giải được 01 mục trong tệp nén (%s)", type(e).__name__)
            m["ghi"] = "mk_sai" if getattr(x, "flag_bits", 0) & 1 else "hong"
        else:
            _nhan(m, p)


def _zip(tep: Path, dich: Path, dau: str, dem: _Dem, muc: list, mk: str | None) -> None:
    with open(tep, "rb") as f:
        cuoi = zipfile._EndRecData(f)   # cùng hàm `ZipFile` dùng: biết số mục trước khi dựng danh sách trong bộ nhớ
    if not cuoi:
        raise _Loi("hong")
    if cuoi[zipfile._ECD_ENTRIES_TOTAL] > MUC_TOIDA or cuoi[zipfile._ECD_SIZE] > loaitep.MUCLUC_TOIDA:
        raise _Loi("nhieu_muc")
    khoa = [b for b in dict.fromkeys((mk.encode(), mk.encode("cp1258", "replace"))) if b] if mk else []

    def mo(x):
        if x.compress_type == _AES or x.flag_bits & 0x40:
            return "mk_khac"
        if x.compress_type not in _KIEU_ZIP:
            return "kieu_nen"
        if not x.flag_bits & 1:
            return z.open(x)
        if not khoa:
            return "mat_khau"
        for b in khoa:
            try:
                return z.open(x, pwd=b)
            except RuntimeError:
                continue
        return "mk_sai"

    with zipfile.ZipFile(tep) as z:
        tat = z.infolist()
        if len(tat) > MUC_TOIDA:
            raise _Loi("nhieu_muc")
        ds = [(_muc(_ten_sach(x.filename), x.file_size), _ten_sach(x.filename), x) for x in tat if not x.is_dir()]
        muc += [m for m, _, _ in ds]
        if any(_duong_sai(_ten_sach(x.filename), (x.external_attr >> 16) & 0o170000 == 0o120000) for x in tat):
            raise _Loi("duong_sai")
        _truoc_ghi(sum(x.file_size for x in tat), dem)
        _giai_ds(ds, mo, dich, dau, dem)


def _truoc_ghi(tong: int, dem: _Dem) -> None:
    if tong > TONG_TOIDA:
        raise _Loi("qua_lon")
    dem.kiem_o(tong)


class _DocTar:
    """Tệp .tar trên đĩa: 01 lần đọc quá `DAU_TAR_TOIDA` (đầu mục khai cỡ giả) → coi là hỏng, không cấp bộ nhớ."""

    def __init__(self, f):
        self.f, self.seek, self.tell = f, f.seek, f.tell

    def read(self, n: int = -1) -> bytes:
        if n is None or n < 0 or n > DAU_TAR_TOIDA:
            raise tarfile.ReadError("phần đầu mục quá lớn")
        return self.f.read(n)


def _tar(tep: Path, dich: Path, dau: str, dem: _Dem, muc: list) -> None:
    with open(tep, "rb") as f, tarfile.open(fileobj=_DocTar(f), mode="r:") as t:
        tat = []
        for x in t:
            tat.append(x)
            if len(tat) > MUC_TOIDA:
                raise _Loi("nhieu_muc")
        ten = {id(x): _ten_sach(x.name) for x in tat}
        ds = [(_muc(ten[id(x)], x.size), ten[id(x)], x) for x in tat if not x.isdir()]
        muc += [m for m, _, _ in ds]
        for x in tat:
            if x.isdir() and ten[id(x)].rstrip("/") in ("", "."):
                continue   # thư mục gốc `./`
            if not (x.isreg() or x.isdir()) or _duong_sai(ten[id(x)], False):
                raise _Loi("duong_sai")
            try:
                tarfile.data_filter(x, str(dich))
            except tarfile.FilterError:
                raise _Loi("duong_sai") from None
        _truoc_ghi(sum(x.size for x in tat if x.isreg()), dem)
        _giai_ds(ds, t.extractfile, dich, dau, dem)


class _DocXz:
    """Đọc dần .xz có trần bộ nhớ từ điển (`lzma.open` không có trần này)."""

    def __init__(self, f):
        self.f, self.d, self.du = f, None, b""

    def read(self, n: int) -> bytes:
        while True:
            if self.d is None or self.d.eof:
                vao = (self.d.unused_data if self.d else b"") or self.f.read(KHOI)
                if self.d:
                    while vao and not vao.strip(b"\0"):   # đệm giữa các đoạn
                        vao = self.f.read(KHOI)
                    vao = vao.lstrip(b"\0")
                if not vao:
                    return b""
                self.d = lzma.LZMADecompressor(format=lzma.FORMAT_XZ, memlimit=XZ_BONHO)
            elif self.d.needs_input:
                vao = self.f.read(KHOI)
                if not vao:
                    raise EOFError("tệp .xz thiếu phần cuối")
            else:
                vao = b""
            ra = self.d.decompress(vao, n)
            if ra:
                return ra


def _don_tep(tep: Path, loai: str, dich: Path, dau: str, dem: _Dem, muc: list, ten: str) -> None:
    """.gz, .bz2, .xz: bung ra tệp tạm (đếm byte thật) → là .tar thì giải tiếp các mục, không thì chính là 01 mục."""
    tam = dich / f"{dau}.bung"
    with open(tep, "rb") as f:
        doc = _DocXz(f) if loai == "xz" else (gzip.GzipFile(fileobj=f) if loai == "gz" else bz2.BZ2File(f))
        try:
            co = dem.chep(doc.read, tam)
        except _HetGio:
            raise _Loi("qua_lon") from None
    try:
        if loaitep.nhan_dien(tam) == "tar":
            dem.tong = dem._kiem = 0   # tệp .tar đã bung là bản trung gian, xóa ngay sau khi giải
            _tar(tam, dich, dau, dem, muc)
            return
        goc = Path(ten).stem if Path(ten).suffix.lower() in (".gz", ".bz2", ".xz", ".gzip") else ten
        m = _muc(goc, co)
        muc.append(m)
        p = dich / _ten_luu(dau, 1, goc)
        os.replace(tam, p)
        _nhan(m, p)
    finally:
        tam.unlink(missing_ok=True)


def giai(tep: Path, ten: str, loai: str, dich: Path, dau: str, mk: str | None = None) -> dict:
    """Giải tệp nén `tep` vào thư mục `dich` (đã có) → {loi, muc}. `loi`: None hoặc mã của `_Loi` (không mục nào trên đĩa); `muc`:
    [{ten, co, tep (tên lưu trong `dich`, None = chưa mở), loai, ghi (mã lý do chưa mở)}]. Không ném lỗi ra ngoài."""
    tep, dich, muc = Path(tep), Path(dich), []
    try:
        dem = _Dem(dich)
        dem.kiem_o()
        if loai == "zip":
            _zip(tep, dich, dau, dem, muc, mk)
        elif loai == "tar":
            _tar(tep, dich, dau, dem, muc)
        else:
            _don_tep(tep, loai, dich, dau, dem, muc, ten)
        return {"loi": None, "muc": muc}
    except _Loi as e:
        ma = e.ma
    except Exception as e:  # noqa: BLE001 - tệp hỏng: báo, lượt vẫn chạy. Chỉ ghi tên lỗi, không ghi nội dung
        log.warning("Chưa giải nén được tệp kèm (%s)", type(e).__name__)
        ma = "hong"
    for p in dich.glob(f"{dau}.n[0-9][0-9][0-9][0-9]*"):
        p.unlink(missing_ok=True)
    for m in muc:
        m.update(tep=None, loai=None, ghi=None)
    return {"loi": ma, "muc": muc}


def can_mat_khau(tep: Path) -> bool:
    """Tệp .zip có mục đặt mật khẩu mở được ở đây (kiểu cũ) – để màn chỉ hiện ô mật khẩu đúng lúc. Chỉ đọc mục lục."""
    try:
        with open(tep, "rb") as f:
            if f.read(2) != b"PK":
                return False
            cuoi = zipfile._EndRecData(f)
            if not cuoi or cuoi[zipfile._ECD_ENTRIES_TOTAL] > MUC_TOIDA or cuoi[zipfile._ECD_SIZE] > loaitep.MUCLUC_TOIDA:
                return False
            with zipfile.ZipFile(f) as z:
                return any(x.flag_bits & 1 and x.compress_type != _AES and not x.flag_bits & 0x40 for x in z.infolist())
    except Exception:  # noqa: BLE001
        return False
