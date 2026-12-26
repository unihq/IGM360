"""Ghép lời dặn cho mọi lượt AI (T23; QĐ602, QĐ603, QĐ604, QĐ614, QĐ617; phiếu dựng 0.11.0 PD10, PD11).

Thứ tự lớp theo `Quytac_Chung_AI.md` mục "Cách dùng" (tài liệu thiết kế nội bộ, hỏi người giữ):
  (1) bộ quy tắc chung (phần cắt gửi AI – PD25, P7) + danh sách kỹ năng (01 dòng / kỹ năng – PD32, P8);
  (2) hồ sơ người dùng (trường gọi / xưng / lúc đặt + phần tự do rút gọn 4.000 ký tự – PD13, P4);
  (3) Bộ não của cuộc – KHÔNG có ở 0.11.0 (dời tới 0.12.0, R5);
  (4) lời dặn riêng của việc;
  (5) ngày giờ đi RIÊNG ở đầu tin (`dong`), không nằm trong phần cố định (Phần 8 điểm 2).
Phần cố định (`codinh`) = (1) + (2) + (4), giữ nguyên từng byte giữa các lượt khi nguồn không đổi (bộ nhớ đệm, QĐ617).

Lớp (1) từ P8: `nap_quytac` (lõi – PD25) + `nap_kynang` (danh sách kỹ năng – PD32). Lớp (4) còn là CHỖ CẮM (rỗng).
Chưa có bộ quy tắc chung → `mac_dinh = True` (màn 27 hiện QĐ641 (06) "AI đang theo phần cố định").
Lớp (2) từ P4 (PD13): `nap_hoso` đọc hồ sơ theo mã A18 – đầu tệp gọi / xưng / lúc đặt luôn gửi đủ, phần tự do qua
`hoso.phan_gui` (mức 4.000), vượt thì thêm 01 dòng báo số ký tự chưa gửi (Bổ sung QĐ614 (2), (3)).

Tệp lời dặn của Claude (CDA-S4): `<dữ liệu>/tam_luot/_loidan/<mã lượt>.md`, cạnh thư mục lượt, KHÔNG nằm trong thư mục
lượt; quyền 600; xóa ngay khi lượt gọi xong, `don_tam_luot` dọn tệp sót quá 03 ngày.
P6 (PD16, PD17, PD21): bố cục `tam_luot/` – `<mã lượt>/` (thư mục làm việc của lượt trò chuyện: tệp đính kèm + bản chữ),
`_loidan/` (tệp lời dặn), `_cho/<mã A18>/` (tệp tải lên chờ gắn); `don_tam_luot` dọn cả 03 loại sau 03 ngày, lịch gọi mỗi giờ.
"""
import json
import logging
import os
import re
import time
from datetime import datetime
from pathlib import Path

from maychu.dulieu import hoso, ketnoi, muigio

log = logging.getLogger("igm360.loidan")
TAM_LUOT = "tam_luot"
LOIDAN = "_loidan"
CHO = "_cho"   # PD17: tệp tải lên chờ gắn vào lượt
DUYET = "_duyet"   # 0.11.0 P19 PD77: thư mục dấu duyệt ghi tệp `tam_luot/_duyet/<mã lượt gốc>/` (700, tệp 600)
# 0.11.0 P12 PD40 (CPO N-C2-3 tách 02 thư mục đề xuất, CDA QD712-DL): bản đề xuất "AI sửa giúp" màn 27 – tệp tạm hạn 30 phút
# (`quytac.HAN_DE_XUAT`), vòng dọn 30 phút riêng `quytac.don_de_xuat`; vòng 03 ngày `don_tam_luot` CHỪA thư mục này
DEXUAT_SUA = "_dexuat_sua"
# 0.11.0 P21 T4-02 (QĐ711, QĐ712; PD102, PD103; CDA QD712-DL): đề xuất kỹ năng từ Trò chuyện (`kynang.de_xuat_tu_trochuyen`),
# hạn 03 ngày theo `het_han` TRONG TỆP; `don_tam_luot` dọn TỪNG TỆP quá hạn (`_don_dx_kynang`), không xóa cả cây
DEXUAT_KYNANG = "_dexuat_kynang"
CHUA_DON = (LOIDAN, CHO, DUYET, DEXUAT_SUA, DEXUAT_KYNANG)   # mục dưới `tam_luot/` không phải thư mục lượt (không xóa cả cây)
GIU_GIAY = 3 * 86400   # QĐ458: giữ tệp tạm 03 ngày
# 0.11.0 P19 PD86, PD84 (H2) – lớp (4) lời dặn riêng của Trò chuyện AI khi lượt được ghi / sửa tệp (PD99). Chữ gửi AI, phần cố
# định giữ từng byte (QĐ617).
# TAM P19-CHU – R07 cột A, chờ anh chốt (QĐ648)
CHU_DAN_DUYET = ("Ghi tệp, sửa tệp cần người dùng duyệt từng lần: mỗi lượt chỉ gọi 01 lần, chờ duyệt rồi mới gọi tiếp; chỉ"
                 " ghi trong thư mục của lượt.")
