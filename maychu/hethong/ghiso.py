"""Số của 01 tệp với Kho sạch: so với số đang ghi, hỏi số cũ không còn trong tệp, ghi trong 01 giao dịch, loại bỏ lô (0.12.9 T129-C1, B8, B8b;
QĐ903, QĐ54, QĐ35).

Dòng tổng tháng, tổng tuần của tệp không ghi theo ngày: cột `ngay` để trống, `ky` = 2026-11, 2026-W49 (QĐ926, QĐ927, QĐ936). Ở đây `ngay` của `Cu` và mọi
khóa là KỲ của dòng: 2026-11-05, 2026-W49 hoặc 2026-11; chỉ so, chỉ hỏi giữa các dòng cùng loại kỳ.

Bảng C14 `chiso_shop` (số bán hàng, tiền và số đếm) và C12 `quangcao_tieu` (quảng cáo, mỗi loại 01 `ma_chiendich` cố định). 01 shop + 01 ngày + 01 chỉ số
chỉ có 01 dòng: tìm dòng cũ theo mã bền của shop, sửa tại chỗ, giữ `id`; không xóa dòng nào. Dòng không còn tính vào báo cáo = có C20 `xoa` còn hiệu lực,
hoặc thuộc lô đã loại bỏ. C20 `xoa` ghi lô đã bỏ dòng (`lonap`); bỏ vì cùng dãy số nằm ở ngày khác thì thêm `trung` = 1: các dấu này do `xep_trung` tính lại từ
các tệp còn hiệu lực ở mỗi lần xem, ghi, loại bỏ (QĐ937), nên bỏ tệp nào thì báo cáo như chưa từng nạp tệp đó. Ở đây không đọc tệp, không gọi mạng: người gọi chuẩn
bị xong mới mở giao dịch."""
from __future__ import annotations

import hashlib
import heapq
import json
import math
import sqlite3
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal
from typing import NamedTuple

from maychu.dulieu import ketnoi, maso, muigio, phienban
from maychu.hethong.mohinh import cachtach, docgia, tudogop, tukiem
from maychu.hethong.mohinh.apcach import CO
from maychu.hethong.xemso import BAN_HANG, QC, STT_KHO, _gt, khoang_ra, tien

LOAI_DICH = "chiso_shop_ngay"
TIEN = ("gmv", "giatri_huy", "giatri_hoan")
KHONG_CONG = ("diem_shop", "so_koc")            # cộng nhiều ngày không có nghĩa
NGUON = ("so_quanly", "tiktok", "shopee")       # nguồn tệp đã rõ; `khac` hoặc trống thì vẫn so với mọi nguồn
DONG_TRANG = 100                                # hàng "cũ → mới" mỗi lần gửi
MAU_BAO = 5
CUNG_DAI, CUNG_NGAY = 5, 365                       # QĐ925: từ 05 hàng khác 0 và khác nhau; so với số cũ 365 ngày trước, sau
_SUA = {"chiso_shop": ("sotien_nguyente", "giatri"), "quangcao_tieu": ("sotien_nguyente",)}
_LO_XOA = "CASE WHEN json_valid(giatri_moi) THEN json_extract(giatri_moi, '$.lonap') END"         # lô đã bỏ dòng này
_XOA = "SELECT dong_id FROM dieuchinh WHERE truong = 'xoa' AND con_hieuluc = 1 AND bang = '{0}'"
# Dòng đang tính vào báo cáo; `c` = C14 hoặc C12, `l` = lô của dòng
CON = "(l.trangthai IS NULL OR l.trangthai <> 'loaibo') AND c.id NOT IN (" + _XOA + ")"


_CAU_GO = "bang = 'lonap' AND dong_id = ? AND truong = 'traloi_tudo' AND con_hieuluc = 1"


class DaDoi(Exception):
    """Số trong Kho sạch hoặc lô đã khác lúc người nạp xem: 0 dòng được ghi."""


class Cu(NamedTuple):
    """01 dòng đang có ở Kho sạch. `so`: tiền theo đơn vị nhỏ nhất; số khác × 100 như cột `giatri`. `sua` = (mã C20, số nguồn, lô mà
    người nạp gõ số đó) khi ô đã sửa tay; số nguồn None = lúc sửa, ô trong tệp trống hoặc lỗi."""
    id: str
    bang: str
    shop: str
    ngay: str
    truong: str
    tien: str | None
    so: int | None
    lo: str | None
    con: bool
    sua: tuple | None


def _la_qc(truong: str) -> bool:
    return truong in QC


def _hien(truong: str, so: int | None):
    """Số để gửi màn: số đếm về đúng số lượng."""
    if so is None or truong in TIEN or _la_qc(truong):
        return so
    return so // 100 if so % 100 == 0 else so / 100


def _ds(x) -> str:
    return json.dumps(sorted(x), ensure_ascii=False)


# ------------------------------------------------------------------ đọc Kho sạch
def doc_kho(cn, shop) -> list[Cu]:
    """Mọi dòng ngày, dòng tổng tháng, tổng tuần của các shop (mã bền), kể cả dòng đã rời báo cáo."""
    sua = {}
    for i, dong, cu, lo in cn.execute(f"SELECT id, dong_id, giatri_cu, {_LO_XOA} FROM dieuchinh WHERE con_hieuluc = 1 AND (bang = 'chiso_shop' AND truong IN ('sotien_nguyente', 'giatri')"
                                  " OR bang = 'quangcao_tieu' AND truong = 'sotien_nguyente')"):
        try:
            sua[dong] = i, json.loads(cu)["nguon"], lo
        except (TypeError, ValueError, KeyError):
            sua[dong] = i, None, lo
    ra = []
    for bang, truong, so, them in (("chiso_shop", "c.ma_chiso", "CASE WHEN c.ma_chiso IN ('gmv', 'giatri_huy', 'giatri_hoan') THEN c.sotien_nguyente ELSE c.giatri END", ""),
                                   ("quangcao_tieu", "c.ma_chiendich", "c.sotien_nguyente", " AND c.ma_chiendich IN ('qc_gmvmax', 'qc_cads', 'qc_chung')")):
        for i, *x, lo, con in cn.execute(
                f"SELECT c.id, s.ma, coalesce(c.ngay, c.ky), {truong}, c.tien_ma, {so}, c.lonap_id, {CON.format(bang)} FROM {bang} c JOIN shop s ON s.id = c.shop_id"
                f" LEFT JOIN lonap l ON l.id = c.lonap_id WHERE (c.ngay IS NOT NULL OR c.ky IS NOT NULL AND {truong} IN (SELECT value FROM json_each(?)))"
                f" AND s.ma IN (SELECT value FROM json_each(?)){them}", (_ds((*BAN_HANG, *QC)), _ds(shop))):
            ra.append(Cu(i, bang, *x, lo, bool(con), sua.get(i)))
    return ra


def _cua_lo(cn, lo: str) -> tuple[set, set]:
    """Lô đã ghi nay xem lại, ghi lại → (mã các dòng rời báo cáo vì chính lô này, các shop có dòng lô này đang giữ hoặc đã bỏ)."""
    bo, shop = set(), set()
    for bang in _SUA:
        ds = {i for (i,) in cn.execute(f"SELECT dong_id FROM dieuchinh WHERE bang = ? AND truong = 'xoa' AND con_hieuluc = 1 AND {_LO_XOA} = ?", (bang, lo))}
        for i, s, tt in cn.execute(f"SELECT c.id, s.ma, l.trangthai FROM {bang} c JOIN shop s ON s.id = c.shop_id LEFT JOIN lonap l ON l.id = c.lonap_id"
                                   " WHERE c.lonap_id = ? OR c.id IN (SELECT value FROM json_each(?))", (lo, _ds(ds))):
            shop.add(s)
            if i in ds and tt != "loaibo":
                bo.add(i)
    return bo, shop


def muc_thuong(cn, shop: list[dict], tru_lo: str | None) -> list[dict]:
    """Mức thường ngày của từng shop, không tính số của lô `tru_lo`, để hỏi khi tệp lệch cỡ tiền: `so_cu` của `tukiem.kiem_so`. Mức ngoài cùng theo loại tiền
    shop khai, `tien` = mức riêng từng loại tiền đang có, `co` = số ngày, tuần, tháng đang có số tiền. Dòng tổng không có mức ngày; loại tiền chỉ có dòng tổng thì
    lấy GMV ÷ số đơn của các dòng đó."""
    theo, tong = (defaultdict(lambda: defaultdict(dict)) for _ in range(2))
    theo_ = doc_kho(cn, [s["ma"] for s in shop])
    for c in theo_:
        if c.con and c.so is not None and c.lo != tru_lo:
            (tong if docgia.la_tong(c.ngay) else theo)[c.shop][c.truong][c.ngay] = c
    ra = []
    for s in shop:
        o, k = ({f: x for f, x in y[s["ma"]].items() if f in TIEN or _la_qc(f)} for y in (theo, tong))
        muc = {t: _muc_tien(t, o, theo[s["ma"]].get("so_don", {})) for t in sorted({c.tien for y in (o, k) for x in y.values() for c in x.values() if c.tien})}
        for t, x in muc.items():
            if not x["tb"]:
                y = _muc_tien(t, k, tong[s["ma"]].get("so_don", {}))
                x |= {"aov": y["aov"], "khoang": {f: v for f, v in y["khoang"].items() if f == "aov"}}
        if muc:
            ra.append({"ma": s["ma"], "co": len({n for y in (o, k) for x in y.values() for n in x}), "so_ngay": 0, "aov": "0", "tb": {}} | (muc.get(s["tien"]) or {}) | {"tien": muc})
    go = _go_loi(cn, theo_, tru_lo)
    da_ghi = tru_lo and cn.execute("SELECT 1 FROM lonap WHERE id = ? AND trangthai = 'xong'", (tru_lo,)).fetchone()
    return [*ra, *([{"go_loi": go}] if go else ()), *([{"da_ghi": True}] if da_ghi else ())]


def _go_loi(cn, kho: list[Cu], tru_lo: str | None) -> dict[tuple, dict]:
    """{(shop, ngày, chỉ số): {tien, so, chu, cu}}: số đang dùng do người nạp gõ thay số trong tệp của lô khác; `chu`, `cu` = chữ, số trong ô lúc gõ."""
    if not (kho := [c for c in kho if c.con and c.so is not None and c.sua and c.sua[2] and c.sua[2] != tru_lo]):
        return {}
    chu = {}
    for lo, y in cn.execute("SELECT dong_id, giatri_moi FROM dieuchinh WHERE bang = 'lonap' AND truong = 'traloi_tudo' AND con_hieuluc = 1 AND dong_id IN (SELECT value FROM json_each(?)) ORDER BY rowid", (_ds({c.sua[2] for c in kho}),)):
        for z in json.loads(y).get("so") or ():
            if z.get("chu") or z["cu"]:
                chu[lo, z["shop"], z["ngay"], z["truong"]] = {"chu": z.get("chu"), "cu": (z["cu"] or {}).get("so")}
    return {(c.shop, c.ngay, c.truong): {"tien": c.tien, "so": c.so} | s for c in kho if (s := chu.get((c.sua[2], c.shop, c.ngay, c.truong)))}


def _muc_tien(t: str, o: dict, don: dict) -> dict:
    """{so_ngay: số ngày có GMV, aov, tb: {trường: bình quân ngày}, khoang: {trường, "aov": [thấp nhất, cao nhất] trong các ngày, bỏ ngày số 0}} của 01 loại tiền."""
    le = docgia.SO_LE.get(t, 2)
    co = {f: y for f, x in o.items() if (y := {n: Decimal(c.so).scaleb(-le) for n, c in x.items() if c.tien == t})}
    gmv = co.get("gmv") or {}
    du = [n for n in gmv if n in don and don[n].so]
    n_don = sum(Decimal(don[n].so) / 100 for n in du)
    ngay = {f: [y for y in x.values() if y > 0] for f, x in co.items()} | {"aov": [gmv[n] * 100 / Decimal(don[n].so) for n in du if gmv[n] > 0]}
    return {"so_ngay": len(gmv), "aov": str(sum(gmv[n] for n in du) / n_don) if n_don else "0", "tb": {f: str(sum(x.values()) / len(x)) for f, x in co.items()},
            "khoang": {f: [str(min(x)), str(max(x))] for f, x in ngay.items() if x}}


def _lo_bo(cn) -> set[str]:
    return {i for (i,) in cn.execute("SELECT id FROM lonap WHERE trangthai = 'loaibo'")}


def _dau_xoa(cn, dong) -> dict[str, str]:
    """{mã dòng: lô đã bỏ dòng} của các dòng đã bị bỏ."""
    return dict(cn.execute(f"SELECT dong_id, {_LO_XOA} FROM dieuchinh WHERE truong = 'xoa' AND con_hieuluc = 1 AND dong_id IN (SELECT value FROM json_each(?))", (_ds(dong),)))


def vi_tri(lo, thumuc) -> dict[str, dict]:
    """Phần lưu lúc ghi của từng lô: {mã lô: [{luc, dau, ten, nguon, vt: {shop: {ngày: [vị trí số bán hàng, vị trí quảng cáo]}}}]}, lần mới trước. Lô thiếu thì
    không có trong kết quả."""
    cn = ketnoi.mo("Viecnen", thumuc)
    try:
        lo = list(lo)
        ds = dict(cn.execute("SELECT khoa_chongtrung, json_extract(ketqua_json, '$.ghi') FROM viecnen WHERE loai = 'doctep' AND trangthai = 'xong'"
                             " AND khoa_chongtrung IN (SELECT value FROM json_each(?)) ORDER BY tao_luc, rowid", (_ds([f"doctep:{i}" for i in lo]),)))         # 01 câu lệnh cho mọi lô; việc mới nhất của lô đứng sau
    finally:
        cn.close()
    return {i: json.loads(g) for i in lo if (g := ds.get(f"doctep:{i}"))}


def _dung_lan(cn, vt: dict, lo: str) -> dict | None:
    """Phần đã lưu đúng của lần ghi đang có ở B01 (lần ghi sau có thể đã hỏng giữa chừng)."""
    r = cn.execute("SELECT xong_luc FROM lonap WHERE id = ? AND trangthai = 'xong'", (lo,)).fetchone()
    return ve_lan(cn, lo, next((x for x in vt.get(lo, ()) if r and x["luc"] == r[0]), None))


def ve_lan(cn, lo: str, x: dict | None) -> dict | None:
    """Phần đã lưu của lần ghi, kể cả các ngày đã bỏ vì trùng số mà nay tự về, vì tệp giữ số đó đã bị loại bỏ (`_ghi_ve`)."""
    if not x or not x.get("du"):
        return x
    ve = {tuple(k) for (y,) in cn.execute("SELECT giatri_moi FROM dieuchinh WHERE bang = 'lonap' AND dong_id = ? AND truong = 'ngay_ve' AND con_hieuluc = 1", (lo,))
          for y in (json.loads(y),) if y["luc"] == x["luc"] for k in y["ngay"]}
    return _them_ve(x, ve) if ve else x


def _them_ve(x: dict, ve: set) -> dict:
    """Chuyển các (shop, ngày) `ve` từ phần đã bỏ sang phần đang ghi của 01 lần ghi."""
    so, vt, du = ({s: dict(o) for s, o in (x.get(k) or {}).items()} for k in ("so", "vt", "du"))
    for s, n in ve:
        if n in du.get(s, {}):
            so.setdefault(s, {})[n] = du[s].pop(n)
            vt.setdefault(s, {})[n] = x["du_vt"][s][n]["vt"]
    return x | {"so": so, "vt": vt, "du": du}


# ------------------------------------------------------------------ số của tệp
def _ky(d: dict) -> str | None:
    """Kỳ ghi được của 01 dòng trong tệp."""
    n = tukiem._Kiem.ngay(d)
    return n if n and docgia.la_ky(n) else None


def khoang_tep(x) -> dict[str, dict]:
    """Tuần trong tệp không phải thứ Hai tới Chủ nhật, đã ghi vào tuần trùng nhiều ngày nhất → {shop: {tuần: [ngày đầu, ngày cuối trong tệp]}}."""
    ra = defaultdict(dict)
    for _, d in x.nhan:
        if d.get("khoang") and d.get("shop_ma"):
            ra[d["shop_ma"]][_ky(d)] = d["khoang"]
    return dict(ra)


