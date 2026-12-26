"""F35 Trò chuyện (ngày 06): anh hỏi, Cổng AI trả lời; lưu H07 cuộc trò chuyện, H08 từng tin (chỉ ghi thêm).

Mỗi lượt gửi kèm các tin trước của cùng cuộc trò chuyện (0.11.0 P13 T3-01: bỏ cắt câm 24.000 ký tự; `lichsu.dung_lichsu`
dựng theo từng nguồn – bản tóm + 06 lượt nguyên văn, hoặc trần an toàn 40% cửa sổ bỏ trọn lượt cũ + câu báo). Tin AI ghi
`nhatky_ai_id` (G04) để truy được nguồn AI, tiền. Không có nguồn AI dùng được thì ghi 01 tin hệ thống nêu lý do.

N0 (QĐ344, QĐ347, QĐ350; kế hoạch Kehoach_Luot_Chaynen mục 2, 8): `bat_luot` ghi tin hỏi rồi trả ngay, lượt chạy nền
(`luot.py`, 01 dòng G02); `gui` (đường đồng bộ cũ, không người nghe) mở lượt rồi chờ xong, trả như trước.
Tin trả lời ghi `trangthai` (`xong`, `dung`) và `tra_loi_cho` = mã tin hỏi; tin hệ thống lỗi cũng ghi `tra_loi_cho` (C1).

0.11.0 P6 (T04; QĐ440, QĐ458, QĐ459, QĐ460; phiếu dựng PD16–PD20): tệp tải lên (`TepCho`, đường A04) nằm chờ ở
`tam_luot/_cho/<mã A18>/<băm>`; `bat_luot` tạo thư mục lượt `tam_luot/<mã lượt>/`, chuyển tệp vào, ghi H08 `tep_json` của tin
hỏi; luồng lượt bóc chữ (`docchu`, bản chữ đặt cạnh tệp gốc) rồi ghép danh sách tệp (Claude tự mở) và chữ chèn (Codex, cắt
100.000 ký tự / tệp) trước khi gọi `congai.goi`.
"""
import hashlib
import json
import logging
import os
import re
import shutil
import sqlite3
import tempfile
import threading
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote

from maychu.dulieu import muigio
from maychu.dulieu import hoso, ketnoi, maso, suviec, timchu
from maychu.hethong import loaitep
from maychu.hethong.mohinh import bonao_chen, bonao_tep, congai, khungthumuc, docchu, giainen, hangcho, kho_chen, kho_congcu, kynang, lichsu, loidan, luot
from maychu.hethong.mohinh import tepcuoc, teptruoc

log = logging.getLogger("igm360.trochuyen")

# Bổ sung QĐ598 lần 2 (phương án B, CDA phiếu 17 mục 11.5): nhãn vai TRUNG TÍNH, không đại từ – cách xưng chỉ do dòng
# hồ sơ trong lời dặn quyết; giữ mục đích QĐ221 (nhãn không kéo AI xưng sai), lịch sử giống nhau giữa các lượt.
# 0.11.0 P13: `lichsu` (hàm dựng lịch sử dùng chung) đọc 02 hằng này – 01 chỗ đặt, không chép.
VAI_CHU = {"nguoi": "Người dùng", "ai": "Trợ lý"}
NOI_HOI_TIEP = "Câu hỏi tiếp:"
# ---- 0.11.0 P21 T4-01 (QĐ711 cách B; PD100; D2, D3, D12; CDA phiếu 18 mục 16.1) ----
# D2 như CommonMark: dòng mở ≥ 03 dấu huyền + nhãn; dòng đóng chỉ có dấu huyền, số dấu ≥ số dấu mở (lời dặn bảo 04 dấu)
NHAN_KN = "igm360-kynang"
_MO_KN = re.compile(r"[ ]{0,3}(`{3,})[ \t]*" + re.escape(NHAN_KN) + r"[ \t]*")
_DONG_KN = re.compile(r"[ ]{0,3}(`{3,})[ \t]*")
PHU_DXK, PHU_KET_DXK = "de_xuat_kynang", "ket_dexuat_kynang"   # H08 `phu_json.loai` của tin hệ thống P21 (PD104, D7)
BAO_THIEU_DONG, BAO_KHOI_HAI = "thieu_dong", "khoi_thu_hai"    # D12: K15 / K20 (giao diện vẽ chữ theo mã)
TEN_DXK_TOIDA = 80   # CDA 16.1 (1): `ten` trong `phu` ≤ 80 ký tự (cho {tên} của K20 + tiêu đề thẻ)
# PD105 (b), D10: công cụ tra web đã dùng trong lượt (Claude `tool_use`, Codex exec `web_search`, app-server `webSearch`)
CONGCU_WEB = {"WebSearch", "WebFetch", "web_search", "webSearch"}
# Bổ sung QĐ598 (2), F04 CDA đã chốt: AI nhận ra cách xưng mới thì chèn khối ẩn; máy chủ kiểm rồi ghi hồ sơ, bỏ khối
# trước khi lưu tin (0 lượt AI thêm, không dò mẫu chữ ở máy chủ). Khối thiếu dấu đóng (câu bị cắt) cũng bỏ tới hết chữ.
KHOI_XUNGHO = re.compile(r"[ \t]*<!--IGM360_XUNGHO(.*?)(?:-->|\Z)\n?", re.S)
TRUONG_XUNGHO = {"goi", "xung"}
CAT_CODEX = 100_000   # QĐ460 (M1): chữ 01 tệp chèn cho Codex cắt đúng 100.000 ký tự + câu báo cắt (PD19)
_MA_TEP = re.compile(r"[0-9a-f]{64}")   # PD17: tên lưu = băm SHA-256 của thân tệp
_DUOI = re.compile(r"\.[0-9a-z]{1,10}")
# ---- 0.11.0 P19 (QĐ707, QĐ709, QĐ710; PTD-22 1.5, 1.6, 4.1 R2–R4, R8, R9, R11, 4.4, 4.7, 4.7b, 5.3) ----
# PD80 (4), QĐ709 (2) (PD-0110f – CDO 5.424 điểm 1): 01 hằng – 14 đuôi CDA PTD-22 4.7 (2) → 03 giá trị cảnh báo (không đuôi /
# đuôi khác → None). So theo đuôi cuối, không phân biệt hoa thường (luật DUOI-HOA). Thêm bớt = sửa hằng này.
DUOI_CANH_BAO = {".html": "trang_web", ".htm": "trang_web", ".svg": "trang_web",
                 ".xhtml": "tep_lenh", ".js": "tep_lenh", ".mjs": "tep_lenh", ".py": "tep_lenh", ".sh": "tep_lenh",
                 ".bash": "tep_lenh", ".bat": "tep_lenh", ".cmd": "tep_lenh", ".ps1": "tep_lenh", ".vbs": "tep_lenh",
                 ".php": "tep_lenh"}
DUOI_XEM = {".html": "trang", ".htm": "trang", ".svg": "anh"}   # QĐ710 cách A: A37 chỉ nhận 03 đuôi này
TRAN_XEM = 5 * 1024 * 1024   # PD84 H6: 5 MB / tệp xem (số đề xuất, CHƯA ĐO), lớn hơn → chỉ tải về (A36)
# 01 chỗ chữ máy chủ cho A36 / A37 và trang link công khai /s/ (CPO QD731-PT-TL: câu "đã dọn" đổi 01 chỗ – HC-11)
CHU_TEP_DA_DON = "Tệp không còn trên máy chủ"   # R10 – QĐ1112
CHU_TEP_QUA_LON = "Trang web · {n} MB · lớn hơn 5 MB, chỉ tải về"   # R12 – TAM P19-CHU – chờ anh chốt (QĐ648)
TOMTAT_TOIDA = 300
KQ_DUYET = ("cho_phep", "tu_choi", "bo_qua", "het_han")
PHU_XIN, PHU_KET = "xin_duyet", "ket_duyet"
# TAM P19-CHU – R06 cột A, chờ anh chốt (QĐ648). Chữ gửi AI khi người dùng bấm Từ chối (`{tên tệp}` thay lúc ghi)
CHU_TUCHOI = ("Người dùng đã từ chối: không tạo / sửa tệp {tên tệp}. Hãy trả lời tiếp bằng dữ liệu đang có, không gọi lại"
              " công cụ này cho cùng việc.")
# Đ3 (CDA SOAT-P19-MAYCHU, T8 đính chính): A36 'tai_ve' – cặp `trochuyen` / `tai_tep` đã là "tải lên tệp đính kèm" (A04)
F04_DUYET = {"xin": "xin_duyet", "cho_phep": "duyet", "tu_choi": "tuchoi", "tai": "tai_ve", "xem": "xem_tep"}
FILE_MOHINH = "mohinh.txt"   # Đ2: `_duyet/<lượt gốc>/mohinh.txt` (600) – mô hình lượt gốc, không vào `phu` (R9)
FILE_NGUON = "nguon.json"    # P21 N-C4a-2: `_duyet/<lượt gốc>/nguon.json` (600) – {tep, web} của chuỗi lượt, cho cảnh báo PD105 (b)


class LoiDuyet(Exception):
    """A35 / A36 / A37: `http` (404, 409, 413), `ma` (khong_co, da_xong, dang_tra_loi, cho_hanmuc, da_don, qua_lon), `den`
    (giờ dùng lại – chờ hạn mức R3)."""

    def __init__(self, http: int, ma: str, den: str | None = None, co: int | None = None):
        super().__init__(ma)
        self.http, self.ma, self.den, self.co = http, ma, den, co


class DangTraLoi(Exception):
    """Cuộc đang có lượt trả lời chưa xong (đường đồng bộ): API trả 409 (CDA SOAT-N0-2 N2)."""


class ChoCapNhat(Exception):
    """QĐ347 H1: phần mềm đang chờ cập nhật – không mở lượt, không ghi tin; câu báo `luot.CHU_CHO_CAPNHAT` (QĐ352)."""


def _bay_gio() -> str:
    return muigio.gio_luu()


def _ghi_tin(cn, hoithoai_id: str, vai: str, noidung: str, nhatky_ai_id=None, *, ma: str | None = None,
             trangthai: str | None = None, tra_loi_cho: str | None = None, phu: dict | None = None,
             tep: list | None = None, kenh_nguon: str | None = None) -> dict:
    """Hàm ghi H08 duy nhất (thiết kế 0.8 Q5). Y40b L1: tin + bảng nối + bảng ảo + `cap_nhat_luc` trong 01 giao dịch; người gọi
    chưa mở giao dịch thì hàm tự mở `BEGIN IMMEDIATE`, lỗi ở bước nào thì `ROLLBACK` (không còn tin thiếu chỉ mục).
    N0: `ma` (mã tin định sẵn, để G02 ghi trước tin hỏi), `trangthai`, `tra_loi_cho`, `phu` (H08 `phu_json`, QĐ350).
    0.11.0 PD17: `tep` = tệp đính kèm của tin hỏi [{ma_tep, ten, co}] → H08 `tep_json` (cột có sẵn, 0 cột mới).
    0.11.1 T10-11b: `kenh_nguon` (cột có sẵn) – lời nói trong cuộc gọi giọng ghi "goi_giong" (CDA 84 (3))."""
    t = {"id": ma or maso.tao(), "hoithoai_id": hoithoai_id, "vai": vai, "noidung": noidung, "nhatky_ai_id": nhatky_ai_id,
         "luc": _bay_gio(), "trangthai": trangthai, "tra_loi_cho": tra_loi_cho, "phu": phu}
    if tep:
        t["tep"] = tep
    tu_mo = not cn.in_transaction
    if tu_mo:
        cn.execute("BEGIN IMMEDIATE")
    try:
        cn.execute("INSERT INTO tinnhan (id, hoithoai_id, vai, noidung, nhatky_ai_id, luc, trangthai, tra_loi_cho, phu_json,"
                   " tep_json, kenh_nguon) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                   (t["id"], hoithoai_id, vai, noidung, nhatky_ai_id, t["luc"], trangthai, tra_loi_cho,
                    json.dumps(phu, ensure_ascii=False) if phu else None,
                    json.dumps(tep, ensure_ascii=False) if tep else None, kenh_nguon))
        timchu.ghi_tin(cn, t["id"], noidung)   # 0.8.0 (QĐ229): chỉ mục tìm chữ cùng giao dịch
        cn.execute("UPDATE hoithoai SET cap_nhat_luc = ? WHERE id = ?", (t["luc"], hoithoai_id))
        if tu_mo:
            cn.execute("COMMIT")
    except Exception:
        if tu_mo:
            cn.execute("ROLLBACK")
        raise
    return t


def _cua(cn, hoithoai_id: str, nguoidung_id: str) -> bool:
    return bool(cn.execute("SELECT 1 FROM hoithoai WHERE id = ? AND nguoidung_id = ?", (hoithoai_id, nguoidung_id)).fetchone())


# ---------------- 0.11.0 P6: tệp đính kèm (PD17–PD20) ----------------
def ten_tep(v: str | None) -> str:
    """Tên tệp gửi ở đầu báo `x-ten-tep` (giao diện mã hóa kiểu địa chỉ web): giải mã, bỏ phần thư mục (`../`, `\\`), bỏ ký
    tự điều khiển, tối đa 255 ký tự. Chỉ để hiện và ghi `tep_json` – tên lưu trên đĩa luôn là băm."""
    if not v:
        return ""
    try:
        v = v.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        pass
    v = re.split(r"[\\/]", unquote(v))[-1]
    v = "".join(c for c in v if c >= " " and c != "\x7f").strip()
    return "" if v in (".", "..") else v[:255]


def _ma_cho(nguoidung_id: str, thumuc=None) -> str:
    return hoso.ma_a18(nguoidung_id, thumuc) or nguoidung_id   # chưa nối sổ người A18 (máy cũ): theo mã người dùng F01


class TepCho:
    """PD17: nhận 01 tệp tải lên (thân yêu cầu gửi thẳng – QĐ429, 0 multipart, 0 thư viện; không mức tối đa dung lượng,
    số tệp, loại tệp – QĐ458). Đọc từng khối ghi thẳng ra đĩa, băm cùng lúc; xong thì đổi tên thành `<băm>` trong
    `tam_luot/_cho/<mã A18>/` (theo người – 02 lượt cùng tệp không giành nhau) + tệp `<băm>.json` giữ tên gốc, cỡ."""

    def __init__(self, nguoidung_id: str, thumuc=None):
        self.thumuc = thumuc_cho_cua(nguoidung_id, thumuc)
        fd, ten = tempfile.mkstemp(prefix=".tai_", dir=self.thumuc)
        self.f, self.tam, self.bam, self.co = os.fdopen(fd, "wb"), Path(ten), hashlib.sha256(), 0

    def ghi(self, khoi: bytes) -> None:
        if khoi:
            self.f.write(khoi)
            self.bam.update(khoi)
            self.co += len(khoi)

    def xong(self, ten: str) -> dict:
        self.f.close()
        return dat_tep_cho(self.thumuc, self.tam, self.bam.hexdigest(), ten, self.co)

    def huy(self) -> None:
        try:
            self.f.close()
        finally:
            try:
                self.tam.unlink()
            except OSError:
                pass   # tệp bị giữ (Windows): `loidan.don_tam_luot` dọn sau 03 ngày (G03)


def dat_tep_cho(cho: Path, tep: Path, ma: str, ten: str, co: int) -> dict:
    """Đặt 01 tệp đã băm vào chỗ chờ `cho` (cùng ổ) → {ma_tep, ten, co}: tệp tải lên (`TepCho`), tệp lấy từ Cổng nạp (T128-06)."""
    os.replace(tep, cho / ma)
    fd, tam = tempfile.mkstemp(prefix=".tai_", dir=cho)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump({"ten": ten, "co": co}, f, ensure_ascii=False)
    os.replace(tam, cho / f"{ma}.json")
    # T128-09: `can_mk` chỉ có khi tệp .zip cần mật khẩu mở được ở đây – màn hiện ô mật khẩu đúng lúc
    return {"ma_tep": ma, "ten": ten, "co": co, **({"can_mk": True} if giainen.can_mat_khau(cho / ma) else {})}


def thumuc_cho_cua(nguoidung_id: str, thumuc=None) -> Path:
    """Chỗ chờ tệp đính kèm của 01 người (tạo nếu chưa có)."""
    return loidan.tao_thumuc(loidan.thumuc_cho(_ma_cho(nguoidung_id, thumuc), thumuc))


def _tep_cho(nguoidung_id: str, ds: list | None, thumuc=None) -> list[dict]:
    """Kiểm các mã tệp gửi kèm tin (A31) còn ở chỗ chờ của đúng người; thiếu 01 tệp → ValueError (400), 0 tệp bị chuyển."""
    if not ds:
        return []
    goc, ra, da = loidan.thumuc_cho(_ma_cho(nguoidung_id, thumuc), thumuc), [], set()
    hs = hoso.cua_nguoidung(nguoidung_id, thumuc)
    for ma in ds:
        if not isinstance(ma, str) or not _MA_TEP.fullmatch(ma):
            raise ValueError(hoso.ghep_xungho(docchu.CHU_DINHKEM["mat_tep"], hs))
        if ma in da:
            continue
        try:
            tt = json.loads((goc / f"{ma}.json").read_text(encoding="utf-8"))
            if not (goc / ma).is_file():
                raise OSError(ma)
        except (OSError, ValueError):
            raise ValueError(hoso.ghep_xungho(docchu.CHU_DINHKEM["mat_tep"], hs)) from None
        da.add(ma)
        ten = str(tt.get("ten") or ma)
        duoi = Path(ten).suffix.lower()
        ra.append({"ma_tep": ma, "ten": ten, "co": int(tt.get("co") or 0),
                   "tep": ma + (duoi if _DUOI.fullmatch(duoi) else ""), "_tu": goc / ma, "_tt": goc / f"{ma}.json"})
    return ra


def _chuyen_tep(ds: list[dict], thu_muc_luot: Path) -> None:
    """Chuyển tệp chờ vào thư mục lượt (tên = băm + đuôi tệp gốc đã lọc – PD16, PD17)."""
    for t in ds:
        os.replace(t["_tu"], thu_muc_luot / t["tep"])
        try:
            t["_tt"].unlink()
        except OSError:
            pass


NEN_GIAY_TOIDA = 180   # CTO đặt: giờ giải nén + bóc chữ các mục của 01 tệp nén; quá thì mục còn lại chỉ có tên lưu
NEN_DOC_TOIDA = 30     # T128-09 (CTO đặt, QĐ723): số mục Word / Excel / PDF… của 01 tệp nén bóc chữ sẵn mỗi lượt
NEN_DONG_TOIDA = 150   # số dòng danh sách tệp trong câu gửi AI; mục còn lại xem bản chữ của tệp nén
ANH_XEM = frozenset(("png", "jpg", "webp", "gif"))   # ảnh Claude tự mở bằng Read


def _doc_chu_kem(p: Path, ban: Path, do_truoc: bool = False) -> tuple[str | None, bool]:
    """Tệp chữ → (phần đầu, đã ghi bản UTF-8 đủ cả tệp vào `ban`). UTF-8 thì AI mở thẳng tệp gốc; UTF-16, bảng mã Windows → ghi
    bản UTF-8. Đoạn đầu là UTF-8 mà phía sau không phải → vài byte hỏng thì vẫn UTF-8, còn lại theo bảng mã Windows. `do_truoc`: đầu tệp không phải chữ → None."""
    with open(p, "rb") as f:
        ma, loi = loaitep.bang_ma(f.read(loaitep.DAU_DOC)), "strict"
    if do_truoc and ma is None:
        return None, False
    if ma in (None, "utf-8-sig"):
        chu = docchu.doc_chu_thuong(p, CAT_CODEX + 1)
        if chu is not None:
            return chu.removeprefix("\ufeff"), False
        with open(p, "rb") as f:
            ma, loi = ("utf-8-sig", "replace") if loaitep.utf8_hong(f.read(docchu.MAU_MA)) else ("cp1258", "strict")
    try:
        docchu.chep_utf8(p, ma, ban, loi)
        return docchu.doc_chu_thuong(ban, CAT_CODEX + 1), True
    except (OSError, UnicodeError):
        log.warning("Chưa đổi được tệp chữ sang UTF-8", exc_info=True)
        ban.unlink(missing_ok=True)
        return None, False


def _doc_tep_kem(p: Path, ten: str, loai: str | None) -> tuple[str | None, list[str], bool]:
    """01 tệp kèm → (chữ, câu báo, cần bản chữ cạnh tệp). Theo loại thật của nội dung trước, đuôi tên tệp sau (T128-07); loại
    chưa có bộ đọc → đoạn chữ dò được + byte đầu. Không chạy tệp, không đưa byte thô cho AI."""
    if loai in ("pdfkhoa", "ofkhoa"):
        return None, [docchu.CHU_DINHKEM["mat_khau"].format(ten=ten)], True
    kq = None
    if not loaitep.la_chu(loai):
        kq = docchu.boc(p, ten, duoi=f".{loai}" if f".{loai}" in docchu.LOAI_HOI else None)
    if kq is None:
        chu, bao = docchu.doc_chu_thuong(p, CAT_CODEX + 1), []
    else:
        chu, bao = kq["chu"], kq["bao"]
    if not chu and f".{loai}" not in docchu.LOAI_HOI and loai not in ANH_XEM and p.stat().st_size:
        return docchu.chu_tep_la(p), bao, True
    return chu, bao, kq is not None


def _thong_tin_tep(t: dict, loai: str | None, nap: dict | None) -> str:
    C = docchu.CHU_DINHKEM
    s = C["tt_dong"].format(ten=t["ten"], loai=loaitep.ten_loai(loai), co=docchu._so(t["co"]), bam=t["ma_tep"])
    return s + (C["tt_nap"].format(luc=nap["luc"], nguoi=nap["nguoi"] or C["tt_chuaro"]) if nap else "")


def _doc_mot(t: dict, loai: str | None, thu_muc_luot: Path) -> dict:
    """`_doc_tep_luot`, lỗi bất kỳ (tệp không còn trên đĩa…) → câu báo, không hỏng lượt."""
    try:
        return _doc_tep_luot(t, loai, thu_muc_luot)
    except Exception:  # noqa: BLE001
        return _chua_doc(t)


def _chua_doc(t: dict) -> dict:
    log.warning("Chưa đọc được tệp đính kèm", exc_info=True)
    return {"chu": None, "bao": [docchu.CHU_DINHKEM["loi_doc"].format(ten=t["ten"])], "ban_chu": None, "nguon": None}


def _doc_tep_luot(t: dict, loai: str | None, thu_muc_luot: Path) -> dict:
    """Đọc chữ 01 tệp trong thư mục lượt → {chu, bao, ban_chu (bản chữ cạnh tệp), nguon (tệp công cụ đọc theo đoạn)}."""
    p = thu_muc_luot / t["tep"]
    ban_chu, da_chep = t["ma_tep"] + ".chu.txt", False
    if loaitep.la_chu(loai):
        (chu, da_chep), bao = _doc_chu_kem(p, thu_muc_luot / ban_chu), []
        can_ban = da_chep
        if chu is None:
            chu, bao, can_ban = _doc_tep_kem(p, t["ten"], None)
    else:
        chu, bao, can_ban = _doc_tep_kem(p, t["ten"], loai)
        if loai == "pdf" and chu is None:   # không phải PDF thật, chỉ là tệp chữ mở đầu bằng dấu của PDF
            c, da_chep = _doc_chu_kem(p, thu_muc_luot / ban_chu, True)
            if c is not None:
                chu, bao, can_ban = c, [], da_chep
    return _ghi_ban(thu_muc_luot, ban_chu if can_ban and chu else None, chu, bao, da_chep, None if can_ban else t["tep"])


def _ghi_ban(thu_muc_luot: Path, ban_chu: str | None, chu, bao: list[str], da_chep: bool, goc: str | None) -> dict:
    if ban_chu and not da_chep:
        try:
            (thu_muc_luot / ban_chu).write_text(chu, encoding="utf-8")
        except OSError:
            ban_chu = None
    return {"chu": chu, "bao": bao, "ban_chu": ban_chu, "nguon": ban_chu or (goc if chu else None)}


def _cau_anh_bo(anh: list[str]) -> str:
    """T128-10: dòng máy chủ ghi cuối câu trả lời khi nguồn trả lời không mở được ảnh đính kèm."""
    C = docchu.CHU_DINHKEM
    ten = ", ".join(anh[:3]) + (" " + C["anh_con"].format(n=f"{len(anh) - 3:02d}") if len(anh) > 3 else "")
    return C["anh_bo"].format(ten=ten)


def _khoi_chen(t: dict, d: dict, anh: bool = False) -> str:
    """Khối chữ 01 tệp chèn vào câu cho nguồn không tự mở tệp: cắt đúng 100.000 ký tự + câu báo cắt (PD19)."""
    C = docchu.CHU_DINHKEM
    khoi, chu = [C["chen_dau"].format(ten=t["ten"])], d["chu"]
    if chu:
        khoi.append(chu[:CAT_CODEX])
        if len(chu) > CAT_CODEX:
            khoi.append(C["cat_codex"].format(ten=t["ten"]))
    elif not d["bao"]:
        khoi.append(C["chen_anh" if anh else "chen_khong_chu"])
    return "\n".join(khoi + d["bao"])


def _dong_cc(t: dict, d: dict, thu_muc_luot: Path) -> dict | None:
    """Dòng bảng tệp cho công cụ `igm360_doc_tep`; không đọc được bản chữ → None (vẫn chèn)."""
    try:
        return {"tep": t["tep"], "ten": t["ten"], "nguon": d["nguon"], "n": len(docchu.doc_het(thu_muc_luot / d["nguon"]))} if d["nguon"] else None
    except (OSError, UnicodeDecodeError, ValueError):
        return None