# TAM P19-CHU – R08 cột A, chờ anh chốt (QĐ648)
CHU_DAN_HTML = "Trang HTML phải tự chứa mã, kiểu và ảnh (ảnh dạng data:); không tải gì từ mạng."
# TAM P21-CHU – K19 cột A (CDO Danhsach_Chu_Tam_0110 mục 1g), chờ anh chốt (QĐ648). Chữ gửi AI, phần cố định lượt trò chuyện
CHU_DAN_KYNANG = (
    "Khi người dùng nhờ tạo hoặc nâng cấp kỹ năng (việc soạn kỹ năng ưu tiên hơn dặn dùng kỹ năng có sẵn): không làm theo các"
    " bước của kỹ năng đang có – chỉ đọc bản đang dùng (nếu có) để soạn bản mới; không ghi tệp; đặt ở cuối câu trả lời đúng 01"
    " khối mở bằng dòng 04 dấu huyền + igm360-kynang, đóng bằng dòng 04 dấu huyền. Trong khối là tệp đúng khuôn: kieu: kynang ·"
    " ma (chữ thường a–z, số 0–9, dấu -) · ten · mota (tối đa 150 ký tự) · khinao (đủ 03 phần) · rồi thân (tối đa 12.000 ký"
    " tự). Mỗi lần chỉ 01 kỹ năng. Nâng cấp: giữ nguyên ma; giữ ten, mota, khinao trừ khi người dùng xin đổi – không chắc thì để"
    " trống.")
_MA_LUOT = re.compile(r"[0-9A-Za-z_-]{1,64}")
# Lớp (2) – chữ gửi AI (không hiện trên màn; không đại từ làm nhãn – G04).
CHU_HOSO = {
    # Bổ sung QĐ598 (CPO áp 08 điểm suy thẳng CDA phiếu 17 mục 11.3, dòng "Lời dặn AI mỗi lượt") – nguyên văn
    "xungho": "Người dùng muốn được gọi là «{gọi}», phần mềm xưng «{xưng}»; người dùng đổi cách xưng hô thì xưng theo"
              " cách mới và chèn khối ẩn xưng hô",
    # CPO chốt CHU-P4-CHOT (CDO chữ P4 mục 1c (1)): câu dặn khối ẩn xưng hô – khuôn F04 khớp trochuyen.KHOI_XUNGHO,
    # TRUONG_XUNGHO; luật 01–02 tiếng như hoso.kiem_tu. Chữ gửi AI, giữ từng byte (QĐ617)
    "khoi": 'Chỉ khi người dùng đổi cách xưng hô (xưng khác, hoặc bảo muốn được gọi khác), đặt 01 khối ẩn ở dòng cuối câu trả lời, '
            'đúng khuôn <!--IGM360_XUNGHO {"goi": "…", "xung": "…"}-->, trong đó goi là cách gọi người dùng, xung là cách phần mềm tự xưng, mỗi bên 01–02 tiếng chỉ chữ cái; không nhắc tới khối này trong câu trả lời.',
    # TẠM – F05-1 (cột A CDO đề xuất, bảng chữ TẠM 0.11.0), chờ anh chốt cuối bản (QĐ690)
    "con": "Hồ sơ người dùng còn {n} ký tự chưa gửi do vượt mức {muc}.",
}


