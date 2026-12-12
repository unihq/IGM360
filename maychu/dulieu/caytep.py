"""Cây tệp bộ não – 0.12.4 T124-09 phần 2 (QĐ834 anh "B. Cả cây tệp": cây tệp bộ não như menu thư mục của mã tham khảo, vùng
cấm, xóa = 01 commit hoàn tác được; CDA phiếu 24 mục 6.37.6). 0 bảng, 0 cột.

- Đường gọi: danh sách, đọc, tạo tệp / thư mục, ghi, đổi tên, xóa, hoàn tác, tải nén. Chỉ Chủ (QĐ483 – kiểm ở `web/api.py`).
- Mỗi thao tác ghi = 01 commit `tep:` trong kho git của bộ não, giữ `bonao.KHOA_GIT` (QĐ474: bộ não là kho git); hoàn tác =
  `bonao.hoan_tac_commit` chỉ cho commit `tep:`. Thư mục rỗng: chỉ tạo trên đĩa (git không giữ thư mục rỗng), 0 commit.
- Vùng cấm (QĐ473, QĐ504, QĐ601 Phần 1; CDA 6.37.6): `sources/` (chỉ đường kho ghi), 04 tệp tri thức (chỉ `trithuc.ap_dung`
  ghi), tên bắt đầu `_` (`_nhatky-hoc/`…) → chỉ đọc, tải; tên bắt đầu `.` (`.git`) → ẩn, không đọc. Liên kết tượng trưng → không
  theo, không hiện.
- Tên mới: luật tên của `bonao.duong_trong` (ASCII, bắt đầu bằng chữ / số); tệp mới chỉ `.md` / `.txt` (không đuôi → `.md`).
- Nhật ký F04: chỉ thao tác + mã commit, 0 tên tệp, 0 chữ tệp (CDA C4).
- Ghim / mở sẵn (P12 – CPO tự quyết QĐ723 theo QĐ469, QĐ841): `_caytep.json` ở gốc bộ não {ghim: [...], mo: [...]}, mỗi danh
  sách ≤ 50 đường thư mục; ngoài git (0 commit mỗi lần mở / gập), ẩn khỏi cây và tệp nén, vùng "_" nên AI không đọc. Thư mục
  không còn → không trả, vẫn giữ tới lần lưu sau; đổi tên / xóa qua cây tệp → mục đi theo / bỏ.

Phần lấy từ mã nguồn bên thứ ba (commit 838ea70c; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md): server/main.py
(`files_list` 12599–12648, `files_read` 12928–12945, `files_write` / `files_mkdir` / `files_delete` / `files_rename` 12948–13004,
`_zip_scan` / `_zip_dir_sync` / trần nén 13094–13151, `_tree_prefs_follow` 13007–13016, `files_search` 12705–12790 – tìm theo
Tên / Nội dung), server/vault_tree_prefs.py (`clean_paths`,
`read`, `moved` 28–117) – viết lại: vùng cấm, 01 commit / thao tác thay xóa hẳn, tên ASCII, ghim / mở lưu trong bộ não.
"""
from __future__ import annotations

import json
import logging
import os
import re
import shutil
import tempfile
import time
import zipfile
from pathlib import Path

from maychu.dulieu import bonao, ketnoi

log = logging.getLogger(__name__)

THUMUC_TAM = "tam_caytep"           # tệp nén tạm: ngoài bonao/, xóa sau khi gửi
DOC_TOIDA = 2_000_000               # byte – đọc lớn hơn thì tải về (như mã tham khảo)
NEN_TOIDA_TEP = 20_000              # trần nén (như mã tham khảo)
NEN_TOIDA_BYTE = 2 * 1024 ** 3
DUOI_TAO = (".md", ".txt")
TIEN_TO = "tep:"
TEP_CAYTEP = "_caytep.json"         # ghim / mở sẵn của cây tệp (P12)
TRUONG_CAY = ("ghim", "mo")
GHIM_TOIDA = 50
TIM_TOIDA = 50                      # kết quả tìm tối đa (mã tham khảo mặc định 50)
TIM_TEP_TOIDA = 1_000_000           # byte – tìm Nội dung bỏ qua tệp lớn hơn (như mã tham khảo)
TIM_DUOI = (".md", ".txt", ".json", ".csv")
# Trần tổng 01 lượt tìm (CPO tự quyết QĐ723 theo CDA 6.37.37; mã tham khảo chỉ có trần kết quả + trần 01 tệp, KHÔNG có trần tổng –
# 03 số dưới đây CTO đặt, ước lượng chưa đo): quá trần → dừng, trả kết quả đã có + `con` = True.
TIM_SO_TEP = 2_000                  # tệp đã xét (tên hoặc nội dung)
TIM_BYTE = 20_000_000               # byte đã đọc (Nội dung)
TIM_GIAY = 3.0                      # giây


