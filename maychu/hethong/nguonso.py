"""Nơi DUY NHẤT chọn nguồn số của 01 kỳ: số từng ngày hay tổng tháng, tổng tuần (0.12.9 T129-R1; QĐ35, QĐ926, QĐ927). Chỉ đọc.

Kho sạch có 03 loại dòng: dòng ngày (`ngay` có giá trị), dòng tổng tháng (`ngay` trống, `ky` = 2026-11), dòng tổng tuần (`ngay` trống, `ky` = 2026-W49).
Mỗi shop, mỗi nhóm số (bán hàng, quảng cáo) lấy từ 01 nguồn; tổng chỉ cộng thêm các ngày SAU ngày nhận tệp tổng, là phần tổng chắc chắn chưa có (QĐ938). Số giữ nguyên như Kho sạch: tiền theo đơn vị nhỏ nhất,
số đếm × 100. Shop nhận theo mã bền, không theo phiên bản."""
from __future__ import annotations

import json
from collections import defaultdict
from datetime import date, timedelta
from typing import NamedTuple

from maychu.dulieu import muigio
from maychu.hethong import ghiso
from maychu.hethong.mohinh.docgia import khoang
from maychu.hethong.xemso import BAN_HANG, QC

NHOM = ("ban", "qc")
HUY_HOAN = ("don_huy", "giatri_huy", "don_hoan", "giatri_hoan")


class Dong(NamedTuple):
    """01 dòng còn tính của Kho sạch. `ngay` trống = dòng tổng của `ky`; `nhan` = ngày nhận tệp của lô đang giữ dòng."""
    shop: str
    ngay: str | None
    ky: str
    truong: str
    tien: str | None
    so: int
    lo: str | None
    nhan: str | None


def cong(ngay: str, so: int) -> str:
    """Ngày cách `ngay` `so` ngày."""
    return (date.fromisoformat(ngay) + timedelta(days=so)).isoformat()


def day_ngay(tu: str, den: str) -> list[str]:
    """Mọi ngày trên lịch từ `tu` tới `den`; `den` trước `tu` thì trống."""
    return [cong(tu, i) for i in range((date.fromisoformat(den) - date.fromisoformat(tu)).days + 1)]


def doc(cn, ky: str, shop=None, thumuc=None) -> list[Dong]:
    """Mọi dòng còn tính của kỳ: dòng ngày trong khoảng, và dòng tổng của ĐÚNG kỳ đó. `shop` = 01 mã, danh sách mã, hoặc None = mọi shop."""
    tu, den = khoang(ky)
    loc = None if shop is None else json.dumps([shop] if isinstance(shop, str) else list(shop))
    ra = []
    for bang, truong, so, ds in (("chiso_shop", "ma_chiso", f"CASE WHEN c.ma_chiso IN {ghiso.TIEN} THEN c.sotien_nguyente ELSE c.giatri END", BAN_HANG),
                                 ("quangcao_tieu", "ma_chiendich", "c.sotien_nguyente", QC)):
        for ma, ngay, k, f, tien, v, lo, luc in cn.execute(
                f"SELECT s.ma, c.ngay, c.ky, c.{truong}, c.tien_ma, {so}, c.lonap_id, l.tao_luc FROM {bang} c JOIN shop s ON s.id = c.shop_id"
                f" LEFT JOIN lonap l ON l.id = c.lonap_id WHERE (c.ngay BETWEEN ? AND ? OR (c.ngay IS NULL AND c.ky = ?))"
                f" AND c.{truong} IN (SELECT value FROM json_each(?)) AND (? IS NULL OR s.ma IN (SELECT value FROM json_each(?))) AND {ghiso.CON.format(bang)}"
                " ORDER BY c.rowid", (tu, den, ky, json.dumps(ds), loc, loc or "[]")):
            la_tien = f in QC or f in ghiso.TIEN
            if v is not None and (tien or not la_tien):     # số tiền không rõ loại tiền thì không đưa vào báo cáo
                ra.append(Dong(ma, ngay, k, f, tien if la_tien else None, v, lo, muigio.ngay_cua(luc, thumuc) if luc else None))
    return ra


