"""Số liệu màn Báo cáo điều hành (0.12.9 T129-R1; QĐ35, QĐ50, QĐ137, QĐ922, QĐ926, QĐ927, QĐ929). Chỉ đọc Kho sạch, 01 lần tính cho cả màn.

Mọi số đi qua `nguonso.chon`. Tiền cộng riêng từng loại tiền, từng tháng; đổi VND theo tỷ giá quản trị của đúng tháng, chỉ làm tròn 01 lần lúc trả ra.
Thiếu số thì trả None kèm lý do, không coi là 0. Tỷ lệ của kỳ = tổng ÷ tổng. Hôm nay không tính."""
from __future__ import annotations

import calendar
from collections import defaultdict
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal

from maychu.dulieu import ketnoi, muigio
from maychu.hethong import capnhat, ghiso, nguonso, tygia
from maychu.hethong.caidat import thongso
from maychu.hethong.giamsat import thongbao
from maychu.hethong.mohinh import docgia

VND = "VND"
CAU10 = (("01", ["don_sku", "giavon"]), ("02", ["don_khuvuc"]), ("03", []), ("04", []), ("05", ["tonkho", "vanchuyen"]), ("06", ["quyettoan"]),
         ("07", ["giavon", "phisan"]), ("08", ["nhiemvu"]), ("09", ["tinhtrang_shop"]), ("10", ["kehoach"]))
HUY_HOAN = (("giatri_huy", "don_huy"), ("giatri_hoan", "don_hoan"))


class LoiBaoCao(Exception):
    def __init__(self, ma: str, http: int = 422, **them):
        super().__init__(ma)
        self.ma, self.http, self.them = ma, http, them


# ---------- phép tính nhỏ ----------

def _tron(x) -> int | None:
    return None if x is None else int(Decimal(x).quantize(Decimal(1), rounding=ROUND_HALF_UP))


def _chia(tu, mau, nhan: int = 10_000):
    """`tu` ÷ `mau` × `nhan`, chưa làm tròn; thiếu số hoặc mẫu ≤ 0 thì None."""
    return None if tu is None or mau is None or mau <= 0 else Decimal(tu) * nhan / Decimal(mau)


def _tyle(tu, mau) -> int | None:
    """Tỷ lệ theo phần vạn: 1833 = 18,33%."""
    return _tron(_chia(tu, mau))


def aov(gmv: int | None, so_don: int | None) -> int | None:
    """Giá trị đơn trung bình = GMV ÷ số đơn, cùng đơn vị với `gmv`."""
    return _tron(_chia(gmv, so_don, 1))


def roi(gmv: int | None, quangcao: int | None) -> int | None:
    """GMV ÷ quảng cáo, phần vạn. 02 số phải cùng loại tiền."""
    return _tyle(gmv, quangcao)


class TyGia:
    """Tỷ giá quản trị theo tháng. Tháng chưa khai thì lấy tháng gần nhất TRƯỚC đó đã khai; không lấy tháng sau."""

    def __init__(self, cn):
        self.co = defaultdict(dict)
        for cap, thang, gia in cn.execute("SELECT cap_tien, thang, tygia FROM tygia_quantri WHERE thang IS NOT NULL AND tygia > 0"):
            self.co[cap][thang] = gia

    def cua(self, tien: str, thang: str) -> tuple[str, int] | None:
        """(tháng lấy giá, giá × 10^6)."""
        co = self.co.get(f"{tien}/{VND}", {})
        t = max((t for t in co if t <= thang), default=None)
        return t and (t, co[t])

    def doi(self, so: dict) -> Decimal | None:
        """{(tháng, loại tiền): số} → VND chưa làm tròn; thiếu tỷ giá của 01 tháng thì None."""
        ra = Decimal(0)
        for (thang, tien), v in so.items():
            if tien == VND:
                ra += v
                continue
            g = self.cua(tien, thang)
            if not g:
                return None
            ra += Decimal(v).scaleb(-docgia.SO_LE.get(tien, 2)) * g[1] / tygia.NHAN
        return ra


def _cong(*ds) -> dict:
    ra = defaultdict(int)
    for o in ds:
        for k, v in o.items():
            ra[k] += v
    return dict(ra)


def _goc(so: dict) -> list[dict]:
    """{(tháng, loại tiền): số} → danh sách tiền gốc theo loại tiền."""
    ra = defaultdict(int)
    for (_, tien), v in so.items():
        ra[tien] += v
    return [{"tien": t, "so": v} for t, v in sorted(ra.items(), key=lambda x: (x[0] == VND, x[0]))]