def so_tep(x) -> dict:
    """{(shop, ngày): {gt: {chỉ số: (loại tiền, số)}, o_trong, vt: [[trang, hàng]…] của số bán hàng, của quảng cáo}} từ các dòng được nhận của
    `xemso._Xem`. Ngày chỉ có dòng để chờ vẫn có mặt, `gt` rỗng: tệp có ngày đó, chưa phải là "không còn". `go` = {chỉ số có số người nạp gõ thay:
    [(phần không gõ, [ô được gõ: (trang, hàng, nhóm, chỉ số)])] của từng dòng}."""
    ra = defaultdict(lambda: {"gt": {}, "go": {}, "lay_tep": {}, "o_trong": set(), "vt": [[], []], "dong": []})
    td, kho = tudogop.cua_may(x.tl), {(tuple(z), f) for y in (x.tl.get(tudogop.DONG) or {}).get("ds") or () if y["stt"] == STT_KHO for a in y["ap"] for z in tudogop.mo(a["dong"]) for f in tudogop.so_go(a["viec"])}
    co_so = defaultdict(set)
    for k in x.goi["khoi"]:                 # số có trong tệp, trước khi bỏ hàng trùng, chọn cột quảng cáo
        for ten in ("dong", "hoi_dong", "cho_dong"):
            for r, nhom, _, _, *o in k[ten]:
                co_so[k["i"], r, str(nhom)] |= {f.partition("@")[0] for f, v in zip(k["truong"], o) if v != 0 and (v[0] if isinstance(v, list) else v) is not None}
    for q in x.kq["bao"]:                   # số để chờ là số chưa rõ, không phải ô trống: số đang có ở Kho sạch giữ nguyên
        if q["ma"] == "o-cho":
            for r, nhom, f in q["dong"]:
                co_so[q["phan"], r, str(nhom)].add(f.partition("@")[0])
    for k in x.goc["khoi"]:
        for d in k.get("cho_dong") or ():
            if d.get("shop_ma") and (n := _ky(d)):
                ra[d["shop_ma"], n]
    for _, d in x.het:
        if (s := d.get("shop_ma") or d.get("shop_cho")) and (n := _ky(d)):
            ra[s, n]
    cot = defaultdict(set)
    for k, d in x.nhan:
        n = _ky(d)
        if not d.get("shop_ma") or not n:
            continue
        o = ra[d["shop_ma"], n]
        for f in (*BAN_HANG, *QC):
            v = _gt(d, f)
            if v is None:
                continue
            t = d.get("tien_ma") if f in TIEN or _la_qc(f) else None
            so = tien(v, t)["so"] if t else int((v * 100).to_integral_value())
            o["gt"][f] = t, o["gt"].get(f, (t, 0))[1] + so
            nguon = [r for r, qc in d.get("nguon", ()) if qc == _la_qc(f)] or [d["hang"]]
            o["vt"][_la_qc(f)] += [y for r in nguon if (y := [k["trang"], r]) not in o["vt"][_la_qc(f)]]
            o["go"].setdefault(f, []).append(_o_go(k["trang"], d, f, v, nguon, td))
            if lay := [z for r in nguon if tudogop.lay_tep(td.get(z := (k["trang"], r, d["nhom"])), f)]:
                o["lay_tep"].setdefault(f, []).extend(lay)
        o["dong"].append(d)
        cot[d["shop_ma"], n] |= {c["truong"].partition("@")[0] for c in k["cot"] or ()} - {"shop", "ngay", "tien_ma"}
        co_so[d["shop_ma"], n] |= co_so[k["i"], d["hang"], str(d["nhom"])]
    for khoa, c in cot.items():
        trong = c - co_so[khoa]
        if c & set(QC) and not co_so[khoa] & set(QC):          # mọi cột quảng cáo đều trống: quảng cáo cũ kiểu nào cũng là "nay trống"
            trong |= set(QC)
        ra[khoa]["o_trong"] = trong
    for o in ra.values():
        o["go"] = {f: ds for f, ds in o["go"].items() if any(cac_o for _, cac_o in ds)}
        o["kho"] = {f for f, ds in o["go"].items() if all((z[:3], z[3]) in kho for _, cac_o in ds for z in cac_o)}          # số gõ ở tệp trước, tệp này dùng lại
    return dict(ra)


def tung_hang(x, shop: str, ky: str) -> dict[tuple, dict]:
    """Số trong tệp của từng hàng đã cộng thành số của 01 shop, 01 kỳ → {(trang, hàng): {(chỉ số, loại tiền): số chưa làm tròn; None = ô trống trong tệp}}. Ô người nạp
    gõ thay lấy số trong tệp (QĐ915, QĐ1030, QĐ1093)."""
    td, o_tep = tudogop.cua_may(x.tl), {(t, r, c): v for t, r, c, v, _ in x.goi.get("o_tep") or ()}
    ra = defaultdict(dict)
    for k, d in x.nhan:
        if d.get("shop_ma") != shop or _ky(d) != ky:
            continue
        for f in (*BAN_HANG, *QC):
            if (v := _gt(d, f)) is None:
                continue
            t = d.get("tien_ma") if f in TIEN or _la_qc(f) else None
            hang = defaultdict(Decimal)
            for r, nhom, so, _ in (d.get("tung") or {}).get(f) or ((d["hang"], d["nhom"], v, 0),):
                hang[r, nhom] += so
            for (r, nhom), so in hang.items():
                n = _so_trong_tep(k, d | {"hang": r, "nhom": nhom, "nguon": ()}, f, so, td, o_tep)
                o = ra[k["trang"], r]
                o[f, t] = n if o.get((f, t)) is None else o[f, t] + (n or 0)
    return dict(ra)


def _o_go(trang: str, d: dict, f: str, v: Decimal, nguon: list, td: dict) -> tuple[Decimal, list]:
    """01 số của 01 dòng (đã cộng các hàng nguồn) → (phần không phải số gõ, các ô được gõ)."""
    if f not in (d.get("so_go") or ()):
        return v, []
    lay = d.get("qc_lay") if f == QC[2] and d.get("qc_lay") else {f}
    o = {(trang, r, d["nhom"], g): Decimal(y[0]) for r in nguon for g, y in tudogop.so_go(td.get((trang, r, d["nhom"]))).items() if g in lay}
    return v - sum(o.values()), list(o)


def _so_nguon(ds: list, t: str | None, o_tep: dict) -> int | None:
    """Số của tệp khi chưa thay số gõ, tính như tệp sau sẽ tính; mọi ô được gõ đều trống hoặc lỗi, không còn số nào khác thì None."""
    if all(cac_o and not con and not any(k in o_tep for k in cac_o) for con, cac_o in ds):
        return None
    so = [con + sum(o_tep.get(k, 0) for k in cac_o) for con, cac_o in ds]
    return sum(tien(v, t)["so"] if t else int((v * 100).to_integral_value()) for v in so)


# ------------------------------------------------------------------ số giống hết, chỉ khác ngày
class _Hang(NamedTuple):
    """Số của 01 shop trong 01 ngày: `gt` = {chỉ số: (loại tiền, số)}, `cot` = các cột mà tệp hoặc lô đó có, `nguon` = dòng của tệp hoặc dòng Kho sạch."""
    shop: str
    ngay: str
    gt: dict
    cot: set
    nguon: list

    def giong(self, k: _Hang) -> bool:
        """So mọi cột cả 02 bên cùng có, ít nhất GMV và số đơn; ô trống khác số 0."""
        c = self.cot & k.cot
        return {"gmv", "so_don"} <= c and all(self.gt.get(f) == k.gt.get(f) for f in c)


def _so_trong_tep(k: dict, d: dict, f: str, v: Decimal, td: dict, o_tep: dict) -> Decimal | None:
    """Số trong tệp của 01 ô người nạp gõ thay: so trùng bằng số này, để gõ sửa 01 ô không làm tệp hết giống tệp cũ. `o_tep` = {(trang, hàng, cột): số theo đơn
    vị đang dùng}. Ô trống, ô lỗi: None."""
    con, cac_o = _o_go(k["trang"], d, f, v, [r for r, qc in d.get("nguon", ()) if qc == _la_qc(f)] or [d["hang"]], td)
    if not cac_o:
        return v
    cu = [c for o in cac_o if (c := o_tep.get((*o[:2], tudogop.so_go(td[o[:3]])[o[3]][3]))) is not None]
    return con + sum(map(Decimal, cu)) * (d.get("dv_lai") or {}).get(f, 1) if con or cu else None          # đơn vị chọn lại ở câu số lệch cỡ


def _theo_shop(ngay: dict, cot: dict) -> dict[str, list[_Hang]]:
    ra = defaultdict(list)
    for (shop, n), (gt, nguon, tu) in sorted(ngay.items(), key=lambda x: x[0]):
        ra[shop].append(_Hang(shop, n, gt, set().union(*(cot[shop, t] for t in tu)), nguon))
    return ra


def _day_tep(x, phan=None, go: bool = False) -> dict[str, list[_Hang]]:
    """Số của tệp (`phan` = riêng 01 bảng), mỗi shop 01 dãy xếp theo ngày; gồm cả dòng đang hỏi về ngày bắt đầu, về số bất thường. Ô gõ thay lấy số trong
    tệp; `go` = lấy số đã gõ."""
    ngay, cot, td = {}, defaultdict(set), {} if go else tudogop.cua_may(x.tl)
    o_tep = {(t, r, c): v for t, r, c, v, _ in x.goi.get("o_tep") or ()}
    for k, d in x.co:
        n, shop = tukiem._Kiem.ngay(d), d.get("shop_ma")
        if not shop or not n or len(n) != 10 or phan not in (None, k["i"]):
            continue
        gt, nguon, tu = ngay.setdefault((shop, n), ({}, [], set()))
        for f in (*BAN_HANG, *QC):
            t = d.get("tien_ma") if f in TIEN or _la_qc(f) else None
            if (v := _gt(d, f)) is None or t is None and (f in TIEN or _la_qc(f)):
                continue
            cot[shop, k["i"]].add(f)
            if td and f in (d.get("so_go") or ()) and (v := _so_trong_tep(k, d, f, v, td, o_tep)) is None:
                continue
            gt[f] = t, gt.get(f, (t, 0))[1] + (tien(v, t)["so"] if t else int((v * 100).to_integral_value()))
        nguon.append((k, d))
        tu.add(k["i"])
    return _theo_shop(ngay, cot)


def _day_kho(kho: list[Cu]) -> dict[str, list[_Hang]]:
    """Số đang ở Kho sạch, cùng khuôn; ô đã sửa tay lấy số trong tệp."""
    ngay, cot = {}, defaultdict(set)
    for c in (c for c in kho if not docgia.la_tong(c.ngay)):
        gt, nguon, tu = ngay.setdefault((c.shop, c.ngay), ({}, [], set()))
        so = c.sua[1] if c.sua else c.so
        cot[c.shop, c.lo].add(c.truong)
        if so is not None:
            gt[c.truong] = (c.tien if c.truong in TIEN or _la_qc(c.truong) else None), so
        nguon.append(c)
        tu.add(c.lo)
    for _, nguon, tu in ngay.values():          # so theo cột của lô giữ doanh số; quảng cáo do tệp khác ghi thì không so
        if chinh := {c.lo for c in nguon if c.truong in ("gmv", "so_don")}:
            tu &= chinh
    ra = _theo_shop(ngay, cot)
    for ds in ra.values():
        for h in ds:
            chinh = {c.lo for c in h.nguon if c.truong in ("gmv", "so_don")}
            if chinh and any(_la_qc(c.truong) and c.lo not in chinh for c in h.nguon):
                h.cot.difference_update(QC)
    return ra


def _doan(moi: list[_Hang], cu: list[_Hang]) -> list[list[tuple[_Hang, _Hang]]]:
    """Các đoạn hàng liền nhau của 02 dãy giống nhau từng ô, cùng thứ tự, mọi cặp khác ngày, có từ `CUNG_DAI` hàng khác 0 và khác nhau. Hàng của tệp giống
    hết hàng cũ cùng ngày là nạp lại, không xét."""
    theo, ngay = defaultdict(list), {h.ngay: h for h in cu}
    for j, h in enumerate(cu):
        theo[h.gt.get("gmv"), h.gt.get("so_don")].append(j)
    ra, truoc = [], {}

    def dong(j: int, i: int, dai: int) -> None:
        cap = [(moi[i - n], cu[j - n]) for n in range(dai - 1, -1, -1)]
        khac = {frozenset((f, a.gt[f]) for f in a.cot & b.cot if f in a.gt) for a, b in cap if any((a.gt.get(f) or (None, 0))[1] for f in ("gmv", "so_don"))}
        if len(khac) >= CUNG_DAI:
            ra.append(cap)
    for i, h in enumerate(moi):
        nay = {}
        if not ((x := ngay.get(h.ngay)) and h.giong(x)):
            nay = {j: truoc.get(j - 1, 0) + 1 for j in theo.get((h.gt.get("gmv"), h.gt.get("so_don")), ()) if h.ngay != cu[j].ngay and h.giong(cu[j])}
        for j, n in truoc.items():
            if j + 1 not in nay:
                dong(j, i - 1, n)
        truoc = nay
    for j, n in truoc.items():
        dong(j, len(moi) - 1, n)
    return ra


def _cau_trung(x, khoa: str, ly: str, doan: list, chon: tuple, bo: list[Cu] = (), **them) -> dict:
    """01 câu CH15 cho các đoạn `doan`; `bo` = dòng cũ sẽ rời báo cáo nếu chọn "Bỏ số lần trước"."""
    cap = [y for ds in doan for y in ds]
    dau = [sorted([a.shop, a.ngay, b.ngay, sorted([f, *v] for f, v in a.gt.items())] for a, b in cap), sorted([c.id, c.tien, c.so, bool(c.sua)] for c in bo)]
    ten = lambda s: (x.shop.get(s) or {}).get("ten") or ""
    hien = lambda h, f: None if f not in h.gt else {"tien": h.gt[f][0], "so": _hien(f, h.gt[f][1])}
    return {"id": f"CH15::{khoa}", "ma": "CH15", "ly": ly, "so_dong": len({(a.shop, a.ngay) for a, _ in cap}), "traloi": None,
            "dau": hashlib.sha256(json.dumps(dau, ensure_ascii=False, default=str).encode()).hexdigest()[:16],
            "chon": [{"ma": m, "goiy": False, "ketqua": None} for m in chon],
            "dulieu": {"ly": ly, "so_o_sua_tay": sum(bool(c.sua) for c in bo), "so_doan": len(doan),
                       "doan": [{"shop": ds[0][0].shop, "ten": ten(ds[0][0].shop), "tu": ds[0][0].ngay, "den": ds[-1][0].ngay, "tu_cu": ds[0][1].ngay, "den_cu": ds[-1][1].ngay,
                                 "so_dong": len(ds)} for ds in doan[:MAU_BAO]],
                       "dong": [{"shop": a.shop, "ten": ten(a.shop), "ngay": a.ngay, "ngay_cu": b.ngay, "gmv": hien(a, "gmv"), "so_don": hien(a, "so_don")} for a, b in cap[:MAU_BAO]], **them}}


SAU_TRUNG = {"CH9", "CH10", "CH11", "CH12"}      # các câu hỏi sau CH15: đã rõ shop, ngày, loại tiền thì mới so được
CH15_KHO = "CH15::kho"


def _ma_kho(cu: dict) -> str:
    """Phần cuối mã câu trùng số với Kho sạch sắp hỏi; `cu` = các câu đã lưu ở lần ghi trước."""
    return "kho" if CH15_KHO not in cu else next(f"kho:{n}" for n in range(2, 99) if f"{CH15_KHO}:{n}" not in cu)


