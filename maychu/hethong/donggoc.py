"""Bấm 01 số ở Báo cáo điều hành → cách tính, các dòng tạo ra số, rồi ô trong tệp đã nạp (0.12.9 T129-R4; QĐ35, QĐ50, QĐ905, QĐ915, QĐ922, QĐ926, QĐ927). Chỉ đọc.

Tổng ở chân lấy đúng phép tính của báo cáo (`baocao.SoShop`), danh sách dòng đi từ cùng nguồn đã chọn (`nguonso.chon`): dòng ngày hoặc dòng tổng tháng, tổng tuần.
01 dòng = 01 hàng của tệp = shop + kỳ + lô đang giữ số. Vị trí lấy theo lô đang giữ số vì B03 chỉ nhớ vị trí ở tệp đầu tiên có hàng đó; chữ trong ô lấy ở B03."""
from __future__ import annotations

import base64
import json
from collections import defaultdict
from decimal import ROUND_HALF_EVEN, Decimal
from typing import NamedTuple

from maychu.dulieu import ketnoi
from maychu.hethong import baocao, congnap, ghiso, nguonso, tygia, xemso
from maychu.hethong.baocao import HUY_HOAN, VND, LoiBaoCao, SoShop, TyGia
from maychu.hethong.mohinh import bannhin, cachtach, docchu, docgia, neo, tukiem
from maychu.hethong.mohinh.docchu import chu_cot
from maychu.hethong.taikhoan import quyen

TRANG = 100                                                    # dòng mỗi lần gửi
# số bấm được → các vế: (tên vế, số của báo cáo, có quy đổi VND)
VE = {"doanhthu": ((None, "doanhthu", True),), "gmv": ((None, "gmv", False),), "so_don": ((None, "so_don", False),), "quangcao": ((None, "quangcao", True),),
      "huyhoan": ((None, "huyhoan", True),), "ads": (("quangcao", "quangcao", True), ("doanhthu", "doanhthu", True)),
      "chiphi_don": (("quangcao", "quangcao", True), ("so_don", "so_don", False))}
_TRU = ("giatri_huy", "giatri_hoan")                           # doanh thu = GMV trừ 02 số này
_THU_TU = {f: i for i, f in enumerate(("gmv", *_TRU, "so_don", *xemso.QC))}
_SO = {"doanhthu": lambda x: x.dt, "gmv": lambda x: x.gmv, "quangcao": lambda x: x.qc, "huyhoan": lambda x: baocao._cong(x.huy, x.hoan)}


class _Phan(NamedTuple):
    """01 số của Kho sạch góp vào số đang xem; `so` chưa mang dấu, số đếm theo số lượng. `ky` = ngày, tuần hoặc tháng của dòng."""
    ve: str | None
    shop: str
    ky: str
    lo: str | None
    truong: str
    tien: str | None
    so: int


# ---------- danh sách dòng ----------

