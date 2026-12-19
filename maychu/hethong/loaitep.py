"""Nhận diện loại thật của tệp theo nội dung (0.12.8 T128-02; QĐ887, QĐ889, QĐ897).

- Chỉ đọc phần đầu tệp; tệp nén kiểu zip đọc thêm mục lục (trần `MUCLUC_TOIDA`), tệp Office đời cũ đọc thêm thư mục OLE.
  Không giải nén, không chạy gì. Ngoại lệ duy nhất: PDF có dấu `/Encrypt` → thử mật khẩu trống.
- Không loại nào bị từ chối: không nhận ra → None (nhóm c).
- Giá trị trả về là mã ngắn `[a-z0-9]{1,10}` ghi ở B02 `dinhdang`; nhóm và tên loại suy từ mã này, không đọc lại tệp.
"""
import codecs
import re
import struct
import zipfile
from pathlib import Path

DAU_DOC = 64 * 1024
MUCLUC_TOIDA = 4 * 1024 * 1024    # mục lục zip lớn hơn → coi là tệp nén thường, không dựng danh sách mục trong bộ nhớ
DAU_OLE = bytes.fromhex("d0cf11e0a1b11ae1")
KIEU_NEN = (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)

NHOM_A = frozenset(("xlsx", "xlsm", "csv"))
DUOI_CHU = frozenset(("csv", "md", "html", "svg", "json", "xml"))   # tệp chữ: đuôi chỉ dùng để ghi rõ loại chữ; đuôi khác → txt
NHOM_B = frozenset(("docx", "docm", "pdf", "txt", "png", "jpg", "webp", "gif")) | (DUOI_CHU - NHOM_A)
# Tên loại hiện cho người dùng (dòng Loại ở hộp Xem trước) – TẠM theo CDO, chờ duyệt
TEN = {
    "xlsx": "Excel", "xlsm": "Excel", "csv": "CSV", "docx": "Word", "docm": "Word", "pdf": "PDF", "md": "Văn bản MD", "txt": "Văn bản",
    "html": "Trang web HTML", "svg": "Ảnh SVG", "json": "Dữ liệu JSON", "xml": "Dữ liệu XML", "png": "Ảnh PNG", "jpg": "Ảnh JPG", "webp": "Ảnh WebP", "gif": "Ảnh GIF",
    "heic": "Ảnh HEIC", "avif": "Ảnh AVIF", "bmp": "Ảnh BMP", "tiff": "Ảnh TIFF", "ico": "Ảnh ICO", "psd": "Ảnh Photoshop",
    "pptx": "PowerPoint", "xlsb": "Excel .xlsb", "odt": "Văn bản ODT", "ods": "Bảng tính ODS",
    "odp": "Trình chiếu ODP", "epub": "Sách EPUB", "jar": "Ứng dụng Java", "apk": "Ứng dụng Android", "zip": "Tệp nén ZIP",
    "rar": "Tệp nén RAR", "7z": "Tệp nén 7-Zip", "gz": "Tệp nén GZ", "bz2": "Tệp nén BZ2", "xz": "Tệp nén XZ", "zst": "Tệp nén ZST",
    "tar": "Tệp nén TAR", "xls": "Excel .xls", "doc": "Word .doc", "ppt": "PowerPoint .ppt", "msg": "Thư Outlook",
    "ofkhoa": "Office có mật khẩu", "pdfkhoa": "PDF có mật khẩu", "ole": "Loại khác", "rtf": "Văn bản RTF", "exe": "Ứng dụng Windows",
    "elf": "Ứng dụng Linux", "sqlite": "Cơ sở dữ liệu SQLite", "mp4": "Video MP4", "mov": "Video MOV", "mkv": "Video MKV, WebM", "avi": "Video AVI",
    "m4a": "Âm thanh M4A", "mp3": "Âm thanh MP3", "wav": "Âm thanh WAV", "ogg": "Âm thanh OGG", "flac": "Âm thanh FLAC",
}
TEN_LA = "Loại khác"