class Trung(NamedTuple):
    """Kết quả xét số giống hết mà khác ngày: `x` = `_Xem` đã bỏ các ngày không vào báo cáo, `hoi` = câu còn hỏi, `da` = câu đã trả lời, `nho` = {id câu: phần phải
    lưu cùng lần ghi}, `khop` = {(shop, ngày)} đã khớp mà số cũ được giữ lại: không phải ngày tệp không có, `du` = {shop: {ngày: số}} các ngày không vào báo
    cáo vì trùng số ở Kho sạch, `goc` = số trong tệp của các ô gõ thay."""
    x: object
    hoi: list
    da: list
    nho: dict
    khop: set = frozenset()
    du: dict = {}
    x_du: object = None         # `_Xem` khi chưa bỏ ngày nào vì trùng số ở Kho sạch: để lưu vị trí, dòng gốc của các ngày trong `du`
    goc: dict = {}
    con: list | None = None     # `cac_lan` của các lô khác; None = chưa xét tới Kho sạch


def xet_trung(cn, dung, lo: str, traloi: dict | None, thumuc, truoc: dict | None = None) -> Trung:
    """Tìm số giống hết mà khác ngày, giữa các bảng của tệp rồi với Kho sạch (QĐ925). `dung(bỏ)` = dựng `_Xem` khi đã bỏ các [phần, shop, ngày] đó.
    `truoc` = lần ghi đang có của lô: ghi xong thì Kho sạch đã khác lúc hỏi, câu cũ không dựng lại được nữa, nên theo đúng phần đã lưu; cặp ngày mà tệp cũ
    đã loại bỏ, đã đổi số, hoặc tệp ghi sau đã trả lời ngược lại thì câu đó hết dùng. Ngày mà lô này đang giữ đúng số đó trong báo cáo thì ghi lại không thêm
    gì, không hỏi; số đã rời báo cáo hoặc do lô khác giữ thì ghi lại cũng phải hỏi."""
    x, hoi, da, bo, nho = dung(()), [], [], set(), {}
    if any(q["ma"] not in SAU_TRUNG for q in x.kq["cau"]):
        return Trung(x, hoi, da, nho)

    def tra(q: dict) -> str | None:
        t = (traloi or {}).get(q["id"])
        if t and t["dau"] == q["dau"]:
            da.append(q | {"traloi": {"chon": t["chon"], "them": None}})
            return t["chon"]
        hoi.append(q)
        return None
    o = lambda ds, phan=None: {(k["i"], h.shop, h.ngay) for h in ds for k, _ in h.nguon if phan in (None, k["i"])}
    bang = {k["i"]: k for k in x.goc["khoi"]}
    phan = sorted({k["i"] for k, _ in x.co}, key=tukiem._Kiem._thu_bang)        # hàng ngoài bảng mang mã chữ, đứng sau các bảng
    day = {i: _day_tep(x, i) for i in phan} if len(phan) > 1 else {}
    for n, i in enumerate(day):
        for j in list(day)[n + 1:]:
            doan = [ds for s in sorted(day[i]) for ds in _doan([h for h in day[i][s] if (i, s, h.ngay) not in bo], [h for h in day[j].get(s, ()) if (j, s, h.ngay) not in bo])]
            if not doan:
                continue
            q = _cau_trung(x, f"bang:{i}:{j}", "bang", doan, (f"bang:{i}", f"bang:{j}", "ghi"), ca_tep=False,
                           bang=[{"ma": f"bang:{n}", "trang": bang[n]["trang"], "vung": bang[n]["vung"]} | ({"cot": y} if (y := bang[n].get("khoang_cot")) else {}) for n in (i, j)])
            chon = tra(q)
            if chon in (f"bang:{i}", f"bang:{j}"):          # mã là bảng được LẤY, như chữ ở nút: bỏ các ngày đó ở bảng kia
                n = chon == f"bang:{i}"
                bo |= o([y[n] for ds in doan for y in ds], (i, j)[n])
    if hoi:
        return Trung(dung(bo) if bo else x, hoi, da, nho)
    bo_bang, x_het = set(bo), dung(bo) if bo else x
    x, ca, ca_go = x_het, _day_tep(x_het), _day_tep(x_het, go=True)          # cả dãy số của tệp, kể cả các ngày không vào báo cáo: chỉ còn vài ngày thì vẫn nhận ra số trùng (QĐ937)
    if not ca:
        return Trung(x, hoi, da, nho)
    con = cac_lan(cn, thumuc, lo)
    lan, thu, cua, dong = {i: _so_lan(y) for i, y in con}, {i: y["thu"] for i, y in con}, _cua_lo(cn, lo)[0], doc_kho(cn, set(ca))
    so_ca = {(s, h.ngay): h.gt for s, ds in ca.items() for h in ds}
    goc = {s: {h.ngay: y for h in ds if (y := {f: so_ca[s, h.ngay].get(f, (t, None)) for f, (t, v) in h.gt.items() if so_ca[s, h.ngay].get(f) != (t, v)})} for s, ds in ca_go.items()}

    _luc_tra = lambda i: cu_ghi[i].get("tra", truoc["thu"])
    _chon_ghi = lambda i: (((truoc.get("tl") or {}).get("tl_cu") or {}).get(i) or {}).get("chon")

    def con_dung(i: str, k: list) -> bool:
        """Câu đã ghi cho cặp ngày này còn đúng: tệp cũ còn hiệu lực, 02 ngày vẫn cùng số, tệp cũ không ghi lại sau đó với câu trả lời ngược lại; ngày mà
        câu đó bảo thua chưa được ghi lại vào báo cáo."""
        _, s, n, m, j = k
        if j not in lan or not _cung_so(so_ca.get((s, n)), lan[j].day(s).get(m)):
            return False
        luc, chon = _luc_tra(i), _chon_ghi(i)
        if chon == "thay" and lan[j].da_ghi(s, m, luc) or chon == "bo" and _so_lan(truoc | {"so": truoc.get("so") or {}}).da_ghi(s, n, luc):
            return False
        sau = lan[j].cap.get((s, m, n, lo)) if lan[j].luc((s, m, n, lo)) > luc else None
        return sau is None or {"thay": "bo", "bo": "thay"}.get(sau, sau) == chon

    def ngoai_bc(ds=None) -> tuple[set, Xep]:
        """Các (shop, ngày) của tệp này không vào báo cáo; `ds` = chỉ xét trong các ngày này."""
        chia = lambda ngoai, ben: {s: {h.ngay: h.gt for h in y if ((s, h.ngay) in ngoai) == ben} for s, y in ca_go.items()}
        tinh = lambda ngoai: xep_lo(cn, con, lo, _SoTep(chia(ngoai, False), chia(ngoai, True), goc, cap_trung(nho, traloi), thu_tra=_thu_tra(nho)), set(ca))
        kq = tinh(set())
        ngoai = {(s, n) for i, s, n in kq.ra if i == lo and (ds is None or (s, n) in ds)}
        return ngoai, tinh(ngoai) if ngoai else kq
    bo_ngay = lambda ngoai: dung(bo_bang | {(k["i"], s, h.ngay) for s, ds in ca.items() for h in ds if (s, h.ngay) in ngoai for k, _ in h.nguon}) if ngoai else x_het
    cu_ghi, biet = (truoc or {}).get("trung") or {}, set()                 # biet = các cặp ngày đã trả lời ở lần ghi trước, kèm lô giữ số cũ lúc đó
    for i, y in cu_ghi.items():
        if khop := [k for k in y["khop"] if con_dung(i, k)]:
            biet |= {tuple(k[1:]) for k in khop}
            if chon := tra(y["cau"]):
                nho[i] = {"cau": y["cau"], "khop": khop} | ({"tra": _luc_tra(i)} if chon == _chon_ghi(i) else {})          # ghi lại mà không đổi câu này: vẫn là câu trả lời của lần ghi trước
    ngoai, xep = ngoai_bc({k[:2] for k, c in cap_trung(nho, traloi).items() if c == "bo"})
    x = bo_ngay(ngoai)
    if hoi:
        return Trung(x, hoi, da, nho)
    tep = _day_tep(x)
    con_ngay = {(s, h.ngay) for s, ds in tep.items() for h in ds}
    if tep:
        moc = [date.fromisoformat(h.ngay) for ds in tep.values() for h in ds]
        tu, den = (min(moc) - timedelta(days=CUNG_NGAY)).isoformat(), (max(moc) + timedelta(days=CUNG_NGAY)).isoformat()
        roi = _dong_roi(dong, con, xep)
        dong_gan = [c for c in dong if tu <= c.ngay <= den]
        kho_dong = [c for c in dong_gan if (c.con or c.id in cua) and c.lo != lo and c.id not in roi]
        kho = _day_kho(kho_dong)
        giu = {(s, h.ngay): h for s, ds in _day_kho([c for c in dong_gan if c.con and c.lo == lo]).items() for h in ds}
        cua_tep = {}            # {id danh sách dòng: lô} hàng cũ lấy thẳng từ tệp: có ngày trong báo cáo chỉ còn số quảng cáo của tệp đó
        lo_cua = lambda b: next((c.lo for f in ("gmv", "so_don") for c in b.nguon if c.truong == f), None) or cua_tep.get(id(b.nguon))
        can_hoi = lambda a, b: (a.shop, a.ngay, b.ngay, lo_cua(b)) not in biet and not ((h := giu.get((a.shop, a.ngay))) and a.giong(h))
        chi_con = lambda s, ds: [(a, b) for a, b in ds if (s, a.ngay) in con_ngay]
        doan = [ds for s in sorted(tep) for ds in (chi_con(s, y) for y in _doan(ca[s], kho.get(s, []))) if any(can_hoi(*y) for y in ds)]
        dang = {(s, h.ngay): h for s, ds in kho.items() for h in ds}
        la_moi = lambda s: [h._replace(cot=set()) if (y := dang.get((s, h.ngay))) and h.giong(y) else h for h in ca[s]]        # nạp lại đúng ngày: không xét
        co_cap, de = {(a.shop, a.ngay, b.ngay) for ds in doan for a, b in ds}, []          # de = ngày của đoạn trùng mà tệp khác đã ghi số mới đè đúng ngày cũ
        # so thẳng tệp với từng tệp còn hiệu lực: tệp cũ giống hết nhưng chỉ còn vài ngày trong báo cáo (QĐ925, QĐ937). Gộp vào cùng 01 câu, chỉ xét các ngày số cũ còn trong báo cáo
        for i, _ in reversed(con):
            for s in sorted(tep):
                song = defaultdict(list)
                for c in kho_dong:
                    if c.lo == i and c.shop == s:
                        song[c.ngay].append(c)
                if song:
                    cua_tep |= {id(ds): i for ds in song.values()}
                    for ds in _doan(la_moi(s), _day_so(lan[i].day(s))):
                        ca_doan = chi_con(s, ds)
                        ds = [(a, b._replace(shop=s, nguon=song[b.ngay])) for a, b in ca_doan if b.ngay in song and (s, a.ngay, b.ngay) not in co_cap]
                        if ds and any(can_hoi(*y) for y in ds):
                            doan.append(ds)
                            co_cap |= {(s, a.ngay, b.ngay) for a, b in ds}
                        if any((s, a.ngay, b.ngay) in co_cap for a, b in ca_doan):
                            de += [(i, a, b._replace(shop=s, nguon=[])) for a, b in ca_doan if b.ngay not in song and (s, b.ngay) in dang]
        for i, a, b in de:          # vẫn là số của tệp cũ: câu và nút Bỏ gồm cả ngày đó (QĐ926), chỉ không còn dòng cũ nào để bỏ
            if all((a.shop, a.ngay) != k[:2] for k in co_cap):
                cua_tep[id(b.nguon)] = i
                co_cap.add((a.shop, a.ngay, b.ngay))
                if ds := next((ds for ds in doan if ds[0][0].shop == a.shop and ds[0][0].ngay < a.ngay < ds[-1][0].ngay), None):
                    ds.append((a, b))
                    ds.sort(key=lambda y: y[0].ngay)
                else:
                    doan.append([(a, b)])
        if doan:
            doan.sort(key=lambda ds: (ds[0][0].shop, ds[0][0].ngay))
            # số cũ nằm sai ngày: ở mọi ngày đã khớp, chỉ số nào tệp mới không ghi vào thì rời báo cáo; số nạp từ lô khác với dòng doanh số thì giữ
            co, cu = {(s, h.ngay, f) for s, ds in tep.items() for h in ds for f in h.gt}, {}
            cua_lo = lambda h: {c.lo for c in h.nguon if c.truong in ("gmv", "so_don")} | {cua_tep.get(id(h.nguon))} - {None}
            for _, h in (y for ds in doan for y in ds):
                cu |= {c.id: c for c in h.nguon if c.lo in cua_lo(h) and (c.shop, c.ngay, c.truong) not in co}
            khop = [[p, a.shop, a.ngay, b.ngay, i] for ds in doan for a, b in ds for p in {k["i"]: 0 for k, _ in a.nguon} for i in sorted(cua_lo(b))]
            lo_cu = {c.lo for ds in doan for _, h in ds for c in h.nguon if c.lo and (c.truong == "gmv" or id(h.nguon) in cua_tep)}
            vt = vi_tri(lo_cu, thumuc)
            q = _cau_trung(x, _ma_kho(cu_ghi), "kho", doan, ("bo", "thay", "ghi"), list(cu.values()),
                           ca_tep=not _con_hang(x, {tuple(k[:3]) for k in khop}), tep_cu=sorted({y[0]["ten"] for y in vt.values() if y}))
            if not tra(q):
                return Trung(x, hoi, da, nho)
            nho[q["id"]] = {"cau": q, "khop": khop}
    ngoai, xep = ngoai_bc()
    x = bo_ngay(ngoai)
    cap = [(s, n, m) for (s, n, m, _), c in cap_trung(nho, traloi).items() if c != "thay"] + [(s, n, m) for y in lan.values() for (s, m, n, j) in y.cap if j == lo and (s, n) in ngoai]
    du = {s: y for s, ds in ca_go.items() if (y := {h.ngay: {f: list(v) for f, v in h.gt.items()} for h in ds if (s, h.ngay) in ngoai})}
    return Trung(x, hoi, da, nho, {(s, n) for s, *ds in cap for n in ds} | ngoai, du, x_het if ngoai else None, goc, con)


def _con_hang(x, khop: set) -> bool:
    """Ngoài các ngày đã khớp, tệp còn hàng số liệu nào khác không, kể cả hàng để chờ, hàng có ô lỗi, bảng loại khác: còn thì không bỏ cả tệp."""
    return bool(x.kq["cho"]) or any((k["i"], d.get("shop_ma"), tukiem._Kiem.ngay(d)) not in khop for k, d in x.co) \
        or any(k["khuon"] not in (LOAI_DICH, *cachtach.KHUON_KHAC) and k["so_dong"] for k in x.goc["khoi"])


# ------------------------------------------------------------------ tổng tháng, tổng tuần với số từng ngày
def _ngay_nhan(cn, lo, thumuc) -> dict[str, str]:
    """Ngày nhận tệp của các lô."""
    return {i: muigio.ngay_cua(luc, thumuc) for i, luc in cn.execute("SELECT id, tao_luc FROM lonap WHERE id IN (SELECT value FROM json_each(?))", (_ds({x for x in lo if x}),)) if luc}


def _dong_nguon(ds: list[Cu], nhan: dict) -> list:
    from maychu.hethong.nguonso import Dong          # `nguonso` dùng lại mô đun này
    return [Dong(c.shop, None if (t := docgia.la_tong(c.ngay)) else c.ngay, c.ngay if t else c.ngay[:7], c.truong, c.tien, c.so, c.lo, nhan.get(c.lo)) for c in ds if c.so is not None]


def tong_du(cn, x, lo: str, hom_nay: str, thumuc) -> list[list]:
    """Các tổng tháng, tổng tuần của tệp mà Kho sạch đã đủ mọi ngày và chưa giữ dòng tổng nào: chỉ để so, không ghi → [[shop, kỳ, là quảng cáo]]. Đã có dòng
    tổng thì vẫn ghi tiếp vào dòng đó, để số và ngày nhận tệp không cũ."""
    from maychu.hethong import nguonso
    tep = {}
    for _, d in x.nhan:
        if d.get("shop_ma") and (n := _ky(d)) and docgia.la_tong(n):
            for f in (*BAN_HANG, *QC):
                if (v := _gt(d, f)) is not None:
                    t = d.get("tien_ma") if f in TIEN or _la_qc(f) else None
                    tep[d["shop_ma"], n, f] = Cu("", "", d["shop_ma"], n, f, t, tien(v, t)["so"] if t else int((v * 100).to_integral_value()), lo, True, None)
    if not tep:
        return []
    kho = [c for c in doc_kho(cn, {k[0] for k in tep}) if c.con and (c.lo != lo or docgia.la_tong(c.ngay))]        # số ngày do chính lô này ghi sẽ rời báo cáo khi ghi lại
    co = {(c.shop, c.ngay, _la_qc(c.truong)) for c in kho if docgia.la_tong(c.ngay)}
    dong = _dong_nguon([*(c for c in kho if not docgia.la_tong(c.ngay)), *tep.values()], _ngay_nhan(cn, {lo}, thumuc))
    ra = []
    for ky in sorted({n for _, n, _ in tep}):
        ra += [[s, ky, nhom == "qc"] for (s, nhom), y in sorted(nguonso.chon(ky, dong, hom_nay).items()) if y["du"] and (s, ky, nhom == "qc") not in co]
    return ra


