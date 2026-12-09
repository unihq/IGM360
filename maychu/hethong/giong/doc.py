"""0.11.0 T10-10a – đọc câu trả lời bằng giọng Edge, phần máy chủ (QĐ447, QĐ451, QĐ694 G01; Bando 16s bảng 8 điều 1–8;
CPO 06/12/2026 07:25 (1) giọng lưu P01, (2) phát bằng Web Audio – 0 nới CSP; CPO 07/12/2026 xác nhận POST theo bảng 8 điều 2).

Phần lấy từ mã nguồn bên thứ ba (commit 40774792 server/main.py `_tts_edge_stream`, `/tts`: nạp thư viện trong hàm, lỗi dịch
vụ thành 502 để trình duyệt biết khúc hỏng; dashboard/voice.js `_cleanForTTS`: gỡ khối mã, dấu định dạng trước khi đọc; MIT –
tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md), viết lại theo khuôn IGM360:

- Điều 1: trình duyệt chỉ gọi `POST /api/giong/doc` của IGM360; máy chủ gọi Microsoft. CSP giữ nguyên (`khoidong.py`).
- Điều 2: chữ đi trong thân POST (JSON {chu, giong?}), không nằm trong đường dẫn → không vào nhật ký truy cập.
- Điều 3: cần phiên đăng nhập (`can_dang_nhap`); trần TOIDA_KYTU ký tự sau làm sạch, thân thô ≤ TOIDA_THAN byte;
  ≤ TOIDA_LAN_PHUT lần / phút / người.
- Điều 4: `lam_sach` gỡ khối mã, mã trong dòng, thẻ, đường dẫn web, dấu định dạng trước khi gửi.
- Điều 5: Edge lỗi, bị chặn, quá hạn, không có âm thanh → LoiDoc 502 `edge_loi`. 0.11.2 T11-03 (QĐ793, QĐ796; CPO tự áp
  09/12/2026 09:18): chưa có byte âm thanh mà hỏng nhanh (< THU_LAI_NHANH giây) thì thử lại cùng giọng, tối đa 03 lần, nghỉ
  THU_LAI_NGHI; GIAY_CHO tính tới byte âm thanh đầu tiên, GIAY_CA_KHUC cho cả khúc (CDA G3). Giao diện thử lại 01 lần rồi dừng
  + báo, không đổi sang giọng của trình duyệt.
- Điều 6: nhật ký máy chủ chỉ ghi số đo (số ký tự, giây, byte, tên loại lỗi), không ghi chữ; 0 dòng F04 cho mỗi lần đọc.
- Điều 8: âm thanh gom trong bộ nhớ (≤ TOIDA_AM byte) rồi trả 01 lần, không ghi tệp.
- Thư viện `edge_tts` chỉ được nạp trong 01 hàm `_goi_edge` (điều kiện CDA của QĐ451).
- Giọng: P01 `giong_doc` = mã trong GIONG (Hoài My nữ, Nam Minh nam – QĐ447, G01); chưa có dòng / giá trị lạ = MAC_DINH.
  Chỉ đổi qua `dat` → `thongso.dat_giong_doc` (CHI_DUONG_RIENG), không hiện ở ngăn Thông số (AN_O_THONGSO). Chỉ Chủ đổi
  (CPO HOI-T1010a-QUYEN (b), 07/12/2026: thông số chung P01 – tiền lệ QĐ634, HC-C10-12 A); mọi người đã đăng nhập nghe đọc được.
- Mã lỗi đặt ở "ma": thieu_chu · qua_dai · sai_giong · qua_lon (400) · qua_nhieu (429) · edge_loi (502). Chữ cho người
  dùng do giao diện đặt (T10-10b).
"""
import asyncio
import json
import logging
import re
import threading
import time
from collections import deque
from pathlib import Path

