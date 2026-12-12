"""Chỉ mục tìm chữ của bộ não (0.12.1a T121a-03; QĐ463, QĐ505, QĐ814; CDA phiếu 16 mục 9.41, phiếu 24 mục 6.7.2, K8, K10).

- Mỗi bộ não 01 tệp `<dữ liệu>/chimuc/<mã bộ não>.sqlite3` (thư mục 700, tệp 600): NGOÀI 07 tệp dữ liệu (không vào
  `SO_BANG`), ngoài `bonao/` (không vào kho git, không vào bản nén sao lưu – dựng lại được từ thư mục bộ não).
- Nguồn 0.12.1a: tệp `bonao/<mã>/sources/<mã H15>/<mã H16>.md` có dòng H16 `loai='kho'`, `boc_trangthai` `xong` / `cat` (T121a-06: bóc đến mức tối đa), chưa gỡ.
  Tệp không có dòng H16 `xong` (mồ côi, vd. sau Quay về) → không đưa vào chỉ mục, không tự xóa, F04 ghi danh sách (K8).
- Dựng lại theo dấu vân tay (đường + cỡ + giờ sửa), chỉ đọc lại tệp đổi; có dấu `.bonao_chimuc_cu` (khôi phục bản nén,
  `saoluu.py` 546–547) hoặc đổi `PHIENBAN_CHIMUC` → dựng lại hết rồi xóa dấu (K10).
- Mã H15 là cột của đoạn để lọc ngay trong câu SQL (K10); hàm tìm `tim` ở cuối tệp (0.12.1b T121b-01).
- 0.12.3 T123-02 (QĐ507, QĐ601; CDA phiếu 24 mục 6.30.1, 6.12 P4): thêm bản ghi tri thức (`chimuc_trithuc` + FTS5
  `chimuc_tt_tim`) và bảng nguồn mã dòng × H16 (`chimuc_nguon`), dựng lại từ 04 tệp sổ tri thức của bộ não (dấu vân tay
  riêng `dauvantay_tt`); bảng tri thức tách hẳn bảng đoạn tài liệu – `tim` (kho) không đọc, kết quả kho như 0.12.2.
  `PHIENBAN_CHIMUC` "2" → khởi động dựng lại hết. Trạng thái theo nguồn (gỡ / bị thay) đọc H16 lúc dùng (`nguon_dong`).
  Phần lấy từ mã nguồn bên thứ ba (commit 91b5c0aa server/memory_index.py: bảng nguồn + dấu băm 188–200, đọc hiệu lực /
  độ tin 341–344, dựng lại khi tệp đổi 397–438; MIT – tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md). Viết lại: 01 dòng
  / mục đọc từ khuôn QĐ601 (`trithuc.doc_chu`), bảng nguồn mã dòng × H16 dựng từ phần nguồn trong dòng, dựng lại cả bảng.
- Chuẩn hóa chữ: `timchu.chuanhoa` (đ → d) + FTS5 `unicode61 remove_diacritics 2`, cùng 01 hàm ở 02 phía (AGENTS dulieu).

Phần lấy từ mã nguồn bên thứ ba (commit 91b5c0aa server/memory_index.py: lược đồ `index_meta` / `memory_sources` /
`memory_records` / FTS5 171–227, `_chunks` 254–349 (đoạn ≤ 1.400 ký tự, giữ số dòng thật), `rebuild` 368–475 (dấu vân tay,
chỉ thay đoạn của tệp đổi, FTS cùng rowid với đoạn), `_delete_records` 477–486, `integrity_check` 698–706; MIT –
tailieu/Giayphep_Benthuba.md, tailieu/Songuongoc.md). Viết lại: tên bảng / cột tiếng Việt, 01 tệp / bộ não (mã gốc 01 tệp
nhiều phạm vi), nguồn lọc theo H16 `xong`, bỏ chủ đề / thực thể / liên kết đồ thị (0.15.0), bỏ khối đầu tệp.
"""
import hashlib
import json
import logging
import os
import re
import sqlite3
import threading
import time
import unicodedata
from pathlib import Path

from maychu.dulieu import bonao, ketnoi, timchu

THUMUC = "chimuc"
PHIENBAN_CHIMUC = "2"   # 0.12.3 T123-02: thêm bảng tri thức + bảng nguồn
TOI_DA_DOAN = 1400
log = logging.getLogger(__name__)
_KHOA = threading.RLock()
# CDA SOAT-0121a N4: 01 hằng chung cho "đã vào kho" – chỉ mục, khử trùng S1 (kho.py) cùng dùng
DA_VAO_KHO = ("xong", "cat")
SQL_DA_VAO_KHO = "('" + "', '".join(DA_VAO_KHO) + "')"

