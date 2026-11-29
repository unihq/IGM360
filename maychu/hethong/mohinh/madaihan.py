"""Mã dài hạn gói Claude (QĐ198, QĐ200, PTD-09; bản 0.7.8).

`claude setup-token` cấp 01 mã dùng 365 ngày cho đúng gói đã đăng nhập, dành cho việc chạy không người ngồi. CLI nhận
mã qua biến `CLAUDE_CODE_OAUTH_TOKEN`. Theo mã CLI 2.1.330 (đọc chữ trong tệp chạy, chưa chạy thật), CLI chọn nguồn đăng
nhập theo thứ tự: `ANTHROPIC_API_KEY` → apiKeyHelper → khóa /login → `ANTHROPIC_AUTH_TOKEN` → `CLAUDE_CODE_OAUTH_TOKEN` →
tệp mã → đăng nhập claude.ai đã lưu. Vì vậy lượt gọi gói luôn bỏ 02 biến khóa API ra khỏi môi trường, rồi mới đặt mã.

Bảo mật (PTD-09 Đ1–Đ8):
- Đ1: mã chỉ nằm ở Két khóa F03 (mã hóa bằng khóa chủ), mỗi tài khoản 01 dòng `dichvu` = `goi_claude_NN`,
  `han` = lúc lưu + 365 ngày (không đọc được ngày hết hạn từ mã nên tính từ lúc lưu). Không ghi ra tệp nào khác.
- Đ2: mã chỉ đi qua biến môi trường của từng lần chạy CLI, đúng tài khoản; tài khoản khác bỏ biến này.
- Đ3: không ra F04, G04, N01, D03, câu lỗi, câu trả lời API (`kekhoa.che`). Đầu ra của `setup-token` chỉ giữ trong
  bộ nhớ phiên lấy mã tới lúc lưu xong rồi xóa.
- Đ5: gỡ tài khoản thì xóa dòng F03 (`dangnhap_goi.go`). Đ6: mã hết hạn thì không gọi tài khoản đó.
- Đ7: lấy mã mới thì thay dòng cũ (`kho.doi`). Đ8: chỉ nhận chuỗi bắt đầu `sk-ant-oat01-`; lưu xong, gọi thử đạt rồi
  mới đăng xuất kiểu đăng nhập cũ của thư mục đó.

Cách chạy `setup-token` học từ mã có sẵn ghi ở Sổ nguồn gốc (viết mới, không chép mã):
lệnh vẽ màn hình đầy đủ nên phải chạy trong khung giả lập dòng lệnh (pty, chỉ có trên Linux, macOS), khung thật rộng để
mã không bị ngắt dòng; lấy đường link trong siêu liên kết của dòng lệnh trước, không có thì lấy chữ hiện.
"""
import os
import re
import sqlite3
import subprocess
import threading
import time
from datetime import datetime, timedelta
from pathlib import Path

from maychu.dulieu import muigio
from maychu.dulieu import hoso, ketnoi
from maychu.hethong.kekhoa import kho
from maychu.hethong.kekhoa.che import che  # noqa: F401 - nơi khác gọi `madaihan.che`

TIEN_TO = "sk-ant-oat01-"
MA_RE = re.compile(r"sk-ant-oat01-[A-Za-z0-9_\-]{20,}")
BIEN = "CLAUDE_CODE_OAUTH_TOKEN"
BIEN_BO = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", BIEN)   # lượt gọi gói không bao giờ mang khóa API
SO_NGAY = 365                # mã `setup-token` sống 01 năm
SO_NGAY_NHAC = 7             # QĐ200: chuông nhắc mỗi ngày 01 lần từ 07 ngày trước (khóa Drive giữ 05 ngày, QĐ165)
SO_NGAY_VANG = 14            # QĐ198: thẻ màn 13 đổi màu Cảnh báo trong 14 ngày cuối (tính lúc hiện, không lưu)
COT, DONG = 500, 60          # khung giả lập rộng: mã dài không bị ngắt dòng
CHO_LINK_GIAY, CHO_MA_GIAY, HAN_PHIEN_GIAY = 20, 45, 900
BAO_SAI = ("invalid code", "invalid authorization", "oauth error", "failed to", "error:", "expired")