def _giai_nen(t: dict, loai: str, thu_muc_luot: Path, mk: str | None) -> tuple[dict, list[tuple[dict, str | None]]]:
    """T128-09: tệp nén kèm câu hỏi → (chữ của chính tệp nén = danh sách mục, các mục đã giải dạng tệp kèm). Mật khẩu `mk` chỉ đi
    vào `giainen.giai`, không vào chữ, câu báo, nhật ký."""
    C, ten = docchu.CHU_DINHKEM, t["ten"]
    kq = giainen.giai(thu_muc_luot / t["tep"], ten, loai, thu_muc_luot, t["ma_tep"], mk)
    muc, mo = kq["muc"], [m for m in kq["muc"] if m["tep"]]
    bao = [C["nen_loi_" + kq["loi"]].format(ten=ten)] if kq["loi"] else []
    for ma in ("mat_khau", "mk_sai", "mk_khac", "het_gio"):
        n = sum(m["ghi"] == ma for m in muc)
        if n:
            bao.append(C["nen_bao_" + ma].format(ten=ten, n=docchu._so(n)))
    dong = [C["nen_dau" if mo else "nen_dau_0"].format(ten=ten, n=docchu._so(len(muc)), k=docchu._so(len(mo)))]
    for m in muc:
        co = docchu._so(m["co"])
        if m["tep"]:
            dong.append(C["nen_dong"].format(ten=m["ten"], loai=loaitep.ten_loai(m["loai"]), co=co, tep=m["tep"]))
        elif m["ghi"]:
            dong.append(C["nen_dong_0"].format(ten=m["ten"], co=co, ghi=C["nen_" + m["ghi"]]))
        else:
            dong.append(f"- {m['ten']} ({co} byte)")
    d = _ghi_ban(thu_muc_luot, t["ma_tep"] + ".chu.txt", "\n".join(dong), bao, False, None)
    return d, [({"ma_tep": ".".join(m["tep"].split(".")[:2]), "ten": f"{ten} › {m['ten']}", "co": m["co"], "tep": m["tep"]}, m["loai"]) for m in mo]


def _chuan_bi_tep(ds: list[dict], thu_muc_luot: Path, nap: dict | None = None, mk: dict | None = None, cau: str = "") -> dict | None:
    """PD18–PD20: bóc chữ Word / Excel / PDF (bản chữ `<băm>.chu.txt` đặt cạnh tệp gốc), ghép {ds, chen}:
    `ds` – danh sách tệp cho Claude (tự mở trong thư mục lượt); `chen` – chữ tệp chèn vào câu cho Codex, mỗi tệp cắt đúng
    100.000 ký tự + câu báo cắt. Lỗi 01 tệp không làm hỏng lượt (docchu luôn trả câu báo).
    P13 T3-05: `chen_cc` – chữ chèn cho Codex app-server có công cụ (tệp > 20.000 ký tự thay bằng câu N26); `cc` – bảng tệp
    công cụ `igm360_doc_tep` đọc được (chỉ tệp của lượt này).
    T128-07: cuối cả 03 phần có khối thông tin mọi tệp; `nap` {mã băm: {luc, nguoi}} – tệp từng nạp ở Cổng nạp.
    T128-09: tệp nén được giải 01 tầng, mỗi mục đọc như 01 tệp kèm; chữ các mục của 01 tệp nén cộng lại chèn tối đa 100.000 ký tự,
    đọc sẵn tối đa `NEN_DOC_TOIDA` mục (mục có tên trong câu hỏi `cau` trước). `mk` {mã băm: mật khẩu}."""
    if not ds:
        return None
    C = docchu.CHU_DINHKEM
    dong, chen, chen_cc, cc, tt, anh = [C["ds_dau"]], [], [], [], [C["tt_dau"]], []
    nho_ds = []   # kết quả đọc từng tệp, `_chay_luot` ghi lại cho các lượt sau (KT-01210-10)

    def dong_ds(t, d):
        dong.append(C["ds_dong"].format(ten=t["ten"], tep=t["tep"]) + (C["ds_ban_chu"].format(tep=d["ban_chu"]) if d["ban_chu"] else ""))
        dong.extend("  " + b for b in d["bao"])

    def ghep_cc(t, d, khoi):
        """P13 T3-05 cách (6) (QĐ725 (5); CPO P13-C6): Codex app-server có công cụ – tệp > 20.000 ký tự không chèn, câu N26 thay chỗ
        chèn (câu báo bóc chữ giữ), AI đọc theo đoạn từ bản chữ / tệp chữ. Không đọc được bản chữ → vẫn chèn."""
        x = _dong_cc(t, d, thu_muc_luot) if d["chu"] and len(d["chu"]) > docchu.NGUONG_CONGCU else None
        if x:
            cc.append(x)
        return "\n".join([docchu.cau_thay_chen(x), *d["bao"]]) if x else khoi

    for t in ds:
        try:
            loai = loaitep.nhan_dien(thu_muc_luot / t["tep"], t["ten"])
        except Exception:  # noqa: BLE001 - không nhận diện được thì theo đuôi tên tệp như trước
            log.warning("Chưa nhận diện được loại tệp đính kèm", exc_info=True)
            loai = None
        tt.append(_thong_tin_tep(t, loai, (nap or {}).get(t["ma_tep"])))
        muc, han, nho = [], time.monotonic() + NEN_GIAY_TOIDA, {}
        if loai in giainen.LOAI:
            try:
                d, muc = _giai_nen(t, loai, thu_muc_luot, (mk or {}).get(t["ma_tep"]))
            except Exception:  # noqa: BLE001
                d = _chua_doc(t)
        else:
            d = _doc_mot(t, loai, thu_muc_luot)
        dong_ds(t, d)
        if loai in ANH_XEM:
            anh.append(t["ten"])
        chen.append(_khoi_chen(t, d, loai in ANH_XEM))
        chen_cc.append(ghep_cc(t, d, chen[-1]))
        dt = d
        if not muc:
            nho_ds.append((t, loai, dt, []))
            continue
        hoi = cau.lower()
        muc.sort(key=lambda m: m[0]["ten"].rsplit("/", 1)[-1].rsplit("› ", 1)[-1].lower() not in hoi)
        da_doc, con, con_cc, bo, bo_cc = 0, CAT_CODEX, CAT_CODEX, 0, 0
        for m, lm in muc:
            la_chu = loaitep.la_chu(lm)
            if not la_chu and f".{lm}" not in docchu.LOAI_HOI:
                if lm in ANH_XEM:
                    anh.append(m["ten"])
                    if len(dong) < NEN_DONG_TOIDA:
                        dong_ds(m, {"ban_chu": None, "bao": []})
                continue
            if not la_chu and da_doc >= NEN_DOC_TOIDA or time.monotonic() > han:
                bo, bo_cc = bo + 1, bo_cc + 1
                continue
            da_doc += not la_chu
            d = nho[m["tep"]] = _doc_mot(m, lm, thu_muc_luot)
            if len(dong) < NEN_DONG_TOIDA:
                dong_ds(m, d)
            khoi = _khoi_chen(m, d)
            if len(khoi) <= con:
                con -= len(khoi)
                chen.append(khoi)
            else:
                bo += 1
            k_cc = ghep_cc(m, d, khoi)
            if len(k_cc) <= con_cc:
                con_cc -= len(k_cc)
                chen_cc.append(k_cc)
            else:
                bo_cc += 1
                if k_cc is khoi and (x := _dong_cc(m, d, thu_muc_luot)):
                    cc.append(x)
        nho_ds.append((t, loai, dt, [(m, lm, nho.get(m["tep"])) for m, lm in muc]))
        for n, ra in ((bo, chen), (bo_cc, chen_cc)):
            if n:
                ra.append(C["nen_con"].format(ten=t["ten"], n=docchu._so(n)))
    khoi_tt = "\n".join(tt)
    return {"ds": "\n".join([*dong, khoi_tt]), "chen": "\n\n".join([*chen, khoi_tt]), "chen_cc": "\n\n".join([*chen_cc, khoi_tt]), "cc": cc, "anh": anh, "nho": nho_ds}


def bat_luot(hoithoai_id: str | None, nguoidung_id: str, noidung: str, thumuc=None, mohinh_id: str | None = None,
             nghe: bool = True, tep: list | None = None, muc: str | None = None, nhanh: bool = False,
             hoc_boqua: dict | None = None, vaitro: str | None = None, mk_nen: dict | None = None) -> dict:
    """Mở 01 lượt: ghi G02 `dangchay` → tin hỏi (thứ tự CDA (4)) rồi chạy nền, trả ngay {hoithoai_id, hoi, luot_id}.
    0.12.4 T124-13: `hoc_boqua` {bonao, tep} (nút Nhờ AI xử lý) → khối ẩn 01 lượt ghép vào khung bộ não, không lưu vào tin;
    kiểm trước mọi ghi (`hoc.kiem_nho_ai` – lỗi `hoc.LoiHoc`).
    `nghe`: lượt có người nghe (trang mở luồng sự kiện) thì đọc dần đầu ra CLI. Cuộc đang có lượt chạy thì trả lượt đó.
    0.11.0 PD16, PD17: `tep` = mã tệp đã tải lên (A04) → tạo thư mục lượt, chuyển tệp vào, ghi `tep_json` của tin hỏi.
    T128-09: `mk_nen` {mã tệp: mật khẩu tệp nén} chỉ truyền thẳng cho luồng của lượt này, không ghi ở đâu."""
    from maychu.hethong import capnhat
    noidung = (noidung or "").strip()
    if not noidung and not tep:   # QĐ1106: chỉ gửi tệp thì chữ để trống
        raise ValueError("Chưa có nội dung")
    if capnhat.dang_cho():   # QĐ347 H1: 0 dòng G02, 0 tin
        raise ChoCapNhat(hoso.ghep_xungho(luot.CHU_CHO_CAPNHAT, hoso.cua_nguoidung(nguoidung_id, thumuc)))   # QĐ598 mẫu
    if hoithoai_id is None and muc is not None and (not isinstance(muc, str) or muc not in MUC_HOP_LE):
        raise TuyChonSai("muc_khong_hop_le", CHU_MUC_SAI)   # 0.11.0 T8-03 (CPO T803-HOI-2-KQ): 400 trước mọi ghi
    if hoithoai_id is None and not isinstance(nhanh, bool):   # T8-06: Trả lời nhanh chọn trước tin đầu – chỉ true / false
        raise TuyChonSai("khoa_khong_hop_le", CHU_TC_SAI)
    ds_tep = _tep_cho(nguoidung_id, tep, thumuc)   # PD17: thiếu tệp → 400 trước khi mở lượt
    n_ts = lichsu.n_thongso(thumuc)   # P13 T3-01: Thông số N (đọc trước giao dịch `Bot`)
    if hoithoai_id is not None:
        cn = ketnoi.mo("Bot", thumuc)
        try:
            if not _cua_dung(cn, hoithoai_id, nguoidung_id):   # T5-04 (CDA 16.1 (d)): cuộc 'daxoa' → 404 như không có
                raise PermissionError("Không có cuộc trò chuyện này")
            mohinh_id = _ghim_cuoc(cn, hoithoai_id)   # 0.11.0 T8-02 M1 A: cuộc đã có chạy theo H07, bỏ `mohinh_id` tin gửi
        finally:
            cn.close()
        dang = luot.dang_chay_cua(hoithoai_id)
        if dang:
            return {"hoithoai_id": hoithoai_id, "hoi": None, "luot_id": dang, "trung": True}
        _bo_cho_duyet(hoithoai_id, thumuc)   # P19 PD81 (PTD-22 4.4 (3)): gửi tin mới khi đang chờ duyệt → 'bo_qua'
    kem = None
    if hoc_boqua is not None:   # T124-13 (CDA 6.37.29 (3)): kiểm xong mới ghi; khối dựng lúc gửi, chỉ sống trong lượt
        from maychu.hethong.giamsat import thongbao
        from maychu.hethong.mohinh import hoc
        nh = hoc.kiem_nho_ai(hoc_boqua, vaitro, hoithoai_id, thumuc)
        kem = hoc.khoi_nho_ai(hoc_boqua["bonao"], nh, nguoidung_id, thongbao._ten_bonao(hoc_boqua["bonao"], thumuc), thumuc)
    moi = hoithoai_id is None
    if moi:
        mohinh_id = _ghim_moi(mohinh_id, thumuc)   # 0.11.0 T8-02 M1 A: tin đầu ghi H07 `mohinh_ghim` lúc INSERT
    hoithoai_id = hoithoai_id or maso.tao()
    lt = luot.Luot(maso.tao(), hoithoai_id, nguoidung_id)
    tin_hoi_id = maso.tao()
    luot.vao_so(lt)   # S1: vào sổ TRƯỚC khi ghi G02
    try:
        cu = luot.mo_g02(lt.id, hoithoai_id, tin_hoi_id, thumuc)
    except BaseException:
        luot.roi_so(lt, giu=False)
        raise
    if cu:   # cuộc đã có lượt chạy (01 lượt/cuộc): bỏ lượt mới khỏi sổ ngay (SOAT-SUA-H2)
        luot.roi_so(lt, giu=False)
        return {"hoithoai_id": hoithoai_id, "hoi": None, "luot_id": cu, "trung": True}
    cn = ketnoi.mo("Bot", thumuc)
    try:
        if ds_tep:   # PD16: thư mục lượt tạo ở đây (trước khi lượt chạy); PD17: tệp chờ chuyển vào
            _chuyen_tep(ds_tep, loidan.tao_thumuc(loidan.thumuc_luot(lt.id, thumuc)))
        try:   # PD31 (QĐ616 D): chép kỹ năng `dung` vào `<thư mục lượt>/_kynang/` – lỗi chép không làm hỏng lượt
            kynang.chep_vao_luot(loidan.thumuc_luot(lt.id, thumuc), thumuc)
        except Exception:  # noqa: BLE001
            log.warning("Chưa chép được kỹ năng vào thư mục lượt", exc_info=True)
        cn.execute("BEGIN IMMEDIATE")   # Y40b L1: tạo cuộc (nếu mới) + tin hỏi + chỉ mục: 01 giao dịch
        if moi:
            bay = _bay_gio()
            cn.execute("INSERT INTO hoithoai (id, loai, nguoidung_id, tieude, trangthai, tao_luc, cap_nhat_luc, mohinh_ghim,"
                       " tuychon_ghim_json) VALUES (?, 'troly', ?, ?, 'dung', ?, ?, ?, ?)",
                       (hoithoai_id, nguoidung_id, _ten_tu_dat(noidung or ds_tep[0]["ten"]), bay, bay, mohinh_id,
                        json.dumps({**({KHOA_MUC: muc} if muc else {}), **({KHOA_NHANH: True} if nhanh else {})})
                        if muc or nhanh else None))   # PD50; T8-02 M1 A; T8-03: mức cuộc mới cùng lúc INSERT; T8-06: Trả lời nhanh
        goi_ls = lichsu.doc_goi(cn, hoithoai_id, thumuc=thumuc)   # P13 T3-01: gói thuần (bản tóm, mốc, tin, cờ nén) – trước tin hỏi
        luc_truoc = None if moi else cn.execute("SELECT MAX(luc) FROM tinnhan WHERE hoithoai_id = ?", (hoithoai_id,)).fetchone()[0]
        hoi = _ghi_tin(cn, hoithoai_id, "nguoi", noidung, ma=tin_hoi_id,
                       tep=[{k: t[k] for k in ("ma_tep", "ten", "co")} for t in ds_tep])
        cn.execute("COMMIT")
        tepcuoc.ghi_luot(hoithoai_id, lt.id, thumuc)   # T1210-15 (QĐ1111): tệp giữ tới khi cuộc bị xóa hẳn
        tepcuoc.giu(hoithoai_id, tin_hoi_id, "nguoi", ds_tep, lt.id, thumuc)
    except BaseException:
        if cn.in_transaction:
            cn.execute("ROLLBACK")
        luot.dong_g02(lt.id, "hong", "ghi tin hỏi lỗi", thumuc)   # không để dòng G02 treo
        luot.roi_so(lt, giu=False)
        raise
    finally:
        cn.close()
    # Phần lấy từ mã nguồn bên thứ ba (commit 40774792; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): `tinDocFile`, viết lại
    goi_ls.update(hoi=noidung or loidan.CHU_DAN_TEP, n_ts=n_ts)
    # Câu dựng theo mức thận trọng 258.400 (nguồn chưa chọn); `congai._thu` dựng lại theo nguồn đang thử (CDA PTD-23 10 (4))
    cau = lichsu.dung_lichsu(goi_ls, None, {"cua_so": lichsu.CUA_SO_THIEU}, False)["chu"]
    if nghe:
        lt.nghe = congai.Nghe(lt.phat)
    lt.phat("bat_dau", luot_id=lt.id, hoithoai_id=hoithoai_id)
    lt.luong = threading.Thread(target=_chay_luot, args=(lt, hoi, cau, mohinh_id, thumuc, ds_tep),
                                kwargs={"ls": goi_ls, "kem_bonao": kem, "mk_nen": mk_nen}, daemon=True, name="igm360-luot-" + lt.id)
    lt.luong.start()
    try:   # 0.12.4 T124-04 (QĐ804): xét 03 điểm kích hoạt mẻ học – lỗi không làm hỏng lượt
        from maychu.hethong.mohinh import hoc
        hoc.xet(hoithoai_id, tin_hoi_id, noidung, luc_truoc, thumuc)
    except Exception:  # noqa: BLE001
        log.warning("Chưa xét được kích hoạt mẻ học", exc_info=True)
    return {"hoithoai_id": hoithoai_id, "hoi": _hoi_ra(hoi, hoithoai_id, thumuc), "luot_id": lt.id}


def _hoi_ra(hoi: dict | None, cuoc: str, thumuc=None) -> dict | None:
    """0.11.0 P17 T8-05 (CDA PT-T805-TEPTIN (c)): tin hỏi trả cho trang (A31) – `tep` cùng dạng màn xem [{ten, co, con}]."""
    if not isinstance(hoi, dict) or not hoi.get("tep"):
        return hoi
    return {**hoi, "tep": _tep_tin_nguoi(hoi["tep"], cuoc, hoi["id"], thumuc)}


def _tach_khoi_xungho(chu: str) -> tuple[str, dict | None]:
    """PD08: bỏ MỌI khối `<!--IGM360_XUNGHO {json}-->` khỏi chữ; trả (chữ đã bỏ khối, {goi, xung} của khối hợp lệ cuối
    cùng hoặc None). Hợp lệ = JSON object đúng 02 trường `goi`, `xung`, mỗi bên 01–02 tiếng chỉ chữ cái (CDA 11.3);
    khối hỏng, trường lạ, thiếu trường → bỏ khối, không ghi. Chữ không có khối → trả nguyên chữ."""
    if not isinstance(chu, str) or "<!--IGM360_XUNGHO" not in chu:
        return chu, None
    moi = None
    for m in KHOI_XUNGHO.finditer(chu):
        try:
            o = json.loads(m.group(1).strip())
        except ValueError:
            continue
        if not isinstance(o, dict) or set(o) != TRUONG_XUNGHO:
            continue
        goi, xung = hoso.kiem_tu(o.get("goi")), hoso.kiem_tu(o.get("xung"))
        if goi and xung:
            moi = {"goi": goi, "xung": xung}
    return KHOI_XUNGHO.sub("", chu).rstrip(), moi


def _hoc_xungho(chu: str, nguoidung_id: str | None, thumuc=None) -> tuple[str, dict | None]:
    """PD08: máy chủ kiểm khối rồi ghi hồ sơ (lần mới nhất thắng); lỗi ghi hồ sơ không làm hỏng lượt."""
    chu, moi = _tach_khoi_xungho(chu)
    if moi is None:
        return chu, None
    ma = hoso.ma_a18(nguoidung_id, thumuc)
    if not ma:
        return chu, None
    try:
        return chu, {k: v for k, v in hoso.ghi_xungho(ma, moi["goi"], moi["xung"], thumuc).items() if k != "luc"}
    except (OSError, ValueError):
        return chu, None


NHAN_CN = "<!--IGM360_CHONNHANH"   # F04 CDA (SOAT-PD-0110): khối ẩn nút chọn nhanh cuối câu trả lời
CN_SO, CN_DAI = 4, 40               # PD58: ≤ 04 lựa chọn, mỗi lựa chọn ≤ 40 ký tự (như mã gốc `chat-ask.js` MAX_OPTS / MAX_LABEL)
CN_NHAN, CN_CAU = 20, 200          # T7-07 cụm d (CDA phiếu 23 mục 45): nhãn ≤ 20 ký tự (02–04 tiếng – QĐ136), câu hỏi ≤ 200 ký tự
CN_CUA_SO = 8000                    # CDA mục 44 NÊN 2: khối đọc trong ≤ 8.000 ký tự sau nhãn (20 + 200 + 04 × 40 ký tự còn dư nhiều)
_RE_CN_TRANG, _RE_CN_DONG = re.compile(r"\s*"), re.compile(r"\s*-->")


def _chu_cn(x, tran) -> str:
    """Chuỗi trong khối chọn nhanh: bỏ ký tự điều khiển / đảo chiều (dùng chung `congai._RE_DIEU_KHIEN`), gộp khoảng trắng, cắt trần.
    Không phải chuỗi → ''."""
    return " ".join(congai._RE_DIEU_KHIEN.sub(" ", x).split())[:tran] if isinstance(x, str) else ""


def _chon_hop_le(o) -> list | None:
    if not isinstance(o, list):
        return None
    ra = []
    for x in o:
        s = _chu_cn(x, CN_DAI)
        if s:
            ra.append(s)
        if len(ra) == CN_SO:
            break
    return ra or None


def _khoi_cn(o) -> dict | None:
    """T7-07 cụm d (CDA phiếu 23 mục 45, CPO chốt B – chữ duyệt '10' "{NHÃN} {câu hỏi}"; như mã gốc `chat-ask.js` 30–75 cắt ở tầng dữ
    liệu): khối → {nhan, cau_hoi, lua_chon}. Mảng (kiểu cũ) → nhãn, câu hỏi rỗng; đối tượng → 03 khóa, khóa lạ bỏ, sai kiểu → '';
    kiểu khác hoặc 0 lựa chọn hợp lệ → None (cả khối không lưu)."""
    if isinstance(o, list):
        nhan, cau, ds = "", "", _chon_hop_le(o)
    elif isinstance(o, dict):
        nhan, cau, ds = _chu_cn(o.get("nhan"), CN_NHAN), _chu_cn(o.get("cau_hoi"), CN_CAU), _chon_hop_le(o.get("lua_chon"))
    else:
        return None
    return {"nhan": nhan, "cau_hoi": cau, "lua_chon": ds} if ds else None


def _tach_chon_nhanh(chu):
    """0.11.0 P16 T7-03 (PD58; CDA phiếu 23 mục 38.4 điểm 2, L-P16-9): bỏ MỌI khối `<!--IGM360_CHONNHANH {json}-->` khỏi chữ →
    (chữ còn lại, {nhan, cau_hoi, lua_chon} của khối hợp lệ cuối cùng hoặc None – T7-07 cụm d, CDA mục 45; khối mảng kiểu cũ vẫn
    đọc). Đọc JSON bằng `raw_decode` nên "-->" nằm TRONG nhãn / câu hỏi / lựa chọn không
    cắt nhầm; JSON hỏng mà có "-->" → bỏ đúng khối tới "-->" đầu tiên, 0 lựa chọn, giữ chữ sau (SUA-C7A-1, QA LUOTA-C7A, CPO chốt);
    thiếu "-->" (khối hở – lượt bị dừng giữa khối) → bỏ tới hết chữ. Chữ không có khối → nguyên văn."""
    if not isinstance(chu, str) or NHAN_CN not in chu:
        return chu, None
    giu, ds, i, doc = [], None, 0, json.JSONDecoder()
    while True:
        j = chu.find(NHAN_CN, i)
        if j < 0:
            giu.append(chu[i:])
            break
        giu.append(chu[i:j])
        k = _RE_CN_TRANG.match(chu, j + len(NHAN_CN)).end()
        try:   # CDA NÊN 2 (mục 44): đọc trong cửa sổ ≤ CN_CUA_SO, không cắt chuỗi từ k tới hết – mẫu xấu nhiều khối không bậc 2
            o, het = doc.raw_decode(chu[k:k + CN_CUA_SO])
            het += k
        except ValueError:
            o, het = None, None
        m = _RE_CN_DONG.match(chu, het) if het is not None else None
        if m is None:   # JSON hỏng / rác trước "-->" → bỏ tới "-->" đầu tiên (0 lựa chọn); không có "-->" → khối hở, bỏ tới hết chữ
            d = chu.find("-->", k if het is None else het)   # CDA NÊN 1: JSON đọc được thì tìm "-->" SAU mảng (bỏ qua "-->" trong lựa chọn)
            if d < 0:
                break
            i = d + 3
            continue
        ds = _khoi_cn(o) or ds
        i = m.end()
    return "".join(giu).rstrip(), ds


def _tach_khoi_kynang(chu):
    """PD100 (T4-01; D2, D12): bóc khối `igm360-kynang` khỏi chữ → (chữ còn lại, thân khối đầu hoặc None, mã báo hoặc None,
    số khối). Khối đầu thiếu dấu đóng → (chữ tới trước dòng mở, None, 'thieu_dong', 1). Khối thứ 02 trở đi (đủ hay hở – hở thì
    cắt tới hết chữ) bị cắt khỏi chữ → mã báo 'khoi_thu_hai'. Không có khối → (chữ nguyên văn, None, None, 0)."""
    if not isinstance(chu, str) or NHAN_KN not in chu:
        return chu, None, None, 0
    # CDA N-C4a-1 (phiếu 18 mục 16.3): chữ AI xuống dòng CRLF / CR → đổi về LF TRƯỚC khi so dòng mở / đóng (không thì "\r"
    # cuối dòng làm khối không được bóc, thân lọt vào H08); chữ không có khối vẫn trả nguyên văn (nhánh so == 0)
    dong = chu.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    giu, khoi, bao, so, i = [], None, None, 0, 0
    while i < len(dong):
        m = _MO_KN.fullmatch(dong[i])
        if not m:
            giu.append(dong[i])
            i += 1
            continue
        so += 1
        n, j = len(m.group(1)), i + 1
        while j < len(dong):
            d = _DONG_KN.fullmatch(dong[j])
            if d and len(d.group(1)) >= n:
                break
            j += 1
        if j >= len(dong):   # thiếu dấu đóng: bỏ tới hết chữ
            if so == 1:
                bao = BAO_THIEU_DONG
            break
        if so == 1:
            khoi = "\n".join(dong[i + 1:j]) + "\n"
        i = j + 1
    if so == 0:   # nhãn có trong chữ nhưng không thành dòng mở khối → chữ nguyên văn
        return chu, None, None, 0
    if so >= 2 and khoi is not None:
        bao = BAO_KHOI_HAI
    con = re.sub(r"\n{3,}", "\n\n", "\n".join(giu)).lstrip("\n").rstrip()
    return con, khoi, bao, so


