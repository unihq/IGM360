"""Ghép lời dặn cho mọi lượt AI (T23; QĐ602, QĐ603, QĐ604, QĐ614, QĐ617; phiếu dựng 0.11.0 PD10, PD11).

Thứ tự lớp theo `Quytac_Chung_AI.md` mục "Cách dùng" (tài liệu thiết kế nội bộ, hỏi người giữ):
  (1) bộ quy tắc chung (phần cắt gửi AI – PD25, P7) + danh sách kỹ năng (01 dòng / kỹ năng – PD32, P8);
  (2) hồ sơ người dùng (trường gọi / xưng / lúc đặt + phần tự do rút gọn 4.000 ký tự – PD13, P4);
  (3) Bộ não của cuộc – KHÔNG có ở 0.11.0 (dời tới 0.12.0, R5);
  (4) lời dặn riêng của việc;
  (5) ngày giờ đi RIÊNG ở đầu tin (`dong`), không nằm trong phần cố định (Phần 8 điểm 2).
Phần cố định (`codinh`) = (1) + (2) + (4), giữ nguyên từng byte giữa các lượt khi nguồn không đổi (bộ nhớ đệm, QĐ617).

Lớp (1), (4) ở 0.11.0 P3 là CHỖ CẮM: hàm nạp trả chữ rỗng; phần sau (PD25, PD32) thay hàm nạp, không đổi `ghep`.
Chưa có bộ quy tắc chung → `mac_dinh = True` (màn 27 hiện QĐ641 (06) "AI đang theo phần cố định").
Lớp (2) từ P4 (PD13): `nap_hoso` đọc hồ sơ theo mã A18 – đầu tệp gọi / xưng / lúc đặt luôn gửi đủ, phần tự do qua
`hoso.phan_gui` (mức 4.000), vượt thì thêm 01 dòng báo số ký tự chưa gửi (Bổ sung QĐ614 (2), (3)).

Tệp lời dặn của Claude (CDA-S4): `<dữ liệu>/tam_luot/_loidan/<mã lượt>.md`, cạnh thư mục lượt, KHÔNG nằm trong thư mục
lượt; quyền 600; xóa ngay khi lượt gọi xong, `don_tam_luot` dọn tệp sót quá 03 ngày (PD21 – P6 mở rộng cho thư mục lượt
và gắn vào lịch).
"""
import logging
import os
import re
import time
from pathlib import Path

from maychu.dulieu import hoso, ketnoi, muigio

log = logging.getLogger("igm360.loidan")
TAM_LUOT = "tam_luot"
LOIDAN = "_loidan"
GIU_GIAY = 3 * 86400   # QĐ458: giữ tệp tạm 03 ngày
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
    """Lớp (1): bộ quy tắc chung (PD25) + danh sách kỹ năng (PD32). P3: chưa có → rỗng."""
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


def dong_ngay_gio(thumuc: Path | None = None) -> str:
    """Lớp (5): ngày giờ theo múi đã chọn (QĐ636), đi riêng ở đầu tin."""
    try:
        bay = muigio.bay_chon(thumuc)
    except Exception:  # noqa: BLE001 - chưa đọc được múi đã chọn: dùng giờ lưu +07:00
        bay = muigio.bay()
    lech = bay.strftime("%z")
    lech = f"UTC{lech[:3]}:{lech[3:]}" if lech else "UTC+07:00"
    return f"Ngày giờ hiện tại: {bay.strftime('%d/%m/%Y %H:%M')} ({lech})"


def ghep(loai_viec: str | None, nguoi_id: str | None = None, thumuc: Path | None = None) -> dict:
    """{codinh, dong, mac_dinh}: `codinh` = lớp (1) + (2) + (4) theo đúng thứ tự, nối bằng 01 dòng trống;
    `dong` = lớp (5); `mac_dinh` = chưa có bộ quy tắc chung (AI theo phần cố định)."""
    quytac = nap_quytac(loai_viec, thumuc) or ""
    lop = [quytac, nap_hoso(nguoi_id, thumuc) or "", nap_rieng(loai_viec, thumuc) or ""]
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


def thumuc_loidan(thumuc: Path | None = None) -> Path:
    return (thumuc or ketnoi.thumuc_dulieu()) / TAM_LUOT / LOIDAN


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


def don_tam_luot(thumuc: Path | None = None, bay: float | None = None) -> int:
    """Dọn tệp lời dặn sót quá 03 ngày; lỗi xóa (tệp đang bị giữ) bỏ qua, lượt sau dọn tiếp. Trả số tệp đã xóa.
    P3 chỉ dọn `_loidan/`; PD21 (P6) thêm thư mục lượt, tệp chờ gắn và gọi từ lịch."""
    goc = thumuc_loidan(thumuc)
    moc = (bay if bay is not None else time.time()) - GIU_GIAY
    so = 0
    try:
        ds = list(goc.iterdir())
    except OSError:
        return 0
    for p in ds:
        try:
            if p.is_file() and p.stat().st_mtime < moc:
                p.unlink()
                so += 1
        except OSError:
            continue
    return so