_DAU = (   # (byte đầu, mã)
    (b"\x89PNG\r\n\x1a\n", "png"), (b"\xff\xd8\xff", "jpg"), (b"GIF87a", "gif"), (b"GIF89a", "gif"), (b"II*\0", "tiff"),
    (b"MM\0*", "tiff"), (b"8BPS", "psd"), (b"\0\0\1\0", "ico"), (b"Rar!\x1a\x07", "rar"), (b"7z\xbc\xaf\x27\x1c", "7z"),
    (b"\x1f\x8b", "gz"), (b"BZh", "bz2"), (b"\xfd7zXZ\0", "xz"), (b"\x28\xb5\x2f\xfd", "zst"), (b"MZ", "exe"), (b"\x7fELF", "elf"),
    (b"SQLite format 3\0", "sqlite"), (b"\x1aE\xdf\xa3", "mkv"), (b"ID3", "mp3"), (b"\xff\xfb", "mp3"), (b"\xff\xf3", "mp3"),
    (b"OggS", "ogg"), (b"fLaC", "flac"), (b"{\\rtf", "rtf"),
)
_RIFF = {b"WEBP": "webp", b"WAVE": "wav", b"AVI ": "avi"}
_FTYP = {b"heic": "heic", b"heix": "heic", b"hevc": "heic", b"mif1": "heic", b"msf1": "heic", b"avif": "avif", b"qt  ": "mov",
         b"M4A ": "m4a", b"M4B ": "m4a"}
_OFFICE = (   # (mục phải có, mục phải có thêm, mã) – xét theo thứ tự
    ("xl/vbaProject.bin", "xl/workbook.xml", "xlsm"), ("xl/workbook.xml", "xl/workbook.xml", "xlsx"),
    ("xl/workbook.bin", "xl/workbook.bin", "xlsb"), ("word/vbaProject.bin", "word/document.xml", "docm"),
    ("word/document.xml", "word/document.xml", "docx"), ("ppt/presentation.xml", "ppt/presentation.xml", "pptx"),
)
_GOI = (("AndroidManifest.xml", "apk"), ("META-INF/MANIFEST.MF", "jar"))
_MIME_ZIP = {"application/vnd.oasis.opendocument.text": "odt", "application/vnd.oasis.opendocument.spreadsheet": "ods",
             "application/vnd.oasis.opendocument.presentation": "odp", "application/epub+zip": "epub"}
_TRONG_OLE = (("encryptedpackage", "ofkhoa"), ("workbook", "xls"), ("book", "xls"), ("worddocument", "doc"),
              ("powerpoint document", "ppt"), ("__properties_version1.0", "msg"))


def nhom(loai: str | None) -> str:
    """a: bảng tính đọc được; b: tệp chữ, PDF, ảnh AI đọc được; c: còn lại."""
    return "a" if loai in NHOM_A else "b" if loai in NHOM_B else "c"


def la_chu(loai: str | None) -> bool:
    """Tệp chữ đọc thẳng (txt, csv, md…)."""
    return loai == "txt" or loai in DUOI_CHU


def ten_loai(loai: str | None) -> str:
    return TEN.get(loai or "", TEN_LA)


def mo_phan(z: zipfile.ZipFile, ten: str | zipfile.ZipInfo):
    """Mở 01 phần của tệp Office / .zip để đọc dần. Chỉ kiểu không nén và DEFLATE: thư viện chuẩn giải BZIP2, LZMA không có trần mỗi lần
    đọc, vài trăm byte có thể bung ra hàng GB bộ nhớ."""
    x = ten if isinstance(ten, zipfile.ZipInfo) else z.getinfo(ten)
    if x.compress_type not in KIEU_NEN:
        raise NotImplementedError("kiểu nén chưa nhận")
    return z.open(x)


def _loai_zip(f) -> str:
    """Phân biệt Office / OpenDocument / tệp nén thường bằng mục lục. Đọc cuối tệp trước để biết cỡ mục lục."""
    co = f.seek(0, 2)
    f.seek(max(0, co - 65_557))
    cuoi = f.read()
    k = cuoi.rfind(b"PK\x05\x06")
    if k < 0 or len(cuoi) < k + 22 or b"PK\x06\x07" in cuoi[max(0, k - 20):k] or struct.unpack_from("<I", cuoi, k + 12)[0] > MUCLUC_TOIDA:
        return "zip"
    try:
        with zipfile.ZipFile(f) as z:
            co_muc = set(z.namelist())
            for muc, kem, loai in _OFFICE:
                if muc in co_muc and kem in co_muc:
                    return loai
            if "mimetype" in co_muc:
                with mo_phan(z, "mimetype") as m:
                    loai = _MIME_ZIP.get(m.read(200).decode("ascii", "replace").strip())
                if loai:
                    return loai
            return next((loai for muc, loai in _GOI if muc in co_muc), "zip")
    except Exception:  # noqa: BLE001 - mục lục hỏng: vẫn là tệp nén, vẫn lưu
        return "zip"