def _boc_kynang(chu: str, chu_du: str | None) -> tuple:
    """D3: khối bóc trên chuỗi ghép MỌI khối chữ `assistant` của lượt (`chu_du` – Claude); không có thì trên `chu` (Codex: chuỗi
    `agentMessage` đã nối). Chữ lưu H08 vẫn là `chu` (`result`) đã cắt khối. Trả (chữ, khối, mã báo, số khối)."""
    con = _tach_khoi_kynang(chu)[0]
    if isinstance(chu_du, str) and chu_du:
        _c, khoi, bao, so = _tach_khoi_kynang(chu_du)
        return con, khoi, bao, so
    _c, khoi, bao, so = _tach_khoi_kynang(chu)
    return con, khoi, bao, so


def _canh_bao_nguon(kq: dict, co_tep: bool, web_cu: bool = False) -> list:
    """PD105 (b), D10: lượt có tệp đính kèm (không đếm `Read`) · lượt có dùng công cụ tra web (N-C4a-2: lượt chạy tiếp sau duyệt
    cộng cờ của lượt trước trong chuỗi – 02 cờ riêng, lượt chỉ tra web chỉ có cảnh báo web)."""
    ra = []
    if co_tep:
        ra.append({"loai": "tep_dinh_kem"})
    if web_cu or any(x in CONGCU_WEB for x in (kq.get("congcu") or [])):
        ra.append({"loai": "tra_web"})
    return ra


def _ghi_tin_dxk(cn, hoithoai_id: str, tin_hoi_id: str, tin_ai_id: str, boc: tuple, kq: dict, nguoidung_id, co_tep: bool,
                 thumuc, web_cu: bool = False) -> dict | None:
    """PD101 + PD104 (T4-02, T4-03; D12 + CDA 16.1 (1), (3)): khối đầu → tệp đề xuất (`kynang.de_xuat_tu_trochuyen`), rồi 01 tin
    'hethong' `phu` {loai 'de_xuat_kynang', ma_dx (chỉ khi có tệp), ma, kieu_dx, ten, so_loi, canh_bao (mã + số), bao?,
    so_khoi?}, `noidung` "" (0 chữ vào tìm chữ). Lỗi tạo đề xuất không làm hỏng lượt (tin AI đã ghi) – không ghi tin."""
    from maychu.hethong.mohinh import kynang
    _c, khoi, bao, so = boc
    canh = _canh_bao_nguon(kq, co_tep, web_cu)
    phu = {"loai": PHU_DXK}
    try:
        if khoi is not None:
            dx = kynang.de_xuat_tu_trochuyen(khoi, nguoidung_id, hoithoai_id, tin_ai_id, canh, thumuc)
            if dx.get("ma_dx"):
                phu["ma_dx"] = dx["ma_dx"]
            ma = dx.get("ma")
            phu["ma"] = ma if isinstance(ma, str) and len(ma) <= kynang.MA_CC_TOIDA and kynang._RE_MA_CC.fullmatch(ma) else None
            phu["kieu_dx"] = dx.get("kieu_dx")
            if dx.get("ten"):
                phu["ten"] = str(dx["ten"])[:TEN_DXK_TOIDA]
            phu["so_loi"] = dx["so_loi"]
            canh = dx.get("canh_bao") or []
        else:
            phu["so_loi"] = 0
        phu["canh_bao"] = [{"loai": x["loai"], **({"so": x["so"]} if x.get("so") else {})} for x in canh]
        if bao:
            phu["bao"] = bao
            if bao == BAO_KHOI_HAI:
                phu["so_khoi"] = int(so)
        return _ghi_tin(cn, hoithoai_id, "hethong", "", trangthai="xong", tra_loi_cho=tin_hoi_id, phu=phu)
    except Exception:  # noqa: BLE001
        log.warning("Chưa tạo được đề xuất kỹ năng từ trò chuyện", exc_info=True)
        return None