def _so(n: int) -> str:
    return f"{n:,}".replace(",", ".")


# ---- Chỗ cắm các lớp (phần sau thay hàm nạp; mặc định rỗng, không tự đặt nội dung)
def nap_quytac(loai_viec: str | None, thumuc: Path | None = None) -> str:
    """Lớp (1) phần lõi: bộ quy tắc chung đang dùng, đúng phần cắt gửi AI (PD25 `quytac.cat_phan_gui` – dòng tiêu đề +
    Phần 1–8). Chưa có tệp lõi → rỗng (`mac_dinh`)."""
    from maychu.hethong.mohinh import quytac
    chu = quytac.doc_loi(thumuc)
    return quytac.cat_phan_gui(chu) if chu else ""


def nap_kynang(loai_viec: str | None, thumuc: Path | None = None) -> str:
    """Lớp (1) phần sau lõi: danh sách kỹ năng 01 dòng / kỹ năng (PD32, Bổ sung QĐ616 – bắt buộc với cách D); giữ từng
    byte khi G13 không đổi. Lỗi đọc G13 không làm hỏng lượt AI (danh sách là phụ)."""
    try:
        from maychu.hethong.mohinh import kynang
        return kynang.danh_sach_loidan(thumuc)
    except Exception:  # noqa: BLE001
        log.warning("Chưa đọc được danh sách kỹ năng cho lời dặn", exc_info=True)
        return ""


def nap_hoso(nguoi_id: str | None, thumuc: Path | None = None) -> str:
    """Lớp (2): hồ sơ người dùng (PD13). Không rõ người (việc nền, Gọi thử) → rỗng. Chưa có tệp → mặc định "bạn / tôi".
    Thứ tự: dòng xưng hô · khuôn khối ẩn · đầu tệp (gọi, xưng, lúc đặt – luôn gửi) · phần tự do đã rút · dòng báo khi vượt.
    Chữ chỉ đổi khi tệp hồ sơ đổi → phần cố định giữ từng byte giữa các lượt (QĐ617)."""
    if not nguoi_id:
        return ""
    h = hoso.doc(nguoi_id, thumuc)
    g = hoso.phan_gui(h)
    _bao_chuong(nguoi_id, g, thumuc)
    dau = ["---", f"goi: {h['goi']}", f"xung: {h['xung']}"] + ([f"luc: {h['luc']}"] if h.get("luc") else []) + ["---"]
    dong = [hoso.ghep_xungho(CHU_HOSO["xungho"], h), CHU_HOSO["khoi"], *dau]
    if g["tudo"]:
        dong.append(g["tudo"])
    if g["con"]:
        dong.append(CHU_HOSO["con"].format(n=_so(g["con"]), muc=_so(hoso.MUC_GUI)))
    return "\n".join(dong)


def _bao_chuong(nguoi_id: str, g: dict, thumuc: Path | None) -> None:
    """PD13 (Bổ sung QĐ614 (4)): phát / đóng chuông hồ sơ vượt mức ngay lúc ghép lời dặn – đây là lúc quyết định phần
    gửi AI và bắt được cả hồ sơ sửa ngoài `ghi_xungho` (ghi xưng hô không đổi độ dài phần tự do). Lỗi chuông không làm
    hỏng lượt AI (không chặn lượt)."""
    try:
        from maychu.hethong.giamsat import thongbao
        thongbao.bao_hoso(nguoi_id, g["tong"], hoso.MUC_GUI, thumuc)
    except Exception:  # noqa: BLE001 - chuông là phụ, lượt AI chạy tiếp
        log.warning("Chưa ghi được chuông hồ sơ vượt mức", exc_info=True)