def ky_co_so(cn, hom_nay: str) -> dict[str, list[dict]]:
    """Mọi tháng, tuần đã có số còn tính như `doc`, mới nhất trước: có dòng ngày tới hôm qua, hoặc có dòng tổng của đúng kỳ đó và kỳ đã bắt đầu."""
    homqua, ky = cong(hom_nay, -1), set()
    for bang, truong, la_tien, ds in (("chiso_shop", "ma_chiso", f"c.ma_chiso IN {ghiso.TIEN}", BAN_HANG), ("quangcao_tieu", "ma_chiendich", "1", QC)):
        so = "c.sotien_nguyente" if bang == "quangcao_tieu" else "c.giatri"
        for ngay, k in cn.execute(f"SELECT DISTINCT c.ngay, CASE WHEN c.ngay IS NULL THEN c.ky END FROM {bang} c JOIN shop s ON s.id = c.shop_id LEFT JOIN lonap l ON l.id = c.lonap_id"
                                  f" WHERE c.{truong} IN (SELECT value FROM json_each(?))"
                                  f" AND CASE WHEN {la_tien} THEN c.sotien_nguyente IS NOT NULL AND coalesce(c.tien_ma, '') <> '' ELSE {so} IS NOT NULL END"
                                  f" AND (c.ngay IS NULL OR c.ngay <= ?) AND {ghiso.CON.format(bang)}", (json.dumps(ds), homqua)):
            if ngay:
                n, t, _ = date.fromisoformat(ngay).isocalendar()
                ky |= {ngay[:7], f"{n}-W{t:02d}"}
            elif k:
                ky.add(k)
    ds = [{"ma": k, "tu": tu, "den": den} for k in sorted(ky, reverse=True) for tu, den in (khoang(k),) if tu <= homqua]
    return {"thang": [x for x in ds if "W" not in x["ma"]], "tuan": [x for x in ds if "W" in x["ma"]]}


def _do(so: dict, truong) -> dict[str | None, int]:
    """Số dùng để so 02 nguồn, theo loại tiền."""
    ra = defaultdict(int)
    for (f, tien), v in so.items():
        if f in truong:
            ra[tien] += v
    return dict(ra)


def _gop(ds) -> dict:
    ra = defaultdict(int)
    for o in ds:
        for k, v in o.items():
            ra[k] += v
    return dict(ra)


def _hien(do: dict) -> list[dict]:
    return [{"tien": t, "so": v} for t, v in sorted(do.items(), key=lambda x: x[0] or "")]