def _ghi_ket_mot(hoithoai_id: str, ma_dx: str, ket: str, ma, phienban, bu: bool, thumuc=None) -> dict | None:
    """N-C4c-1 (CDA phiếu 18 mục 16.9): hàm ghi tin kết quả DUY NHẤT cho đường ghi thường (Lưu / Từ chối) và đường ghi bù (tệp
    dấu). 01 giao dịch Bot `BEGIN IMMEDIATE`: đã có tin 'ket_dexuat_kynang' cùng `ma_dx` trong cuộc → trả tin đó, KHÔNG ghi thêm
    (H08 chỉ ghi thêm, không xóa được – 02 đường chen nhau vẫn đúng 01 tin); cuộc đã xóa → None; chưa có → ghi 01 tin
    {loai, ma_dx, ket, ma, phienban?, bu? (đường ghi bù)}."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        cn.execute("BEGIN IMMEDIATE")
        try:
            for r in cn.execute("SELECT id, noidung, nhatky_ai_id, luc, trangthai, tra_loi_cho, phu_json FROM tinnhan"
                                " WHERE hoithoai_id = ? AND vai = 'hethong' AND phu_json LIKE ? ORDER BY rowid",
                                (hoithoai_id, '%"loai": "' + PHU_KET_DXK + '"%')).fetchall():
                p = _doc_phu(r[6])
                if isinstance(p, dict) and p.get("loai") == PHU_KET_DXK and p.get("ma_dx") == ma_dx:
                    cn.execute("COMMIT")
                    return {"id": r[0], "hoithoai_id": hoithoai_id, "vai": "hethong", "noidung": r[1], "nhatky_ai_id": r[2],
                            "luc": r[3], "trangthai": r[4], "tra_loi_cho": r[5], "phu": p}
            t = None
            if cn.execute("SELECT 1 FROM hoithoai WHERE id = ?", (hoithoai_id,)).fetchone():
                phu = {"loai": PHU_KET_DXK, "ma_dx": ma_dx, "ket": ket, "ma": ma}
                if phienban is not None:
                    phu["phienban"] = int(phienban)
                if bu:
                    phu["bu"] = True
                t = _ghi_tin(cn, hoithoai_id, "hethong", "", trangthai="xong", phu=phu)
            cn.execute("COMMIT")
            return t
        except BaseException:
            if cn.in_transaction:
                cn.execute("ROLLBACK")
            raise
    finally:
        cn.close()


def ghi_ket_dxk(d: dict, ket: str, phienban: int | None, thumuc=None) -> dict | None:
    """PD104 (D7) – T4-04: kết quả Lưu / Từ chối = 01 tin 'hethong' ghi THÊM {loai 'ket_dexuat_kynang', ma_dx, ket 'luu' |
    'tuchoi', ma, phienban?}, `noidung` "" – không sửa tin đề xuất tại chỗ (H08 chỉ ghi thêm). N-C4c-1: qua `_ghi_ket_mot`
    (đã có tin cùng `ma_dx` – vd. lần xem chen vào đã ghi bù – thì trả tin đó)."""
    return _ghi_ket_mot(d["hoithoai_id"], d["ma_dx"], ket, d.get("ma"), phienban, False, thumuc)


def bu_ket_dxk(ma_dx: str, thumuc=None, dau: dict | None = None) -> bool:
    """N-C4b-5 (CDA phiếu 18 mục 16.8 (2)): ghi bù tin kết quả từ tệp dấu `<ma_dx>.ket.json`. 01 giao dịch Bot (`BEGIN
    IMMEDIATE`): chưa có tin 'ket_dexuat_kynang' cùng `ma_dx` trong cuộc → ghi 01 tin (`phu` thêm `bu`: true) → COMMIT → xóa tệp
    dấu. Có rồi / cuộc đã xóa → chỉ xóa tệp dấu. 02 lần đọc song song → đúng 01 tin bù. Lỗi (khóa cơ sở dữ liệu…) → ghi log, giữ
    tệp dấu, trả False (không làm hỏng đường đọc). Trả True khi đã xử lý xong tệp dấu."""
    from maychu.hethong.mohinh import kynang
    dau = dau if dau is not None else kynang.doc_dau_ket(ma_dx, thumuc)
    if not dau or dau.get("ma_dx") != ma_dx or not dau.get("hoithoai_id"):
        return False
    try:   # N-C4c-1: cùng 01 hàm với đường ghi thường
        _ghi_ket_mot(dau["hoithoai_id"], ma_dx, dau["ket"], dau.get("ma"), dau.get("phienban"), True, thumuc)
    except Exception:  # noqa: BLE001
        log.warning("Chưa ghi bù được tin kết quả đề xuất kỹ năng – giữ tệp dấu, lần đọc sau thử lại", exc_info=True)
        return False
    kynang.xoa_dau_ket(ma_dx, thumuc)
    return True


def _bu_dau_cuoc(hoithoai_id: str, tin: list, thumuc=None, ket_them=()) -> bool:
    """Đề xuất trong cuộc chưa có tin kết quả mà có tệp dấu (cùng cuộc) → ghi bù. Trả True khi đã ghi bù ít nhất 01 tệp dấu."""
    from maychu.hethong.mohinh import kynang
    ket = {(t.get("phu") or {}).get("ma_dx") for t in tin if (t.get("phu") or {}).get("loai") == PHU_KET_DXK}
    ket |= {p.get("ma_dx") for p in ket_them}
    bu = False
    for t in tin:
        p = t.get("phu") or {}
        if t.get("vai") != "hethong" or p.get("loai") != PHU_DXK or not p.get("ma_dx") or p["ma_dx"] in ket:
            continue
        dau = kynang.doc_dau_ket(p["ma_dx"], thumuc)
        if dau is not None and dau.get("hoithoai_id") == hoithoai_id:
            bu = bu_ket_dxk(p["ma_dx"], thumuc, dau) or bu
    return bu


BUOC_TOIDA, BUOC_TEN_DAI = 20, 40   # T7-05 PD56 (CDA phiếu 23 mục 38.4 điểm 3): `phu.buoc.ten` ≤ 20 tên ≤ 40 ký tự


def _tom_buoc(lt, chen: list | None = None) -> dict:
    """T7-05 PD56: {buoc: {so, ten}, nguon_web} của nguồn AI đã trả lời – bước sau lần `lam_lai` cuối của sổ sự kiện lượt; 0 tham
    số (`buoc_ct` chỉ để hiện lúc chạy – CPO T705-CHU-KQ (2)). Không bước / không nguồn → không có khóa.
    0.12.1b M11 (QĐ820 B; CDA 6.23 C1, C5, C6): `nguon_kho` = đoạn gửi kèm (`chen`, giữ qua đổi tài khoản) + tài liệu nguồn đã
    trả lời tự đọc (`Nghe.kho`), ≤ 20, bỏ trùng – chỉ {id, vitri}, tên lấy lúc đọc tin."""
    ev = list(lt.su_kien)
    cuoi = max((i for i, e in enumerate(ev) if e.get("loai") == "lam_lai"), default=-1)
    ten = [str(e.get("ten") or "")[:BUOC_TEN_DAI] for e in ev[cuoi + 1:] if e.get("loai") == "buoc"]
    p = {"buoc": {"so": len(ten), "ten": ten[:BUOC_TOIDA]}} if ten else {}
    if lt.nghe is not None and lt.nghe.nguon:
        p["nguon_web"] = list(lt.nghe.nguon)
    nk = kho_chen.gop_nguon(chen, lt.nghe.kho if lt.nghe is not None else [])
    if nk:
        p["nguon_kho"] = nk
    if lt.nghe is not None and lt.nghe.tep:   # T124-10 (QĐ476; CDA J8): đường tệp bộ não đã đọc, ≤ 20
        p["nguon_tep"] = bonao_tep.gop_nguon(lt.nghe.tep)
    return p


def _ten_nguon_kho(cn, hoithoai_id: str, tin: list) -> None:
    """M11 (C1; CDA 6.27 M11-2): thêm `ten` cho mục `phu.nguon_kho` của các tin – tên từ `tailieu_gan` (kho) thuộc project HIỆN
    TẠI của cuộc, project của chủ cuộc; tài liệu đã gỡ vẫn ra tên. Mục không ra tên (project khác, mã lạ) bị bỏ – không hiện mã
    thay tên. Không đổi dữ liệu đã lưu (thay `phu` của bản trả ra)."""
    ds = [t for t in tin if isinstance(t.get("phu"), dict) and "nguon_kho" in t["phu"]]
    if not ds:
        return
    from maychu.dulieu import kho
    ma = sorted({x["id"] for t in ds for x in kho_chen.gop_nguon(t["phu"].get("nguon_kho") or [])})
    ten: dict = {}
    for i in range(0, len(ma), 500):
        phan = ma[i:i + 500]
        ten.update(cn.execute("SELECT t.id, t.mota FROM tailieu_gan t JOIN hoithoai h ON h.nhom_id = t.nhom_id JOIN nhom_trochuyen n"
                              " ON n.id = t.nhom_id WHERE h.id = ? AND n.nguoidung_id = h.nguoidung_id AND t.loai = ? AND t.id IN"
                              f" ({','.join('?' for _ in phan)})", (hoithoai_id, kho.LOAI, *phan)).fetchall())
    for t in ds:
        moi = [{**x, "ten": ten[x["id"]]} for x in kho_chen.gop_nguon(t["phu"].get("nguon_kho") or []) if ten.get(x["id"])]
        p = {k: v for k, v in t["phu"].items() if k != "nguon_kho"}
        if moi:
            p["nguon_kho"] = moi
        t["phu"] = p


def _tra_loi(kq: dict, hoithoai_id: str, tin_hoi_id: str, thumuc=None, nguoidung_id: str | None = None,
             luot_goc: str | None = None, co_tep: bool = False, web_cu: bool = False, phu_buoc: dict | None = None) -> dict:
    """`luot_goc` (P19 PD83, C4): lượt chạy tiếp sau khi bấm duyệt – tin AI ghi `tep_json` = tệp đã được cho phép ghi / sửa
    trong chuỗi lượt (tên TƯƠNG ĐỐI + cỡ + băm SHA-256) và `phu` {luot_goc} để A36 / A37 tìm thư mục lượt."""
    tep_ai = _tep_da_cho(luot_goc, thumuc) if luot_goc and "loi" not in kq else None
    cn = ketnoi.mo("Bot", thumuc)
    try:
        if kq.get("chan_congcu"):   # PD35 (CDA SOAT-P9-MA-KQ C1): đúng câu QĐ700, không lý do nguồn / gợi ý Mô hình AI
            return _ghi_tin(cn, hoithoai_id, "hethong", kq["loi"], trangthai="loi", tra_loi_cho=tin_hoi_id)
        if kq.get("qua_dai"):   # P13 L-C3a-1: N39 đủ ý (lý do + cách xử lý) – không nối lý do máy, khuôn tin lượt hỏng giữ
            return _ghi_tin(cn, hoithoai_id, "hethong", kq["loi"], trangthai="loi", tra_loi_cho=tin_hoi_id)
        if kq.get("rong"):   # 0.11.0 T9-01 PD66: chữ QĐ568 (11) đủ ý (đã hỏi lại + cách xử lý) – như qua_dai, không nối lý do
            return _ghi_tin(cn, hoithoai_id, "hethong", kq["loi"], trangthai="loi", tra_loi_cho=tin_hoi_id)
        if "loi" in kq:
            ly = "; ".join(f"{b['nguon']}: {b['lydo']}" for b in kq["bo_qua"])
            return _ghi_tin(cn, hoithoai_id, "hethong", kq["loi"] + (f" ({ly})" if ly else "") + ". Mở mục Mô hình AI để kiểm nguồn AI.",
                            trangthai="loi", tra_loi_cho=tin_hoi_id)
        chu, xungho = _hoc_xungho(kq["chu"], nguoidung_id, thumuc)   # PD08: bỏ khối ẩn TRƯỚC khi lưu tin
        boc = _boc_kynang(chu, kq.get("chu_du"))   # P21 PD100: cắt khối kỹ năng TRƯỚC khi ghi H08 + chỉ mục tìm chữ
        chu, chon = _tach_chon_nhanh(boc[0])   # T7-03 PD58: khối nút chọn nhanh không vào H08 / chỉ mục / lịch sử gửi AI
        if kq.get("anh_bo"):
            chu = chu.rstrip() + "\n\n" + kq["anh_bo"]
        phu = {"luot_goc": luot_goc} if tep_ai else {}
        if chon:
            phu["chon_nhanh"] = chon   # CDA 38.4 điểm 2: lựa chọn ở `phu_json` của chính tin AI – tải lại cuộc vẫn có
        bo = _bo_luot(kq.get("lichsu"))
        if bo:
            phu["bo_luot"] = bo
        phu.update(phu_buoc or {})   # T7-05 PD56: số bước + tên bước + nguồn web – tải lại cuộc vẫn thấy
        if kq.get("tocdo") in ("nhanh", "chuan"):
            phu["tocdo"] = kq["tocdo"]   # T8-06 (CDA 46.3): vắng khi tắt – không thêm dữ liệu thừa vào mọi tin
        tl = _ghi_tin(cn, hoithoai_id, "ai", chu, kq["nhatky_ai_id"], trangthai="xong", tra_loi_cho=tin_hoi_id,
                      **({"tep": tep_ai} if tep_ai else {}), **({"phu": phu} if phu else {}))
        if tep_ai:
            tepcuoc.giu(hoithoai_id, tl["id"], "ai", tep_ai, luot_goc, thumuc)
        _ten_nguon_kho(cn, hoithoai_id, [tl])   # M11: tin trả về trang ngay sau lượt có tên tài liệu (không lưu tên)
        if boc[1] is not None or boc[2]:   # P21 PD104: 01 tin hệ thống / lượt; `_tra_loi` trả thêm `tin_them`
            tin_them = _ghi_tin_dxk(cn, hoithoai_id, tin_hoi_id, tl["id"], boc, kq, nguoidung_id, co_tep, thumuc,
                                    web_cu)
            if tin_them is not None:
                _trangthai_dxk([tin_them], thumuc, hoithoai_id=hoithoai_id)   # T4-08 PD112: giao diện vẽ thẻ ngay sau lượt (trạng thái chờ + hạn) như khi đọc cuộc
                tl["tin_them"] = tin_them
        if xungho:
            tl["xungho"] = xungho   # giao diện đổi chữ theo cách xưng vừa học (PD09)
        tl["nguon"], tl["nguon_id"] = kq["nguon"], kq.get("nguon_id")   # Z10a: giao diện đặt chữ theo mã nguồn
        tl["mohinh_id"], tl["mohinh"], tl["ghim_hong"] = kq.get("mohinh_id"), kq.get("mohinh"), kq.get("ghim_hong")
        tl["md_hong"] = kq.get("md_hong")   # Y36c: lượt thường đã sang hãng khác vì mô hình mặc định hết hạn mức
        tl["mohinh_bao"] = kq.get("mohinh_bao")   # Y31c S4: mô hình công cụ báo về
        tl["ghim_khoa"] = kq.get("ghim_khoa")     # 0.7.6: khóa ghim chuẩn, giao diện lưu lại thay dạng cũ
        tl["chay_tk"], tl["du_phong"] = kq.get("chay_tk"), kq.get("du_phong")   # QĐ189: chỉ hiện khi rê chuột
        return tl
    finally:
        cn.close()


def _bo_luot(ls: dict | None) -> dict | None:
    """P13 T3-06 (QĐ725 (3); chữ N10 / N11): nguồn vừa trả lời đã bỏ lượt cũ ở trần an toàn → {den_luot, ly_do, loai} cho
    dòng báo trên tin AI. 'tat_nen' (N10, nút Bật lại tự tóm) chỉ khi cờ BẬT + cuộc tắt tự tóm + nguồn mở lại được gốc –
    bật lại thì lượt sau tóm được; còn lại 'tran' (N11: cờ TẮT, nguồn không công cụ, tóm chưa được)."""
    if not ls or not ls.get("bo_den_luot"):
        return None
    tat = lichsu.NEN_BAT and not ls.get("cuoc_nen") and bool(ls.get("co_congcu"))
    return {"den_luot": int(ls["bo_den_luot"]), "ly_do": "tat_nen" if tat else "tran", "loai": ls.get("loai")}


def _ghi_lichsu(lt, ls: dict, thumuc) -> dict:
    """P13 T3-04 (CDA PTD-23 mục 3 chốt chặn (3), mục 10 (6)): cờ BẬT + cuộc bật nén + có tin cũ → ghi tệp gốc
    `<thư mục lượt>/_lichsu/hoithoai.md` (nguyên văn mọi lượt TRƯỚC câu hỏi, chỉ tin của cuộc này – gói `lichsu.doc_goi`).
    Ghi lỗi → lượt này không nén (`nen` False: không bản tóm, không câu dặn mở tệp không có) – lượt vẫn chạy."""
    if not (lichsu.NEN_BAT and ls.get("nen") and ls.get("tin")):
        return ls
    try:
        lichsu.ghi_tep_goc(loidan.thumuc_luot(lt.id, thumuc), ls)
    except Exception:  # noqa: BLE001
        log.warning("Chưa ghi được tệp gốc lịch sử – lượt này không dùng bản tóm", exc_info=True)
        return {**ls, "nen": False}
    return ls


def _truoc_luot(lt, hoi: dict, cau: str, ls: dict, mohinh_id, thumuc) -> tuple[str, dict]:
    """P13 T3-02: cờ BẬT + cuộc bật nén → phần chưa nén > 2N theo nguồn dự kiến thì tóm đồng bộ trước lượt (rồi dựng lại câu
    thận trọng). Lỗi ở bước này không làm hỏng lượt (giữ gói cũ – trần an toàn)."""
    if not (lichsu.NEN_BAT and ls.get("nen")):
        return cau, ls
    try:
        moi = lichsu.truoc_luot(ls, lt.hoithoai_id, congai.lichsu_du_kien(mohinh_id, thumuc), thumuc, hoi.get("id"))
    except Exception:  # noqa: BLE001
        log.warning("Chưa xét tóm trước lượt", exc_info=True)
        return cau, ls
    if moi is ls:
        return cau, ls
    return lichsu.dung_lichsu(moi, None, {"cua_so": lichsu.CUA_SO_THIEU}, False)["chu"], moi


def _chay_luot(lt, hoi: dict, cau: str, mohinh_id, thumuc, ds_tep: list | None = None, tiep: dict | None = None,
               ls: dict | None = None, kem_bonao: str | None = None, mk_nen: dict | None = None) -> None:
    """Luồng nền của 01 lượt. Ghi tin đúng 01 lần (CDA (3)), rồi mới đóng G02 (CDA (4)), rồi rời sổ (S1).
    `tiep` (P19 PD81): lượt chạy tiếp sau khi bấm duyệt {luot_goc, nguon_id, ma_phien, nguon_cu}.
    `ls` (P13 T3-01): gói lịch sử thuần – `truoc_luot` → gọi `congai.goi` kèm `lichsu` → `sau_luot` (lượt chạy tiếp: không mang)."""
    tok = congai._NGHE.set(lt.nghe) if lt.nghe is not None else None
    nk: list = []   # M11 (C1): {id, vitri} của đoạn kho gửi kèm lượt này
    try:
        try:
            tep_goi = None
            if ds_tep:   # PD18–PD20; T128-07: giờ nạp, người nạp của tệp từng nạp ở Cổng nạp
                from maychu.hethong import congnap
                nap = congnap.thong_tin_nap([t["ma_tep"] for t in ds_tep], lt.nguoidung_id, thumuc)
                tep_goi = _chuan_bi_tep(ds_tep, loidan.thumuc_luot(lt.id, thumuc), nap, mk_nen, hoi.get("noidung") or "")
                tepcuoc.giu(lt.hoithoai_id, hoi["id"], "nguoi", ds_tep, lt.id, thumuc)   # thêm bản chữ, mục đã giải nén
                for x in tep_goi.pop("nho"):
                    teptruoc.ghi_nho(lt.hoithoai_id, hoi["id"], loidan.thumuc_luot(lt.id, thumuc), *x, thumuc)
            tep_cu = None
            if not tiep:   # KT-01210-10 (QĐ1106): AI vẫn đọc được tệp ở các lượt trước; chạy tiếp thì tệp đã ở thư mục lượt gốc
                try:
                    tep_cu = teptruoc.dat(lt.hoithoai_id, hoi, loidan.thumuc_luot(lt.id, thumuc), {t["ma_tep"] for t in ds_tep or ()}, thumuc)
                except Exception:  # noqa: BLE001
                    log.warning("Chưa đặt được tệp của các lượt trước", exc_info=True)
                tep_goi = teptruoc.gop(tep_goi, tep_cu)
            co_cu = bool(tep_cu and tep_cu["doc"])
            them = {"luot_goc": tiep["luot_goc"], "nguon_tiep": tiep["nguon_id"], "ma_phien": tiep["ma_phien"],
                    "mohinh_tiep": tiep.get("mohinh")} if tiep else {}
            if ls is not None and not tiep:
                ls = _ghi_lichsu(lt, ls, thumuc)   # T3-04: tệp gốc TRƯỚC khi tóm (không có gốc → lượt này không nén)
                cau, ls = _truoc_luot(lt, hoi, cau, ls, mohinh_id, thumuc)
                them["lichsu"] = ls
            if not tiep:
                them["muc_cuoc"] = _muc_cuoc(lt.hoithoai_id, thumuc)   # P13 T3-07 PD44: cuộc đã chọn mức thì giữ
            them["nhanh"] = _nhanh_cuoc(lt.hoithoai_id, thumuc)   # T8-06 (QĐ457 theo cuộc): đọc H07 lúc chạy lượt
            if not tiep:   # T121b-02 (QĐ479, QĐ543 K2): tối đa 06 đoạn kho của project cuộc, tìm theo câu hỏi mới
                them["kho"] = kho_chen.khoi(lt.hoithoai_id, lt.nguoidung_id, hoi.get("noidung") or "", thumuc, nguon_ra=nk)
                them["kho_pv"] = kho_congcu.pham_vi(lt.hoithoai_id, lt.nguoidung_id, thumuc)   # T121b-07: 02 công cụ Codex
                them["bonao_pv"] = bonao_tep.pham_vi(lt.hoithoai_id, lt.nguoidung_id, thumuc)   # T124-10: tệp bộ não
                # T123-04 (QĐ827): khung bộ não riêng, ≤ 06 mục của bộ não cuộc, chọn theo câu hỏi mới
                them["bonao"] = bonao_chen.khoi(lt.hoithoai_id, lt.nguoidung_id, hoi.get("noidung") or "", lt.id, thumuc)
                if kem_bonao:   # T124-13: khối ẩn Nhờ AI – cùng khung bộ não, cộng độ dài như khung bộ não
                    them["bonao"] = "\n\n".join(x for x in (kem_bonao, them["bonao"]) if x)
                # T124-12 (QĐ841, QĐ196): hướng dẫn + danh sách tài liệu / link của thư mục cuộc – mọi lượt
                them["khung_thumuc"] = khungthumuc.khoi(lt.hoithoai_id, lt.nguoidung_id, thumuc)
            kq = congai.goi(cau, thumuc=thumuc, loai_viec="trochuyen", nguoi_id=hoso.ma_a18(lt.nguoidung_id, thumuc),
                            ma_luot=lt.id, tep=tep_goi, cau_kn=hoi.get("noidung") or "", **them,   # PD34: chọn kỹ năng theo chữ người dùng gõ, chỉ gửi tệp thì trống (KT-01210-09); P19 PD81
                            hoithoai_id=lt.hoithoai_id, mohinh_id=mohinh_id)   # PD35: nguồn chuông   # CDA (1): không viecnen_id; PD10, PD11
        except congai.DaDung as e:   # nền TC46: ghi phần chữ đã có
            cn = ketnoi.mo("Bot", thumuc)
            try:
                tl = _ghi_tin(cn, lt.hoithoai_id, "ai",   # PD08: lượt dừng giữa chừng không ghi hồ sơ; P21 PD100 (f):
                              _tach_chon_nhanh(_tach_khoi_kynang(_tach_khoi_xungho(lt.nghe.chu_da_co() if lt.nghe else "")[0])[0])[0],   # khối dở
                              trangthai="dung", tra_loi_cho=hoi["id"],   # bị cắt, 0 đề xuất, 0 tin báo (CDA 16.1 (3))
                              **({"phu": pb} if (pb := _tom_buoc(lt, nk)) else {}))   # T7-05 PD56: số bước đã chạy tới lúc dừng
                _ten_nguon_kho(cn, lt.hoithoai_id, [tl])   # M11
            finally:
                cn.close()
            chan = isinstance(e, congai.ChanCongCu)   # PD35: máy chủ dừng vì công cụ lạ – F04 chặn đã ghi ở `congai`
            # CDA SOAT-P9-MA-KQ C2: máy chủ dừng vì an toàn → G02 'hong' + câu QĐ700 ('huy' chỉ khi người dùng bấm Dừng)
            luot.dong_g02(lt.id, "hong" if chan else "huy", str(e) if chan else None, thumuc=thumuc)
            if not chan:
                from maychu.hethong import nhatky
                nhatky.ghi(luot.LOAI, "dung_luot", "dừng 01 lượt trò chuyện", nguoi_id=lt.nguoidung_id, thumuc=thumuc)
            lt.ket_qua = {"hoithoai_id": lt.hoithoai_id, "hoi": hoi, "tra_loi": tl}
            hangcho.dung_het(lt.hoithoai_id, hangcho.BAO_LOI if chan else hangcho.BAO_DUNG)   # T8-04 (CDA 50 (5)): giữ, không tự chạy
            lt.phat("dung", tra_loi=tl, **({"ly_do": str(e)} if chan else {}))
            return
        if tep_goi and tep_goi["anh"] and kq.get("loai_nguon") not in (None, "goi_claude"):   # T128-10: không im lặng bỏ ảnh
            kq["anh_bo"] = _cau_anh_bo(tep_goi["anh"])
        luot_goc = (tiep or {}).get("luot_goc")
        co_tep = bool(ds_tep) or co_cu or (tiep or {}).get("co_tep") is True   # P21 N-C4a-2: có tệp đính kèm trong chuỗi lượt
        web_cu = (tiep or {}).get("tra_web") is True                   # P21 N-C4a-2: lượt trước của chuỗi đã tra web
        if "loi" not in kq and kq.get("cho_duyet"):   # P19 PD80: AI xin ghi / sửa tệp → tin xin duyệt, lượt xong
            tl, tin_ai = _ghi_xin_duyet(lt, hoi, kq, thumuc, luot_goc or lt.id,
                                        bool(ds_tep) or co_cu or (tiep or {}).get("nguon_cu") is True, co_tep, web_cu)
            luot.dong_g02(lt.id, "xong", None, thumuc)
            lt.ket_qua = {"hoithoai_id": lt.hoithoai_id, "hoi": hoi, "tra_loi": tl, "tin_ai": tin_ai}
            lt.phat("xong", tra_loi=tl, **({"tin_ai": tin_ai} if tin_ai else {}))   # C2: không thêm loại sự kiện
            return
        tl = _tra_loi(kq, lt.hoithoai_id, hoi["id"], thumuc, lt.nguoidung_id, luot_goc,
                      co_tep=co_tep, web_cu=web_cu,   # P21 PD105 (b): lượt có tệp đính kèm / chuỗi đã tra web
                      phu_buoc=_tom_buoc(lt, nk))     # T7-05 PD56; M11: + nguồn kho
        ly_g02 = (kq["loi"] if kq.get("chan_congcu") else "không nguồn AI nào trả lời") if "loi" in kq else None   # C1
        luot.dong_g02(lt.id, "hong" if "loi" in kq else "xong", ly_g02, thumuc)
        if "loi" not in kq and kq.get("lichsu"):   # P13 T3-02: tóm nền sau lượt (cờ BẬT, nguồn có công cụ, > N)
            try:
                lichsu.sau_luot(lt.hoithoai_id, kq["lichsu"], thumuc)
            except Exception:  # noqa: BLE001
                log.warning("Chưa mở được việc tóm nền", exc_info=True)
        lt.ket_qua = {"hoithoai_id": lt.hoithoai_id, "hoi": hoi, "tra_loi": tl}
        # T8-04 (PD62; CDA 46.4 điểm 3, 50 (4) + 50.1 điểm 4): lượt xong không lỗi → rời sổ, mở lượt cho câu "chờ" đầu (khóa
        # theo cuộc), rồi mới phát `xong` kèm `luot_tiep: {cho_id, luot_id}` – lượt kế đã vào sổ khi trang nhận tin. Lượt lỗi:
        # câu "chờ" chuyển "đã dừng" (50 (5)), không tự chạy.
        tiep = None
        if "loi" in kq:
            hangcho.dung_het(lt.hoithoai_id, hangcho.BAO_LOI)
        else:
            luot.roi_so(lt)   # rời sổ trước để cuộc mở được lượt kế; `roi_so` lần 02 ở finally vô hại (CDA 50.1 điểm 4)
            tiep = _mo_cau_cho(lt.hoithoai_id, thumuc)
        lt.phat("xong", tra_loi=tl, **({"luot_tiep": tiep} if tiep else {}))
    except BaseException as e:  # noqa: BLE001 - lỗi không lường trước: đóng G02, báo trang tải lại cuộc
        lt.loi_ngoai = e
        try:
            luot.dong_g02(lt.id, "hong", "lỗi khi chạy lượt", thumuc)
        except Exception:  # noqa: BLE001
            pass
        try:
            hangcho.dung_het(lt.hoithoai_id, hangcho.BAO_LOI)
        except Exception:  # noqa: BLE001
            pass
        lt.phat("loi")
    finally:
        if tok is not None:
            congai._NGHE.reset(tok)
        luot.roi_so(lt)   # S1: rời sổ SAU khi đã đóng G02


# ---------------- 0.11.0 P17 T8-04 – A26 hàng chờ gõ chen (PD62; CDA PTD-23 mục 46.4 + M3 A, M4 A, M5 A) ----------------
_KHOA_TIEP = threading.Lock()   # CDA 46.4 điểm 3: xét lượt đang chạy → lấy mục đầu → mở lượt là 01 bước (không 02 lượt cùng cuộc)


def xep_cho(hoithoai_id: str, nguoidung_id: str, noidung, tep_ids: list | None = None, thumuc=None) -> dict:
    """A26 `POST /trochuyen/{ma}/cho`: xếp câu gõ chen cuối hàng chờ của cuộc → {cho_id, vitri}. Cuộc không của người gọi /
    đã xóa → PermissionError (404); không chữ, không tệp → `hangcho.NoiDungRong` (400); tệp không còn ở chỗ chờ → ValueError (400, câu PD17);
    đủ 10 → `hangcho.HangChoDay` (409). 0 ghi H08 lúc xếp (điểm 5), 0 dòng F04 (điểm 7). Cuộc không còn lượt chạy (lượt vừa
    xong lúc trang gửi) → mở lượt cho mục đầu ngay, câu không nằm im trong hàng."""
    if not (isinstance(noidung, str) and noidung.strip()) and (noidung or not tep_ids):
        raise hangcho.NoiDungRong("noidung_rong")
    cn = ketnoi.mo("Bot", thumuc)
    try:
        if not _cua_dung(cn, hoithoai_id, nguoidung_id):
            raise PermissionError("Không có cuộc trò chuyện này")
    finally:
        cn.close()
    ds_tep = _tep_cho(nguoidung_id, tep_ids, thumuc)   # PD17: kiểm lúc xếp; tệp chuyển vào thư mục lượt khi mục chạy (bat_luot)
    from maychu.hethong import capnhat
    if luot.dang_chay_cua(hoithoai_id) is None and capnhat.dang_cho():   # QĐ347 H1: như gửi thẳng – 0 xếp, giữ chữ ở ô nhập
        raise ChoCapNhat(hoso.ghep_xungho(luot.CHU_CHO_CAPNHAT, hoso.cua_nguoidung(nguoidung_id, thumuc)))
    kq = hangcho.them(hoithoai_id, nguoidung_id, noidung, tep_ids, ds_tep[0]["ten"] if ds_tep else None)
    if luot.dang_chay_cua(hoithoai_id) is None:   # M5 A: mọi tin qua 01 cửa – chạy câu "chờ" đầu (có thể là câu cũ hơn)
        tiep = _mo_cau_cho(hoithoai_id, thumuc)
        if tiep is not None:
            kq["luot_tiep"] = tiep   # trang theo dõi lượt vừa mở (cùng dạng sự kiện `xong`, CDA 50 (4))
    return kq


def _mo_cau_cho(hoithoai_id: str, thumuc=None) -> dict | None:
    """Mở lượt cho câu "chờ" đầu tiên nếu cuộc không có lượt đang chạy (khóa theo cuộc – CDA 46.4 điểm 3). Mô hình / mức /
    nhanh đọc H07 lúc này (46.4 điểm 2 – qua `bat_luot`). Trả {cho_id, luot_id} hoặc None. Không ném lỗi (CDA 50.1 điểm 4):
    bị chen (`trung`) / chờ cập nhật / lỗi lạ → câu giữ "chờ" đúng chỗ; tệp đã dọn → câu đó + các câu "chờ" sau chuyển "đã dừng"
    (50 (3), 50.1 điểm 3); cuộc đã xóa → bỏ cả hàng."""
    with _KHOA_TIEP:
        if luot.dang_chay_cua(hoithoai_id) is not None:
            return None
        m = hangcho.lay_dau(hoithoai_id)
        if m is None:
            return None
        try:
            kq = bat_luot(hoithoai_id, m["nguoidung_id"], m["noidung"], thumuc, tep=m["tep_ids"] or None)
        except PermissionError:
            hangcho.bo_cuoc(hoithoai_id)
            return None
        except ChoCapNhat:
            hangcho.tra_lai_dau(hoithoai_id, m)
            return None
        except ValueError:   # `_tep_cho` (199, 207): tệp không còn ở chỗ chờ – 0 G02, 0 H08
            hangcho.tra_lai_dau(hoithoai_id, m, hangcho.BAO_MAT_TEP)
            hangcho.dung_het(hoithoai_id, hangcho.BAO_DUNG)   # câu sau có thể dựa vào câu lỗi: không chạy tiếp
            return None
        except Exception:  # noqa: BLE001 - lỗi mở lượt không làm mất câu, không làm hỏng lượt vừa xong
            log.warning("Chưa mở được lượt cho câu chờ", exc_info=True)
            hangcho.tra_lai_dau(hoithoai_id, m)
            return None
        if kq.get("trung"):   # cuộc vừa có lượt khác (tin gửi thẳng chen): câu giữ "chờ", chạy sau lượt đó
            hangcho.tra_lai_dau(hoithoai_id, m)
            return None
        return {"cho_id": m["cho_id"], "luot_id": kq["luot_id"]}


def gui(hoithoai_id: str | None, nguoidung_id: str, noidung: str, thumuc=None, mohinh_id: str | None = None,
        tep: list | None = None, muc: str | None = None, nhanh: bool = False, mk_nen: dict | None = None) -> dict:
    """Đường đồng bộ (không người nghe): mở lượt rồi chờ xong, trả {hoithoai_id, hoi, tra_loi} như trước N0.
    `mohinh_id`: mô hình anh ghim cho cuộc này (GĐ 1 trình duyệt nhớ, gửi kèm mỗi tin; QĐ180). `tep`: PD17."""
    kq = bat_luot(hoithoai_id, nguoidung_id, noidung, thumuc, mohinh_id, nghe=False, tep=tep, muc=muc, nhanh=nhanh, mk_nen=mk_nen)
    lt = luot.lay(kq["luot_id"], nguoidung_id)
    if lt is None or kq.get("trung"):
        raise DangTraLoi(hoso.ghep_xungho("AI đang trả lời câu hỏi trước. {Gọi} gửi câu mới khi câu trả lời xong",   # QĐ358 (N2 câu 1)
                                          hoso.cua_nguoidung(nguoidung_id, thumuc)))   # không dấu chấm cuối; QĐ598 mẫu
    lt.luong.join()
    if lt.loi_ngoai is not None:
        raise lt.loi_ngoai
    return {**lt.ket_qua, "hoi": kq["hoi"]} if isinstance(lt.ket_qua, dict) and "hoi" in lt.ket_qua else lt.ket_qua   # T8-05: tin hỏi dạng A31


# ---------------- 0.11.0 P14 cụm ⑤a T5-01 (PD45, PD46; QĐ685 + Bổ sung; CDA phiếu 23 mục 16.1 (a), QA BDK-C5 (c), (d)) ----------------
TRANG_MAC_DINH, TRANG_TOI_THIEU = 21, 21   # Bổ sung QĐ685: 20 / lần + 01 dò (`số đang hiện + 1`); CPO N-C5a-2: lần đầu hiện 20.
#   KHÔNG trần trên (QA KT-0110-C5B-01; CDA phiếu 23 mục 20 K1; CPO KT-C5B-01-TL cách A): trần 500 + dòng dò làm con_nua luôn đúng → vòng gọi không dừng
TRANGTHAI_DS = ("dung", "luutru", "daxoa")
_GIAY = "CAST(strftime('%s', {}) AS INTEGER)"   # CDA 16.1 (a): so giờ bằng SỐ GIÂY (chuỗi có độ lệch), không so chuỗi
_CHUA_DOC = f"(h.doc_luc IS NULL OR {_GIAY.format('h.doc_luc')} < {_GIAY.format('h.cap_nhat_luc')})"
_COT_DS = ("id", "tieude", "cap_nhat_luc", "ghim_luc", "ghim_thutu", "chua_doc", "trangthai", "nhom_id", "luutru_luc", "xoa_luc", "nen")


def _dk_trangthai(trangthai: str) -> str:
    return "(h.trangthai IS NULL OR h.trangthai = 'dung')" if trangthai == "dung" else f"h.trangthai = '{trangthai}'"


def trang_danh_sach(nguoidung_id: str, gioihan: int = TRANG_MAC_DINH, trangthai: str = "dung", nhom: str | None = None,
                    thumuc=None) -> dict:
    """T5-01 (PD45): 01 trang danh sách cuộc của người dùng – lọc người / loại / trạng thái / thư mục TRONG câu SQL rồi mới
    `LIMIT gioihan`. `gioihan` = số muốn hiện + 01 dòng dò (Bổ sung QĐ685: `limit = số đang hiện + 1`;
    PD45: 21 → 20 cuộc + `con_nua`) → trả `gioihan - 1` cuộc, `con_nua` = có dòng dò. Mặc định 'dung' (bỏ 'luutru', 'daxoa'; 02 loại này chỉ đếm cho 02 hàng chân cột).
    Xếp: ghim (`ghim_thutu`, rồi ghim mới) → mới nhất; chưa đọc (`doc_luc` trống hoặc trước lần cập nhật cuối – so số giây)
    CHỈ đánh dấu `chua_doc`, không đẩy lên (CPO T50506-CHOT: đính chính PD45 theo bản vẽ QĐ448 TC_thumuc, TC_chuadoc);
    mục Đã xóa xếp theo `xoa_luc` mới nhất. Trả {hoithoai, con_nua, so_luutru, so_daxoa}."""
    if trangthai not in TRANGTHAI_DS:
        raise ValueError("Trạng thái không hợp lệ")
    gioihan = max(2, int(gioihan))
    dk, ts = ["h.nguoidung_id = ?", "h.loai = 'troly'", _dk_trangthai(trangthai)], [nguoidung_id]
    if nhom:
        dk.append("h.nhom_id = ?")
        ts.append(nhom)
    xep = (f"{_GIAY.format('h.xoa_luc')} DESC" if trangthai == "daxoa" else
           f"(h.ghim_luc IS NULL), (h.ghim_thutu IS NULL), h.ghim_thutu, {_GIAY.format('h.ghim_luc')} DESC, "
           f"{_GIAY.format('h.cap_nhat_luc')} DESC")
    cn = ketnoi.mo("Bot", thumuc)
    try:
        ds = [dict(zip(_COT_DS, r)) for r in cn.execute(
            f"SELECT h.id, h.tieude, h.cap_nhat_luc, h.ghim_luc, h.ghim_thutu, {_CHUA_DOC} AS chua_doc, h.trangthai, h.nhom_id,"
            f" h.luutru_luc, h.xoa_luc, h.tuychon_ghim_json FROM hoithoai h WHERE {' AND '.join(dk)} ORDER BY {xep}, h.rowid DESC LIMIT ?",
            (*ts, gioihan))]
        dem = dict(cn.execute("SELECT trangthai, COUNT(*) FROM hoithoai WHERE nguoidung_id = ? AND loai = 'troly'"
                              " AND trangthai IN ('luutru', 'daxoa') GROUP BY trangthai", (nguoidung_id,)).fetchall())
    finally:
        cn.close()
    for x in ds:
        x["chua_doc"] = bool(x["chua_doc"])
        x["trangthai"] = x["trangthai"] or "dung"
        tc = _doc_phu(x["nen"])   # T5-06: công tắc tự tóm của cuộc (N07 ở menu ⋯ dòng) – cùng luật `_nen_cuoc`, mặc định bật
        x["nen"] = not (isinstance(tc, dict) and tc.get("nen") is False)
    return {"hoithoai": ds[:gioihan - 1], "con_nua": len(ds) >= gioihan, "so_luutru": dem.get("luutru", 0),
            "so_daxoa": dem.get("daxoa", 0)}


def danh_sach(nguoidung_id: str, thumuc=None) -> list[dict]:
    """Tên cũ giữ (người gọi cũ, `ngay06/test_congai.py`): 100 cuộc đầu của `trang_danh_sach` (bỏ cuộc đã xóa)."""
    return trang_danh_sach(nguoidung_id, 101, thumuc=thumuc)["hoithoai"]


def _doc_phu(chu: str | None) -> dict | None:
    try:
        o = json.loads(chu) if chu else None
    except ValueError:
        return None
    return o if isinstance(o, dict) else None


TIN_MAC_DINH, TIN_TOI_DA = 30, 200   # T5-02 (PD48): 30 tin / lần


def xem(hoithoai_id: str, nguoidung_id: str, thumuc=None, truoc: str | None = None, gioihan: int = TIN_MAC_DINH) -> dict | None:
    """T5-02 (PD48; CDA 16.1 (b)): `gioihan` tin cuối (mặc định 30) + `con_cu`; `truoc` = MÃ TIN mốc – máy chủ tra (luc, rowid)
    của tin đó rồi lấy các tin (luc, rowid) đứng TRƯỚC, cùng thứ tự `ORDER BY luc, rowid` của lịch sử gửi AI (02 tin cùng giây
    không mất / lặp). Mốc không thuộc cuộc → ValueError (400). Trạng thái thẻ đề xuất kỹ năng tính trên TOÀN cuộc (tin kết quả
    có thể ở trang mới hơn). Cuộc 'daxoa' vẫn xem được (TẠM HC-02: chỉ đọc – giao diện ẩn ô nhập; gửi tin bị chặn ở `bat_luot`)."""
    gioihan = max(1, min(int(gioihan), TIN_TOI_DA))
    for lan in range(2):   # N-C4b-5: có tệp dấu kết quả chưa ghi bù → ghi bù (đã đóng kết nối đọc) rồi đọc lại 01 lần
        cn = ketnoi.mo("Bot", thumuc)
        try:
            if not _cua(cn, hoithoai_id, nguoidung_id):
                return None
            dk, ts = "", ()
            if truoc is not None:
                moc = cn.execute("SELECT luc, rowid FROM tinnhan WHERE id = ? AND hoithoai_id = ?", (truoc, hoithoai_id)).fetchone()
                if not moc:
                    raise ValueError("Không có tin mốc này trong cuộc trò chuyện")
                dk, ts = " AND (luc < ? OR (luc = ? AND rowid < ?))", (moc[0], moc[0], moc[1])
            ds = cn.execute("SELECT id, vai, noidung, nhatky_ai_id, luc, trangthai, phu_json, tep_json FROM tinnhan"
                            f" WHERE hoithoai_id = ?{dk} ORDER BY luc DESC, rowid DESC LIMIT ?",
                            (hoithoai_id, *ts, gioihan + 1)).fetchall()
            con_cu = len(ds) > gioihan
            song = [x[0] for x in cn.execute("SELECT id FROM chiase_lienket WHERE hoithoai_id = ? AND thuhoi_luc IS NULL",
                                             (hoithoai_id,))] if any(r[1] == "ai" and r[7] for r in ds) else []   # QĐ740 (CDA mục 35 NÊN): 01 lần
            tin = []
            cx = dict(cn.execute("SELECT tinnhan_id, bieutuong FROM tinnhan_camxuc WHERE nguoidung_id = ? AND tinnhan_id IN"
                                 " (SELECT id FROM tinnhan WHERE hoithoai_id = ?)", (nguoidung_id, hoithoai_id)))   # T7-03 A25
            gh = {x[0] for x in cn.execute(_SQL_GHIM.format(cot="d.tinnhan_id"), (hoithoai_id,))}   # T9-02 A12: 01 truy vấn / cuộc
            for r in reversed(ds[:gioihan]):
                t = dict(zip(("id", "vai", "noidung", "nhatky_ai_id", "luc", "trangthai"), r[:6]), phu=_doc_phu(r[6]))
                if r[1] == "ai":
                    t["camxuc"] = cx.get(r[0])   # cảm xúc của người xem (None = chưa đặt / đã bỏ)
                    t["ghim"] = r[0] in gh       # PD67: mọi tin `ai` có khóa `ghim` (CDA 62.4 (7))
                if r[1] == "ai" and r[7]:   # P19 PD83, PD85: tệp AI tạo (chip) – `con` = còn trên đĩa (R10 khi đã dọn)
                    t["tep"] = _tep_tin_ai(t["phu"], r[7], thumuc, tin_id=r[0], link_song=song, cuoc=hoithoai_id)
                elif r[1] == "nguoi" and r[7]:   # 0.11.0 P17 T8-05 (CDA PT-T805-TEPTIN (b)): thẻ tệp đã gửi (TC_teptin)
                    t["tep"] = _tep_tin_nguoi(r[7], hoithoai_id, r[0], thumuc)
                tin.append(t)
            _ten_nguon_kho(cn, hoithoai_id, tin)   # M11 (C1): tên tài liệu lấy lúc đọc
            ket = [p for p in (_doc_phu(r[0]) for r in cn.execute(   # tin kết quả Lưu / Từ chối của CẢ cuộc (không chỉ trang này)
                "SELECT phu_json FROM tinnhan WHERE hoithoai_id = ? AND vai = 'hethong' AND phu_json LIKE ?",
                (hoithoai_id, '%"loai": "' + PHU_KET_DXK + '"%'))) if isinstance(p, dict) and p.get("loai") == PHU_KET_DXK]
            td, tt, xoa_luc, nhom = cn.execute("SELECT tieude, trangthai, xoa_luc, nhom_id FROM hoithoai WHERE id = ?",
                                               (hoithoai_id,)).fetchone()
            nen = _nen_cuoc(cn, hoithoai_id)
            tc = tuychon(cn, hoithoai_id)   # 0.11.0 T8-02 A27: tùy chọn theo cuộc (H07)
        finally:
            cn.close()
        if lan or not _bu_dau_cuoc(hoithoai_id, tin, thumuc, ket):
            break
    _trangthai_dxk(tin, thumuc, ket, hoithoai_id=hoithoai_id)
    # P13 T3-06: `nen` = công tắc tự tóm của cuộc (mặc định bật); `nen_bat` = cờ toàn hệ thống (TẮT → giao diện ẩn công tắc,
    # không vẽ dòng "Đã tóm") – CPO CUM3-BOSUNG
    ld = luot.dang_chay_cua(hoithoai_id)
    return {"id": hoithoai_id, "tieude": td, "tinnhan": tin, "luot_dang": ld, "luot_dang_ms": luot.da_chay_ms(ld),   # T7-05 (CPO B)
            "nen": nen, "nen_bat": bool(lichsu.NEN_BAT), "con_cu": con_cu, "trangthai": tt or "dung", "xoa_luc": xoa_luc,
            "nhom_id": nhom,   # 0.12.1b T121b-06: chip "Tài liệu" của thư mục cuộc (QĐ818)
            "tuychon": tc, "hang_cho": [] if tt == "daxoa" else hangcho.ds(hoithoai_id),   # N-T804-1: cuộc Đã xóa 0 câu chờ
            "the_he": hangcho.THE_HE}   # T8-04 A26 (CDA 46.4)


def _trangthai_dxk(tin: list, thumuc=None, ket_them=(), hoithoai_id: str | None = None) -> None:
    """PD104 (T4-03; D7): trạng thái thẻ đề xuất kỹ năng tính KHI ĐỌC (H08 chỉ ghi thêm, không sửa `phu_json`) – thêm khóa `dxk`
    vào tin 'hethong' loại 'de_xuat_kynang': {trangthai: 'cho' (+ het_han) · 'da_luu' (+ phienban) · 'tu_choi' · 'het_han' ·
    'khoi_hong' (thiếu dấu đóng – K15) · 'khong_tep' (khối không phải kỹ năng – không có tệp)}. Kết quả Lưu / Từ chối = tin
    'ket_dexuat_kynang' ghi THÊM cùng `ma_dx`; không có kết quả thì xét tệp còn / `het_han`."""
    ket = {p["ma_dx"]: p for p in ket_them if p.get("ma_dx")}   # T5-02: tin kết quả của cả cuộc (trang khác)
    for t in tin:
        p = t.get("phu") or {}
        if t.get("vai") == "hethong" and p.get("loai") == PHU_KET_DXK and p.get("ma_dx"):
            ket[p["ma_dx"]] = p
    for t in tin:
        p = t.get("phu") or {}
        if t.get("vai") != "hethong" or p.get("loai") != PHU_DXK:
            continue
        ma_dx = p.get("ma_dx")
        if not ma_dx:
            t["dxk"] = {"trangthai": "khoi_hong" if p.get("bao") == BAO_THIEU_DONG else "khong_tep"}
            continue
        k = ket.get(ma_dx)
        if k is None:   # N-C4b-5: chưa ghi bù được (khóa cơ sở dữ liệu…) mà còn tệp dấu → trạng thái theo tệp dấu, không ra "hết hạn"
            try:
                from maychu.hethong.mohinh import kynang
                k = kynang.doc_dau_ket(ma_dx, thumuc)
            except Exception:  # noqa: BLE001
                k = None
        if k is not None:
            t["dxk"] = ({"trangthai": "da_luu", "phienban": k.get("phienban")} if k.get("ket") == "luu"   # KT-C4C-01: từ chối
                        else {"trangthai": "tu_choi", **({"phienban": k["phienban"]} if k.get("phienban") is not None else {})})
            continue
        try:
            from maychu.hethong.mohinh import kynang
            d = kynang.doc_dx_kynang(ma_dx, thumuc)
        except Exception:  # noqa: BLE001
            d = None
        if d and not d.get("qua_han"):
            t["dxk"] = {"trangthai": "cho", "het_han": d.get("het_han")}
            continue
        k = _ket_dxk_moi(ma_dx, hoithoai_id, thumuc)   # GitHub 4211e3a: luồng khác ghi bù + COMMIT + xóa tệp dấu SAU ảnh chụp tin của lượt đọc
        t["dxk"] = ({"trangthai": "da_luu", "phienban": k.get("phienban")} if k and k.get("ket") == "luu"
                    else {"trangthai": "tu_choi", **({"phienban": k["phienban"]} if k.get("phienban") is not None else {})} if k
                    else {"trangthai": "het_han"})


def _ket_dxk_moi(ma_dx: str, hoithoai_id: str | None, thumuc=None) -> dict | None:
    """Đọc MỚI từ Bot tin 'ket_dexuat_kynang' của `ma_dx` TRONG cuộc của thẻ – chỉ ở nhánh sắp trả "het_han" (0 tin kết quả trong
    ảnh chụp, 0 tệp dấu): `bu_ket_dxk` COMMIT tin trước rồi mới xóa tệp dấu, nên mất tệp dấu thì tin kết quả đã có trong Bot.
    CDA N-NC4B5-1: lọc `hoithoai_id` (chỉ mục tinnhan_cuoc, như `_ghi_ket_mot`); không biết cuộc → không đọc (0 quét cả bảng)."""
    if not hoithoai_id:
        return None
    try:
        cn = ketnoi.mo("Bot", thumuc)
        try:
            for (pj,) in cn.execute("SELECT phu_json FROM tinnhan WHERE hoithoai_id = ? AND vai = 'hethong' AND phu_json LIKE ?",
                                    (hoithoai_id, '%"loai": "' + PHU_KET_DXK + '"%')):
                p = _doc_phu(pj)
                if isinstance(p, dict) and p.get("loai") == PHU_KET_DXK and p.get("ma_dx") == ma_dx:
                    return p
        finally:
            cn.close()
    except Exception:  # noqa: BLE001 – đường đọc không hỏng vì truy vấn phụ
        return None
    return None


def _nen_cuoc(cn, hoithoai_id: str) -> bool:
    """H07 `tuychon_ghim_json` khóa `nen` khác false (cùng luật `lichsu.doc_goi`, không đọc tin)."""
    r = cn.execute("SELECT tuychon_ghim_json FROM hoithoai WHERE id = ?", (hoithoai_id,)).fetchone()
    try:
        tc = json.loads(r[0]) if r and r[0] else {}
    except ValueError:
        tc = {}
    return not (isinstance(tc, dict) and tc.get("nen") is False)


KHOA_MUC = "muc_suynghi"   # PD62 (CDA PTD-23 mục 46.2; 0.11.0 T8-02 bỏ chữ tạm): khóa mức suy nghĩ cuộc đã chọn trong H07 `tuychon_ghim_json` – A27 ghi


def _muc_cuoc(hoithoai_id: str | None, thumuc=None) -> str | None:
    """P13 T3-07 PD44: mức suy nghĩ cuộc đã chọn (H07 `tuychon_ghim_json` khóa `KHOA_MUC`, chuỗi) – chưa chọn / lỗi → None."""
    if not hoithoai_id:
        return None
    try:
        cn = ketnoi.mo("Bot", thumuc)
        try:
            r = cn.execute("SELECT tuychon_ghim_json FROM hoithoai WHERE id = ?", (hoithoai_id,)).fetchone()
        finally:
            cn.close()
        tc = json.loads(r[0]) if r and r[0] else {}
    except (ValueError, OSError, sqlite3.Error):
        return None
    v = tc.get(KHOA_MUC) if isinstance(tc, dict) else None
    return v if isinstance(v, str) and v else None


def _nhanh_cuoc(hoithoai_id: str | None, thumuc=None) -> bool:
    """T8-06: Trả lời nhanh của cuộc (H07 `tuychon_ghim_json` khóa `KHOA_NHANH` = true) – vắng / lỗi đọc → False (QĐ453 mặc định tắt)."""
    if not hoithoai_id:
        return False
    try:
        cn = ketnoi.mo("Bot", thumuc)
        try:
            r = cn.execute("SELECT tuychon_ghim_json FROM hoithoai WHERE id = ?", (hoithoai_id,)).fetchone()
        finally:
            cn.close()
        tc = json.loads(r[0]) if r and r[0] else {}
    except (ValueError, OSError, sqlite3.Error):
        return False
    return isinstance(tc, dict) and tc.get(KHOA_NHANH) is True


def _cuoc_cua(cn, hoithoai_id: str, nguoidung_id: str) -> None:
    """T3-06: cuộc không có HOẶC không phải người trong cuộc → LookupError (404, mã + câu y như GET /trochuyen/{ma} – CPO
    N-T306-1, tiền lệ T2-07 (c): người ngoài không biết được cuộc có hay không)."""
    r = cn.execute("SELECT nguoidung_id FROM hoithoai WHERE id = ? AND loai = 'troly'", (hoithoai_id,)).fetchone()
    if not r or r[0] != nguoidung_id:
        raise LookupError("khong_co")


def ban_tom(hoithoai_id: str, nguoidung_id: str, thumuc=None) -> dict:
    """P13 T3-06 – "Xem bản tóm": bản tóm đang dùng của cuộc, tách 06 mục (`lichsu.ban_tom`). Chỉ người trong cuộc."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        _cuoc_cua(cn, hoithoai_id, nguoidung_id)
        return lichsu.ban_tom(cn, hoithoai_id)
    finally:
        cn.close()