TEN_P01 = "giong_doc"
GIONG = {"hoaimy": "vi-VN-HoaiMyNeural", "namminh": "vi-VN-NamMinhNeural"}   # QĐ447 "Hoài My, Nam Minh…"; G01 giới tính sau tên
MAC_DINH = "hoaimy"                     # bản vẽ Cài đặt › Giọng nói (QĐ694): "Hoài My · Nữ"
TOC_DO = "+5%"                          # mã gốc /tts mặc định rate "+5%" (QĐ430 thẻ Giọng nói theo mã gốc; CPO 00:55); bản vẽ không có ô tốc độ
TOIDA_KYTU = 600                        # khúc đọc của giao diện ≤ 600 ký tự (Dauvao T10-10b)
TOIDA_THAN = 8192                       # 600 ký tự × ≤ 4 byte + khóa JSON
TOIDA_LAN_PHUT = 60                     # bảng 8 điều 3
TOIDA_AM = 4 * 1024 * 1024              # trần âm thanh gom trong bộ nhớ (điều 8)
GIAY_CHO = 20                           # điều 5: chờ byte âm thanh đầu tiên (T11-03, CDA G3)
GIAY_CA_KHUC = 60                       # T11-03: trần cả khúc – đo 09/12/2026 máy Windows, 06 lần × 600 ký tự: byte đầu 0,53–16,56 giây, cả khúc 1,22–48,27 giây
THU_LAI_NGHI = (0.3, 0.8)               # T11-03: nghỉ trước lần thử 02, 03 (mã gốc _TTS_EDGE_RETRY_DELAYS)
THU_LAI_NHANH = 5.0                     # T11-03: chỉ thử lại lần hỏng nhanh hơn chừng này giây (mã gốc _TTS_EDGE_RETRY_FAST_S)
GIAY_NOI = 10

_log = logging.getLogger(__name__)
_DEM: dict[str, deque] = {}
_KHOA_DEM = threading.Lock()


class LoiDoc(Exception):
    def __init__(self, ma: str, http: int = 400):
        super().__init__(ma)
        self.ma, self.http = ma, http


def dang_dung(thumuc: Path | None = None) -> str:
    """Mã giọng đang dùng (P01); đọc lỗi, chưa có dòng, giá trị lạ → MAC_DINH."""
    from maychu.hethong.caidat import thongso
    try:
        gt = thongso.doc_mot(TEN_P01, MAC_DINH, thumuc)
    except Exception:  # noqa: BLE001 - đọc lỗi vẫn đọc được bằng giọng mặc định
        return MAC_DINH
    return gt if gt in GIONG else MAC_DINH


def dat(giong, nguoi: str, thumuc: Path | None = None) -> dict:
    """Đổi giọng đọc (có hiệu lực ngay). Mã lạ → LoiDoc sai_giong. Trả {giong, doi}; đường gọi ghi F04 khi `doi`."""
    from maychu.hethong.caidat import thongso
    if not isinstance(giong, str) or giong not in GIONG:
        raise LoiDoc("sai_giong")
    kq = thongso.dat_giong_doc(giong, nguoi, thumuc)
    return {"giong": giong, "doi": bool(kq.get("doi"))}


_MA_KHOI = re.compile(r"```.*?(?:```|$)", re.S)
_MA_DONG = re.compile(r"`([^`\n]*)`")
_ANH = re.compile(r"!\[[^\]]*\]\([^)]*\)")
_LIEN_KET = re.compile(r"\[([^\]]+)\]\([^)]*\)")
_THE = re.compile(r"<[^<>\n]{1,200}>")
_DIA_CHI = re.compile(r"\b(?:https?|ftp)://\S+|\bwww\.\S+", re.I)
_DAM = re.compile(r"(\*\*|__)(.+?)\1")
_NGHIENG = re.compile(r"(?<![\w*])\*(?!\s)([^*\n]+?)\*(?![\w*])")
_DAU_DONG = re.compile(r"^[ \t]*(?:#{1,6}\s+|>\s?|\d+[.)]\s+|[-*•+]\s+)", re.M)
_KE_BANG = re.compile(r"^[ \t]*\|?[ \t]*:?-{3,}[^\n]*\n?", re.M)
_BIEN_BANG = re.compile(r"^[ \t]*\|[ \t]*|[ \t]*\|[ \t]*$", re.M)
# SUA-LS-RONG (CPO 07/12/2026): dấu định dạng lẻ còn sót (**, __, ~~, ``, _, ~, `) không dính chữ cái / chữ số → bỏ;
# dấu nằm trong chữ (ten_bien, ~5) và 01 dấu * đứng riêng (phép nhân "2 * 3") giữ
_DAU_LE = re.compile(r"(?<![^\W_])(?:[*_~`]{2,}|[_~`])(?![^\W_])")
_CO_CHU = re.compile(r"[^\W_]")   # còn chữ cái / chữ số mới đọc ("_" là \w nhưng không đọc được)
_DIEU_KHIEN = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")


