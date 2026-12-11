"""Móc PreToolUse `Read|Grep|Glob` của lượt Trò chuyện Claude có kho (0.12.1b T121b-08; QĐ543 K2, QĐ805; CDA phiếu 24 mục
6.12 P1 cột B, 6.19 Đ3, Đ7; thử thật T121b-10 E1–E13 trên Claude Code 2.1.331, 2.1.337 – `Thuthat_IGM360/thu_kho_t10.py`).

CLI chạy `<python> -I moc_kho.py <tệp phạm vi của lượt>` (đường ghép bằng `shlex.quote` ở `congai._caidat_claude`), đưa JSON
lần gọi công cụ vào stdin. Tệp phạm vi (máy chủ ghi lúc dựng `--settings`, trong `tam_luot/_duyet/<lượt>/` – AI không đọc
được) = {"kho": thư mục kho, "h16": [mã tài liệu hợp lệ], "dem": tệp đếm}. Chỉ thư viện chuẩn.

Lớp chặn chính là CLI: `blockReadsOutsideWorkingDirectories` + `--add-dir` đúng 01 thư mục kho + luật `deny` (E1–E13). Móc là
lớp thêm, chỉ xét đường NẰM TRONG thư mục kho (theo chữ hoặc theo `realpath`):
  (0) công cụ khác / JSON hỏng → không trả quyết định; thiếu / hỏng tệp phạm vi → `deny` mọi `Read|Grep|Glob`;
  (1) đường dưới thư mục kho mà `realpath` ra ngoài (liên kết tượng trưng) → `deny` (Đ3);
  (2) `Read` tệp không phải `<H16 hợp lệ>.md` (tệp mồ côi, tài liệu đã gỡ) → `deny`; `Grep` / `Glob` khi thư mục kho có
      mục lạ (không phải `<H16 hợp lệ>.md`) → `deny` (không lọc được từng tệp) – hướng dẫn dùng `Read`;
  (3) `Read` tệp > 8.000 ký tự mà không có `limit`, hoặc khoảng `offset` / `limit` > 8.000 ký tự → `deny` kèm cách đọc theo
      đoạn (A4);
  (4) đếm lần chạm kho trong khóa tệp (`flock` – các lần gọi cùng 01 tin chạy SONG SONG, E7): lần thứ 04 → `deny` (A3);
  (5) đạt → không trả quyết định (luật CLI quyết). Đường ngoài kho (tệp đính kèm của lượt) → không đếm.
Đ7: không ghi tham số, không ghi chữ tài liệu ở đâu cả. 0.12.1b M11 (QĐ820 B; CDA 6.23 C3, 6.27 (b)): `Read` đạt bước (4) →
ghi thêm 01 dòng `<H16>\t<offset>` vào tệp `pv["ghi"]` (máy chủ đặt đường, cùng thư mục `_duyet/<lượt>`) TRONG cùng khóa
đếm – H16 lấy từ tên tệp thật đã qua bước (2), offset số nguyên ≥ 1 (thiếu / hỏng → 1). Lần bị từ chối, Grep / Glob: không ghi.
"""
import json
import os
import sys

