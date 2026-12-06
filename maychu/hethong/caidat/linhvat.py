"""0.11.0 T10-05 – ảnh riêng thay linh vật, phần máy chủ (QĐ429; QĐ432; Bando 16q; CDA PTD-23 mục 81, 84 (4)).

- Tệp ở `<thư mục dữ liệu>/linhvat/`; tên = 20 ký tự đầu băm sha256 của nội dung + đuôi theo nội dung thật. Thư mục này
  KHÔNG nằm trong `saoluu.CAC_THUMUC` (QĐ432: ảnh riêng không vào bản sao lưu).
- P01 `linhvat_anh` = tên tệp đang dùng, rỗng = linh vật gốc; chỉ đổi qua `thongso.dat_linhvat_anh` (CHI_DUONG_RIENG).
- Chỉ nhận PNG, JPEG, WEBP, GIF theo byte đầu (không tin đuôi tên, không tin Content-Type; SVG luôn bị từ chối vì chạy
  được mã), ≤ 2 MB, rộng và cao ≤ 4.096 điểm ảnh – đọc ở phần đầu tệp, 0 thư viện.
- Ghi tệp tạm cùng thư mục rồi đổi tên (không có lúc nào tệp đích ghi dở). Đổi ảnh / về gốc: SAU khi ghi P01 xóa đúng tệp
  tên cũ, không quét cả thư mục (16q điều 7); tệp tạm sót quá 01 giờ dọn ở lần tải sau (CDA 84 (4)).
- Mất tệp (người quản trị xóa tay, đĩa hỏng) → coi như linh vật gốc (16q).
- 01 khóa trong tiến trình (`_KHOA`) bọc trọn `luu` / `ve_goc`: kiểm tệp có sẵn + đọc tên cũ + ghi P01 + xóa tệp cũ cùng
  01 vùng khóa – 02 lần tải chen nhau không làm P01 trỏ tệp vừa bị xóa (CDA phiếu 23 mục 87, QA GN-T1005-1, CPO
  SUA-T1005-KHOA). Máy chủ chạy 01 tiến trình (chay.py: uvicorn không --workers) nên khóa trong tiến trình là đủ.
"""
import hashlib
import os
import re
import struct
import tempfile
import threading
import time
from pathlib import Path

from maychu.dulieu import aibam, ketnoi
from maychu.hethong.caidat import thongso

TEN_THUMUC = "linhvat"
TEN_P01 = "linhvat_anh"
TOIDA_BYTE = 2 * 1024 * 1024
TOIDA_CANH = 4096
TIENTO_TAM = ".tai-"
GIAY_TAM = 3600
MAU_TEN = re.compile(r"[0-9a-f]{20}\.(png|jpg|webp|gif)")
KIEU = {"png": "image/png", "jpg": "image/jpeg", "webp": "image/webp", "gif": "image/gif"}
# Chữ G3 mục 7 (QĐ569 (7), app.js CHU_G3['7'][2]) – 01 câu cho mọi lỗi tải ảnh; mã lỗi ở trường "ma"
CHU_LOI = "Chỉ nhận ảnh PNG, JPEG, WEBP, GIF, tối đa 2 MB."
_KHOA = threading.Lock()
_SOF = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}


class LoiAnh(ValueError):
    """Ảnh không nhận: `ma` ∈ anh_trong, anh_qua_lon, anh_sai_loai, anh_qua_co."""

    def __init__(self, ma: str):
        super().__init__(ma)
        self.ma = ma


def thumuc(goc: Path | None = None) -> Path:
    return (goc or ketnoi.thumuc_dulieu()) / TEN_THUMUC


def loai_anh(b: bytes) -> str | None:
    """Loại ảnh theo byte đầu; không phải 04 loại nhận được → None."""
    if b.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if b[:3] == b"\xff\xd8\xff":
        return "jpg"
    if b[:6] in (b"GIF87a", b"GIF89a"):
        return "gif"
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        return "webp"
    return None


def _co_jpeg(b: bytes) -> tuple[int, int] | None:
    i, n = 2, len(b)
    while i + 4 <= n:
        if b[i] != 0xFF:
            return None
        m = b[i + 1]
        if m == 0xFF:                                   # byte đệm
            i += 1
            continue
        if m in (0xD8, 0x01) or 0xD0 <= m <= 0xD7:      # dấu không có độ dài
            i += 2
            continue
        if m in (0xD9, 0xDA):                           # hết ảnh / bắt đầu dữ liệu mà chưa thấy khung → không đọc được cỡ
            return None
        dai = struct.unpack(">H", b[i + 2:i + 4])[0]
        if dai < 2:
            return None
        if m in _SOF:
            if i + 9 > n:
                return None
            cao, rong = struct.unpack(">HH", b[i + 5:i + 9])
            return rong, cao
        i += 2 + dai
    return None