def _tuan_lech(cn, ds: list[Cu], lo: str, khoang: dict, thumuc) -> bool:
    """Dòng tổng tuần nào trong `ds` lấy từ tuần của tệp không phải thứ Hai tới Chủ nhật (QĐ929)."""
    ds = [c for c in ds if "W" in c.ngay]
    vt = vi_tri({c.lo for c in ds if c.lo and c.lo != lo}, thumuc) if ds else {}
    lan = {lo: khoang} | {i: (_dung_lan(cn, vt, i) or {}).get("khoang") or {} for i in vt}
    return any(lan.get(c.lo, {}).get(c.shop, {}).get(c.ngay) for c in ds)


def _doi_nguon(cn, truoc: list[Cu], sau: list[Cu], hom_nay: str, thumuc, lo: str, cham: set, bo: bool = False, khoang: dict | None = None) -> list[dict]:
    """Báo cáo tháng, tuần đổi ra sao khi các dòng `truoc` thành `sau`: chỉ xét kỳ có dòng tổng và có dòng bị đụng (`cham`) →
    [{shop, ky, nhom, truoc, sau: [{tien, so}] | None, nguon_cu, nguon: "ngay" | "tong", co, phaico, lech, nap, them}], `co` = số ngày thật sự có số; `them` = số ngày sau `nap` cộng thêm vào tổng. Kỳ không đổi số, không đổi nguồn, không lệch thì
    không nêu; kỳ chưa có số nào thì cũng không, trừ khi đang loại bỏ lô (`bo`). `khoang` = `khoang_tep` của lô này: tổng của tuần lệch thì không báo lệch."""
    from maychu.hethong import nguonso
    ky = {(c.shop, c.ngay) for c in (*truoc, *sau) if docgia.la_tong(c.ngay)}
    if not ky:
        return []
    nhan = _ngay_nhan(cn, {lo} | {c.lo for c in (*truoc, *sau) if docgia.la_tong(c.ngay)}, thumuc)
    ngay = defaultdict(set)
    for s, n, qc in cham:
        ngay[s, "qc" if qc else "ban"].add(docgia.khoang(n) if not docgia.la_tong(n) else n)
    dong = [_dong_nguon([c for c in ds if (c.shop, c.ngay) in ky or not docgia.la_tong(c.ngay)], nhan) for ds in (truoc, sau)]
    ra = []
    for k in sorted({n for _, n in ky}):
        (tu, den), (a, b) = docgia.khoang(k), (nguonso.chon(k, ds, hom_nay) for ds in dong)
        for khoa in sorted({*a, *b}):
            if (khoa[0], k) not in ky or not any(n == k or not isinstance(n, str) and tu <= n[0] <= den for n in ngay[khoa]):
                continue
            x, y = ((o.get(khoa) or {"nguon": None, "so": {}, "co": 0, "phaico": 0, "lech": None, "nap": None, "them": {}}) for o in (a, b))
            if y["lech"] and _tuan_lech(cn, [c for c in sau if (c.shop, c.ngay, _la_qc(c.truong)) == (khoa[0], k, khoa[1] == "qc")], lo, khoang or {}, thumuc):
                y = y | {"lech": None}
            so = [nguonso.so_dai_dien(o["so"], khoa[1]) for o in (x, y)]
            if (so[0] != so[1] or x["nguon"] != y["nguon"]) and (x["nguon"] or bo) or y["lech"] and not bo:
                ra.append({"shop": khoa[0], "ky": k, "nhom": khoa[1], "truoc": so[0], "sau": so[1], "nguon_cu": x["nguon"], "nguon": y["nguon"],
                           "co": len({c.ngay for c in sau if c.shop == khoa[0] and c.so is not None and len(c.ngay) == 10 and tu <= c.ngay <= den and _la_qc(c.truong) == (khoa[1] == "qc")}),
                           "phaico": y["phaico"] or x["phaico"], "lech": y["lech"], "nap": y["nap"], "them": len(y["them"]), "co_cu": x.get("co_ngay", 0), "them_cu": len(x["them"])})
    return ra