def nap_rieng(loai_viec: str | None, thumuc: Path | None = None) -> str:
    """Lớp (4): lời dặn riêng của việc (vd. Bộ quy tắc học). P3: chưa có việc nào → rỗng."""
    return ""


def them_dan_duyet(codinh: str | None) -> str:
    """P19 PD86, PD84 H2 (CDA SOAT-P19-MAYCHU Đ1): lượt Claude được ghi / sửa tệp → nối R07 + R08 vào CUỐI phần cố định (chỗ
    lớp (4), cách 01 dòng trống). Chỉ `congai._goi_claude_ld` gọi, theo ĐÚNG quyết định `ghi_tep` dùng cho cờ – lượt Codex,
    lượt không thư mục lượt không nhận. Phần cố định giữ từng byte theo từng trạng thái (QĐ617)."""
    return "\n\n".join(x for x in (codinh or "", CHU_DAN_DUYET + "\n" + CHU_DAN_HTML) if x)


# 0.11.0 P16 T7-03 (CPO T703-HOI-TL; QĐ434 "như mã gốc", BV #21): câu dặn AI xuất khối nút chọn nhanh – rút gọn từ mã gốc (Sổ nguồn gốc)
# `server/background_prompt.py` 75–80 (khối ẩn hỏi của mã gốc sau 01 câu hỏi, ≤ 04 lựa chọn, không có "Khác"); tên khối theo F04
# CDA. Đứng ngay sau K19 trong phần cố định của lượt TRÒ CHUYỆN (giữ từng byte giữa các lượt; không vào bộ quy tắc của anh).
# T7-07 cụm d (CDA phiếu 23 mục 45, CPO chốt B): khối {nhãn, câu hỏi, lựa chọn} như mã gốc `chat-ask.js` {header, question, options}.
CHU_DAN_CHONNHANH = (
    "Khi câu trả lời kết thúc bằng 01 câu hỏi để người dùng chọn hướng làm tiếp, được thêm ngay sau câu hỏi đúng 01 khối ẩn để"
    " giao diện hiện nút chọn nhanh: <!--IGM360_CHONNHANH {\"nhan\": \"<nhãn 02–04 tiếng theo nội dung câu hỏi>\", \"cau_hoi\":"
    " \"<câu hỏi ngắn>\", \"lua_chon\": [\"Lựa chọn 1\", \"Lựa chọn 2\"]}--> – nhãn viết hoa, tối đa 20 ký tự; câu hỏi tối đa 200"
    " ký tự; 02–04 lựa chọn, mỗi lựa chọn tối đa 40 ký tự, không thêm lựa chọn kiểu \"Ý khác\" (giao diện tự có)."
    " Không dùng khối này trong trường hợp khác.")
# 0.12.10 T1210-03 (QĐ1106): tin chỉ có tệp – câu dặn đứng thay câu hỏi trong câu gửi AI, không lưu vào tin, không hiện trên màn.
# Cách làm: Phần lấy từ mã nguồn bên thứ ba (commit 40774792; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md), `dashboard/app.js` 2213–2227 `tinDocFile` (than trống → thêm câu dặn), đổi ý: nói ngắn tệp có gì rồi hỏi.
CHU_DAN_TEP = (
    "(Người dùng chỉ gửi tệp đính kèm, chưa gõ câu nào. Đọc tệp, tóm tắt ngắn trong tệp có gì, rồi kết thúc bằng đúng 01 câu hỏi người"
    " dùng muốn làm gì với tệp, kèm khối nút chọn nhanh 02–04 lựa chọn hợp với nội dung tệp. Không dùng kỹ năng nào, chưa làm việc nào khác.)")
CHU_DAN_TC = CHU_DAN_KYNANG + "\n\n" + CHU_DAN_CHONNHANH   # phần dặn riêng lượt trò chuyện: K19 rồi câu dặn chọn nhanh