def _co_webp(b: bytes) -> tuple[int, int] | None:
    k = b[12:16]
    if k == b"VP8X" and len(b) >= 30:
        return 1 + int.from_bytes(b[24:27], "little"), 1 + int.from_bytes(b[27:30], "little")
    if k == b"VP8L" and len(b) >= 25 and b[20] == 0x2F:
        bit = int.from_bytes(b[21:25], "little")
        return (bit & 0x3FFF) + 1, ((bit >> 14) & 0x3FFF) + 1
    if k == b"VP8 " and len(b) >= 30 and b[23:26] == b"\x9d\x01\x2a":
        return int.from_bytes(b[26:28], "little") & 0x3FFF, int.from_bytes(b[28:30], "little") & 0x3FFF
    return None


def co_anh(b: bytes) -> tuple[int, int] | None:
    """(rộng, cao) đọc ở phần đầu tệp; không đọc được hoặc có cạnh 0 → None."""
    loai = loai_anh(b)
    c = None
    if loai == "png" and len(b) >= 24 and b[12:16] == b"IHDR":
        c = struct.unpack(">II", b[16:24])
    elif loai == "gif" and len(b) >= 10:
        c = struct.unpack("<HH", b[6:10])
    elif loai == "jpg":
        c = _co_jpeg(b)
    elif loai == "webp":
        c = _co_webp(b)
    return (int(c[0]), int(c[1])) if c and c[0] > 0 and c[1] > 0 else None


def kiem(b: bytes) -> str:
    """Trả loại ảnh nếu nhận được; không thì LoiAnh(ma)."""
    if not b:
        raise LoiAnh("anh_trong")
    if len(b) > TOIDA_BYTE:
        raise LoiAnh("anh_qua_lon")
    loai = loai_anh(b)
    if not loai:
        raise LoiAnh("anh_sai_loai")
    c = co_anh(b)
    if not c or max(c) > TOIDA_CANH:
        raise LoiAnh("anh_qua_co")
    return loai


def hop_le(ten) -> bool:
    return isinstance(ten, str) and MAU_TEN.fullmatch(ten) is not None


def duong(ten, goc: Path | None = None) -> Path | None:
    """Đường tệp ảnh nếu tên đúng mẫu và tệp có thật; không thì None (không phân biệt 02 trường hợp)."""
    if not hop_le(ten):
        return None
    p = thumuc(goc) / ten
    return p if p.is_file() else None


def dang_dung(goc: Path | None = None) -> str | None:
    """Tên ảnh riêng đang dùng; chưa đặt hoặc mất tệp → None (linh vật gốc)."""
    ten = thongso.doc_mot(TEN_P01, "", goc) or ""
    return ten if duong(ten, goc) else None


def _don_tam(tm: Path) -> None:
    moc = time.time() - GIAY_TAM
    for p in tm.glob(TIENTO_TAM + "*"):
        try:
            if p.is_file() and p.stat().st_mtime < moc:
                p.unlink()
        except OSError:
            pass


def dat_anh(ten: str, nguoi: str, goc: Path | None = None) -> dict:
    """Ghi P01 (tên ảnh hoặc rỗng = gốc); đổi thật thì SAU khi ghi xóa đúng tệp tên cũ. Trả {ok, doi}."""
    aibam.kiem(nguoi)
    if ten and not hop_le(ten):
        raise ValueError("tên ảnh linh vật sai mẫu")
    cu = thongso.doc_mot(TEN_P01, "", goc) or ""
    if cu == ten:
        return {"ok": True, "doi": False}
    kq = thongso.dat_linhvat_anh(ten, nguoi, goc)
    if kq.get("doi") and hop_le(cu) and cu != ten:
        try:
            (thumuc(goc) / cu).unlink(missing_ok=True)
        except OSError:
            pass
    return kq


def luu(b: bytes, nguoi: str, goc: Path | None = None) -> dict:
    """Kiểm, ghi tệp (tạm rồi đổi tên; cùng ảnh thì dùng lại), đặt làm ảnh đang dùng. Trả {ok, doi, anh}."""
    aibam.kiem(nguoi)
    loai = kiem(b)
    ten = hashlib.sha256(b).hexdigest()[:20] + "." + loai
    tm = thumuc(goc)
    with _KHOA:
        tm.mkdir(parents=True, exist_ok=True)
        _don_tam(tm)
        dich = tm / ten
        if not dich.is_file():
            fd, tam = tempfile.mkstemp(prefix=TIENTO_TAM, dir=tm)
            try:
                with os.fdopen(fd, "wb") as f:
                    f.write(b)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(tam, dich)
            except BaseException:
                Path(tam).unlink(missing_ok=True)
                raise
        return {**dat_anh(ten, nguoi, goc), "anh": ten}


def ve_goc(nguoi: str, goc: Path | None = None) -> dict:
    with _KHOA:
        return {**dat_anh("", nguoi, goc), "anh": None}