def dichvu(tk: int) -> str:
    return f"goi_claude_{tk:02d}"


TIEN_TO = "sk-ant-oat01-"
_KY_TU_AN = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u2060\ufeff"))
# N28 (QĐ216): chữ báo khi dán mã, viết ở 01 chỗ; anh duyệt nguyên văn (QĐ217, bảng Z15b dòng 22, 23)
CHU_DAN = {
    "trong": "{Gọi} dán mã dài hạn vào ô",
    "chua_tron": "Mã vừa dán có {n} ký tự, chưa trọn. Chép lại cả mã rồi dán lại",   # Z15b dòng 23 (CPO trình anh)
    "trung": "Tài khoản Claude này đã kết nối ở Tài khoản {tk}. Phần mềm không lưu mã. Thu hồi mã vừa tạo ở claude.ai/settings/claude-code",   # Z15b dòng 22
    # Y38d N30: CHỮ MỚI do CDO đề xuất, CHỜ ANH DUYỆT (CPO trình): khóa API, và chuỗi không có tiền tố
    "khoa_api": "Đây là khóa API, không phải mã dài hạn. Khóa API thêm ở thẻ Khóa API.",            # QĐ219 A1
    "sai_tien_to": "Đây không phải mã dài hạn (mã bắt đầu bằng sk-ant-oat01-).",                     # QĐ219 A2
    # QĐ219 A8 (N40: không gỡ mã): "Lấy tên, gói" đăng nhập nhầm tài khoản đã có ở ô khác
    "trung_dang_nhap_lai": "{{Gọi}} vừa đăng nhập tài khoản đã kết nối ở Tài khoản {tk}. Bấm Lấy tên, gói, đăng nhập đúng tài khoản của mã này.",
}


def lam_sach(ma) -> str:
    """N28 (a): bỏ mọi khoảng trắng, xuống dòng, ký tự ẩn mà bản chép từ cửa sổ lệnh mang theo; nhận dạng `TÊN=mã`
    (ví dụ dòng `CLAUDE_CODE_OAUTH_TOKEN=sk-ant-oat01-…`) và dấu nháy bao ngoài. Chữ đứng SAU mã thì không tự cắt
    (dễ cắt sai): để `hop_le` từ chối, câu báo chỉ chỗ dán."""
    s = "".join(str(ma or "").split()).translate(_KY_TU_AN)
    if TIEN_TO in s and not s.startswith(TIEN_TO):   # Y38c R9: chữ đứng trước mã (`TÊN=`, `Token:`, `export …=`) bỏ đi
        s = s[s.index(TIEN_TO):]
    return s.strip("'\"`")


def hop_le(ma: str) -> bool:
    return isinstance(ma, str) and bool(MA_RE.fullmatch(lam_sach(ma)))


def chu_loi_dan(ma, xungho: dict | None = None) -> str:
    """N28 (c): câu báo ghi số ký tự đã nhận (không hiện mã), chỉ đúng chỗ dán."""
    s = lam_sach(ma)
    if not s:
        return hoso.ghep_xungho(CHU_DAN["trong"], xungho)   # QĐ598: mặc định "bạn"
    if s.startswith("sk-ant-api"):   # Y38d N30: khóa API dán nhầm hộp
        return CHU_DAN["khoa_api"]
    if not s.startswith(TIEN_TO):
        return CHU_DAN["sai_tien_to"]
    return CHU_DAN["chua_tron"].format(n=len(s))


