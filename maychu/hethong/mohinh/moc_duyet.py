"""Móc PreToolUse của lượt trò chuyện Claude được ghi / sửa tệp (0.11.0 P19 PD78; QĐ707 (2), QĐ709 (1); PTD-22 4.1 R5, R11,
4.4 (1)–(3), 4.6, 4.7 (1); thử thật E1–E7 ĐẠT – `Thuthat_IGM360/thu_defer_e7.py`).

CLI chạy `<python> -I moc_duyet.py <thư mục dấu của lượt> <thư mục lượt>` (C1: mỗi phần ghép bằng `shlex.quote` ở
`congai._caidat_claude`), đưa JSON lần gọi công cụ vào stdin. Chỉ thư viện chuẩn (chạy `-I`: không nạp mã ngoài, không đọc
biến môi trường Python). Thứ tự xét:
  (0) JSON hỏng / thiếu đối số / tên công cụ lạ / mã lần gọi lạ → `deny` (an toàn mặc định); công cụ ngoài Write, Edit →
      KHÔNG trả quyết định (R5 – matcher đã lọc, đây là phòng hờ);
  (1) vùng không bao giờ (ngoài thư mục lượt sau `realpath`, `_kynang/`, `_lichsu/` của lượt, đường có `..`) → `deny` R05;
  (2) dấu khớp R11 (tệp `<thư mục dấu>/<tool_use_id>` = băm) → `allow`, xóa dấu và `.dang_cho`;
  (3) `<tool_use_id>.tuchoi` (máy chủ ghi khi người dùng bấm Từ chối) → `deny` kèm lời từ chối, xóa tệp + `.dang_cho`;
  (4) chưa có dấu → tạo `.dang_cho` tạo-độc-quyền (`O_EXCL`) ghi `tool_use_id` → `defer`; `.dang_cho` cùng mã → `defer`;
      `.dang_cho` của mã khác → `deny` R04 (E7a);
  (5) mỗi lần gọi ghi 01 dòng `<thư mục dấu>/moc.jsonl` {tool_use_id, tool_name, qd} – không ghi tham số, biến môi trường;
  (6) in JSON `hookSpecificOutput` bằng `json.dumps` mặc định (`ensure_ascii`, PTD-22 4.6 ghi chú (2)).
QĐ709 (1): KHÔNG chặn theo đuôi tệp.
"""
import hashlib
import json
import os
import re
import sys

CONGCU_HOI = ("Write", "Edit")
DANG_CHO = ".dang_cho"
DUOI_TUCHOI = ".tuchoi"
NHAT_KY = "moc.jsonl"
KYNANG = "_kynang"
LICHSU = "_lichsu"   # 0.11.0 P13 T3-04 (CDA PTD-23 mục 10 (6) (a)): tệp gốc lịch sử máy chủ ghi – AI chỉ đọc (= lichsu.THUMUC_LICHSU)
TRUOC = "_truoc"     # KT-01210-10: tệp ở các lượt trước của cùng cuộc (liên kết cứng tới tệp đang giữ) – AI chỉ đọc
MA_LAN = re.compile(r"[A-Za-z0-9_-]{1,128}")   # tool_use_id dùng làm tên tệp: chỉ ký tự an toàn
# TAM P19-CHU – R04 cột A, chờ anh chốt (QĐ648). Chữ gửi AI; CLI thêm tiền tố "PreToolUse:Write hook error:" trước câu
LY_DO_MOT_LAN = ("IGM360: mỗi lượt chỉ chờ duyệt 01 lần ghi tệp; lần gọi này bị từ chối – hãy dừng, chờ người dùng duyệt lần"
                 " đang chờ rồi mới gọi tiếp.")
# TAM P19-CHU – R05 cột A, chờ anh chốt (QĐ648). Chữ gửi AI
LY_DO_VUNG_CAM = ("IGM360 không cho phép thao tác này: ngoài thư mục của lượt hoặc vùng cấm; người dùng cũng không duyệt"
                  " được. Hãy làm cách khác hoặc báo người dùng.")


