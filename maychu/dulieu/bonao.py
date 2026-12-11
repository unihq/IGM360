"""Thư mục bộ não ngoài 07 tệp dữ liệu (bản 5, 0.10.0; Đ-a CDA 9.38, QĐ578, QĐ584; L03 – CPO áp A).

Cây từ bản đầu: `<dữ liệu>/bonao/chung/` là bộ não duy nhất lúc đầu, mỗi bộ não 01 kho git riêng (QĐ474). 0.10.0 chỉ
tạo thư mục và kho git `chung/` (chưa ghi tri thức – 0.12.0; chưa commit nên chưa cần tên người commit). Kho git ở
thư mục cha `bonao/` cho bộ quy tắc chung tạo ở 0.11.0 cùng nút tải, kèm `.gitignore` loại trừ thư mục con (L03).
Chạy lại không sao. Thiếu git (ảnh chưa cài) thì báo, không chặn khởi động; kiểm sau cập nhật chấm điểm "lược đồ" chưa đạt.

0.11.0 PD29 (T28, L03; CDA phiếu 16 mục 9.41 – CPO áp A 27/11/2026): `khoi_tao` tạo thêm kho git thư mục cha `bonao/`
với `.gitignore` theo DANH SÁCH CHO PHÉP (chỉ 04 chỗ tệp quy tắc + `.gitignore`) → kho `chung/` và mọi thư mục bộ não
khác không vào kho cha (0 mục gitlink 160000), tệp lạ ở gốc `bonao/` cũng không vào.
0.11.0 PD28 C5 (CDA SOAT-PD72-MA-KQ): `KHOA_GIT` là 01 khóa chung trong máy chủ giữa mọi lần ghi git ở `bonao/` và lúc
sao lưu nén thư mục (`saoluu._nen_thumuc`) – bản nén không chụp giữa chừng 01 lần commit của máy chủ.
"""
import logging
import os
import re
import shutil
import subprocess
import threading
from pathlib import Path

from maychu.dulieu import ketnoi

TEN_THUMUC = "bonao"
CHUNG = "chung"
GIAY_GIT = 30
log = logging.getLogger(__name__)

# PD28 C5 (a): RLock – 01 việc tải lên giữ khóa suốt lúc kiểm mã trùng + ghi tệp + commit (gọi lồng không tự khóa mình)
KHOA_GIT = threading.RLock()
# CDA SOAT-P7-MA N3: khóa trong 01 tiến trình là đủ vì máy chủ chạy 01 tiến trình uvicorn (`chay.py`, không `--workers`).
# Thêm `--workers` (nhiều tiến trình) thì PHẢI đổi khóa này sang khóa tệp (vd. `fcntl.flock` trên 01 tệp cạnh `bonao/`).
# PD28, QĐ623, QĐ697: chỗ tệp quy tắc trong kho cha (phiếu 18 mục 9.4: lõi + phụ lục; phiếu 16 mục 9.36 L6: quy tắc học)
TEP_LOI = "Quytac_Chung_AI.md"
TEP_HOC = "Quytac_Tuhoc_Bonao.md"
THUMUC_PHULUC = "Quytac_Chung_AI"
# PD29 – CDA phiếu 16 mục 9.41 (đính chính 9.39 L03 – `/*/` + `!/Quytac_Chung_AI/` để lọt mọi tệp ở gốc `bonao/`)
GITIGNORE_CHA = "\n".join(("/*", "!/.gitignore", f"!/{TEP_LOI}", f"!/{TEP_HOC}", f"!/{THUMUC_PHULUC}/")) + "\n"
# Git của máy chủ không đọc cấu hình máy (ký commit, móc, đổi xuống dòng): mọi lần chạy cùng 01 kết quả
TEN_COMMIT = "IGM360"
# 0.12.1a T121a-01 (QĐ578, QĐ584, QĐ814; CDA phiếu 24 mục 6.7.3): `bonao/<mã bộ não>/sources/<mã H15>/<mã H16>.md`.
# Mã bộ não do máy chủ cấp, chỉ ASCII thường không dấu (tên hiển thị có dấu để 0.13.0); `chung` là bộ não mặc định.
THUMUC_NGUON = "sources"
MA_BONAO = re.compile(r"[a-z0-9][a-z0-9_-]{0,39}")
# Phần lấy từ mã nguồn bên thứ ba (commit 91b5c0aa; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): server/default_brain.py
# `_BAD_CHARS` 34, `valid_folder` 42–49 – 01 đoạn đường, không ẩn, không `..`, không ký tự đường dẫn;
# IGM360 siết thêm: chỉ ASCII thường, số, `_`, `-` (mã gốc giữ tên có dấu – bài học 0.705.1, phiếu 24 mục 6.1).
_KY_TU_XAU = re.compile(r'[\\/:*?"<>|\x00-\x1f]')
THONGDIEP_KHOITAO = "khoitao: tạo bộ não"