# ---------------- Két khóa ----------------
def _dong(tk: int, thumuc=None):
    try:
        c = ketnoi.mo("Baomat", thumuc)
    except (sqlite3.Error, OSError):   # máy chưa có tệp dữ liệu (lúc cài, bài kiểm không dữ liệu): coi như chưa có mã
        return None
    try:
        return c.execute("SELECT id, kytu_cuoi, han FROM kekhoa WHERE dichvu = ? AND trangthai = 'dung'"
                         " ORDER BY rowid DESC LIMIT 1", (dichvu(tk),)).fetchone()
    finally:
        c.close()


def thong_tin(tk: int, thumuc=None, bay: datetime | None = None) -> dict | None:
    """Thẻ màn 13: {kytu_cuoi, han, luu_luc, con_ngay, het, vang}; không bao giờ có mã."""
    d = _dong(tk, thumuc)
    if not d:
        return None
    _, cuoi, han = d
    bay = bay or muigio.bay()
    try:
        h = datetime.fromisoformat(han)
    except (TypeError, ValueError):
        return {"kytu_cuoi": cuoi, "han": None, "luu_luc": None, "con_ngay": None, "het": False, "vang": False}
    con = (muigio.ngay_so_lieu(h) - muigio.ngay_so_lieu(bay)).days   # ② QĐ636
    return {"kytu_cuoi": cuoi, "han": han, "luu_luc": (h - timedelta(days=SO_NGAY)).isoformat(timespec="seconds"),
            "con_ngay": con, "het": h <= bay, "vang": con <= SO_NGAY_VANG}


def lay(tk: int, thumuc=None) -> str | None:
    """Mã còn hạn của tài khoản (chỉ lớp gọi CLI dùng); hết hạn hoặc chưa có thì None."""
    d = _dong(tk, thumuc)
    if not d:
        return None
    try:
        if datetime.fromisoformat(d[2]) <= muigio.bay():
            return None
    except (TypeError, ValueError):
        return None
    try:
        return kho.doc(d[0], thumuc)
    except (KeyError, ValueError):
        return None


def luu(tk: int, ma: str, thumuc=None, nguoi: str = "hethong") -> dict:
    """Đ1, Đ7, Đ8: kiểm tiền tố rồi cất (thay dòng cũ nếu có). Trả thông tin thẻ."""
    ma = lam_sach(ma)
    if not hop_le(ma):
        raise ValueError(chu_loi_dan(ma, hoso.cua_nguoidung(nguoi, thumuc)))
    han = muigio.gio_luu(muigio.bay() + timedelta(days=SO_NGAY))
    cu = kho.tim(dichvu(tk), thumuc)
    if cu:
        kho.doi(cu, ma, thumuc, han=han)
    else:
        kho.cat(dichvu(tk), ma, thumuc, han=han, nguoi_nhap=nguoi)
    return thong_tin(tk, thumuc)


def xoa(tk: int, thumuc=None) -> bool:
    """Đ5: xóa hẳn dòng F03 (mã vẫn sống ở hãng tới khi thu hồi trên trang của hãng)."""
    c = ketnoi.mo("Baomat", thumuc)
    try:
        return c.execute("DELETE FROM kekhoa WHERE dichvu = ?", (dichvu(tk),)).rowcount > 0
    finally:
        c.close()


def moi_truong(env: dict, tk: int, dung_ma: bool = True, thumuc=None) -> dict:
    """Đ2: bỏ khóa API và mã của tài khoản khác; `dung_ma` thì đặt mã còn hạn của đúng tài khoản này."""
    for k in BIEN_BO:
        env.pop(k, None)
    if dung_ma:
        ma = lay(tk, thumuc)
        if ma:
            env[BIEN] = ma
    return env


# ---------------- Lấy mã bằng `claude setup-token` ----------------
_PHIEN: dict[int, dict] = {}
_KHOA = threading.Lock()
_OSC = re.compile(r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)")
_CSI = re.compile(r"\x1b\[[0-9;?<>=]*[ -/]*[@-~]")
_ESC = re.compile(r"\x1b[@-_]")
_LINK_RE = re.compile(r"https://[^\s\x07\x1b]*oauth/authorize[^\s\x07\x1b]*")
_KYTU_MA = re.compile(r"[A-Za-z0-9_\-]+")