# ------------------------------------------------------------------ so với số đang ghi
class SoSanh:
    """So số của tệp với Kho sạch tại đúng lúc này. Cùng 01 phép tính cho màn xem trước và cho giao dịch ghi."""

    def __init__(self, cn, x, lo: str, ten: str, nguon: str | None, traloi: dict | None, thumuc, trung: Trung, truoc: dict | None = None):
        """`truoc` = `doctep.lan_truoc`: chỉ ghi các ô có số khác lần đó và các ô vừa gõ, ô nào tệp ghi sau đang giữ thì để nguyên (QĐ956). None = lần ghi
        đầu, hoặc chủ động ghi lại cả tệp: lấy số của tệp này (QĐ54, QĐ988)."""
        self.lo, self.traloi, self.shop = lo, traloi or {}, x.shop
        self.so_truoc, self.o_go, self.giu_nay = (truoc or {}).get("so") or {}, (truoc or {}).get("o_go") or set(), []          # giu_nay: (khóa, dòng đang có, loại tiền, số trong tệp)
        self.tep, self.khop = so_tep(x), trung.khop
        self.cua, shop_lo = _cua_lo(cn, lo)          # lần ghi trước của chính lô này đã bỏ các dòng này: hỏi lại, xét lại như chưa bỏ
        co_shop = {s for s, _ in self.tep}
        self.kho = kho = doc_kho(cn, co_shop | shop_lo)
        self.cu: dict[tuple, Cu] = {}
        for c in sorted(kho, key=lambda c: c.con):
            self.cu[c.shop, c.ngay, c.truong] = c            # có 02 dòng (dữ liệu cũ) thì lấy dòng còn tính
        self._tinh_trung(cn, thumuc, co_shop | shop_lo, trung)
        self.lo_sau = {i for i, y in self.con if y["thu"] > truoc["thu"]} if truoc and "thu" in truoc else set()          # các tệp ghi sau lần ghi trước của lô này
        self.roi = lambda c: c.id in self.roi_trung          # số lần trước ghi nhầm ngày, người nạp chọn bỏ
        self.viec: list[tuple] = []          # (cách, khóa, dòng cũ, loại tiền, số): moi · doi · giu · giu_sua · lay_nguon
        self.bo_kieu: list[Cu] = []          # quảng cáo đổi kiểu ghi
        self.kieu_cu: list[Cu] = []          # quảng cáo kiểu khác, đã rời báo cáo từ trước
        self.xung: list[tuple] = []          # (dòng cũ, loại tiền, số trong tệp)
        self.o_trong: list[Cu] = []
        self.mat: list[Cu] = []
        self.ngoai = 0
        for (shop, ngay), o in sorted(self.tep.items()):
            self._xet(shop, ngay, o)
        kieu = {c.id for c in (*self.bo_kieu, *self.kieu_cu)}
        # dòng chính lô này đã ghi mà câu trả lời nay không lấy nữa
        self.bo_lo = [c for c in kho if c.lo == lo and self._con(c) and c.id not in kieu and c.truong not in self.tep.get((c.shop, c.ngay), {}).get("gt", ())]
        # trong đó, số từng ngày nay là tổng của cả kỳ (hoặc ngược lại): không mất đi, khối theo tháng, theo tuần đã nêu (QĐ941)
        self.doi_ky = {c.id for c in self.bo_lo if any(s == c.shop and docgia.loai_ky(n) != docgia.loai_ky(c.ngay) and any(f == c.truong or _la_qc(f) and _la_qc(c.truong) for f in o["gt"])
                                                       and docgia.khoang(n)[0] <= docgia.khoang(c.ngay)[1] and docgia.khoang(n)[1] >= docgia.khoang(c.ngay)[0] for (s, n), o in self.tep.items())}
        self.thay = [c for c in kho if self.roi(c) and self._con(c) and c.id not in kieu and c.truong not in self.tep.get((c.shop, c.ngay), {}).get("gt", ())]
        self._khong_con([c for c in kho if self._con(c) and c.shop in co_shop and not self.roi(c)], ten, nguon, cn, thumuc)
        self.cau = [q for q in (self._cau("dong_mat", self.mat), self._cau("o_trong", self.o_trong)) if q]
        self.chon = {q["dulieu"]["ly"]: (self._tra(q) or {}).get("chon") for q in self.cau}
        self._tra_lai(kieu)
        roi = kieu | {c.id for c in (*self.bo_lo, *self.bo())}
        con = [c for c in kho if c.con and c.id not in roi]
        self.chuyen = self._mot_kieu(con)
        self.tra_lai += [Cu(f"ve:{i}:{s}:{n}:{f}", "", s, n, f, t, so, i, False, None) for i, _, s, n, f, (t, so), _ in self.o_ve]          # chỉ để tính, để hiện; ghi bằng `_ghi_ve`
        co = {(c.shop, c.ngay, _la_qc(c.truong)) for c in (*con, *self.tra_lai)} | {(s, n, _la_qc(f)) for (s, n), o in self.tep.items() for f in o["gt"]}
        self.co_ban = {(s, n) for s, n, qc in co if not qc}
        self.thang = _doi_nguon(cn, [c for c in kho if c.con], self._sau(con), muigio.hom_nay(thumuc), thumuc, lo, self._cham(), khoang=khoang_tep(x))
        self.doi_tong = self._tong_du(x, [c for c in kho if c.con])
        self.trong = _lo_khac(cn, lo, {(c.shop, c.ngay, _la_qc(c.truong)) for c in self.bo_lo} - co, thumuc) if self.bo_lo else {}
        self._bi_de(cn, co, thumuc)
        for q in self.cau:
            if any(c.truong == "gmv" for c in (self.mat if q["ly"] == "dong_mat" else self.o_trong)):
                self._kem_gmv(q)

    def _bi_de(self, cn, co: set, thumuc) -> None:
        """Dòng rời báo cáo theo câu trả lời, mà trước đó đã đè số của tệp khác: ngày đó trống thì cũng nêu tệp còn số để ghi lại (KT-0129-201). Không nêu tệp có
        chính số đang rời, tệp đã thua vì trùng số."""
        roi, so = [c for c in self.bo() if c.con or self.roi_trung.get(c.id) == self.lo or c.id in self.cua], defaultdict(dict)
        for c in roi:
            so[c.shop, c.ngay][c.truong] = c.tien, c.so
        for i, (x, ds) in _lo_khac(cn, self.lo, {(c.shop, c.ngay, _la_qc(c.truong)) for c in roi} - co, thumuc).items():
            ds = [(s, n, qc) for s, n, qc in ds if (i, s, n) not in self.xep.ra and not any((c.lo, c.shop, c.ngay) == (i, s, n) for c in roi)
                  and (qc or not _cung_so(((x.get("so") or {}).get(s) or {}).get(n), so[s, n]))]
            if ds:
                self.trong[i] = x, list(dict.fromkeys([*self.trong.get(i, (x, []))[1], *ds]))

    def _kem_gmv(self, q: dict) -> None:
        """Mỗi cách trả lời kèm tổng GMV sau khi ghi theo cách đó, đúng số ở cột "Sau" của phần so với số đã ghi (QĐ921)."""
        nay = self.chon[q["ly"]]
        for x in q["chon"]:
            self.chon[q["ly"]] = x["ma"]
            x["ketqua"] = [{"tien": t, "so": _hien(f, so)} for (f, t), so in sorted(self._tong()[1].items(), key=str) if f == "gmv"] or None
        self.chon[q["ly"]] = nay

    def _sau(self, con: list[Cu]) -> list[Cu]:
        """Các dòng còn tính nếu ghi bây giờ. `con` = dòng cũ không rời báo cáo."""
        ra = {(c.shop, c.ngay, c.truong): c for c in (*con, *self.tra_lai)}
        for cach, k, c, t, so in self.viec:
            ra[k] = Cu("", "", *k, *((c.tien, c.so) if cach == "giu_sua" else (t, so)), self.lo, True, None)
        return list(ra.values())

    def _tong_du(self, x, kho: list[Cu]) -> list[dict]:
        """Tổng tháng, tổng tuần của tệp không ghi vì Kho sạch đã đủ ngày: tổng trong tệp và tổng các ngày đang có."""
        ra = []
        for y in (y for y in x.kq["doi_tong"] if not y["trong_tep"]):
            (tu, den), qc = docgia.khoang(y["ky"]), y["qc"]
            ds = [c for c in kho if c.shop == y["shop"] and c.so is not None and not docgia.la_tong(c.ngay) and tu <= c.ngay <= den and _la_qc(c.truong) == qc]
            f = None if qc else next((f for f in ("gmv", "so_don") if y["so"].get(f) is not None and any(c.truong == f for c in ds)), None)
            if not ds or not qc and f is None:
                continue
            la_tien, ds = qc or f == "gmv", [c for c in ds if qc or c.truong == f]
            tep = sum(v for g, v in y["so"].items() if g in (QC[:2] if any(g in y["so"] for g in QC[:2]) else QC)) if qc else y["so"][f]
            t = tien(tep, y["tien"]) if la_tien else {"tien": None, "so": int(tep)}
            cung = {c.tien for c in ds} == {y["tien"]} or not la_tien
            co = sum(c.so for c in ds) if la_tien else sum(c.so for c in ds) // 100
            ra.append({"shop": y["shop"], "ten": self._ten(y["shop"]), "ky": y["ky"], "nhom": "qc" if qc else "ban", "so_ngay": len({c.ngay for c in ds}), "tep": t,
                       "ngay": {"tien": t["tien"], "so": co} if cung else None,
                       "lech": not cung or not y["khoang"] and abs(t["so"] - co) > (CO * 10 ** docgia.SO_LE.get(t["tien"], 2) if la_tien else CO)} | khoang_ra(y["khoang"]))
        return ra

    def _cham(self) -> set[tuple]:
        """{(shop, kỳ dòng, là quảng cáo)} mà lần ghi này đụng tới."""
        return {(s, n, _la_qc(f)) for (s, n), o in self.tep.items() for f in o["gt"]} | {(c.shop, c.ngay, _la_qc(c.truong)) for c in (*self.bo_kieu, *self.bo_lo, *self.bo(), *self.tra_lai)}

    def _tinh_trung(self, cn, thumuc, shop: set, trung: Trung) -> None:
        """Dòng nào rời báo cáo, ngày nào trở lại vì trùng số, tính từ các tệp còn hiệu lực kể cả tệp này (QĐ937) → `roi_trung` = {mã dòng: lô giữ số đó},
        `dau_trung` = dấu đang có, `con`, `ve` = các ngày từng không ghi nay phải ghi, `o_ve` = các ô của chúng."""
        self.tep_o = tep = {(s, n, f) for (s, n), o in self.tep.items() for f in o["gt"]}
        so = defaultdict(dict)
        for (s, n), o in self.tep.items():
            if o["gt"]:
                so[s][n] = o["gt"]
        con = cac_lan(cn, thumuc, self.lo) if trung.con is None else trung.con
        self.xep = xep = xep_lo(cn, con, self.lo, _SoTep(so, trung.du, trung.goc, cap_trung(trung.nho, self.traloi), thu_tra=_thu_tra(trung.nho)), shop)
        ve = _tu_ve(con, xep, shop)
        self.con = con = _them_cac_ve(con, ve)
        self.dau_trung = _dau_trung(cn, {c.id for c in self.kho})
        ra = _dong_roi(self.kho, con, xep)
        self.roi_trung = {c.id: ra[c.id] for c in self.kho if c.id in ra and (c.shop, c.ngay, c.truong) not in tep}
        self.thua = {*ra} - {*self.roi_trung}          # tệp này ghi vào đúng ô của dòng rời vì trùng số: lấy số tệp này, không giữ dòng đó
        qc = {(s, n): f == QC[2] for s, n, f in tep if _la_qc(f)}
        self.o_ve = [y for y in _o_ve(self.kho, con, ve, self.lo, _lo_bo(cn)) if y[2:5] not in tep and not (_la_qc(y[4]) and qc.get(y[2:4], y[4] == QC[2]) != (y[4] == QC[2]))] if ve else []
        self.ve = {i: o for i in ve if (o := {(y[2], y[3]) for y in self.o_ve if y[0] == i})}

    def _tra_lai(self, kieu: set) -> None:
        """Dòng cũ trở lại báo cáo: hết trùng số, hoặc lần ghi trước của chính lô này đã bỏ mà nay không bỏ nữa."""
        o_cua, so = lambda c: (c.shop, c.ngay, c.truong), {i: x["so"] for i, x in self.con}
        ghi = lambda c: c.truong in so.get(c.lo, {}).get(c.shop, {}).get(c.ngay, ())          # ô mà lô của dòng nay vẫn ghi
        roi, dau = kieu | {c.id for c in (*self.bo_lo, *self.bo())}, self.dau_trung
        self.tra_lai = [c for c in self.kho if c.id not in self.roi_trung and c.id not in kieu and o_cua(c) not in self.tep_o and (
            ghi(c) if c.id in dau else c.id in self.cua and c.id not in roi and (c.lo not in so or ghi(c)))]
        self.thay = [c for c in self.kho if c.id in self.roi_trung and (self._con(c) or c.id in dau) and c.id not in kieu]

    def _mot_kieu(self, con: list[Cu]) -> list[tuple]:
        """Dòng quảng cáo sắp trả lại mà ngày đó đang có kiểu ghi khác: không trả lại, chuyển sang do lô đang giữ kiểu kia bỏ → [(dòng, lô đó)]."""
        dang = {(c.shop, c.ngay): c for c in sorted((c for c in self.tra_lai if _la_qc(c.truong)), key=lambda c: c.lo or "")}        # trả lại cả 02 kiểu: lấy lô sau
        dang |= {(c.shop, c.ngay): c for c in con if _la_qc(c.truong)}
        ra = [(c, d.lo) for c in self.tra_lai if _la_qc(c.truong) and (d := dang[c.shop, c.ngay]) and (d.truong == QC[2]) != (c.truong == QC[2])]
        self.tra_lai = [c for c in self.tra_lai if c.id not in {x.id for x, _ in ra}]
        return ra

    def _cua_sau(self, c: Cu) -> bool:
        """Dòng do tệp ghi sau đang giữ, mà lần này chỉ ghi phần vừa trả lời: không hỏi, không đổi."""
        return c.con and c.lo in self.lo_sau

    def _con(self, c: Cu) -> bool:
        return c.con or c.id in self.cua

    def _vua_go(self, o: dict, f: str) -> bool:
        """Ô người nạp gõ số hoặc chọn lấy số trong tệp từ sau lần ghi trước: luôn ghi, dù bằng số lần đó."""
        return any((z[:3], z[3]) in self.o_go for _, ds in o["go"].get(f, ()) for z in ds) or any((z, g) in self.o_go for z in o["lay_tep"].get(f, ()) for g in (f, "*"))

    def _xet(self, shop: str, ngay: str, o: dict) -> None:
        for f, (t, so) in o["gt"].items():
            c = self.cu.get((shop, ngay, f))
            if c and c.id not in self.thua and (c.lo != self.lo if c.con else c.id not in self.dau_trung) and self.so_truoc.get(shop, {}).get(ngay, {}).get(f) == [t, so] and not self._vua_go(o, f):
                self.giu_nay.append(((shop, ngay, f), c, t, so))
                continue
            if c is None:
                cach = "moi"
            elif f in o["go"]:             # số người nạp vừa gõ ở lô này thắng số sửa tay của lô khác
                cach = "moi" if not c.con else "giu" if (c.tien, c.so) == (t, so) else "doi"
            elif c.sua and f in o["lay_tep"]:          # người nạp gõ "lấy số trong tệp": bỏ số sửa tay (QĐ1003)
                cach = "moi" if not c.con else "lay_nguon" if (c.tien, c.so) == (t, so) else "doi"
            elif c.sua and c.sua[2] != self.lo:
                cach = "giu_sua" if (c.tien, c.sua[1]) == (t, so) else "lay_nguon" if (c.tien, c.so) == (t, so) else "xung"
            else:
                cach = "moi" if not c.con else ("lay_nguon" if c.sua else "giu") if (c.tien, c.so) == (t, so) else "doi"      # số gõ ở chính lô này: theo câu trả lời hiện tại
            if cach == "xung":
                self.xung.append((c, t, so))
                cach = "giu_sua"
            self.viec.append((cach, (shop, ngay, f), c, t, so))
        co = {f for f in o["gt"] if _la_qc(f)} - {k[2] for k, *_ in self.giu_nay if k[:2] == (shop, ngay)}
        for f in (*BAN_HANG, *QC):
            c = self.cu.get((shop, ngay, f))
            if not c or f in o["gt"]:
                continue
            if _la_qc(f) and co and (f == QC[2]) != (QC[2] in co):
                (self.bo_kieu if c.con else self.kieu_cu).append(c)
            elif c.lo != self.lo and self._con(c) and not self._cua_sau(c) and not self.roi(c) and f in o["o_trong"] and c.so is not None and not (c.sua and c.sua[1] is None):       # người nạp đã điền cho ô trống: vẫn trống thì giữ
                self.o_trong.append(c)

    def _khong_con(self, kho: list[Cu], ten: str, nguon: str | None, cn, thumuc) -> None:
        """Dòng cũ của các shop trong tệp mà tệp này không có ngày đó. Chỉ hỏi khi lô giữ dòng đó không khác nguồn và có chung shop + ngày với tệp này:
        các dòng trong khoảng ngày của tệp. Tệp cùng tên mà không chung ngày nào (cả tệp đổi ngày) thì hỏi mọi dòng của lô đó. Dòng ngày, tổng tuần, tổng
        tháng xét riêng từng loại."""
        theo = defaultdict(list)
        for n in sorted({n for _, n in self.tep}):
            theo[docgia.loai_ky(n)].append(n)
        ngay = theo["ngay"]
        nhom = {_la_qc(f) for o in self.tep.values() for f in (*o["gt"], *o["o_trong"])}
        con = [c for c in kho if c.lo != self.lo and not self._cua_sau(c) and theo.get(docgia.loai_ky(c.ngay)) and (c.shop, c.ngay) not in self.tep and (c.shop, c.ngay) not in self.khop and _la_qc(c.truong) in nhom]
        lo = {c.lo for c in kho if c.lo and c.lo != self.lo}
        vt = vi_tri(lo, thumuc)
        self.truoc = None
        cach = {}
        for i in lo:
            x = _dung_lan(cn, vt, i)
            khac = bool(x) and x["nguon"] in NGUON and nguon in NGUON and x["nguon"] != nguon
            chung = x is None or any(n in x["vt"].get(s, ()) for s, n in self.tep)
            cach[i] = None if khac else "trong" if chung else "het" if x["ten"] == ten else None
            if x and not khac and (self.truoc is None or (x["luc"], i) > (self.truoc["luc"], self.truoc["lo"])):
                den = max((n for s in {s for s, _ in self.tep} for n in x["vt"].get(s, ()) if not docgia.la_tong(n)), default=None)
                self.truoc = {"lo": i, "ten": x["ten"], "luc": x["luc"], "den": den}
        dem = set()
        for c in con:
            cung = theo[docgia.loai_ky(c.ngay)]
            trong = cung[0] <= c.ngay <= cung[-1]
            if cach.get(c.lo) == "het" or cach.get(c.lo) == "trong" and trong:
                self.mat.append(c)
            elif cach.get(c.lo) and not trong:
                dem.add((c.shop, c.ngay))
        self.ngoai = len(dem)
        den = ngay[-1] if ngay else None
        self.cu_hon = {"den_tep": den, "den_truoc": self.truoc["den"]} if self.truoc and self.truoc["den"] and den and den < self.truoc["den"] else None

    # ---- câu hỏi số cũ không còn
    def _cau(self, ly: str, ds: list[Cu]) -> dict | None:
        if not ds:
            return None
        dong = len({(c.shop, c.ngay) for c in ds})
        dau = hashlib.sha256(json.dumps(sorted([c.id, c.tien, c.so] for c in ds)).encode()).hexdigest()[:16]
        mat = ly == "dong_mat"
        sua = sum(bool(c.sua) for c in ds)
        return {"id": f"CH13::{ly}", "ma": "CH13", "ly": ly, "so_dong": dong, "traloi": None, "dau": dau, "chon": [{"ma": m, "goiy": False, "ketqua": None} for m in ("bo", "giu")],
                "dulieu": {"ly": ly, "so_dong_mat": dong if mat else 0, "so_o_trong": 0 if mat else len(ds), "so_o_sua_tay": sua,
                           "dong": [self._hang(c, "khong_con", None) for c in sorted(ds, key=lambda c: (c.ngay, c.shop))[:MAU_BAO]]}}

    def _tra(self, q: dict) -> dict | None:
        """Câu trả lời đã có, chỉ khi vẫn hỏi đúng các dòng đó."""
        t = self.traloi.get(q["id"])
        return t if t and t["dau"] == q["dau"] else None

    @property
    def con_hoi(self) -> list[dict]:
        return [q for q in self.cau if not self._tra(q)]

    def phan_cho(self) -> set[str]:
        """Phần nào của tệp còn câu về số cũ chưa trả lời: theo nơi ghi."""
        cua = {"dong_mat": self.mat, "o_trong": self.o_trong}
        return {"quangcao_tieu" if _la_qc(c.truong) else "chiso_shop" for q in self.con_hoi for c in cua[q["ly"]]}

    def bo(self) -> list[Cu]:
        """Dòng rời báo cáo theo câu trả lời hiện tại."""
        return [*self.thay, *(self.mat if self.chon.get("dong_mat") == "bo" else ()), *(self.o_trong if self.chon.get("o_trong") == "bo" else ())]

    @property
    def con_ghi(self) -> bool:
        """Ghi bây giờ thì Kho sạch có khác không: có số đổi, dòng rời hoặc trở lại báo cáo, hoặc số đang do lô khác giữ."""
        return any(c is None or not c.con or c.lo != self.lo or cach in ("moi", "doi") for cach, _, c, _, _ in self.viec) \
            or any(c.con for c in (*self.bo_kieu, *self.bo_lo, *self.bo())) or bool(self.tra_lai)

    # ---- phần cho màn
    def _hang(self, c: Cu, loai: str, sau) -> dict:
        return {"shop": c.shop, "ten": self._ten(c.shop), "ngay": c.ngay, "loai": loai, "cot": c.truong, "tien": c.tien, "truoc": _hien(c.truong, c.so), "sau": _hien(c.truong, sau)}

    def _ten(self, ma: str) -> str:
        return (self.shop.get(ma) or {}).get("ten") or ""

    def dong(self) -> list[dict]:
        """Mỗi cột đổi 01 hàng: cũ → mới. Đổi loại tiền thì `tien_sau` là loại tiền mới."""
        ra = []
        for cach, (shop, ngay, f), c, t, so in self.viec:
            if cach == "doi" or cach == "moi" and (shop, ngay) in self.co_cu:
                nen = c if c and c.con else Cu("", "", shop, ngay, f, t, None, None, False, None)
                ra.append(self._hang(nen, "doi", so) | ({"tien_sau": t} if nen.tien != t else {}) | ({"sua_tay": True} if f in self.tep[shop, ngay]["go"] else {}))
        ra += [self._hang(c, "doi", None) for c in self.bo_kieu]
        roi, hoi = {c.id for c in self.bo()}, {q["ly"] for q in self.con_hoi}
        for ly, ds in ((None, self.thay), ("dong_mat", self.mat), ("o_trong", self.o_trong)):
            ra += [self._hang(c, "khong_con", None if c.id in roi else c.so) | ({"cho": True} if ly in hoi else {}) for c in ds if c.con]
        ra += [self._hang(c, "khong_con", None) for c in self.bo_lo if c.con and c.id not in self.doi_ky]
        ra += [self._hang(c._replace(so=None), "doi", c.so) for c in self.tra_lai]
        thu = {f: i for i, f in enumerate((*BAN_HANG, *QC))}
        return sorted(ra, key=lambda x: (x["ngay"], x["ten"], x["shop"], thu.get(x["cot"], 99)))

    @property
    def co_cu(self) -> set:
        """Shop + ngày của tệp đang có số trong báo cáo."""
        return {(c.shop, c.ngay) for c in self.cu.values() if c.con and (c.shop, c.ngay) in self.tep}

    def so_sanh(self, trang: int = 1) -> dict | None:
        """Phần `sosanh` của màn, `dong` theo từng trang; lần nạp đầu của các shop này: None."""
        co_cu = self.co_cu
        if not co_cu and not self.thang and not self.mat and not self.ngoai and not self.truoc and not self.bo_lo and not self.tra_lai:
            return None
        dong = self.dong()
        doi = {(x["shop"], x["ngay"]) for x in dong if (x["shop"], x["ngay"]) in self.tep and (x["loai"] == "doi" or x["sau"] is None)}
        moi = {k for k, o in self.tep.items() if o["gt"]} - co_cu
        truoc, sau = self._tong()
        thu = [f for f in (*BAN_HANG, *QC) if f not in KHONG_CONG]
        return {"thang": [x | {"ten": self._ten(x["shop"])} for x in self.thang], "moi": len(moi), "doi": len(doi - moi), "giu": len({k for k, o in self.tep.items() if o["gt"]} & co_cu - doi), "khong_con": len({(c.shop, c.ngay) for c in self.mat if c.con} | {k for c in (*self.thay, *self.bo_lo) if c.con and c.id not in self.doi_ky and not self.tep.get(k := (c.shop, c.ngay), {}).get("gt")}),
                "ngoai_khoang": self.ngoai, "tong": [{"cot": f, "tien": t, "truoc": _hien(f, truoc.get((f, t), 0)), "sau": _hien(f, sau.get((f, t), 0))}
                                                     for f in thu for t in sorted({t for g, t in (*truoc, *sau) if g == f}, key=str)],
                "cu_hon": self.cu_hon, "lan_truoc": self.truoc, "dong": dong[(trang - 1) * DONG_TRANG:trang * DONG_TRANG], "con": len(dong) > trang * DONG_TRANG}

    def _tong(self) -> tuple[dict, dict]:
        """({(trường, loại tiền): tổng đang có}, tổng sau khi ghi) ở các shop, ngày của tệp, theo câu trả lời hiện tại."""
        truoc, sau = defaultdict(int), defaultdict(int)
        het = {c.id: c for c in (*(c for c in self.cu.values() if c.con and (c.shop, c.ngay) in self.tep), *self.thay, *self.mat, *self.bo_lo, *self.tra_lai) if c.so is not None}
        roi, bo_lo = {c.id for c in (*self.bo(), *self.bo_kieu, *self.bo_lo)}, {c.id for c in self.bo_lo}
        thay = {k: (t, so) for cach, k, c, t, so in self.viec if cach != "giu_sua"}
        chong = docgia.tuan_chong({(s, _la_qc(f), n) for s, n, f in (*thay, *((c.shop, c.ngay, c.truong) for c in het.values() if c.id not in bo_lo))})      # tuần nằm trong tháng đã có tổng: không cộng 02 lần
        het = {i: c for i, c in het.items() if (c.shop, _la_qc(c.truong), c.ngay) not in chong}
        for c in het.values():
            truoc[c.truong, c.tien] += c.so if c.con else 0
            if c.id not in roi and (c.shop, c.ngay, c.truong) not in thay:
                sau[c.truong, c.tien] += c.so
        for (s, n, f), (t, so) in thay.items():
            sau[f, t] += so if (s, _la_qc(f), n) not in chong else 0
        for cach, k, c, t, so in self.viec:
            if cach == "giu_sua" and not c.con and (k[0], _la_qc(k[2]), k[1]) not in chong:             # dòng có lại, số sửa tay còn hiệu lực
                sau[k[2], c.tien] += c.so
        return truoc, sau

    def bao(self) -> list[dict]:
        ra = []
        if self.cu_hon:
            ra.append({"ma": "cu_hon", "so": 1, "them": self.cu_hon})
        if self.ngoai:
            ra.append({"ma": "ngoai_khoang", "so": self.ngoai, "them": None})
        # lô này thôi giữ số của ngày đó, báo cáo trống, mà tệp khác đã ghi cũng có số: muốn lấy thì ghi lại tệp kia
        ngay = {}
        for i, (x, ds) in sorted(self.trong.items(), key=lambda y: (y[1][0] or {"luc": ""})["luc"]):
            ngay |= {(s, n): {"shop": s, "ten": self._ten(s), "ngay": n, "lo": i, "tep": x["ten"]} for s, n, _ in ds if x and (s, n) not in self.co_ban}          # ngày có số bán thì không báo (QĐ1087)
        if ngay:
            ra.append({"ma": "ngay_trong", "so": len(ngay), "them": {"dong": [ngay[k] for k in sorted(ngay, key=lambda k: (k[1], k[0]))[:MAU_BAO]]}})
        if self.doi_tong:           # Kho sạch đã đủ số từng ngày: tổng trong tệp chỉ để so, không ghi
            ra.append({"ma": "tong_doichieu", "so": len(self.doi_tong), "them": {"nguon": "kho", "lech": sum(x["lech"] for x in self.doi_tong), "dong": sorted(self.doi_tong, key=lambda x: not x["lech"])[:DONG_TRANG]}})
        # `tep` = None: tệp ghi quảng cáo kiểu khác nên số sửa tay của kiểu cũ rời báo cáo
        if khac := [*((c, so) for c, _, so in self.xung), *((c, None) for c in self.bo_kieu if c.sua)]:
            ra.append({"ma": "sua_tay_khac", "so": len(khac), "them": {"dong": [
                {"shop": c.shop, "ten": self._ten(c.shop), "ngay": c.ngay, "cot": c.truong, "tien": c.tien, "sua_tay": _hien(c.truong, c.so), "tep": _hien(c.truong, so)}
                for c, so in khac[:MAU_BAO]]}})
        return ra

    def lay_so_sua_tay(self) -> bool:
        """Đặt số sửa tay đang giữ vào các dòng của tệp, để tổng theo shop trên màn bằng số sẽ nằm trong Kho sạch → có ô nào không."""
        co = False
        for cach, (shop, ngay, f), c, _, so in (*self.viec, *(("giu_nay", *y) for y in self.giu_nay if y[1].con)):
            if cach not in ("giu_sua", "giu_nay") or (c.tien, c.so) == (_, so):
                continue
            v, co = Decimal(c.so).scaleb(-docgia.SO_LE.get(c.tien, 2)) if c.tien else Decimal(c.so) / 100, True
            for d in self.tep[shop, ngay]["dong"]:
                if _gt(d, f) is not None:
                    d["gt"] = d["gt"] | {f: (v, *d["gt"][f][1:])}
                    v = Decimal(0)
        return co

    def dau(self, dau_tep: str) -> str:
        """Dấu của đúng bộ số đang hiện: số của tệp, dòng cũ liên quan (số, lô đang giữ, sửa tay) và lựa chọn Bỏ, Giữ."""
        cu = sorted([*k, c.id, c.tien, c.so, c.lo, c.con, c.sua] for k, c in self.cu.items() if k[:2] in self.tep)
        x = [dau_tep, cu, self.thang, sorted([c.id, c.so, c.lo, c.con] for c in (*self.thay, *self.mat, *self.bo_lo, *self.tra_lai)), sorted((k, str(v)) for k, v in self.chon.items()), *([sorted(k for k, *_ in self.giu_nay)] if self.giu_nay else ())]          # chỉ ghi phần vừa trả lời khác với ghi lại cả tệp
        return hashlib.sha256(json.dumps(x, ensure_ascii=False).encode()).hexdigest()[:32]