class LoiCay(Exception):
    """`ma_http`, `ma`: ten_sai (400) · vung_cam (403) · khong_co (404) · da_co / khong_phai_tep (409) · qua_lon (413) ·
    khong_doc_duoc (415) · loi_ghi (500)."""

    def __init__(self, ma_http: int, ma: str):
        super().__init__(ma)
        self.ma_http, self.ma = ma_http, ma


def _goc(ma: str, thumuc_dl) -> Path:
    if not bonao.ma_hop_le(ma):
        raise LoiCay(404, "khong_co")
    g = bonao.thumuc(ma, thumuc_dl)
    if not g.is_dir() or g.is_symlink() or not bonao.la_kho_git(g):
        raise LoiCay(404, "khong_co")
    return g


def _phan(duong) -> tuple:
    """Đường tương đối gốc bộ não → các phần; "" = gốc. Từ chối `\\`, rỗng giữa, `.`, `..`, ký tự điều khiển, tên ẩn."""
    if (not isinstance(duong, str) or len(duong) > 1024 or "\\" in duong or duong.startswith("/")
            or re.search(r"[\x00-\x1f]", duong)):
        raise LoiCay(400, "ten_sai")
    d = duong.strip("/")
    if not d:
        return ()
    phan = tuple(d.split("/"))
    if any(x in ("", ".", "..") or x.startswith(".") for x in phan):
        raise LoiCay(400, "ten_sai")
    return phan


def _duong(goc: Path, phan: tuple) -> Path:
    """Đường thật trong bộ não; mọi cấp không là liên kết tượng trưng; `resolve()` nằm trong gốc."""
    p = goc
    for x in phan:
        p = p / x
        if p.is_symlink():
            raise LoiCay(400, "ten_sai")
    try:
        p.resolve().relative_to(goc.resolve())
    except (ValueError, OSError):
        raise LoiCay(400, "ten_sai") from None
    return p


def chi_doc(phan: tuple) -> bool:
    """Vùng cấm ghi: `sources/…`, 04 tệp tri thức ở gốc, mọi phần tên bắt đầu `_`."""
    from maychu.dulieu import trithuc
    if not phan:
        return False
    tt = {x.casefold() for x in trithuc.TEP.values()}   # casefold: ổ không phân biệt hoa thường (QA KD5, CDA ghi chú)
    return (phan[0].casefold() == bonao.THUMUC_NGUON or (len(phan) == 1 and phan[0].casefold() in tt)
            or any(x.startswith("_") for x in phan))