def _chung(ty: TyGia, *ds):
    """Đưa các số tiền về 01 loại tiền để so, chia: cùng 01 loại tiền thì giữ tiền gốc, khác thì đổi VND. → (loại tiền, [số]); không đổi được: (None, None)."""
    tien = {t for so in ds for _, t in so}
    if len(tien) <= 1:
        return next(iter(tien), None), [Decimal(sum(so.values())) for so in ds]
    doi = [ty.doi(so) for so in ds]
    return (None, None) if None in doi else (VND, doi)


# ---------- số của 01 shop trong 01 kỳ ----------

class SoShop:
    """Gom số của 01 shop trong 01 kỳ. Tiền là {(tháng, loại tiền): số}; `None` ở số đếm = chưa có số."""

    def __init__(self, ky: str, so: dict, shop: str):
        self.dt, self.gmv, self.huy, self.hoan, self.qc = {}, {}, {}, {}, {}
        self.so_don = self.don_huy = self.don_hoan = None
        self.tyle = {"huy": (0, 0), "hoan": (0, 0)}                 # (số đơn hủy hoặc hoàn, số đơn), chỉ gồm các ngày có CẢ 02 số: tử và mẫu của tỷ lệ
        self.co_gmv, self.co_don, self.can_qc, self.thieu_hh, self.co_qc, self.chi_qc = (set() for _ in range(6))
        self.co_huyhoan = False
        self.cot = {}                                               # ngày → doanh thu của ngày, chỉ từ dòng ngày
        self.ban, self.nguon_qc = so.get((shop, "ban")), so.get((shop, "qc"))
        qc = self.nguon_qc
        self.tu = nguonso.khoang(ky)[0]
        if self.ban:
            for ngay, o in self.ban["ngay"].items():
                dt = _doanhthu(o)
                if dt is not None:
                    self.cot[ngay] = {(ngay[:7], t): v for t, v in dt.items()}
            for ngay, thang, o in _don_vi(ky, self.ban):
                self._ban(self._phu(self.ban, "gmv") if ngay is None else {ngay}, thang, o)
        if qc:
            for ngay, thang, o in _don_vi(ky, qc):
                phu = self._phu(qc) if ngay is None else {ngay}
                self.co_qc |= phu
                if sum(o.values()) > 0:
                    self.chi_qc |= phu
                self.qc = _cong(self.qc, *({(thang, t): v} for (_, t), v in o.items()))

    def _phu(self, x: dict, truong: str | None = None) -> set:
        """Các ngày dòng tổng đã phủ; không rõ ngày nhận tệp thì chỉ tính các ngày có số ngày."""
        if x["nap"] is None:
            return {n for n, o in x["ngay"].items() if truong is None or any(f == truong for f, _ in o)}
        return set(nguonso.day_ngay(self.tu, nguonso.cong(self.tu, x["phu"] - 1)))

    def _ban(self, phu: set, thang: str, o: dict) -> None:
        theo = defaultdict(dict)
        for (f, t), v in o.items():
            theo[f][t] = v
        don = {f: v[None] // 100 for f, v in theo.items() if None in v}
        gmv = theo.get("gmv")
        if gmv:
            self.co_gmv |= phu
            self.gmv = _cong(self.gmv, {(thang, t): v for t, v in gmv.items()})
        if "so_don" in don:
            self.co_don |= phu
            self.so_don = (self.so_don or 0) + don["so_don"]
        if (don["so_don"] if "so_don" in don else sum((gmv or {}).values())) > 0:      # ngày có bán hàng thì phải có số quảng cáo
            self.can_qc |= phu
        for ten, (tien, dem) in zip(("huy", "hoan"), HUY_HOAN):
            gt = theo.get(tien)
            self.co_huyhoan |= gt is not None or dem in don
            if gt is None and gmv:
                if don.get(dem) == 0:
                    gt = {t: 0 for t in gmv}                        # ghi rõ 0 đơn: giá trị là 0, không phải thiếu
                else:
                    self.thieu_hh |= phu
            if gt:
                setattr(self, ten, _cong(getattr(self, ten), {(thang, t): v for t, v in gt.items()}))
            if dem in don:
                setattr(self, dem, (getattr(self, dem) or 0) + don[dem])
                if "so_don" in don:
                    tu, mau = self.tyle[ten]
                    self.tyle[ten] = tu + don[dem], mau + don["so_don"]
        dt = _doanhthu(o)
        if dt is not None:
            self.dt = _cong(self.dt, {(thang, t): v for t, v in dt.items()})

    @property
    def tong(self) -> bool:
        return bool(self.ban) and self.ban["nguon"] == "tong"

    @property
    def co_so(self) -> bool:
        return bool(self.gmv or self.huy or self.hoan or self.qc) or self.so_don is not None


def _don_vi(ky: str, x: dict):
    """Các phần số đã chọn: (ngày hoặc None = dòng tổng, tháng lấy tỷ giá, số). Tổng tuần lấy tỷ giá tháng của ngày thứ Năm."""
    if x["nguon"] == "ngay":
        for ngay, o in x["ngay"].items():
            yield ngay, ngay[:7], o
    elif x["nguon"] == "tong":
        yield None, nguonso.cong(nguonso.khoang(ky)[0], 3)[:7] if "W" in ky else ky, x["tong"]
        for ngay, o in x["them"].items():               # các ngày sau ngày nhận tệp tổng (QĐ938)
            yield ngay, ngay[:7], o


def _doanhthu(o: dict) -> dict | None:
    """Doanh thu = GMV − giá trị hủy − giá trị hoàn, theo loại tiền. Chưa có GMV thì chưa có doanh thu."""
    if not any(f == "gmv" for f, _ in o):
        return None
    ra = defaultdict(int)
    for (f, t), v in o.items():
        if f in ghiso.TIEN:
            ra[t] += v if f == "gmv" else -v
    return dict(ra)


def _tam_huyhoan(ds: list[SoShop]) -> list[dict]:
    n = len(set().union(*(s.thieu_hh for s in ds)))
    return [{"ma": "thieu_huyhoan" if any(s.co_huyhoan for s in ds) else "khong_cot_huyhoan", "ngay": n}] if n else []


def _tam_quangcao(ds: list[SoShop], don: bool = False) -> list[dict]:
    """Ngày có bán hàng mà thiếu quảng cáo, và ngày có quảng cáo mà thiếu bán hàng. `don` = phép chia dùng cả số đơn."""
    if not any(s.qc for s in ds):
        return []
    qc = set().union(*(s.can_qc - s.co_qc for s in ds))
    ban = set().union(*(s.chi_qc - (s.co_gmv & s.co_don if don else s.co_gmv) for s in ds))
    return [{"ma": m, "ngay": len(x)} for m, x in (("thieu_quangcao", qc), ("thieu_banhang", ban)) if x]


def _tam_tuan(ky: str, *nhom) -> list[dict]:
    """Tuần nằm ở 02 tháng mà tiền khác VND lấy từ dòng tổng tuần: cả tuần đổi theo 01 tỷ giá nên số VND là tạm tính (QĐ929).
    `nhom` = (nguồn đã chọn, số tiền) của từng shop; `ngay` = số ngày của tuần nằm ở tháng không lấy tỷ giá."""
    if "W" not in ky or not any(x and x["nguon"] == "tong" and any(t != VND for _, t in so) for x, so in nhom):
        return []
    thang = [n[:7] for n in nguonso.day_ngay(*nguonso.khoang(ky))]
    n = sum(t != thang[3] for t in thang)
    return [{"ma": "tuan_haithang", "ngay": n}] if n else []


def _dem(ds: list[SoShop], ten: str) -> int | None:
    co = [getattr(s, ten) for s in ds if getattr(s, ten) is not None]
    return sum(co) if co else None


def _tyle_don(ds: list[SoShop], ten: str) -> int | None:
    """Tỷ lệ hủy (hoàn) theo số đơn = tổng ÷ tổng của các ngày có cả 02 số."""
    return _tyle(*(sum(s.tyle[ten][i] for s in ds) for i in (0, 1)))


def _dau_tong(s: dict, ky: str, x: dict | None, khoang: dict, nhom: str = "ban") -> list[dict]:
    """Dấu của shop đang lấy số từ dòng tổng tháng, tổng tuần; `x` = nguồn đã chọn của nhóm số `nhom`; `khoang` = `_khoang_tep`."""
    if not x or x["nguon"] != "tong":
        return []
    k = khoang.get((s["shop"], nhom))
    return [_ten(s) | {"ky": ky, "nap": x["nap"], "tron": x["tron"], "co": x["co_ngay"], "phaico": x["phaico"], "them": len(x["them"])} | ({"khoang": {"tu": k[0], "den": k[1]}} if k else {})]


def _khoang_tep(cn, ky: str, dong: list, thumuc) -> dict[tuple, list[str]]:
    """Tổng tuần mà tuần trong tệp lệch tuần trên màn (QĐ929) → {(shop, nhóm): [ngày đầu, ngày cuối trong tệp]}."""
    lo = {(d.shop, "qc" if d.truong in nguonso.QC else "ban"): d.lo for d in dong if d.ngay is None and d.lo} if "W" in ky else {}
    vt = ghiso.vi_tri(set(lo.values()), thumuc) if lo else {}
    lan = {i: ghiso._dung_lan(cn, vt, i) or {} for i in vt}
    return {k: v for k, i in lo.items() if (v := (lan.get(i, {}).get("khoang") or {}).get(k[0], {}).get(ky))}


def _tien(so: dict, ty: TyGia) -> dict:
    return {"goc": _goc(so), "vnd": _tron(ty.doi(so)) if so else None}


def _thieu(so: dict, ty: TyGia, *them) -> list[str]:
    return [*them, *(["tygia"] if so and ty.doi(so) is None else [])]


# ---------- shop, bộ lọc ----------

def _ds_shop(cn, thumuc) -> list[dict]:
    """Shop đã khai theo mã bền, bản mới nhất: tên, sàn, loại tiền, ngày bắt đầu (ngày khai hoặc ngày đầu tiên có số, lấy ngày sớm hơn), ngày cuối còn dùng."""
    dau = dict(cn.execute(f"SELECT s.ma, min(c.ngay) FROM chiso_shop c JOIN shop s ON s.id = c.shop_id LEFT JOIN lonap l ON l.id = c.lonap_id"
                          f" WHERE c.ngay IS NOT NULL AND {ghiso.CON.format('chiso_shop')} GROUP BY s.ma"))
    ngung = dict(cn.execute("SELECT s.ma, max(d.sua_luc) FROM dieuchinh d JOIN shop s ON s.id = d.dong_id WHERE d.bang = 'shop' AND d.truong = 'ngung' GROUP BY s.ma"))
    ra = {}
    for ma, ten, tien, tt, tu, den, san, ten_san in cn.execute(
            "SELECT s.ma, s.ten, s.tien_ma, s.trangthai, s.hieuluc_tu, s.hieuluc_den, k.loai, k.ten FROM shop s LEFT JOIN kenh k ON k.id = s.kenh_id"
            " ORDER BY s.ma, s.hieuluc_den IS NULL, coalesce(s.hieuluc_tu, ''), s.rowid"):
        cu = ra.get(ma)
        s = ra[ma] = {"shop": ma, "ten": ten or ma, "tien": tien, "san": san, "ten_san": ten_san or san, "dung": tt == "dung" and not den,
                      "tu": min([x for x in (tu, dau.get(ma), cu and cu["tu"]) if x], default=None), "den": None}
        if den:
            s["den"] = nguonso.cong(muigio.ngay_cua(den, thumuc), -1)
        elif tt == "ngung":
            s["den"] = muigio.ngay_cua(ngung[ma], thumuc) if ngung.get(ma) else dau.get(ma)
    for s in ra.values():
        s["tu"] = s["tu"] and muigio.ngay_cua(s["tu"], thumuc)
    return list(ra.values())


def _phaico(s: dict, tu: str, den: str) -> list[str]:
    """Các ngày shop phải có số trong khoảng."""
    return nguonso.day_ngay(max(tu, s["tu"] or tu), min(den, s["den"] or den))


def _ten(s: dict) -> dict:
    return {"shop": s["shop"], "ten": s["ten"]}


# ---------- so cùng kỳ ----------

def _ky_truoc(ky: str) -> str:
    tu = date.fromisoformat(nguonso.khoang(ky)[0])
    if "W" in ky:
        nam, tuan, _ = (tu - timedelta(days=7)).isocalendar()
        return f"{nam}-W{tuan:02d}"
    return (tu - timedelta(days=1)).isoformat()[:7]


def _cap_ngay(ky: str, truoc: str, den_tinh: str) -> tuple[list, list]:
    """Ngày của 02 kỳ đem so, xếp theo cặp: tháng theo số ngày trong tháng, tuần theo thứ. → (ngày cùng có ở 02 lịch, ngày chỉ có ở 01 lịch)."""
    (tu, den), (tu0, den0) = nguonso.khoang(ky), nguonso.khoang(truoc)
    nay, cu = nguonso.day_ngay(tu, den_tinh), nguonso.day_ngay(tu0, den0)
    if den_tinh < den:                                  # kỳ đang chạy: cùng số ngày đầu kỳ, kỳ trước ngắn hơn thì lấy hết
        cu = cu[:len(nay)]
    n = min(len(nay), len(cu))
    return list(zip(nay[:n], cu[:n])), [(a, None) for a in nay[n:]] + [(None, b) for b in cu[n:]]


def _vitri(x: SoShop, ky: str, i: int, cap: list, den_tinh: str) -> set[int]:
    """Thứ tự trong kỳ (0 = ngày đầu) của các ngày mà số đem so của 01 bên đã gồm."""
    lich = nguonso.day_ngay(*nguonso.khoang(ky))
    if not x.tong:
        co = {y[i] for y in cap} & x.cot.keys()
    elif x.ban["nap"] is None:                              # không rõ ngày nhận: coi như tổng gồm mọi ngày đã qua của kỳ
        co = {n for n in lich if n <= den_tinh}
    else:
        co = x.co_gmv
    return {n for n, y in enumerate(lich) if y in co}


def _cungky(ky: str, den_tinh: str, shop: list[dict], nay: dict, truoc: dict, ma_truoc: str, ty: TyGia) -> dict | None:
    """So doanh thu với kỳ trước theo 02 cách: `bo` = bỏ ngày thiếu số ở cả 02 bên, `giu` = so nguyên 02 tổng (QĐ926, QĐ929). Không shop nào có số mà bị để ra ngoài.

    01 kỳ chưa có số trong các ngày đem so: kỳ đó là 0, nêu ở `bang0` (QĐ944, QĐ945); `ngay_dau` = số ngày đầu kỳ đem so khi các ngày sau của kỳ đó có số.
    Tổng cả kỳ không cắt được theo ngày, hoặc 02 kỳ không có cặp ngày nào chung: cả 02 cách so nguyên số đang có (QĐ949); bên có ít ngày hơn nêu ở `it_ngay`.
    `ngay_thieu` = số cặp shop + ngày bị `bo` bỏ; bằng 0 thì 02 cách bằng nhau."""
    cap, le = _cap_ngay(ky, ma_truoc, den_tinh)
    moi, ky2 = [*cap, *le], (ky, ma_truoc)
    cong = {c: ([], []) for c in ("bo", "giu")}
    thieu, bang0, it_ngay = 0, {"truoc": [], "nay": []}, {"truoc": [], "nay": []}
    for s in shop:
        x2 = nay[s["shop"]], truoc[s["shop"]]
        so = [[] if not x.gmv else [x.dt] if x.tong else [x.cot[y[i]] for y in moi if y[i] in x.cot] for i, x in enumerate(x2)]
        for i in (0, 1):
            cong["giu"][i].extend(so[i])
        du = [y for y in cap if all(y[i] in x.cot for i, x in enumerate(x2))]
        if all(so) and du and not any(x.tong for x in x2):
            for i, x in enumerate(x2):
                cong["bo"][i].extend(x.cot[y[i]] for y in (*du, *le) if y[i] in x.cot)
            thieu += sum((y[0] in x2[0].cot) != (y[1] in x2[1].cot) for y in cap)
            continue
        for i in (0, 1):
            cong["bo"][i].extend(so[i])
        if all(so):
            co = [_vitri(x, ky2[i], i, moi, den_tinh) for i, x in enumerate(x2)]
            for i, m in enumerate(("nay", "truoc")):
                if any(n < len(nguonso.day_ngay(*nguonso.khoang(ky2[i]))) for n in co[1 - i] - co[i]):
                    it_ngay[m].append(_ten(s) | {"so_ngay": len(co[i])})
        elif any(so):
            i = 1 if so[0] else 0
            bang0["truoc" if i else "nay"].append(_ten(s) | {"ngay_dau": sum(y[i] is not None for y in moi) if x2[i].gmv else None})
    if not any(cong["giu"]):
        return None
    ra = {"ky": ma_truoc, "ngay_thieu": thieu, "bang0": bang0, "it_ngay": it_ngay}
    for c, (x, y) in cong.items():
        tien, so = _chung(ty, _cong(*x), _cong(*y))
        if tien is None:
            return None
        ra[c] = {"tyle": 10000 if so[1] == 0 < so[0] else _tyle(so[0] - so[1], so[1]), "nay": {"tien": tien, "so": _tron(so[0])}, "truoc": {"tien": tien, "so": _tron(so[1])}}
    return ra


# ---------- cả màn ----------

def _tiendo(ky: str, tu: str, den: str, hom_nay: str) -> dict:
    """Tiến độ thời gian: số ngày đã qua ÷ số ngày của tháng. Kỳ tuần, ngày: tháng chứa ngày cuối đã qua của kỳ; kỳ chưa bắt đầu trước hôm nay: tháng chứa hôm nay."""
    moc = min(den, nguonso.cong(hom_nay, -1))
    thang = ky if len(ky) == 7 else (moc if tu < hom_nay else hom_nay if tu == hom_nay else tu)[:7]
    return {"qua": int(moc[8:]) if moc[:7] == thang else 0, "tong": calendar.monthrange(int(thang[:4]), int(thang[5:]))[1]}


def _san(ds: list[tuple[dict, dict]], ty: TyGia) -> list[dict]:
    """Tỷ trọng từng sàn: `ds` = [(shop, số tiền)]. Sàn chưa có số: `tyle` None."""
    theo = {}
    for s, so in ds:
        theo.setdefault(s["san"], []).append(so)
    theo = {san: _cong(*x) for san, x in theo.items()}
    tien, so = _chung(ty, *theo.values())
    tong = sum(so) if tien else None
    return [{"san": san, "tyle": _tyle(so[i], tong) if tien and theo[san] else None} for i, san in enumerate(theo)]


def _cau04(ds: list[tuple[dict, SoShop]], qc: dict, ads: int | None, tam_tuan: list[dict], ty: TyGia) -> dict | None:
    """Chi phí quảng cáo trên 01 đơn. 02 loại tiền: chia riêng theo số đơn của các shop cùng loại tiền; shop có lẫn 02 loại tiền thì không chia riêng được."""
    don = _dem([x for _, x in ds], "so_don")
    if not qc or not don:
        return None
    theo, lan = defaultdict(int), False
    for s, x in ds:
        tien = {t for so in (x.gmv, x.qc) for _, t in so} or {s["tien"]}
        lan |= len(tien) > 1
        theo[next(iter(tien))] += x.so_don or 0
    goc = [] if lan else [{"tien": o["tien"], "so": _tron(_chia(o["so"], theo[o["tien"]], 1))} for o in _goc(qc) if theo[o["tien"]] > 0]
    return {"goc": goc, "vnd": _tron(_chia(ty.doi(qc), don, 1)), "ads": ads, "tamtinh": _tam_quangcao([x for _, x in ds], don=True) + tam_tuan}


def _bieudo(ds: list[tuple[dict, SoShop]], lich: list[str], phai: dict, homqua: str, den: str, ty: TyGia) -> dict:
    cot = {n: _cong(*(x.cot[n] for _, x in ds if n in x.cot)) for n in lich if any(n in x.cot for _, x in ds)}
    tien, so = _chung(ty, *cot.values())
    so = dict(zip(cot, so)) if tien else {}
    cao = max(so, key=lambda n: (_tron(so[n]), -lich.index(n)), default=None)
    return {"tien": tien, "ngay": [{"ngay": n, "so": _tron(so.get(n)), "co": sum(n in x.cot and n in phai[s["shop"]] for s, x in ds), "phaico": sum(n in phai[s["shop"]] for s, _ in ds)} for n in lich],
            "homqua": _tron(so.get(homqua)) if den > homqua else None, "caonhat": cao and {"ngay": cao, "so": _tron(so[cao])},
            "binhquan": _tron(sum(so.values()) / len(so)) if so else None}


def so_lieu(cn, ky: str | None, san: str | None, shop: str | None, hom_nay: str, thumuc=None) -> dict:
    """Mọi số của màn trong 01 lần đọc. `ky` trống = tháng này."""
    ky = ky or hom_nay[:7]
    try:
        tu, den = nguonso.khoang(ky)
    except ValueError:
        raise LoiBaoCao("sai_truong", 422, truong="ky") from None
    moi = _ds_shop(cn, thumuc)
    ten_san = {s["san"]: s["ten_san"] for s in reversed(moi) if s["san"]}
    if san and san not in ten_san or shop and shop not in {s["shop"] for s in moi}:
        raise LoiBaoCao("khong_co", 404)
    homqua = nguonso.cong(hom_nay, -1)
    den_tinh = min(den, homqua) if tu <= homqua else None
    chon = [s for s in moi if (not san or s["san"] == san) and (not shop or s["shop"] == shop)]
    ma, ty = [s["shop"] for s in chon], TyGia(cn)
    dong = nguonso.doc(cn, ky, ma, thumuc) if den_tinh else []
    so, khoang = nguonso.chon(ky, dong, hom_nay), _khoang_tep(cn, ky, dong, thumuc)
    nay = {m: SoShop(ky, so, m) for m in ma}
    # shop trong màn: còn dùng trong kỳ, hoặc có số trong kỳ
    chon = [s for s in chon if nay[s["shop"]].co_so or (s["tu"] or tu) <= den and (s["dung"] or s["den"] and s["den"] >= tu)]
    ds = [(s, nay[s["shop"]]) for s in chon]
    het = [x for _, x in ds]
    lich = nguonso.day_ngay(tu, den_tinh) if den_tinh else []
    phai = {s["shop"]: set(_phaico(s, tu, den_tinh)) if den_tinh else set() for s in chon}
    cungky, truoc = None, _ky_truoc(ky)
    if den_tinh and len(ky) != 10 and truoc >= "2000":
        cu = nguonso.chon(truoc, nguonso.doc(cn, truoc, ma, thumuc), hom_nay)
        cungky = _cungky(ky, den_tinh, [s for s in moi if s["shop"] in nay], nay, {m: SoShop(truoc, cu, m) for m in ma}, truoc, ty)

    dt, gmv, huy, hoan, qc = (_cong(*(getattr(x, f) for x in het)) for f in ("dt", "gmv", "huy", "hoan", "qc"))
    hh = _cong(huy, hoan)
    tien, chia = _chung(ty, qc, dt)
    ads = _tyle(*chia) if tien and qc and dt else None
    tien_hh, chia_hh = _chung(ty, huy, hh)
    thieu_phan = [f for f, x in (("huy", huy), ("hoan", hoan)) if not x]       # ghi 0 là có số; {} là không có số nào trong kỳ
    tam_hh, san_dt = _tam_huyhoan(het), _san([(s, x.dt) for s, x in ds], ty)

    # tuần giữa 02 tháng: chỉ báo ở số đã ra VND; %Ads phải đổi VND để chia thì doanh thu cũng tính vào
    tuan_ban = [(x.ban, x.dt) for x in het]
    tuan_dt = _tam_tuan(ky, *tuan_ban) if ty.doi(dt) is not None else []
    tuan_hh = _tam_tuan(ky, *((x.ban, _cong(x.huy, x.hoan)) for x in het)) if ty.doi(hh) is not None else []
    ads_doi = ads is not None and len({t for so_ in (qc, dt) for _, t in so_}) > 1
    tuan_qc = _tam_tuan(ky, *((x.nguon_qc, x.qc) for x in het), *(tuan_ban if ads_doi else [])) if ty.doi(qc) is not None else []

    # xếp hạng: đưa doanh thu mọi shop về cùng 01 loại tiền; không đổi được thì không xếp
    tien_xh, so_xh = _chung(ty, *(x.dt for x in het))
    xep = {s["shop"]: so_xh[i] if tien_xh and x.dt else None for i, (s, x) in enumerate(ds)}
    cao = max((v for v in xep.values() if v is not None), default=0)
    xephang = []
    for s, x in sorted(ds, key=lambda o: (xep[o[0]["shop"]] is None, -(xep[o[0]["shop"]] or 0), o[0]["ten"], o[0]["shop"])):
        t, c = _chung(ty, x.qc, x.dt)
        v = xep[s["shop"]]
        xephang.append(_ten(s) | {"san": s["san"]} | _tien(x.dt, ty) | {
            "so_don": x.so_don, "ads": (ads_shop := _tyle(*c) if t and x.qc and x.dt else None), "thanh": None if x.dt and tien_xh is None else _tyle(max(v or 0, 0), cao) or 0,
            "tamtinh": _tam_huyhoan([x]) + _tam_quangcao([x]) + (_tam_tuan(ky, (x.ban, x.dt)) if ty.doi(x.dt) is not None else []), "tong": _dau_tong(s, ky, x.ban, khoang)}
            | ({"thieu_quydoi": True} if x.qc and x.dt and t is None else {})
            | ({"quangcao": _tien(x.qc, ty)} if ads_shop is not None else {}))          # %Ads của shop bấm được: màn cần 02 vế để so khớp (QĐ1092)

    thieu, co, khong_so = [], 0, []
    for s, x in ds:
        co_ngay = phai[s["shop"]] & x.co_gmv
        mat = sorted(phai[s["shop"]] - co_ngay)
        co += len(co_ngay)
        if mat:
            thieu.append(_ten(s) | {"ngay": mat})
            if not x.co_gmv:
                khong_so.append(_ten(s))
    phaico = sum(map(len, phai.values()))

    can = sorted({k for x in (gmv, hh, qc) for k in x if k[1] != VND})
    gia = [(thang, t, ty.cua(t, thang)) for thang, t in can]
    cau04 = _cau04(ds, qc, ads, tuan_qc, ty)
    co_san = sum(bool(x.gmv) for x in het)
    them = {"03": {"so": {"shop": co_san, "san": san_dt} if co_san else None}, "10": {"tiendo": _tiendo(ky, tu, den, hom_nay)},
            "04": {"so": cau04, "thieu": [*([] if qc else ["quangcao"]), *(["tygia"] if qc and (ty.doi(qc) is None) else [])]}}
    return {
        "co_dulieu": bool(cn.execute(f"SELECT 1 FROM chiso_shop c LEFT JOIN lonap l ON l.id = c.lonap_id WHERE {ghiso.CON.format('chiso_shop')} LIMIT 1").fetchone()),
        "ky": {"ma": ky, "tu": tu, "den": den, "den_tinh": den_tinh},
        "loc": {"san": [{"san": k, "ten": v} for k, v in sorted(ten_san.items(), key=lambda x: x[1])], "shop": [_ten(s) | {"san": s["san"]} for s in sorted(moi, key=lambda s: (s["ten"], s["shop"]))],
                "ky": nguonso.ky_co_so(cn, hom_nay)},
        "capnhat_luc": cn.execute("SELECT max(xong_luc) FROM lonap WHERE coalesce(trangthai, '') <> 'loaibo' AND id IN (SELECT lonap_id FROM chiso_shop UNION SELECT lonap_id FROM quangcao_tieu)").fetchone()[0],
        "tien_le": {t: docgia.SO_LE.get(t, 2) for t in sorted({VND, *(t for x in (gmv, hh, qc) for _, t in x)})},
        "tygia": {"trangthai": "thieu" if any(g is None for *_, g in gia) else "thang_truoc" if any(g[0] != t for t, _, g in gia) else "du",
                  "thang": [{"thang": t, "cap": f"{tien_}/{VND}", "gia": g and tygia.gia_chu(g[1]), "tu_thang": g and g[0]} for t, tien_, g in gia]},
        "dophu": {"co": co, "phaico": phaico, "tyle": co * 100 // phaico if phaico else None, "thieu": thieu, "khong_so": khong_so},
        "the": {
            "doanhthu": _tien(dt, ty) | {"gmv": _goc(gmv), "gmv_vnd": _tien(gmv, ty)["vnd"], "so_don": _dem(het, "so_don"), "cungky": cungky, "san": san_dt, "tamtinh": tam_hh + tuan_dt, "thieu": _thieu(dt, ty),
                                         "tong": [t for s, x in ds for t in _dau_tong(s, ky, x.ban, khoang)]},
            "quangcao": _tien(qc, ty) | {"ads": ads, "ads_gomthue": False, "san": _san([(s, x.qc) for s, x in ds], ty),
                                         "tamtinh": (tam_hh if ads is not None else []) + _tam_quangcao(het) + tuan_qc, "thieu": _thieu(qc, ty, *([] if qc else ["quangcao"])),
                                         "tong": [t for s, x in ds for t in _dau_tong(s, ky, x.nguon_qc, khoang, "qc")]},
            "huyhoan": _tien(hh, ty) | {"phan_huy": _tyle(*chia_hh) if tien_hh and hh and not thieu_phan else None, "thieu_phan": thieu_phan, "tyle_huy": _tyle_don(het, "huy"),
                                        "tyle_hoan": _tyle_don(het, "hoan"), "so_huy": _dem(het, "don_huy"), "so_hoan": _dem(het, "don_hoan"),
                                        "tamtinh": tam_hh + tuan_hh, "thieu": _thieu(hh, ty, *([] if hh else ["huyhoan"]))},
            "loinhuan": {"goc": None, "vnd": None, "thieu": ["giavon", "phisan"]}},
        "bieudo": _bieudo(ds, lich, phai, homqua, den, ty),
        "cau10": [{"ma": m, "so": None, "thieu": t} | them.get(m, {}) for m, t in CAU10],
        "xephang": xephang}


# ---------- dải vận hành ----------

def van_hanh(thumuc=None) -> dict:
    """Máy chủ, sao lưu, việc chờ duyệt, tỷ giá, việc AI đang chạy. Không theo bộ lọc của màn (T129-R2, QĐ133)."""
    cn = ketnoi.mo("Nhatky", thumuc)
    try:
        do = cn.execute("SELECT luc, tyle_ocung FROM theodoi_maychu ORDER BY luc DESC, rowid DESC LIMIT 1").fetchone()
        sao = cn.execute("SELECT chup_luc, max(coalesce(ketqua, 'loi') = 'loi') FROM saoluu WHERE loai = 'hangngay' AND chup_luc IS NOT NULL"
                         " GROUP BY chup_luc ORDER BY chup_luc DESC LIMIT 1").fetchone()
    finally:
        cn.close()
    cn = ketnoi.mo("Dulieu_Chinh", thumuc)
    try:
        cho = cn.execute("SELECT count(*) FROM cuacho WHERE trangthai IN ('moi', 'choduyet')").fetchone()[0]
        gia = cn.execute("SELECT ngay, coalesce(la_giacu, 0), ngay_giagoc FROM tygia_ngay WHERE tygia IS NOT NULL AND ngay IS NOT NULL"
                         " ORDER BY ngay DESC, coalesce(la_giacu, 0) DESC, ngay_giagoc LIMIT 1").fetchone()
    finally:
        cn.close()
    ocung = None
    if do and do[1] is not None:
        nguong = thongbao._so(thongso.doc_mot("nguong_ocung", "70", thumuc)) or 70      # cùng cách đọc ngưỡng với chuông báo
        ocung = {"tyle": _tron(Decimal(do[1]) / 100), "luc": do[0], "muc": "canhbao" if Decimal(do[1]) / 100 > nguong else "tot"}
    return {"ocung": ocung, "saoluu": sao and {"ketqua": "loi" if sao[1] else "dat", "luc": sao[0]}, "cuacho": cho,
            "tygia": gia and {"ngay": gia[2] or gia[0] if gia[1] else gia[0], "la_giacu": bool(gia[1])}, "ai": capnhat.so_viec_ai_dangchay(thumuc)}