def lam_sach(chu: str) -> str:
    """Điều 4: chỉ giữ lời để đọc – bỏ khối mã, ảnh, thẻ, đường dẫn web; giữ chữ của mã trong dòng / liên kết / chữ đậm;
    đoạn mới → chấm, xuống dòng → phẩy (cách đọc của mã gốc)."""
    s = _DIEU_KHIEN.sub(" ", chu.replace("\r\n", "\n").replace("\r", "\n"))
    s = _MA_KHOI.sub(" ", s)
    s = _ANH.sub(" ", s)
    s = _LIEN_KET.sub(r"\1", s)
    s = _DIA_CHI.sub(" ", s)
    s = _THE.sub(" ", s)
    s = _MA_DONG.sub(r"\1", s)
    s = _DAM.sub(r"\2", s)
    s = _NGHIENG.sub(r"\1", s)
    s = _KE_BANG.sub("", s)
    s = _BIEN_BANG.sub("", s)
    s = _DAU_DONG.sub("", s)
    s = _DAU_LE.sub(" ", s)
    s = re.sub(r"\s*[—–]\s*", ", ", s)
    s = re.sub(r"\s*\|\s*", ", ", s)
    s = re.sub(r"\n{2,}", ". ", s)
    s = s.replace("\n", ", ")
    s = re.sub(r"\s*([,.])(?:\s*[,.])+", r"\1", s)
    s = re.sub(r"\s{2,}", " ", s)
    s = re.sub(r"^[\s,.]+", "", s).rstrip(" ,")
    return s if _CO_CHU.search(s) else ""


def kiem_than(b: bytes) -> tuple[str, str | None]:
    """Thân POST → (chữ đã làm sạch, mã giọng hoặc None = giọng đang dùng)."""
    if len(b) > TOIDA_THAN:
        raise LoiDoc("qua_lon")
    try:
        than = json.loads(b.decode("utf-8")) if b else None
    except (UnicodeDecodeError, ValueError):
        raise LoiDoc("thieu_chu") from None
    if not isinstance(than, dict) or not isinstance(than.get("chu"), str):
        raise LoiDoc("thieu_chu")
    giong = than.get("giong")
    if giong is not None and (not isinstance(giong, str) or giong not in GIONG):
        raise LoiDoc("sai_giong")
    chu = lam_sach(than["chu"])
    if not _CO_CHU.search(chu):   # SUA-LS-RONG: chữ chỉ còn dấu → 0 lời gọi dịch vụ giọng, không tính vào trần / phút
        raise LoiDoc("thieu_chu")
    if len(chu) > TOIDA_KYTU:
        raise LoiDoc("qua_dai")
    return chu, giong


def cho_doc(nguoi: str, luc: float | None = None) -> bool:
    """Điều 3: ≤ TOIDA_LAN_PHUT lần trong 60 giây gần nhất của 01 người; lần bị từ chối không tính."""
    t = time.monotonic() if luc is None else luc
    with _KHOA_DEM:
        q = _DEM.setdefault(nguoi, deque())
        while q and t - q[0] >= 60:
            q.popleft()
        if len(q) >= TOIDA_LAN_PHUT:
            return False
        q.append(t)
        if len(_DEM) > 1000:   # dọn người không gọi nữa
            for k in [k for k, v in _DEM.items() if not v or t - v[-1] >= 60]:
                _DEM.pop(k, None)
        return True