LUOCDO = """
CREATE TABLE IF NOT EXISTS chimuc_meta (khoa TEXT PRIMARY KEY NOT NULL, giatri TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS chimuc_tep (
  duong TEXT PRIMARY KEY NOT NULL, loai TEXT NOT NULL, nhom_id TEXT, tailieu_id TEXT, mabam TEXT NOT NULL,
  dau TEXT NOT NULL, so_doan INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS chimuc_doan (
  id INTEGER PRIMARY KEY, duong TEXT NOT NULL, nhom_id TEXT, tieude TEXT NOT NULL, dong_dau INTEGER NOT NULL,
  dong_cuoi INTEGER NOT NULL, noidung TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS chimuc_doan_duong ON chimuc_doan (duong);
CREATE INDEX IF NOT EXISTS chimuc_doan_nhom ON chimuc_doan (nhom_id);
CREATE VIRTUAL TABLE IF NOT EXISTS chimuc_tim USING fts5 (tieude, noidung, tokenize='unicode61 remove_diacritics 2');
CREATE TABLE IF NOT EXISTS chimuc_trithuc (
  id INTEGER PRIMARY KEY, ma TEXT NOT NULL UNIQUE, tep TEXT NOT NULL, loai TEXT NOT NULL, noidung TEXT NOT NULL,
  nhan TEXT NOT NULL, mang TEXT, ruiro_cohoi TEXT, dotin INTEGER NOT NULL, hieuluc_tu TEXT NOT NULL, hieuluc_den TEXT,
  luon_nap INTEGER NOT NULL, khoa INTEGER NOT NULL, trangthai TEXT NOT NULL, coich INTEGER NOT NULL, cohai INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS chimuc_nguon (
  ma_dong TEXT NOT NULL, tailieu_id TEXT NOT NULL, nhom_id TEXT NOT NULL, PRIMARY KEY (ma_dong, tailieu_id)
);
CREATE INDEX IF NOT EXISTS chimuc_nguon_tailieu ON chimuc_nguon (tailieu_id);
CREATE VIRTUAL TABLE IF NOT EXISTS chimuc_tt_tim USING fts5 (noidung, nhan, tokenize='unicode61 remove_diacritics 2');
"""
# QĐ507 / 02-3: nguồn tài liệu trong dòng tri thức – đúng dạng `[[sources/<H15>/<H16>.md]]`, 02 mã ULID 26 ký tự (không
# thoát thư mục); sai dạng → bỏ cặp, dòng vẫn vào chỉ mục.
_NGUON_TL = re.compile(r"\[\[sources/([0-9A-HJKMNP-TV-Z]{26})/([0-9A-HJKMNP-TV-Z]{26})\.md\]\]")


def thumuc_chimuc(thumuc: Path | None = None) -> Path:
    return (thumuc or ketnoi.thumuc_dulieu()) / THUMUC


def duong(ma: str, thumuc: Path | None = None) -> Path:
    if not bonao.ma_hop_le(ma):
        raise ValueError("mã bộ não không hợp lệ")
    return thumuc_chimuc(thumuc) / f"{ma}.sqlite3"


def mo(ma: str, thumuc: Path | None = None) -> sqlite3.Connection:
    p = duong(ma, thumuc)
    p.parent.mkdir(parents=True, exist_ok=True)
    os.chmod(p.parent, 0o700)
    if not p.exists():
        os.close(os.open(p, os.O_WRONLY | os.O_CREAT, 0o600))
    cn = sqlite3.connect(p, isolation_level=None, timeout=10)
    try:
        cn.execute("PRAGMA journal_mode=WAL")
        cn.executescript(LUOCDO)
    except BaseException:   # tệp hỏng: đóng ngay để `_sua_hong` xóa được tệp (Windows khóa tệp đang mở)
        cn.close()
        raise
    for x in (p, p.with_name(p.name + "-wal"), p.with_name(p.name + "-shm")):
        if x.exists():
            os.chmod(x, 0o600)
    return cn


def chia_doan(chu: str) -> list[tuple[str, int, int, str]]:
    """Đoạn ≤ TOI_DA_DOAN ký tự theo đoạn văn (dòng trống ngăn), giữ số dòng thật; `## …` đặt tiêu đề cho các đoạn sau
    (tiêu đề `## trang N`, `## trang tính …` do máy chủ đặt lúc bóc – T121a-06). Trả [(tiêu đề, dòng đầu, dòng cuối, chữ)]."""
    kq: list[tuple[str, int, int, str]] = []
    tieude = ""
    doan: list[tuple[int, str]] = []

    def day(ds):
        khoi: list[tuple[int, str]] = []
        co = 0
        for so, d in ds:
            if khoi and co + len(d) + 1 > TOI_DA_DOAN:
                kq.append((tieude, khoi[0][0], khoi[-1][0], "\n".join(x[1] for x in khoi).strip()))
                khoi, co = [], 0
            if len(d) > TOI_DA_DOAN:   # 01 dòng quá dài: cắt theo ký tự, giữ số dòng
                for i in range(0, len(d), TOI_DA_DOAN):
                    mau = d[i:i + TOI_DA_DOAN].strip()
                    if mau:
                        kq.append((tieude, so, so, mau))
                continue
            khoi.append((so, d))
            co += len(d) + 1
        chu_khoi = "\n".join(x[1] for x in khoi).strip()
        if chu_khoi:
            kq.append((tieude, khoi[0][0], khoi[-1][0], chu_khoi))

    for so, d in enumerate(chu.splitlines(), 1):
        if d.startswith("## "):
            day(doan)
            doan = []
            tieude = d[3:].strip()
            continue
        if d.strip():
            doan.append((so, d))
        else:
            day(doan)
            doan = []
    day(doan)
    return kq


