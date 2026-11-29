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


def khoi_tao(thumuc: Path | None = None) -> dict:
    """Tạo `bonao/chung/` (quyền 700) và `git init` cho `chung/`. Trả {"chung": "moi" | "co_san" | "thieu_git" | "loi"}."""
    goc = thumuc_bonao(thumuc)
    chung = goc / CHUNG
    chung.mkdir(parents=True, exist_ok=True)
    for p in (goc, chung):
        os.chmod(p, 0o700)
    cha = khoi_tao_cha(thumuc)   # PD29: kho cha (0.11.0); kết quả ghi nhật ký máy, không đổi giá trị trả về của 0.10.0
    if cha in ("thieu_git", "loi"):
        log.warning("kho git thư mục cha bộ não: %s", cha)
    if la_kho_git(chung):
        return {"chung": "co_san"}
    git = _git()
    if not git:
        log.warning("chưa có git trong máy: chưa tạo kho git bộ não chung")
        return {"chung": "thieu_git"}
    with KHOA_GIT:   # N2: mọi lệnh ghi git ở `bonao/` qua 01 khóa chung với sao lưu nén (C5 (a))
        r = chay_git(chung, "init", "-q", git=git)
    if r.returncode != 0 or not la_kho_git(chung):
        log.error("tạo kho git bộ não chung lỗi: mã thoát %s", r.returncode)
        return {"chung": "loi"}
    return {"chung": "moi"}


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