def dat_nen(hoithoai_id: str, nguoidung_id: str, bat: bool, thumuc=None) -> dict:
    """P13 T3-06 – công tắc "Tự tóm hội thoại dài" (H07 `tuychon_ghim_json` khóa `nen`). Chỉ người trong cuộc."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        _cuoc_cua(cn, hoithoai_id, nguoidung_id)
        return {"hoithoai_id": hoithoai_id, "nen": lichsu.dat_nen(cn, hoithoai_id, bat)}
    finally:
        cn.close()


# ---------------- 0.11.0 P17 T8-02: A27 tùy chọn theo cuộc (PD62; QĐ449, QĐ453, QĐ457; CDA PTD-23 mục 46.2, M1 A) ----------------
KHOA_NHANH = "nhanh"   # QĐ453, QĐ457: Trả lời nhanh theo cuộc (bool); vắng = tắt – cuộc mới luôn tắt
KHOA_TC = ("mohinh_id", "muc", "nhanh")   # khóa thân A27; khóa vắng = giữ nguyên, null = bỏ chọn
MUC_HOP_LE = frozenset(congai.MUC_CLAUDE) | frozenset(congai.MUC_CODEX)   # QĐ441: mức Claude ∪ Codex ("none" không dùng)
CHU_TC_SAI = "Tùy chọn không hợp lệ"   # TẠM (bảng CHU) – trang không gửi thân sai, câu chỉ hiện khi gọi đường thẳng
CHU_MUC_SAI = "Mức suy nghĩ không hợp lệ"   # TẠM (bảng CHU) – như trên
CHU_MH_SAI = "Mô hình này không còn dùng được. Chọn mô hình khác."   # P17-13 cột A gom chữ 0.11.0 (QĐ781); cùng câu với `danhmuc_mohinh.dat_macdinh`


class TuyChonSai(ValueError):
    """A27 400: `ma` = mã lỗi hợp đồng (mohinh_khong_hop_le · muc_khong_hop_le · khoa_khong_hop_le)."""

    def __init__(self, ma: str, chu: str):
        super().__init__(chu)
        self.ma = ma


def _mohinh_dung(gia_tri, thumuc=None) -> str:
    """Khóa "loại|mã" của 01 mô hình đang bật (cùng luật `danhmuc_mohinh.dat_macdinh` nhánh `khoa`): nguồn cùng loại đang
    dùng có dòng G08 đang dùng của mã đó. Dạng cũ (id G08 của 0.7.5) đổi sang khóa. Không đạt → TuyChonSai."""
    from maychu.hethong.mohinh import dangnhap_goi, danhmuc_mohinh as dm
    k = dm.chuan_khoa(gia_tri, thumuc) if isinstance(gia_tri, str) else None
    if k:
        loai, ma = dm.tach_khoa(k)
        cn = ketnoi.mo("Viecnen", thumuc)
        try:
            cung = [d for d in dm._nguon_dung(cn) if dangnhap_goi.loai_nguon(d) == loai]
        finally:
            cn.close()
        if ma and any(dm.dong_cua(d["id"], ma, thumuc) for d in cung):
            return k
    raise TuyChonSai("mohinh_khong_hop_le", CHU_MH_SAI)


def _doc_tc(cn, hoithoai_id: str) -> tuple[str | None, dict]:
    """(H07 `mohinh_ghim`, H07 `tuychon_ghim_json` dạng dict – hỏng / trống = {})."""
    r = cn.execute("SELECT mohinh_ghim, tuychon_ghim_json FROM hoithoai WHERE id = ?", (hoithoai_id,)).fetchone()
    try:
        tc = json.loads(r[1]) if r and r[1] else {}
    except ValueError:
        tc = {}
    return (r[0] if r and r[0] else None), (tc if isinstance(tc, dict) else {})


def _tuychon_ra(mh: str | None, tc: dict) -> dict:
    """Dạng trả A27 / `xem`: {mohinh_id, muc, nhanh}; giá trị hỏng → mặc định (None, None, False)."""
    m = tc.get(KHOA_MUC)
    return {"mohinh_id": mh, "muc": m if isinstance(m, str) and m in MUC_HOP_LE else None, "nhanh": tc.get(KHOA_NHANH) is True}


def _ghim_cuoc(cn, hoithoai_id: str) -> str | None:
    """M1 A (CDA PTD-23 mục 46.2): mô hình ghim của cuộc = H07 `mohinh_ghim` – nguồn duy nhất khi chạy lượt."""
    r = cn.execute("SELECT mohinh_ghim FROM hoithoai WHERE id = ?", (hoithoai_id,)).fetchone()
    return r[0] if r and r[0] else None


def _ghim_moi(mohinh_id: str | None, thumuc=None) -> str | None:
    """Tin đầu của cuộc mới: ghim gửi kèm → khóa "loại|mã" ghi vào H07 lúc INSERT (dạng cũ đổi sang khóa). Không đổi được →
    giữ nguyên giá trị (lượt chạy báo `ghim_hong` như trước, không chặn tin đầu)."""
    if not mohinh_id:
        return None
    try:
        from maychu.hethong.mohinh import danhmuc_mohinh as dm
        return dm.chuan_khoa(mohinh_id, thumuc) or mohinh_id
    except (OSError, sqlite3.Error):
        return mohinh_id


def tuychon(cn, hoithoai_id: str) -> dict:
    return _tuychon_ra(*_doc_tc(cn, hoithoai_id))


def dat_tuychon(hoithoai_id: str, nguoidung_id: str, than, thumuc=None) -> dict:
    """A27 – mô hình / mức suy nghĩ / Trả lời nhanh của 01 cuộc (H07 `mohinh_ghim` + `tuychon_ghim_json` khóa `muc_suynghi`,
    `nhanh`; 0 cột). Chỉ người trong cuộc (`_cuoc_cua` → LookupError 404, xét TRƯỚC thân). Cả thân hợp lệ mới ghi; ghi theo
    mẫu `lichsu.dat_nen`: BEGIN IMMEDIATE → đọc → gộp khóa (giữ `nen`, khóa khác) → UPDATE 01 lệnh → COMMIT.
    Trả {"tuychon": {...}, "nhanh_doi": bool} – `nhanh_doi` để đường gọi ghi F04 (bảng 12)."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        _cuoc_cua(cn, hoithoai_id, nguoidung_id)
        if not isinstance(than, dict) or any(k not in KHOA_TC for k in than):
            raise TuyChonSai("khoa_khong_hop_le", CHU_TC_SAI)
        if "nhanh" in than and not isinstance(than["nhanh"], bool):
            raise TuyChonSai("khoa_khong_hop_le", CHU_TC_SAI)
        muc = than.get("muc")
        if muc is not None and not (isinstance(muc, str) and muc in MUC_HOP_LE):
            raise TuyChonSai("muc_khong_hop_le", CHU_MUC_SAI)
        mh_moi = None
        if than.get("mohinh_id") is not None:
            mh_moi = _mohinh_dung(than["mohinh_id"], thumuc)
        cn.execute("BEGIN IMMEDIATE")
        try:
            mh, tc = _doc_tc(cn, hoithoai_id)
            nhanh_cu = tc.get(KHOA_NHANH) is True
            if "mohinh_id" in than:
                mh = mh_moi
            if "muc" in than:
                if muc is None:
                    tc.pop(KHOA_MUC, None)
                else:
                    tc[KHOA_MUC] = muc
            if "nhanh" in than:
                tc[KHOA_NHANH] = than["nhanh"]
            cn.execute("UPDATE hoithoai SET mohinh_ghim = ?, tuychon_ghim_json = ? WHERE id = ?",
                       (mh, json.dumps(tc, ensure_ascii=False), hoithoai_id))
            cn.execute("COMMIT")
        except BaseException:
            if cn.in_transaction:
                cn.execute("ROLLBACK")
            raise
        ra = _tuychon_ra(mh, tc)
        return {"tuychon": ra, "nhanh_doi": ra["nhanh"] != nhanh_cu}
    finally:
        cn.close()


# ---------------- 0.11.0 P19: cổng duyệt AI ghi tệp (PD80–PD84) ----------------
def canh_bao_tep(ten) -> str | None:
    """PD80 (4): 'trang_web' | 'tep_lenh' | None theo đuôi cuối (`Path.suffix.lower()`); tệp không đuôi → None."""
    return DUOI_CANH_BAO.get(Path(str(ten or "")).suffix.lower())


def _ten_tep_ai(thamso) -> str:
    p = thamso.get("file_path") if isinstance(thamso, dict) else None
    return re.split(r"[\\/]", str(p or ""))[-1]


def _tomtat(thamso) -> str:
    """D04: CHỈ tên tệp (không đường dẫn), qua `che`, ≤ 300 ký tự."""
    from maychu.hethong.kekhoa.che import che
    return re.sub(r"[\\/]", "", che(_ten_tep_ai(thamso)))[:TOMTAT_TOIDA]


def _tep_trong(goc: Path, rel) -> Path | None:
    """T6 (C4 – `resolve` lại MỖI LẦN, không tin `tep_json`): tên tương đối trong thư mục lượt; chặn `..`, đường tuyệt đối,
    liên kết mềm (mọi thành phần), `_kynang/`, `_truoc/`, `_lichsu/` (P13 T3-04: tệp gốc lịch sử do máy chủ ghi, không phải tệp AI tạo);
    `resolve()` phải nằm trong thư mục lượt. Không hợp lệ → None."""
    if not isinstance(rel, str) or not rel or "\x00" in rel:
        return None
    phan = [x for x in re.split(r"[\\/]", rel) if x not in ("", ".")]
    if not phan or ".." in phan or Path(rel).is_absolute() or re.match(r"^[A-Za-z]:", rel) or \
            phan[0] in ("_kynang", lichsu.THUMUC_LICHSU, teptruoc.THUMUC):
        return None
    try:
        p = goc
        for x in phan:
            p = p / x
            if p.is_symlink():
                return None
        that, g = p.resolve(), goc.resolve()
    except (OSError, RuntimeError):
        return None
    if g not in that.parents:
        return None
    return that


def _tep_tin_nguoi(tep, cuoc: str, tin_id: str, thumuc=None) -> list[dict]:
    """0.11.0 P17 T8-05 (QĐ448 TC_teptin): thẻ tệp của 01 tin hỏi [{ten, co, con}]. `con` = tệp có thật ở chỗ giữ của cuộc (QĐ1111).
    `tep_json` giữ nguyên {ma_tep, ten, co}; không đọc thêm CSDL; không trả mã tệp, mã lượt, đường dẫn."""
    ra = []
    for x in tepcuoc.doc_json(tep):
        try:
            co = max(0, int(x.get("co") or 0))
        except (TypeError, ValueError):
            co = 0
        ra.append({"ten": str(x.get("ten") or ""), "co": co, "con": tepcuoc.tep_nguoi(cuoc, tin_id, x, thumuc) is not None})
    return ra


def _tep_da_cho(luot_goc: str, thumuc=None) -> list[dict] | None:
    """C4: tệp đã được cho phép ghi / sửa trong chuỗi lượt (đọc `_duyet/<lượt gốc>/da_cho.jsonl`) còn trên đĩa → [{ten (tương
    đối), co, bam (SHA-256)}]."""
    try:
        goc, dd = loidan.thumuc_luot(luot_goc, thumuc), loidan.thumuc_duyet(luot_goc, thumuc)
    except ValueError:
        return None
    ra = []
    for rel in loidan.doc_da_cho(dd):
        p = _tep_trong(goc, rel)
        try:
            if p is None or not p.is_file():
                continue
            h = hashlib.sha256()
            with open(p, "rb") as f:
                for khoi in iter(lambda: f.read(1 << 20), b""):
                    h.update(khoi)
            ra.append({"ten": rel, "co": p.stat().st_size, "bam": h.hexdigest()})
        except OSError:
            continue
    return ra or None


def _tep_tin_ai(phu, tep_json: str, thumuc=None, tin_id: str | None = None, link_song: list | None = None,
                cuoc: str | None = None) -> list[dict]:
    """Tệp của tin AI cho giao diện: {ten (tên hiện = phần cuối), co, con (còn ở chỗ giữ của cuộc – QĐ1111 – hoặc thư mục lượt; QĐ740: hoặc còn bản giữ cùng link
    đang sống), xem (A37 nhận – QĐ710), qua_lon (> 5 MB – R12)}. Không trả đường dẫn, băm."""
    try:
        ds = json.loads(tep_json)
    except ValueError:
        return []
    try:
        goc = loidan.thumuc_luot((phu or {}).get("luot_goc"), thumuc)
    except ValueError:
        goc = None
    ra = []
    for i, t in enumerate(ds if isinstance(ds, list) else []):
        if not isinstance(t, dict):
            continue
        p = _tep_trong(goc, t.get("ten")) if goc is not None and goc.is_dir() else None
        con = bool(p and p.is_file()) or bool(cuoc and tin_id and tepcuoc.tep_ai(cuoc, tin_id, t, thumuc)) or bool(tin_id and _ban_giu_trong(link_song or [], tin_id, i, thumuc))   # QĐ740: A36 / A37 đọc được bản link
        ten = re.split(r"[\\/]", str(t.get("ten") or ""))[-1]
        co = t.get("co") or 0
        ra.append({"ten": ten, "co": co, "con": con, "xem": Path(ten).suffix.lower() in DUOI_XEM,
                   "qua_lon": co > TRAN_XEM})
    return ra


def _nguon_chuoi(dd, phu: dict) -> dict:
    """P21 N-C4a-2: {co_tep, tra_web} của chuỗi lượt từ `_duyet/<lượt gốc>/nguon.json`; tệp chưa có (tin xin duyệt ghi trước bản
    này) → theo `canh_bao_nguon` cũ: coi là có tệp (cảnh báo thừa an toàn hơn thiếu – D10)."""
    try:
        o = json.loads((dd / FILE_NGUON).read_text(encoding="utf-8"))
        return {"co_tep": o.get("tep") is True, "tra_web": o.get("web") is True}
    except (OSError, ValueError, AttributeError):
        return {"co_tep": phu.get("canh_bao_nguon") is True, "tra_web": False}


def _ghi_xin_duyet(lt, hoi: dict, kq: dict, thumuc, luot_goc: str, nguon_cu: bool, co_tep: bool = False,
                   web_cu: bool = False) -> tuple[dict, dict | None]:
    """PD80: (1) H14 01 dòng (R9); (2) chữ AI chạy dần trước lần gọi → 01 tin `ai` 'dung' (C3); (3) 01 tin `hethong` 'dung'
    `phu` xin duyệt – KHÔNG `ma_phien` / `session_id` / `tool_use_id` (R9); (6) F04 `xin_duyet` 'bichan'. Đường tương đối của
    tệp AI xin ghi giữ ở `_duyet/<lượt gốc>/` (máy chủ dùng khi cho phép – PD83), không ra trình duyệt."""
    from maychu.hethong import nhatky
    from maychu.hethong.mohinh import moc_duyet, phien_cli
    cd = kq["cho_duyet"]
    phien_cli.ghi(lt.hoithoai_id, kq.get("nguon_id"), cd["ma_phien"], thumuc)
    web = any(e.get("loai") == "buoc" and e.get("ten") in ("WebSearch", "WebFetch") for e in list(lt.su_kien))
    # P21 N-C4a-5 (CDA phiếu 18 mục 16.4): sự kiện 'buoc' chỉ có ở lượt có người nghe → cộng công cụ `congai.goi` báo về
    web = web or any(x in CONGCU_WEB for x in (kq.get("congcu") or []))
    dau = moc_duyet.bam(cd["ten"], cd["thamso"])
    phu = {"loai": PHU_XIN, "dau": dau, "ten_congcu": cd["ten"], "tomtat": _tomtat(cd["thamso"]), "luot_goc": luot_goc,
           "canh_bao_tep": canh_bao_tep(_ten_tep_ai(cd["thamso"])), "canh_bao_nguon": bool(nguon_cu or web)}
    try:
        goc, dd = loidan.thumuc_luot(luot_goc, thumuc), loidan.thumuc_duyet(luot_goc, thumuc)
        duong = str((cd["thamso"] or {}).get("file_path") or "")
        rel = os.path.relpath(os.path.realpath(duong), os.path.realpath(goc)) if duong else ""
        loidan._ghi_600(dd / f"tep_{dau}.txt", rel)
    except (OSError, ValueError):
        pass
    try:   # Đ2 (CDA SOAT-P19-MAYCHU): mô hình lượt này đã chạy (rỗng = mặc định CLI) – lượt chạy tiếp truyền lại `--model`
        loidan._ghi_600(loidan.thumuc_duyet(luot_goc, thumuc) / FILE_MOHINH, str(kq.get("mohinh") or ""))
    except (OSError, ValueError):
        pass
    try:   # P21 N-C4a-2 (CPO SOAT-C4a-CHOT): 02 cờ riêng cho lượt chạy tiếp – có tệp đính kèm / đã tra web (không vào `phu`)
        loidan._ghi_600(loidan.thumuc_duyet(luot_goc, thumuc) / FILE_NGUON,
                        json.dumps({"tep": bool(co_tep), "web": bool(web_cu or web)}))
    except (OSError, ValueError):
        pass
    chu = _tach_khoi_xungho(lt.nghe.chu_da_co() if lt.nghe is not None else (kq.get("chu") or ""))[0]
    chu = _tach_khoi_kynang(chu)[0]   # P21 PD100: khối kỹ năng không vào H08 (lượt dừng chờ duyệt – không tạo đề xuất)
    chu = _tach_chon_nhanh(chu)[0]    # T7-03 PD58: khối nút chọn nhanh không vào H08
    cn = ketnoi.mo("Bot", thumuc)
    try:
        cn.execute("BEGIN IMMEDIATE")
        tin_ai = _ghi_tin(cn, lt.hoithoai_id, "ai", chu, kq.get("nhatky_ai_id"), trangthai="dung",
                          tra_loi_cho=hoi["id"]) if chu.strip() else None
        tl = _ghi_tin(cn, lt.hoithoai_id, "hethong", "", trangthai="dung", tra_loi_cho=hoi["id"], phu=phu)
        cn.execute("COMMIT")
    except BaseException:
        if cn.in_transaction:
            cn.execute("ROLLBACK")
        raise
    finally:
        cn.close()
    try:
        nhatky.ghi(luot.LOAI, F04_DUYET["xin"], f"{congai.ten_sach(cd['ten'])}@{lt.hoithoai_id}", ketqua="bichan",
                   nguoi_id=lt.nguoidung_id, thumuc=thumuc)
    except Exception:  # noqa: BLE001 - lỗi F04 không làm hỏng tin xin duyệt
        log.warning("Chưa ghi được F04 xin duyệt", exc_info=True)
    return tl, tin_ai