def so_dai_dien(so: dict, nhom: str) -> list[dict] | None:
    """Số nêu trên màn của 01 nhóm: tổng quảng cáo; bán hàng thì GMV, không có GMV thì số đơn (`tien` trống)."""
    co = {f for f, _ in so}
    truong = set(QC) if nhom == "qc" else {next((f for f in ("gmv", "so_don") if f in co), None)}
    ra = _hien(_do(so, truong))
    return ra and [x if x["tien"] else x | {"so": x["so"] // 100} for x in ra] or None


def _mot(ky: str, nhom: str, theo: dict, tong: dict, nhan: dict, tu: str, den: str, homqua: str) -> dict:
    lich = day_ngay(tu, min(den, homqua))
    ngay = {n: theo[n] for n in lich if n in theo}
    trong = {"nguon": None, "so": {}, "ngay": ngay, "co": 0, "co_ngay": 0, "phaico": len(lich), "tron": None, "nap": None, "lech": None, "du": False,
             "tong": {}, "phu": 0, "them": {}}
    if not lich or not (ngay or tong):
        return trong
    co_truong = {f for o in (*ngay.values(), tong) for f, _ in o}
    truong = set(QC) if nhom == "qc" else {next((f for f in ("gmv", "so_don") if f in co_truong), None)} - {None} or co_truong
    co = {n for n, o in ngay.items() if _do(o, truong)}
    so_ngay, so_tong = _gop(ngay.values()), _do(tong, truong)
    cong_ngay = _do(so_ngay, truong)
    lech, du = None, False
    if so_tong:
        han = [nhan[k] for k in tong if k[0] in truong]     # ngày nhận tệp của các dòng mang số đem so
        nap = max(han) if all(han) else None
        het = min(den, cong(nap, -1), homqua) if nap else min(den, homqua)
        can = day_ngay(tu, het)
        rieng = {f for f, _ in tong} if nhom == "qc" and all(f != QC[2] for f, _ in tong) else set()         # tổng ghi rõ từng loại quảng cáo: mỗi loại xét riêng
        du_loai = lambda n: any(k[0] == QC[2] for k in ngay[n]) or rieng <= {k[0] for k in ngay[n]}
        du = bool(can) and co.issuperset(can) and all(map(du_loai, can))
        moc = {f: max(ds) if all(ds := [v for k, v in nhan.items() if k[0] == f]) else None for f, _ in tong}
        # Mỗi chỉ số theo ngày nhận dòng tổng của chính nó. Chỉ số bán hàng chưa có dòng tổng thì để trống, không cho vài ngày đứng cạnh cả kỳ; riêng hủy, hoàn
        # và quảng cáo vẫn cộng: thiếu hủy, hoàn đã có báo, quảng cáo là các phần của 01 tổng. Tệp nhận trước cả kỳ: không rõ tổng gồm gì, không cộng
        sau = lambda f, n: rieng and f not in moc and f != QC[2] or (m := moc.get(f, nap if nhom == "qc" or f in HUY_HOAN else None)) and tu <= m < n
        them = {n: o for n, x in ngay.items() if (o := {k: v for k, v in x.items() if sau(k[0], n)})}
        so_gop = _gop((tong, *them.values()))
        gop = _do(so_gop, truong)
        so_duoc = len(gop) == 1 and gop.keys() == cong_ngay.keys()
        lon = so_duoc and next(iter(cong_ngay.values())) > next(iter(gop.values()))
        if (du or lon) and cong_ngay != so_tong:
            lech = {"ngay": _hien(cong_ngay), "tong": _hien(so_tong)}
        if not (du or lon):
            phu = set(day_ngay(tu, min(den, cong(min(han), -1), homqua))) if nap else co
            return trong | {"nguon": "tong", "so": so_gop, "co": len(phu | {n for n, o in them.items() if _do(o, truong)}), "co_ngay": len(co), "nap": nap, "tron": all(x and x > den for x in nhan.values()),
                            "tong": dict(tong), "phu": len(phu) if nap else 0, "them": them}
    return trong | {"nguon": "ngay", "so": so_ngay, "co": len(co), "co_ngay": len(co), "lech": lech, "du": du}


def chon(ky: str, dong: list[Dong], hom_nay: str) -> dict[tuple[str, str], dict]:
    """Theo từng (shop, nhóm): `{nguon, so, ngay, co, co_ngay, phaico, tron, nap, lech, du, tong, phu, them}`; `co_ngay` = số ngày có số của chính ngày đó; `du` = có tổng nhưng đã đủ mọi ngày nên không dùng;
    `nguon` = "tong" thì `so` = `tong` (số của dòng tổng, phủ `phu` ngày đầu kỳ) cộng `them` ({ngày: số}, các ngày sau ngày nhận tệp tổng của từng chỉ số). Hôm nay không tính.

    Đủ mọi ngày trên lịch tới trước ngày nhận tệp tổng thì lấy các ngày; chưa đủ thì lấy số lớn hơn giữa các ngày cộng lại và tổng cộng các ngày sau ngày nhận. Bán hàng so theo GMV
    (không bên nào có GMV thì theo số đơn), quảng cáo so theo tổng quảng cáo. Khác loại tiền thì không so lớn hơn, lấy tổng cộng các ngày sau. Không mở kết nối: người gọi đưa
    dòng đã đọc, hoặc dòng đã đọc cộng số của tệp sắp ghi."""
    tu, den = khoang(ky)
    homqua = cong(hom_nay, -1)
    theo, tong, nhan, co = defaultdict(lambda: defaultdict(dict)), defaultdict(dict), defaultdict(dict), {}
    for d in dong:
        k, o = (d.shop, "qc" if d.truong in QC else "ban"), (d.truong, d.tien)
        if d.ngay:
            if tu <= d.ngay <= den:
                co[k] = theo[k][d.ngay][o] = d.so
        elif d.ky == ky:
            co[k] = tong[k][o] = d.so
            nhan[k][o] = d.nhan
    return {k: _mot(ky, k[1], theo[k], tong[k], nhan[k], tu, den, homqua) for k in co}
