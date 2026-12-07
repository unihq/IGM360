"""0.11.1 T10-14 – T33 (4): token vào (luong_vao) 07 ngày trước / sau cập nhật 0.11.0 (QĐ560, QĐ564, QĐ785).

Căn cứ: anh "ok em" 05/12/2026 17:10 (phần mềm tự tính, anh không chạy lệnh máy chủ); CDA phiếu 23 mục 56, 82 (cách B),
133.4 E1–E9; CPO E5 (07/12/2026 13:58); bản vẽ CDO 125.Ve_Dot3 VD3_03 phương án C (QĐ785: tin chuông + khối bảng).
- Chỉ đọc: Nhatky + Bot mở `?mode=ro`, chỉ SELECT (E1); chỉ lấy luc, nguon_ai_id, luong_vao, ketqua, id + H08.nhatky_ai_id (E2).
- Lượt tính: G04 `ketqua = 'xong' AND luong_vao IS NOT NULL`; nối H08 → Trò chuyện AI, không nối → Việc nền (E3).
- Cách B (E4): cả 02 dòng chia cho số lượt trò chuyện của kỳ; Cộng = tổng; 0 lượt trò chuyện → không chia (None).
- Mốc (E5): `luc` của dòng F04 capnhat / khoidong ĐẦU TIÊN có bản ≥ 0.11.0 đứng sau dòng gần nhất có bản < 0.11.0; so bản theo số.
- Kỳ cố định (E6): trước = [mốc − 07 ngày, mốc), sau = [mốc, mốc + 07 ngày); chưa đủ → N/07 ngày, không số so.
- Tin chuông (E8): đủ 07 ngày → đúng 01 tin / bản mốc (khóa `token_truocsau:<bản>:…`, đã có dòng bất kỳ trạng thái → không mở lại).
0 bảng, 0 cột, 0 chỉ mục (E9).
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from maychu.dulieu import ketnoi, muigio

BAN_MOC = (0, 11, 0)
SO_NGAY = 7
KY = ("truoc", "sau")
NHOM = ("tc", "vn")


def _so_ban(b) -> tuple | None:
    """'0.11.0' → (0, 11, 0); chuỗi không phải số bản → None (E5 (d): so theo số, không so chuỗi)."""
    try:
        t = tuple(int(x) for x in str(b or "").strip().split("."))
    except ValueError:
        return None
    return t if len(t) >= 2 else None


def _mo_ro(ten: str, thumuc: Path | None) -> sqlite3.Connection:
    """E1: mở chỉ đọc (URI `?mode=ro`); thử ghi → sqlite3.OperationalError "readonly"."""
    return sqlite3.connect(ketnoi.duongdan(ten, thumuc).resolve().as_uri() + "?mode=ro", uri=True,
                           timeout=ketnoi.CHO_BAN_MS.get(ten, 5000) / 1000)


def tim_moc(cn: sqlite3.Connection) -> tuple[str, str] | None:
    """E5: (luc, bản) của dòng khởi động đầu tiên có bản ≥ 0.11.0 sau dòng gần nhất < 0.11.0; không có → None."""
    moc = None
    for luc, ban in cn.execute("SELECT luc, thamso_tomtat FROM nhatky_thaotac WHERE congcu = 'capnhat'"
                               " AND lenhcon = 'khoidong' ORDER BY luc, id"):
        so = _so_ban(ban)
        if so is None or not luc:
            continue
        if so < BAN_MOC:
            moc = None
        elif moc is None:
            moc = (luc, str(ban).strip())
    return moc


CAU_DOC = ("SELECT CASE WHEN luc < ? THEN 'truoc' ELSE 'sau' END,"
           " CASE WHEN id IN (SELECT nhatky_ai_id FROM bot.tinnhan WHERE nhatky_ai_id IS NOT NULL) THEN 'tc' ELSE 'vn' END,"
           " nguon_ai_id, COUNT(id), SUM(luong_vao) FROM nhatky_ai"
           " WHERE ketqua = 'xong' AND luong_vao IS NOT NULL AND luc >= ? AND luc < ? GROUP BY 1, 2, 3")


def _chia(tong: int, luot: int) -> int | None:
    return round(tong / luot) if luot else None


def moc(thumuc: Path | None = None, bay: datetime | None = None) -> dict:
    """Mốc + số ngày đã có (chỉ đọc F04). {moc, ban, ngay_co, so_ngay, du}; chưa có mốc → moc None, du False."""
    bay = bay or muigio.bay()
    cn = _mo_ro("Nhatky", thumuc)
    try:
        m = tim_moc(cn)
    finally:
        cn.close()
    if not m:
        return {"moc": None, "ban": None, "ngay_co": 0, "so_ngay": SO_NGAY, "du": False}
    t_moc = datetime.fromisoformat(m[0])
    if t_moc.tzinfo is None:
        t_moc = datetime.fromisoformat(muigio.gio_luu(t_moc))
    du = bay >= t_moc + timedelta(days=SO_NGAY)
    ngay_co = SO_NGAY if du else max(0, min(SO_NGAY, int((bay - t_moc).total_seconds() // 86400)))
    return {"moc": muigio.gio_luu(t_moc), "ban": m[1], "ngay_co": ngay_co, "so_ngay": SO_NGAY, "du": du}


def tinh(thumuc: Path | None = None, bay: datetime | None = None) -> dict:
    """Số cho đường `GET /api/mucdung/truoc_sau` + tin chuông. Chỉ đọc."""
    kq = moc(thumuc, bay)
    if not kq["du"]:
        return kq
    t_moc = datetime.fromisoformat(kq["moc"])
    cn = _mo_ro("Nhatky", thumuc)
    try:
        cn.execute("ATTACH DATABASE ? AS bot", (ketnoi.duongdan("Bot", thumuc).resolve().as_uri() + "?mode=ro",))
        dong = cn.execute(CAU_DOC, (kq["moc"], muigio.gio_luu(t_moc - timedelta(days=SO_NGAY)),
                                    muigio.gio_luu(t_moc + timedelta(days=SO_NGAY)))).fetchall()
    finally:
        cn.close()
    ky = {k: {n: {"luot": 0, "vao": 0} for n in NHOM} for k in KY}
    theo_nguon = []
    for k, n, ng, luot, vao in dong:
        ky[k][n]["luot"] += int(luot or 0)
        ky[k][n]["vao"] += int(vao or 0)
        theo_nguon.append({"ky": k, "nhom": n, "nguon_ai_id": ng, "luot": int(luot or 0), "vao": int(vao or 0)})
    for k in KY:
        lt = ky[k]["tc"]["luot"]
        ky[k]["moi_luot"] = {"tc": _chia(ky[k]["tc"]["vao"], lt), "vn": _chia(ky[k]["vn"]["vao"], lt),
                             "cong": _chia(ky[k]["tc"]["vao"] + ky[k]["vn"]["vao"], lt)}
    theo_nguon.sort(key=lambda x: (x["ky"], x["nhom"], str(x["nguon_ai_id"] or "")))
    return {**kq, **ky, "theo_nguon": theo_nguon}


# ---- Tin chuông QĐ785 (khóa: token_truocsau:<bản mốc>:<tc trước>:<tc sau>:<vn trước>:<vn sau>; số trống = chưa chia được)
TIEN_TO = "token_truocsau"


def khoa_tin(kq: dict) -> str:
    so = [kq[k]["moi_luot"][n] for n in NHOM for k in KY]
    return ":".join([TIEN_TO, kq["ban"]] + ["" if v is None else str(int(v)) for v in so])


def doc_khoa(khoa: str) -> dict:
    """Ngược của `khoa_tin` (dựng chữ tin lúc đọc, không lưu chữ – khuôn thongbao)."""
    p = khoa.split(":")
    ban, so = p[1], [None if x == "" else int(x) for x in p[2:6]]
    return {"ban": ban, "tc": (so[0], so[1]), "vn": (so[2], so[3])}