CONGCU = ("Read", "Grep", "Glob")
TOIDA_LAN = 3
TRAN_DOC = 8000
# CDA M14 B1 – E14 đo thật 11/12/2026 (Claude Code 2.1.331 + 2.1.337): `Read` trả NGUYÊN dòng 6.000 ký tự (không cắt ở 2.000).
# Không dựa vào mức cắt dòng của `Read`: đếm độ dài thật; dòng dài hơn trần đọc (8.000) thì `Read` không đọc được trong trần.
DONG_TOIDA = TRAN_DOC
# Chữ gửi AI (CLI thêm tiền tố "PreToolUse:Read hook error:") – TẠM T121b-08 (QĐ648; bảng chữ tạm của bản)
LY_DO = {
    "het_lan": "IGM360: đã đọc kho 03 lần trong lượt này. Trả lời bằng phần đã đọc.",
    "ngoai": "IGM360: tệp này không thuộc kho của thư mục trò chuyện này.",
    "khong_co": "IGM360: tài liệu này không còn trong kho. Chỉ đọc các tệp có tên trong danh sách kho của câu hỏi.",
    "quet": "IGM360: không tìm / liệt kê được cả thư mục kho lúc này. Đọc từng tệp bằng Read.",
    "dai": ("IGM360: tệp dài {n} ký tự, mỗi lần đọc tối đa {tran} ký tự. Đọc theo đoạn bằng Read với offset và limit"
            " (số dòng), ví dụ offset=1, limit={goi_y}."),
    "dong_dai": " Tệp có dòng dài hơn 8.000 ký tự: dòng đó không đọc được bằng Read.",
    # 0.12.4 (CDA SOAT-0124 (5); QĐ476, QĐ805): Grep chỉ ra tên tệp – chữ tệp phải qua Read (trần 8.000, ghi nguồn)
    "grep_noidung": ("IGM360: Grep trong kho / bộ não chỉ trả tên tệp. Dùng Grep (output_mode files_with_matches) tìm tên"
                     " tệp rồi đọc bằng Read."),
}
GREP_CHO = ("files_with_matches", "count")   # chế độ chỉ ra tên / số; trống = files_with_matches (mặc định của CLI)
_DAI_DIEN = __import__("re").compile(r"[*?\[{]")


def _trong(con: str, cha: str) -> bool:
    try:
        return os.path.commonpath([con, cha]) == cha
    except ValueError:
        return False


def _grep_noidung(v: dict) -> bool:
    """Grep trả chữ tệp (`output_mode` "content" hoặc lạ) – chỉ cho chế độ ra tên / số."""
    ti = v.get("tool_input") or {}
    return v.get("tool_name") == "Grep" and ti.get("output_mode", GREP_CHO[0]) not in GREP_CHO


def _duong(v: dict) -> str | None:
    ti = v.get("tool_input")
    if not isinstance(ti, dict):
        return None
    p = ti.get("file_path") if v.get("tool_name") == "Read" else ti.get("path")
    if v.get("tool_name") == "Glob" and not p and isinstance(ti.get("pattern"), str) and os.path.isabs(ti["pattern"]):
        m = _DAI_DIEN.search(ti["pattern"])   # CDA (ngoài QĐ): mẫu tuyệt đối không path → xét thư mục trước ký tự đại diện
        p = os.path.dirname(ti["pattern"][:m.start()]) if m else ti["pattern"]
    if not isinstance(p, str) or not p or "\x00" in p:
        return None
    cwd = v.get("cwd")
    if not os.path.isabs(p):
        if not isinstance(cwd, str) or not os.path.isabs(cwd):
            return None
        p = os.path.join(cwd, p)
    return os.path.abspath(p)


def _khoa(fd: int, bat: bool) -> None:
    """Khóa riêng tệp đếm: Linux `flock` (máy chủ); Windows `msvcrt.locking` byte 0 (máy làm mã chạy bài kiểm)."""
    try:
        import fcntl
    except ImportError:
        import msvcrt
        os.lseek(fd, 0, 0)
        msvcrt.locking(fd, msvcrt.LK_LOCK if bat else msvcrt.LK_UNLCK, 1)
        return
    fcntl.flock(fd, fcntl.LOCK_EX if bat else fcntl.LOCK_UN)