# ------------------------------------------------------------------ ghi: chạy trong giao dịch `BEGIN IMMEDIATE` của Dulieu_Chinh
def _phienban_shop(cn, shop) -> dict[str, list]:
    ra = defaultdict(list)
    for ma, *x in cn.execute("SELECT ma, id, congty_id, thitruong, hieuluc_tu, hieuluc_den FROM shop WHERE ma IN (SELECT value FROM json_each(?)) ORDER BY hieuluc_tu, rowid", (_ds(shop),)):
        ra[ma].append(x)
    return ra


def _shop_ngay(ds: list, ngay: str) -> tuple:
    """(id, công ty, thị trường) của bản khai có hiệu lực ở ngày số liệu; trước mọi bản khai thì lấy bản đầu tiên. Bản đó trống công ty: lấy của bản mới nhất."""
    x = next((x for x in reversed(ds) if (x[3] or "") <= ngay and (not x[4] or ngay < x[4])), None) or next((x for x in reversed(ds) if (x[3] or "") <= ngay), ds[0])
    return x[0], x[1] or ds[-1][1], x[2] or ds[-1][2]


def ghi_kho(cn, ss: SoSanh, goc: dict, cho: list[dict], lo: str, khuon_id: str | None, nguoi: tuple, luc: str, o_tep: dict | None = None, cau_go: list | None = None) -> int:
    """Ghi số của tệp: C14, C12, C20, B07, số đếm và trạng thái B01 → số hàng của tệp đã ghi. `goc` = {(trang, hàng): mã B03}; `cho` = các hàng chờ
    [{trang, hang, ma, ghichu}]; `nguoi` = (loại, mã A18); `o_tep` = {(trang, hàng, nhóm, chỉ số): số trong tệp}, khi có số người nạp gõ thay; `cau_go` = các câu gõ đang dùng."""
    ban, hang = _phienban_shop(cn, {s for s, _ in ss.tep}), set()
    bo = lambda c, cua, **them: phienban.ghi_c20(cn, c.bang, c.id, "xoa", None, {"lonap": cua} | them, "nạp tệp", *nguoi)
    dong_xoa = lambda c: cn.execute("UPDATE dieuchinh SET con_hieuluc = 0 WHERE bang = ? AND dong_id = ? AND truong = 'xoa' AND con_hieuluc = 1", (c.bang, c.id))
    dau_go = set()
    for cach, (shop, ngay, f), c, t, so in ss.viec:
        if not t and (f in TIEN or _la_qc(f)):
            raise sqlite3.IntegrityError("số tiền không rõ loại tiền")
        vt = ss.tep[shop, ngay]["vt"][_la_qc(f)]
        hang |= {tuple(x) for x in vt}
        tong = docgia.la_tong(ngay)
        sid, ct, tt = _shop_ngay(ban[shop], docgia.khoang(ngay)[0])
        chung = {"congty_id": ct, "shop_id": sid, "thitruong": tt, "ky": ngay if tong else ngay[:7], "nguon": "file", "lonap_id": lo, "banghigoc_id": goc.get(tuple(vt[0])), "nhan_du": "du"}
        bang = "quangcao_tieu" if _la_qc(f) else "chiso_shop"
        if cach != "giu_sua":
            chung |= {"tien_ma": t, "sotien_nguyente": so, "sotien_quydoi": None, "tygia_id": None} if t else {"giatri": so}
        go = ss.tep[shop, ngay]["go"].get(f)
        nguon = _so_nguon(go, t, o_tep or {}) if go else None
        giu_dau = go and c and c.sua and (c.sua[1:] == (nguon, lo) or f in ss.tep[shop, ngay]["kho"]) and (c.tien, c.so) == (t, so)          # ghi lại đúng số gõ cũ
        if c is None:
            chung |= {"id": maso.tao(), "ngay": None if tong else ngay, "tao_luc": luc, "ma_chiendich" if _la_qc(f) else "ma_chiso": f}
            cn.execute(f"INSERT INTO {bang} ({', '.join(chung)}) VALUES ({', '.join('?' * len(chung))})", list(chung.values()))
        else:
            cn.execute(f"UPDATE {bang} SET {', '.join(f'{k} = ?' for k in chung)} WHERE id = ?", [*chung.values(), c.id])
            if not c.con:
                dong_xoa(c)
            if c.sua:
                _dong_xungdot(cn, c.sua[0], luc)
                if cach != "giu_sua" and not giu_dau:
                    cn.execute("UPDATE dieuchinh SET con_hieuluc = 0 WHERE id = ?", (c.sua[0],))
        if go:
            dau_go.add(c.sua[0] if giu_dau else phienban.ghi_c20(cn, bang, c.id if c else chung["id"], "sotien_nguyente" if t else "giatri", {"nguon": nguon, "truoc": c.so if c else None}, {"so": so, "lonap": lo}, "nạp tệp", *nguoi))
    for i, in cn.execute(f"SELECT id FROM dieuchinh WHERE bang IN ('chiso_shop', 'quangcao_tieu') AND truong IN ('sotien_nguyente', 'giatri') AND con_hieuluc = 1 AND {_LO_XOA} = ?", (lo,)).fetchall():
        if i not in dau_go:          # số từng gõ ở lô này, nay câu trả lời không còn số đó
            _dong_xungdot(cn, i, luc)
            cn.execute("UPDATE dieuchinh SET con_hieuluc = 0 WHERE id = ?", (i,))
    _ghi_cau_go(cn, lo, cau_go or [], nguoi)
    for c, t, so in ss.xung:
        _b07(cn, "dieuchinh", c.sua[0], lo, "xungdot_sua", "xungdot_sua", {"tien": t, "so": so}, luc)
    for c in (*ss.bo_kieu, *ss.bo_lo, *ss.bo()):
        if cua := ss.roi_trung.get(c.id):
            if ss.dau_trung.get(c.id) != cua:
                dong_xoa(c)
                bo(c, cua, trung=1)
        elif c.con:
            dong_xoa(c)
            bo(c, lo)
    for c in ss.kieu_cu:            # lô khác đã bỏ dòng này: nay do lô đang ghi bỏ, để loại bỏ lô kia không trả nó lại cộng thêm vào số mới
        if c.id not in ss.cua and dong_xoa(c).rowcount:
            bo(c, lo)
    for c in ss.tra_lai:
        dong_xoa(c)
    for c, giu in ss.chuyen:
        dong_xoa(c)
        bo(c, giu)
    if ss.o_ve:
        _ghi_ve(cn, ss.o_ve, ss.ve, ss.con, lo, luc, "nạp tệp", nguoi)
    con = []
    for x in cho:
        if g := goc.get((x["trang"], x["hang"])):
            con.append(_b07(cn, "banghigoc", g, lo, {"CH8": "thieu_ma", "CH9": "thieu_ma", "CH12": "o_loi"}.get(x["ma"], "khac"), x["ma"], {"trang": x["trang"], "hang": x["hang"]} | ({"ghichu": x["ghichu"]} if x.get("ghichu") else {}), luc))
    cn.execute("UPDATE cuacho SET trangthai = 'daxuly', xuly_luc = ? WHERE lonap_id = ? AND bang_nguon = 'banghigoc' AND trangthai = 'moi'"
               " AND id NOT IN (SELECT value FROM json_each(?))", (luc, lo, _ds(con)))
    ngay = [docgia.khoang(n) for (_, n), o in ss.tep.items() if o["gt"]]
    ct = {_shop_ngay(ban[s], docgia.khoang(n)[0])[1] for (s, n), o in ss.tep.items() if o["gt"]}
    cn.execute("UPDATE lonap SET trangthai = 'xong', xong_luc = ?, so_dong_doc = ?, so_dong_nhan = ?, so_dong_loi = ?, ky_tu = ?, ky_den = ?, khuon_id = ?, congty_id = ? WHERE id = ?",
               (luc, len(goc), len({k for k, o in ss.tep.items() if o["gt"]}), len(con), min(ngay)[0], max(y for _, y in ngay), khuon_id, next(iter(ct)) if len(ct) == 1 else None, lo))
    return len(hang)


def _ghi_cau_go(cn, lo: str, cau: list[dict], nguoi: tuple) -> None:
    """Câu gốc người nạp đã gõ và cách hiểu đã nhận: 01 dòng C20 mỗi câu, cùng giao dịch với số (QĐ915). Câu nay không dùng nữa thì hết hiệu lực."""
    co = dict(cn.execute(f"SELECT json_extract(giatri_moi, '$.id'), id FROM dieuchinh WHERE {_CAU_GO}", (lo,)))
    for x in cau:
        if co.pop(x["id"], None) is None:
            phienban.ghi_c20(cn, "lonap", lo, "traloi_tudo", None, x, "nạp tệp", *nguoi)
    cn.execute("UPDATE dieuchinh SET con_hieuluc = 0 WHERE id IN (SELECT value FROM json_each(?))", (_ds(co.values()),))


def _b07(cn, bang: str, dong: str, lo: str, loai: str, loi: str, dexuat: dict, luc: str) -> str:
    """01 việc chờ cho 01 dòng: đang có thì sửa dòng đó, không thêm."""
    r = cn.execute("SELECT id FROM cuacho WHERE bang_nguon = ? AND dong_nguon_id = ? AND trangthai = 'moi' AND (? = 'dieuchinh' OR lonap_id = ?)", (bang, dong, bang, lo)).fetchone()
    if r:
        cn.execute("UPDATE cuacho SET lonap_id = ?, loai_loi = ?, loi = ?, dexuat_json = ? WHERE id = ?", (lo, loai, loi, json.dumps(dexuat, ensure_ascii=False), r[0]))
        return r[0]
    ma = maso.tao()
    cn.execute("INSERT INTO cuacho (id, bang_nguon, dong_nguon_id, lonap_id, loai_loi, loi, muc_xuly, dexuat_json, trangthai, tao_luc) VALUES (?, ?, ?, ?, ?, ?, 'cho_anh', ?, 'moi', ?)",
               (ma, bang, dong, lo, loai, loi, json.dumps(dexuat, ensure_ascii=False), luc))
    return ma


def _dong_xungdot(cn, c20: str, luc: str) -> None:
    cn.execute("UPDATE cuacho SET trangthai = 'daxuly', xuly_luc = ? WHERE bang_nguon = 'dieuchinh' AND dong_nguon_id = ? AND trangthai = 'moi'", (luc, c20))


# ------------------------------------------------------------------ số giống hết ở nhiều tệp: số nào ở báo cáo (QĐ925, QĐ926, QĐ937)
class _SoTep(NamedTuple):
    """Số từng ngày của 01 lần ghi: `so` = {shop: {ngày: {chỉ số: (loại tiền, số)}}}, `du` = các ngày không vào báo cáo vì trùng số, `goc` = số trong tệp của
    các ô người nạp gõ thay, `cap` = {(shop, ngày của tệp, ngày cũ, lô cũ): thay · bo · ghi}, `tu_ve` = {shop: các ngày có trong `so` vì tự về, không phải do lần ghi}, `thu` = số thứ tự
    của lần ghi (lần đang xem: sau mọi lần), `thu_tra` = {cặp ngày: số thứ tự của lần ghi đầu tiên có câu trả lời đó}, chỉ cho các câu giữ từ lần ghi trước."""
    so: dict
    du: dict = {}
    goc: dict = {}
    cap: dict = {}
    tu_ve: dict = {}
    thu: float = math.inf
    thu_tra: dict = {}

    def day(self, s: str) -> dict:
        """{ngày: {chỉ số: (loại tiền, số trong tệp)}} của 01 shop, kể cả các ngày không vào báo cáo."""
        ra = {**self.du.get(s, {}), **self.so.get(s, {})}
        return {n: {**o, **self.goc.get(s, {}).get(n, {})} for n, o in ra.items() if o and not docgia.la_tong(n)}

    def luc(self, cap: tuple) -> float:
        """Câu trả lời cho cặp ngày này có từ lần ghi thứ mấy."""
        return self.thu_tra.get(cap, self.thu)

    def da_ghi(self, s: str, n: str, tra: float, chinh: bool = True) -> bool:
        """Lần ghi này đưa ngày `n` vào báo cáo, sau câu trả lời ở lần ghi thứ `tra`. `chinh` = câu của chính tệp này: lần đang xem thì chưa ghi nên câu đó còn dùng."""
        return tra <= self.thu and not (chinh and self.thu == math.inf) and n in self.so.get(s, ()) and n not in self.tu_ve.get(s, ())