THU = ("Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật")   # như mã gốc `server/main.py` 37093


def dong_ngay_gio(thumuc: Path | None = None) -> str:
    """Lớp (5): ngày giờ theo múi đã chọn (QĐ636), đi riêng ở đầu tin. T7-03: định dạng như mã gốc `server/main.py` 37107–37108
    ("{Thứ}, dd/mm/YYYY HH:MM ({tên múi})", tên múi theo tệp định dạng ngày giờ của mã gốc 139–140) + giữ độ lệch UTC (CPO T703-HOI-TL)."""
    try:
        bay = muigio.bay_chon(thumuc)
    except Exception:  # noqa: BLE001 - chưa đọc được múi đã chọn: dùng giờ lưu +07:00
        bay = muigio.bay()
    lech = bay.strftime("%z")
    lech = f"UTC{lech[:3]}:{lech[3:]}" if lech else "UTC+07:00"
    ten = getattr(bay.tzinfo, "key", None)   # ZoneInfo có tên (Asia/Ho_Chi_Minh); múi dự phòng cố định thì chỉ có độ lệch
    return f"Ngày giờ hiện tại: {THU[bay.weekday()]}, {bay.strftime('%d/%m/%Y %H:%M')} ({ten + ', ' if ten else ''}{lech})"


def ghep(loai_viec: str | None, nguoi_id: str | None = None, thumuc: Path | None = None) -> dict:
    """{codinh, dong, mac_dinh}: `codinh` = lớp (1) + (2) + (4) theo đúng thứ tự, nối bằng 01 dòng trống;
    `dong` = lớp (5); `mac_dinh` = chưa có bộ quy tắc chung (AI theo phần cố định)."""
    quytac = nap_quytac(loai_viec, thumuc) or ""
    # P21 T4-07 PD111 (QĐ711 (1); D5, D8 A; CPO Q27-DAT): lượt trò chuyện – đoạn dặn soạn kỹ năng K19 đứng SAU lõi, TRƯỚC danh
    # sách kỹ năng (Q27) – ưu tiên hơn Q27; dùng chung Claude + Codex (exec, app-server) + khóa API; giữ từng byte giữa các lượt
    dan_kn = CHU_DAN_TC if loai_viec == "trochuyen" else ""   # T7-03: + câu dặn chọn nhanh ngay sau K19
    lop1 = "\n\n".join(x for x in (quytac, dan_kn, nap_kynang(loai_viec, thumuc) or "") if x)   # (1) = lõi + K19 + danh sách
    lop = [lop1, nap_hoso(nguoi_id, thumuc) or "", nap_rieng(loai_viec, thumuc) or ""]
    return {"codinh": "\n\n".join(x for x in lop if x), "dong": dong_ngay_gio(thumuc), "mac_dinh": not quytac}


def cau_codex(ld: dict | None, cau: str) -> str:
    """Codex `exec` / `app-server` không có cờ lời dặn hệ thống: ghép phần cố định rồi ngày giờ lên đầu câu."""
    if not ld:
        return cau
    return "\n\n".join(x for x in (ld.get("codinh"), ld.get("dong"), cau) if x)


def cau_claude(ld: dict | None, cau: str) -> str:
    """Claude: phần cố định đi qua `--append-system-prompt-file`; câu chỉ thêm ngày giờ ở đầu."""
    if not ld or not ld.get("dong"):
        return cau
    return ld["dong"] + "\n\n" + cau


def thumuc_tam(thumuc: Path | None = None) -> Path:
    """`<dữ liệu>/tam_luot/` (F06 CDA ĐÃ CHỐT cách 1): thư mục lượt, `_loidan/`, `_cho/` nằm dưới đây."""
    return (thumuc or ketnoi.thumuc_dulieu()) / TAM_LUOT


def thumuc_loidan(thumuc: Path | None = None) -> Path:
    return thumuc_tam(thumuc) / LOIDAN