def _moi_truong_git() -> dict:
    # CDA SOAT-P7-MA N1: GIT_OPTIONAL_LOCKS=0 – lệnh chỉ đọc (status, diff, rev-parse) không ghi lại `index`, nên không làm
    # bản nén sao lưu tưởng kho đổi (`saoluu._dau_git` vẫn giữ `index` trong dấu)
    return dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0",
                GIT_OPTIONAL_LOCKS="0")


def chay_git(noi: Path, *doi_so: str, git: str | None = None) -> subprocess.CompletedProcess:
    """01 lệnh git trong kho `noi` (danh sách đối số, không qua shell). Tên người commit cố định, không email thật."""
    git = git or _git()
    if not git:
        raise FileNotFoundError("git")
    return subprocess.run([git, "-C", str(noi), "-c", f"user.name={TEN_COMMIT}", "-c", "user.email=igm360",
                           "-c", "core.autocrlf=false", "-c", "core.quotepath=false", *doi_so], capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=GIAY_GIT, env=_moi_truong_git())


def thumuc_bonao(thumuc: Path | None = None) -> Path:
    return (thumuc or ketnoi.thumuc_dulieu()) / TEN_THUMUC


def _git() -> str | None:
    return shutil.which("git")


def la_kho_git(noi: Path) -> bool:
    """Kho git hợp lệ: có `.git/HEAD` và git tự nhận là thư mục làm việc của 01 kho."""
    git = _git()
    if not git or not (noi / ".git" / "HEAD").is_file():
        return False
    r = chay_git(noi, "rev-parse", "--is-inside-work-tree", git=git)   # N2: cùng môi trường git của máy chủ
    return r.returncode == 0 and r.stdout.strip() == "true"


def ma_hop_le(ma) -> bool:
    """T121a-01: mã bộ não dùng làm 01 tên thư mục dưới `bonao/` (xem chú thích `_KY_TU_XAU`)."""
    n = ma if isinstance(ma, str) else ""
    if not n or n != n.strip() or n in (".", "..") or n.startswith(".") or _KY_TU_XAU.search(n):
        return False
    return bool(MA_BONAO.fullmatch(n))


def thumuc(ma: str, thumuc_dl: Path | None = None) -> Path:
    """`<dữ liệu>/bonao/<mã>/`; mã sai luật → ValueError (đường luôn do máy chủ dựng từ mã, không nhận đường từ ngoài)."""
    if not ma_hop_le(ma):
        raise ValueError("mã bộ não không hợp lệ")
    return thumuc_bonao(thumuc_dl) / ma


def ma_cua_project(bonao_h15) -> str:
    """Bộ não của 01 project = cột H15 `bonao`; rỗng → `chung` (QĐ584). Mã sai luật → ValueError."""
    ma = bonao_h15.strip() if isinstance(bonao_h15, str) else ""
    if not ma:
        return CHUNG
    if not ma_hop_le(ma):
        raise ValueError("mã bộ não không hợp lệ")
    return ma


def _co_commit(noi: Path, git: str) -> bool:
    return chay_git(noi, "rev-parse", "--verify", "-q", "HEAD", git=git).returncode == 0


