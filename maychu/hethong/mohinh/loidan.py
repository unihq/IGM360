"""Ghép lời dặn cho mọi lượt AI (T23; QĐ602, QĐ603, QĐ604, QĐ614, QĐ617; phiếu dựng 0.11.0 PD10, PD11).

Thứ tự lớp theo `Quytac_Chung_AI.md` mục "Cách dùng" (tài liệu thiết kế nội bộ, hỏi người giữ):
  (1) bộ quy tắc chung (phần cắt gửi AI – PD25, P7) + danh sách kỹ năng (01 dòng / kỹ năng – PD32, P8);
  (2) hồ sơ người dùng (trường gọi / xưng / lúc đặt + phần tự do rút gọn 4.000 ký tự – PD13, P4);
  (3) Bộ não của cuộc – KHÔNG có ở 0.11.0 (dời tới 0.12.0, R5);
  (4) lời dặn riêng của việc;
  (5) ngày giờ đi RIÊNG ở đầu tin (`dong`), không nằm trong phần cố định (Phần 8 điểm 2).
Phần cố định (`codinh`) = (1) + (2) + (4), giữ nguyên từng byte giữa các lượt khi nguồn không đổi (bộ nhớ đệm, QĐ617).

Lớp (1), (2), (4) ở 0.11.0 P3 là CHỖ CẮM: hàm nạp trả chữ rỗng; phần sau (PD25, PD32, PD13) thay hàm nạp, không đổi
`ghep`. Chưa có bộ quy tắc chung → `mac_dinh = True` (màn 27 hiện QĐ641 (06) "AI đang theo phần cố định").

Tệp lời dặn của Claude (CDA-S4): `<dữ liệu>/tam_luot/_loidan/<mã lượt>.md`, cạnh thư mục lượt, KHÔNG nằm trong thư mục
lượt; quyền 600; xóa ngay khi lượt gọi xong, `don_tam_luot` dọn tệp sót quá 03 ngày (PD21 – P6 mở rộng cho thư mục lượt
và gắn vào lịch).
"""
import os
import re
import time
from pathlib import Path

from maychu.dulieu import ketnoi, muigio

TAM_LUOT = "tam_luot"
LOIDAN = "_loidan"
GIU_GIAY = 3 * 86400   # QĐ458: giữ tệp tạm 03 ngày
_MA_LUOT = re.compile(r"[0-9A-Za-z_-]{1,64}")


# ---- Chỗ cắm các lớp (phần sau thay hàm nạp; mặc định rỗng, không tự đặt nội dung)
def nap_quytac(loai_viec: str | None, thumuc: Path | None = None) -> str:
    """Lớp (1): bộ quy tắc chung (PD25) + danh sách kỹ năng (PD32). P3: chưa có → rỗng."""
    return ""


def nap_hoso(nguoi_id: str | None, thumuc: Path | None = None) -> str:
    """Lớp (2): hồ sơ người dùng (PD13). P3: chưa có → rỗng."""
    return ""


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