def _phan(so: str, o: dict) -> list[tuple]:
    """Các số trong 01 dòng đã chọn góp vào `so` → [(trường, loại tiền, số, trường cho biết lô)]. Cùng quy tắc với `SoShop`."""
    if so == "quangcao":
        return [(f, t, v, f) for (f, t), v in o.items()]
    if so in ("gmv", "so_don"):
        return [(f, t, v if t else v // 100, f) for (f, t), v in o.items() if f == so]
    gmv = [t for f, t in o if f == "gmv"]
    if so == "doanhthu":
        return [(f, t, v, f) for (f, t), v in o.items() if gmv and f in ghiso.TIEN]
    ra = [(f, t, v, f) for (f, t), v in o.items() if f in _TRU]
    for tien, dem in HUY_HOAN:                                 # ghi rõ 0 đơn: giá trị là 0, dòng vẫn có mặt
        if not any(f == tien for f, *_ in ra) and o.get((dem, None), 100) // 100 == 0:
            ra += [(tien, t, 0, dem) for t in gmv]
    return ra


def _quy_doi(ve: str | None, so: dict, ty: TyGia) -> list[dict]:
    """Mỗi tháng, mỗi loại tiền 01 dòng quy đổi. Làm tròn dồn để các dòng cộng với tiền VND gốc bằng đúng số VND trên thẻ."""
    cong = Decimal(sum(v for (_, t), v in so.items() if t == VND))
    ra = []
    for (thang, tien), v in sorted(so.items()):
        if tien == VND:
            continue
        g, doi = ty.cua(tien, thang), ty.doi({(thang, tien): v})
        ra.append({"ma": "quydoi", "ve": ve, "thang": thang, "cap": f"{tien}/{VND}", "gia": g and tygia.gia_chu(g[1]), "tu_thang": g and g[0],
                   "so": None if doi is None else baocao._tron(cong + doi) - baocao._tron(cong)})
        cong += doi or 0
    return ra


def _cach_tinh(so: str, phan: list[_Phan], shop: list[SoShop], ty: TyGia) -> list[dict]:
    ra = []
    for ve, ten, doi in VE[so]:
        cong = defaultdict(int)
        for p in phan:
            if p.ve == ve:
                tru = ten == "doanhthu" and p.truong in _TRU
                cong[(ve, p.tien, False) if ve else (p.truong, p.tien, tru)] += -p.so if ve and tru else p.so
        for (ma, tien, tru), v in sorted(cong.items(), key=lambda x: (_THU_TU.get(x[0][0], 0), x[0][1] == VND, x[0][1] or "")):
            ra.append({"ma": ma, "ve": ve, "tien": tien, "so": v, "dau": "-" if tru else "+"})
        if doi:
            ra += _quy_doi(ve, baocao._cong(*map(_SO[ten], shop)), ty)
    return ra


def _ma(shop: str, ky: str, lo: str | None, rieng: bool, tien: str | None = None) -> str:
    """Mã 01 hàng gửi màn. `rieng` = hàng chỉ mang số quảng cáo, khác hàng mang số bán hàng của cùng ngày; `tien` chỉ có khi 01 vế có 02 loại tiền."""
    return base64.urlsafe_b64encode(json.dumps([shop, ky, lo, int(rieng), *([tien] if tien else [])], ensure_ascii=False).encode()).decode().rstrip("=")


def _giai_ma(ma: str) -> tuple[str, str, str | None, bool]:
    try:
        shop, ky, lo, rieng, *_ = x = json.loads(base64.urlsafe_b64decode(ma + "=" * (-len(ma) % 4)))
        if isinstance(x, list) and isinstance(shop, str) and isinstance(ky, str) and isinstance(lo, str | None) and rieng in (0, 1):
            f"{shop}{ky}{lo}".encode()
            return shop, ky, lo, bool(rieng)
    except (ValueError, TypeError, RecursionError):
        pass
    raise LoiBaoCao("khong_co", 404)


class _ViTri:
    """Vị trí các dòng trong tệp của lô đang giữ số."""

    def __init__(self, cn, lo, thumuc):
        vt = ghiso.vi_tri({i for i in lo if i}, thumuc)
        self.lan = {i: ghiso._dung_lan(cn, vt, i) or {} for i in vt}

    def _vt(self, shop: str, ky: str, lo: str | None) -> list:
        return self.lan.get(lo, {}).get("vt", {}).get(shop, {}).get(ky) or [[], []]

    def tach(self, shop: str, ky: str, lo: str | None) -> bool:
        """Số bán hàng và quảng cáo của ngày nằm ở 02 hàng khác nhau."""
        ban, qc = self._vt(shop, ky, lo)
        return bool(ban and qc) and ban != qc

    def hang(self, shop: str, ky: str, lo: str | None, rieng: bool) -> list[tuple[str, int]]:
        """[(trang, hàng)]; nhiều hàng khi người nạp chọn cộng các hàng cùng ngày."""
        ban, qc = self._vt(shop, ky, lo)
        return [tuple(x) for x in (qc if rieng else ban or qc)]

    def khoang(self, shop: str, ky: str, lo: str | None) -> dict:
        k = (self.lan.get(lo, {}).get("khoang") or {}).get(shop, {}).get(ky)
        return {"khoang": {"tu": k[0], "den": k[1]}} if k else {}


def _ten_trang(ten: str) -> str | None:
    return None if ten == bannhin.TEN_CSV else ten


def _kho(cn, khoa) -> dict[tuple, list[tuple]]:
    """Mọi số còn tính của các hàng {(shop, kỳ, lô)} → [(trường, loại tiền, số, mã B03, đã sửa tay)]."""
    ra = defaultdict(list)
    ds = [json.dumps(sorted({k[i] or "" for k in khoa})) for i in range(3)]
    for bang, truong, so in (("chiso_shop", "c.ma_chiso", f"CASE WHEN c.ma_chiso IN {ghiso.TIEN} THEN c.sotien_nguyente ELSE c.giatri END"),
                             ("quangcao_tieu", "c.ma_chiendich", "c.sotien_nguyente")):
        for shop, ky, lo, *x in cn.execute(
                f"SELECT s.ma, coalesce(c.ngay, c.ky), c.lonap_id, {truong}, c.tien_ma, {so}, c.banghigoc_id,"
                f" EXISTS (SELECT 1 FROM dieuchinh d WHERE d.bang = '{bang}' AND d.dong_id = c.id AND d.con_hieuluc = 1 AND d.truong IN (SELECT value FROM json_each(?)))"
                f" FROM {bang} c JOIN shop s ON s.id = c.shop_id LEFT JOIN lonap l ON l.id = c.lonap_id WHERE s.ma IN (SELECT value FROM json_each(?))"
                f" AND coalesce(c.ngay, c.ky) IN (SELECT value FROM json_each(?)) AND coalesce(c.lonap_id, '') IN (SELECT value FROM json_each(?))"
                f" AND {truong} IN (SELECT value FROM json_each(?)) AND {ghiso.CON.format(bang)} ORDER BY c.rowid",
                (json.dumps(ghiso._SUA[bang]), *ds, json.dumps([*xemso.BAN_HANG, *xemso.QC]))):
            if (shop, ky, lo) in khoa:
                ra[shop, ky, lo].append(tuple(x))
    return ra


def _cua_hang(kho: list[tuple], tach: bool, rieng: bool) -> list[tuple]:
    """Các số nằm ở đúng hàng đang xem khi bán hàng và quảng cáo ở 02 hàng."""
    return [x for x in kho if not (tach or rieng) or (x[0] in xemso.QC) == rieng]


def _ten_tep(cn, lo, thumuc) -> dict[str, str | None]:
    bam = cn.execute("SELECT id, khoa_chongtrung FROM lonap WHERE id IN (SELECT value FROM json_each(?))", (json.dumps(sorted(i for i in lo if i)),)).fetchall()
    return {i: (congnap._b02(b, thumuc) or {}).get("ten") for i, b in bam}


def danh_sach(cn, so: str, ky: str | None, san: str | None, shop: str | None, ngay: str | None, trang: int, hom_nay: str, thumuc=None) -> dict:
    """Cách tính và các dòng tạo ra số `so` của báo cáo cùng bộ lọc. `ngay` = 01 cột của biểu đồ: luôn lấy số ngày, kể cả khi kỳ đang dùng dòng tổng."""
    if so not in VE:
        raise LoiBaoCao("sai_truong", 422, truong="so")
    ky = ky or hom_nay[:7]
    try:
        tu, den = nguonso.khoang(ky)
    except ValueError:
        raise LoiBaoCao("sai_truong", 422, truong="ky") from None
    try:
        if ngay and not (len(ngay) == 10 and nguonso.khoang(ngay) and tu <= ngay <= den):
            raise ValueError
    except ValueError:
        raise LoiBaoCao("sai_truong", 422, truong="ngay") from None
    moi = baocao._ds_shop(cn, thumuc)
    if san and san not in {s["san"] for s in moi} or shop and shop not in {s["shop"] for s in moi}:
        raise LoiBaoCao("khong_co", 404)
    ten = {s["shop"]: s["ten"] for s in moi if (not san or s["san"] == san) and (not shop or s["shop"] == shop)}
    dong = nguonso.doc(cn, ky, list(ten), thumuc)
    chon = nguonso.chon(ky, dong, hom_nay)
    if ngay:
        chon = {k: x | {"nguon": "ngay", "ngay": {n: o for n, o in x["ngay"].items() if n == ngay}} for k, x in chon.items()}
    lo = {(d.shop, d.ngay or d.ky, d.truong, d.tien): d.lo for d in dong}      # trùng khóa: dòng sau, như `nguonso.chon`
    gop = {m: SoShop(ky, chon, m) for m in ten}
    phan = []
    for ve, so_ve, _ in VE[so]:
        for (m, nhom), x in chon.items():
            if (nhom == "qc") == (so_ve == "quangcao"):
                for n, _, o in baocao._don_vi(ky, x):
                    phan += [_Phan(ve, m, n or ky, lo[m, n or ky, nguon, None if nguon in ("don_huy", "don_hoan") else t], f, t, v) for f, t, v, nguon in _phan(so_ve, o)]

    hang = defaultdict(int)
    for p in phan:
        hang[p.ve, p.shop, p.ky, p.lo, p.tien] += -p.so if so in ("doanhthu", "ads") and p.truong in _TRU else p.so
    thu_ve = [ve for ve, *_ in VE[so]]
    # vế, rồi dòng tổng, rồi ngày mới trước, rồi shop
    khoa = sorted(hang, key=lambda k: (ten[k[1]], k[1], k[3] or "", k[4] == VND, k[4] or ""))
    khoa.sort(key=lambda k: k[2], reverse=True)
    khoa.sort(key=lambda k: (thu_ve.index(k[0]), not docgia.la_tong(k[2])))
    xem = khoa[(trang - 1) * TRANG:trang * TRANG]

    ba = {k[1:4] for k in xem}
    vt, kho, ten_tep = _ViTri(cn, {k[2] for k in ba}, thumuc), _kho(cn, ba), _ten_tep(cn, {k[2] for k in ba}, thumuc)
    dau, ds = {}, []
    for k in khoa:                                             # loại tiền đầu của mỗi hàng ở mỗi vế
        dau.setdefault(k[:4], k[4])
    for k in xem:
        ve, m, n, i, tien = k
        la_qc = so == "quangcao" or ve == "quangcao"
        tach = vt.tach(m, n, i)
        o = vt.hang(m, n, i, tach and la_qc)
        ds.append({"dong": _ma(m, n, i, tach and la_qc, tien if dau[k[:4]] != tien else None), "ve": ve, "ngay": n, "shop": m, "ten": ten[m], "tien": tien, "so": hang[k],
                   "trang": _ten_trang(o[0][0]) if o else None, "hang": o[0][1] if o else None, "lonap_id": i, "ten_hienthi": ten_tep.get(i),
                   "sua_tay": [f for f, *_, sua in _cua_hang(kho[m, n, i], tach, tach and la_qc) if sua]} | vt.khoang(m, n, i) | ({"nhieu": len(o)} if len(o) > 1 else {}))          # số cộng nhiều hàng: mở dòng thì gửi kèm `so`
    het = list(gop.values())
    dong_ve = {ve: sum(k[0] == ve for k in khoa) for ve in thu_ve} if thu_ve[0] else None      # số tỷ lệ: mỗi vế bao nhiêu dòng
    tong = None if thu_ve[0] else (baocao._dem(het, "so_don") or 0) if so == "so_don" else baocao._goc(baocao._cong(*map(_SO[so], het)))
    return {"cachtinh": _cach_tinh(so, phan, het, TyGia(cn)), "ds": ds, "tong_dong": len(khoa), "dong_ve": dong_ve, "tong": tong, "con": len(khoa) > trang * TRANG,
            "tien_le": {t: docgia.SO_LE.get(t, 2) for t in sorted({VND, *(k[4] for k in khoa if k[4])})}}


# ---------- 01 dòng trong tệp ----------

def _goi(lo: str, thumuc) -> list[dict]:
    """Các phần của tệp như máy đã đọc, cùng việc đọc đang giữ vị trí (`ghiso.vi_tri`): cột nào là trường nào."""
    cn = ketnoi.mo("Viecnen", thumuc)
    try:
        r = cn.execute("SELECT json_extract(ketqua_json, '$.goi') FROM viecnen WHERE loai = 'doctep' AND khoa_chongtrung = ? AND trangthai = 'xong'"
                       " ORDER BY tao_luc DESC, rowid DESC LIMIT 1", (f"doctep:{lo}",)).fetchone()
    finally:
        cn.close()
    g = json.loads(r[0]) if r and r[0] else {}
    return xemso.mo_goi(g)["khoi"] if g.get("ban") == xemso.BAN_GOI else []


def _cot_cua(khoi: list[dict], trang: str, hang: int, shop: str, ky: str, ten_shop: dict) -> tuple[dict, dict, set]:
    """({cột: trường}, {cột: tiêu đề}, {cột của bảng đặt cạnh}) của 01 hàng. Bảng ngang có nhiều shop, nhiều ngày trên 01 hàng: chỉ cột của đúng shop, đúng ngày có tên trường.
    02 bảng đặt cạnh nhau cùng số hàng: chỉ lấy bảng có dòng của đúng shop, đúng ngày."""
    truong, tieu_de, cua = {}, {}, []
    ten = {tukiem.ten_gon(t): m for t, m in ten_shop.items()}
    for k in khoi:
        if k["trang"] != trang or not k["vung"] or not k["vung"][0] <= hang <= k["vung"][1]:
            continue
        tat = [d for x in ("dong", "hoi_dong", "cho_dong") for d in k[x]]
        ds, khop = [d for d in tat if d["hang"] == hang], 0
        for dung in (lambda d: ten.get(tukiem.ten_gon((d["gt"].get("shop") or ("",))[0] or "")) == shop, lambda d: (d["gt"].get("ngay") or ("",))[0] == ky):
            if y := [d for d in ds if dung(d)]:
                ds, khop = y, khop + 1
        cua.append((k, tat, ds, khop))
    nhat = max((x[3] for x in cua), default=0)
    cua = [x for x in cua if x[3] == nhat or not x[0].get("khoang_cot")]
    cot = lambda k: {chu_cot(i) for a, b in [k["khoang_cot"]] for i in range(cachtach._so_cot(a), cachtach._so_cot(b) + 1)} if k.get("khoang_cot") else set()
    nay = [x[0] for x in cua]
    bo = {c for k in khoi if nay and k["trang"] == trang and not any(k is y for y in nay) for c in cot(k)} - {c for k in nay for c in cot(k)}
    for k, tat, ds, _ in cua:
        tieu_de |= {c: v for c, v in (k["tieu_de"] or {}).items() if c not in bo}
        for d in ds:
            for f, (*_, o) in d["gt"].items():
                if o and o[0] == hang:
                    truong.setdefault(chu_cot(o[1]), f.partition("@")[0])
        if len({str(d["nhom"]) for d in tat}) <= 1:            # bảng dọc: ô trống vẫn biết cột đó là gì
            for c in k["cot"] or ():
                truong.setdefault(c["cot"], (c["truong"] or "").partition("@")[0] or None)
    return truong, tieu_de, bo


def _dem_so(so: str) -> tuple:
    """Các chỉ số góp vào số đang xem, đúng như `_phan`."""
    return {"doanhthu": ghiso.TIEN, "huyhoan": _TRU, "quangcao": xemso.QC}.get(so, (so,))


def _tung_hang(cn, lan: dict, lo: str, shop: str, ky: str, thumuc) -> dict | None:
    """Số trong tệp của từng hàng đã cộng (`ghiso.tung_hang`), dựng lại từ phần máy đã đọc và các câu đã trả lời lúc ghi. Không ra đúng số đã ghi thì None:
    màn không hiện số từng hàng, không đoán."""
    from maychu.hethong import doctep
    v = ketnoi.mo("Viecnen", thumuc)
    try:
        r = v.execute("SELECT ketqua_json FROM viecnen WHERE loai = 'doctep' AND khoa_chongtrung = ? AND trangthai = 'xong' ORDER BY tao_luc DESC, rowid DESC LIMIT 1", (f"doctep:{lo}",)).fetchone()
    finally:
        v.close()
    kq = json.loads(r[0]) if r and r[0] else {}
    if (kq.get("goi") or {}).get("ban") != xemso.BAN_GOI or not lan.get("tl"):
        return None
    x = doctep.dung_xem(cn, kq | {"tl_cu": {}} | lan["tl"], doctep._shop(thumuc), "", "", lo, thumuc).x
    nay = {f: list(v) for f, v in (ghiso.so_tep(x).get((shop, ky)) or {"gt": {}})["gt"].items()}
    return ghiso.tung_hang(x, shop, ky) if nay and nay == (lan.get("so") or {}).get(shop, {}).get(ky) else None


def _chu_hang(lo: str, hang: list, p: dict, thumuc) -> dict[tuple, dict]:
    """Chữ trong từng ô của các hàng → {(trang, hàng): {số cột: chữ}}. Hàng giống hệt đã có ở tệp nạp trước thì B03 giữ vị trí của tệp đó, nên đọc lại tệp gốc; người
    này không mở được tệp gốc thì hàng đó không có chữ."""
    cn = ketnoi.mo("Hotho", thumuc)
    try:
        ra = {tuple(json.loads(vt)): {c: v for c, v in json.loads(nd)} for vt, nd in cn.execute(
            "SELECT dong_trongfile, noidung_json FROM banghigoc WHERE lonap_id = ? AND dong_trongfile IN (SELECT value FROM json_each(?))",
            (lo, json.dumps([json.dumps(list(h), ensure_ascii=False) for h in hang], ensure_ascii=False)))}
    finally:
        cn.close()
    if con := [h for h in hang if h not in ra]:
        try:
            fg = congnap._tep_cua_lo(lo, p, thumuc)
            tep, _ = congnap._tai(fg, lo, p, thumuc)
            try:
                with congnap._KHOA_XEM:
                    trang = neo.cac_trang(docchu.doc_bang(tep, "." + fg["dinhdang"], day_du=True, moi_hang=True))
            finally:
                tep.unlink(missing_ok=True)
            ra |= {(t, r): {c: v[0] for c, v in trang[t].o.get(r, {}).items()} for t, r in con if t in trang}
        except congnap.LoiNap:
            pass
    return ra


def _noi_dung(b03: str | None, thumuc) -> dict[int, str]:
    if not b03:
        return {}
    cn = ketnoi.mo("Hotho", thumuc)
    try:
        r = cn.execute("SELECT noidung_json FROM banghigoc WHERE id = ?", (b03,)).fetchone()
    finally:
        cn.close()
    return {c: v for c, v in json.loads(r[0])} if r and r[0] else {}


def _nhan_luc(bam: str | None, thumuc) -> str | None:
    cn = ketnoi.mo("Hotho", thumuc)
    try:
        return (cn.execute("SELECT nhan_luc FROM filegoc WHERE mabam_sha256 = ?", (bam,)).fetchone() or (None,))[0]
    finally:
        cn.close()


def _xem_duoc(cn, lo: str, bam: str | None, p: dict, thumuc) -> bool:
    """Người này mở được Xem trước của tệp ở Cổng nạp: có quyền màn, được xem lô, bản gốc đã lưu."""
    if not quyen.duoc_phep(p, "man", congnap.MAN, "xem") or not congnap._da_day(congnap._b02(bam, thumuc)):
        return False
    dk, ts = congnap._loc(p, thumuc)
    return bool(cn.execute(f"SELECT 1 FROM lonap l WHERE l.id = ? AND {dk}", [lo, *ts]).fetchone())


def _cac_o(chu: dict, truong: dict, tieu_de: dict, sua: dict) -> list[dict]:
    o = []
    for c in sorted({*tieu_de, *truong, *chu}, key=lambda c: (len(c), c)):
        f = truong.get(c)
        o.append({"cot": tieu_de.get(c) or c, "truong": f, "giatri": chu.get(c), "sua_tay": f in sua, "moi": sua.pop(f, None)})
    return o


def _nhieu_hang(cn, so: str, tien: str | None, kho: list, hang: list, lan: dict, khoa: tuple, p: dict, thumuc) -> tuple[list, dict]:
    """Số cộng từ nhiều hàng (QĐ1030, QĐ1093) → (các hàng góp vào số `so`, {hang_goc, tong, tong_tep, sua_tay, khop}). Số từng hàng cùng loại với số trên màn: doanh thu
    đã trừ hủy, hoàn. Còn 01 hàng góp số thì trả đúng hàng đó, không có `hang_goc`."""
    shop, ky, lo = khoa
    cua = [x for x in kho if x[0] in _dem_so(so) and (x[1] or None) == (tien or None)]
    dau, le = lambda f: -1 if so == "doanhthu" and f in _TRU else 1, 1 if tien is None else 10 ** docgia.SO_LE.get(tien, 2)          # Kho sạch giữ số đếm × 100
    tong, sua, cac = sum(dau(f) * (v if tien else v // 100) for f, _, v, *_ in cua), any(x[4] for x in cua), {(f, t or None) for f, t, *_ in cua}
    tung = _tung_hang(cn, lan, lo, shop, ky, thumuc)
    if tung is None:
        so_hang = {h: None for h in hang}
    else:
        gop = {h: [dau(z[0]) * v for z, v in tung[h].items() if z in cac and v is not None] for h in sorted(tung, key=lambda h: (hang.index(h) if h in hang else len(hang), h[1])) if any(z in cac for z in tung[h])}
        so_hang = {h: sum(v) * le if v else None for h, v in gop.items()}
    if len(so_hang) < 2:
        return list(so_hang) or hang, {}
    co = [v for v in so_hang.values() if v is not None]
    tep = int(sum(co).to_integral_value(ROUND_HALF_EVEN)) if co else None
    ten, goi, chu = lan.get("ten_shop") or {}, _goi(lo, thumuc), _chu_hang(lo, list(so_hang), p, thumuc)
    ra = []
    for (t, h), v in so_hang.items():
        truong, tieu_de, bo = _cot_cua(goi, t, h, shop, ky, ten)
        c = {chu_cot(i): y for i, y in chu.get((t, h), {}).items() if chu_cot(i) not in bo}
        ra.append({"trang": _ten_trang(t), "hang": h, "so": v if v is None else int(v) if v == int(v) else float(v), "o": _cac_o(c, truong, tieu_de, {}) if (t, h) in chu else []})
    # làm tròn từng dòng lúc ghi: lệch chưa tới 01 đơn vị nhỏ nhất mỗi hàng vẫn là cùng 01 số (đã so với số lúc ghi ở `_tung_hang`)
    khop = tung is not None and not sua and tep is not None and abs(tep - tong) < len(ra)
    return list(so_hang), {"hang_goc": ra, "tong": tong, "tong_tep": tong if khop else tep, "sua_tay": sua, "khop": khop}


def mot_dong(cn, dong: str, p: dict, thumuc=None, so: str | None = None, tien: str | None = None) -> dict:
    """01 hàng của tệp: nằm ở đâu, ai nạp, từng ô viết gì, ô nào đã sửa tay. `vi_tri` = mọi hàng khi số là tổng của nhiều hàng; `o` là hàng đầu. `so`, `tien` = số đang
    xem: có thì số cộng nhiều hàng kèm đủ từng hàng (`_nhieu_hang`)."""
    if so is not None and so not in ("gmv", "so_don", *_SO):
        raise LoiBaoCao("sai_truong", 422, truong="so")
    shop, ky, lo, rieng = _giai_ma(dong)
    vt = _ViTri(cn, {lo}, thumuc)
    kho = _cua_hang(_kho(cn, {(shop, ky, lo)})[shop, ky, lo], vt.tach(shop, ky, lo), rieng)
    if not kho:
        raise LoiBaoCao("khong_co", 404)
    r = cn.execute(congnap._DONG_LO, (lo,)).fetchone()
    tep, bam = congnap._dong(r, thumuc) if r else {}, r and r[3]
    hang, them = vt.hang(shop, ky, lo, rieng), {}
    if so and len(hang) > 1:
        hang, them = _nhieu_hang(cn, so, tien or None, kho, hang, vt.lan[lo], (shop, ky, lo), p, thumuc)
    truong, tieu_de, bo = _cot_cua(_goi(lo, thumuc), *hang[0], shop, ky, vt.lan[lo].get("ten_shop") or {}) if hang else ({}, {}, set())
    # số chỉ từ 01 hàng mà không phải hàng đầu: chữ của đúng hàng đó
    noi = _noi_dung(next((b for *_, b, _ in kho if b), None), thumuc) if not hang or hang[0] == vt.hang(shop, ky, lo, rieng)[0] else _chu_hang(lo, hang[:1], p, thumuc).get(hang[0], {})
    chu = {chu_cot(c): v for c, v in noi.items() if chu_cot(c) not in bo}
    sua = {f: ({"tien": tien, "so": so} if tien else ghiso._hien(f, so)) for f, tien, so, _, da_sua in kho if da_sua}
    o = _cac_o(chu, truong, tieu_de, sua)
    # số gõ tay cho trường không có cột trong tệp
    o += [{"cot": None, "truong": f, "giatri": None, "sua_tay": True, "moi": v} for f, v in sua.items()]
    return {"lonap_id": lo, "ten_hienthi": tep.get("ten_hienthi"), "trang": _ten_trang(hang[0][0]) if hang else None, "hang": hang[0][1] if hang else None,
            "nhan_luc": _nhan_luc(bam, thumuc), "nguoi": tep.get("nguoi"), "o": o, "xem_duoc": bool(r) and _xem_duoc(cn, lo, bam, p, thumuc),
            "vi_tri": [[_ten_trang(t), h] for t, h in hang], "tien_le": {t: docgia.SO_LE.get(t, 2) for t in sorted({VND, *(x[1] for x in kho if x[1])})}} | vt.khoang(shop, ky, lo) | them