def ho_tro() -> bool:
    """Máy có khung giả lập dòng lệnh (Linux, macOS). Không có thì chỉ dùng được nút Dán mã."""
    if os.name != "posix":
        return False
    try:
        import pty  # noqa: F401
    except ImportError:
        return False
    return True


def _chu_tron(tho: str) -> str:
    return _ESC.sub("", _CSI.sub("", _OSC.sub("", tho or "")))


def tim_link(tho: str) -> str:
    """Đích của siêu liên kết dòng lệnh (không bị màn hình cắt) trước, rồi tới chữ hiện."""
    for dich in re.findall(r"\x1b\]8;[^;]*;([^\x07\x1b]*)(?:\x07|\x1b\\)", tho or ""):
        if m := _LINK_RE.search(dich):
            return m.group(0)
    m = _LINK_RE.search(_chu_tron(tho))
    return m.group(0) if m else ""


def tim_ma(tho: str, da_ket_thuc: bool = False) -> str:
    """Mã đã in trọn: chỉ nhận dòng đã có xuống dòng phía sau (hoặc lệnh đã kết thúc); mã chạm cuối dòng thì nối các
    dòng sau chỉ gồm ký tự của mã, tới khi gặp dòng khác."""
    chu = re.sub(r"\r*\n", "\n", _chu_tron(tho)).replace("\r", "\n")
    dong = chu.split("\n")
    if not da_ket_thuc:
        dong = dong[:-1]
    for i, d in enumerate(dong):
        m = MA_RE.search(d)
        if not m:
            continue
        ma = m.group(0)
        if m.end() == len(d.rstrip()):
            xong = da_ket_thuc
            for sau in dong[i + 1:]:
                s = sau.strip()
                if not s or not _KYTU_MA.fullmatch(s):
                    xong = True
                    break
                ma += s
            if not xong:
                return ""
        return ma
    return ""


def _duoi(tho: str) -> str:
    """Vài dòng cuối lệnh in ra để nêu lý do lỗi; bỏ đường link, đã che mã."""
    ds = []
    for d in _chu_tron(tho).replace("\r", "\n").split("\n"):
        d = " ".join(d.split()).lstrip("✘✗✔✓×·•*>- ")
        if len(d) >= 4 and any(c.isalpha() for c in d) and not _LINK_RE.search(d):
            ds.append(che(d))
    return " ".join(ds[-2:])[:300]


def _dung(p: dict | None) -> None:
    if not p:
        return
    pr, fd = p.get("proc"), p.get("fd")
    p["tho"], p["ma"] = "", ""   # Đ3: quên đầu ra, kể cả mã
    if pr is not None and pr.poll() is None:
        try:
            os.killpg(pr.pid, 15)
        except (ProcessLookupError, PermissionError, OSError, AttributeError):
            pr.terminate()
        try:
            pr.wait(timeout=5)
        except subprocess.TimeoutExpired:
            pr.kill()
    if fd is not None:
        try:
            os.close(fd)
        except OSError:
            pass


def huy_lay(tk: int) -> None:
    with _KHOA:
        p = _PHIEN.pop(tk, None)
    _dung(p)


def _doc(tk: int, p: dict) -> None:
    while True:
        try:
            khuc = os.read(p["fd"], 4096)
        except OSError:
            break
        if not khuc:
            break
        with _KHOA:
            if _PHIEN.get(tk) is not p:
                return
            p["tho"] = (p["tho"] + khuc.decode("utf-8", "replace"))[-200_000:]
            if not p["url"]:
                p["url"] = tim_link(p["tho"])
            if not p["ma"]:
                p["ma"] = tim_ma(p["tho"])
            if p["da_gui"] and not p["ma"] and any(x in _chu_tron(khuc.decode("utf-8", "replace")).lower() for x in BAO_SAI):
                p["loi"] = _duoi(p["tho"]) or "Claude không nhận mã này"