def bam(ten, thamso) -> str:
    """Dấu vân tay R11: SHA-256 của `json.dumps([tên công cụ, tham số], sort_keys=True, ensure_ascii=False)` – 01 công thức
    cho móc và máy chủ (khuôn `thu_defer_e7.py` 35)."""
    return hashlib.sha256(json.dumps([ten, thamso], sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def _trong(con: str, cha: str) -> bool:
    try:
        return os.path.commonpath([con, cha]) == cha
    except ValueError:   # khác ổ đĩa (Windows)
        return False


def vung_cam(duong, cwd, thumuc_luot: str) -> bool:
    """(1) Vùng không bao giờ: thiếu đường / có thành phần `..` / không tuyệt đối sau ghép `cwd` / `realpath` (đi theo liên
    kết mềm) ra ngoài thư mục lượt / trong `_kynang/` hoặc `_lichsu/` (P13 T3-04) của lượt. `_duyet/`, `_loidan/`, `_cho/`
    nằm ngoài thư mục lượt."""
    if not isinstance(duong, str) or not duong or "\x00" in duong:
        return True
    if ".." in re.split(r"[\\/]", duong):
        return True
    if not os.path.isabs(duong):
        if not isinstance(cwd, str) or not os.path.isabs(cwd):
            return True
        duong = os.path.join(cwd, duong)
    if not os.path.isabs(duong):
        return True
    goc = os.path.realpath(thumuc_luot)
    that = os.path.realpath(duong)
    if not _trong(that, goc) or that == goc:
        return True
    return vung_rieng(os.path.relpath(that, goc))


def vung_rieng(rel: str) -> bool:
    """`_kynang/`, `_lichsu/`, `_truoc/` của lượt: thành phần ĐẦU của đường tương đối, tách theo CẢ dấu xuyệt và dấu xuyệt ngược (như kiểm
    `..`) – trên Linux "_lichsu" + xuyệt ngược + "hoithoai.md" là 01 tên tệp ở gốc lượt, vẫn tính vùng riêng (lỗi GitHub run
    46358014597, T3-04)."""
    dau = re.split(r"[\\/]", rel or "", maxsplit=1)[0]
    return dau in (KYNANG, LICHSU, TRUOC)


def _doc(p: str) -> str | None:
    try:
        with open(p, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return None


def _xoa(p: str) -> None:
    try:
        os.remove(p)
    except OSError:
        pass


def xet(v, thumuc_dau: str, thumuc_luot: str) -> tuple[str | None, str]:
    """Trả (quyết định, lý do); quyết định None = không trả quyết định (R5)."""
    if not isinstance(v, dict):
        return "deny", LY_DO_VUNG_CAM
    ten = v.get("tool_name")
    if ten not in CONGCU_HOI:
        return (None, "") if isinstance(ten, str) and ten else ("deny", LY_DO_VUNG_CAM)
    tid = v.get("tool_use_id")
    thamso = v.get("tool_input")
    if not isinstance(tid, str) or not MA_LAN.fullmatch(tid) or not isinstance(thamso, dict):
        return "deny", LY_DO_VUNG_CAM
    if vung_cam(thamso.get("file_path"), v.get("cwd"), thumuc_luot):
        return "deny", LY_DO_VUNG_CAM
    cho = os.path.join(thumuc_dau, DANG_CHO)
    dau = os.path.join(thumuc_dau, tid)
    if _doc(dau) == bam(ten, thamso):
        _xoa(dau)
        _xoa(cho)
        return "allow", ""
    tc = dau + DUOI_TUCHOI
    loi = _doc(tc)
    if loi is not None:
        _xoa(tc)
        _xoa(cho)
        return "deny", loi or LY_DO_VUNG_CAM
    try:
        fd = os.open(cho, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        return ("defer", "") if _doc(cho) == tid else ("deny", LY_DO_MOT_LAN)
    except OSError:
        return "deny", LY_DO_VUNG_CAM
    try:
        os.write(fd, tid.encode("utf-8"))
    finally:
        os.close(fd)
    return "defer", ""


def _ghi_nhat_ky(thumuc_dau: str, v, qd) -> None:
    try:
        tid = v.get("tool_use_id") if isinstance(v, dict) else None
        ten = v.get("tool_name") if isinstance(v, dict) else None
        dong = {"tool_use_id": tid if isinstance(tid, str) and MA_LAN.fullmatch(tid) else None,
                "tool_name": ten if isinstance(ten, str) else None, "qd": qd}
        with open(os.path.join(thumuc_dau, NHAT_KY), "a", encoding="utf-8") as f:
            f.write(json.dumps(dong) + "\n")
    except OSError:
        pass


def chay(argv: list, vao: str) -> str:
    """Đầu ra (chữ ASCII) cho 01 lần gọi; chuỗi rỗng = không trả quyết định."""
    v = None
    if len(argv) < 2 or not argv[0] or not argv[1]:
        qd, ly = "deny", LY_DO_VUNG_CAM
        thumuc_dau = None
    else:
        thumuc_dau, thumuc_luot = argv[0], argv[1]
        try:
            v = json.loads(vao)
            qd, ly = xet(v, thumuc_dau, thumuc_luot)
        except Exception:  # noqa: BLE001 - JSON hỏng, lỗi đọc: an toàn mặc định
            qd, ly = "deny", LY_DO_VUNG_CAM
        _ghi_nhat_ky(thumuc_dau, v, qd)
    if qd is None:
        return ""
    ra = {"hookEventName": "PreToolUse", "permissionDecision": qd}
    if ly:
        ra["permissionDecisionReason"] = ly
    return json.dumps({"hookSpecificOutput": ra})


def main() -> int:
    try:
        vao = sys.stdin.buffer.read().decode("utf-8", "replace")
    except Exception:  # noqa: BLE001
        vao = ""
    ra = chay(sys.argv[1:], vao)
    if ra:
        sys.stdout.write(ra + "\n")
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    sys.exit(main())