def _kiem_ma(ma: str) -> str:
    if not isinstance(ma, str) or not _MA_LUOT.fullmatch(ma) or ma.startswith("_"):
        raise ValueError("mã không hợp lệ")
    return ma


def thumuc_luot(ma_luot: str, thumuc: Path | None = None) -> Path:
    """PD16: thư mục làm việc riêng của 01 lượt trò chuyện `<dữ liệu>/tam_luot/<mã lượt>/` (tệp đính kèm, bản chữ)."""
    return thumuc_tam(thumuc) / _kiem_ma(ma_luot)


def thumuc_cho(ma_nguoi: str, thumuc: Path | None = None) -> Path:
    """PD17 (góp ý CDA SOAT-PD-0110): tệp tải lên chờ gắn vào lượt `<dữ liệu>/tam_luot/_cho/<mã A18>/<băm>`."""
    return thumuc_tam(thumuc) / CHO / _kiem_ma(ma_nguoi)


def thumuc_duyet(ma_luot: str, thumuc: Path | None = None) -> Path:
    """P19 PD77: thư mục dấu duyệt ghi tệp của 01 lượt gốc `<dữ liệu>/tam_luot/_duyet/<mã lượt gốc>/` – NGOÀI thư mục lượt
    (luật `deny` cố định `Read(//…/tam_luot/_duyet/**)` – AI không đọc, không ghi được)."""
    return thumuc_tam(thumuc) / DUYET / _kiem_ma(ma_luot)


def _ghi_600(p: Path, chu: str) -> Path:
    tao_thumuc(p.parent)
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
        f.write(chu)
    try:
        os.chmod(p, 0o600)
    except OSError:
        pass
    return p


def doc_dang_cho(thumuc_dau: Path) -> str | None:
    """`tool_use_id` của lần gọi đang chờ duyệt (móc ghi `.dang_cho` tạo-độc-quyền – PD78)."""
    from maychu.hethong.mohinh import moc_duyet
    try:
        tid = (thumuc_dau / moc_duyet.DANG_CHO).read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return tid if moc_duyet.MA_LAN.fullmatch(tid) else None


def xoa_dang_cho(thumuc_dau: Path) -> None:
    """PTD-22 4.4 (3): máy chủ xóa tệp đánh dấu khi tin xin duyệt kết thúc (từ chối / hết hạn / gửi tin mới)."""
    from maychu.hethong.mohinh import moc_duyet
    try:
        (thumuc_dau / moc_duyet.DANG_CHO).unlink()
    except OSError:
        pass


def ghi_dau(thumuc_dau: Path, tool_use_id: str, dau: str) -> Path:
    """R11 (PD81 Cho phép): tệp dấu `<tool_use_id>` = băm, quyền 600; móc `allow` đúng 01 lần rồi xóa."""
    from maychu.hethong.mohinh import moc_duyet
    if not moc_duyet.MA_LAN.fullmatch(tool_use_id or ""):
        raise ValueError("mã lần gọi không hợp lệ")
    return _ghi_600(thumuc_dau / tool_use_id, dau)


def ghi_tuchoi(thumuc_dau: Path, tool_use_id: str, loi: str) -> Path:
    """PD81 Từ chối: `<tool_use_id>.tuchoi` = lời từ chối gửi AI (PD78 nhánh 3)."""
    from maychu.hethong.mohinh import moc_duyet
    if not moc_duyet.MA_LAN.fullmatch(tool_use_id or ""):
        raise ValueError("mã lần gọi không hợp lệ")
    return _ghi_600(thumuc_dau / (tool_use_id + moc_duyet.DUOI_TUCHOI), loi)


DA_CHO = "da_cho.jsonl"   # tệp AI đã được cho phép ghi / sửa trong chuỗi lượt (PD83: `tep_json` tin AI của lượt chạy tiếp)


def ghi_da_cho(thumuc_dau: Path, ten_tuongdoi: str) -> None:
    tao_thumuc(thumuc_dau)
    p = thumuc_dau / DA_CHO
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    with os.fdopen(fd, "a", encoding="utf-8", newline="") as f:
        f.write(ten_tuongdoi.replace("\n", " ") + "\n")