class Xep(NamedTuple):
    """`ra` = {(lô, shop, ngày): lô đang giữ số đó} các ngày không ở báo cáo; `cho` = các ngày trong đó mà chưa ai trả lời câu trùng số."""
    ra: dict = {}
    cho: set = frozenset()


def cap_trung(nho: dict | None, tl: dict | None) -> dict:
    """Câu trả lời của từng cặp ngày đã hỏi."""
    return {tuple(k[1:]): t["chon"] for i, y in (nho or {}).items() if i.startswith(CH15_KHO) and (t := (tl or {}).get(i)) for k in y["khop"]}


def _thu_tra(nho: dict | None) -> dict:
    return {tuple(k[1:]): y["tra"] for y in (nho or {}).values() if "tra" in y for k in y["khop"]}


def _so_lan(x: dict) -> _SoTep:
    return _SoTep(x["so"], x.get("du") or {}, x.get("goc") or {}, cap_trung(x.get("trung"), (x.get("tl") or {}).get("tl_cu")), {s: {*d} & {*x["so"].get(s, ())} for s, d in (x.get("du_vt") or {}).items()},
                  x["thu"], _thu_tra(x.get("trung")))


def cac_lan(cn, thumuc, tru: str) -> list[tuple[str, dict]]:
    """Các lô còn hiệu lực theo thứ tự ghi, trừ lô `tru` → [(lô, phần đã lưu của lần ghi đang có)]."""
    ds = [i for (i,) in cn.execute("SELECT id FROM lonap WHERE trangthai = 'xong' AND nguon = 'file' AND id <> ?", (tru,))]
    vt = vi_tri(ds, thumuc)
    ra = [(x["luc"], x["thu"], i, x) for i in ds if (x := _dung_lan(cn, vt, i)) and x.get("so") is not None and "thu" in x]
    return [y[2:] for y in sorted(ra, key=lambda y: y[:3])]


def _day_so(so: dict) -> list[_Hang]:
    """{ngày: {chỉ số: (loại tiền, số)}} của 01 tệp, 01 shop → dãy hàng."""
    cot = {f for o in so.values() for f in o}
    return [_Hang("", n, {f: (v[0] if f in TIEN or _la_qc(f) else None, v[1]) for f, v in o.items() if v[1] is not None}, cot, [n]) for n, o in sorted(so.items())]


def _cung_so(a: dict | None, b: dict | None) -> bool:
    """02 ngày còn cùng GMV, số đơn (tệp chỉ có 01 trong 02 thì so số đó): câu trả lời cho cặp này còn đúng."""
    c = [f for f in ("gmv", "so_don") if a and b and f in a and f in b]
    return bool(c) and all(a[f][1] == b[f][1] for f in c)


def _uu_tien(dang: bool, thu: int) -> tuple:
    """Chưa ai trả lời 02 tệp trùng nhau thì giữ số nào: số đang ở báo cáo trước (QĐ926), rồi tệp ghi trước. Chỉ đổi ở đây."""
    return not dang, thu


def xep_trung(lan: list[tuple[str, _SoTep]], shop, dang: set, ngoai: set) -> Xep:
    """Mỗi ngày của mỗi tệp còn hiệu lực có ở báo cáo không, chỉ tính từ các câu trả lời theo cặp ngày. `lan` theo thứ tự ghi; `dang` = {(lô, shop, ngày)} đang ở
    báo cáo, `ngoai` = đang ở ngoài vì trùng số.
    - "Bỏ số lần trước": ngày của tệp mới thắng ngày cũ; "Bỏ tệp này": ngày cũ thắng. Cặp trả lời nhiều lần thì lần sau thắng; vòng tròn thì bỏ câu cũ nhất.
    - Ngày thua rời báo cáo khi ngày thắng nó còn ở báo cáo. Không ngày nào khác thắng thì nó có ở báo cáo.
    - Số ở ngoài không trở lại khi đúng dãy số đó đang ở báo cáo tại ngày khác (thẳng, hoặc nối qua một tệp còn hiệu lực), trừ khi người nạp đã chọn "Vẫn ghi" (thẳng, hoặc cả 02 cùng "Vẫn ghi" với 01
      tệp). Số đang ở báo cáo không bao giờ tự rời vì một cặp chưa ai trả lời."""
    ra, cho, thu, cua_lan = {}, set(), {i: n for n, (i, _) in enumerate(lan)}, dict(lan)
    for s in shop:
        day = {i: d for i, x in lan if (d := x.day(s))}
        tra = {}                                   # {cặp: (trả lời ở lần ghi thứ mấy, chọn, ngày thắng, ngày thua)}: câu sau thay câu trước
        for i, x in lan:
            for (t, n, m, j), chon in x.cap.items():
                if t == s and i in day and j in day and i != j and _cung_so(day[i].get(n), day[j].get(m)):
                    a, b = ((i, n), (j, m)) if chon != "bo" else ((j, m), (i, n))
                    luc, k = x.luc((t, n, m, j)), frozenset((a, b))
                    if (chon == "ghi" or not cua_lan[b[0]].da_ghi(s, b[1], luc, i == b[0])) and (k not in tra or luc >= tra[k][0]):          # ngày đã được ghi lại thì mọi câu trước đó bảo nó thua hết hiệu lực (QĐ1016, QĐ926)
                        tra[k] = luc, chon, a, b
        o_ngoai = {(i, n) for i, t, n in ngoai if t == s and i in day and n in day[i]}
        if not o_ngoai and not any(y[1] != "ghi" for y in tra.values()):
            continue
        thang, thua, nhom, noi = defaultdict(set), defaultdict(set), {}, {}

        def goc_nhom(u, cua=nhom):
            while cua.get(u, u) != u:
                u = cua[u]
            return u

        def toi(u, dich) -> bool:
            """Từ `u` theo chiều thắng có tới `dich` không."""
            da, ds = set(), [u]
            while ds:
                if (u := ds.pop()) == dich:
                    return True
                if u not in da:
                    da.add(u)
                    ds += thang.get(u, ())
            return False
        for k, (_, chon, a, b) in sorted(tra.items(), key=lambda y: y[1], reverse=True):
            if chon == "ghi":
                nhom[goc_nhom(a)] = goc_nhom(b)
                continue
            noi[goc_nhom(a, noi)] = goc_nhom(b, noi)           # cùng 01 số, dù 02 tệp ở 02 đầu chỉ chung vài ngày
            if not toi(b, a):                   # 02 câu trái nhau thì câu mới hơn thắng
                thang[a].add(b)
                thua[b].add(a)
        cung_noi = defaultdict(set)
        for u in {u for k in tra for u in k}:
            cung_noi[goc_nhom(u, noi)].add(u)
        co, giu = {(i, n) for i, t, n in dang if t == s and i in thu}, {}
        for i, n in co:
            giu[n] = max(giu.get(n, -1), thu[i])
        che = lambda u: giu.get(u[1], -1) > thu[u[0]]                  # ngày đó đang là số của tệp ghi sau
        khoa = {i: {(o.get("gmv"), o.get("so_don")) for o in map(lambda o: {f: tuple(v) for f, v in o.items()}, d.values())} for i, d in day.items()}
        hang, nho = {i: _day_so(d) for i, d in day.items()}, {}

        def cung_day(i, j) -> dict:
            """{ngày của tệp i: các ngày của tệp j} mang cùng dãy số."""
            if (i, j) not in nho:
                a, b = nho.setdefault((i, j), defaultdict(set)), nho.setdefault((j, i), defaultdict(set))
                if len(khoa[i] & khoa[j]) >= CUNG_DAI:
                    for x, y in (z for ds in _doan(hang[i], hang[j]) for z in ds):
                        a[x.ngay].add(y.ngay)
                        b[y.ngay].add(x.ngay)
            return nho[i, j]
        o_co = co | o_ngoai
        o_bao = co - o_ngoai - thua.keys()              # các ngày chắc chắn vẫn ở báo cáo; còn lại xét lần lượt, ngày thắng xét trước ngày thua
        xet = o_ngoai | set(thua) | {a for a in thang if a not in co}
        con = {u: len(thua.get(u, set()) & xet) for u in xet}
        cho_xet = [(_uu_tien(u in co, thu[u[0]]), u[1], u) for u in xet if not con[u]]
        heapq.heapify(cho_xet)
        nay = {u for u in thang if u not in xet}         # các ngày được tính là còn
        while cho_xet:
            u = heapq.heappop(cho_xet)[2]
            i, n = u
            cua = next((a[0] for a in sorted(thua.get(u, ())) if a in nay), None)
            if not cua and u in o_co and not che(u):
                for v in sorted({(j, m) for j in day if j != i for m in cung_day(i, j)[n]} | {v for v in cung_noi.get(goc_nhom(u, noi), ()) if v[0] != i and v[1] != n}, key=lambda v: (thu[v[0]], v[1])):
                    if v not in o_bao or tra.get(k := frozenset((u, v)), (0, ""))[1] == "ghi":
                        continue
                    if goc_nhom(u) == goc_nhom(v) or u in co and v in co:
                        continue
                    cua = v[0]
                    if not toi(v, u) and v[1] in cung_day(i, v[0])[n]:          # mở tệp đó ra là có câu hỏi; thua số khác thì chưa phải là câu trả lời cho cặp này
                        cho.add((i, s, n))
                    break
            if cua:
                ra[i, s, n] = cua
            else:
                nay.add(u)
                if u in o_co and not che(u):
                    o_bao.add(u)
            for b in thang.get(u, set()) & xet:
                con[b] -= 1
                if not con[b]:
                    heapq.heappush(cho_xet, (_uu_tien(b in co, thu[b[0]]), b[1], b))
    return Xep(ra, cho)


def _dang_o(kho: list[Cu], tru_lo: str, tru_o=()) -> set[tuple]:
    """{(lô, shop, ngày)} đang có GMV hoặc số đơn ở báo cáo, trừ lô `tru_lo` và các ô (shop, ngày, chỉ số) sắp bị ghi đè."""
    return {(c.lo, c.shop, c.ngay) for c in kho if c.con and c.lo != tru_lo and c.truong in ("gmv", "so_don") and (c.shop, c.ngay, c.truong) not in tru_o}


def _ngoai_vi_trung(kho: list[Cu], con: list, dau) -> set[tuple]:
    """{(lô, shop, ngày)} đang ở ngoài báo cáo vì trùng số: dòng mang dấu, và ngày tệp không ghi."""
    so = {i: x["so"] for i, x in con}
    return {(c.lo, c.shop, c.ngay) for c in kho if c.id in dau and c.truong in so.get(c.lo, {}).get(c.shop, {}).get(c.ngay, ())} | {(i, s, n) for i, x in con for s, d in (x.get("du") or {}).items() for n in d}


def xep_lo(cn, con: list, lo: str, tep: _SoTep, shop) -> Xep:
    """`xep_trung` khi ghi lô `lo` với số `tep` lên trên các lô `con`."""
    kho = doc_kho(cn, shop)
    dang = _dang_o(kho, lo, {(s, n, f) for s, d in tep.so.items() for n, o in d.items() for f in o}) | {(lo, s, n) for s, d in tep.so.items() for n in d}
    return xep_trung([*((i, _so_lan(x)) for i, x in con), (lo, tep)], shop, dang, _ngoai_vi_trung(kho, con, _dau_trung(cn, {c.id for c in kho})) | {(lo, s, n) for s, d in tep.du.items() for n in d})


def cho_hoi(cn, thumuc) -> dict[str, dict | None]:
    """{lô đã ghi: các ngày chưa vào báo cáo vì trùng số với tệp khác mà chưa ai trả lời câu trùng số, hoặc None} (QĐ925, QĐ926). `so_dong` = số ngày của các shop,
    `cau` = mã câu sẽ hỏi, `con` = lô còn dòng nào ở báo cáo không."""
    con = cac_lan(cn, thumuc, "")
    shop = {s for _, x in con if x.get("du") or x.get("trung") for s in (*x["so"], *(x.get("du") or ()))}
    for bang in ("chiso_shop", "quangcao_tieu"):           # tệp đã trả lời bị loại bỏ thì chỉ còn dấu ở các dòng đang rời báo cáo
        shop |= {s for (s,) in cn.execute(f"SELECT DISTINCT s.ma FROM dieuchinh d JOIN {bang} c ON c.id = d.dong_id JOIN shop s ON s.id = c.shop_id WHERE d.bang = ? AND d.truong = 'xoa'"
                                          f" AND d.con_hieuluc = 1 AND {_LO_XOA.replace('$.lonap', '$.trung')} = 1", (bang,))}
    if not shop:
        return {i: None for i, _ in con}
    kho = doc_kho(cn, shop)
    cho = Counter(i for i, *_ in xep_trung([(i, _so_lan(x)) for i, x in con], shop, _dang_o(kho, ""), _ngoai_vi_trung(kho, con, _dau_trung(cn, {c.id for c in kho}))).cho)
    return {i: {"so_dong": cho[i], "cau": f"CH15::{_ma_kho(x.get('trung') or {})}", "con": any(c.con and c.lo == i for c in doc_kho(cn, set(x["so"])))} if i in cho else None for i, x in con}


def _tu_ve(con: list, xep: Xep, shop) -> dict[str, set]:
    """{lô: {(shop, ngày)}} các ngày từng không ghi vì trùng số mà nay phải có ở báo cáo."""
    return {i: o for i, x in con if (o := {(s, n) for s, d in (x.get("du") or {}).items() if s in shop for n in d if (i, s, n) not in xep.ra})}


def _them_cac_ve(con: list, ve: dict) -> list:
    return [(i, _them_ve(x, ve[i]) if i in ve else x) for i, x in con]


def _dong_roi(kho: list[Cu], con: list, xep: Xep) -> dict[str, str]:
    """{mã dòng: lô đang giữ số đó} các dòng rời báo cáo vì trùng số; chỉ các ô mà lô của dòng nay vẫn ghi."""
    so = {i: x["so"] for i, x in con}
    return {c.id: cua for c in kho if (cua := xep.ra.get((c.lo, c.shop, c.ngay))) and c.truong in so.get(c.lo, {}).get(c.shop, {}).get(c.ngay, ())}


def _dau_trung(cn, dong) -> dict[str, str]:
    """{mã dòng: lô} các dòng đang rời báo cáo vì trùng số."""
    return dict(cn.execute(f"SELECT dong_id, {_LO_XOA} FROM dieuchinh WHERE truong = 'xoa' AND con_hieuluc = 1 AND {_LO_XOA.replace('$.lonap', '$.trung')} = 1"
                           " AND dong_id IN (SELECT value FROM json_each(?))", (_ds(dong),)))


# ------------------------------------------------------------------ loại bỏ lô
def dang_giu(cn, lo: str) -> set[tuple]:
    """{(shop, ngày, là quảng cáo)} lô này đang giữ: lô của dòng còn tính; nhóm không còn dòng nào tính thì lô của các dòng ấy."""
    shop = {s for b in ("chiso_shop", "quangcao_tieu") for (s,) in cn.execute(f"SELECT DISTINCT s.ma FROM {b} c JOIN shop s ON s.id = c.shop_id WHERE c.lonap_id = ?", (lo,))}
    bo = {i for (i,) in cn.execute("SELECT id FROM lonap WHERE trangthai = 'loaibo'")}
    nhom = defaultdict(list)
    for c in doc_kho(cn, shop):
        if c.lo not in bo:
            nhom[c.shop, c.ngay, _la_qc(c.truong)].append(c)
    return {k for k, ds in nhom.items() if lo in {c.lo for c in ([c for c in ds if c.con] or ds)}}


def bi_de(cn, lo: str, thumuc) -> bool:
    """Có ô lô này đã ghi mà nay lô khác đang giữ."""
    so = (_dung_lan(cn, vi_tri([lo], thumuc), lo) or {}).get("so") or {}
    return any(c.con and c.lo != lo and c.truong in so.get(c.shop, {}).get(c.ngay, ()) for c in doc_kho(cn, set(so)))