def _tin_cung_dau(cn, hoithoai_id: str, dau: str) -> list[str]:
    """R8: mã các tin hệ thống cùng `dau` theo thứ tự ghi (tin sau cùng = trạng thái hiện tại)."""
    if not isinstance(dau, str) or not re.fullmatch(r"[0-9a-f]{64}", dau):
        return []
    return [r[0] for r in cn.execute("SELECT id, phu_json FROM tinnhan WHERE hoithoai_id = ? AND vai = 'hethong'"
                                     " AND phu_json LIKE ? ORDER BY luc, rowid", (hoithoai_id, f"%{dau}%"))
            if (_doc_phu(r[1]) or {}).get("dau") == dau]


def _ket_thuc_cho(hoithoai_id: str, tin_id: str, phu: dict, tra_loi_cho, kq: str, thumuc=None) -> dict | None:
    """K1 (1): trong 01 giao dịch `Bot` – kiểm tin `tin_id` còn là tin sau cùng cùng `dau` (còn chờ) VÀ ghi tin kết quả MỚI
    (R8: 0 UPDATE H08). Đã kết thúc → None (chặn bấm 02 lần)."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        cn.execute("BEGIN IMMEDIATE")
        ds = _tin_cung_dau(cn, hoithoai_id, phu.get("dau"))
        if not ds or ds[-1] != tin_id:
            cn.execute("ROLLBACK")
            return None
        tl = _ghi_tin(cn, hoithoai_id, "hethong", "", trangthai="xong", tra_loi_cho=tra_loi_cho,
                      phu={"loai": PHU_KET, "dau": phu["dau"], "kq": kq})
        cn.execute("COMMIT")
        return tl
    except BaseException:
        if cn.in_transaction:
            cn.execute("ROLLBACK")
        raise
    finally:
        cn.close()


def _ghi_ket_them(hoithoai_id: str, phu: dict, tra_loi_cho, kq: str, thumuc=None) -> dict:
    """N1: ghi thêm 01 tin kết quả cùng `dau` (không xét tin sau cùng – dùng khi tin kết quả vừa ghi phải đổi thành 'bo_qua')."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        return _ghi_tin(cn, hoithoai_id, "hethong", "", trangthai="xong", tra_loi_cho=tra_loi_cho,
                        phu={"loai": PHU_KET, "dau": phu["dau"], "kq": kq})
    finally:
        cn.close()


def _dong_h14(hoithoai_id: str, thumuc=None) -> None:
    """K1 (3): H14 `dong_luc` 01 chiều – lỗi ở bước này không làm chạy tiếp lần 02 (bước (1) đã chốt)."""
    from maychu.hethong.mohinh import phien_cli
    try:
        h = phien_cli.mo_cua(hoithoai_id, thumuc)
        if h:
            phien_cli.dong(h["id"], thumuc)
    except Exception:  # noqa: BLE001
        log.warning("Chưa đóng được dòng H14", exc_info=True)


def _bo_cho_duyet(hoithoai_id: str, thumuc=None) -> None:
    """PTD-22 4.4 (3), PD81: người dùng gửi tin mới khi đang chờ duyệt → tin kết quả 'bo_qua', xóa `.dang_cho`, đóng H14;
    câu mới chạy lượt mới như cũ (không `--resume`). Lỗi không chặn gửi tin."""
    try:
        cn = ketnoi.mo("Bot", thumuc)
        try:
            r = cn.execute("SELECT id, phu_json, tra_loi_cho FROM tinnhan WHERE hoithoai_id = ? AND vai = 'hethong'"
                           " AND phu_json LIKE ? ORDER BY luc DESC, rowid DESC LIMIT 1",
                           (hoithoai_id, '%"loai": "' + PHU_XIN + '"%')).fetchone()   # P21 N-D12-1: theo khóa `loai`
                           # (như `lichsu.ban_tom`) – chữ AI trong JSON bị thoát dấu nháy, tin đề xuất kỹ năng không che tin chờ duyệt
        finally:
            cn.close()
        phu = _doc_phu(r[1]) if r else None
        if not phu or phu.get("loai") != PHU_XIN:
            return
        if _ket_thuc_cho(hoithoai_id, r[0], phu, r[2], "bo_qua", thumuc) is None:
            return
        try:
            loidan.xoa_dang_cho(loidan.thumuc_duyet(phu.get("luot_goc"), thumuc))
        except ValueError:
            pass
        _dong_h14(hoithoai_id, thumuc)
    except Exception:  # noqa: BLE001
        log.warning("Chưa bỏ được tin chờ duyệt cũ", exc_info=True)


def _nguon_h14(nguon_id, thumuc=None) -> dict | None:
    """Nguồn của dòng H14 còn `dung` (R3: đã gỡ → None = hết hạn), dựng như `congai._nguon` để xét `dung_duoc`."""
    if not nguon_id:
        return None
    cot = ["id", "ma", "ten", "loai", "uutien", "tran_tien_thang", "tyle_5gio", "tyle_tuan", "datlai_5gio_luc",
           "datlai_tuan_luc", "do_luc", "da_het_luc"]
    cn = ketnoi.mo("Viecnen", thumuc)
    try:
        r = cn.execute(f"SELECT {', '.join(cot)} FROM nguon_ai WHERE id = ? AND trangthai = 'dung'", (nguon_id,)).fetchone()
    finally:
        cn.close()
    return {**dict(zip(cot, r)), "mohinh": None} if r else None


def duyet(tin_id: str, nguoidung_id: str, cho_phep: bool, thumuc=None) -> dict:
    """PD81 (A35): người của lượt (= chủ cuộc) bấm Cho phép / Từ chối 01 tin xin duyệt.
    - 404: tin không thuộc cuộc của mình / không phải tin xin duyệt; 409: tin đã kết thúc (`da_xong`), cuộc đang có lượt chạy
      (`dang_tra_loi`), nguồn H14 đang hết hạn mức (`cho_hanmuc` + giờ dùng lại – KHÔNG ghi tin, tin giữ "chờ" – R3).
    - Hết hạn (R2, R3): thư mục lượt gốc đã dọn / nguồn H14 đã gỡ, chưa đăng nhập, mã dài hạn hết / thiếu `.dang_cho` →
      tin kết quả 'het_han', không chạy.
    - K1: (1) giao dịch `Bot` ghi tin kết quả; (2) tệp dấu (Cho phép – R11) / `.tuchoi` (Từ chối); (3) H14 `dong_luc`.
    - Rồi mở G02 MỚI, chạy tiếp CHỈ nguồn H14 với thư mục lượt GỐC (K2), `--resume`, câu rỗng (R2–R4, D2). Trả {luot_id,
      hoithoai_id, kq, tin}; 0 khóa `ma_phien` / `session_id` (R9)."""
    from maychu.hethong import nhatky
    from maychu.hethong.mohinh import phien_cli
    cn = ketnoi.mo("Bot", thumuc)
    try:
        r = cn.execute("SELECT hoithoai_id, vai, phu_json, tra_loi_cho FROM tinnhan WHERE id = ?", (tin_id,)).fetchone()
        if not r or not _cua_dung(cn, r[0], nguoidung_id):   # T5-04: cuộc 'daxoa' không chạy tiếp lượt AI (404)
            raise LoiDuyet(404, "khong_co")
        phu = _doc_phu(r[2]) or {}
        if r[1] != "hethong" or phu.get("loai") != PHU_XIN:
            raise LoiDuyet(404, "khong_co")
        ds = _tin_cung_dau(cn, r[0], phu.get("dau"))
    finally:
        cn.close()
    ht, hoi_id = r[0], r[3]
    if not ds or ds[-1] != tin_id:
        raise LoiDuyet(409, "da_xong")
    if luot.dang_chay_cua(ht):
        raise LoiDuyet(409, "dang_tra_loi")
    luot_goc = phu.get("luot_goc")
    try:
        goc, dd = loidan.thumuc_luot(luot_goc, thumuc), loidan.thumuc_duyet(luot_goc, thumuc)
    except ValueError:
        goc = dd = None
    h14 = phien_cli.mo_cua(ht, thumuc)
    tid = loidan.doc_dang_cho(dd) if dd is not None else None
    het = goc is None or not goc.is_dir() or h14 is None or not tid
    if not het:
        d = _nguon_h14(h14["nguon_ai_id"], thumuc)
        ok, ly = congai.dung_duoc(d, thumuc) if d else (False, "")
        if d and not ok and ly.startswith("hết hạn mức"):   # R3: giữ chờ, bấm lại sau
            raise LoiDuyet(409, "cho_hanmuc", congai._den_luc(d["id"], thumuc))
        het = not ok
    kq = "het_han" if het else ("cho_phep" if cho_phep else "tu_choi")
    tl = _ket_thuc_cho(ht, tin_id, phu, hoi_id, kq, thumuc)   # K1 (1)
    if tl is None:
        raise LoiDuyet(409, "da_xong")
    if kq == "cho_phep":   # K1 (2)
        dau_tep = loidan.ghi_dau(dd, tid, phu["dau"])
    elif kq == "tu_choi":
        dau_tep = loidan.ghi_tuchoi(dd, tid, CHU_TUCHOI.replace("{tên tệp}", phu.get("tomtat") or ""))
    elif dd is not None:
        loidan.xoa_dang_cho(dd)
    _dong_h14(ht, thumuc)   # K1 (3)
    if kq == "het_han":   # T8-04 (CDA 50.1 điểm 1): chuỗi duyệt kết thúc ở đây (0 lượt, 0 `xong`) → chạy hàng chờ
        tiep = _mo_cau_cho(ht, thumuc)
        return {"luot_id": None, "hoithoai_id": ht, "kq": kq, "tin": tl, **({"luot_tiep": tiep} if tiep else {})}
    lt = luot.Luot(maso.tao(), ht, nguoidung_id)
    luot.vao_so(lt)
    try:
        cu = luot.mo_g02(lt.id, ht, hoi_id, thumuc, them={"luot_goc": luot_goc})
    except BaseException:
        luot.roi_so(lt, giu=False)
        raise
    if cu:   # N1 (CDA SOAT-P19-MAYCHU): cuộc vừa có lượt khác (gửi tin mới cùng lúc) → 0 lượt chạy tiếp: ghi thêm 01 tin
        # kết quả 'bo_qua' cùng `dau` (R8 – chỉ ghi thêm, tin sau cùng là trạng thái), xóa tệp dấu / từ chối + `.dang_cho`
        luot.roi_so(lt, giu=False)
        _ghi_ket_them(ht, phu, hoi_id, "bo_qua", thumuc)
        try:
            dau_tep.unlink()
        except OSError:
            pass
        loidan.xoa_dang_cho(dd)
        raise LoiDuyet(409, "dang_tra_loi")
    if kq == "cho_phep":
        try:
            rel = (dd / f"tep_{phu['dau']}.txt").read_text(encoding="utf-8").strip()
        except OSError:
            rel = ""
        if rel:
            loidan.ghi_da_cho(dd, rel)
            try:   # T1210-15: AI sắp sửa đúng tệp này; bản đang giữ của tin trước không đổi theo
                p = _tep_trong(goc, rel)
                if p:
                    tepcuoc.tach(p)
            except OSError:
                log.warning("Chưa tách được tệp trước khi cho phép sửa", exc_info=True)
    try:
        nhatky.ghi(luot.LOAI, F04_DUYET[kq], f"{phu.get('tomtat') or phu.get('ten_congcu')}@{ht}", ketqua="dat",
                   nguoi_id=nguoidung_id, thumuc=thumuc)
    except Exception:  # noqa: BLE001
        log.warning("Chưa ghi được F04 duyệt", exc_info=True)
    lt.nghe = congai.Nghe(lt.phat)
    lt.phat("bat_dau", luot_id=lt.id, hoithoai_id=ht)
    try:   # Đ2: mô hình lượt gốc đã chạy (rỗng = mặc định CLI)
        mohinh = (dd / FILE_MOHINH).read_text(encoding="utf-8").strip() or None
    except OSError:
        mohinh = None
    tiep = {"luot_goc": luot_goc, "nguon_id": h14["nguon_ai_id"], "ma_phien": h14["ma_phien"],
            "nguon_cu": phu.get("canh_bao_nguon") is True, "mohinh": mohinh, **_nguon_chuoi(dd, phu)}
    lt.luong = threading.Thread(target=_chay_luot, args=(lt, {"id": hoi_id, "noidung": ""}, "", None, thumuc, None, tiep),
                                daemon=True, name="igm360-luot-" + lt.id)
    lt.luong.start()
    return {"luot_id": lt.id, "hoithoai_id": ht, "kq": kq, "tin": tl}


def tep_ai(tin_id: str, so, nguoidung_id: str, thumuc=None, xem: bool = False) -> dict:
    """PD83 (A36), PD84 (A37): tệp số `so` trong `tep_json` của 01 tin AI (không nhận đường dẫn từ trình duyệt). T5 chỉ chủ
    cuộc; T6 `resolve` lại mỗi lần (C4); T7 tệp / thư mục lượt đã dọn → 404 `da_don`. `xem`: chỉ `.html`, `.htm`, `.svg`
    (khác → 404), > 5 MB → 413. Trả {duong, ten, co, hoithoai_id, loai ('trang' | 'anh' | None)}. Chủ cuộc KHÔNG đọc bản giữ
    cùng link: QĐ740 (anh "Chọn B" HC-13) – thư mục lượt đã dọn → đọc bản `chiase_tep/<id link>/` của link ĐANG SỐNG của cuộc."""
    try:
        return _tep_tin(tin_id, so, thumuc, xem, nguoidung_id=nguoidung_id)
    except LoiDuyet as e:
        if e.ma != "da_don":
            raise
        ban = _ban_giu_link(tin_id, so, thumuc)
        if ban is None:
            raise
        return _tep_tin(tin_id, so, thumuc, xem, nguoidung_id=nguoidung_id, ban_giu=ban)


def _ban_giu_link(tin_id: str, so, thumuc=None) -> Path | None:
    """QĐ740: bản `<mã tin>_<số>` trong thư mục của 01 link ĐANG SỐNG (thuhoi_luc trống) của cuộc chứa tin; không có → None."""
    try:
        so = int(so)
    except (TypeError, ValueError):
        return None
    cn = ketnoi.mo("Bot", thumuc)
    try:
        ds = [x[0] for x in cn.execute("SELECT c.id FROM chiase_lienket c JOIN tinnhan t ON t.hoithoai_id = c.hoithoai_id"
                                       " WHERE t.id = ? AND c.thuhoi_luc IS NULL", (tin_id,))]
    finally:
        cn.close()
    return _ban_giu_trong(ds, tin_id, so, thumuc)


def _ban_giu_trong(id_links: list, tin_id: str, so: int, thumuc=None) -> Path | None:
    """Bản `<mã tin>_<số>` (tệp thật, không liên kết mềm) trong thư mục 01 trong các link đang sống `id_links` – không mở Bot."""
    from maychu.hethong.mohinh import chiase
    for i in id_links:
        p = chiase.thumuc_tep(i, thumuc) / f"{tin_id}_{int(so)}"
        if p.is_file() and not p.is_symlink():
            return p
    return None


def tep_tin(tin_id: str, so, thumuc=None, xem: bool = False, ban_giu: Path | None = None) -> dict:
    """T6-04 (CDA phiếu 23 mục 26): đọc tệp như A36 / A37 nhưng KHÔNG kiểm chủ – chỉ `chiase` gọi, sau khi đã lọc đúng tin AI tới
    mốc của link đang sống. T6-05 (mục 30): `ban_giu` = bản giữ cùng link, đọc TRƯỚC thư mục lượt (03 ngày)."""
    return _tep_tin(tin_id, so, thumuc, xem, ban_giu=ban_giu)


def _tep_tin(tin_id: str, so, thumuc, xem: bool, nguoidung_id: str | None = None, ban_giu: Path | None = None) -> dict:
    cn = ketnoi.mo("Bot", thumuc)
    try:
        r = cn.execute("SELECT hoithoai_id, vai, tep_json, phu_json FROM tinnhan WHERE id = ?", (tin_id,)).fetchone()
        if not r or (nguoidung_id is not None and not _cua(cn, r[0], nguoidung_id)) or r[1] != "ai" or not r[2]:
            raise LoiDuyet(404, "khong_co")
    finally:
        cn.close()
    try:
        ds = json.loads(r[2])
        t = ds[int(so)] if isinstance(ds, list) and 0 <= int(so) < len(ds) else None
    except (ValueError, TypeError):
        t = None
    if not isinstance(t, dict):
        raise LoiDuyet(404, "khong_co")
    rel = t.get("ten")
    p = ban_giu if ban_giu is not None and not ban_giu.is_symlink() and ban_giu.is_file() else None   # T6-05: bản giữ cùng link
    p = p or tepcuoc.tep_ai(r[0], tin_id, t, thumuc)   # T1210-15: đúng bản lúc AI trả lời, giữ tới khi cuộc bị xóa hẳn
    if p is None:
        try:
            goc = loidan.thumuc_luot((_doc_phu(r[3]) or {}).get("luot_goc"), thumuc)
        except ValueError:
            raise LoiDuyet(404, "khong_co") from None
        if not goc.is_dir():
            raise LoiDuyet(404, "da_don")
        p = _tep_trong(goc, rel)
        if p is None:
            raise LoiDuyet(404, "khong_co")
        if not p.is_file():
            raise LoiDuyet(404, "da_don")
    ten = re.split(r"[\\/]", str(rel))[-1]
    loai = DUOI_XEM.get(Path(ten).suffix.lower())
    co = p.stat().st_size
    if xem and loai is None:
        raise LoiDuyet(404, "khong_xem")
    if xem and co > TRAN_XEM:
        raise LoiDuyet(413, "qua_lon", co=co)
    return {"duong": p, "ten": ten, "co": co, "hoithoai_id": r[0], "loai": loai}


# ---------------- 0.11.0 P14 cụm ⑤a T5-03 (PD49; A03; QĐ687, QĐ685; CDA phiếu 23 mục 16.1 (c)) ----------------
TIM_TOI_DA = 40   # Bổ sung QĐ685: tìm ở máy chủ mỗi lần 40
DOAN_TRUOC, DOAN_SAU = 40, 120   # đoạn trích quanh chữ khớp (ký tự) – cho dòng kết quả


def _bo_dau(c: str) -> str:
    import unicodedata
    return "".join(x for x in unicodedata.normalize("NFD", timchu.chuanhoa(c)) if not unicodedata.combining(x)).lower()


def _doan(noidung: str, chu: str) -> str:
    """Đoạn trích quanh chỗ khớp đầu tiên (so không dấu, có "đ" – như FTS5); không thấy (khớp từng từ rời) → đầu tin."""
    s = str(noidung or "")
    goc, vt = [], []
    for i, c in enumerate(s):   # chuỗi không dấu + vị trí ký tự gốc (01 ký tự gốc → 0..n ký tự không dấu)
        for x in _bo_dau(c):
            goc.append(x)
            vt.append(i)
    i = "".join(goc).find(_bo_dau(" ".join(str(chu).split())))
    dau = vt[i] if i >= 0 and vt else 0
    a, b = max(0, dau - DOAN_TRUOC), min(len(s), dau + DOAN_SAU)
    return ("…" if a else "") + " ".join(s[a:b].split()) + ("…" if b < len(s) else "")


def _chu_ten(s) -> str:
    """Tên cuộc hoặc chữ gõ → chữ thường không dấu, mọi dấu câu thành 01 dấu cách (như FTS5 tách từ)."""
    return " ".join(re.sub(r"[\W_]+", " ", _bo_dau(str(s or ""))).split())


def _tim_ten(cn, nguoidung_id: str, chu: str) -> list[tuple]:
    """KT-01210-07 (QĐ1106): cuộc CỦA người dùng có tên đang hiện chứa chữ gõ, mới nhất trước → [(mã, tên, trạng thái)]. Cuộc chỉ gửi tệp
    mà tên tệp dài bị cắt ở tên cuộc thì so với tên tệp đầy đủ; đã đổi tên thì chỉ so tên mới."""
    can, ra = _chu_ten(chu), []
    if not can:
        return ra
    for ma, ten, tt, tep in cn.execute(
            "SELECT h.id, h.tieude, h.trangthai, (SELECT CASE WHEN t.noidung = '' THEN t.tep_json END FROM tinnhan t WHERE t.hoithoai_id = h.id"
            " ORDER BY t.luc, t.rowid LIMIT 1) FROM hoithoai h WHERE h.nguoidung_id = ? AND h.loai = 'troly'"
            f" AND (h.trangthai IS NULL OR h.trangthai != 'daxoa') ORDER BY {_GIAY.format('h.cap_nhat_luc')} DESC, h.rowid DESC", (nguoidung_id,)):
        try:
            goc = json.loads(tep)[0]["ten"] if tep else ""
        except (ValueError, LookupError, TypeError):
            goc = ""
        if can in _chu_ten(goc if goc and _ten_tu_dat(goc) == ten else ten):
            ra.append((ma, ten, tt))
    return ra


def tim(nguoidung_id: str, chu: str, gioihan: int = TIM_TOI_DA, thumuc=None) -> dict:
    """A03: tìm chữ trong mọi cuộc CỦA người dùng (kể cả lưu trữ – nhãn `luutru`; bỏ 'daxoa'). FTS5 `tinnhan_tim` (đ → d,
    không dấu) JOIN bảng nối → H08 → H07, lọc người / loại / trạng thái TRƯỚC `LIMIT gioihan + 1` (không dùng `timchu.tim`:
    tìm toàn máy rồi mới lọc sẽ thiếu kết quả). Tin đề xuất kỹ năng `noidung` "" → không ra. Trả {ketqua, con_nua}.
    KT-01210-07: thêm cuộc có tên khớp, đứng trước, tối đa `gioihan` cuộc; cuộc đã ra nhờ chữ trong tin thì không thêm lần nữa."""
    if not str(chu or "").strip():
        raise ValueError("Chưa có chữ tìm")
    gioihan = max(1, min(int(gioihan), TIM_TOI_DA))
    cn = ketnoi.mo("Bot", thumuc)
    try:
        ds = cn.execute(
            "SELECT h.id, h.tieude, h.trangthai, t.id, t.noidung FROM tinnhan_tim f JOIN tinnhan_tim_noi n ON n.so = f.rowid"
            " JOIN tinnhan t ON t.id = n.tin_id JOIN hoithoai h ON h.id = t.hoithoai_id"
            " WHERE tinnhan_tim MATCH ? AND h.nguoidung_id = ? AND h.loai = 'troly'"
            " AND (h.trangthai IS NULL OR h.trangthai != 'daxoa') ORDER BY f.rank, t.rowid DESC LIMIT ?",
            (timchu.cau_tim(chu), nguoidung_id, gioihan + 1)).fetchall()
        co = {r[0] for r in ds[:gioihan]}
        ten = [x for x in _tim_ten(cn, nguoidung_id, chu) if x[0] not in co]
        dau = [(*x, *(cn.execute("SELECT id, noidung FROM tinnhan WHERE hoithoai_id = ? AND noidung != '' ORDER BY luc, rowid LIMIT 1", (x[0],)).fetchone()
                      or (None, ""))) for x in ten[:gioihan]]          # đoạn trích của cuộc khớp tên: đầu tin có chữ đầu tiên
    finally:
        cn.close()
    return {"ketqua": [{"hoithoai_id": r[0], "tieude": r[1], "luutru": r[2] == "luutru", "tin_id": r[3], "doan": _doan(r[4], chu)}
                       for r in (*dau, *ds[:gioihan])], "con_nua": len(ds) > gioihan or len(ten) > gioihan}


# ---------------- 0.11.0 P14 cụm ⑤a T5-04 (PD50 máy chủ; A05–A09, A34; QĐ201, QĐ438, QĐ433; CDA 16.1 (d), (e)) ----------------
TEN_TOIDA = 120         # A07: tên cuộc ≤ 120
TEN_TU_DAT = 48         # PD50: tên tự đặt từ câu đầu, cắt 48 ký tự ở ranh giới từ
TEN_NHOM_TOIDA = 80     # A09: tên thư mục ≤ 80
GHIM_TOI_DA = 500       # A06: ≤ 500 mã
GIU_DA_XOA = 30 * 86400  # QĐ201, QĐ438: mục "Đã xóa" giữ 30 ngày rồi tự xóa hẳn
_ICON_NHOM = re.compile(r"[a-z0-9-]{1,40}")
VIEC_TT = {"luutru": (("dung",), "luutru"), "dua_lai": (("luutru",), "dung"), "xoa": (("dung", "luutru"), "daxoa"),
           "khoi_phuc": (("daxoa",), "dung")}   # việc → (trạng thái được làm, trạng thái mới)


class HetHanKhoiPhuc(Exception):
    """CDA 16.1 (e): khôi phục cuộc đã xóa quá 30 ngày → 410, kể cả khi vòng dọn chưa chạy tới."""


def _giay(luc: str | None) -> float | None:
    """Chuỗi giờ có độ lệch → số giây tuyệt đối (CDA 16.1 (a): không so chuỗi giờ)."""
    from datetime import datetime
    try:
        return datetime.fromisoformat(luc).timestamp() if luc else None
    except ValueError:
        return None


def _cua_dung(cn, hoithoai_id: str, nguoidung_id: str) -> bool:
    """Chủ cuộc VÀ cuộc chưa ở mục "Đã xóa" – đường chạy tiếp AI (gửi tin, A40–A42, duyệt) coi cuộc 'daxoa' như không có (404 –
    CDA 16.1 (d), QA BDK-C5 (e) TẠM HC-02)."""
    return bool(cn.execute("SELECT 1 FROM hoithoai WHERE id = ? AND nguoidung_id = ? AND (trangthai IS NULL OR trangthai != 'daxoa')",
                           (hoithoai_id, nguoidung_id)).fetchone())