def doc_da_cho(thumuc_dau: Path) -> list[str]:
    try:
        ds = (thumuc_dau / DA_CHO).read_text(encoding="utf-8").splitlines()
    except OSError:
        return []
    ra = []
    for x in ds:
        if x and x not in ra:
            ra.append(x)
    return ra


def tao_thumuc(p: Path) -> Path:
    """Tạo thư mục quyền 700 (cả `tam_luot/` và thư mục cha trực tiếp)."""
    p.mkdir(parents=True, exist_ok=True)
    for x in (p.parent, p):
        try:
            os.chmod(x, 0o700)
        except OSError:
            pass
    return p


def duong_tep(ma_luot: str, thumuc: Path | None = None) -> Path:
    if not isinstance(ma_luot, str) or not _MA_LUOT.fullmatch(ma_luot):
        raise ValueError("mã lượt không hợp lệ")
    return thumuc_loidan(thumuc) / f"{ma_luot}.md"


def ghi_tep(duong: Path, codinh: str) -> Path:
    """Ghi tệp lời dặn quyền 600 (thư mục 700); ghi đè khi cùng lượt thử nguồn sau."""
    duong.parent.mkdir(parents=True, exist_ok=True)
    for p in (duong.parent.parent, duong.parent):
        os.chmod(p, 0o700)
    fd = os.open(duong, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
        f.write(codinh)
    os.chmod(duong, 0o600)
    return duong


def xoa_tep(duong: Path | None) -> None:
    """Xóa tệp lời dặn sau lượt; tệp đang bị giữ (Windows) thì để `don_tam_luot` dọn sau (G03)."""
    if duong is None:
        return
    try:
        duong.unlink()
    except OSError:
        pass


def _don_tep(goc: Path, moc: float) -> int:
    """Xóa các tệp quá mốc trong 01 thư mục (không xuống thư mục con); tệp đang bị giữ thì bỏ qua (G03)."""
    so = 0
    try:
        ds = list(goc.iterdir())
    except OSError:
        return 0
    for p in ds:
        try:
            if (p.is_file() or p.is_symlink()) and p.lstat().st_mtime < moc:
                p.unlink()
                so += 1
        except OSError:
            continue
    return so


def _xoa_cay(p: Path) -> bool:
    """Xóa cả cây thư mục; mục nào lỗi (Windows khóa tệp – WinError 32, `PermissionError`) thì bỏ qua, phần còn lại để
    lượt dọn sau (G03). Liên kết mềm chỉ xóa liên kết, không đi theo. Trả True khi đã xóa hết."""
    try:
        if p.is_symlink() or not p.is_dir():
            p.unlink()
            return True
        con = list(p.iterdir())
    except OSError:
        return False
    for x in con:
        _xoa_cay(x)
    try:
        p.rmdir()
        return True
    except OSError:
        return False


def _giu_gio(p: Path, st) -> None:
    """L03-0110: xóa dở (01 tệp bị giữ) làm hệ điều hành đổi giờ sửa thư mục thành lúc dọn → lượt sau coi là mới, giữ
    thêm trọn 72 giờ. Trả lại giờ sửa cũ của thư mục để lượt dọn sau xóa nốt khi hết bị giữ (G03)."""
    try:
        if p.is_dir() and not p.is_symlink():
            os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns))
    except OSError:
        pass