def tep_chung(cn, lo: str, thumuc) -> list[str]:
    """Tên các tệp đã ghi khác cũng có số của shop + ngày mà lô này đang giữ, tệp ghi trước đứng trước; rỗng thì lô loại bỏ được. Lô kia mất phần vị trí đã lưu thì coi là có chung."""
    khac = _lo_khac(cn, lo, dang_giu(cn, lo), thumuc)
    if not khac:
        return []
    ht = ketnoi.mo("Hotho", thumuc)
    try:
        ten = dict(ht.execute("SELECT lonap_id, ten_file FROM filegoc WHERE lonap_id IN (SELECT value FROM json_each(?))", (_ds(khac),)))
    finally:
        ht.close()
    luc = dict(cn.execute("SELECT id, xong_luc FROM lonap WHERE id IN (SELECT value FROM json_each(?))", (_ds(khac),)))
    return list(dict.fromkeys(ten.get(i) or (x or {}).get("ten") or "" for i, (x, _) in sorted(khac.items(), key=lambda y: (luc.get(y[0]) or "", y[0]))))


def _lo_khac(cn, lo: str, khoa, thumuc) -> dict[str, tuple]:
    """Các lô đã ghi khác cũng có số của những (shop, ngày, là quảng cáo) trong `khoa` → {mã lô: (phần đã lưu lúc ghi, [khóa])}; lô mất phần đã lưu: (None, [])."""
    if not khoa:
        return {}
    ngay, ra = [docgia.khoang(n) for _, n, _ in khoa], {}
    khac = [i for (i,) in cn.execute("SELECT id FROM lonap WHERE trangthai = 'xong' AND nguon = 'file' AND id <> ? AND coalesce(ky_tu, '') <= ? AND coalesce(ky_den, '9') >= ?", (lo, max(y for _, y in ngay), min(ngay)[0]))]
    vt = vi_tri(khac, thumuc)
    for i in khac:
        x = _dung_lan(cn, vt, i)
        ds = [(s, n, qc) for s, n, qc in khoa if x and (o := x["vt"].get(s, {}).get(n)) and o[qc]]
        if x is None or ds:
            ra[i] = x, ds
    return ra


def sua_tay(cn, lo: str) -> int:
    """Số ô sửa tay sẽ hết hiệu lực nếu loại bỏ lô: ô còn hiệu lực trên các dòng lô này đang giữ trong báo cáo."""
    return sum(cn.execute(f"SELECT count(*) FROM {bang} c LEFT JOIN lonap l ON l.id = c.lonap_id WHERE c.lonap_id = ? AND {CON.format(bang)} AND EXISTS (SELECT 1 FROM dieuchinh d"
                          " WHERE d.bang = ? AND d.dong_id = c.id AND d.con_hieuluc = 1 AND d.truong IN (SELECT value FROM json_each(?)))",
                          (lo, bang, json.dumps(truong))).fetchone()[0] for bang, truong in _SUA.items())


def _bo_lo(cn, lo: str, thumuc) -> tuple[list, dict, Xep, set]:
    """Bỏ lô `lo` thì báo cáo như chưa từng nạp nó (QĐ937) → (các lô còn lại, kể cả ngày tự về; {lô: {(shop, ngày)}} tự về; `xep_trung`; các shop liên quan)."""
    vt, con = vi_tri([lo], thumuc), cac_lan(cn, thumuc, lo)
    x = _dung_lan(cn, vt, lo) or {}
    shop = _cua_lo(cn, lo)[1] | set(x.get("so") or ()) | set(x.get("du") or ())
    kho = doc_kho(cn, shop)
    xep = xep_trung([(i, _so_lan(y)) for i, y in con], shop, _dang_o(kho, lo), _ngoai_vi_trung(kho, con, _dau_trung(cn, {c.id for c in kho})))
    ve = _tu_ve(con, xep, shop)
    con = _them_cac_ve(con, ve)
    co = {(y[0], y[2], y[3]) for y in _o_ve(kho, con, ve, lo, _lo_bo(cn))}
    return con, {i: k for i, o in ve.items() if (k := {y for y in o if (i, *y) in co})}, xep, shop


def _o_ve(kho: list[Cu], con: list, ve: dict, lo: str, lo_bo: set) -> list[tuple]:
    """Các ô phải ghi thêm cho các ngày tự về → [(lô, phần đã lưu, shop, ngày, chỉ số, (loại tiền, số), dòng cũ ở đúng ô đó)]. Ô đang có số của tệp ghi sau,
    hoặc số người dùng đã sửa tay, thì giữ."""
    thu, cu, ra = {i: n for n, (i, _) in enumerate(con)}, {}, []
    for c in sorted(kho, key=lambda c: c.con):
        cu[c.shop, c.ngay, c.truong] = c
    for i, x in con:
        for s, n in sorted(ve.get(i, ())):
            giu = lambda c: c is not None and c.lo != lo and c.lo not in lo_bo and (bool(c.sua) and c.con or thu.get(c.lo, len(thu)) > thu[i])
            qc = {f: c for f in QC if (c := cu.get((s, n, f))) and c.lo != lo and c.lo not in lo_bo and c.con}
            for f, v in x["so"][s][n].items():
                if giu(cu.get((s, n, f))) or _la_qc(f) and any((g == QC[2]) != (f == QC[2]) for g in qc):
                    continue
                ra.append((i, x, s, n, f, tuple(v), cu.get((s, n, f))))
    return ra


def _ghi_ve(cn, o: list[tuple], ve: dict, con: list, lo: str, luc: str, viec: str, nguoi: tuple = ()) -> None:
    """Ghi các ngày tự về vào Kho sạch dưới tên lô của chúng, và nhớ ở C20 của lô đó. Số sửa tay về theo dòng của nó (QĐ1003)."""
    ban, dong = _phienban_shop(cn, {k[2] for k in o}), defaultdict(set)
    for i, x, s, n, f, (t, so), c in o:
        bang, y = "quangcao_tieu" if _la_qc(f) else "chiso_shop", x["du_vt"][s][n]
        dong[i].add((s, n))
        sid, ct, tt = _shop_ngay(ban[s], n)
        chung = {"congty_id": ct, "shop_id": sid, "thitruong": tt, "ky": n[:7], "nguon": "file", "lonap_id": i, "banghigoc_id": y["goc"][_la_qc(f)], "nhan_du": "du"}
        goc, giu = x.get("goc", {}).get(s, {}).get(n, {}).get(f), c is not None and c.lo == i and c.sua and (c.tien, c.sua[1]) == (t, so)          # giu: người dùng đã sửa đúng ô này trước khi nó rời báo cáo
        if not giu:
            chung |= {"tien_ma": t, "sotien_nguyente": so, "sotien_quydoi": None, "tygia_id": None} if t else {"giatri": so}
        if c is None:
            chung |= {"id": maso.tao(), "ngay": n, "tao_luc": luc, "ma_chiendich" if _la_qc(f) else "ma_chiso": f}
            cn.execute(f"INSERT INTO {bang} ({', '.join(chung)}) VALUES ({', '.join('?' * len(chung))})", list(chung.values()))
        else:
            cn.execute(f"UPDATE {bang} SET {', '.join(f'{k} = ?' for k in chung)} WHERE id = ?", [*chung.values(), c.id])
            cn.execute("UPDATE dieuchinh SET con_hieuluc = 0 WHERE bang = ? AND dong_id = ? AND con_hieuluc = 1 AND (truong = 'xoa' OR ?)", (bang, c.id, not giu))
        if goc and not giu:
            phienban.ghi_c20(cn, bang, c.id if c else chung["id"], "sotien_nguyente" if t else "giatri", {"nguon": goc[1], "truoc": None}, {"so": so, "lonap": i}, viec, *nguoi)
    for i, ds in ve.items():
        phienban.ghi_c20(cn, "lonap", i, "ngay_ve", None, {"lonap": lo, "luc": dict(con)[i]["luc"], "ngay": sorted(map(list, ds))}, viec, *nguoi)
        cn.execute("UPDATE lonap SET so_dong_nhan = coalesce(so_dong_nhan, 0) + ?, ky_tu = min(coalesce(ky_tu, ?), ?), ky_den = max(coalesce(ky_den, ?), ?) WHERE id = ?",
                   (len(dong[i]), *[min(n for _, n in ds)] * 2, *[max(n for _, n in ds)] * 2, i))


def _bo_thu(cn, lo: str, shop: set, con: list, xep: Xep) -> tuple[list[Cu], dict, list]:
    """Bỏ lô `lo` → (mọi dòng của các shop liên quan, dấu trùng mới, các dòng đổi)."""
    kho = doc_kho(cn, shop)
    dau, so, dang = _dau_trung(cn, {c.id for c in kho}), {i: x["so"] for i, x in con}, {c.id for c in kho if c.con}
    roi = {i: cua for i, cua in _dong_roi(kho, con, xep).items() if i in dau or i in dang}
    return kho, roi, [c for c in kho if c.lo != lo and dau.get(c.id) != roi.get(c.id) and (c.id in roi or c.truong in so.get(c.lo, {}).get(c.shop, {}).get(c.ngay, ()))]


def _thoi_ghi(kho: list[Cu], con: list) -> set[str]:
    """Mã các dòng mà lô của nó còn hiệu lực nhưng lần ghi nay không còn ghi ô đó: không quay lại báo cáo khi lô đã bỏ nó bị loại bỏ."""
    so = {i: x["so"] for i, x in con}
    return {c.id for c in kho if c.lo in so and c.truong not in so[c.lo].get(c.shop, {}).get(c.ngay, ())}


def _sau_bo(cn, lo: str, thumuc) -> tuple[list[Cu], list[Cu], set, dict]:
    """Báo cáo sau khi loại bỏ lô, chưa ghi gì → (mọi dòng đang có, các dòng sẽ tính, {(shop, ngày, là quảng cáo)} đổi, {lô: {(shop, ngày)}} tự về)."""
    con, ve, xep, shop = _bo_lo(cn, lo, thumuc)
    kho, roi, khac = _bo_thu(cn, lo, shop, con, xep)
    lo_bo = _lo_bo(cn)
    ma, cua = {c.id for c in khac}, {i for i, x in _dau_xoa(cn, {c.id for c in kho}).items() if x == lo} - _thoi_ghi(kho, con)
    o = _o_ve(kho, con, ve, lo, lo_bo)
    sau = {(c.shop, c.ngay, c.truong): c for c in kho if c.lo != lo and (c.id not in roi if c.id in ma else c.con or c.id in cua and c.id not in roi and c.lo not in lo_bo)}
    for i, _, s, n, f, (t, so), c in o:
        sau[s, n, f] = Cu(c.id if c else "", "quangcao_tieu" if _la_qc(f) else "chiso_shop", s, n, f, t, so, i, True, None)
    cham = {(c.shop, c.ngay, _la_qc(c.truong)) for c in kho if c.lo == lo and c.con or c.id in ma | cua} | {(s, n, _la_qc(f)) for _, _, s, n, f, *_ in o}
    return kho, list(sau.values()), cham, ve


def ve_lai(cn, lo: str, thumuc) -> dict | None:
    """Hộp Loại bỏ: tệp nào được tính trở lại, số từng tháng ở báo cáo trước và sau khi loại bỏ. Không tệp nào thì None."""
    from maychu.hethong import nguonso
    kho, sau, cham, ve = _sau_bo(cn, lo, thumuc)
    ve = {i: set(o) for i, o in ve.items()}
    for c in sau:          # số cũ từng bị tệp này thay cũng là tệp được tính trở lại; dòng tổng tháng, tuần đã có ở `thang`
        if not c.con and not docgia.la_tong(c.ngay):
            ve.setdefault(c.lo, set()).add((c.shop, c.ngay))
    if not ve:
        return None
    ten, vt = dict(cn.execute("SELECT ma, ten FROM shop ORDER BY hieuluc_tu, rowid")), vi_tri(ve, thumuc)
    tep = [{"lo": i, "ten": (_dung_lan(cn, vt, i) or {}).get("ten"), "shop": s, "ten_shop": ten.get(s) or "", "so_ngay": len(d), "tu": min(d), "den": max(d)}
           for i, o in ve.items() for s in sorted({s for s, _ in o}) for d in ([n for t, n in o if t == s],)]
    hom_nay, nhan, shop = muigio.hom_nay(thumuc), _ngay_nhan(cn, {c.lo for c in (*kho, *sau) if docgia.la_tong(c.ngay)}, thumuc), {y["shop"] for y in tep}
    truoc, sau = (_dong_nguon([c for c in ds if c.shop in shop], nhan) for ds in ([c for c in kho if c.con], sau))
    so = []
    for ky in sorted({n[:7] for s, n, _ in cham if s in shop and "W" not in n}):
        a, b = (nguonso.chon(ky, ds, hom_nay) for ds in (truoc, sau))
        so += [{"shop": s, "ten": ten.get(s) or "", "ky": ky, "nhom": nhom} | {k: nguonso.so_dai_dien((o.get((s, nhom)) or {"so": {}})["so"], nhom) for k, o in (("truoc", a), ("sau", b))}
               for s, nhom in sorted({*a, *b}) if any(x == s and n[:7] == ky and qc == (nhom == "qc") for x, n, qc in cham)]
    return {"tep": tep, "so": so}


def thang_bo(cn, lo: str, thumuc) -> list[dict]:
    """Loại bỏ lô thì báo cáo tháng, tuần nào đang có tổng đổi số: khuôn như `sosanh.thang`."""
    kho, sau, cham, _ = _sau_bo(cn, lo, thumuc)
    if not any(docgia.la_tong(c.ngay) for c in kho):
        return []
    ten = dict(cn.execute("SELECT ma, ten FROM shop ORDER BY hieuluc_tu, rowid"))
    return [x | {"ten": ten.get(x["shop"]) or ""} for x in _doi_nguon(cn, [c for c in kho if c.con], sau, muigio.hom_nay(thumuc), thumuc, lo, cham, True)]


def loai_bo(cn, lo: str, luc: str, thumuc) -> None:
    """Lô rời báo cáo: tắt số sửa tay của các dòng lô này giữ, trả lại các dòng cũ mà lô này đã bỏ, rồi tính lại số trùng từ các tệp còn hiệu lực."""
    con, ve, xep, shop = _bo_lo(cn, lo, thumuc)
    cn.execute("UPDATE lonap SET trangthai = 'loaibo' WHERE id = ?", (lo,))
    for bang, truong in _SUA.items():
        cn.execute(f"UPDATE dieuchinh SET con_hieuluc = 0 WHERE con_hieuluc = 1 AND bang = ? AND truong IN (SELECT value FROM json_each(?)) AND dong_id IN (SELECT id FROM {bang} WHERE lonap_id = ?)",
                   (bang, json.dumps(truong), lo))
    if ve:
        _ghi_ve(cn, _o_ve(doc_kho(cn, shop), con, ve, lo, _lo_bo(cn)), ve, con, lo, luc, "loại bỏ lô")
    kho, roi, khac = _bo_thu(cn, lo, shop, con, xep)
    thoi = _thoi_ghi(kho, con) & {i for i, x in _dau_xoa(cn, {c.id for c in kho}).items() if x == lo} - {c.id for c in khac if c.id in roi}
    for bang in _SUA:
        cn.execute(f"UPDATE dieuchinh SET con_hieuluc = 0 WHERE con_hieuluc = 1 AND bang = ? AND truong = 'xoa' AND {_LO_XOA} = ?", (bang, lo))
    for c in khac:
        cn.execute("UPDATE dieuchinh SET con_hieuluc = 0 WHERE bang = ? AND dong_id = ? AND truong = 'xoa' AND con_hieuluc = 1", (c.bang, c.id))
        if c.id in roi:
            phienban.ghi_c20(cn, c.bang, c.id, "xoa", None, {"lonap": roi[c.id], "trung": 1}, "loại bỏ lô")
    for c in (c for c in kho if c.id in thoi):
        phienban.ghi_c20(cn, c.bang, c.id, "xoa", None, {"lonap": c.lo}, "loại bỏ lô")
    cn.execute(f"UPDATE dieuchinh SET con_hieuluc = 0 WHERE {_CAU_GO}", (lo,))
    cn.execute("UPDATE cuacho SET trangthai = 'hoantac', xuly_luc = ? WHERE lonap_id = ? AND trangthai = 'moi'", (luc, lo))