def bat_dau_lay(tk: int, env: dict) -> dict:
    """Chạy `claude setup-token`, chờ đường link đăng nhập. {url} hoặc {loi, khong_ho_tro?}. `env`: môi trường của đúng
    tài khoản (thư mục cấu hình), đã bỏ khóa API và mã cũ: lệnh cấp mã cho gói nó đăng nhập, không dùng mã sẵn có."""
    if not ho_tro():
        return {"loi": "Máy chủ này không chạy được bước lấy mã tự động", "khong_ho_tro": True}   # N18b: câu hiện trong hộp Dán mã
    huy_lay(tk)
    import fcntl
    import pty
    import struct
    import termios
    chinh, phu = pty.openpty()
    try:
        fcntl.ioctl(phu, termios.TIOCSWINSZ, struct.pack("HHHH", DONG, COT, 0, 0))
    except OSError:
        pass
    e = moi_truong(dict(env), tk, dung_ma=False)
    e.update(TERM="xterm-256color", COLUMNS=str(COT), LINES=str(DONG))
    from maychu.hethong.mohinh import dangnhap_goi
    try:
        pr = subprocess.Popen([dangnhap_goi._cli("claude"), "setup-token"], stdin=phu, stdout=phu, stderr=phu, env=e,
                              start_new_session=True, close_fds=True)
    except (FileNotFoundError, OSError):
        os.close(chinh)
        os.close(phu)
        return {"loi": "Máy chủ chưa có công cụ đăng nhập Gói Claude"}
    os.close(phu)
    p = {"proc": pr, "fd": chinh, "tho": "", "url": "", "ma": "", "loi": "", "da_gui": False, "bat_luc": time.time()}
    with _KHOA:
        _PHIEN[tk] = p
    threading.Thread(target=_doc, args=(tk, p), daemon=True).start()
    het = time.time() + CHO_LINK_GIAY
    while time.time() < het:
        with _KHOA:
            if p["url"] or p["ma"]:
                return {"url": p["url"], "xong": bool(p["ma"])}
        if pr.poll() is not None:
            time.sleep(0.2)
            break
        time.sleep(0.2)
    with _KHOA:
        if p["url"] or p["ma"]:
            return {"url": p["url"], "xong": bool(p["ma"])}
        duoi = _duoi(p["tho"])
    huy_lay(tk)
    return {"loi": "Claude không đưa ra đường link đăng nhập", "chi_tiet": duoi}


def gui_ma(tk: int, ma_web: str, xungho: dict | None = None) -> dict:
    """Gõ mã trang đăng nhập hiện, chờ mã dài hạn. {ma} (chỉ cho lớp lưu, không trả ra API) hoặc {loi}."""
    ma_web = "".join(str(ma_web or "").split())
    if lam_sach(ma_web).startswith(TIEN_TO):   # N28 (b): mã dài hạn dán nhầm ô bước 2 → hủy lượt, lưu như Dán mã
        huy_lay(tk)
        return {"ma": lam_sach(ma_web), "dan_nham": True} if hop_le(ma_web) else {"loi": chu_loi_dan(ma_web, xungho)}
    with _KHOA:
        p = _PHIEN.get(tk)
    if not p:
        return {"loi": "Chưa bắt đầu lấy mã: bấm Lấy mã mới trước"}
    if time.time() - p["bat_luc"] > HAN_PHIEN_GIAY:
        huy_lay(tk)
        return {"loi": "Lượt lấy mã đã quá 15 phút: bấm Lấy mã mới"}
    if not ma_web and not p["ma"]:
        return {"loi": "Chưa có mã"}
    with _KHOA:
        if not p["ma"]:
            p["loi"], p["da_gui"] = "", True
    if not p["ma"]:
        try:
            os.write(p["fd"], ma_web.encode("utf-8"))
            time.sleep(0.15)
            os.write(p["fd"], b"\r")
        except OSError:
            huy_lay(tk)
            return {"loi": "Lượt lấy mã đã kết thúc: bấm Lấy mã mới"}
    het = time.time() + CHO_MA_GIAY
    while time.time() < het:
        with _KHOA:
            if p["ma"]:
                return {"ma": p["ma"]}
            if p["loi"]:
                loi = p["loi"]
                break
        if p["proc"].poll() is not None:
            time.sleep(0.3)
            with _KHOA:
                p["ma"] = p["ma"] or tim_ma(p["tho"], da_ket_thuc=True)
                if p["ma"]:
                    return {"ma": p["ma"]}
                loi = _duoi(p["tho"]) or "Lấy mã chưa được"
            huy_lay(tk)
            return {"loi": "Lấy mã chưa được: bấm Lấy link mới", "chi_tiet": loi}
        time.sleep(0.2)
    else:
        return {"loi": "Claude chưa trả mã sau 45 giây: bấm Lấy link mới"}
    return {"loi": "Mã chưa đúng hoặc đã hết hạn. Bấm Lấy link mới rồi dán mã mới.", "chi_tiet": loi}   # N17