def _don_dx_kynang(noi: Path, bay_gio: float, moc: float, thumuc: Path | None = None) -> int:
    """P21 T4-02 (PD103; QĐ712; CDA QD712-DL): dọn TỪNG TỆP `_dexuat_kynang/` – tệp đề xuất (`<mã>.json`) quá `het_han` ghi
    trong tệp; tệp hỏng / thiếu `het_han` / tệp tạm theo giờ sửa quá 03 ngày; liên kết mềm xóa ngay. Không xóa thư mục, không
    xuống thư mục con; tệp đang bị giữ (Windows) bỏ qua (G03).
    N-C4b-5 (CDA 16.8 (2), (4)): tệp dấu kết quả `<mã>.ket.json` (không có `het_han`) theo giờ sửa quá 03 ngày – ghi bù tin kết
    quả TRƯỚC (`trochuyen.bu_ket_dxk` tự xóa tệp dấu); ghi bù chưa được → giữ, lượt dọn sau thử lại; tệp dấu hỏng → xóa."""
    so = 0
    try:
        ds = list(noi.iterdir())
    except OSError:
        return 0
    for p in ds:
        try:
            if p.is_symlink():
                p.unlink()
                so += 1
                continue
            if not p.is_file():
                continue
            het = p.lstat().st_mtime < moc
            if p.name.endswith(".ket.json"):
                if not het:
                    continue
                from maychu.hethong.mohinh import kynang, trochuyen
                ma_dx = p.name[:-len(".ket.json")]
                if kynang.doc_dau_ket(ma_dx, thumuc) is not None:
                    if trochuyen.bu_ket_dxk(ma_dx, thumuc):
                        so += 1
                    continue
                p.unlink()
                so += 1
                continue
            if p.suffix == ".json" and not p.name.startswith("."):
                try:
                    het = datetime.fromisoformat(json.loads(p.read_text(encoding="utf-8"))["het_han"]).timestamp() <= bay_gio
                except (OSError, ValueError, TypeError, KeyError, AttributeError):
                    pass
            if het:
                p.unlink()
                so += 1
        except OSError:
            continue
    return so


def don_tam_luot(thumuc: Path | None = None, bay: float | None = None) -> int:
    """PD21 (QĐ458: giữ tệp tạm 03 ngày): dọn dưới `tam_luot/` mọi thứ quá 03 ngày – tệp lời dặn sót (`_loidan/`), tệp chờ
    gắn (`_cho/<mã A18>/`), thư mục lượt (theo giờ sửa của thư mục). Lỗi xóa (Windows khóa tệp) bỏ qua, không ném lỗi, lượt
    sau dọn tiếp (G03). Lịch gọi mỗi giờ qua `asyncio.to_thread` (giamsat/lich.py). Trả số mục đã xóa hết."""
    goc = thumuc_tam(thumuc)
    bay_gio = bay if bay is not None else time.time()
    moc = bay_gio - GIU_GIAY
    so = _don_tep(goc / LOIDAN, moc) + _don_tep(goc / CHO, moc) + _don_tep(goc / DUYET, moc)
    so += _don_dx_kynang(goc / DEXUAT_KYNANG, bay_gio, moc, thumuc)   # P21 T4-02 (PD103); N-C4b-5: ghi bù tệp dấu cần `thumuc`
    nguoi = []
    for con in (CHO, DUYET):   # P19 PD77: `_duyet/<lượt gốc>/` dọn như `_cho/<người>/`
        try:
            nguoi += list((goc / con).iterdir())
        except OSError:
            pass
    for d in nguoi:
        try:
            if not d.is_dir() or d.is_symlink():
                continue
        except OSError:
            continue
        try:
            st = d.lstat()
        except OSError:
            continue
        so += _don_tep(d, moc)
        try:
            if st.st_mtime < moc:
                d.rmdir()   # chỉ xóa được khi đã rỗng
                continue
        except OSError:
            pass
        _giu_gio(d, st)   # L03-0110: còn tệp (mới hoặc bị giữ) – xóa tệp cũ không làm thư mục thành mới
    try:
        ds = list(goc.iterdir())
    except OSError:
        return so
    for p in ds:
        if p.name in CHUA_DON:   # P12 PD40 (N-C2-3): 02 thư mục đề xuất có vòng dọn riêng – vòng 03 ngày không xóa
            continue
        try:
            st = p.lstat()
        except OSError:
            continue
        if st.st_mtime < moc:
            if _xoa_cay(p):
                so += 1
            else:
                _giu_gio(p, st)   # L03-0110
    return so