def _sha(chu: str) -> str:
    return hashlib.sha256(chu.encode("utf-8")).hexdigest()


def _h16_xong(thumuc: Path | None) -> dict[str, str]:
    """{mã H16: mã H15} các tài liệu kho đã bóc xong, chưa gỡ."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        return {r[0]: r[1] for r in cn.execute(
            "SELECT id, nhom_id FROM tailieu_gan WHERE loai = 'kho' AND boc_trangthai IN " + SQL_DA_VAO_KHO + " AND go_luc IS NULL")}
    finally:
        cn.close()


def _nguon(ma: str, thumuc: Path | None, xong: dict[str, str]) -> tuple[dict, list[str]]:
    """({đường tương đối: (Path, mã H15, mã H16, dấu)}, [đường mồ côi]). Bỏ qua liên kết tượng trưng, tên sai luật."""
    goc = bonao.thumuc(ma, thumuc)
    nguon = goc / bonao.THUMUC_NGUON
    co, mo_coi = {}, []
    if not nguon.is_dir() or nguon.is_symlink():
        return co, mo_coi
    for thu in sorted(nguon.iterdir()):
        if thu.is_symlink() or not thu.is_dir():
            continue
        for tep in sorted(thu.iterdir()):
            if tep.is_symlink() or not tep.is_file() or tep.suffix != ".md" or tep.name.startswith("."):
                continue
            rel = tep.relative_to(goc).as_posix()
            h16 = tep.stem
            if xong.get(h16) != thu.name:
                mo_coi.append(rel)
                continue
            st = tep.stat()
            co[rel] = (tep, thu.name, h16, f"{st.st_mtime_ns}:{st.st_size}")
    return co, mo_coi


def _meta(cn, khoa, macdinh=None):
    r = cn.execute("SELECT giatri FROM chimuc_meta WHERE khoa = ?", (khoa,)).fetchone()
    return r[0] if r else macdinh


def dung_lai(ma: str = bonao.CHUNG, thumuc: Path | None = None, ep: bool = False) -> dict:
    """Đưa chỉ mục về khớp thư mục `sources/` của bộ não. Trả {dung, het, so_tep, so_doan, doi, bo, mo_coi}."""
    with _KHOA:
        xong = _h16_xong(thumuc)
        co, mo_coi = _nguon(ma, thumuc, xong)
        dauvt = _sha(json.dumps(sorted((r, v[1], v[3]) for r, v in co.items()), ensure_ascii=False))
        cn = mo(ma, thumuc)
        try:
            het = bool(ep or _meta(cn, "phienban") != PHIENBAN_CHIMUC)
            _dung_trithuc(cn, ma, thumuc, het)
            if not het and _meta(cn, "dauvantay") == dauvt:
                return {"dung": False, "het": False, "so_tep": int(_meta(cn, "so_tep", "0")),
                        "so_doan": int(_meta(cn, "so_doan", "0")), "doi": 0, "bo": 0, "mo_coi": mo_coi}
            cu = {} if het else {r[0]: (r[1], r[2]) for r in cn.execute("SELECT duong, mabam, dau FROM chimuc_tep")}
            bo = [r for r in cu if r not in co]
            doi = []
            for rel, (tep, h15, h16, dau) in co.items():
                if rel in cu and cu[rel][1] == dau:
                    continue
                try:
                    chu = tep.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    if rel in cu:
                        bo.append(rel)
                    continue
                if rel in cu and cu[rel][0] == _sha(chu):
                    cn.execute("UPDATE chimuc_tep SET dau = ? WHERE duong = ?", (dau, rel))
                    continue
                doi.append((rel, h15, h16, chu, dau))
            cn.execute("BEGIN IMMEDIATE")
            try:
                if het:
                    for bang in ("chimuc_tim", "chimuc_doan", "chimuc_tep"):   # bảng tri thức: `_dung_trithuc`
                        cn.execute(f"DELETE FROM {bang}")
                for rel in bo + [x[0] for x in doi]:
                    cn.execute("DELETE FROM chimuc_tim WHERE rowid IN (SELECT id FROM chimuc_doan WHERE duong = ?)", (rel,))
                    cn.execute("DELETE FROM chimuc_doan WHERE duong = ?", (rel,))
                    cn.execute("DELETE FROM chimuc_tep WHERE duong = ?", (rel,))
                for rel, h15, h16, chu, dau in doi:
                    ds = chia_doan(chu)
                    for tieude, d1, d2, nd in ds:
                        so = cn.execute("INSERT INTO chimuc_doan (duong, nhom_id, tieude, dong_dau, dong_cuoi, noidung)"
                                        " VALUES (?, ?, ?, ?, ?, ?)", (rel, h15, tieude, d1, d2, nd)).lastrowid
                        cn.execute("INSERT INTO chimuc_tim (rowid, tieude, noidung) VALUES (?, ?, ?)",
                                   (so, timchu.chuanhoa(tieude), timchu.chuanhoa(nd)))
                    cn.execute("INSERT INTO chimuc_tep (duong, loai, nhom_id, tailieu_id, mabam, dau, so_doan)"
                               " VALUES (?, 'tailieu', ?, ?, ?, ?, ?)", (rel, h15, h16, _sha(chu), dau, len(ds)))
                so_tep = cn.execute("SELECT COUNT(*) FROM chimuc_tep").fetchone()[0]
                so_doan = cn.execute("SELECT COUNT(*) FROM chimuc_doan").fetchone()[0]
                for k, v in (("phienban", PHIENBAN_CHIMUC), ("dauvantay", dauvt), ("so_tep", str(so_tep)),
                             ("so_doan", str(so_doan)), ("dung_luc", str(int(time.time())))):
                    cn.execute("INSERT INTO chimuc_meta (khoa, giatri) VALUES (?, ?) ON CONFLICT(khoa) DO UPDATE SET "
                               "giatri = excluded.giatri", (k, v))
                cn.execute("COMMIT")
            except BaseException:
                cn.execute("ROLLBACK")
                raise
        finally:
            cn.close()
    if mo_coi:
        _ghi_mo_coi(ma, mo_coi)
    return {"dung": True, "het": het, "so_tep": so_tep, "so_doan": so_doan, "doi": len(doi), "bo": len(bo),
            "mo_coi": mo_coi}


def _dau_trithuc(ma: str, thumuc: Path | None) -> tuple[str, dict]:
    """Dấu vân tay 04 tệp sổ tri thức (cỡ + giờ sửa) và chữ từng tệp; tệp không có / liên kết tượng trưng → rỗng."""
    from maychu.dulieu import trithuc
    goc = bonao.thumuc(ma, thumuc)
    dau, chu = [], {}
    for loai in trithuc.LOAI:
        p = goc / trithuc.TEP[loai]
        if p.is_symlink() or not p.is_file():
            dau.append((loai, ""))
            continue
        st = p.stat()
        dau.append((loai, f"{st.st_mtime_ns}:{st.st_size}"))
        try:
            chu[loai] = p.read_text(encoding="utf-8", errors="replace")
        except OSError:
            chu[loai] = ""
    return _sha(json.dumps(dau)), chu


def _dung_trithuc(cn: sqlite3.Connection, ma: str, thumuc: Path | None, het: bool) -> None:
    """Dựng lại hết bảng tri thức + bảng nguồn khi 04 tệp đổi (hoặc dựng hết). Sổ tri thức nhỏ (≤ vài nghìn dòng) nên dựng
    lại cả bảng, 01 giao dịch. Dòng hết hiệu lực vẫn vào chỉ mục (`trangthai` `dong`), bộ chèn lọc theo ngày (9.36 L5)."""
    from maychu.dulieu import trithuc
    dau, chu = _dau_trithuc(ma, thumuc)
    if not het and _meta(cn, "dauvantay_tt") == dau:
        return
    cn.execute("BEGIN IMMEDIATE")
    try:
        for bang in ("chimuc_tt_tim", "chimuc_trithuc", "chimuc_nguon"):
            cn.execute(f"DELETE FROM {bang}")
        so = 0
        for loai, c in chu.items():
            for m in trithuc.doc_chu(c)[1]:
                mang = next((x.split("/", 1)[1] for x in m.nhan if x.startswith("mang/")), None)
                rc = "ruiro" if "loai/ruiro" in m.nhan else "cohoi" if "loai/cohoi" in m.nhan else None
                r = cn.execute(
                    "INSERT INTO chimuc_trithuc (ma, tep, loai, noidung, nhan, mang, ruiro_cohoi, dotin, hieuluc_tu,"
                    " hieuluc_den, luon_nap, khoa, trangthai, coich, cohai) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)"
                    " ON CONFLICT(ma) DO NOTHING",
                    (m.ma, loai, m.loai, m.noidung, " ".join(m.nhan), mang, rc, m.dotin, m.tu, m.den, int(m.luongui),
                     int(m.khoa), "dong" if m.den else "mo", m.coich, m.cohai))
                if not r.rowcount:   # mã trùng giữa 02 tệp (anh sửa tay): giữ dòng đọc trước
                    continue
                cn.execute("INSERT INTO chimuc_tt_tim (rowid, noidung, nhan) VALUES (?, ?, ?)",
                           (r.lastrowid, timchu.chuanhoa(m.noidung), " ".join(m.nhan).replace("/", " ")))
                for h15, h16 in _NGUON_TL.findall(m.nguon):
                    cn.execute("INSERT INTO chimuc_nguon (ma_dong, tailieu_id, nhom_id) VALUES (?, ?, ?)"
                               " ON CONFLICT DO NOTHING", (m.ma, h16, h15))
                so += 1
        for k, v in (("dauvantay_tt", dau), ("so_trithuc", str(so))):
            cn.execute("INSERT INTO chimuc_meta (khoa, giatri) VALUES (?, ?) ON CONFLICT(khoa) DO UPDATE SET "
                       "giatri = excluded.giatri", (k, v))
        cn.execute("COMMIT")
    except BaseException:
        cn.execute("ROLLBACK")
        raise


def cap_nhat_trithuc(ma: str, thumuc: Path | None = None) -> None:
    """0.12.3 T123-04: đưa bảng tri thức về khớp 04 tệp sổ trước khi chọn mục chèn (sổ ghi qua `trithuc.ap_dung` không gọi
    dựng chỉ mục). Chỉ so dấu vân tay 04 tệp; chỉ mục chưa đúng phiên bản → `dung_lai` cả bộ não."""
    with _KHOA:
        cn = mo(ma, thumuc)
        try:
            if _meta(cn, "phienban") == PHIENBAN_CHIMUC:
                _dung_trithuc(cn, ma, thumuc, False)
                return
        finally:
            cn.close()
        dung_lai(ma, thumuc)


def nguon_dong(ma: str, thumuc: Path | None = None) -> dict[str, str]:
    """QĐ507 (CDA 6.30.2 (4), 6.33; 0.12.4 T124-08 – CDA 6.37.5 L1), đọc H16 lúc dùng: {mã dòng: "go" | "cho_ra"}.
    `cho_ra`: dòng có ÍT NHẤT 01 nguồn là bản đã bị thay (bản mới đã vào kho mang `thay_cho_id` trỏ tới) – kể cả còn nguồn
    khác dùng được (QĐ507 "mục có nguồn là bản cũ chuyển chờ rà"). `go`: không có nguồn bị thay và không còn nguồn nào
    DÙNG ĐƯỢC. Nguồn dùng được: H16 có trong Bot, loại `kho`, đã vào kho, chưa gỡ, chưa bị thay, đúng project ghi trong
    dòng, project chưa xóa và thuộc bộ não `ma` (QĐ584). Dòng không có nguồn tài liệu, hoặc còn nguồn dùng được và không có
    nguồn bị thay → không có trong kết quả."""
    cn = mo(ma, thumuc)
    try:
        cap = cn.execute("SELECT ma_dong, tailieu_id, nhom_id FROM chimuc_nguon").fetchall()
        khoa = {r[0] for r in cn.execute("SELECT ma FROM chimuc_trithuc WHERE khoa = 1")}
    finally:
        cn.close()
    if not cap:
        return {}
    ds = sorted({x[1] for x in cap})
    dau = ",".join("?" for _ in ds)
    cb = ketnoi.mo("Bot", thumuc)
    try:
        tl = {r[0]: r[1:] for r in cb.execute(
            f"SELECT t.id, t.nhom_id, n.bonao FROM tailieu_gan t JOIN nhom_trochuyen n ON n.id = t.nhom_id"
            f" WHERE t.id IN ({dau}) AND t.loai = 'kho' AND t.go_luc IS NULL AND t.boc_trangthai IN {SQL_DA_VAO_KHO}"
            f" AND (n.trangthai IS NULL OR n.trangthai != 'daxoa')", ds)}
        thay = {r[0] for r in cb.execute(f"SELECT thay_cho_id FROM tailieu_gan WHERE thay_cho_id IN ({dau})"
                                          f" AND boc_trangthai IN {SQL_DA_VAO_KHO}", ds)}
    finally:
        cb.close()

    def dung_duoc(h16: str, h15: str) -> bool:
        r = tl.get(h16)
        if r is None or r[0] != h15 or h16 in thay:
            return False
        try:
            return bonao.ma_cua_project(r[1]) == ma
        except ValueError:
            return False
    theo: dict[str, list[tuple[str, str]]] = {}
    for d, h, n in cap:
        theo.setdefault(d, []).append((h, n))
    kq = {}
    for d, hs in theo.items():
        if any(h in thay for h, _ in hs):
            if d not in khoa:   # QĐ475 ①: dòng khóa cấm đụng – không chờ rà, giữ nguyên, vẫn nạp
                kq[d] = "cho_ra"
        elif not any(dung_duoc(h, n) for h, n in hs):
            kq[d] = "go"
    return kq


def _ghi_mo_coi(ma: str, ds: list[str]) -> None:
    """K8: tệp `sources/` không có dòng H16 `xong` – không xóa, F04 ghi danh sách (đường = mã, không chữ tài liệu)."""
    try:
        from maychu.hethong import nhatky
        nhatky.ghi("bonao", "chimuc_mo_coi", f"{ma}: {len(ds)} tệp chưa đưa vào chỉ mục: " + ", ".join(ds[:20]),
                   ketqua="loi")
    except Exception:  # noqa: BLE001 - ghi nhật ký lỗi không chặn dựng chỉ mục
        log.exception("ghi F04 tệp mồ côi lỗi")


def cac_bonao(thumuc: Path | None = None) -> list[str]:
    goc = bonao.thumuc_bonao(thumuc)
    if not goc.is_dir():
        return []
    return sorted(p.name for p in goc.iterdir() if p.is_dir() and not p.is_symlink() and bonao.ma_hop_le(p.name))


def dung_lai_het(thumuc: Path | None = None) -> dict:
    """Khởi động (sau `tao_het`): dựng mọi bộ não; có dấu chỉ mục cũ → dựng hết rồi xóa dấu (K10)."""
    ep = bonao.chimuc_cu(thumuc)
    kq = {ma: dung_lai(ma, thumuc, ep=ep) for ma in cac_bonao(thumuc)}
    if ep:
        bonao.xoa_dau_chimuc(thumuc)
    return kq


def kiem(ma: str = bonao.CHUNG, thumuc: Path | None = None) -> bool:
    """K9: tệp chỉ mục toàn vẹn (`quick_check` + FTS5 `integrity-check`) và số đoạn khớp số ghi ở `chimuc_meta`."""
    p = duong(ma, thumuc)
    if not p.exists():
        return False
    try:
        cn = mo(ma, thumuc)
        try:
            if cn.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                return False
            cn.execute("INSERT INTO chimuc_tim (chimuc_tim) VALUES ('integrity-check')")
            cn.execute("INSERT INTO chimuc_tt_tim (chimuc_tt_tim) VALUES ('integrity-check')")
            so = cn.execute("SELECT COUNT(*) FROM chimuc_doan").fetchone()[0]
            return so == int(_meta(cn, "so_doan", "-1")) and \
                so == cn.execute("SELECT COUNT(*) FROM chimuc_tim").fetchone()[0]
        finally:
            cn.close()
    except (sqlite3.DatabaseError, OSError, ValueError):
        return False


# ---- 0.12.1b T121b-01: tìm kho (QĐ463, QĐ479 L1 L2, QĐ805; CDA phiếu 24 mục 6.5 A1, 6.12 (2), P7) -----------------------
# Lấy cách chấm của mã nguồn bên thứ ba (commit 91b5c0aa server/memory_index.py `_norm` 51–55, `_terms` 112–115,
# `retrieve` 547–696; MIT): từ hỏi bỏ dấu, bỏ từ đệm, tối đa 16 từ; FTS5 khớp tiền tố từng từ (OR); điểm đoạn
# đoạn khớp tiền tố 01 trong 08 từ đầu: 0,22 + tỉ lệ từ hỏi có trong đoạn × 0,72 (trần 0,98); chỉ khớp từ thứ 09 trở đi:
# 0,20 + tỉ lệ × 0,72 − hạng × 0,01, sàn 0,18 (mã gốc 600, 620); độ tin = điểm đầu × 0,65 + độ phủ × 0,35; dưới 0,38 → 0 đoạn.
# Viết lại: lọc project + danh sách tài liệu hợp lệ ngay trong câu SQL (K10); bỏ mục "luôn gửi", nới theo đồ thị, đọc lại
# tệp nguồn, mâu thuẫn (thuộc mục tri thức – 0.12.2); bỏ đoạn chỉ khớp tiền tố mà không có từ hỏi nào (CTO, QĐ723).
SO_DOAN_CHEN = 6          # QĐ479 L1
NGUONG_TIN = 0.38         # QĐ479 L2
TOI_DA_TU = 16         # mã gốc: 16 từ của câu hỏi (+ trạng thái việc – IGM360 không có)
UNG_VIEN = 20
TU_KHOP_DAU = 8        # mã gốc: bước khớp chính xác xét 08 từ đầu
_TU_RE = re.compile(r"[^\W_]{2,}", re.UNICODE)
# Từ đệm so trên chữ CÒN DẤU (chữ thường, NFC) – so sau khi bỏ dấu thì bỏ nhầm "thẻ", "tối", "nay", "chợ", "lá"…
_TU_DEM = frozenset({"của", "cho", "với", "những", "một", "này", "kia", "thế", "anh", "tôi", "có", "không", "là", "gì",
                     "nhé", "nhỉ", "the", "and", "for", "that", "what", "does"})


def _bo_dau(chu: str) -> list[str]:
    """Các từ (≥ 02 ký tự) đã đổi đ → d, bỏ dấu, chữ thường – cùng cách FTS5 `remove_diacritics 2` tách."""
    tho = unicodedata.normalize("NFKD", timchu.chuanhoa(chu).casefold())
    return _TU_RE.findall("".join(c for c in tho if not unicodedata.combining(c)))


def tu_hoi(chu: str) -> list[str]:
    """Từ hỏi: tách trên chữ còn dấu, bỏ từ đệm (so còn dấu), rồi bỏ dấu từng từ; không trùng, tối đa TOI_DA_TU."""
    kq: list[str] = []
    for t in _TU_RE.findall(unicodedata.normalize("NFC", str(chu or "").casefold())):
        if t not in _TU_DEM:
            kq.extend(_bo_dau(t))
    return list(dict.fromkeys(kq))[:TOI_DA_TU]


def _h16_hop_le(thumuc: Path | None, nhom_ids: list[str]) -> list[str]:
    """CDA 6.12 (2): H16 kho của các project người hỏi, chưa gỡ, đã vào kho – đọc lúc tìm (gỡ / bóc lại sau khi dựng
    chỉ mục cũng bị loại ngay)."""
    cn = ketnoi.mo("Bot", thumuc)
    try:
        dau = ",".join("?" for _ in nhom_ids)
        return [r[0] for r in cn.execute(
            f"SELECT id FROM tailieu_gan WHERE loai = 'kho' AND go_luc IS NULL AND boc_trangthai IN {SQL_DA_VAO_KHO}"
            f" AND nhom_id IN ({dau})", tuple(nhom_ids))]
    finally:
        cn.close()


def _bang_tim_rong(ma: str, thumuc: Path | None) -> bool:
    """Kiểm nhanh (02 câu LIMIT 1): có đoạn mà bảng tìm FTS5 rỗng → chỉ mục hỏng (vd. mất bảng tìm rồi tạo lại rỗng)."""
    cn = mo(ma, thumuc)
    try:
        co_doan = cn.execute("SELECT 1 FROM chimuc_doan LIMIT 1").fetchone() is not None
        return co_doan and cn.execute("SELECT 1 FROM chimuc_tim LIMIT 1").fetchone() is None
    finally:
        cn.close()


def _sua_hong(ma: str, thumuc: Path | None) -> None:
    """Chỉ mục hỏng → xóa tệp, dựng lại từ thư mục bộ não (như `antoan` T121a-04; chỉ mục không sao lưu – K10)."""
    with _KHOA:
        if kiem(ma, thumuc):
            return
        p = duong(ma, thumuc)
        for x in (p, p.with_name(p.name + "-wal"), p.with_name(p.name + "-shm")):
            x.unlink(missing_ok=True)
        dung_lai(ma, thumuc, ep=True)


def _ung_vien(ma: str, thumuc: Path | None, tu: list[str], nhom_ids: list[str], h16: list[str]) -> list[tuple]:
    khop = " OR ".join('"' + t.replace('"', "") + '"*' for t in tu)
    n1, n2 = ",".join("?" for _ in nhom_ids), ",".join("?" for _ in h16)
    cn = mo(ma, thumuc)
    try:
        if _meta(cn, "phienban") is None:
            cn.close()
            dung_lai(ma, thumuc)
            cn = mo(ma, thumuc)
        return cn.execute(
            "SELECT d.id, t.tailieu_id, d.nhom_id, d.tieude, d.dong_dau, d.dong_cuoi, d.noidung, bm25(chimuc_tim) AS hang"
            " FROM chimuc_tim JOIN chimuc_doan d ON d.id = chimuc_tim.rowid JOIN chimuc_tep t ON t.duong = d.duong"
            f" WHERE chimuc_tim MATCH ? AND d.nhom_id IN ({n1}) AND t.tailieu_id IN ({n2})"
            " ORDER BY hang LIMIT ?", (khop, *nhom_ids, *h16, UNG_VIEN)).fetchall()
    finally:
        cn.close()


def _doan_dau(ma: str, thumuc: Path | None, nhom_ids: list[str], h16: list[str]) -> list[tuple]:
    """T124-12 ghim cách C: đoạn ĐẦU (dòng nhỏ nhất) của từng tài liệu `h16` trong project `nhom_ids` – cùng khuôn `_ung_vien`."""
    n1, n2 = ",".join("?" for _ in nhom_ids), ",".join("?" for _ in h16)
    cn = mo(ma, thumuc)
    try:
        hang = cn.execute(
            "SELECT d.id, t.tailieu_id, d.nhom_id, d.tieude, d.dong_dau, d.dong_cuoi, d.noidung, 0 FROM chimuc_doan d"
            f" JOIN chimuc_tep t ON t.duong = d.duong WHERE d.nhom_id IN ({n1}) AND t.tailieu_id IN ({n2})"
            " ORDER BY t.tailieu_id, d.dong_dau, d.id", (*nhom_ids, *h16)).fetchall()
    finally:
        cn.close()
    dau = {}
    for r in hang:
        dau.setdefault(r[1], r)
    return [dau[x] for x in h16 if x in dau]


def tim(ma: str, cau: str, nhom_ids: list[str], toi_da: int = SO_DOAN_CHEN, thumuc: Path | None = None,
        uu_tien: set | None = None, doan_dau: bool = True) -> dict:
    """Tìm đoạn kho khớp câu hỏi trong các project `nhom_ids` (của chính người hỏi – người gọi kiểm). Trả
    {doan: [{id, h16, nhom_id, tieude, dong_dau, dong_cuoi, noidung, diem}], do_tin, do_phu}; không ghi F04 (đoạn là chữ tài liệu).
    0.12.4 T124-12 (QĐ841; ghim cách C – CDA 6.37.12): `uu_tien` = mã H16 tài liệu ghim – đoạn khớp của tài liệu ghim đứng
    trước, tài liệu ghim không có đoạn khớp thì lấy đoạn đầu; vẫn ≤ `toi_da` đoạn (trần khung kho không đổi). Có đoạn ghim
    thì độ tin thấp chỉ bỏ đoạn không ghim. `doan_dau=False` (mẻ rà QĐ507 – chỉ "đoạn khớp của bản mới"): tài liệu ưu tiên không
    có đoạn khớp thì KHÔNG lấy đoạn đầu (đường ghim của trò chuyện giữ mặc định True)."""
    rong = {"doan": [], "do_tin": 0.0, "do_phu": 0.0}
    tu = tu_hoi(cau)
    nhom_ids = [x for x in dict.fromkeys(nhom_ids or []) if x]
    if not tu or not nhom_ids:
        return rong
    h16 = _h16_hop_le(thumuc, nhom_ids)
    if not h16:
        return rong
    ghim = [x for x in h16 if x in (uu_tien or ())]
    try:
        hang = _ung_vien(ma, thumuc, tu, nhom_ids, h16)
        hong = not hang and _bang_tim_rong(ma, thumuc)
    except sqlite3.DatabaseError:
        hang, hong = None, True
    if hong:   # CDA SOAT-0121b-01 M4: 0 khớp chỉ kiểm nhanh (bảng tìm rỗng mà có đoạn), không chạy `kiem` cả chỉ mục
        try:
            _sua_hong(ma, thumuc)
            hang = _ung_vien(ma, thumuc, tu, nhom_ids, h16)
        except (sqlite3.DatabaseError, OSError):
            log.warning("Chỉ mục bộ não hỏng, dựng lại chưa được", exc_info=True)
            return rong
    bo, dau8 = set(tu), tu[:TU_KHOP_DAU]
    chon = []
    for thu, r in enumerate(hang or []):
        cac = _bo_dau(r[3] + " " + r[6])
        trung = len(bo & set(cac))
        if not trung:
            continue
        ty = trung / len(tu)
        if any(x.startswith(t) for t in dau8 for x in cac):
            diem = min(0.98, 0.22 + ty * 0.72)
        else:
            diem = max(0.18, 0.20 + ty * 0.72 - thu * 0.01)
        chon.append((diem, -thu, r))
    chon.sort(key=lambda x: (-x[0], -x[1]))
    n_toida = max(1, min(int(toi_da or SO_DOAN_CHEN), SO_DOAN_CHEN))
    them_ghim = []
    if ghim:   # T124-12 ghim cách C
        co = {r[1] for _, _, r in chon if r[1] in ghim}
        thieu = [x for x in ghim if x not in co]
        try:
            them_ghim = [(0.0, 0, r) for r in _doan_dau(ma, thumuc, nhom_ids, thieu)] if thieu and doan_dau else []
        except sqlite3.DatabaseError:
            them_ghim = []
        chon = [x for x in chon if x[2][1] in ghim] + them_ghim + [x for x in chon if x[2][1] not in ghim]
    chon = chon[:n_toida]
    if not chon:
        return rong
    gom = set()
    for _, _, r in chon:
        gom.update(_bo_dau(r[3] + " " + r[6]))
    do_phu = len(bo & gom) / len(bo)
    do_tin = min(1.0, max(x[0] for x in chon) * 0.65 + do_phu * 0.35)
    if do_tin < NGUONG_TIN:
        chon = [x for x in chon if x[2][1] in ghim]   # T124-12: tài liệu ghim luôn có mặt
        if not chon:
            return {"doan": [], "do_tin": round(do_tin, 6), "do_phu": round(do_phu, 6)}
    return {"doan": [{"id": r[0], "h16": r[1], "nhom_id": r[2], "tieude": r[3], "dong_dau": r[4], "dong_cuoi": r[5],
                      "noidung": r[6], "diem": round(d, 6)} for d, _, r in chon],
            "do_tin": round(do_tin, 6), "do_phu": round(do_phu, 6)}


def doan_quanh(ma: str, doan_id: int, nhom_id: str, h16: list[str], thumuc: Path | None = None) -> list[dict]:
    """T121b-07: đoạn `doan_id` cùng 01 đoạn liền trước / sau của cùng tệp – CHỈ khi đoạn thuộc project `nhom_id` và tài
    liệu nằm trong `h16` (lọc ngay trong câu SQL); không thì []. Trả [{id, h16, tieude, dong_dau, dong_cuoi, noidung}]."""
    if not h16 or not isinstance(doan_id, int) or isinstance(doan_id, bool):
        return []
    dau = ",".join("?" for _ in h16)
    cn = mo(ma, thumuc)
    try:
        r = cn.execute("SELECT d.duong FROM chimuc_doan d JOIN chimuc_tep t ON t.duong = d.duong WHERE d.id = ?"
                       f" AND d.nhom_id = ? AND t.nhom_id = ? AND t.tailieu_id IN ({dau})",
                       (doan_id, nhom_id, nhom_id, *h16)).fetchone()
        if r is None:
            return []
        hang = cn.execute("SELECT d.id, t.tailieu_id, d.tieude, d.dong_dau, d.dong_cuoi, d.noidung FROM chimuc_doan d"
                          " JOIN chimuc_tep t ON t.duong = d.duong WHERE d.duong = ? ORDER BY d.dong_dau, d.id",
                          (r[0],)).fetchall()
    finally:
        cn.close()
    i = next((k for k, x in enumerate(hang) if x[0] == doan_id), None)
    if i is None:
        return []
    return [{"id": x[0], "h16": x[1], "tieude": x[2], "dong_dau": x[3], "dong_cuoi": x[4], "noidung": x[5]}
            for x in hang[max(0, i - 1):i + 2]]