async def _khuc_dau(luong) -> bytes:
    async for khuc in luong:
        if khuc.get("type") == "audio" and khuc.get("data"):
            return khuc["data"]
    raise LoiDoc("edge_loi", 502)   # hết luồng mà chưa có âm thanh


# Phần lấy từ mã nguồn bên thứ ba (commit 86e93eb5; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): server/main.py
# `_tts_edge_stream` 21400–21441 (0.11.2 T11-03; QĐ793, QĐ798). Edge hay
# rớt 01 yêu cầu → thử lại CÙNG giọng khi chưa có byte âm thanh nào, chỉ khi lần hỏng xảy ra nhanh (lần treo lâu không nhân 03
# thời gian chờ), đóng luồng dở trước lần sau. Viết lại: vẫn gom đủ mp3 rồi trả 01 lần (điều 8), nhật ký chỉ lần thử + tên lỗi.
async def _goi_edge(chu: str, ma_giong: str) -> bytes:
    """01 hàm duy nhất nạp `edge_tts` (QĐ451, điều kiện CDA). Gom khúc âm thanh trong bộ nhớ, không ghi tệp."""
    import edge_tts   # nạp trong hàm: chỉ đường đọc dùng, máy chủ khởi động không kéo thư viện
    so_lan = len(THU_LAI_NGHI) + 1
    for lan in range(1, so_lan + 1):
        bd = time.monotonic()
        luong = edge_tts.Communicate(chu, GIONG[ma_giong], rate=TOC_DO, connect_timeout=GIAY_NOI, receive_timeout=GIAY_CHO).stream()
        try:
            async with asyncio.timeout(GIAY_CHO):   # CDA G3: hạn tính tới byte âm thanh đầu tiên
                dau = await _khuc_dau(luong)
            break
        except Exception as e:  # noqa: BLE001 - mạng, bị chặn, quá hạn, không có âm thanh
            try:
                await luong.aclose()   # đóng kết nối dở trước lần sau
            except Exception:  # noqa: BLE001
                pass
            if lan >= so_lan or time.monotonic() - bd >= THU_LAI_NHANH:
                raise
            _log.warning("giong_doc thu_lai lan=%d/%d loai=%s", lan, so_lan, type(e).__name__)
            await asyncio.sleep(THU_LAI_NGHI[lan - 1])
    gom = bytearray(dau)
    if len(gom) > TOIDA_AM:   # điều 8: trần cả khúc đầu
        raise LoiDoc("edge_loi", 502)
    async for khuc in luong:
        if khuc.get("type") == "audio" and khuc.get("data"):
            gom += khuc["data"]
            if len(gom) > TOIDA_AM:
                raise LoiDoc("edge_loi", 502)
    return bytes(gom)


async def tong_hop(chu: str, ma_giong: str) -> bytes:
    """Chữ đã kiểm → mp3. Mọi lỗi của dịch vụ / thư viện → LoiDoc 502 edge_loi (điều 5). Nhật ký chỉ ghi số đo (điều 6)."""
    bd = time.monotonic()
    try:
        am = await asyncio.wait_for(_goi_edge(chu, ma_giong), GIAY_CA_KHUC)   # T11-03: trần cả khúc (byte đầu: GIAY_CHO trong _goi_edge)
        if not am:
            raise LoiDoc("edge_loi", 502)
    except LoiDoc as e:
        _log.warning("giong_doc loi ky_tu=%d giay=%.2f loai=%s", len(chu), time.monotonic() - bd, e.ma)
        raise
    except Exception as e:  # noqa: BLE001 - mạng, bị chặn, quá hạn, thiếu thư viện: đều 502 (giao diện thử lại 01 lần rồi dừng + báo)
        _log.warning("giong_doc loi ky_tu=%d giay=%.2f loai=%s", len(chu), time.monotonic() - bd, type(e).__name__)
        raise LoiDoc("edge_loi", 502) from None
    _log.info("giong_doc ky_tu=%d giay=%.2f byte=%d", len(chu), time.monotonic() - bd, len(am))
    return am