def _dem(tep: str, ghi: tuple[str, str] | None = None) -> int:
    """Tăng số đếm trong khóa tệp; trả số sau khi tăng. M11: `ghi` = (tệp ghi, dòng) – lần còn trong trần thì ghi 01 dòng
    (01 lần `write`, nối cuối) TRƯỚC khi mở khóa."""
    fd = os.open(tep, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        _khoa(fd, True)
        os.lseek(fd, 0, 0)
        try:
            n = int(os.read(fd, 32) or b"0")
        except ValueError:
            n = TOIDA_LAN
        n += 1
        os.lseek(fd, 0, 0)
        os.ftruncate(fd, 0)
        os.write(fd, str(n).encode())
        if ghi is not None and n <= TOIDA_LAN:
            try:
                g = os.open(ghi[0], os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o600)
                try:
                    os.write(g, (ghi[1] + "\n").encode("ascii"))
                finally:
                    os.close(g)
            except (OSError, UnicodeError):
                pass   # ghi nguồn lỗi không đổi quyết định đọc
        _khoa(fd, False)
        return n
    finally:
        os.close(fd)


def _co_ky_tu(p: str) -> tuple[int, int]:
    """(số ký tự cả tệp, độ dài dòng dài nhất)."""
    co = dmax = 0
    with open(p, encoding="utf-8", errors="replace") as f:
        for dong in f:
            co += len(dong)
            dmax = max(dmax, len(dong))
    return co, dmax


def _khoang(p: str, offset, limit) -> int:
    """Số ký tự của các dòng [offset, offset + limit) (đếm từ 1, như `Read`)."""
    a = offset if isinstance(offset, int) and not isinstance(offset, bool) and offset > 0 else 1
    n, co = 0, 0
    with open(p, encoding="utf-8", errors="replace") as f:
        for i, dong in enumerate(f, 1):
            if i < a:
                continue
            if n >= limit:
                break
            co += len(dong)                                           # E14: Read không cắt dòng – đếm thật
            n += 1
    return co


def xet(v, pv: dict | None) -> tuple[str | None, str]:
    """(quyết định, lý do); None = không trả quyết định. 0.12.4 T124-10: tệp phạm vi có thể chỉ có kho, chỉ có `bonao`, hoặc
    cả 02 (kho nằm trong bộ não – xét kho trước)."""
    if not isinstance(v, dict) or v.get("tool_name") not in CONGCU:
        return None, ""
    co_kho = isinstance(pv, dict) and isinstance(pv.get("kho"), str)
    bn = pv.get("bonao") if isinstance(pv, dict) and isinstance(pv.get("bonao"), dict) else None
    if not co_kho and not bn:
        return "deny", LY_DO["ngoai"]
    p = _duong(v)
    if p is None:
        return None, ""                                               # không đường: CLI xét theo thư mục làm việc
    if co_kho:
        kq = _xet_kho(v, p, pv)
        if kq is not None:
            return kq
    if bn:
        kq = xet_bonao(v, p, bn)
        if kq is not None:
            return kq
    return None, ""                                                   # ngoài kho, ngoài bộ não (tệp đính kèm của lượt)


def _xet_kho(v: dict, p: str, pv: dict) -> tuple[str | None, str] | None:
    """Luật kho (T121b-08, M11, M14); None = đường không thuộc kho."""
    kho = os.path.realpath(pv["kho"])
    that = os.path.realpath(p)
    chu_trong, that_trong = _trong(p, os.path.abspath(pv["kho"])) or _trong(p, kho), _trong(that, kho)
    if not chu_trong and not that_trong:
        return None                                                   # ngoài kho: không đếm (tệp đính kèm của lượt)
    if not that_trong:
        return "deny", LY_DO["ngoai"]                                 # (1) liên kết ra ngoài
    if _grep_noidung(v):
        return "deny", LY_DO["grep_noidung"]                          # CDA SOAT-0124 (5): chữ tệp chỉ qua Read
    hop_le = {f"{x}.md" for x in pv.get("h16") or [] if isinstance(x, str)}
    ten = v["tool_name"]
    ti = v.get("tool_input") or {}
    if ten == "Read":
        if os.path.dirname(that) != kho or os.path.basename(that) not in hop_le or os.path.islink(p):
            return "deny", LY_DO["khong_co"]                          # (2)
    else:
        try:
            muc = os.listdir(kho)
        except OSError:
            return "deny", LY_DO["quet"]
        if any(m not in hop_le or os.path.islink(os.path.join(kho, m)) for m in muc):
            return "deny", LY_DO["quet"]                              # (2) có mục lạ – không lọc được từng tệp
    if ten == "Read":
        try:
            co, dmax = _co_ky_tu(that)
            lim = ti.get("limit")
            if co > TRAN_DOC:
                if not isinstance(lim, int) or isinstance(lim, bool) or lim <= 0 or _khoang(that, ti.get("offset"), lim) > TRAN_DOC:
                    # CDA M14 (B4): gợi ý limit theo dòng dài nhất thật – đọc đúng gợi ý thì không bị từ chối lại (trừ dòng > trần)
                    goi_y = max(1, TRAN_DOC // (min(dmax, DONG_TOIDA) + 1))
                    return "deny", LY_DO["dai"].format(n=f"{co:,}".replace(",", "."), tran="8.000", goi_y=goi_y) + (
                        LY_DO["dong_dai"] if dmax > DONG_TOIDA else "")   # (3)
        except OSError:
            return "deny", LY_DO["khong_co"]
    ghi = None
    if ten == "Read" and isinstance(pv.get("ghi"), str) and pv["ghi"]:
        off = ti.get("offset")
        off = off if isinstance(off, int) and not isinstance(off, bool) and 0 < off < 10 ** 9 else 1
        ghi = (pv["ghi"], os.path.basename(that)[:-3] + "\t" + str(off))
    try:
        if _dem(pv["dem"], ghi) > TOIDA_LAN:
            return "deny", LY_DO["het_lan"]                           # (4)
    except (OSError, KeyError, TypeError):
        return "deny", LY_DO["het_lan"]
    return None, ""


# ---- 0.12.4 T124-10 (QĐ469, QĐ470; CDA phiếu 24 mục 6.37.8 J2, J4, J6, J8): bộ não của cuộc (`--add-dir`, chỉ đọc)
# Luật tên = `bonao_tep.ten_duoc` (móc chỉ dùng thư viện chuẩn nên viết lại ở đây; bài kiểm so 02 bản).
_PHAN_BN = __import__("re").compile(r"[0-9A-Za-z][0-9A-Za-z._-]{0,99}")
DUOI_BN = (".md", ".txt")
QUET_BN = 2000
LY_DO_BN = {
    "cam": "IGM360: tệp / thư mục này không đọc được (vùng chỉ máy chủ dùng, tên lạ hoặc liên kết). Chỉ đọc tệp .md / .txt có"
           " trong danh sách bộ não của câu hỏi.",
    "het_lan": "IGM360: đã đọc tệp bộ não 03 lần trong lượt này. Trả lời bằng phần đã đọc.",
    "quet": ("IGM360: không tìm / liệt kê được thư mục bộ não này (có mục không đọc được bên trong). Đọc từng tệp bằng Read"
             " theo danh sách bộ não của câu hỏi."),
}


def _ten_bn(phan) -> bool:
    return bool(phan) and phan[0].casefold() != "sources" and all(
        _PHAN_BN.fullmatch(x) and x.casefold() not in (".git", "head") for x in phan)


def _phan_tuong_doi(p: str, goc: str) -> tuple | None:
    try:
        r = os.path.relpath(p, goc)
    except ValueError:
        return None
    if r == ".":
        return ()
    phan = tuple(r.replace("\\", "/").split("/"))
    return None if ".." in phan else phan


def xet_bonao(v: dict, p: str, bn: dict) -> tuple[str | None, str] | None:
    """None = đường không thuộc bộ não. (1) `realpath` ra ngoài / có liên kết tượng trưng → deny; (2) tên từng cấp ngoài luật
    (vùng `_`, `.`, `.git`, `sources/`) → deny; (3) Read chỉ tệp .md / .txt, ≤ 8.000 ký tự / lần như kho; Grep / Glob chỉ khi cả
    cây con đọc được hết; (4) đếm riêng ≤ 03 lần / lượt (J4); Read đạt → ghi 01 dòng đường tương đối (J8)."""
    if not isinstance(bn.get("goc"), str):
        return None
    goc_chu, goc = os.path.abspath(bn["goc"]), os.path.realpath(bn["goc"])
    that = os.path.realpath(p)
    chu_trong, that_trong = _trong(p, goc_chu) or _trong(p, goc), _trong(that, goc)
    if not chu_trong and not that_trong:
        return None
    if not that_trong or os.path.normcase(that) != os.path.normcase(os.path.join(goc, *(_phan_tuong_doi(p, goc_chu) or ()))):
        return "deny", LY_DO_BN["cam"]                                # (1) liên kết tượng trưng ở cấp nào đó
    if _grep_noidung(v):
        return "deny", LY_DO["grep_noidung"]                          # CDA SOAT-0124 (5): chữ tệp chỉ qua Read (J4, J8)
    phan = _phan_tuong_doi(that, goc)
    ten = v["tool_name"]
    ti = v.get("tool_input") or {}
    if ten == "Read":
        if not phan or not _ten_bn(phan) or not phan[-1].lower().endswith(DUOI_BN) or not os.path.isfile(that):
            return "deny", LY_DO_BN["cam"]                            # (2)
        try:
            co, dmax = _co_ky_tu(that)
            lim = ti.get("limit")
            if co > TRAN_DOC and (not isinstance(lim, int) or isinstance(lim, bool) or lim <= 0
                                  or _khoang(that, ti.get("offset"), lim) > TRAN_DOC):
                goi_y = max(1, TRAN_DOC // (min(dmax, DONG_TOIDA) + 1))
                return "deny", LY_DO["dai"].format(n=f"{co:,}".replace(",", "."), tran="8.000", goi_y=goi_y) + (
                    LY_DO["dong_dai"] if dmax > DONG_TOIDA else "")   # (3)
        except OSError:
            return "deny", LY_DO_BN["cam"]
    else:
        if phan is None or (phan and not _ten_bn(phan)) or not _cay_sach(that, goc):
            return "deny", LY_DO_BN["quet"]                           # (3) Grep / Glob
    ghi = None
    if ten == "Read" and isinstance(bn.get("ghi"), str) and bn["ghi"]:
        ghi = (bn["ghi"], "/".join(phan))
    try:
        if _dem(bn["dem"], ghi) > TOIDA_LAN:
            return "deny", LY_DO_BN["het_lan"]                        # (4)
    except (OSError, KeyError, TypeError, UnicodeError):
        return "deny", LY_DO_BN["het_lan"]
    return None, ""


def _cay_sach(d: str, goc: str) -> bool:
    """Cả cây con `d` (thư mục hoặc 01 tệp) chỉ gồm mục đọc được: tên đúng luật, không liên kết, tệp .md / .txt; ≤ QUET_BN mục."""
    if os.path.isfile(d):
        ph = _phan_tuong_doi(d, goc)
        return bool(ph) and _ten_bn(ph) and d.lower().endswith(DUOI_BN) and not os.path.islink(d)
    dem = 0
    for g, ds_tm, ds_tep in os.walk(d, followlinks=False):
        for ten in ds_tm + ds_tep:
            dem += 1
            x = os.path.join(g, ten)
            ph = _phan_tuong_doi(x, goc)
            if dem > QUET_BN or os.path.islink(x) or not ph or not _ten_bn(ph):
                return False
            if ten in ds_tep and not ten.lower().endswith(DUOI_BN):
                return False
    return True


def chay(argv: list, vao: str) -> str:
    pv = None
    try:
        if argv and argv[0]:
            with open(argv[0], encoding="utf-8") as f:
                pv = json.load(f)
    except (OSError, ValueError):
        pv = None
    try:
        v = json.loads(vao)
    except ValueError:
        v = None
    try:
        qd, ly = xet(v, pv)
    except Exception:  # noqa: BLE001 - lỗi bất ngờ: chặn nếu đường chạm kho
        qd, ly = ("deny", LY_DO["ngoai"]) if isinstance(v, dict) and v.get("tool_name") in CONGCU else (None, "")
    if qd is None:
        return ""
    return json.dumps({"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": qd,
                                              "permissionDecisionReason": ly}})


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