def _dung_bonao(noi: Path, git: str) -> str:
    """Thư mục 700 + `sources/` 700 + kho git + đúng 01 commit đầu `khoitao:` (phiếu 16 mục 9.43 điểm 6). Chạy lại: không
    thêm gì. Trả "moi" | "co_san" | "loi"."""
    nguon = noi / THUMUC_NGUON
    nguon.mkdir(parents=True, exist_ok=True)
    for p in (noi, nguon):
        os.chmod(p, 0o700)
    with KHOA_GIT:   # N2: mọi lệnh ghi git ở `bonao/` qua 01 khóa chung với sao lưu nén (C5 (a))
        moi = not la_kho_git(noi)
        if moi:
            r = chay_git(noi, "init", "-q", git=git)
            if r.returncode != 0 or not la_kho_git(noi):
                log.error("tạo kho git bộ não lỗi: mã thoát %s", r.returncode)
                return "loi"
        if not _co_commit(noi, git):
            r = chay_git(noi, "commit", "-q", "--allow-empty", "--no-verify", "-m", THONGDIEP_KHOITAO, git=git)
            if r.returncode != 0:
                log.error("commit đầu bộ não lỗi: mã thoát %s", r.returncode)
                return "loi"
    return "moi" if moi else "co_san"


def tao_bonao(ma: str, thumuc_dl: Path | None = None) -> str:
    """T121a-01: tạo 01 bộ não `bonao/<mã>/` (chưa có nút tạo / đổi tên / xóa – 0.13.0, QĐ578).
    Trả "moi" | "co_san" | "thieu_git" | "loi"."""
    noi = thumuc(ma, thumuc_dl)
    git = _git()
    if not git:
        return "thieu_git"
    thumuc_bonao(thumuc_dl).mkdir(parents=True, exist_ok=True)
    try:
        return _dung_bonao(noi, git)
    except (OSError, subprocess.SubprocessError):
        log.exception("tạo bộ não lỗi")
        return "loi"


def khoi_tao(thumuc: Path | None = None) -> dict:
    """Tạo `bonao/chung/` (quyền 700) và `git init` cho `chung/`. Trả {"chung": "moi" | "co_san" | "thieu_git" | "loi"}.
    0.12.1a T121a-01: thêm `sources/` và commit đầu `khoitao:` (cả `chung/` cũ chưa commit) – giá trị trả về giữ như 0.10.0."""
    goc = thumuc_bonao(thumuc)
    chung = goc / CHUNG
    chung.mkdir(parents=True, exist_ok=True)
    for p in (goc, chung):
        os.chmod(p, 0o700)
    cha = khoi_tao_cha(thumuc)   # PD29: kho cha (0.11.0); kết quả ghi nhật ký máy, không đổi giá trị trả về của 0.10.0
    if cha in ("thieu_git", "loi"):
        log.warning("kho git thư mục cha bộ não: %s", cha)
    git = _git()
    if not git:
        log.warning("chưa có git trong máy: chưa tạo kho git bộ não chung")
        return {"chung": "thieu_git"}
    moi = not la_kho_git(chung)
    if moi:
        with KHOA_GIT:   # N2: mọi lệnh ghi git ở `bonao/` qua 01 khóa chung với sao lưu nén (C5 (a))
            r = chay_git(chung, "init", "-q", git=git)
        if r.returncode != 0 or not la_kho_git(chung):
            log.error("tạo kho git bộ não chung lỗi: mã thoát %s", r.returncode)
            return {"chung": "loi"}
    try:
        kq = _dung_bonao(chung, git)   # T121a-01: `sources/` + commit đầu `khoitao:` (kho đã có ở trên)
    except (OSError, subprocess.SubprocessError):
        log.exception("tạo bộ não chung lỗi")
        kq = "loi"
    return {"chung": "moi" if moi and kq != "loi" else kq}