def dang_lay(tk: int) -> bool:
    with _KHOA:
        return tk in _PHIEN


def don_phien() -> None:
    """Lượt lấy mã bỏ dở quá 15 phút."""
    with _KHOA:
        cu = [tk for tk, p in _PHIEN.items() if time.time() - p["bat_luc"] > HAN_PHIEN_GIAY]
    for tk in cu:
        huy_lay(tk)


def _trang_thai_cli(tk: int, dung_ma: bool) -> dict:
    """`claude auth status --json` của tài khoản (có hay không có mã dài hạn trong môi trường). Không ghi email."""
    from maychu.hethong.mohinh import dangnhap_goi as dg
    try:
        r = subprocess.run([dg._cli("claude"), "auth", "status", "--json"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=15, env=dg._env("claude", tk, tao=False, ma_daihan=dung_ma))
        import json
        d = json.loads((r.stdout or "").strip() or "{}")
        return {"loggedIn": bool(d.get("loggedIn")), "authMethod": che(str(d.get("authMethod") or ""))[:40]}
    except (OSError, ValueError, subprocess.TimeoutExpired, AttributeError):
        return {"loggedIn": None, "authMethod": ""}


def ket_noi(tk: int, ma: str, nguoi: str = "hethong", thumuc=None) -> dict:
    """Lưu mã (Đ1, Đ7, Đ8), gọi thử 01 câu ngắn, ghi 03 kết quả kiểm thật vào F04 (QĐ198 mục 04; không ghi mã, email),
    gọi thử đạt thì đăng xuất kiểu đăng nhập cũ của thư mục này (Đ8). Không bao giờ trả mã."""
    from maychu.hethong import nhatky
    from maychu.hethong.mohinh import congai, dangnhap_goi as dg
    cu = _trang_thai_cli(tk, dung_ma=False)            # đăng nhập kiểu cũ còn không
    chup = dg.chup_song(tk) if cu["loggedIn"] else None   # QĐ216 N1: chụp trước khi đăng xuất kiểu cũ
    if tk > 1:   # N4: trùng thì không lưu mã, không ghi tệp
        trung_tk = dg.tim_trung("claude", tk, (chup["email_bam"], chup["tochuc_bam"]) if chup else None)
        if trung_tk:
            return {"loi": CHU_DAN["trung"].format(tk=trung_tk), "trung_voi": trung_tk}
    trung_o1 = None
    if tk == 1 and chup:   # QĐ223 (G1b, cách B): ô 1 đăng nhập kiểu cũ nhầm tài khoản ô khác → vẫn lưu mã, không ghi tệp chụp
        trung_o1 = dg.tim_trung("claude", tk, (chup["email_bam"], chup["tochuc_bam"]))   # của ô kia, đăng xuất lượt nhầm, câu A8
        if trung_o1:
            chup = None
    cu_md = thong_tin(tk, thumuc)   # Y38d N29: mã cũ còn hạn thì giữ lại để trả về nếu mã mới gọi thử chưa được
    ma_cu = lay(tk, thumuc) if cu_md and not cu_md["het"] else None
    tt = luu(tk, ma, thumuc, nguoi)
    dg._NHO_TRANGTHAI.pop(("claude", tk), None)
    moi = _trang_thai_cli(tk, dung_ma=True)            # (c) `auth status` khi có mã dài hạn
    hs = dg.ho_so("claude", tk)                        # (a) trước khi đăng xuất kiểu cũ
    kiem = {"ten_truoc": bool(hs.get("ten_hien")), "goi_truoc": bool(hs.get("goi_ten"))}
    loi = ""
    try:
        kq = congai._goi_claude(tk, "Trả lời đúng 01 chữ: được", None)
        kiem["rate_limit_event"] = bool(kq.get("hanmuc"))   # (b)
        dat = True
        hanmuc_thu = kq.get("hanmuc") or {}
    except Exception as e:  # noqa: BLE001 - mọi lỗi gọi thử đều báo lại
        dat, loi = False, che(str(e))[:200]
        kiem["het_hanmuc"] = isinstance(e, congai.HetHanMuc)   # Y38d N37: hỏng vì hết hạn mức, không phải do mã
    giu_cu = not dat and ma_cu is not None and not kiem.get("het_hanmuc")   # QĐ222 (N43): hết hạn mức không phải lỗi mã → lưu mã mới
    if giu_cu:   # Y38d N29 (B): mã mới chưa gọi được thì trả mã cũ (giữ hạn cũ), không đụng tệp chụp, đăng nhập kiểu cũ
        kho.doi(kho.tim(dichvu(tk), thumuc), ma_cu, thumuc, han=cu_md["han"])
        tt = thong_tin(tk, thumuc)
        dg._NHO_TRANGTHAI.pop(("claude", tk), None)
    elif chup:   # N1: ghi tệp trước khi đăng xuất kiểu cũ; Y38c G1: ghi cả khi gọi thử chưa được (chặn trùng vẫn so được)
        dg.ghi_chup(tk, chup)
    else:      # Y38c R11: không chụp được (không còn đăng nhập kiểu cũ) thì bỏ tệp cũ — mã mới có thể của tài khoản khác (N6)
        dg.xoa_chup(tk)
    if trung_o1 or (dat and cu["loggedIn"]):   # QĐ223: lượt nhầm ở ô 1 đăng xuất cả khi gọi thử chưa được
        dg._dang_xuat("claude", tk)
        # Y38h L6: `_dang_xuat` kiểm lại bằng `trang_thai`, mà `trang_thai` coi mã dài hạn còn hạn là đã kết nối
        # → luôn báo "chưa ra" dù kiểu cũ đã thoát. Ghi theo `auth status` KHÔNG kèm mã (như bước `cu` ở trên).
        ra = _trang_thai_cli(tk, dung_ma=False)["loggedIn"]
        kiem["dang_xuat_cu"] = None if ra is None else not ra
    if dat:
        hs2 = dg.ho_so("claude", tk)
        kiem.update(ten_sau=bool(hs2.get("ten_hien")), goi_sau=bool(hs2.get("goi_ten")))
        nguon_id = dg.ghi_nguon("claude", tk, thumuc, nguoi=nguoi)
        if hanmuc_thu:   # QĐ216 mục 02: số đo hạn mức của lần gọi thử được lưu (trước đây bỏ qua)
            congai.ghi_han_muc(nguon_id, hanmuc_thu, thumuc)
    dg._NHO_TRANGTHAI.pop(("claude", tk), None)
    co = lambda v: "chưa rõ" if v is None else ("có" if v else "không")   # noqa: E731
    trung_txt = (f" · đăng nhập kiểu cũ trùng tài khoản {trung_o1:02d}, " + ("đã đăng xuất lượt nhầm" if kiem.get("dang_xuat_cu")
                 else "chưa rõ đã đăng xuất lượt nhầm" if kiem.get("dang_xuat_cu") is None else "chưa đăng xuất được lượt nhầm")
                 + ", không ghi tên, gói") if trung_o1 else ""   # QĐ223: chỉ số ô, không ghi định danh (QĐ164); đặt đầu dòng vì F04 cắt 300 chữ
    tom = (f"Gói Claude tài khoản {tk:02d} · mã dài hạn · gọi thử {'đạt' if dat else 'chưa được'}"
           + (" · hết hạn mức" if kiem.get("het_hanmuc") else "") + (" · giữ mã cũ" if giu_cu else "")   # Y38d N37, N29 (đầu dòng: F04 cắt 300 chữ)
           + trung_txt
           + f" · auth status loggedIn {co(moi['loggedIn'])}, authMethod {moi['authMethod'] or 'trống'}"
           f" · rate_limit_event {co(kiem.get('rate_limit_event'))}"
           f" · tên {co(kiem['ten_truoc'])}/{co(kiem.get('ten_sau'))}, gói {co(kiem['goi_truoc'])}/{co(kiem.get('goi_sau'))}"
           f" (trước/sau đăng xuất kiểu cũ) · kiểu cũ {'đã đăng xuất' if kiem.get('dang_xuat_cu') else 'không có' if not cu['loggedIn'] else 'chưa rõ' if (dat or trung_o1) and kiem.get('dang_xuat_cu') is None else 'giữ'}"
           + (f" · tên, gói theo đăng nhập kiểu cũ lúc {chup['chup_luc'][11:16]}" if chup and dat else " · chưa chụp được tên, gói")   # N7
           )
    nhatky.ghi("mohinh", "kiem_madaihan", tom, ketqua="dat" if dat else "loi", nguoi_id=None if nguoi == "hethong" else nguoi,
               lydo=loi or None, thumuc=thumuc)
    return {"xong": True, "goi_thu": dat, **({"loi_goi_thu": loi} if loi else {}), **({"giu_ma_cu": True} if giu_cu else {}),
            **({"het_hanmuc": True} if kiem.get("het_hanmuc") else {}),   # QĐ222: giao diện báo câu A15
            **({"trung_voi": trung_o1, "lay_lai": True,   # QĐ598: chữ cố định ghép theo người bấm (mặc định "bạn")
                "trung_chu": hoso.ghep_xungho(CHU_DAN["trung_dang_nhap_lai"].format(tk=trung_o1), hoso.cua_nguoidung(nguoi, thumuc))}
               if trung_o1 else {}), **(tt or {})}   # QĐ223: giao diện hiện ô A8 kèm nút "Lấy tên, gói" ở tài khoản 1


def kiem_gan_nhat(tk: int, thumuc=None) -> dict | None:
    """QĐ216 mục 02: dòng "Kiểm lần dán mã" trên thẻ, đọc F04 `kiem_madaihan` gần nhất của tài khoản (dòng không có mã)."""
    from maychu.dulieu import ketnoi
    cn = ketnoi.mo("Nhatky", thumuc)
    try:
        d = cn.execute("SELECT luc, ketqua, thamso_tomtat FROM nhatky_thaotac WHERE congcu = 'mohinh' AND lenhcon = 'kiem_madaihan'"
                       " AND substr(thamso_tomtat, 1, ?) = ? ORDER BY luc DESC LIMIT 1",
                       (len(f"Gói Claude tài khoản {tk:02d} ·"), f"Gói Claude tài khoản {tk:02d} ·")).fetchone()
    finally:
        cn.close()
    if not d:
        return None
    phan = d[2].split(" · ")
    return {"luc": d[0], "dat": d[1] == "dat", "het_hanmuc": "hết hạn mức" in phan, "giu_ma_cu": "giữ mã cũ" in phan,
            "chu": " · ".join(p for p in phan if p.startswith(("gọi thử", "tên, gói", "chưa chụp")))}