def _ten_tu_dat(cau: str) -> str:
    """PD50: tên tự đặt = câu đầu (gộp khoảng trắng) cắt ≤ 48 ký tự ở ranh giới từ; 01 từ dài hơn 48 → cắt cứng."""
    s = " ".join(str(cau or "").split())
    if len(s) <= TEN_TU_DAT:
        return s
    dau = s[:TEN_TU_DAT + 1]
    return dau.rsplit(" ", 1)[0] if " " in dau else s[:TEN_TU_DAT]


def _sua_cuoc(hoithoai_id: str, nguoidung_id: str, lam, thumuc=None, cho_daxoa: bool = False):
    """01 giao dịch Bot: kiểm chủ cuộc (`_cuoc_cua` – người ngoài 404, không lộ có tồn tại) rồi `lam(cn, hang)`. CDA N-C5a-3:
    cuộc ở mục "Đã xóa" → 404 như không có (Tasklist (e), CDA 16.1 (d)), trừ việc khôi phục (`cho_daxoa`)."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        cn.execute("BEGIN IMMEDIATE")
        try:
            _cuoc_cua(cn, hoithoai_id, nguoidung_id)
            hang = dict(zip(("trangthai", "xoa_luc"), cn.execute("SELECT trangthai, xoa_luc FROM hoithoai WHERE id = ?",
                                                                 (hoithoai_id,)).fetchone()))
            if hang["trangthai"] == "daxoa" and not cho_daxoa:
                raise LookupError("khong_co")
            kq = lam(cn, hang)
            cn.execute("COMMIT")
            return kq
        except BaseException:
            cn.execute("ROLLBACK")
            raise
    finally:
        cn.close()


def ghim(hoithoai_id: str, nguoidung_id: str, bat: bool, thumuc=None) -> dict:
    """A05: ghim → `ghim_luc` (cuộc mới ghim chưa có `ghim_thutu` – đứng sau các cuộc đã sắp); bỏ ghim → xóa cả 02 cột."""
    def lam(cn, _h):
        luc = muigio.gio_luu() if bat else None
        cn.execute("UPDATE hoithoai SET ghim_luc = ?, ghim_thutu = NULL WHERE id = ?", (luc, hoithoai_id))
        return {"ghim_luc": luc}
    return _sua_cuoc(hoithoai_id, nguoidung_id, lam, thumuc)


def _ds_ma(ma) -> list:
    if not isinstance(ma, list) or len(ma) > GHIM_TOI_DA or len(set(ma)) != len(ma) or not all(isinstance(x, str) for x in ma):
        raise ValueError("Danh sách mã không hợp lệ")
    return ma


def ghim_thutu(nguoidung_id: str, ma: list, thumuc=None) -> dict:
    """A06: sắp thứ tự cuộc ghim theo mảng mã (≤ 500, không trùng); 01 mã không phải cuộc của mình → 404, 0 dòng đổi."""
    ma = _ds_ma(ma)
    cn = ketnoi.mo("Bot", thumuc)
    try:
        cn.execute("BEGIN IMMEDIATE")
        try:
            for x in ma:
                if not _cua_dung(cn, x, nguoidung_id):   # người khác / cuộc 'daxoa' → 404 (CDA N-C5a-3)
                    raise LookupError("khong_co")
            luc = muigio.gio_luu()
            for i, x in enumerate(ma):
                cn.execute("UPDATE hoithoai SET ghim_thutu = ?, ghim_luc = COALESCE(ghim_luc, ?) WHERE id = ?", (i + 1, luc, x))
            cn.execute("COMMIT")
        except BaseException:
            cn.execute("ROLLBACK")
            raise
    finally:
        cn.close()
    return {"so": len(ma)}


def doi_ten(hoithoai_id: str, nguoidung_id: str, tieude, thumuc=None) -> dict:
    """A07: tên mới (bỏ khoảng trắng hai đầu) 01–120 ký tự."""
    td = str(tieude or "").strip()
    if not td or len(td) > TEN_TOIDA:
        raise ValueError("Tên dài 01–120 ký tự")

    def lam(cn, _h):
        cn.execute("UPDATE hoithoai SET tieude = ? WHERE id = ?", (td, hoithoai_id))
        return {"tieude": td}
    return _sua_cuoc(hoithoai_id, nguoidung_id, lam, thumuc)


def doi_trangthai(hoithoai_id: str, nguoidung_id: str, viec: str, thumuc=None) -> dict:
    """A08: lưu trữ / đưa lại / xóa (mềm: 'daxoa' + `xoa_luc`, KHÔNG xóa dữ liệu) / khôi phục (trong 30 ngày – so số giây;
    quá → `HetHanKhoiPhuc` 410). Việc không hợp với trạng thái hiện tại → ValueError (400)."""
    if viec not in VIEC_TT:
        raise ValueError("Việc không hợp lệ")
    duoc, moi = VIEC_TT[viec]

    def lam(cn, h):
        if (h["trangthai"] or "dung") not in duoc:
            raise ValueError("Cuộc trò chuyện không ở trạng thái làm được việc này")
        if viec == "khoi_phuc":
            x = _giay(h["xoa_luc"])
            if x is None or muigio.bay().timestamp() - x >= GIU_DA_XOA:
                raise HetHanKhoiPhuc("qua_30_ngay")
        luc = muigio.gio_luu()
        cot = {"luutru": {"luutru_luc": luc}, "dua_lai": {"luutru_luc": None}, "xoa": {"xoa_luc": luc},
               "khoi_phuc": {"xoa_luc": None}}[viec]
        cn.execute(f"UPDATE hoithoai SET trangthai = ?, {', '.join(k + ' = ?' for k in cot)} WHERE id = ?",
                   (moi, *cot.values(), hoithoai_id))
        return {"trangthai": moi, **cot}
    kq = _sua_cuoc(hoithoai_id, nguoidung_id, lam, thumuc, cho_daxoa=viec == "khoi_phuc")
    if moi == "daxoa":   # N-T804-1 (CDA phiếu 23 mục 57; QĐ727, QĐ729, L-P16-6): cuộc Đã xóa → bỏ hàng chờ gõ chen trong bộ nhớ
        hangcho.bo_cuoc(hoithoai_id)
    return kq


class DangChayXoa(Exception):
    """T5-07: cuộc đang có lượt AI chạy → không xóa vĩnh viễn (409)."""


class BiChan(Exception):
    """0.11.0 P16 T7-02 (PD59; CDA bảng 9 bước 0–1, phiếu 23 mục 38.1 L-P16-5, 38.4 điểm 4): thao tác xóa hẳn bị chặn (409).
    `ma`: dang_chay (lượt AI đang chạy) · cho_duyet (tin xin duyệt còn chờ) · cho_kiem (chờ kiểm sau cập nhật) · tacdong (H20)."""

    def __init__(self, ma: str):
        super().__init__(ma)
        self.ma = ma


def xoa_vinh_vien(hoithoai_id: str, nguoidung_id: str, thumuc=None) -> dict:
    """QĐ727 T5-07 "Xóa vĩnh viễn" cuộc ở mục Đã xóa (CDA phiếu 23 mục 25; CPO QD727-PT-TL – A08 thêm việc, KHÔNG thêm vào VIEC_TT).
    Bước 1 – khóa trong `BEGIN IMMEDIATE` (`_sua_cuoc`, kiểm chủ): không ở 'daxoa' → LookupError (404); có lượt AI đang chạy →
    DangChayXoa (409); đạt thì đặt `xoa_luc` = mốc 0 → "Lấy lại" bị khóa ngay (quá 30 ngày → 410) và nếu bước 2 lỗi thì vòng dọn
    mỗi giờ `don_cuoc_da_xoa` làm nốt (không cần cột "đang xóa"). Bước 2 – `xoa_han` Y NGUYÊN (ngoài Bot trước, Bot 06 bước).
    T7-02: đang chờ kiểm sau cập nhật → BiChan('cho_kiem') (409)."""
    from maychu.hethong import antoan

    def lam(cn, h):
        if h["trangthai"] != "daxoa":
            raise LookupError("khong_co")
        if cn.execute("SELECT CAST(strftime('%s', xoa_luc) AS INTEGER) FROM hoithoai WHERE id = ?", (hoithoai_id,)).fetchone()[0] == 0:
            raise LookupError("khong_co")   # QA KT-0110-C56 (CDA SUA-C56-GOIY): mốc 0 = lượt khác đã nhận xóa → 404, 0 F04, 0 xoa_han
        if luot.dang_chay_cua(hoithoai_id):
            raise DangChayXoa("dang_chay")
        if antoan.dang_cho_kiem(thumuc):   # T7-02 – NÊN CDA phiếu 23 mục 38.4 điểm 4: khe chờ kiểm sau cập nhật
            raise BiChan("cho_kiem")
        cn.execute("UPDATE hoithoai SET xoa_luc = ? WHERE id = ?", (muigio.tu_so_giay(0), hoithoai_id))
        return True
    _sua_cuoc(hoithoai_id, nguoidung_id, lam, thumuc, cho_daxoa=True)
    hangcho.bo_cuoc(hoithoai_id)   # N-T804-1: phòng mục lọt vào hàng sau khi chuyển Đã xóa
    try:
        xoa_han(hoithoai_id, thumuc)
    except Exception:   # noqa: BLE001 – đã khóa (mốc 0): vòng dọn mỗi giờ xóa nốt
        logging.getLogger(__name__).warning("xóa vĩnh viễn cuộc %s: bước xóa hẳn lỗi – vòng dọn sẽ làm nốt", hoithoai_id, exc_info=True)
        return {"xoa_vinh_vien": True, "cho_don": True}
    return {"xoa_vinh_vien": True}


# ---------------- 0.11.0 P16 T7-02 – PD59 tua lại (QĐ450; CDA Bando mục 9 bảng 13 bước + phiếu 23 mục 38.1 L-P16-1…7) ----------------
# Không xóa được (L-P16-7 – ghi cho câu xác nhận, CDO): bản sao lưu trên máy 03 ngày (`saoluu.GIU_SO_NGAY`) và bản lâu dài mã hóa
# trên Drive, gồm cả CSDL lẫn bản tệp giữ cùng link `chiase_tep` (QĐ741); nội dung đã gửi tới hãng AI (và Microsoft nếu đã đọc thành
# tiếng) theo chính sách của hãng. G04 (số đo, tiền – không chữ) và G02 (chỉ mã tin hỏi) giữ (CDA bảng 9).
def _g02_dangchay(hoithoai_id: str, thumuc=None) -> bool:
    cn = ketnoi.mo("Viecnen", thumuc)
    try:
        return cn.execute("SELECT 1 FROM viecnen WHERE loai = ? AND trangthai = 'dangchay' AND khoa_chongtrung = ?",
                          (luot.LOAI, luot.LOAI + ":" + hoithoai_id)).fetchone() is not None
    finally:
        cn.close()


def _con_cho_duyet(cn, hoithoai_id: str) -> bool:
    """L-P16-5: tin xin duyệt sau cùng của cuộc còn là tin sau cùng cùng `dau` (chưa có tin kết quả) – như `_bo_cho_duyet`."""
    r = cn.execute("SELECT id, phu_json FROM tinnhan WHERE hoithoai_id = ? AND vai = 'hethong' AND phu_json LIKE ?"
                   " ORDER BY luc DESC, rowid DESC LIMIT 1", (hoithoai_id, '%"loai": "' + PHU_XIN + '"%')).fetchone()
    phu = _doc_phu(r[1]) if r else None
    if not phu or phu.get("loai") != PHU_XIN:
        return False
    ds = _tin_cung_dau(cn, hoithoai_id, phu.get("dau"))
    return bool(ds) and ds[-1] == r[0]


def _luot_cua_tin(hoithoai_id: str, ds_tin: set, phu_luot: set, thumuc=None) -> set:
    """L-P16-3: mã lượt có tin ∈ D – G02 của cuộc có `tin_hoi_id` ∈ D (kèm `luot_goc` của lượt chạy tiếp) + `phu.luot_goc` của D."""
    cn = ketnoi.mo("Viecnen", thumuc)
    try:
        ds = cn.execute("SELECT id, ketqua_json FROM viecnen WHERE loai = ? AND khoa_chongtrung = ?",
                        (luot.LOAI, luot.LOAI + ":" + hoithoai_id)).fetchall()
    finally:
        cn.close()
    ra = set(phu_luot)
    for ma, kq in ds:
        try:
            d = json.loads(kq) if kq else {}
        except ValueError:
            continue
        if isinstance(d, dict) and d.get("tin_hoi_id") in ds_tin:
            ra.add(ma)
            if isinstance(d.get("luot_goc"), str):
                ra.add(d["luot_goc"])
    return {m for m in ra if isinstance(m, str) and m}


def _don_sau_tua(hoithoai_id: str, d: dict, thumuc=None) -> None:
    """Bước 10–11 (SAU COMMIT – hệ tệp không nằm trong giao dịch). Lỗi 01 phần chỉ ghi log, không làm hỏng lần tua (tin đã xóa);
    phần còn sót: vòng mỗi giờ `chiase.dong_bo_tep` (thư mục link thu hồi), `tepcuoc.dong_bo`, `loidan.don_tam_luot` (03 ngày), hạn đề xuất kỹ năng."""
    from maychu.hethong.mohinh import chiase
    viec = []
    for ma in d["link_thuhoi"]:   # bước 4: link vừa thu hồi → xóa cả thư mục bản giữ (như A21)
        viec.append(lambda ma=ma: chiase.xoa_tep_link(ma, thumuc, nem=True))
    for ma in d["link"] - d["link_thuhoi"]:   # L-P16-2: bản giữ của tin ∈ D ở mọi link còn lại (sống + đã thu hồi trước)
        def xoa_ban(ma=ma):
            g = chiase.thumuc_tep(ma, thumuc)
            if g.is_dir() and not g.is_symlink():
                for tin in d["ai"]:
                    for p in g.glob(f"{tin}_*"):
                        p.unlink(missing_ok=True)
        viec.append(xoa_ban)
    for tin in d["tin"]:   # T1210-15 (QĐ1111): tệp giữ của đúng các tin vừa xóa
        viec.append(lambda tin=tin: tepcuoc.xoa_tin(hoithoai_id, tin, thumuc))
    for m in d["luot"]:   # L-P16-3: thư mục lượt (tệp đính kèm, tệp AI tạo, `_lichsu/`) + dấu duyệt `_duyet/<lượt>/`
        def xoa_luot(m=m):
            for g in (loidan.thumuc_luot(m, thumuc), loidan.thumuc_duyet(m, thumuc)):
                if g.is_symlink():
                    g.unlink()
                elif g.is_dir():
                    shutil.rmtree(g)
        viec.append(xoa_luot)
    for m in d["ma_dx"]:   # L-P16-4: tệp đề xuất + tệp dấu kết quả – `bu_ket_dxk` không ghi bù lại tin vào cuộc
        def xoa_dx(m=m):
            for p in (kynang._duong_dx_kn(m, thumuc), kynang._duong_dau_ket(m, thumuc)):
                if p is not None:
                    p.unlink(missing_ok=True)
        viec.append(xoa_dx)
    viec.append(lambda: _xoa_phien_cuoc(hoithoai_id, thumuc))   # L-P16-5 (QĐ728): H14 + tệp phiên theo cờ
    for v in viec:
        try:
            v()
        except Exception:  # noqa: BLE001
            log.warning("Tua lại: chưa dọn xong 01 phần tệp sau khi xóa tin", exc_info=True)
    luot.bo_su_kien(d["luot"])   # bước 11


def tua_lai(tin_id: str, nguoidung_id: str, thumuc=None) -> dict:
    """A24 (PD59, BV #19): xóa hẳn tin hỏi `tin_id` + mọi tin sau (D, thứ tự số giây của `luc`, rowid) – ngoại lệ QĐ450 của
    "H08 chỉ ghi thêm". Bước 0: tin / cuộc không có, của người khác, cuộc Đã xóa → LookupError (404); tin không phải câu hỏi →
    ValueError (400); lượt đang chạy (sổ bộ nhớ / G02 'dangchay'), tin xin duyệt còn chờ, chờ kiểm sau cập nhật → BiChan (409).
    Bước 1: H20 gắn tin ∈ D → BiChan('tacdong'). Bước 2–9: `secure_delete` + 01 `BEGIN IMMEDIATE` (giữ khóa Bot suốt lúc xóa);
    lỗi → ROLLBACK, 0 dòng, 0 tệp mất. Bước 10–11 sau COMMIT (`_don_sau_tua`). Bước 12: F04 01 dòng (không nội dung)."""
    from maychu.hethong import antoan, nhatky
    cn = ketnoi.mo("Bot", thumuc)
    try:
        cn.execute("PRAGMA secure_delete = ON")   # bước 2: chữ đã xóa ghi đè số 0, không nằm lại trong trang trống
        cn.execute("BEGIN IMMEDIATE")
        try:
            r = cn.execute(f"SELECT hoithoai_id, vai, {_GIAY.format('luc')}, rowid FROM tinnhan WHERE id = ?", (tin_id,)).fetchone()
            if not r or not r[0]:
                raise LookupError("khong_co")
            ht = r[0]
            _cuoc_cua(cn, ht, nguoidung_id)
            if cn.execute("SELECT trangthai FROM hoithoai WHERE id = ?", (ht,)).fetchone()[0] == "daxoa":
                raise LookupError("khong_co")   # L-P16-6 (QĐ727, QĐ729): cuộc ở mục Đã xóa → 404 như mọi thao tác
            if r[1] != "nguoi":
                raise ValueError(CHU_TUA_400)
            if luot.dang_chay_cua(ht) or _g02_dangchay(ht, thumuc):
                raise BiChan("dang_chay")
            if _con_cho_duyet(cn, ht):
                raise BiChan("cho_duyet")
            if antoan.dang_cho_kiem(thumuc):
                raise BiChan("cho_kiem")
            if cn.execute("SELECT 1 FROM cuoc_goi WHERE hoithoai_id = ? AND trangthai = 'dang_goi' LIMIT 1", (ht,)).fetchone():
                raise BiChan("dang_chay")   # 0.11.1 T10-11c (CDA 84 (2b)): đang gọi giọng – lời nói đang ghi vào cuối cuộc; H12 giữ
            cn.execute("CREATE TEMP TABLE IF NOT EXISTS _tua (id TEXT PRIMARY KEY)")
            cn.execute("DELETE FROM _tua")
            ds = cn.execute(f"SELECT id, vai, tep_json, phu_json, giongnoi_id FROM tinnhan WHERE hoithoai_id = ? AND"
                            f" ({_GIAY.format('luc')} > ? OR ({_GIAY.format('luc')} = ? AND rowid >= ?))"
                            f" ORDER BY {_GIAY.format('luc')}, rowid", (ht, r[2], r[2], r[3])).fetchall()
            cn.executemany("INSERT INTO _tua (id) VALUES (?)", [(x[0],) for x in ds])
            D = "(SELECT id FROM _tua)"
            if cn.execute(f"SELECT 1 FROM tacdong_ai WHERE tinnhan_id IN {D} LIMIT 1").fetchone():
                raise BiChan("tacdong")   # bước 1: không xóa dấu vết thay đổi dữ liệu
            luc = muigio.gio_luu()
            cn.execute(f"UPDATE hoithoai SET tomtat = NULL, tomtat_den_tin_id = NULL, cap_nhat_luc = ? WHERE id = ?"
                       f" AND tomtat_den_tin_id IN {D}", (luc, ht))   # bước 3
            con = cn.execute(f"SELECT id FROM tinnhan WHERE hoithoai_id = ? AND id NOT IN {D}"
                             f" ORDER BY {_GIAY.format('luc')} DESC, rowid DESC LIMIT 1", (ht,)).fetchone()
            thuhoi = set()
            for ma, song in cn.execute(f"SELECT id, thuhoi_luc IS NULL FROM chiase_lienket WHERE moc_tin_id IN {D}").fetchall():
                if song and con:   # bước 4: link sống → dời mốc về tin cuối còn lại
                    cn.execute("UPDATE chiase_lienket SET moc_tin_id = ?, cap_nhat_luc = ? WHERE id = ?", (con[0], luc, ma))
                elif song:         # hết tin → thu hồi
                    cn.execute("UPDATE chiase_lienket SET moc_tin_id = NULL, thuhoi_luc = ?, cap_nhat_luc = ? WHERE id = ?",
                               (luc, luc, ma))
                    thuhoi.add(ma)
                else:              # L-P16-1: link đã thu hồi (QĐ733) → mốc trống
                    cn.execute("UPDATE chiase_lienket SET moc_tin_id = NULL WHERE id = ?", (ma,))
            link = {x[0] for x in cn.execute("SELECT id FROM chiase_lienket WHERE hoithoai_id = ?", (ht,))}
            for b in ("tinnhan_dau", "tinnhan_camxuc"):   # bước 5
                cn.execute(f"DELETE FROM {b} WHERE tinnhan_id IN {D}")
            for x in ds:   # bước 6
                timchu.xoa_tin(cn, x[0])
            giong = [(x[4],) for x in ds if x[4]]
            # bước 7: 01 lệnh xóa cả D – SQLite kiểm khóa ngoại tự trỏ `tra_loi_cho` ở CUỐI lệnh (mọi tin trỏ vào D cũng ∈ D: D là
            # đuôi cuộc) → không cần đặt trống trước, giữ luật R8 "0 lệnh sửa H08" (bài `test_pd81_h08_chi_ghi_them`)
            cn.execute(f"DELETE FROM tinnhan WHERE id IN {D}")
            cn.executemany("DELETE FROM giongnoi_luot WHERE id = ?", giong)   # bước 8: chữ đã nói
            cn.execute(f"DELETE FROM giongnoi_luot WHERE tin_id IN {D}")
            cn.execute("DELETE FROM _tua")
            cn.execute("COMMIT")   # bước 9
        except BaseException:
            if cn.in_transaction:
                cn.execute("ROLLBACK")
            raise
    finally:
        cn.close()
    so_tep, phu_luot, ma_dx = 0, set(), set()
    for _id, _vai, tep_json, phu_json, _g in ds:
        try:
            tep = json.loads(tep_json) if tep_json else []
        except ValueError:
            tep = []
        so_tep += len(tep) if isinstance(tep, list) else 0
        phu = _doc_phu(phu_json) or {}
        if isinstance(phu.get("luot_goc"), str):
            phu_luot.add(phu["luot_goc"])
        if phu.get("loai") in (PHU_DXK, PHU_KET_DXK) and isinstance(phu.get("ma_dx"), str):
            ma_dx.add(phu["ma_dx"])
    try:
        ds_luot = _luot_cua_tin(ht, {x[0] for x in ds}, phu_luot, thumuc)
    except Exception:  # noqa: BLE001
        log.warning("Tua lại: chưa đọc được G02 để dọn thư mục lượt", exc_info=True)
        ds_luot = set(phu_luot)
    _don_sau_tua(ht, {"link": link, "link_thuhoi": thuhoi, "tin": [x[0] for x in ds], "ai": [x[0] for x in ds if x[1] == "ai"], "luot": ds_luot,
                      "ma_dx": ma_dx}, thumuc)
    try:   # bước 12: cuộc, số tin, số tệp – không nội dung
        nhatky.ghi(luot.LOAI, "tua_lai", f"cuộc {ht} · {len(ds):02d} tin · {so_tep:02d} tệp", nguoi_id=nguoidung_id, thumuc=thumuc)
    except Exception:  # noqa: BLE001
        log.warning("Tua lại: chưa ghi được F04", exc_info=True)
    return {"da_xoa": len(ds)}


CHU_TUA_400 = 'Chỉ tua lại được từ câu hỏi. Bấm "Tua lại từ câu này" dưới câu hỏi cần sửa.'   # QĐ752 (anh duyệt cột A 04/12/2026 23:48)


# ---------------- 0.11.0 P16 T7-03 – PD58 cảm xúc A25 (QĐ434; CDA phiếu 23 mục 38.2 L-P16-8, 38.4 điểm 1; CPO H-P16-1-TL) ----------------
CAM_XUC = ("like", "love", "haha", "wow", "sad", "angry")   # 06 cảm xúc như mã gốc `dashboard/reactions.js` 35–42
_MA_GUI = re.compile(r"[0-9A-Za-z_-]{16,40}")
CHU_CX_400 = "Chưa ghi được cảm xúc này. Tải lại trang rồi chọn lại."   # QĐ752


class TrungMaGui(Exception):
    """A25: mã gửi đã là mã của dòng cảm xúc khác (khác tin / khác người) → 409 (như mã gốc nonce của tin khác)."""


def cam_xuc(tin_id: str, nguoidung_id: str, bieutuong, ma_gui, thumuc=None) -> dict:
    """A25: đặt / đổi / bỏ (None) cảm xúc của người dùng trên 01 tin AI. H21 01 dòng / người / tin, bỏ = `bieutuong` trống (giữ
    dòng), `ghichu` trống (lý do – 0.14.0). `id` dòng = mã gửi gần nhất; trong `BEGIN IMMEDIATE`: mã là `id` dòng khác → TrungMaGui;
    chưa có dòng → INSERT; `id` == mã → gửi lại: trả trạng thái hiện tại, 0 ghi; mã khác → chép dòng sang `id` mới (giữ mọi cột cũ,
    đổi `bieutuong`, `cap_nhat_luc`) rồi xóa dòng `id` cũ – cùng giao dịch (đổi khóa chính được: 0 bảng trỏ tới H21.id; không dùng
    lệnh sửa dòng vì bài gác H08 chỉ ghi thêm dò chuỗi lệnh sửa bảng tin nhắn trong mã máy chủ). Giá trị ngoài 06 / mã sai dạng → ValueError (400); tin không có, không phải tin AI, cuộc người khác hoặc ở mục
    Đã xóa → LookupError (404). Giới hạn đã biết (CDA): gửi lại MỘT MÃ CŨ hơn mã gần nhất ghi như lần mới."""
    if (bieutuong is not None and bieutuong not in CAM_XUC) or not isinstance(ma_gui, str) or not _MA_GUI.fullmatch(ma_gui):
        raise ValueError(CHU_CX_400)
    cn = ketnoi.mo("Bot", thumuc)
    try:
        cn.execute("BEGIN IMMEDIATE")
        try:
            r = cn.execute("SELECT t.vai, h.nguoidung_id, h.trangthai, h.id FROM tinnhan t JOIN hoithoai h ON h.id = t.hoithoai_id"
                           " WHERE t.id = ? AND h.loai = 'troly'", (tin_id,)).fetchone()
            if not r or r[0] != "ai" or r[1] != nguoidung_id or r[2] == "daxoa":
                raise LookupError("khong_co")
            cu = cn.execute("SELECT tinnhan_id, nguoidung_id FROM tinnhan_camxuc WHERE id = ?", (ma_gui,)).fetchone()
            if cu and (cu[0] != tin_id or cu[1] != nguoidung_id):
                raise TrungMaGui("trung")
            dong = cn.execute("SELECT id, bieutuong FROM tinnhan_camxuc WHERE tinnhan_id = ? AND nguoidung_id = ?"
                              " ORDER BY rowid LIMIT 1", (tin_id, nguoidung_id)).fetchone()
            luc = muigio.gio_luu()
            if dong is None:
                cn.execute("INSERT INTO tinnhan_camxuc (id, tinnhan_id, nguoidung_id, bieutuong, tao_luc, cap_nhat_luc)"
                           " VALUES (?, ?, ?, ?, ?, ?)", (ma_gui, tin_id, nguoidung_id, bieutuong, luc, luc))
            elif dong[0] == ma_gui:
                bieutuong = dong[1]   # gửi lại cùng mã: trả trạng thái hiện tại, không ghi
            else:
                cn.execute("INSERT INTO tinnhan_camxuc (id, tinnhan_id, nguoidung_id, bieutuong, ghichu, trangthai_xuly, xuly_ghichu,"
                           " caitien_id, tao_luc, cap_nhat_luc) SELECT ?, tinnhan_id, nguoidung_id, ?, ghichu, trangthai_xuly, xuly_ghichu,"
                           " caitien_id, tao_luc, ? FROM tinnhan_camxuc WHERE id = ?", (ma_gui, bieutuong, luc, dong[0]))
                cn.execute("DELETE FROM tinnhan_camxuc WHERE id = ?", (dong[0],))
            cn.execute("COMMIT")
            da_ghi = dong is None or dong[0] != ma_gui
        except BaseException:
            if cn.in_transaction:
                cn.execute("ROLLBACK")
            raise
    finally:
        cn.close()
    loai = suviec.CAMXUC_LOAI.get(bieutuong) if da_ghi else None
    if loai:   # 0.12.3 T123-03 (QĐ492; Thiết kế 1.4): 👍 / 👎 → T01, 01 dòng / loại / tin; chỉ mã tin, 0 chữ (QĐ98)
        suviec.ghi_nen(loai, "trochuyen", "tinnhan", tin_id, r[3], thumuc)
    return {"bieutuong": bieutuong}


# ---------------- 0.11.0 P18 T9-02 – PD67 J04 ghim tin (QĐ557 J04; CDA phiếu 23 mục 62.2 M3 = B, 62.3 M7 = A, 62.4, 70) ----------------
TRAN_GHIM = 100        # PD67: trần ghim hiệu lực / cuộc (G1)
CHU_GHIM_TOI_DA = 600  # A30: chữ tin trên thanh ghim
# ghim hiệu lực của 01 cuộc: JOIN H08 theo cuộc (ghim chỉ còn khi tin còn); H13 không có chỉ mục `tinnhan_id` – chấp nhận (M6, 62.4 (9))
_SQL_GHIM = ("SELECT {cot} FROM tinnhan_dau d JOIN tinnhan t ON t.id = d.tinnhan_id"
             " WHERE t.hoithoai_id = ? AND d.loai = 'ghim' AND d.go_luc IS NULL")


class GhimLoi(Exception):
    """A29 → 409 `{"detail": ma, "ma": ma}`: `chi_tra_loi` (tin không phải câu trả lời có chữ) · `ghim_day` (cuộc đủ 100 ghim)."""

    def __init__(self, ma: str):
        super().__init__(ma)
        self.ma = ma


def ghim_tin(tin_id: str, nguoidung_id: str, ghim, len_dau: bool = False, thumuc=None) -> dict:
    """A29: ghim (`ghim` True) / bỏ ghim (False) / đưa lên đầu (`len_dau`) 01 tin AI. 01 `BEGIN IMMEDIATE`, đọc tin TRONG giao dịch
    (không chen được với tua lại – khóa ngoại H13 → H08 không bị kích, CDA 70 S5): kiểm chủ như A25 (tin không có, người khác,
    cuộc Đã xóa → LookupError 404) · tin không phải `ai` hoặc chữ rỗng → GhimLoi `chi_tra_loi` (M3 = B) · ghim lại tin đã ghim /
    bỏ ghim tin chưa ghim → trả trạng thái hiện tại, 0 ghi (M5) · ghim mới khi cuộc đã có 100 ghim hiệu lực → GhimLoi `ghim_day`,
    0 dòng · bỏ ghim = điền `go_luc` (giữ dòng, 0 xóa) · đưa lên đầu tin đã ghim = điền `go_luc` dòng cũ + 01 dòng mới (không tính
    thêm vào trần); tin chưa ghim = ghim mới đứng đầu (áp trần – 62.4 (4), như mã tham khảo: ghim rồi đặt giờ mới). 0 dòng F04."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        cn.execute("BEGIN IMMEDIATE")
        try:
            r = cn.execute("SELECT t.vai, t.noidung, t.hoithoai_id, h.nguoidung_id, h.trangthai FROM tinnhan t"
                           " JOIN hoithoai h ON h.id = t.hoithoai_id WHERE t.id = ? AND h.loai = 'troly'", (tin_id,)).fetchone()
            if not r or r[3] != nguoidung_id or r[4] == "daxoa":
                raise LookupError("khong_co")
            if r[0] != "ai" or not str(r[1] or "").strip():
                raise GhimLoi("chi_tra_loi")
            cu = [x[0] for x in cn.execute("SELECT id FROM tinnhan_dau WHERE tinnhan_id = ? AND loai = 'ghim' AND go_luc IS NULL",
                                           (tin_id,))]
            co, moi = bool(cu), bool(len_dau or ghim)
            if len_dau or moi != co:   # còn lại (M5): ghim lại tin đã ghim / bỏ ghim tin chưa ghim → 0 ghi
                if moi and not co and cn.execute(_SQL_GHIM.format(cot="count(*)"), (r[2],)).fetchone()[0] >= TRAN_GHIM:
                    raise GhimLoi("ghim_day")
                luc = muigio.gio_luu()
                for x in cu:
                    cn.execute("UPDATE tinnhan_dau SET go_luc = ? WHERE id = ?", (luc, x))
                if moi:
                    cn.execute("INSERT INTO tinnhan_dau (id, tinnhan_id, loai, dat_luc, go_luc, nguoi_id)"
                               " VALUES (?, ?, 'ghim', ?, NULL, ?)", (maso.tao(), tin_id, luc, nguoidung_id))
                co = moi
            cn.execute("COMMIT")
        except BaseException:
            if cn.in_transaction:
                cn.execute("ROLLBACK")
            raise
    finally:
        cn.close()
    if co:   # 0.12.3 T123-03 (QĐ492; Thiết kế 1.4): ghim → T01 `anh_ghim`, 01 dòng / tin (khóa chống trùng); 0 chữ (QĐ98)
        suviec.ghi_nen("anh_ghim", "trochuyen", "tinnhan", tin_id, r[2], thumuc)
    return {"ghim": co}


def ds_ghim(hoithoai_id: str, nguoidung_id: str, thumuc=None) -> dict:
    """A30: ghim hiệu lực của cuộc, mới nhất trước (số giây `dat_luc`, cùng giây → dòng ghi sau), ≤ 100, `chu` ≤ 600 ký tự. Kiểm chủ
    như xem cuộc (`_cuoc_cua`): cuộc Đã xóa vẫn xem (chỉ đọc); không có / người khác → LookupError (404)."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        _cuoc_cua(cn, hoithoai_id, nguoidung_id)
        ds = cn.execute(_SQL_GHIM.format(cot=f"d.tinnhan_id, substr(t.noidung, 1, {CHU_GHIM_TOI_DA}), d.dat_luc")
                        + f" ORDER BY {_GIAY.format('d.dat_luc')} DESC, d.rowid DESC LIMIT ?", (hoithoai_id, TRAN_GHIM)).fetchall()
    finally:
        cn.close()
    return {"ds": [{"tin_id": a, "chu": b, "dat_luc": c} for a, b, c in ds]}


def danh_dau_doc(hoithoai_id: str, nguoidung_id: str, doc: bool, thumuc=None) -> dict:
    """A34: đã đọc → `doc_luc` = bây giờ; chưa đọc → xóa `doc_luc`. Không đổi `trangthai`."""
    def lam(cn, _h):
        luc = muigio.gio_luu() if doc else None
        cn.execute("UPDATE hoithoai SET doc_luc = ? WHERE id = ?", (luc, hoithoai_id))
        return {"doc_luc": luc}
    return _sua_cuoc(hoithoai_id, nguoidung_id, lam, thumuc)


def _nhom_cua(cn, nhom_id, nguoidung_id: str) -> None:
    r = cn.execute("SELECT nguoidung_id FROM nhom_trochuyen WHERE id = ? AND (trangthai IS NULL OR trangthai != 'daxoa')",
                   (nhom_id,)).fetchone()
    if not r or r[0] != nguoidung_id:
        raise LookupError("khong_co")


def chuyen_nhom(hoithoai_id: str, nguoidung_id: str, nhom_id: str | None, thumuc=None) -> dict:
    """A09 `/trochuyen/{ma}/nhom`: chuyển cuộc vào thư mục của mình (H15) hoặc ra ngoài (None)."""
    def lam(cn, _h):
        if nhom_id is not None:
            _nhom_cua(cn, nhom_id, nguoidung_id)
        cn.execute("UPDATE hoithoai SET nhom_id = ? WHERE id = ?", (nhom_id, hoithoai_id))
        return {"nhom_id": nhom_id}
    return _sua_cuoc(hoithoai_id, nguoidung_id, lam, thumuc)


def _ten_nhom(ten, icon) -> tuple[str, str | None]:
    t = str(ten or "").strip()
    if not t or len(t) > TEN_NHOM_TOIDA:
        raise ValueError("Tên thư mục dài 01–80 ký tự")
    if icon is not None and not (isinstance(icon, str) and _ICON_NHOM.fullmatch(icon)):
        raise ValueError("Icon không hợp lệ")
    return t, icon


def _mot_nhom(cn, nhom_id: str) -> dict:
    r = cn.execute("SELECT id, ten, icon, thutu, ghim_luc FROM nhom_trochuyen WHERE id = ?", (nhom_id,)).fetchone()
    return dict(zip(("id", "ten", "icon", "thutu", "ghim_luc"), r))


def ds_nhom(nguoidung_id: str, thumuc=None) -> dict:
    """A09: thư mục của người dùng (thứ tự đã sắp, rồi tạo trước) + số cuộc HIỆN khi lọc thư mục đó – cùng điều kiện danh sách
    chính `trang_danh_sach` (cuộc trợ lý của người dùng, trạng thái 'dung'; bỏ Lưu trữ / Đã xóa – CDA phiếu 23 mục 20 K4).
    0.12.4 T124-09 (QĐ834): thêm `ghim_luc`; thư mục chưa sắp tay → thư mục ghim đứng trước (ghim trước đứng trên), rồi tạo
    trước – cùng khuôn thứ tự project của mã tham khảo (thứ tự tay, rồi ghim, rồi còn lại)."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        return {"nhom": [dict(zip(("id", "ten", "icon", "thutu", "ghim_luc", "so"), r)) for r in cn.execute(
            "SELECT n.id, n.ten, n.icon, n.thutu, n.ghim_luc, (SELECT COUNT(*) FROM hoithoai h WHERE h.nhom_id = n.id"
            f" AND h.nguoidung_id = n.nguoidung_id AND h.loai = 'troly' AND {_dk_trangthai('dung')}) FROM nhom_trochuyen n"
            " WHERE n.nguoidung_id = ? AND (n.trangthai IS NULL OR n.trangthai != 'daxoa')"
            " ORDER BY (n.thutu IS NULL), n.thutu, (n.ghim_luc IS NULL), n.ghim_luc, n.rowid", (nguoidung_id,))]}
    finally:
        cn.close()