def _loai_ole(f, dau: bytes) -> str:
    """Tên các luồng trong thư mục OLE (Excel / Word / PowerPoint đời cũ, Office có mật khẩu): theo chuỗi cung, tối đa 08 cung."""
    ten = set()
    try:
        co_cung = 1 << struct.unpack_from("<H", dau, 30)[0]
        if co_cung not in (512, 4096):
            return "ole"
        bang = struct.unpack_from("<109I", dau, 76)
        cung = struct.unpack_from("<I", dau, 48)[0]
        for _ in range(8):
            if cung >= 0xFFFFFFFA:
                break
            f.seek((cung + 1) * co_cung)
            d = f.read(co_cung)
            for i in range(0, len(d) - 127, 128):
                n = struct.unpack_from("<H", d, i + 64)[0]
                if 2 < n <= 64:
                    ten.add(d[i:i + n - 2].decode("utf-16-le", "replace").lower())
            moi = co_cung // 4
            f.seek((bang[cung // moi] + 1) * co_cung + (cung % moi) * 4)
            cung = struct.unpack("<I", f.read(4))[0]
    except (struct.error, IndexError, OSError, OverflowError):
        pass
    return next((loai for t, loai in _TRONG_OLE if t in ten), "ole")


_DIEU_KHIEN = re.compile(r"[\x00-\x08\x0b\x0e-\x1a\x1c-\x1f]")


def utf8_hong(b: bytes) -> bool:
    """`b` là chữ UTF-8 có vài byte hỏng: số chữ nhiều byte đọc đúng không ít hơn số chỗ hỏng. Chữ bảng mã Windows gần như chỗ nào
    có dấu cũng hỏng nên không nhận nhầm."""
    chu = codecs.getincrementaldecoder("utf-8")("replace").decode(b)
    hong = chu.count("\ufffd")
    return 0 < sum(c > "\x7f" for c in chu) - hong >= hong


def _giai(dau: bytes) -> tuple[str | None, str | None]:
    if dau:
        for ma in ("utf-16",) if dau[:2] in (b"\xff\xfe", b"\xfe\xff") else ("utf-8-sig", "cp1258"):
            try:
                chu = codecs.getincrementaldecoder(ma)("strict").decode(dau)
            except UnicodeError:
                if ma != "utf-8-sig" or not utf8_hong(dau):
                    continue
                chu = codecs.getincrementaldecoder(ma)("replace").decode(dau)
            return (None, None) if _DIEU_KHIEN.search(chu) else (ma, chu)
    return None, None


def giai_chu(dau: bytes) -> str | None:
    """Đoạn đầu tệp là chữ thì trả chữ (UTF-8, UTF-16 có dấu đầu, bảng mã Windows tiếng Việt), không phải chữ → None."""
    return _giai(dau)[1]


def bang_ma(dau: bytes) -> str | None:
    """Bảng mã của đoạn đầu tệp chữ: utf-8-sig, utf-16, cp1258; không phải chữ → None."""
    return _giai(dau)[0]


def _loai_chu(chu: str, ten: str) -> str:
    if chu[:2_000].lstrip().lower().startswith(("<!doctype html", "<html")):
        return "html"
    duoi = Path(ten).suffix.lower().lstrip(".")
    duoi = "html" if duoi == "htm" else duoi
    return duoi if duoi in DUOI_CHU else "txt"


def nhan_dien(duong: Path, ten: str = "") -> str | None:
    """Mã loại theo nội dung; `ten` chỉ dùng để phân biệt các loại tệp chữ (csv, md…). Không nhận ra → None."""
    with open(duong, "rb") as f:
        dau = f.read(DAU_DOC)
        if dau[:4] in (b"PK\x03\x04", b"PK\x05\x06"):
            return _loai_zip(f)
        if dau[:8] == DAU_OLE:
            return _loai_ole(f, dau)
    if dau.startswith(b"%PDF-") or b"%PDF-" in dau[:1024] and (b" obj" in dau or giai_chu(dau) is None):   # tệp chữ nhắc tới dấu này: vẫn là chữ
        from maychu.hethong.mohinh import docchu
        return "pdfkhoa" if docchu.pdf_co_khoa(duong) else "pdf"
    for byte, loai in _DAU:
        if dau.startswith(byte):
            return loai
    if dau[:4] == b"RIFF" and dau[8:12] in _RIFF:
        return _RIFF[dau[8:12]]
    if dau[4:8] == b"ftyp":
        return _FTYP.get(dau[8:12], "mp4")
    if dau[257:262] == b"ustar":
        return "tar"
    if dau[:2] == b"BM" and dau[6:10] == b"\0\0\0\0":
        return "bmp"
    chu = giai_chu(dau)
    return _loai_chu(chu, ten) if chu is not None else None