# 0.12.4 (CPO tự áp QĐ723; căn cứ QĐ834 tải thư mục nén, QĐ578 tệp .zip giải nén được trên máy Windows): tên dành riêng của
# Windows – phần trước dấu "." đầu tiên, mọi kiểu hoa thường. Chỉ chặn tên MỚI (tạo / đổi tên), không chặn đọc tệp đã có.
TEN_WINDOWS = frozenset({"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)), *(f"lpt{i}" for i in range(1, 10))})


def _ten_moi(ten, loai: str) -> str:
    if not isinstance(ten, str):
        raise LoiCay(400, "ten_sai")
    ten = ten.strip()
    if loai == "tep" and ten and "." not in ten:
        ten += ".md"
    if not bonao._PHAN_TEN.fullmatch(ten) or ten.casefold() in bonao._PHAN_CAM or ".." in ten:
        raise LoiCay(400, "ten_sai")
    if loai == "tep" and not ten.lower().endswith(DUOI_TAO):
        raise LoiCay(400, "ten_sai")
    if ten.split(".", 1)[0].casefold() in TEN_WINDOWS:
        raise LoiCay(400, "ten_danh_rieng")
    return ten


def _rel(phan: tuple) -> str:
    return "/".join(phan)


def _f04(lenhcon: str, tomtat: str, nguoi: str | None, thumuc_dl) -> None:
    try:
        from maychu.hethong import nhatky
        nhatky.ghi("caytep", lenhcon, tomtat, nguoi_id=nguoi, thumuc=thumuc_dl)
    except Exception:  # noqa: BLE001 - nhật ký lỗi không chặn thao tác đã xong
        pass


def _git(goc: Path, *doi_so: str):
    g = bonao._git()
    if not g:
        raise LoiCay(500, "loi_ghi")
    return bonao.chay_git(goc, *doi_so, git=g)


def _commit(goc: Path, thongdiep: str, rels: list) -> str | None:
    """Gọi trong KHOA_GIT sau khi đã `git add -A` các đường: 01 commit chỉ chứa các đường đó; không có gì đổi → None."""
    if _git(goc, "diff", "--cached", "--quiet", "--", *rels).returncode == 0:
        return None
    if _git(goc, "commit", "-q", "--no-verify", "-m", thongdiep, "--", *rels).returncode != 0:
        raise LoiCay(500, "loi_ghi")
    return (_git(goc, "rev-parse", "--short", "HEAD").stdout or "").strip() or None


# ---- đọc

def danh_sach(ma: str, duong: str = "", thumuc_dl=None) -> dict:
    goc = _goc(ma, thumuc_dl)
    phan = _phan(duong)
    d = _duong(goc, phan)
    if not d.is_dir():
        raise LoiCay(404, "khong_co")
    muc = []
    for p in d.iterdir():
        if p.name.startswith(".") or p.is_symlink() or (not phan and p.name == TEP_CAYTEP):
            continue
        try:
            st = p.stat()
        except OSError:
            continue
        thumuc = p.is_dir()
        muc.append({"ten": p.name, "loai": "thumuc" if thumuc else "tep", "co": 0 if thumuc else st.st_size,
                    "luc": int(st.st_mtime), "chi_doc": chi_doc(phan + (p.name,))})
    muc.sort(key=lambda x: (x["loai"] != "thumuc", x["ten"].casefold()))
    return {"duong": _rel(phan), "chi_doc": chi_doc(phan), "muc": muc}


def doc(ma: str, duong: str, thumuc_dl=None) -> dict:
    goc = _goc(ma, thumuc_dl)
    phan = _phan(duong)
    p = _duong(goc, phan)
    if not phan or not p.is_file():
        raise LoiCay(404, "khong_co")
    if p.stat().st_size > DOC_TOIDA:
        raise LoiCay(413, "qua_lon")
    try:
        chu = p.read_bytes().decode("utf-8")
    except UnicodeDecodeError:
        raise LoiCay(415, "khong_doc_duoc") from None
    cd = chi_doc(phan)
    return {"duong": _rel(phan), "ten": p.name, "chu": chu, "chi_doc": cd,
            "sua_duoc": not cd and p.suffix.lower() in DUOI_TAO}


def _cat_trich(chu: str, i: int) -> str:
    """Đoạn trích quanh chữ khớp: ≈ 20 ký tự trước (QA 12/12: từ khớp không bị cắt ở ô hẹp; mã tham khảo 40), ≈ 100 ký tự sau;
    cắt ở ranh giới từ, đoạn bị cắt có "…" (CDO S6)."""
    a, b = max(0, i - 20), min(len(chu), i + 100)
    if a > 0:
        j = chu.find(" ", a, i)
        a = j + 1 if j >= 0 else a
    if b < len(chu):
        j = chu.rfind(" ", i, b)
        b = j if j > i else b
    return ("…" if a > 0 else "") + " ".join(chu[a:b].split()) + ("…" if b < len(chu) else "")


_TEP_SO = frozenset({"suthat.md", "trithuc.md", "quyetdinh.md", "cauhoi.md"})   # 04 tệp sổ ở gốc bộ não (trithuc.TEP)


def _khop_so(chu: str, ql: str) -> tuple:
    """Tệp sổ: mục đầu tiên có chữ khớp trong nội dung → (dòng đầu của mục, trích từ nội dung). Dòng ngoài khuôn mục (chữ
    anh tự ghi) tìm như tệp thường. Không khớp → (0, "")."""
    from maychu.dulieu import trithuc
    dong = 1
    for loai, x in trithuc.doc_chu(chu)[0]:
        bai = x.noidung if loai == "muc" else x
        i = bai.casefold().find(ql)
        if i >= 0:
            return dong, _cat_trich(bai, i)
        dong += 2 if loai == "muc" else 1
    return 0, ""


def tim(ma: str, q, kieu, thumuc_dl=None, gan: bool = False) -> dict:
    """Tìm tệp trong bộ não (bản vẽ QĐ842 chip Tên · Nội dung): `ten` khớp tên tệp không phân biệt dấu, nhiều từ khớp khi tên có
    đủ các từ; `noidung` khớp chữ thường trong tệp chữ ≤ 1 MB, trả dòng + đoạn trích. Không vào tên bắt đầu "." / "_" (`.git`,
    `_nhatky-hoc`, `_caytep.json` – AI, máy chủ dùng), không theo liên kết tượng trưng. {muc: [{duong, ten, khop, dong, trich}],
    con: còn kết quả ngoài trần}. `gan` (ô Tìm trong Bộ não của khung thư mục, cách C CDA 6.37.50): chỉ mục gắn được – tệp
    .md / .txt và thư mục ngoài vùng cấm (`bonao_tep.ten_duoc`); thư mục khớp tên thêm `thumuc: true`, `so_tep`."""
    from maychu.hethong.mohinh.loc_cau import bo_dau
    if kieu not in ("ten", "noidung") or not isinstance(q, str) or len(q) > 200 or re.search(r"[\x00-\x1f]", q):
        raise LoiCay(400, "sai")
    goc = _goc(ma, thumuc_dl)
    q = q.strip()
    if not q:
        return {"muc": [], "con": False}
    ql, qf = q.casefold(), bo_dau(q)
    tu = qf.split()
    muc, con = [], False
    so_tep, so_byte, het_luc = 0, 0, time.monotonic() + TIM_GIAY
    if gan:
        from maychu.hethong.mohinh import bonao_tep
    for dd, ds_tm, ds_tep in os.walk(goc):
        d = Path(dd)
        ds_tm[:] = sorted(x for x in ds_tm if not x.startswith((".", "_")) and not (d / x).is_symlink())
        if gan and kieu == "ten":
            for ten in ds_tm:
                rel = tuple((d / ten).relative_to(goc).parts)
                bd = bo_dau(ten)
                if not bonao_tep.ten_duoc(rel) or not (ql in ten.casefold() or qf in bd or (len(tu) > 1 and all(t in bd for t in tu))):
                    continue
                if len(muc) >= TIM_TOIDA:
                    con = True
                    break
                ds, _bo = bonao_tep.liet_ke(goc, d / ten, bonao_tep.QUET_TOIDA)
                muc.append({"duong": _rel(rel), "ten": ten, "khop": kieu, "dong": 0, "trich": "", "thumuc": True,
                            "so_tep": sum(1 for x in ds if x[0] == "tep")})
            if con:
                break
        for ten in sorted(ds_tep):
            p = d / ten
            if ten.startswith((".", "_")) or p.is_symlink() or (gan and bonao_tep.tep_doc_duoc(goc, _rel(tuple(p.relative_to(goc).parts))) is None):
                continue
            so_tep += 1
            if so_tep > TIM_SO_TEP or so_byte > TIM_BYTE or time.monotonic() > het_luc:
                con = True
                break
            dong, trich = 0, ""
            if kieu == "ten":
                bd = bo_dau(ten)
                if not (ql in ten.casefold() or qf in bd or (len(tu) > 1 and all(t in bd for t in tu))):
                    continue
            else:
                if p.suffix.lower() not in TIM_DUOI:
                    continue
                try:
                    if p.stat().st_size > TIM_TEP_TOIDA:
                        continue
                    tho = p.read_bytes()
                except OSError:
                    continue
                so_byte += len(tho)   # byte thật trên đĩa (QA, CDA 6.37.38: len(chu) là số ký tự)
                chu = tho.decode("utf-8", errors="ignore").replace("\r\n", "\n").replace("\r", "\n")   # như read_text
                if d == goc and ten in _TEP_SO:   # CDO S6: tệp sổ – chỉ tìm trong chữ của mục, không lộ ^tt-…, dotin…, @…, #…
                    dong, trich = _khop_so(chu, ql)
                    if not dong:
                        continue
                else:
                    i = chu.casefold().find(ql)
                    if i < 0:
                        continue
                    dong, trich = chu.count("\n", 0, i) + 1, _cat_trich(chu, i)
            if len(muc) >= TIM_TOIDA:
                con = True
                break
            muc.append({"duong": _rel(tuple(p.relative_to(goc).parts)), "ten": ten, "khop": kieu, "dong": dong, "trich": trich})
        if con:
            break
    return {"muc": muc, "con": con}


# ---- ghi (01 commit / thao tác, giữ KHOA_GIT)

def tao(ma: str, duong_cha: str, ten, loai: str, nguoi: str | None = None, thumuc_dl=None) -> dict:
    if loai not in ("tep", "thumuc"):
        raise LoiCay(400, "ten_sai")
    goc = _goc(ma, thumuc_dl)
    cha = _phan(duong_cha)
    ten = _ten_moi(ten, loai)
    phan = cha + (ten,)
    if chi_doc(phan):
        raise LoiCay(403, "vung_cam")
    with bonao.KHOA_GIT:
        d = _duong(goc, cha)
        if not d.is_dir():
            raise LoiCay(404, "khong_co")
        p = _duong(goc, phan)
        if p.exists():
            raise LoiCay(409, "da_co")
        if loai == "thumuc":
            p.mkdir(mode=0o700)
            ma_commit = None
        else:
            try:
                kq = bonao.ghi_va_commit(ma, phan, "", f"{TIEN_TO} tạo {_rel(phan)}", thumuc_dl=thumuc_dl)
            except (bonao.LoiDuong, ValueError):
                raise LoiCay(400, "ten_sai") from None
            except (bonao.LoiGhi, OSError):
                raise LoiCay(500, "loi_ghi") from None
            ma_commit = kq["commit"]
            if ma_commit is None:   # tệp rỗng: git chưa có gì để commit → thêm rồi commit riêng
                _git(goc, "add", "--", _rel(phan))
                ma_commit = _commit(goc, f"{TIEN_TO} tạo {_rel(phan)}", [_rel(phan)])
    _f04("tao", f"tạo {'thư mục' if loai == 'thumuc' else 'tệp'} (commit {ma_commit or 'không có'})", nguoi, thumuc_dl)
    return {"duong": _rel(phan), "commit": ma_commit}


def ghi(ma: str, duong: str, chu, nguoi: str | None = None, thumuc_dl=None) -> dict:
    if not isinstance(chu, str) or len(chu.encode("utf-8")) > DOC_TOIDA:
        raise LoiCay(413 if isinstance(chu, str) else 400, "qua_lon" if isinstance(chu, str) else "ten_sai")
    goc = _goc(ma, thumuc_dl)
    phan = _phan(duong)
    if not phan:
        raise LoiCay(400, "ten_sai")
    if chi_doc(phan):
        raise LoiCay(403, "vung_cam")
    p = _duong(goc, phan)
    if not p.is_file():
        raise LoiCay(404, "khong_co")
    if p.suffix.lower() not in DUOI_TAO:
        raise LoiCay(409, "khong_phai_tep")
    try:
        kq = bonao.ghi_va_commit(ma, phan, chu, f"{TIEN_TO} sửa {_rel(phan)}", thumuc_dl=thumuc_dl)
    except (bonao.LoiDuong, ValueError):
        raise LoiCay(400, "ten_sai") from None
    except (bonao.LoiGhi, OSError):
        raise LoiCay(500, "loi_ghi") from None
    _f04("ghi", f"sửa tệp (commit {kq['commit'] or 'không đổi'})", nguoi, thumuc_dl)
    return {"duong": _rel(phan), "commit": kq["commit"]}


def doi_ten(ma: str, duong: str, ten, nguoi: str | None = None, thumuc_dl=None) -> dict:
    goc = _goc(ma, thumuc_dl)
    phan = _phan(duong)
    if not phan:
        raise LoiCay(403, "vung_cam")
    if chi_doc(phan):
        raise LoiCay(403, "vung_cam")
    with bonao.KHOA_GIT:
        cu = _duong(goc, phan)
        if not cu.exists():
            raise LoiCay(404, "khong_co")
        ten = _ten_moi(ten, "thumuc" if cu.is_dir() else "tep")
        moi_phan = phan[:-1] + (ten,)
        if chi_doc(moi_phan):
            raise LoiCay(403, "vung_cam")
        moi = _duong(goc, moi_phan)
        if moi.exists():
            raise LoiCay(409, "da_co")
        _kiem_ten_ben_trong(goc, cu)
        rc, rm = _rel(phan), _rel(moi_phan)
        # tệp / thư mục chưa vào git (anh chép thẳng vào thư mục): lưu ở tên cũ bằng 01 commit `tep: lưu …` như xoa() –
        # để commit đổi tên là đổi tên thật và hoàn tác trả về tên cũ đủ nội dung (QA KD-0124, CDA phiếu 24 mục 6.37.42)
        try:
            if _git(goc, "add", "-A", "--", rc).returncode != 0:
                raise LoiCay(500, "loi_ghi")
            _commit(goc, f"{TIEN_TO} lưu {rc} trước khi đổi tên", [rc])
        except LoiCay:
            _git(goc, "reset", "-q", "--", rc)   # commit lưu hỏng: gỡ khỏi chỉ mục, không để dấu "A" (QA KD-0124; CPO 12/12, QĐ834)
            raise
        os.rename(cu, moi)
        try:
            if _git(goc, "add", "-A", "--", rc, rm).returncode != 0:
                raise LoiCay(500, "loi_ghi")
            ma_commit = _commit(goc, f"{TIEN_TO} đổi tên {rc} → {rm}", [rc, rm])
        except LoiCay:
            _git(goc, "reset", "-q", "--", rc, rm)
            os.rename(moi, cu)
            raise
        _theo(goc, rc, rm)
    _f04("doiten", f"đổi tên (commit {ma_commit or 'không có'})", nguoi, thumuc_dl)
    return {"duong": rm, "commit": ma_commit}


def _kiem_ten_ben_trong(goc: Path, p: Path) -> None:
    """Mọi tệp bên trong phải đúng luật tên (để `hoan_tac_commit` lấy lại được) và không là liên kết tượng trưng."""
    cac = [p] if p.is_file() else [x for x in p.rglob("*")]
    for x in cac:
        if x.is_symlink():
            raise LoiCay(400, "ten_sai")
        for ten in x.relative_to(goc).parts:
            if not bonao._PHAN_TEN.fullmatch(ten):     # gồm tên ẩn: `hoan_tac_commit` không lấy lại được
                raise LoiCay(400, "ten_sai")


def xoa(ma: str, duong: str, nguoi: str | None = None, thumuc_dl=None) -> dict:
    """01 commit `tep: xóa …` gỡ mọi tệp bên trong; tệp chưa vào git được lưu trước bằng 01 commit `tep: lưu …` để hoàn tác
    lấy lại đủ. Phần còn lại trên đĩa (thư mục rỗng) xóa sau commit."""
    goc = _goc(ma, thumuc_dl)
    phan = _phan(duong)
    if not phan or chi_doc(phan):
        raise LoiCay(403, "vung_cam")
    with bonao.KHOA_GIT:
        p = _duong(goc, phan)
        if not p.exists():
            raise LoiCay(404, "khong_co")
        _kiem_ten_ben_trong(goc, p)
        rel = _rel(phan)
        if _git(goc, "add", "-A", "--", rel).returncode != 0:
            raise LoiCay(500, "loi_ghi")
        _commit(goc, f"{TIEN_TO} lưu {rel} trước khi xóa", [rel])
        co_git = bool((_git(goc, "ls-files", "--", rel).stdout or "").strip())
        ma_commit = None
        if co_git:
            if _git(goc, "rm", "-r", "-q", "--", rel).returncode != 0:
                _git(goc, "reset", "-q", "--", rel)
                _git(goc, "checkout", "-q", "--", rel)
                raise LoiCay(500, "loi_ghi")
            try:
                ma_commit = _commit(goc, f"{TIEN_TO} xóa {rel}", [rel])
            except LoiCay:
                _git(goc, "reset", "-q", "--", rel)
                _git(goc, "checkout", "-q", "--", rel)
                raise
        if p.is_dir():
            shutil.rmtree(p, ignore_errors=True)
        elif p.exists():
            p.unlink()
        _theo(goc, rel, None)
    _f04("xoa", f"xóa (commit {ma_commit or 'không có'})", nguoi, thumuc_dl)
    return {"duong": rel, "commit": ma_commit}


def _ve_ten_cu(goc: Path, moi: str, cu: str) -> None:
    """Gọi trong KHOA_GIT sau khi hoàn tác 01 commit đổi tên: git trả tệp về tên cũ; còn lại thư mục con rỗng (git không giữ) ở
    tên mới thì dựng lại ở tên cũ rồi bỏ tên mới – chỉ khi tên mới không còn tệp nào; ghim / mở sẵn đổi về tên cũ."""
    try:
        pm, pc = _duong(goc, _phan(moi)), _duong(goc, _phan(cu))
    except LoiCay:
        return
    if pm.is_dir() and not pm.is_symlink():
        con = []
        for g, thumucs, teps in os.walk(pm, followlinks=False):
            if teps:
                con = None
                break
            con += [Path(g, x).relative_to(pm) for x in thumucs]
        if con is not None:
            for c in con:
                (pc / c).mkdir(parents=True, exist_ok=True)
            shutil.rmtree(pm, ignore_errors=True)
    _theo(goc, moi, cu)


def hoan_tac(ma: str, commit, nguoi: str | None = None, thumuc_dl=None) -> dict:
    """Đảo 01 commit `tep:` (tạo, sửa, đổi tên, xóa) bằng 01 commit `tep: hoàn tác …`; commit khác → 409."""
    goc = _goc(ma, thumuc_dl)
    if not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{4,40}", commit):
        raise LoiCay(400, "ten_sai")
    r = _git(goc, "log", "-1", "--format=%s", commit, "--")
    if r.returncode != 0:
        raise LoiCay(404, "khong_co")
    tieude = (r.stdout or "").strip()
    if not tieude.startswith(TIEN_TO):
        raise LoiCay(409, "khong_phai_tep")
    doi = re.fullmatch(re.escape(TIEN_TO) + r" đổi tên (.+) → (.+)", tieude)
    with bonao.KHOA_GIT:
        try:
            kq = bonao.hoan_tac_commit(ma, commit, f"{TIEN_TO} hoàn tác {commit}", thumuc_dl=thumuc_dl)
        except (bonao.LoiDuong, ValueError):
            raise LoiCay(400, "ten_sai") from None
        except bonao.LoiGhi:
            raise LoiCay(500, "loi_ghi") from None
        if doi:   # hoàn tác đổi tên trả đủ trạng thái (CPO 12/12, QĐ834): ghim / mở sẵn và thư mục con rỗng về tên cũ
            _ve_ten_cu(goc, doi.group(2), doi.group(1))
    _f04("hoantac", f"hoàn tác {commit} (commit {kq['commit']})", nguoi, thumuc_dl)
    return {"commit": kq["commit"]}


# ---- tải nén (bỏ tên bắt đầu ".", không theo liên kết tượng trưng)

class _QuaLon(Exception):
    pass


def _duyet(src: Path, zf=None, goc_nen: Path | None = None, bo: Path | None = None) -> tuple:
    tep, tong = 0, 0
    for g, thumucs, teps in os.walk(src, followlinks=False):
        thumucs[:] = sorted(x for x in thumucs if not x.startswith(".") and not (Path(g) / x).is_symlink())
        for ten in sorted(teps):
            p = Path(g) / ten
            if ten.startswith(".") or p.is_symlink() or p == bo:
                continue
            try:
                co = p.stat().st_size
            except OSError:
                continue
            tep, tong = tep + 1, tong + co
            if tep > NEN_TOIDA_TEP or tong > NEN_TOIDA_BYTE:
                raise _QuaLon()
            if zf is not None:
                zf.write(p, p.relative_to(goc_nen).as_posix())
    return tep, tong


def nen(ma: str, duong: str, do: bool = False, thumuc_dl=None) -> dict:
    """do=True: {so_tep, co, ten}. Không: {tep (đường tệp nén tạm – người gọi xóa sau khi gửi), ten}."""
    goc = _goc(ma, thumuc_dl)
    phan = _phan(duong)
    d = _duong(goc, phan)
    if not d.is_dir():
        raise LoiCay(404, "khong_co")
    ten = (phan[-1] if phan else ma) + ".zip"
    if do:
        try:
            so, co = _duyet(d, bo=goc / TEP_CAYTEP)
        except _QuaLon:
            raise LoiCay(413, "qua_lon") from None
        return {"so_tep": so, "co": co, "ten": ten}
    tam = (thumuc_dl or ketnoi.thumuc_dulieu()) / THUMUC_TAM
    tam.mkdir(mode=0o700, exist_ok=True)
    fd, duong_nen = tempfile.mkstemp(prefix="nen-", suffix=".zip", dir=tam)
    os.close(fd)
    try:
        with zipfile.ZipFile(duong_nen, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            _duyet(d, zf, d, bo=goc / TEP_CAYTEP)
    except _QuaLon:
        Path(duong_nen).unlink(missing_ok=True)
        raise LoiCay(413, "qua_lon") from None
    except BaseException:
        Path(duong_nen).unlink(missing_ok=True)
        raise
    return {"tep": duong_nen, "ten": ten}


# ---- ghim / mở sẵn (P12): `_caytep.json` ở gốc bộ não, ngoài git

def _sach(raw) -> list:
    """Danh sách đường thư mục khác nhau, đúng luật `_phan`, ≤ GHIM_TOIDA."""
    kq = []
    for x in raw if isinstance(raw, (list, tuple)) else ():
        try:
            phan = _phan(x)
        except LoiCay:
            continue
        d = _rel(phan)
        if d and d not in kq:
            kq.append(d)
        if len(kq) >= GHIM_TOIDA:
            break
    return kq


def _doc_tep_cay(goc: Path) -> dict:
    p = goc / TEP_CAYTEP
    try:
        raw = json.loads(p.read_text(encoding="utf-8")) if p.is_file() and not p.is_symlink() else {}
    except (OSError, ValueError):
        raw = {}
    raw = raw if isinstance(raw, dict) else {}
    return {t: _sach(raw.get(t)) for t in TRUONG_CAY}


def _ghi_tep_cay(goc: Path, gt: dict) -> None:
    bonao._ghi_nguyen_tu(goc / TEP_CAYTEP, json.dumps(gt, ensure_ascii=False))
    _loai_git(goc)


def _loai_git(goc: Path) -> None:
    """Ghi `/_caytep.json` vào `.git/info/exclude` của bộ não (cục bộ, 0 commit – CDA ghi chú 11/12) để `git status` không hiện
    tệp; đã có thì thôi. Lỗi bỏ qua: tệp vẫn không vào commit vì mọi commit chỉ thêm đúng tệp được sửa."""
    dong = "/" + TEP_CAYTEP
    try:
        tep = goc / ".git" / "info" / "exclude"
        if not (goc / ".git").is_dir() or (goc / ".git").is_symlink() or tep.is_symlink():
            return
        cu = tep.read_text(encoding="utf-8") if tep.is_file() else ""
        if dong in cu.split():
            return
        tep.parent.mkdir(exist_ok=True)
        with open(tep, "a", encoding="utf-8", newline="\n") as f:
            f.write(("" if not cu or cu.endswith("\n") else "\n") + dong + "\n")
    except (OSError, UnicodeError):
        log.warning("không ghi được tệp loại trừ git của bộ não", exc_info=True)


def _con(goc: Path, d: str) -> bool:
    try:
        return _duong(goc, _phan(d)).is_dir()
    except LoiCay:
        return False


def doc_ghim(ma: str, thumuc_dl=None) -> dict:
    """{ghim, mo} – bỏ thư mục không còn (vẫn giữ trong tệp tới lần lưu sau)."""
    goc = _goc(ma, thumuc_dl)
    gt = _doc_tep_cay(goc)
    return {t: [d for d in gt[t] if _con(goc, d)] for t in TRUONG_CAY}


def luu_ghim(ma: str, raw, thumuc_dl=None) -> dict:
    """Lưu đè cả 02 danh sách (giao diện gửi đúng cái đang hiện); trả bản đã lọc."""
    goc = _goc(ma, thumuc_dl)
    raw = raw if isinstance(raw, dict) else {}
    gt = {t: _sach(raw.get(t)) for t in TRUONG_CAY}
    with bonao.KHOA_GIT:
        try:
            _ghi_tep_cay(goc, gt)
        except OSError:
            raise LoiCay(500, "loi_ghi") from None
    return gt


def _theo(goc: Path, cu: str, moi: str | None) -> None:
    """Gọi trong KHOA_GIT sau đổi tên / xóa: mục `cu` và thư mục con đổi theo `moi`, hoặc bỏ khi `moi` None. Không làm hỏng
    thao tác vừa xong."""
    try:
        if not (goc / TEP_CAYTEP).is_file():
            return
        gt, doi = _doc_tep_cay(goc), False
        for t in TRUONG_CAY:
            ds = []
            for d in gt[t]:
                if d == cu or d.startswith(cu + "/"):
                    doi = True
                    if moi:
                        ds.append(moi + d[len(cu):])
                else:
                    ds.append(d)
            gt[t] = list(dict.fromkeys(ds))
        if doi:
            _ghi_tep_cay(goc, gt)
    except Exception:  # noqa: BLE001
        pass