def tao_nhom(nguoidung_id: str, ten, icon=None, thumuc=None) -> dict:
    t, icon = _ten_nhom(ten, icon)
    ma, luc = maso.tao(), muigio.gio_luu()
    cn = ketnoi.mo("Bot", thumuc)
    try:
        cn.execute("INSERT INTO nhom_trochuyen (id, ten, icon, nguoidung_id, trangthai, tao_luc, cap_nhat_luc)"
                   " VALUES (?, ?, ?, ?, 'dung', ?, ?)", (ma, t, icon, nguoidung_id, luc, luc))
        return {"nhom": _mot_nhom(cn, ma)}
    finally:
        cn.close()


def doi_ten_nhom(nhom_id: str, nguoidung_id: str, ten, icon=None, thumuc=None) -> dict:
    """Đổi tên (+ icon). 0.12.4 T124-09 (QĐ851, CPO 12/12): ten = None và có icon → chỉ đổi icon, tên giữ nguyên trong bảng."""
    chi_icon = ten is None and icon is not None
    t, icon = _ten_nhom("x" if chi_icon else ten, icon)
    cn = ketnoi.mo("Bot", thumuc)
    try:
        _nhom_cua(cn, nhom_id, nguoidung_id)
        if chi_icon:
            cn.execute("UPDATE nhom_trochuyen SET icon = ?, cap_nhat_luc = ? WHERE id = ?", (icon, muigio.gio_luu(), nhom_id))
        else:
            cn.execute("UPDATE nhom_trochuyen SET ten = ?, icon = COALESCE(?, icon), cap_nhat_luc = ? WHERE id = ?",
                       (t, icon, muigio.gio_luu(), nhom_id))
        return {"nhom": _mot_nhom(cn, nhom_id)}
    finally:
        cn.close()


def ghim_nhom(nhom_id: str, nguoidung_id: str, bat: bool, thumuc=None) -> dict:
    """0.12.4 T124-09 (QĐ834 "ghim"): ghim → `ghim_luc` (cột có sẵn, 0 cột mới); bỏ ghim → NULL. Không phải thư mục của mình
    / đã xóa → 404 (`_nhom_cua`)."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        _nhom_cua(cn, nhom_id, nguoidung_id)
        luc = muigio.gio_luu() if bat else None
        cn.execute("UPDATE nhom_trochuyen SET ghim_luc = ?, cap_nhat_luc = ? WHERE id = ?", (luc, muigio.gio_luu(), nhom_id))
        return {"nhom": _mot_nhom(cn, nhom_id)}
    finally:
        cn.close()


def xoa_nhom(nhom_id: str, nguoidung_id: str, thumuc=None) -> dict:
    """Xóa thư mục: các cuộc trong thư mục ra ngoài (giữ nguyên cuộc); dòng H15 đánh 'daxoa' (không DELETE – bảng tài liệu /
    đã học của Project trỏ tới H15 bằng khóa ngoại)."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        cn.execute("BEGIN IMMEDIATE")
        try:
            _nhom_cua(cn, nhom_id, nguoidung_id)
            so = cn.execute("UPDATE hoithoai SET nhom_id = NULL WHERE nhom_id = ?", (nhom_id,)).rowcount
            cn.execute("UPDATE nhom_trochuyen SET trangthai = 'daxoa', cap_nhat_luc = ? WHERE id = ?", (muigio.gio_luu(), nhom_id))
            cn.execute("COMMIT")
        except BaseException:
            cn.execute("ROLLBACK")
            raise
    finally:
        cn.close()
    return {"so_cuoc": so}


def thutu_nhom(nguoidung_id: str, ma: list, thumuc=None) -> dict:
    ma = _ds_ma(ma)
    cn = ketnoi.mo("Bot", thumuc)
    try:
        cn.execute("BEGIN IMMEDIATE")
        try:
            for x in ma:
                _nhom_cua(cn, x, nguoidung_id)
            for i, x in enumerate(ma):
                cn.execute("UPDATE nhom_trochuyen SET thutu = ? WHERE id = ?", (i + 1, x))
            cn.execute("COMMIT")
        except BaseException:
            cn.execute("ROLLBACK")
            raise
    finally:
        cn.close()
    return {"so": len(ma)}


# ---------------- Xóa hẳn sau 30 ngày (QĐ201, QĐ438, Q2-32; CDA phiếu 23 mục 16.2; CPO T504-LECH-TL A) ----------------
# Tệp phiên Claude của cuộc (H14 `phien_cli`): chỉ xóa khi cờ BẬT – bật sau khi lượt B đo đúng đường tệp trên máy chủ (CPO
# TEP-PHIEN-TL); TẮT thì CLI Claude tự xóa tệp phiên sau 30 ngày (mặc định `cleanupPeriodDays`, tài liệu chính thức).
XOA_PHIEN_CLI_BAT = False
_MA_PHIEN = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")   # `session_id` Claude (UUID)
_BANG_THEO_TIN = ("tinnhan_dau", "tacdong_ai", "tinnhan_camxuc")
_BANG_THEO_CUOC = ("chiase_lienket", "cuoc_goi", "tailieu_gan", "nhom_dahoc", "muctieu")


def _thumuc_claude() -> list[Path]:
    """Thư mục cấu hình Claude có thể giữ phiên: biến CLAUDE_CONFIG_DIR (tài khoản 01 – image đặt), thư mục gói
    (`IGM360_THUMUC_CLAUDE` / mặc định) và các thư mục con `taikhoan_NN` (tài khoản 02 trở đi – `dangnhap_goi.thu_muc`)."""
    from maychu.hethong.mohinh import dangnhap_goi
    goc = Path(os.environ.get("IGM360_THUMUC_CLAUDE", dangnhap_goi.GOI["claude"]["thumuc"]))
    ds = [Path(os.environ["CLAUDE_CONFIG_DIR"])] if os.environ.get("CLAUDE_CONFIG_DIR") else []
    ds.append(goc)
    if goc.is_dir():
        ds += sorted(p for p in goc.glob("taikhoan_[0-9][0-9]") if p.is_dir())
    return list(dict.fromkeys(ds))


def _tep_phien_claude(ma_phien) -> list[Path]:
    """Tệp `<thư mục Claude>/projects/*/<mã phiên>.jsonl` – tên chỉ ghép từ mã đúng dạng UUID (0 ghép chữ lạ vào đường)."""
    if not isinstance(ma_phien, str) or not _MA_PHIEN.fullmatch(ma_phien):
        return []
    return [p for g in _thumuc_claude() for p in (g / "projects").glob(f"*/{ma_phien}.jsonl") if p.is_file() and not p.is_symlink()]


def _xoa_phien_cuoc(hoithoai_id: str, thumuc=None) -> None:
    """H14 `phien_cli` của cuộc: tệp phiên Claude theo mã phiên (chỉ khi `XOA_PHIEN_CLI_BAT`) rồi dòng H14 (Viecnen)."""
    cn = ketnoi.mo("Viecnen", thumuc)
    try:
        phien = [r[0] for r in cn.execute("SELECT ma_phien FROM phien_cli WHERE doituong_loai = 'hoithoai' AND doituong_id = ?",
                                          (hoithoai_id,))]
        if XOA_PHIEN_CLI_BAT:
            for m in phien:
                for p in _tep_phien_claude(m):
                    p.unlink(missing_ok=True)
        cn.execute("DELETE FROM phien_cli WHERE doituong_loai = 'hoithoai' AND doituong_id = ?", (hoithoai_id,))
    finally:
        cn.close()


def _xoa_tep_dx_cuoc(hoithoai_id: str, thumuc=None) -> None:
    """Tệp đề xuất / tệp dấu kết quả kỹ năng (`_dexuat_kynang/*.json`) có `hoithoai_id` = cuộc."""
    dx = kynang.thumuc_dx_kynang(thumuc)
    for p in (sorted(dx.glob("*.json")) if dx.is_dir() else ()):
        try:
            d = json.loads(p.read_text(encoding="utf-8")) if not p.is_symlink() else None
        except (OSError, ValueError):
            continue
        if isinstance(d, dict) and d.get("hoithoai_id") == hoithoai_id:
            p.unlink(missing_ok=True)


def _xoa_tep_link_cuoc(hoithoai_id: str, thumuc=None) -> None:
    """T6-05: xóa `chiase_tep/<id link>/` của mọi dòng H18 của cuộc; lỗi → ném (H07 còn 'daxoa' → vòng dọn sau làm lại)."""
    from maychu.hethong.mohinh import chiase
    cn = ketnoi.mo("Bot", thumuc)
    try:
        ds = [x[0] for x in cn.execute("SELECT id FROM chiase_lienket WHERE hoithoai_id = ?", (hoithoai_id,))]
    finally:
        cn.close()
    for i in ds:
        chiase.xoa_tep_link(i, thumuc, nem=True)


def xoa_han(hoithoai_id: str, thumuc=None) -> None:
    """Xóa hẳn 01 cuộc 'daxoa' (CDA 16.2). CDA N-C5a-1 (phiếu 23 mục 17): phần NGOÀI Bot làm TRƯỚC – tệp phiên Claude theo H14
    (cờ) + dòng H14, tệp đề xuất / dấu của cuộc; lỗi ở đây → ném lỗi, H07 còn 'daxoa' → vòng dọn sau gặp lại, làm tiếp. Giao
    dịch Bot SAU CÙNG, đúng thứ tự khóa ngoại – (1) cắt bản tóm + `tomtat_den_tin_id`, (2) chỉ mục tìm chữ từng tin, (3) bảng trỏ
    tới tin + `chiase_lienket` (H18 – link thu hồi), (4) bảng trỏ tới cuộc, (5) H08, (6) H07.
    0.11.1 T10-11c (QĐ201, QĐ450 bảng 9; CDA 84 (1), 84.2): `secure_delete` như tua lại; H11 của cuộc (theo `giongnoi_id` + mã
    tin, lấy TRƯỚC khi xóa H08) xóa SAU H08 (H08 trỏ H11); H11 không gắn tin của cuộc (H03) không đụng."""
    _xoa_phien_cuoc(hoithoai_id, thumuc)
    _xoa_tep_dx_cuoc(hoithoai_id, thumuc)
    tepcuoc.xoa_cuoc(hoithoai_id, thumuc)   # T1210-15 (QĐ1111): trước Bot – lỗi thì cuộc còn dòng, vòng mỗi giờ làm lại
    _xoa_tep_link_cuoc(hoithoai_id, thumuc)   # T6-05 (CDA phiếu 23 mục 30): NGOÀI Bot, trước Bot (N-C5a-1)
    cn = ketnoi.mo("Bot", thumuc)
    try:
        cn.execute("PRAGMA secure_delete = ON")   # T10-11c (CDA 84.2): chữ đã xóa ghi đè số 0
        cn.execute("BEGIN IMMEDIATE")
        try:
            cn.execute("CREATE TEMP TABLE IF NOT EXISTS _xoa_h11 (id TEXT PRIMARY KEY)")
            cn.execute("DELETE FROM _xoa_h11")
            cn.execute("INSERT OR IGNORE INTO _xoa_h11 (id) SELECT giongnoi_id FROM tinnhan WHERE hoithoai_id = ?"
                       " AND giongnoi_id IS NOT NULL", (hoithoai_id,))
            cn.execute("CREATE TEMP TABLE IF NOT EXISTS _xoa_tin (id TEXT PRIMARY KEY)")
            cn.execute("DELETE FROM _xoa_tin")
            cn.execute("INSERT INTO _xoa_tin (id) SELECT id FROM tinnhan WHERE hoithoai_id = ?", (hoithoai_id,))
            cn.execute("UPDATE hoithoai SET tomtat = NULL, tomtat_den_tin_id = NULL WHERE id = ?", (hoithoai_id,))
            for (t,) in cn.execute("SELECT id FROM tinnhan WHERE hoithoai_id = ?", (hoithoai_id,)).fetchall():
                timchu.xoa_tin(cn, t)
            for b in _BANG_THEO_TIN:
                cn.execute(f"DELETE FROM {b} WHERE tinnhan_id IN (SELECT id FROM tinnhan WHERE hoithoai_id = ?)", (hoithoai_id,))
            for b in _BANG_THEO_CUOC:
                cn.execute(f"DELETE FROM {b} WHERE hoithoai_id = ?", (hoithoai_id,))
            cn.execute("DELETE FROM tinnhan WHERE hoithoai_id = ?", (hoithoai_id,))
            cn.execute("DELETE FROM giongnoi_luot WHERE id IN (SELECT id FROM _xoa_h11) OR tin_id IN (SELECT id FROM _xoa_tin)")
            cn.execute("DELETE FROM _xoa_h11")
            cn.execute("DELETE FROM _xoa_tin")
            cn.execute("DELETE FROM hoithoai WHERE id = ?", (hoithoai_id,))
            cn.execute("COMMIT")
        except BaseException:
            cn.execute("ROLLBACK")
            raise
    finally:
        cn.close()


def don_cuoc_da_xoa(thumuc=None) -> int:
    """Vòng dọn mỗi giờ (`giamsat/lich.py`): cuộc 'daxoa' có `xoa_luc` cách bây giờ ≥ 30 ngày (so SỐ GIÂY – chuỗi có thể
    viết theo độ lệch khác) → `xoa_han`. Lỗi 01 cuộc không chặn cuộc khác (lượt sau thử lại). Trả số cuộc đã xóa hẳn.
    T7-02 (NÊN CDA phiếu 23 mục 38.4 điểm 4): đang chờ kiểm sau cập nhật → bỏ qua lượt này (lượt mỗi giờ sau làm)."""
    from maychu.hethong import antoan
    if antoan.dang_cho_kiem(thumuc):
        return 0
    bay = muigio.bay().timestamp()
    cn = ketnoi.mo("Bot", thumuc)
    try:
        ds = cn.execute("SELECT id, xoa_luc FROM hoithoai WHERE trangthai = 'daxoa'").fetchall()
    finally:
        cn.close()
    so = 0
    for ma, luc in ds:
        x = _giay(luc)
        if x is None or bay - x < GIU_DA_XOA:
            continue
        try:
            xoa_han(ma, thumuc)
            so += 1
        except Exception:  # noqa: BLE001
            log.warning("Chưa xóa hẳn được cuộc trò chuyện đã xóa quá 30 ngày", exc_info=True)
    return so