def khoi_tao_cha(thumuc: Path | None = None) -> str:
    """PD29: kho git thư mục cha `bonao/` + `.gitignore` danh sách cho phép (`GITIGNORE_CHA`). Chưa commit gì (commit
    `quytac:` đầu tiên do lần tải quy tắc đầu tiên làm, kèm `.gitignore` đã đưa vào chỉ mục). Chạy lại: không đổi gì.
    Trả "moi" | "co_san" | "thieu_git" | "loi"."""
    goc = thumuc_bonao(thumuc)
    goc.mkdir(parents=True, exist_ok=True)
    git = _git()
    if not git:
        return "thieu_git"
    with KHOA_GIT:
        moi = not la_kho_git(goc)
        try:
            if moi:
                r = chay_git(goc, "init", "-q", git=git)
                if r.returncode != 0 or not la_kho_git(goc):
                    log.error("tạo kho git thư mục cha bộ não lỗi: mã thoát %s", r.returncode)
                    return "loi"
            tep = goc / ".gitignore"
            try:
                cu = tep.read_text(encoding="utf-8")
            except OSError:
                cu = None
            if cu != GITIGNORE_CHA:
                fd = os.open(tep, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
                    f.write(GITIGNORE_CHA)
                if chay_git(goc, "add", "--", ".gitignore", git=git).returncode != 0:
                    return "loi"
        except (OSError, subprocess.SubprocessError):
            log.exception("tạo kho git thư mục cha bộ não lỗi")
            return "loi"
    return "moi" if moi else "co_san"


# 0.12.1a T121a-02 (QĐ474, QĐ814; CDA phiếu 24 mục 6.7.4 K1, K2): 01 hàm ghi + commit chỉ máy chủ trong `bonao/<mã>/`.
# Phần lấy từ mã nguồn bên thứ ba (commit 91b5c0aa; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): server/git_brain.py
# `commit_paths` 438–453 – `git add` ĐÚNG đường, không `-A`; server/team_gate.py `PROTECTED_PARTS` 77–85, dấu `HEAD` 81–85 –
# phần tên `.git` / `HEAD` không phân biệt hoa thường. Viết lại: đường do máy chủ dựng từ từng phần tên, kiểm
# `resolve()` nằm trong bộ não, từ chối liên kết tượng trưng ở mọi cấp; giữ `KHOA_GIT` suốt ghi + commit; commit `--only`.
# 0.12.3 T123-01 (QĐ474, QĐ601; phiếu 16 mục 9.11): thêm `hoc:` – mỗi thao tác / mẻ trên sổ tri thức 01 commit
TIEN_TO_COMMIT = ("khoitao:", "kho:", "hoc:", "tep:")   # tep: 0.12.4 T124-09 cây tệp bộ não (QĐ834)
_PHAN_CAM = frozenset({".git", "head"})
_PHAN_TEN = re.compile(r"[0-9A-Za-z][0-9A-Za-z._-]{0,99}")


class LoiDuong(ValueError):
    """Đường ghi trong bộ não sai luật K1 (máy chủ không ghi)."""


class LoiGhi(RuntimeError):
    """Ghi tệp hoặc git add / commit lỗi (K2) – người gọi xử lý (H16 `loi`, xóa `.md` chưa xong)."""


def duong_trong(ma: str, *phan: str, thumuc_dl: Path | None = None) -> Path:
    """K1: đường `bonao/<mã>/<phần 1>/…/<phần n>` do máy chủ dựng. Mỗi phần 01 tên ASCII (chữ, số, `.`, `_`, `-`, bắt đầu
    bằng chữ / số); từ chối `.git`, `HEAD` (mọi kiểu hoa thường), `..`, rỗng, ký tự đường dẫn; mọi cấp đã có không là liên
    kết tượng trưng; `resolve()` phải nằm trong bộ não."""
    goc = thumuc(ma, thumuc_dl)
    if not phan:
        raise LoiDuong("thiếu tên tệp")
    for x in phan:
        if not isinstance(x, str) or not _PHAN_TEN.fullmatch(x) or x.casefold() in _PHAN_CAM or ".." in x:
            raise LoiDuong("phần tên không hợp lệ")
    p = goc.joinpath(*phan)
    cap = goc
    for x in (None, *phan):
        if x is not None:
            cap = cap / x
        if cap.is_symlink():
            raise LoiDuong("liên kết tượng trưng")
    try:
        p.resolve().relative_to(goc.resolve())
    except (ValueError, OSError):
        raise LoiDuong("đường ra ngoài bộ não") from None
    return p


def _ghi_nguyen_tu(p: Path, chu: str) -> None:
    """Ghi nguyên tử (tệp tạm cùng thư mục rồi đổi tên 01 lần); tệp 600, thư mục 700 (khuôn `quytac._ghi_tep`)."""
    p.parent.mkdir(parents=True, exist_ok=True)
    os.chmod(p.parent, 0o700)
    tam = p.with_name(f".{p.name}.{os.getpid()}.tam")
    fd = os.open(tam, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(chu)
        os.replace(tam, p)
    finally:
        tam.unlink(missing_ok=True)
    os.chmod(p, 0o600)


def ghi_va_commit(ma: str, phan: tuple, chu: str, thongdiep: str, thumuc_dl: Path | None = None) -> dict:
    """K2: ghi 01 tệp + 01 commit chỉ chứa tệp đó, giữ `KHOA_GIT` suốt 02 bước. Chữ giống bản đang có → không commit.
    Trả {duong, commit (mã ngắn | None)}. Lỗi git → hoàn tác ngay trong khóa (CDA SOAT-0121a N1: tệp mới bỏ khỏi chỉ mục git
    rồi xóa; tệp đã có trả về bản HEAD) rồi LoiGhi – `git status` sạch."""
    kq = ghi_nhieu_va_commit(ma, [(phan, chu)], thongdiep, thumuc_dl=thumuc_dl)
    return {"duong": kq["duong"][0], "commit": kq["commit"]}


def ghi_nhieu_va_commit(ma: str, cac: list, thongdiep: str, thumuc_dl: Path | None = None) -> dict:
    """0.12.3 T123-01 (QĐ474 "mỗi mẻ 01 commit"; CDA phiếu 24 mục 6.31 điểm 01-1, 01-10): ghi N tệp [(phần đường, chữ)] +
    01 commit chỉ chứa đúng các tệp đó, giữ `KHOA_GIT` suốt các bước – 01 đường ghi chung với `ghi_va_commit` (gọi qua
    đây). Lỗi ghi tệp / git → mọi tệp về bản HEAD (tệp mới bỏ khỏi chỉ mục git + xóa) rồi báo lỗi – `git status` sạch.
    Trả {duong: [đường], commit (mã ngắn | None)}."""
    if not isinstance(thongdiep, str) or not thongdiep.startswith(TIEN_TO_COMMIT):
        raise ValueError("tiền tố commit không hợp lệ")
    if not cac:
        raise ValueError("không có tệp để ghi")
    git = _git()
    if not git:
        raise LoiGhi("thiếu git")
    with KHOA_GIT:
        ps = [duong_trong(ma, *phan, thumuc_dl=thumuc_dl) for phan, _ in cac]
        if len(set(ps)) != len(ps):
            raise ValueError("trùng tệp trong 01 lần ghi")
        goc = thumuc(ma, thumuc_dl)
        if not la_kho_git(goc):
            raise LoiGhi("bộ não chưa có kho git")
        rels = [p.relative_to(goc).as_posix() for p in ps]
        mois = [chay_git(goc, "cat-file", "-e", "HEAD:" + rel, git=git).returncode != 0 for rel in rels]

        def hoan_tac():
            for rel, p, moi in zip(rels, ps, mois):
                _hoan_tac(goc, rel, p, moi, git)

        try:
            for p, (_, chu) in zip(ps, cac):
                _ghi_nguyen_tu(p, chu)
        except OSError:
            if len(ps) > 1:   # 01 tệp: ghi nguyên tử, lỗi thì tệp chưa đổi (giữ như 0.12.1a)
                hoan_tac()
            raise
        if chay_git(goc, "add", "--", *rels, git=git).returncode != 0:
            hoan_tac()
            raise LoiGhi("git add lỗi")
        if chay_git(goc, "diff", "--cached", "--quiet", "--", *rels, git=git).returncode == 0:
            return {"duong": ps, "commit": None}
        r = chay_git(goc, "commit", "-q", "--no-verify", "-m", thongdiep, "--only", "--", *rels, git=git)
        if r.returncode != 0:
            hoan_tac()
            raise LoiGhi("git commit lỗi")
        h = chay_git(goc, "rev-parse", "--short", "HEAD", git=git)
        return {"duong": ps, "commit": (h.stdout or "").strip() or None}


def xoa_va_commit(ma: str, phan: tuple, thongdiep: str, thumuc_dl: Path | None = None) -> dict:
    """0.12.1b T121b-03 (QĐ504, QĐ810; CDA 6.12 P5 (f), K1, K2): xóa 01 tệp trong bộ não + 01 commit chỉ chứa tệp đó, giữ
    `KHOA_GIT` suốt 02 bước (cùng khuôn `ghi_va_commit`). Tệp không có trong HEAD và không có trên đĩa → {commit: None}.
    Lỗi git → tệp và chỉ mục git về bản HEAD rồi LoiGhi – `git status` sạch, nội dung còn trong lịch sử git (QĐ810)."""
    if not isinstance(thongdiep, str) or not thongdiep.startswith(TIEN_TO_COMMIT):
        raise ValueError("tiền tố commit không hợp lệ")
    git = _git()
    if not git:
        raise LoiGhi("thiếu git")
    with KHOA_GIT:
        p = duong_trong(ma, *phan, thumuc_dl=thumuc_dl)
        goc = thumuc(ma, thumuc_dl)
        if not la_kho_git(goc):
            raise LoiGhi("bộ não chưa có kho git")
        rel = p.relative_to(goc).as_posix()
        trong_head = chay_git(goc, "cat-file", "-e", "HEAD:" + rel, git=git).returncode == 0
        if not trong_head:
            p.unlink(missing_ok=True)
            return {"duong": p, "commit": None}
        if chay_git(goc, "rm", "-q", "--ignore-unmatch", "--", rel, git=git).returncode != 0:
            _hoan_tac(goc, rel, p, False, git)
            raise LoiGhi("git rm lỗi")
        r = chay_git(goc, "commit", "-q", "--no-verify", "-m", thongdiep, "--only", "--", rel, git=git)
        if r.returncode != 0:
            _hoan_tac(goc, rel, p, False, git)
            raise LoiGhi("git commit lỗi")
        h = chay_git(goc, "rev-parse", "--short", "HEAD", git=git)
        return {"duong": p, "commit": (h.stdout or "").strip() or None}


def xoa_nhieu_va_commit(ma: str, cac_phan: list, thongdiep: str, thumuc_dl: Path | None = None) -> dict:
    """0.12.4 T124-09 (QĐ835 (c), QĐ834 "xóa = 01 commit hoàn tác được"; CDA phiếu 24 mục 6.37.3, 6.37.6): xóa N tệp trong bộ
    não + 01 commit chỉ chứa đúng các tệp đó, giữ `KHOA_GIT` suốt các bước (cùng khuôn `xoa_va_commit`, `ghi_nhieu_va_commit`).
    Tệp không có trong HEAD → chỉ xóa trên đĩa. Không tệp nào có trong HEAD → {commit: None}. Lỗi git → mọi tệp về bản
    HEAD rồi LoiGhi – `git status` sạch. Trả {duong: [đường], commit (mã ngắn | None)}."""
    if not isinstance(thongdiep, str) or not thongdiep.startswith(TIEN_TO_COMMIT):
        raise ValueError("tiền tố commit không hợp lệ")
    if not cac_phan:
        raise ValueError("không có tệp để xóa")
    git = _git()
    if not git:
        raise LoiGhi("thiếu git")
    with KHOA_GIT:
        ps = [duong_trong(ma, *phan, thumuc_dl=thumuc_dl) for phan in cac_phan]
        if len(set(ps)) != len(ps):
            raise ValueError("trùng tệp trong 01 lần xóa")
        goc = thumuc(ma, thumuc_dl)
        if not la_kho_git(goc):
            raise LoiGhi("bộ não chưa có kho git")
        rels = [p.relative_to(goc).as_posix() for p in ps]
        co = [chay_git(goc, "cat-file", "-e", "HEAD:" + rel, git=git).returncode == 0 for rel in rels]
        for p, c in zip(ps, co):
            if not c:
                p.unlink(missing_ok=True)
        rels_head = [rel for rel, c in zip(rels, co) if c]
        if not rels_head:
            return {"duong": ps, "commit": None}

        def hoan_tac():
            for rel, p, c in zip(rels, ps, co):
                if c:
                    _hoan_tac(goc, rel, p, False, git)

        if chay_git(goc, "rm", "-q", "--ignore-unmatch", "--", *rels_head, git=git).returncode != 0:
            hoan_tac()
            raise LoiGhi("git rm lỗi")
        r = chay_git(goc, "commit", "-q", "--no-verify", "-m", thongdiep, "--only", "--", *rels_head, git=git)
        if r.returncode != 0:
            hoan_tac()
            raise LoiGhi("git commit lỗi")
        h = chay_git(goc, "rev-parse", "--short", "HEAD", git=git)
        return {"duong": ps, "commit": (h.stdout or "").strip() or None}


def thay_va_commit(ma: str, phan_moi: tuple, chu: str, phan_cu: tuple | None, thongdiep: str,
                   thumuc_dl: Path | None = None) -> dict:
    """0.12.1b T121b-04 (QĐ506, QĐ810; CDA 6.12 P5): ghi bản chữ mới + xóa bản chữ cũ trong CÙNG 01 commit `kho:`, giữ
    `KHOA_GIT` suốt các bước. `phan_cu` None hoặc tệp cũ không có trong HEAD → chỉ ghi tệp mới. Lỗi git → cả 02 tệp về
    bản HEAD (tệp mới bỏ khỏi chỉ mục git + xóa) rồi LoiGhi – `git status` sạch."""
    if not isinstance(thongdiep, str) or not thongdiep.startswith(TIEN_TO_COMMIT):
        raise ValueError("tiền tố commit không hợp lệ")
    git = _git()
    if not git:
        raise LoiGhi("thiếu git")
    with KHOA_GIT:
        p = duong_trong(ma, *phan_moi, thumuc_dl=thumuc_dl)
        q = duong_trong(ma, *phan_cu, thumuc_dl=thumuc_dl) if phan_cu else None
        goc = thumuc(ma, thumuc_dl)
        if not la_kho_git(goc):
            raise LoiGhi("bộ não chưa có kho git")
        rel = p.relative_to(goc).as_posix()
        rel_cu = q.relative_to(goc).as_posix() if q else None
        moi = chay_git(goc, "cat-file", "-e", "HEAD:" + rel, git=git).returncode != 0
        co_cu = bool(rel_cu) and chay_git(goc, "cat-file", "-e", "HEAD:" + rel_cu, git=git).returncode == 0

        def hoan_tac():
            _hoan_tac(goc, rel, p, moi, git)
            if co_cu:
                _hoan_tac(goc, rel_cu, q, False, git)

        _ghi_nguyen_tu(p, chu)
        cac = [rel]
        if chay_git(goc, "add", "--", rel, git=git).returncode != 0:
            hoan_tac()
            raise LoiGhi("git add lỗi")
        if co_cu:
            if chay_git(goc, "rm", "-q", "--ignore-unmatch", "--", rel_cu, git=git).returncode != 0:
                hoan_tac()
                raise LoiGhi("git rm lỗi")
            cac.append(rel_cu)
        elif q is not None:
            q.unlink(missing_ok=True)
        if chay_git(goc, "diff", "--cached", "--quiet", "--", *cac, git=git).returncode == 0:
            return {"duong": p, "commit": None}
        r = chay_git(goc, "commit", "-q", "--no-verify", "-m", thongdiep, "--only", "--", *cac, git=git)
        if r.returncode != 0:
            hoan_tac()
            raise LoiGhi("git commit lỗi")
        h = chay_git(goc, "rev-parse", "--short", "HEAD", git=git)
        return {"duong": p, "commit": (h.stdout or "").strip() or None}


def hoan_tac_commit(ma: str, commit: str, thongdiep: str, thumuc_dl: Path | None = None) -> dict:
    """0.12.1b T121b-04 (CDA N7; QĐ810): 01 commit `kho:` đảo đúng các tệp của `commit` – tệp có ở commit cha thì lấy lại bản
    cha, không có thì xóa – giữ `KHOA_GIT`. Dùng khi commit bản chữ đã xong mà ghi dữ liệu kho lỗi: bộ não về đúng trạng thái
    trước, lịch sử giữ cả 02 commit. Lỗi → các tệp về bản HEAD rồi LoiGhi (git status sạch)."""
    if not isinstance(thongdiep, str) or not thongdiep.startswith(TIEN_TO_COMMIT):
        raise ValueError("tiền tố commit không hợp lệ")
    if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{4,40}", commit):
        raise ValueError("mã commit không hợp lệ")
    git = _git()
    if not git:
        raise LoiGhi("thiếu git")
    with KHOA_GIT:
        goc = thumuc(ma, thumuc_dl)
        r = chay_git(goc, "diff-tree", "--no-commit-id", "--name-only", "-r", commit, git=git)
        cac = [x for x in (r.stdout or "").splitlines() if x]
        if r.returncode != 0 or not cac:
            raise LoiGhi("không đọc được tệp của commit")
        trong_head = {rel: chay_git(goc, "cat-file", "-e", "HEAD:" + rel, git=git).returncode == 0 for rel in cac}

        def ve_head():
            for rel in cac:
                _hoan_tac(goc, rel, duong_trong(ma, *rel.split("/"), thumuc_dl=thumuc_dl), not trong_head[rel], git)

        for rel in cac:
            duong_trong(ma, *rel.split("/"), thumuc_dl=thumuc_dl)          # chỉ tệp nằm trong bộ não
            if chay_git(goc, "cat-file", "-e", f"{commit}^:{rel}", git=git).returncode == 0:
                ok = chay_git(goc, "checkout", f"{commit}^", "--", rel, git=git).returncode == 0
            else:
                ok = chay_git(goc, "rm", "-q", "--ignore-unmatch", "--", rel, git=git).returncode == 0
            if not ok:
                ve_head()
                raise LoiGhi("git lấy lại bản cũ lỗi")
        if chay_git(goc, "commit", "-q", "--no-verify", "-m", thongdiep, "--only", "--", *cac, git=git).returncode != 0:
            ve_head()
            raise LoiGhi("git commit lỗi")
        h = chay_git(goc, "rev-parse", "--short", "HEAD", git=git)
        return {"commit": (h.stdout or "").strip() or None, "tep": cac}


def _hoan_tac(goc: Path, rel: str, p: Path, moi: bool, git: str) -> None:
    """Gọi trong `KHOA_GIT`: tệp mới → bỏ khỏi chỉ mục + xóa; tệp đã có → chỉ mục và tệp về bản HEAD."""
    if moi:
        chay_git(goc, "rm", "-q", "--cached", "--ignore-unmatch", "--", rel, git=git)
        p.unlink(missing_ok=True)
    else:
        chay_git(goc, "reset", "-q", "--", rel, git=git)
        chay_git(goc, "checkout", "-q", "--", rel, git=git)


def kho_cha_san_sang(thumuc: Path | None = None) -> bool:
    """Trước khi ghi tệp quy tắc (PD28): có git và kho cha hợp lệ – thiếu thì báo, không ghi nửa chừng."""
    return khoi_tao_cha(thumuc) in ("moi", "co_san")


def hop_le(thumuc: Path | None = None) -> bool:
    """Kiểm sau cập nhật (bản 5): `bonao/chung/` là kho git hợp lệ."""
    return la_kho_git(thumuc_bonao(thumuc) / CHUNG)


# 0.11.0 PD72 C4 (CDA SOAT-PD72-KQ): mã 0.11.0 (f379479) chưa có chỉ mục nào dựng từ `bonao/` (dò mã 29/11),
# nên khôi phục `bonao/` chỉ cần chỗ đánh dấu tối thiểu: 01 tệp dấu NGOÀI `bonao/` (không lọt vào kho git,
# không vào bản nén). Bản có chỉ mục (0.12.0) đọc `chimuc_cu` để dựng lại rồi gọi `xoa_dau_chimuc`.
TEP_CHIMUC_CU = ".bonao_chimuc_cu"


def danh_dau_chimuc_cu(thumuc: Path | None = None) -> Path:
    from maychu.dulieu import muigio
    p = (thumuc or ketnoi.thumuc_dulieu()) / TEP_CHIMUC_CU
    fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(muigio.gio_luu())
    return p


def chimuc_cu(thumuc: Path | None = None) -> bool:
    return ((thumuc or ketnoi.thumuc_dulieu()) / TEP_CHIMUC_CU).exists()


def xoa_dau_chimuc(thumuc: Path | None = None) -> None:
    ((thumuc or ketnoi.thumuc_dulieu()) / TEP_CHIMUC_CU).unlink(missing_ok=True)
