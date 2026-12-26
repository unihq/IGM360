"""Máy tự kiểm số vừa chép từ tệp trước khi cho ghi (0.12.9 T129-H4; QĐ903, QĐ905, QĐ35).

Nhận kết quả của `apcach.ap`, chỉ xét dòng không còn câu hỏi. Sai rõ (tiền âm, số đơn lẻ, ngày sau hôm nay…) và chỗ nghi (lệch cỡ so với số cũ,
0 đơn mà có tiền…) đều thành câu hỏi, không tự sửa số. Phép không đủ dữ liệu để chạy thì ghi là chưa so, không coi là khớp.

Mã câu hỏi thêm ở bước này: CH8 tên shop · CH3 loại tiền khác loại tiền shop đang khai · CH9 shop chưa có công ty · CH10 trước ngày hiệu lực · CH11 số có đúng
không · CH12 dòng không ghi được · CH2 nhiều cột quảng cáo mà có cột chưa rõ loại (01 câu cho cả tệp) · CH16 trùng shop
và ngày trong tệp: quảng cáo và các số còn lại xét riêng."""
from __future__ import annotations

import math
import unicodedata
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal

from maychu.dulieu.dsmorong import KHOITAO
from maychu.hethong.mohinh import cachtach, docgia, tudogop
from maychu.hethong.mohinh.apcach import CO, NGUYEN, QC, THU_TU, la_qc, tong_qc

THU_TU_HET = ("CH1", "CH2", "CH3", "CH14", "CH4", "CH5", "CH6", "CH7", "CH8", "CH16", "CH15", "CH9", "CH10", "CH11", "CH12")
assert set(THU_TU) <= set(THU_TU_HET)
TIEN = frozenset(("gmv", *QC, "giatri_huy", "giatri_hoan"))
KHOA = ("shop", "ngay", "tien_ma")
SO_TOIDA = 2 ** 53 - 1       # CTO đặt: số lớn nhất màn hình hiện đúng từng đơn vị (tính theo đơn vị nhỏ nhất của loại tiền)
LAN_NHO_TIEN, LAN_NHO_DV = 100, 30      # shop chưa đủ số cũ mà loại tiền, đơn vị lấy theo lần trả lời trước: lệch quá thì hỏi
NGAY_SO_CU = 14              # ít hơn thì chưa đủ số cũ để so cỡ
DONG_MAU, DONG_BANG, HANG_MAU, BANG_NUT = 3, 5, 5, 4
BO_TRUNG_SO = "CH15::bo"      # các ngày đã bỏ vì số giống hết số đã có: {"dong": [[phần, shop, ngày]]}
TONG_DU = "TONG::du"          # tổng tháng, tổng tuần mà Kho sạch đã đủ mọi ngày: chỉ để so, không ghi: {"dong": [[shop, kỳ, là quảng cáo]]}
KY = ("thang", "tuan", "mot_ngay", "tuan_shop", "so_tuan", "tuan_lech")      # các câu CH5 "ngày này là ngày thường, hay là tên của cả tuần, cả tháng"
KHONG_CONG = frozenset(("diem_shop", "so_koc"))
LAN_DU_DON, LAN_IT_DON, LAN_KHONG_DON, DU_DON = 3, 10, 30, 10


DEM = frozenset(cachtach.KHUON["chiso_shop_ngay"][2]) - TIEN      # số đếm: đơn, video, KOC, điểm shop


def co_hang_tong(so: list) -> bool:
    """Có ngày trùng mà 01 hàng bằng tổng các hàng còn lại: hàng tổng nằm lẫn vào, hoặc hàng chép lại, cộng nữa là gấp đôi. 01 ngày là đủ, vì hàng tổng có thể
    thiếu hoặc gõ sai ở ngày khác. Xét theo số tiền, vì số đơn nhỏ dễ tình cờ bằng nhau; bảng không có số tiền nào mới xét số đơn. Ngày toàn số 0 không nói lên gì.
    `so` = [(shop, ngày, các hàng)], số của từng hàng ở phần tử thứ 05."""
    ngay = [[{f: Decimal(v) for f, v in x[4]} for x in ds] for _, _, ds in so]
    co = {f for ds in ngay for x in ds for f in x}
    bang = lambda ds, f: any(z.get(f) for z in ds) and any(abs(2 * x[f] - sum(z.get(f, 0) for z in ds)) <= CO for x in ds if f in x)
    return any(bang(ds, f) for f in co - DEM or co for ds in ngay) or any(_tong_lam_tron([[x[f] for x in ds if x.get(f)] for ds in ngay]) for f in co - DEM or co)


def _tong_lam_tron(ngay: list[list[Decimal]]) -> bool:
    """Hàng tổng đã làm tròn, hoặc các hàng con đã làm tròn: hàng lớn nhất lệch tổng các hàng còn lại không quá nửa đơn vị cuối của chính nó cộng nửa đơn vị
    cuối của từng hàng con. Đơn vị cuối = chữ số cuối khác 0, xét chung mọi ngày; của hàng tổng thì lấy cái hay gặp nhất. Độ lệch cho phép dưới 0,1% thì 01 ngày là đủ; lớn hơn thì phải quá nửa số ngày,
    và khả năng tình cờ trúng ở từng ấy ngày (mỗi ngày 2 × độ lệch / số tiền, nhân lại) dưới 1%."""
    ds = [(max(o), sorted(o)[:-1]) for o in ngay if len(o) > 1 and min(o) > 0]
    if not ds:
        return False
    so_mu = lambda v: v.normalize().as_tuple().exponent
    mu = [so_mu(x) for x, _ in ds]
    lon, con = (Decimal(1).scaleb(e) for e in (max(sorted(set(mu)), key=mu.count), min(so_mu(v) for _, y in ds for v in y)))
    cho = [(lon + len(y) * con) / 2 for _, y in ds]
    trung = [abs(x - sum(y)) <= c for (x, y), c in zip(ds, cho)]
    return any(t and c * 1000 <= x for t, c, (x, _) in zip(trung, cho, ds)) or (
        2 * sum(trung) > len(ds) and math.prod(min(1, 2 * c / x) for t, c, (x, _) in zip(trung, cho, ds) if t) < Decimal("0.01"))


def ten_gon(s: str) -> str:
    """Tên shop để so: chỉ bỏ khác biệt khoảng trắng và cách mã hóa dấu. Khác hoa thường, sai 01 chữ là tên lạ, phải hỏi."""
    return " ".join(unicodedata.normalize("NFC", s).split())


def ds_tien(shop) -> tuple[str, ...]:
    """Các loại tiền Kho sạch đang nhận (thông số `ds_tien`), đi kèm phần khai shop."""
    return tuple(next((s["ds_tien"] for s in shop if s.get("ds_tien")), KHOITAO["ds_tien"]))


class _Kiem:
    def __init__(self, kq: dict, shop, so_cu, tra_loi, hom_nay):
        self.kq, self.tl, self.hom_nay = kq, tra_loi or {}, hom_nay
        self.shop = {str(s.get("ma") or i): {**s, "ma": str(s.get("ma") or i)} for i, s in enumerate(shop, 1)}
        self.ten: dict[str, list] = defaultdict(list)
        for s in self.shop.values():
            for t in dict.fromkeys(ten_gon(x) for x in (s["ten"], *(s.get("ten_khac") or ()))):
                self.ten[t].append(s)
        self.cu = {}
        for x in so_cu or ():
            for s in ([self.shop[str(x["ma"])]] if str(x.get("ma")) in self.shop else self.ten.get(ten_gon(x.get("shop") or ""), ())):
                self.cu[s["ma"]] = x
        self.cau: dict[str, dict] = {}
        self.cho: set[tuple] = set()
        self.ngay_cho: set[tuple] = set()       # (ngày, shop) của các hàng để chờ
        self.ly_cho: dict[tuple, str] = {}      # (trang, hàng, nhóm) để chờ → mã câu đã trả lời "để chờ"
        self.cho_cua = {i: set(x) for i, x in (kq.get("cho_cua") or {}).items()}          # mã câu → các dòng có số nằm lại vì câu đó để chờ
        self.cot_trung: dict[tuple, tuple] = {}          # cột quảng cáo chưa rõ loại ở các bảng chép lại nhau → khóa chung
        self.dong = [(k["trang"], d) for k in kq["khoi"] for d in k["dong"]]
        self.phan = {id(d): k for k in kq["khoi"] for x in ("dong", "cho_dong") for d in k.get(x) or ()}
        self.bao = kq["bao"]
        self.san: tuple | None = None          # bảng tra sẵn của `_theo_dv`
        self.lai_cot: dict = {}                # {mã shop: {phần: khóa các cột tiền được chọn lại đơn vị}} khi chỉ vài cột của shop đó lệch cỡ
        self.khong_du: set[tuple] = set()       # (phần, nhóm quảng cáo hay không) có hàng trùng không ghi: hàng tổng của tệp không còn là tổng số sẽ ghi
        self.dang_hoi: list[dict] = []
        self.ky_go: dict[str, dict] = {}       # như `ky_mau`, cho kỳ người nạp gõ: {id câu CH5 về kỳ[@mã shop]: {chon, mau}}, nhớ sang tệp sau như bấm nút
        self.ky_nho: list[tuple] = []          # (cách hiểu kỳ lấy từ tệp trước, các dòng): màn phải nêu
        self.ky_mau: dict[str, str] = {}        # {id câu CH5 về kỳ: dấu của các ngày}: để tệp sau cùng bố cục biết câu đã nhớ còn áp được không
        self.td = tudogop.cua_may(self.tl)      # (trang, hàng, nhóm) → việc người nạp đã gõ cho dòng đó
        self.la_ngay: list[tuple] = []          # (phần, các ngày) có từ 02 ngày, không dấu hiệu gì là tên của tuần, của tháng
        self.doi_tong: list[dict] = []          # tổng tháng, tổng tuần không ghi vì đã có số ngày: chỉ để so

    # ---- câu hỏi, dòng còn lại
    def hoi(self, ma: str, khoa: str, ds: list, cot=(), chon=(), chi_qc: bool = False, chi=(), **them) -> None:
        """Các dòng `ds` vào 01 câu và ra khỏi phần được nhận. Đã trả lời "để chờ" thì chờ, không hỏi nữa; `chi_qc` = chỉ số quảng cáo chờ, số bán cùng dòng vẫn ghi; `chi` = chỉ
        các chỉ số đó chờ (QĐ956)."""
        if not ds:
            return
        i = f"{ma}::{khoa}"
        nghi = {f.partition("@")[0] for f in chi or cot}          # số đang nghi; nghi shop, ngày thì không biết đặt số vào đâu: cả dòng
        chi = tuple(sorted({f for _, d in ds for f in d["gt"] if f.partition("@")[0] in nghi})) if nghi and not nghi & set(KHOA) and not chi_qc else ()
        if (chi_qc or chi) and (self.tl.get(i) or {}).get("chon") == "de_cho":
            self._de_cho(ds, i)
            self.ly_cho.update(self._khoa(ds, ma))
            self._bo_so(ds, chi) if chi else self._bo_nhom([(d, True) for _, d in ds])
            return
        bo = {id(d) for _, d in ds}
        self.dong = [x for x in self.dong if id(x[1]) not in bo]
        if (self.tl.get(i) or {}).get("chon") == "de_cho":
            self._de_cho(ds, i)
            self.ly_cho.update(self._khoa(ds, ma))
            return
        self.dang_hoi += [d for _, d in ds]
        q = self.cau.setdefault(i, {"id": i, "ma": ma, "trang": ds[0][0], "theo_trang": defaultdict(set), "cot": set(), "chon": list(chon), "so_dong": 0, "ds": [], "nghi": sorted(nghi), **them})
        q["so_dong"] += len(ds)
        q["ds"] += [d for _, d in ds]
        for t, d in ds:
            q["theo_trang"][t].add(d["hang"])
            q["cot"] |= {docgia_cot(d, f) for f in cot} - {None}

    @staticmethod
    def _khoa(ds: list, ma=None) -> dict[tuple, str]:
        return {(t, d["hang"], d["nhom"]): ma for t, d in ds}

    def _de_cho(self, ds: list, cau: str | None = None) -> None:
        self.cho.update(self._khoa(ds))
        if cau:          # dòng đã cộng từ nhiều hàng: đủ các hàng đó
            self.cho_cua.setdefault(cau, set()).update((t, r, d["nhom"]) for t, d in ds for r in {d["hang"], *(x for x, _ in d.get("nguon", ()))})
        self.ngay_cho |= {(self.ngay(d), d["shop_ma"]) for _, d in ds if d.get("shop_ma") and self.ngay(d)}

    def tra(self, ma: str, khoa: str):
        return (self.tl.get(f"{ma}::{khoa}") or {}).get("chon")

    def nhom(self, khoa) -> dict:
        ra = defaultdict(list)
        for x in self.dong:
            if (k := khoa(x[1])) is not None:
                ra[k].append(x)
        return ra

    # ---- từng phép
    def chay(self) -> dict:
        if self.td:
            self._go_tay()
        self._shop()
        self._tien_la()
        self._o_cho()
        self._ky_san()
        self._ky_dai()
        self._tuan_lech()
        self._tong_doi()
        self._trung()
        self._quang_cao()
        self._bo_dong()
        self._khai()
        self._chon_lai()
        self._tien_go()
        self._so_go_lai()
        self._khoang()
        self._lech()
        self._cung_co()
        con = {id(d) for _, d in self.dong}
        for k in self.kq["khoi"]:
            k["dong"] = [d for d in k["dong"] if id(d) in con]
        cau = [*self.kq["cau"]]
        for q in self.cau.values():
            tt = {t: sorted(h) for t, h in q["theo_trang"].items()}
            cau.append(q | {"theo_trang": tt, "hang": sorted({r for h in tt.values() for r in h}), "cot": sorted(q["cot"], key=lambda c: (len(c), c))})
        cau.sort(key=lambda q: THU_TU_HET.index(q["ma"]))
        return self.kq | {"cau": cau, "bao": self.bao, "khong_du": self.khong_du, "lai_cot": self.lai_cot, "dang_hoi": self.dang_hoi, "cho_cua": self.cho_cua, "ky_mau": self.ky_mau, "ky_go": self.ky_go, "ky_nho": self.ky_nho, "doi_tong": self.doi_tong, "la_ngay": self.la_ngay, "ly_cho": self.ly_cho, "ngay_cho": self.ngay_cho, "cho": sorted({*map(tuple, self.kq["cho"]), *self.cho}), "ghi_duoc": not cau and not self.kq["chua_doc"]}

    def _go_tay(self) -> None:
        """Câu gõ tự do đã nhận, từng dòng: bỏ hàng, để chờ, shop, ngày, số. Làm trước mọi phép kiểm, nên dòng nào còn chỗ chưa rõ thì vẫn bị hỏi."""
        bo, cho = [], []
        for t, d in self.dong:
            if not (v := self.td.get((t, d["hang"], d["nhom"]))):
                continue
            if tudogop.bo_qua(v):
                (cho if v.get("cho") else bo).append((t, d))
                if v.get("cho"):          # rời trước bước nhận tên shop: ghi riêng để biết tệp có ngày đó của shop nào (QĐ956)
                    d["shop_cho"] = s[0] if isinstance(s := v.get("shop"), list) and s[0] in self.shop else self._shop_cho(d)
                continue
            if isinstance(s := v.get("shop"), list) and s[0] in self.shop:
                d["shop"], d["shop_ma"], d["shop_go"] = self.shop[s[0]]["ten"], s[0], True
                if not (d["gt"].get("shop") or (None,))[0]:
                    d["gt"]["shop"] = (s[1], None, None)
            if not self.ngay(d) and v.get("ngay") not in (None, "tren"):
                d["gt"]["ngay"] = (v["ngay"], None, None)
            d |= {f"{x}_go": v[x] for x in ("qc", "ky") if x in v}
            for f, (gia, tien, _, cot, tran, _) in tudogop.so_go(v).items():
                d["gt"][f] = (Decimal(gia), None, (d["gt"].get(f) or (None, None, None))[2])
                d["so"], d["so_go"] = True, {**d.get("so_go", {}), f: Decimal(gia)}
                d["so_xet"] = [*d.get("so_xet", ()), (f, cot, tran, d)]
                d["tien_go"] = d.get("tien_go", set()) | ({tien} - {None} if f in TIEN else set())
                self.khong_du.add((self.phan[id(d)].get("i"), la_qc(f)))
            if not d.get("tien_ma") and len(d.get("tien_go") or ()) == 1 and {f for f, x in d["gt"].items() if f in TIEN and x[0] is not None} <= {*d["so_go"]}:
                d["tien_ma"] = next(iter(d["tien_go"]))
        roi = {id(d) for _, d in (*bo, *cho)}
        self.dong = [x for x in self.dong if id(x[1]) not in roi]
        self._de_cho(cho)
        for t, d in [*self.dong]:          # gõ "Shop A để chờ" ở câu của bước này: chỉ các số câu đó đang nghi nằm lại (QĐ956)
            for i, y in tudogop.ds_cho_so(self.td.get((t, d["hang"], d["nhom"]))).items():
                if "::" in i and (chi := tudogop.cho_so(d, y)):
                    self._de_cho([(t, d)], i)
                    self.ly_cho.update(self._khoa([(t, d)], y["ma"]))
                    self._bo_so([(t, d)], chi)
        self._tien_go()
        self.ly_cho.update({z: v["cho"] for z, v in self.td.items() if v.get("cho")})
        self.khong_du |= {(self.phan[i].get("i"), qc) for i in roi for qc in (False, True)}
        if n := sum(v.get("lay") is False for v in self.td.values()):
            self._bao_bo(n, [(d, qc) for _, d in bo for qc in (False, True)])

    def _tien_go(self) -> None:
        """Số gõ kèm loại tiền khác loại tiền của dòng, hoặc dòng có số tiền gõ mà chưa rõ loại tiền: không ghi, hỏi lại số, trừ số đã để chờ (QĐ956). Số gõ ở cột nay là chỉ số khác thì `_so_go_lai` hỏi."""
        if self.td:
            sai = lambda d: any(f in TIEN and f in d["gt"] for f in {*(d.get("so_go") or ())} - self._cot_doi(d)) and (not d.get("tien_ma") or d["tien_go"] - {d["tien_ma"]})
            self.hoi("CH12", "tien_khac", [x for x in self.dong if sai(x[1])], TIEN, ly="tien_khac")

    def _cot_doi(self, d: dict) -> set:
        """Các chỉ số đã gõ thay ở cột mà cột đó nay là chỉ số khác."""
        cot = defaultdict(set)
        for c in self.phan[id(d)].get("cot") or () if d.get("so_xet") else ():
            cot[c["cot"]].add(c["truong"].partition("@")[0])
        return {f for f, c, *_ in d.get("so_xet") or () if cot[c] and f not in cot[c]}

    def _so_go_lai(self) -> None:
        """Số gõ thay được xét lại theo đơn vị và nghĩa cột đang dùng, nên gõ số trước hay trả lời câu kia trước đều ra như nhau (QĐ915): số gõ không kèm đơn vị mà cột nay
        nhân lên, hoặc cột của ô đó nay là chỉ số khác, thì hiểu được 02 cách: hỏi lại, chỉ số đó chờ."""
        if not self.td:
            return
        hoi = defaultdict(list)
        for x in self.dong:
            k = self.phan[id(x[1])]
            for f, cot, tran, d in x[1].get("so_xet") or ():
                if f not in d["gt"]:          # số đó đã để chờ: không hỏi lại (QĐ956)
                    continue
                nay = {c["truong"].partition("@")[0] for c in k.get("cot") or () if c["cot"] == cot}
                if nay and f not in nay:
                    hoi["cot_khac", f].append((x, d, cot, moi if len(nay) == 1 and self._doi_duoc(d, moi := next(iter(nay)), cot, tran) else None))
                elif tran and f in TIEN and (n := int(tudogop.don_vi_o(k, d, f, self.tl) * x[1].get("dv_lai", {}).get(f, 1))) != 1:
                    hoi["don_vi_khac", f].append((x, d, cot, n))
        for (ly, f), ds in sorted(hoi.items()):
            con = {id(d) for _, d in self.dong}
            ds = [y for y in ds if id(y[0][1]) in con]
            lai = {y[3] for y in ds}            # cách hiểu còn lại: đơn vị, nghĩa mới của cột; các ô khác nhau thì không có nút chọn chung
            self.hoi("CH12", f"{ly}:{f}", list({id(y[0][1]): y[0] for y in ds}.values()), (f,), ly=ly, chi=(f,), o_go=[(x[0], d["hang"], d["nhom"]) for x, d, *_ in ds], gia_go=[d["so_go"][f] for _, d, *_ in ds], cot_go=sorted({y[2] for y in ds}), lai=lai.pop() if len(lai) == 1 else None)

    @staticmethod
    def _doi_duoc(d: dict, f: str, cot: str, tran: bool) -> bool:
        """Số đã gõ ở cột `cot` có chuyển sang nghĩa mới `f` của cột đó được không: không đè số đã gõ, số của cột khác; số đếm thì phải gõ trần, là số nguyên."""
        o = d["gt"].get(f)
        if f in (d.get("so_go") or ()) or o and o[0] is not None and (not o[2] or tudogop.chu_cot(o[2][1]) != cot):
            return False
        return f in TIEN or f in DEM and tran and all(g % 1 == 0 for y, c, _, z in d["so_xet"] if c == cot and z is d and (g := d["so_go"].get(y)) is not None)

    def _shop(self) -> None:
        """CH8: tên đúng từng chữ với 01 shop thì nhận; tên lạ, trùng 02 shop, hoặc có số sau ngày shop ngừng thì hỏi."""
        for ten, ds in self.nhom(lambda d: ten_gon(str(d["gt"]["shop"][0])) if "shop" in d["gt"] and not d.get("shop_go") else None).items():
            co = self.ten.get(ten, [])
            chon = self.shop.get(str(self.tra("CH8", ten)))
            s = chon or (co[0] if len(co) == 1 else None)
            if s is None:
                self.hoi("CH8", ten, ds, ("shop",), ten=ten, ly="trung_ten" if co else "ten_la")
                continue
            for _, d in ds:
                d["shop"], d["shop_ma"] = s["ten"], s["ma"]
            if s.get("ngung") and self.tra("CH8", ten + ":ngung") != "dung" and chon is None:
                self.hoi("CH8", ten + ":ngung", [x for x in ds if (n := self.dau_cuoi(x[1])) and n[0] > s["ngung"]], ("shop", "ngay"), ("dung",), ten=ten, ly="da_ngung")

    def _tien_la(self) -> None:
        """Tệp ghi rõ loại tiền mà Kho sạch chưa nhận: hàng nằm chờ, không hỏi đổi sang loại khác (500 THB thành 500 MYR là sai tiền). Hàng chỉ có số đếm thì
        không có loại tiền, vẫn ghi."""
        ghi = ds_tien(self.shop.values())
        for (tien, ma), ds in self.nhom(lambda d: (d["tien_ma"], d.get("shop_ma")) if d.get("tien_ma") not in (None, *ghi) else None).items():
            bo = {id(d) for _, d in ds}
            self.dong = [x for x in self.dong if id(x[1]) not in bo]
            self._de_cho(ds)
            self.ly_cho.update(self._khoa(ds, "CH3"))
            self.khong_du |= {(self.phan[i].get("i"), qc) for i in bo for qc in (False, True)}
            self.bao.append({"ma": "tien-chua-ghi", "trang": "", "hang": [], "tien": tien, "shop": ma, "so_dong": len(ds), "cac_trang": sorted({t for t, _ in ds})})

    @staticmethod
    def ngay(d: dict) -> str | None:
        """Kỳ của dòng: 2026-11-05, 2026-W49, 2026-11."""
        return (d["gt"].get("ngay") or (None,))[0]

    @classmethod
    def dau_cuoi(cls, d: dict) -> tuple[str, str] | None:
        return docgia.dau_cuoi(cls.ngay(d) or "")

    @staticmethod
    def _dat_ky(d: dict, ky: str) -> None:
        d["gt"] = d["gt"] | {"ngay": (ky, *d["gt"]["ngay"][1:])}

    def _bo_ky(self, ma: str, ds: list, **them) -> None:
        """Dòng có kỳ chưa ghi được: ra khỏi phần sẽ ghi, màn báo rõ."""
        if ds:
            bo = {id(d) for _, d in ds}
            self.dong = [x for x in self.dong if id(x[1]) not in bo]
            self.khong_du |= {(self.phan[id(d)].get("i"), qc) for _, d in ds for qc in (False, True)}
            self.bao.append({"ma": ma, "trang": ds[0][0], "hang": sorted({d["hang"] for _, d in ds})[:HANG_MAU], "so_dong": len(ds),
                             "ky": list(dict.fromkeys(self.ngay(d).lstrip("~") for _, d in ds))[:HANG_MAU], **them})

    def _ky_san(self) -> None:
        """Kỳ tệp đã ghi rõ: quý, năm, khoảng dài hơn 01 tuần mà không trọn tháng thì chưa ghi; chỉ ghi số tuần thì hỏi khoảng ngày (mỗi nơi đánh số một kiểu)."""
        dai = lambda n: n.startswith("~") or "/" in n and (x := docgia.dau_cuoi(n)) and (date.fromisoformat(x[1]) - date.fromisoformat(x[0])).days > 6
        self._bo_ky("ky-khac", [x for x in self.dong if (n := self.ngay(x[1])) and dai(n)])
        if ds := [x for x in self.dong if (self.ngay(x[1]) or "").startswith("W")]:
            self._hoi_ky("tep:so_tuan", ds, "so_tuan", {self.ngay(d) for _, d in ds})

    def _tuan_lech(self) -> None:
        """Tuần trong tệp không phải thứ Hai tới Chủ nhật (QĐ929): hỏi 01 câu; ghi vào tuần trùng nhiều ngày nhất, 02 tuần của tệp cùng rơi vào 01 tuần thì chỉ
        ghi tuần trùng nhiều ngày hơn."""
        if not (ds := [x for x in self.dong if "/" in (self.ngay(x[1]) or "")]):
            return
        chon = self.tra("CH5", "tep:tuan_lech")
        if chon == "khong_ghi":
            self._bo_ky("ky-khac", ds)
            return
        if chon != "ghi_tuan":
            ky = sorted({self.ngay(d) for _, d in ds})
            self.hoi("CH5", "tep:tuan_lech", ds, ("ngay",), ("ghi_tuan", "khong_ghi"), ly="tuan_lech", ngay_ky=ky, khoang={"ghi_tuan": docgia.khoang(self._tuan_gan(ky[0])[1])})
            return
        nhom = defaultdict(lambda: defaultdict(list))
        for t, d in ds:
            n = self.ngay(d)
            so, tuan = self._tuan_gan(n)
            d["khoang"] = list(docgia.dau_cuoi(n))
            nhom[d.get("shop_ma"), tuan, self.phan[id(d)].get("i")][-so, n].append((t, d))
        for t, d in self.dong:
            if (n := self.ngay(d)) and "W" in n and (k := (d.get("shop_ma"), n, self.phan[id(d)].get("i"))) in nhom:
                nhom[k][-7, n].append((t, d))
        self._bo_ky("tuan-trung", [x for o in nhom.values() for k in sorted(o)[1:] for x in o[k]])
        for (_, tuan, _), o in nhom.items():
            for _, d in o[min(o)]:
                self._dat_ky(d, tuan)

    @staticmethod
    def _tuan_gan(ky: str) -> tuple[int, str]:
        """(số ngày trùng, tuần thứ Hai tới Chủ nhật trùng nhiều ngày nhất) của 01 khoảng ngày tối đa 07 ngày."""
        a, b = (date.fromisoformat(x) for x in docgia.dau_cuoi(ky))
        dem = Counter(docgia.tuan_cua((a + timedelta(i)).isoformat()) for i in range((b - a).days + 1))
        tuan = min(dem, key=lambda t: (-dem[t], t))
        return dem[tuan], tuan

    def _tong_doi(self) -> None:
        """Tổng tháng, tổng tuần của shop đã có số ngày của chính kỳ đó, trong tệp (QĐ936) hoặc đủ mọi ngày ở Kho sạch: chỉ để so, không ghi. Xét riêng số
        bán hàng và quảng cáo, theo số ngày thật trong tệp chứ không theo cách AI xếp bảng. Bán hàng xét đúng số đem so như `nguonso`: 01 trong 02 bên có
        GMV thì ngày phải có GMV, không bên nào có thì số đơn; ngày chỉ có số đơn, số video không thay được doanh số của tháng."""
        tong = [(t, d) for t, d in self.dong if d.get("shop_ma") and (n := self.ngay(d)) and docgia.la_tong(n)]
        if not tong:
            return
        co = lambda d, qc: {f: x[0] for f, x in d["gt"].items() if f not in KHOA and la_qc(f) == qc and x[0] is not None}
        ngay = defaultdict(lambda: defaultdict(set))
        for k in self.kq["khoi"]:
            for d in (d for x in ("dong", "hoi_dong", "cho_dong") for d in k.get(x) or ()):
                if (n := self.ngay(d)) and len(n) == 10 and (s := d.get("shop_ma") or self._shop_cho(d)):
                    for qc in (False, True):
                        if so := co(d, qc):
                            ngay[s, qc][n] |= so.keys()
        cua_ky = defaultdict(set)
        for _, d in tong:
            for qc in (False, True):
                cua_ky[d["shop_ma"], self.ngay(d), qc] |= co(d, qc).keys()

        def co_ngay(s: str, ky: str, qc: bool) -> bool:
            tu, den = docgia.khoang(ky)
            ds = [f for n, f in ngay[s, qc].items() if tu <= n <= den]
            so_sanh = None if qc else next((f for f in ("gmv", "so_don") if f in set().union(cua_ky[s, ky, qc], *ds)), None)
            return any(so_sanh is None or so_sanh in f for f in ds)
        du = {tuple(x) for x in (self.tl.get(TONG_DU) or {}).get("dong", ())}
        for t, d in tong:
            ky, s = self.ngay(d), d["shop_ma"]
            for qc in (False, True):
                trong_tep = co_ngay(s, ky, qc)
                if not (so := co(d, qc)) or not trong_tep and (s, ky, qc) not in du:
                    continue
                self.doi_tong.append({"shop": s, "ky": ky, "qc": qc, "trang": t, "hang": d["hang"], "nhom": d["nhom"], "tien": d.get("tien_ma"), "so": so, "trong_tep": trong_tep, "khoang": d.get("khoang")})
                self.khong_du.add((self.phan[id(d)].get("i"), qc))
                d["gt"] = {f: x for f, x in d["gt"].items() if f not in so}
        bo = {id(d) for _, d in tong if not co(d, False) and not co(d, True)}
        self.dong = [x for x in self.dong if id(x[1]) not in bo]

    def _shop_cho(self, d: dict) -> str | None:
        """Shop của dòng chưa qua bước nhận tên."""
        if "shop" not in d["gt"]:
            return None
        ten = ten_gon(str(d["gt"]["shop"][0]))
        co, chon = self.ten.get(ten, []), self.tra("CH8", ten)
        return co[0]["ma"] if len(co) == 1 else chon if chon in self.shop else None

    def _ky_dai(self) -> None:
        """CH5: ngày trong tệp có thể là tên của cả tháng, cả tuần (`_ly_ky`). Xét cả cột ngày của từng bảng, kể cả hàng ghi số 0. Ghi thẳng thì số cả kỳ
        dồn vào 01 ngày nên phải hỏi."""
        ten, ve, ngay, khai, mo = {}, {}, defaultdict(set), {}, set()
        la_ngay = lambda d: len(self.ngay(d) or "") == 10
        for k in sorted(self.kq["khoi"], key=lambda k: isinstance(k["i"], str)):      # hàng ngoài bảng (phần "n26") đi cùng bảng cùng trang, cùng tên cột
            i, x = k["i"], self._ten_cot(k)
            ve[i] = i = next((j for j, y in ten.items() if isinstance(i, str) and y == (k["trang"], x)), i)
            ten[i] = k["trang"], x
            khai.setdefault(i, k.get("loai_ky"))
            if any(q["ma"] == "CH5" and q["id"].startswith(f"CH5:{k['trang']}:{k['i']}:") for q in self.kq["cau"]):          # còn ngày chưa rõ là ngày nào: chưa biết bảng có mấy ngày
                mo.add(i)
            if n := {self.ngay(d) for y in ("dong", "hoi_dong", "cho_dong") for d in k.get(y) or () if la_ngay(d)}:
                ngay[i] |= n
        for i in mo:
            ngay.pop(i, None)
        cua = lambda bang: [(t, d) for t, d in self.dong if la_ngay(d) and ve[self.phan[id(d)].get("i")] in bang]
        ly = {i: self._ly_ky(n) or self._ly_khai(khai[i], n) for i, n in ngay.items() if len(n) > 1}
        for i in ly:
            if ly[i]:
                self._hoi_ky(f"{i}:{ly[i]}", cua({i}), ly[i], ngay[i])
        thuong = {i for i in ly if not ly[i]}
        self.la_ngay = [(i, sorted(ngay[i])) for i in ly if not ly[i]]
        le = {i for i, n in ngay.items() if len(n) == 1 and ten[i][1] not in {ten[j][1] for j in thuong}}
        if not self._ky_le(cua(le), {n for i in le for n in ngay[i]}):
            thuong |= le
        self._ky_shop(cua(thuong | ({i for i, n in ngay.items() if len(n) == 1} - le)))
        con = defaultdict(list)
        for t, d in self.dong:
            c = d.pop("ky_go", None)
            if la_ngay(d):
                con[f"{ve[self.phan[id(d)].get('i')]}:go" + (f"@{d['shop_ma']}" if d.get("shop_ma") else "")].append((t, d, c))
        for khoa, ds in con.items():
            self._ky_go(khoa, ds)

    def _ky_go(self, khoa: str, ds: list) -> None:
        """Dòng của 01 shop không có dấu hiệu gì mà người nạp gõ rõ là số cả tuần, cả tháng: theo người nạp, nhớ cho tệp sau; tệp sau có các ngày khác dấu thì hỏi."""
        i, ngay, go = f"CH5::{khoa}", {self.ngay(d) for _, d, _ in ds}, {c for *_, c in ds}
        nho = (self.tl.get(i) or {}).get("chon")
        if go == {None}:
            if nho not in (None, "dung"):
                self._hoi_ky(khoa, [(t, d) for t, d, _ in ds], "thang" if nho == "thang" else "tuan", ngay)
            return
        if len(go) == 1 and (nho or go != {"ngay"}):
            c = {"ngay": "dung"}.get(c := next(iter(go)), c)
            self.ky_go[i] = {"chon": c, "mau": self._mau_ky(c, ngay)}
        for _, d, c in ds:
            if c not in (None, "ngay"):
                self._dat_ky(d, self._doi_ngay(self.ngay(d), c, False))

    def _hoi_ky(self, khoa: str, ds: list, ly: str, ngay: set, **them) -> None:
        """Hỏi, hoặc theo câu đã trả lời đổi ngày thành tuần, tháng. Câu nhớ từ tệp trước chỉ áp khi các ngày của tệp này rơi vào cùng thứ, cùng chỗ trong tháng;
        đã nhớ "đúng là ngày" thì luôn áp."""
        if not ds:
            return
        moc = self._moc_thang(ngay)
        ma = ("dung", "tuan_truoc", "tuan_sau") if ly == "so_tuan" else ("dung", "thang") if ly == "thang" else (
            "dung", "tuan_dau", *(("tuan_cuoi",) if not moc and date.fromisoformat(min(ngay)).weekday() else ()), *(("thang",) if ly == "mot_ngay" else ()))
        cua = {s: (x, {self.ngay(d) for _, d in x}) for s, x in self._theo_shop(ds, khoa).items()}
        if self.td:
            con, go = [], defaultdict(set)
            for t, d in ds:
                c = {"ngay": "dung"}.get(d.get("ky_go"), d.get("ky_go"))
                go[d.get("shop_ma")].add(c if c in ma else None)
                if c in ma:
                    self._dat_ky(d, self._doi_ngay(self.ngay(d), c, moc))
                    if c != "dung":
                        del d["ky_go"]
                else:
                    con.append((t, d))
            for s, x in go.items():             # nhớ như bấm nút: riêng từng shop, và cho cả câu khi mọi shop như nhau
                if s in cua and len(x) == 1 and (c := next(iter(x))):
                    self.ky_go[f"CH5::{khoa}@{s}"] = {"chon": c, "mau": self._mau_ky(c, cua[s][1])}
            if len(x := set().union(*go.values())) == 1 and (c := next(iter(x))):
                self.ky_go[f"CH5::{khoa}"] = {"chon": c, "mau": self._mau_ky(c, ngay)}
            if not (ds := con):
                return
        tl = self.tl.get(f"CH5::{khoa}") or {}
        c = tl.get("chon")
        nhan = c in ma and (c == "dung" or "mau" not in tl or tl["mau"] == self._mau_ky(c, ngay))
        for s, (x, n) in cua.items():              # câu nhớ riêng 01 shop đứng trên câu nhớ của cả bảng
            t, con = self.tl.get(i := f"CH5::{khoa}@{s}") or {}, {id(d) for _, d in ds}
            if not (r := t.get("chon")) or not (x := [y for y in x if id(y[1]) in con]):
                continue
            if r in ma and (r == "dung" or "mau" not in t or t["mau"] == self._mau_ky(r, n)):
                self.ky_mau[i] = self._mau_ky(r, n)
                self.ky_nho += [(r, x)] if "mau" in t else []
                for _, d in x if r != "dung" or ly == "so_tuan" else ():
                    self._dat_ky(d, self._doi_ngay(self.ngay(d), r, moc))
            elif nhan and "mau" in tl:             # các ngày của shop này nay khác dấu: hỏi riêng shop này, shop khác vẫn theo câu đã nhớ
                self.hoi("CH5", f"{khoa}@{s}", x, ("ngay",), ma, ly="tuan_shop" if ly == "tuan" else ly, ngay_ky=sorted(n), khoang={y: docgia.dau_cuoi(self._doi_ngay(min(n), y, moc)) for y in ma}, shop=s)
            else:
                continue
            bo = {id(d) for _, d in x}
            ds = [y for y in ds if id(y[1]) not in bo]
        if not ds:
            return
        if nhan:
            self.ky_nho += [(c, ds)] if "mau" in tl else []
            self.ky_mau[f"CH5::{khoa}"] = self._mau_ky(c, ngay)
            for s in {d.get("shop_ma") for _, d in ds} & {s for s in cua if f"CH5::{khoa}@{s}" in self.tl}:         # câu đã nhớ riêng shop này không còn đúng
                self.ky_go[f"CH5::{khoa}@{s}"] = {"chon": c, "mau": self._mau_ky(c, cua[s][1])}
            for _, d in ds if c != "dung" or ly == "so_tuan" else ():
                self._dat_ky(d, self._doi_ngay(self.ngay(d), c, moc))
            return
        self.hoi("CH5", khoa, ds, ("ngay",), ma, ly=ly, ngay_ky=sorted(ngay), khoang={x: docgia.dau_cuoi(self._doi_ngay(min(ngay), x, moc)) for x in ma}, **them)

    @staticmethod
    def _theo_shop(ds: list, khoa: str) -> dict:
        """{mã shop: các dòng}; câu đã riêng 01 shop thì không chia nữa."""
        ra = defaultdict(list)
        for x in ds:
            if x[1].get("shop_ma") and "@" not in khoa and not khoa.startswith("tuan_shop:"):
                ra[x[1]["shop_ma"]].append(x)
        return ra

    @staticmethod
    def _doi_ngay(n: str, chon: str, moc: bool) -> str:
        """Ngày ghi trong tệp → kỳ mà ngày đó đứng tên. `moc` = tuần tính theo ngày trong tháng (01, 08, 15, 22, 29): mỗi tuần tới trước mốc kế, mốc 29 tới
        cuối tháng."""
        if n.startswith("W"):
            so, nam = n[1:].split("/")
            dau = date.fromisocalendar(int(nam), 1, 1) + timedelta(7 * (int(so) - 1 + {"tuan_truoc": -1, "tuan_sau": 1}.get(chon, 0)))
            return docgia.tuan_cua(dau.isoformat())
        if chon == "dung" or chon == "thang":
            return n if chon == "dung" else n[:7]
        x = date.fromisoformat(n)
        a, b = (x, x + timedelta(6)) if chon == "tuan_dau" else (x - timedelta(6), x)
        if moc:
            b = min(b, date.fromisoformat(docgia.khoang(n[:7])[1]))
        return docgia.ky_cua(a.isoformat(), b.isoformat())

    @classmethod
    def _mau_ky(cls, chon: str, ngay: set) -> str:
        """Dấu của các ngày: thứ mấy, hoặc ngày nào trong tháng (ngày cuối tháng tính là như nhau)."""
        if chon == "dung" or chon in ("tuan_truoc", "tuan_sau"):
            return ""
        if chon == "thang":
            return "cuoi" if all(cls._cuoi_thang(n) for n in ngay) else "ngay" + ",".join(sorted({n[8:] for n in ngay}))
        return "moc" if cls._moc_thang(ngay) else "thu" + ",".join(sorted({str(date.fromisoformat(n).weekday()) for n in ngay}))

    @classmethod
    def _moc_thang(cls, ngay: set) -> bool:
        n = [date.fromisoformat(x) for x in ngay if len(x) == 10]
        return len(n) > 2 and len({x.weekday() for x in n}) > 1 and all(x.day % 7 == 1 for x in n)

    @staticmethod
    def _ly_khai(khai: str | None, ngay: set) -> str | None:
        """Cột đã khai là cột tháng, cột tuần mà ô ghi ngày đầy đủ, không có dấu hiệu: vẫn hỏi, trừ khi ngày quá sát nhau thì là ngày thường."""
        n = sorted(date.fromisoformat(x) for x in ngay)
        sat = len({x[:7] for x in ngay}) < len(ngay) if khai == "thang" else any((b - a).days < 7 for a, b in zip(n, n[1:]))
        return khai if khai and not sat else None

    def _ky_le(self, ds: list, ngay: set) -> bool:
        """Các bảng chỉ có 01 ngày, gom của cả tệp: vẫn 01 ngày thì hỏi 01 câu (QĐ931); từ 02 ngày thì xét như 01 bảng → có dấu hiệu không."""
        if ly := "mot_ngay" if len(ngay) == 1 else self._ly_ky(ngay):
            self._hoi_ky(f"tep:{ly}", ds, ly, ngay)
        return bool(ly)

    def _ky_shop(self, ds: list) -> None:
        """Bảng ghi theo ngày mà riêng 01 shop có từ 03 ngày, đều cùng 01 thứ: hỏi riêng shop đó (QĐ931)."""
        shop = defaultdict(list)
        for t, d in ds:
            if d.get("shop_ma"):
                shop[d["shop_ma"]].append((t, d))
        for s, x in shop.items():
            ngay = {self.ngay(d) for _, d in x}
            if len(ngay) > 2 and len({date.fromisoformat(n).weekday() for n in ngay}) == 1:
                self._hoi_ky(f"tuan_shop:{s}", x, "tuan_shop", ngay, shop=s)

    @staticmethod
    def _ten_cot(k: dict) -> tuple:
        return tuple((c.get("truong"), c.get("tieu_de")) for c in k.get("cot") or ())

    @classmethod
    def _ly_ky(cls, ngay: set) -> str | None:
        """Mọi ngày là ngày 01, hoặc đều là ngày cuối tháng → "thang"; `_la_tuan` → "tuan"."""
        if len(ngay) > 1 and (all(n.endswith("-01") for n in ngay) or all(cls._cuoi_thang(n) for n in ngay)):
            return "thang"
        return "tuan" if cls._la_tuan(ngay) else None

    @staticmethod
    def _cuoi_thang(n: str) -> bool:
        return (date.fromisoformat(n) + timedelta(1)).day == 1

    @staticmethod
    def _la_tuan(ngay: set) -> bool:
        """Cả cột ngày của 01 bảng: từ 03 ngày cùng 01 thứ (kể cả khi khuyết tuần); từ 03 ngày đều là 01, 08, 15, 22, 29 và có tháng có từ 02 ngày; hoặc
        đúng 02 ngày cách nhau 07 ngày."""
        n = [date.fromisoformat(x) for x in ngay]
        if len(n) < 3:
            return len(n) == 2 and abs((n[0] - n[1]).days) == 7
        return len({x.weekday() for x in n}) == 1 or all(x.day % 7 == 1 for x in n) and len({(x.year, x.month) for x in n}) < len(n)

    # ---- trùng shop và ngày trong tệp
    def _trung(self) -> None:
        """CH16: cùng shop, cùng ngày mà 01 trường có số ở từ 02 hàng. Xét riêng quảng cáo và các số còn lại. Giữa các bảng (trang tháng và trang gộp):
        chọn 01 bảng, không cho cộng; cả 02 loại cùng trùng ở đúng các bảng đó thì 01 câu cho cả hai. Trong 01 bảng: hàng đầu, hàng cuối hoặc cộng. Hai bảng ghi hai loại số khác nhau thì không phải là trùng. Dòng người
        nạp để chờ không kéo dòng khác của ngày đó theo: chỉ gắn shop để màn nêu ngày có thể thiếu số."""
        for k in self.kq["khoi"]:
            for d in k.get("cho_dong") or ():
                if "shop" in d["gt"]:
                    d["shop_ma"] = self._shop_cho(d)
                    self._de_cho([(k["trang"], d)])
        self._noi_cot_qc()
        lan, tiep = Counter(), True
        while tiep:
            tiep = False
            ban, ads = (self._nhom_ngay(self._nhom_trung(qc)) for qc in (False, True))
            for x in [*({False: x} for x in ban), *({True: x} for x in ads)]:
                if True in x and any(set(self._ngay_bang(x[True])) == set(self._ngay_bang(y)) for y in ban):
                    continue                        # đã đi cùng câu của doanh số
                if False in x:
                    x |= {True: y for y in ads if set(self._ngay_bang(y)) == set(self._ngay_bang(x[False]))}
                loai = "bang" if len(x) == 1 and False in x else "bang:ca" if len(x) == 2 else "bang:qc"
                lan[loai] += 1
                while self._so_cua_cau_khac(f"CH16::{loai}:{lan[loai]}", x):
                    lan[loai] += 1
                tiep = self._hoi_trung(x, "bang", f"{loai}:{lan[loai]}") or tiep
        for qc in (False, True):                    # trong 01 bảng: doanh số có thể phải cộng mà quảng cáo thì không, nên 02 câu (QĐ930)
            for i, nhom in self._nhom_hang(qc).items():
                self._hoi_trung({qc: nhom}, "hang", ("hang:qc" if qc else "hang") + f":{i}")

    def _noi_cot_qc(self) -> None:
        """Các bảng ghi trùng số bán của cùng shop, cùng ngày là bảng chép lại nhau: cột quảng cáo chưa rõ loại cùng tên ở các bảng đó là 01 khoản, phải
        chọn 01 bảng, không được cộng. Khác tên thì chưa chắc là 01 khoản: để bước quảng cáo hỏi."""
        noi = defaultdict(set)
        for ds in self._nhom_trung(False).values():
            bang = {self.phan[id(d)].get("i") for _, d in ds}
            for i in bang:
                noi[i] |= bang
        ten = {k["i"]: Counter(x[2] for f, x in (k.get("qc") or {}).items() if f not in QC[:2]) for k in self.kq["khoi"] if k.get("i") in noi}
        for k in self.kq["khoi"]:
            for f, x in (k.get("qc") or {}).items() if k.get("i") in noi else ():
                if f not in QC[:2] and x[2] and ten[k["i"]][x[2]] == 1 and any(j != k["i"] and ten[j][x[2]] == 1 for j in noi[k["i"]]):
                    self.cot_trung[k["i"], f] = ("trung", x[2])

    def _so_cua_cau_khac(self, i: str, loai: dict) -> bool:
        """Số thứ tự này là của câu đã trả lời bằng câu gõ, về các hàng khác: câu đó hết dòng thì các câu sau vẫn giữ đúng số của mình."""
        cua = ((self.tl.get(tudogop.DONG) or {}).get("cua") or {}).get(i)
        return bool(cua) and not {(t, d["hang"], d["nhom"]) for n in loai.values() for ds in n.values() for t, d in ds} & set(tudogop.mo(cua))

    def _co(self, d: dict, qc: bool) -> dict:
        """Các số của nhóm quảng cáo, hoặc nhóm còn lại → {tên để so trùng: (trường, số)}. Cột quảng cáo chưa rõ loại chỉ trùng với chính cột đó, hoặc
        cột cùng tên ở bảng chép lại (`_noi_cot_qc`); quảng cáo ghi 0 coi như không có số."""
        return {self.cot_trung.get(k := (self.phan[id(d)].get("i"), f), k) if qc and f not in QC[:2] else f: (f, x[0]) for f, x in d["gt"].items()
                if f not in KHOA and la_qc(f) == qc and x[0] is not None and (x[0] or not qc)}

    def _theo_ngay(self) -> dict:
        ra = defaultdict(list)
        for t, d in self.dong:
            if d.get("shop_ma") and self.ngay(d):
                ra[d["shop_ma"], self.ngay(d)].append((t, d))
        return {k: x for k, x in ra.items() if len(x) > 1}

    @staticmethod
    def _tien_ma(ds) -> set:
        return {d["tien_ma"] for _, d in ds if d.get("tien_ma")}

    def _nhom_trung(self, qc: bool) -> dict:
        """{(shop, ngày): [(trang, dòng)]} trùng giữa các bảng: 01 trường có số ở từ 02 bảng, hoặc các bảng ghi hai loại tiền. Chỉ gồm dòng có trùng."""
        ra = {}
        for khoa, ds in self._theo_ngay().items():
            ds, o = [(t, d) for t, d in ds if self._co(d, qc)], defaultdict(set)
            for _, d in ds:
                for f in self._co(d, qc):
                    o[f].add(self.phan[id(d)].get("i"))
            tien = len(self._tien_ma(ds)) > 1 and len({self.phan[id(d)].get("i") for _, d in ds if d.get("tien_ma")}) > 1
            if x := [(t, d) for t, d in ds if tien and d.get("tien_ma") or any(len(o[f]) > 1 for f in self._co(d, qc))]:
                ra[khoa] = x
        return ra

    def _nhom_hang(self, qc: bool) -> dict:
        """Trùng trong 01 bảng → {số thứ tự phần: {(shop, ngày): [(trang, dòng)]}}. Các bảng cùng tên cột (mỗi tháng 01 trang) là 01 bảng."""
        ra, dau = defaultdict(dict), {}
        for khoa, ds in self._theo_ngay().items():
            bang = defaultdict(list)
            for t, d in ds:
                if self._co(d, qc):
                    bang[self.phan[id(d)].get("i")].append((t, d))
            for i, x in bang.items():
                dem = Counter(f for _, d in x for f in self._co(d, qc))
                tien = len(self._tien_ma(x)) > 1
                if y := [(t, d) for t, d in x if tien and d.get("tien_ma") or any(dem[f] > 1 for f in self._co(d, qc))]:
                    k = self.phan[id(y[0][1])]
                    ten = self._ten_cot(k)
                    nhom = ra[dau.setdefault(ten, i)]
                    if khoa in nhom:                # 02 bảng cùng tên cột mà chung shop, ngày (đã chọn giữ cả): hỏi riêng
                        nhom = ra[i]
                    nhom[khoa] = y
        return ra

    def _gop_bang(self, nhom: dict) -> dict:
        """Các bảng không chung shop, ngày nào (mỗi tháng 01 trang) là 01 bảng khi hỏi → {số thứ tự phần: phần đại diện}. Chỉ gộp khi có đúng 01 cách gộp:
        bảng 1, 3 cùng ngày, bảng 2, 4 cùng ngày khác thì bảng 1 đi với 2 hay 4 đều được, không tự gộp."""
        o = self._ngay_bang(nhom)
        return {i: min(x, key=self._thu_bang) if all(not o[a] & o[b] for a in x for b in x if a != b) else i
                for x in self._lien(o, lambda a, b: not a & b) for i in x}

    def _ngay_bang(self, nhom: dict) -> dict:
        """{số thứ tự phần: các (shop, ngày) có trùng}, đúng thứ tự trong tệp."""
        o = defaultdict(set)
        for khoa, ds in nhom.items():
            for _, d in ds:
                o[self.phan[id(d)].get("i")].add(khoa)
        return dict(sorted(o.items(), key=lambda x: self._thu_bang(x[0])))

    @staticmethod
    def _thu_bang(i) -> tuple:
        return isinstance(i, str), str(i).zfill(8)

    @staticmethod
    def _lien(o: dict, noi) -> list[list]:
        """Chia các bảng thành từng nhóm nối được với nhau theo phép `noi`."""
        con, ra = list(o), []
        while con:
            x, cho = [], [con[0]]
            while cho:
                i = cho.pop()
                if i in con:
                    con.remove(i)
                    x.append(i)
                    cho += [j for j in con if noi(o[i], o[j])]
            ra.append(x)
        return ra

    def _nhom_ngay(self, nhom: dict) -> list[dict]:
        """Các bảng trùng ngày với nhau là 01 câu; nhóm bảng khác, ngày khác thì câu riêng."""
        o = self._ngay_bang(nhom)
        return [{k: ds for k, ds in nhom.items() if any(k in o[i] for i in x)} for x in self._lien(o, lambda a, b: bool(a & b))]

    def _hoi_trung(self, loai: dict, kieu: str, khoa: str) -> bool:
        """Hỏi 01 câu cho mọi ngày trùng, hoặc áp câu trả lời → còn phải xét tiếp không. `loai` = {là quảng cáo: {(shop, ngày): [(trang, dòng)]}}; mỗi
        loại số vẫn xét riêng: ngày mà bảng được chọn không có quảng cáo thì quảng cáo của bảng kia vẫn giữ."""
        nhom = {k: list({id(d): (t, d) for n in loai.values() for t, d in n.get(k, ())}.values()) for k in dict.fromkeys(k for n in loai.values() for k in n)}
        ve = self._gop_bang(nhom) if kieu == "bang" else {self.phan[id(d)].get("i"): khoa.rpartition(":")[2] for ds in nhom.values() for _, d in ds}
        phan = lambda d: ve[self.phan[id(d)].get("i")]
        dai_dien = sorted(set(ve.values()), key=self._thu_bang) if kieu == "bang" else list(dict.fromkeys(ve.values()))
        cach = {f"p{i}": i for i in dai_dien[:BANG_NUT]} if kieu == "bang" else {"dau": None, "cuoi": None, "cong": None}
        if kieu == "hang" and any(len(self._tien_ma(ds)) > 1 or any(x[1] for _, d in ds for f, x in d["gt"].items() if f not in KHOA and la_qc(f) in loai) for ds in nhom.values()):
            del cach["cong"]
        chon = self.tra("CH16", khoa)
        if chon in cach:
            bo, dem = [], 0
            for qc, ds in ((qc, ds) for qc, n in loai.items() for ds in n.values()):
                giu = self._chon_hang(ds, qc, chon, cach[chon], phan)
                bo += [(d, qc) for _, d in ds if all(d is not e for e in giu)]
                if chon == "cong":
                    dem += self._cong_hang([d for _, d in self._con(ds)], qc)
            if bo and chon != "cong":
                self._bao_bo(len({id(d) for d, _ in bo}), bo)
            if dem:
                self.bao.append({"ma": "khong-cong", "trang": "", "hang": [], "so_dong": dem})
            du = set(self.khong_du)
            self._bo_nhom(bo)
            if chon == "cong":                      # hàng gộp vào dòng đầu, không mất số nào
                self.khong_du = du
            return True
        ro = {(qc, k): self._bang_du(ds, qc, phan) for qc, n in loai.items() for k, ds in n.items()} if kieu == "bang" else {}
        if kieu == "bang" and chon == "de_cho":
            self._cho_ngay_lech(khoa, loai, ro, phan)
            return True
        tien = lambda ds: next((d["tien_ma"] for _, d in ds if d.get("tien_ma")), None)
        thu = {m: {qc: [[(f, x, d.get("tien_ma") or tien(ds)) for d in self._chon_hang(ds, qc, m, i, phan) for f, x in self._gop(ds, d, qc, m == "cong").items()]
                        for ds in n.values()] for qc, n in loai.items()} for m, i in cach.items()}
        ketqua = {}
        for m, cac in thu.items():
            ra = {"gmv": defaultdict(Decimal), "quangcao": defaultdict(Decimal), "so_don": None}
            for gts in cac.values():
                for f, v, ma in (x for gt in gts for x in self._khong_tong(gt)):
                    if f == "gmv" or la_qc(f):
                        ra["quangcao" if la_qc(f) else "gmv"][ma] += v
                    elif f == "so_don":
                        ra["so_don"] = (ra["so_don"] or 0) + v
            ketqua[m] = {x: [{"tien": t, "so": str(v)} for t, v in sorted(y.items(), key=lambda z: z[0] or "")] if isinstance(y, dict) else None if y is None else str(y) for x, y in ra.items()}
        het = [x for ds in nhom.values() for x in ds]
        khac = {k: self._bang_khac(ds, loai, phan) for k, ds in nhom.items()} if kieu == "bang" else {}
        so = [[s, n, [[t, d["hang"], str(d["nhom"]), d.get("tien_ma"), sorted((str(f), str(v)) for qc in loai for f, (_, v) in self._co(d, qc).items())] for t, d in ds]] for (s, n), ds in nhom.items()]
        goiy = self._goiy_hang(loai, thu) if kieu == "hang" else None
        so_con = [[s, n, [y for y, (_, d) in zip(x, nhom[s, n]) if self._nhan_tong(d) != "dung"] or x] for s, n, x in so]
        tong_ghi = [d for ds in nhom.values() for _, d in ds if self._nhan_tong(d) == "dung"] if kieu == "hang" else []
        hang = lambda d: {"hang": d["hang"], "ma": f"p{phan(d)}", "tien": d.get("tien_ma"), "gmv": self._so_ra(d, "gmv") if False in loai else None,
                          "so_don": self._so_ra(d, "so_don") if False in loai else None, "quangcao": str(sum(v for _, v in self._khong_tong(co.values()))) if True in loai and (co := self._co(d, True)) else None}
        xep = sorted(nhom.items(), key=lambda x: (not khac.get(x[0], (0, 0))[1], x[0][1], self.shop[x[0][0]]["ten"]))
        hien, con = xep[:DONG_BANG if khac else DONG_MAU], xep[DONG_MAU:] if kieu == "hang" else []        # ngày đã hiện thì đủ hàng, ngày chưa hiện thì nêu rõ (QĐ1089)
        may = [hang(d) for ds in nhom.values() if any(self._nhan_tong(d) == "dung" for _, d in ds) for _, d in ds if self._nhan_tong(d) != "dung"] if tong_ghi else []        # hàng con của đúng các ngày đó
        ghi, cong_ghi = [hang(d) for d in tong_ghi], lambda ds: str(sum(co)) if (co := [Decimal(v) for v in ds if v is not None]) else None
        self._hoi_nhom("CH16", khoa, [(d, qc) for qc, n in loai.items() for ds in n.values() for _, d in ds], het, list(cach), ly=kieu, ketqua=ketqua, so_ngay=len(nhom), ngay_ro=len({k for (_, k), i in ro.items() if i is not None}),
                       loai="ca_hai" if len(loai) == 2 else "quangcao" if True in loai else "banhang", goiy=None if goiy == "cong" and co_hang_tong(so_con) else goiy, so_con=so_con, nhan_dau=any(self._nhan_tong(d) == "dau" for _, d in het),
                       tong_ghi={"so_hang": len(tong_ghi), "gmv": cong_ghi(x["gmv"] for x in ghi), "quangcao": cong_ghi(x["quangcao"] for x in ghi),
                                 "may": {f: cong_ghi(x[f] for x in may) for f in ("gmv", "quangcao")}} if tong_ghi else None,
                       **(self._dem_ngay(khac) if khac else {"ngay_lech": None, "so_shop": len({s for s, _ in nhom})}), giong=bool(khac) and all(x for x, _ in khac.values()),
                       bang=[{"ma": f"p{i}", "trang": sorted({x["trang"] for x in self.kq["khoi"] if ve.get(x.get("i")) == i}, key=[x["trang"] for x in self.kq["khoi"]].index),
                              "so_dong": sum(phan(d) == i for _, d in het)} for i in dai_dien],
                       so=so,
                       dong_mau=[{"ngay": n, "shop": s, "ten": self.shop[s]["ten"], "so_hang": len(ds), "hang": [{"trang": t, **hang(d)} for t, d in (ds if kieu == "hang" else self._hang_mau_bang(ds, phan))]} | ({"lech": khac[s, n][1]} if khac else {})
                                 for (s, n), ds in hien],
                       chua_hien={"so_hang": sum(len(ds) for _, ds in con), "so_ngay": len(con), "ngay": [{"ngay": n, "ten": self.shop[s]["ten"]} for (s, n), _ in con[:DONG_MAU]]} if con else None)
        return False

    def _bang_du(self, ds: list, qc: bool, phan):
        """Số của 01 ngày ghi giống nhau ở mọi bảng, mỗi bảng 01 hàng, cùng loại tiền → bảng đầu tiên có đủ các số; còn chỗ khác nhau → None."""
        co = {phan(d): {f for f, _ in self._co(d, qc).values()} for _, d in ds}
        if len(co) < len(ds) or len(self._tien_ma(ds)) > 1 or self._bang_khac(ds, {qc: None}, phan)[1]:
            return None
        return next((i for i in sorted(co, key=self._thu_bang) if co[i] == set().union(*co.values())), None)

    def _cho_ngay_lech(self, khoa: str, loai: dict, ro: dict, phan) -> None:
        """Để chờ câu trùng bảng: chỉ ngày còn chỗ khác nhau chờ; ngày mọi bảng ghi giống nhau thì ghi 01 lần. Số bán, quảng cáo xét riêng (QĐ956)."""
        thua, cho, ngay = [], [], set()
        for qc, n in loai.items():
            for k, ds in n.items():
                if (i := ro[qc, k]) is None:
                    cho += [(t, d, qc) for t, d in ds]
                    ngay.add(k)
                else:
                    thua += [(d, qc) for _, d in ds if phan(d) != i]
        if thua:
            self._bao_bo(len({id(d) for d, _ in thua}), thua)
        self._de_cho(ds := list({id(d): (t, d) for t, d, _ in cho}.values()), f"CH16::{khoa}")
        self.ly_cho.update(self._khoa(ds, "CH16"))
        self._bo_nhom([*thua, *((d, qc) for _, d, qc in cho)])

    @staticmethod
    def _dem_ngay(khac: dict) -> dict:
        """Đếm trên mọi ngày trùng: `ngay_lech` theo cặp shop – ngày, `ngay_lich_lech` theo ngày lịch; `tu`, `den` = ngày trùng đầu, cuối."""
        lech, ky = [k for k, (_, x) in khac.items() if x], [y for _, n in khac if (y := docgia.dau_cuoi(n))]
        return {"ngay_lech": len(lech), "ngay_lich_lech": len({n for _, n in lech}), "so_shop": len({s for s, _ in khac}),
                "tu": min((a for a, _ in ky), default=None), "den": max((b for _, b in ky), default=None)}

    def _bang_khac(self, ds: list, loai: dict, phan) -> tuple[bool, list]:
        """Số của 01 ngày ở các bảng → (giống hết không, các loại số lệch). Giống hết = mỗi bảng 01 hàng, cùng các loại số, cùng số, cùng loại tiền: lấy bảng nào cũng ra một kết
        quả. Lệch = 01 loại số mà từ 02 bảng cùng có và ghi khác nhau, hoặc khác loại tiền: [{truong, hang: [{ma, trang, tien, so}]}]."""
        o, tien, trang, dem = defaultdict(lambda: defaultdict(Decimal)), {}, {}, Counter()
        for t, d in ds:
            i = phan(d)
            dem[i] += 1
            trang.setdefault(i, t)
            tien[i] = tien.get(i) or d.get("tien_ma")
            for qc in loai:
                for f, v in self._co(d, qc).values():
                    o[i][f] += v
        lech = []
        for f in dict.fromkeys(f for x in o.values() for f in x):
            co = [i for i in o if f in o[i]]
            if len({(o[i][f], tien[i] if f in TIEN else None) for i in co}) > 1:
                lech.append({"truong": f, "hang": [{"ma": f"p{i}", "trang": trang[i], "tien": tien[i] if f in TIEN else None, "so": str(o[i][f])} for i in co]})
        return not lech and len(set(map(frozenset, o.values()))) == 1 and set(dem.values()) == {1} and len(set(tien.values())) == 1, lech

    @staticmethod
    def _hang_mau_bang(ds: list, phan) -> list:
        """Các hàng đưa lên màn, đúng thứ tự trong tệp: bảng nào cũng có ít nhất 01 hàng, còn chỗ mới lấy thêm."""
        dau = {phan(d): i for i, (_, d) in reversed([*enumerate(ds)])}.values()
        chon = sorted([*sorted(dau), *(i for i in range(len(ds)) if i not in dau)][:HANG_MAU])
        return [ds[i] for i in chon]

    @staticmethod
    def _so_ra(d: dict, f: str) -> str | None:
        x = d["gt"].get(f)
        return None if not x or x[0] is None else str(x[0])

    def _nhan_tong(self, d: dict) -> str | None:
        """Dòng nằm ở hàng mang chữ tổng mà số không khớp tổng các hàng cùng ngày (`apcach._tong_ngay`)."""
        return next((x for r, x in self.phan[id(d)].get("nhan_tong") or () if r == d["hang"]), None)

    def _con(self, ds: list) -> list:
        """Các hàng để cộng: không gồm hàng ghi đúng chữ tổng."""
        return [x for x in ds if self._nhan_tong(x[1]) != "dung"] or ds

    def _chon_hang(self, ds: list, qc: bool, m: str, i, phan) -> list:
        """Các dòng được giữ: dòng của bảng đã chọn, hàng đầu hoặc hàng cuối, cùng các dòng không trùng trường nào với chúng."""
        if m == "cong":
            return [d for _, d in self._con(ds)][:1]
        if m.startswith("p"):
            dau = [(t, d) for t, d in ds if phan(d) == i]
            if not dau:                    # bảng đã chọn không có số của ngày này: giữ cả, xét tiếp
                return [d for _, d in ds]
            co, tien = {f for _, d in dau for f in self._co(d, qc)}, self._tien_ma(dau)
            return [d for _, d in ds if phan(d) == i or not (co & set(self._co(d, qc)) or d.get("tien_ma") and tien - {d["tien_ma"]})]
        giu, co, tien = [], set(), set()
        for _, d in ds if m == "dau" else reversed(ds):
            if not (co & set(self._co(d, qc)) or d.get("tien_ma") and tien - {d["tien_ma"]}):
                giu.append(d)
                co |= set(self._co(d, qc))
                tien |= {d.get("tien_ma")} - {None}
        return giu

    @staticmethod
    def _khong_tong(gt) -> list:
        """[(trường, số, …)] của 01 dòng để cộng tiền quảng cáo: đã có số từng loại thì bỏ cột tổng, cột chưa rõ loại, đúng như số sẽ ghi."""
        gt = list(gt)
        return [x for x in gt if x[0] in QC[:2] or not la_qc(x[0])] if any(x[0] in QC[:2] for x in gt) else gt

    def _gop(self, ds: list, d: dict, qc: bool, cong: bool) -> dict:
        """{trường: số} sẽ ghi từ dòng `d`; `cong` = cộng mọi dòng của ngày đó. Điểm shop, số KOC không cộng được: khác nhau thì để trống."""
        if not cong:
            return dict(self._co(d, qc).values())
        gom = defaultdict(list)
        for _, e in self._con(ds):
            for f, v in self._co(e, qc).values():
                gom[f].append(v)
        return {f: v[0] if len(set(v)) == 1 else None if f in KHONG_CONG else sum(v) for f, v in gom.items() if f in KHONG_CONG} | {f: sum(v) for f, v in gom.items() if f not in KHONG_CONG}

    def _cong_hang(self, ds: list, qc: bool) -> int:
        """Cộng các dòng cùng ngày vào dòng đầu, giữ đủ vị trí và số của từng hàng nguồn (`tung`, QĐ1030) → 1 khi dòng có ô phải để trống."""
        moi, dau = self._gop([(None, d) for d in ds], ds[0], qc, True), ds[0]
        tung = [(f, (d["hang"], d["nhom"], v, (d.get("so_go") or {}).get(f, 0))) for d in ds for f, v in self._co(d, qc).values() if f not in KHONG_CONG]
        dau["tung"] = {f: x for f, x in (dau.get("tung") or {}).items() if la_qc(f) != qc}
        for f, x in tung:
            dau["tung"].setdefault(f, []).append(x)
        for f, v in moi.items():
            goc = next(d["gt"][f] for d in ds if f in d["gt"] and d["gt"][f][0] is not None)
            dau["gt"] = dau["gt"] | {f: (v, None, goc[2])}
        if not dau.get("tien_ma") and (t := next((d["tien_ma"] for d in ds if d.get("tien_ma")), None)):          # hàng đầu không có ô tiền nào
            dau["tien_ma"] = t
        if go := {f: sum(y) for f in moi if (y := [d["so_go"][f] for d in ds if f in (d.get("so_go") or ())])}:
            dau["so_go"] = {**(dau.get("so_go") or {}), **go}
            dau["tien_go"] = set().union(*(d.get("tien_go") or () for d in ds))
            dau["so_xet"] = [y for d in ds for y in d.get("so_xet") or ()]
            dau["qc_lay"] = set().union(*(d.get("qc_lay") or () for d in ds))
        dau["nguon"] = [*dau.get("nguon", ()), *([d["hang"], qc] for d in ds)]
        return int(any(v is None for v in moi.values()))

    def _goiy_hang(self, loai: dict, thu: dict) -> str | None:
        """Hàng tổng của bảng bằng đúng kết quả của 01 cách duy nhất → gợi ý cách đó, không tự chọn."""
        khop = set(thu)
        co = False
        for k in self.kq["khoi"]:
            for _, _, f, tep, tinh, n, *_ in k.get("tong") or ():
                if n < (k.get("so_dl") or 0) or f in KHONG_CONG or f == "ngay" or (qc := la_qc(f)) not in loai:
                    continue
                nhom = loai[qc]
                het = sum(v for ds in nhom.values() for _, d in ds if self.phan[id(d)] is k for g, v in self._co(d, qc).values() if g == f)
                if not het:
                    continue
                co = True
                for m, cac in thu.items():
                    lay = sum(v for ds, gt in zip(nhom.values(), cac[qc]) if self.phan[id(ds[0][1])] is k for g, v, _ in gt if g == f and v is not None)
                    if abs(Decimal(str(tinh)) - het + lay - Decimal(str(tep))) > CO:
                        khop.discard(m)
        return next(iter(khop)) if co and len(khop) == 1 else None

    def _hoi_nhom(self, ma: str, khoa: str, bo: list, ds: list, chon: list, **them) -> None:
        """Hỏi về các nhóm số `bo` = [(dòng, là quảng cáo)]: nhóm còn lại của dòng vẫn đi tiếp. Đã trả lời "để chờ" thì các nhóm đó chờ."""
        i = f"{ma}::{khoa}"
        if self.tra(ma, khoa) == "de_cho":
            self._de_cho(ds, i)
            self.ly_cho.update(self._khoa(ds, ma))
        else:
            cot = {docgia_cot(d, f) for d, qc in bo for f, _ in self._co(d, qc).values()} - {None}
            tt = defaultdict(set)
            for t, d in ds:
                tt[t].add(d["hang"])
            self.dang_hoi += [d for _, d in ds]
            self.cau[i] = {"id": i, "ma": ma, "trang": ds[0][0], "theo_trang": tt, "cot": cot, "chon": chon, "so_dong": len(ds), "ds": [d for _, d in ds], **them}
        self._bo_nhom(bo)

    def _bo_nhom(self, bo) -> None:
        """Bỏ nhóm số trùng (`qc` = nhóm quảng cáo hay nhóm còn lại) khỏi dòng; dòng không còn số nào thì bỏ cả dòng."""
        het = set()
        self.khong_du |= {(self.phan[id(d)].get("i"), qc) for d, qc in bo}
        for d, qc in bo:
            d["gt"] = {f: x for f, x in d["gt"].items() if f in KHOA or la_qc(f) != qc}
            if all(f in KHOA or x[0] is None for f, x in d["gt"].items()):
                het.add(id(d))
        self.dong = [x for x in self.dong if id(x[1]) not in het]

    def _bo_so(self, ds: list, chi) -> None:
        """Các chỉ số `chi` của dòng nằm lại; dòng không còn số nào thì chờ cả dòng."""
        het = set()
        for _, d in ds:
            self.khong_du |= {(self.phan[id(d)].get("i"), la_qc(f)) for f in chi if f in d["gt"]}
            d["gt"] = {f: x for f, x in d["gt"].items() if f not in chi}
            if all(f in KHOA or x[0] is None for f, x in d["gt"].items()):
                het.add(id(d))
        self.dong = [x for x in self.dong if id(x[1]) not in het]

    def _o_cho(self) -> None:
        """Số để chờ mà số khác cùng dòng vẫn ghi. Ô không đọc được: màn vẫn nêu ngày đó còn số đang chờ; cùng shop, cùng ngày còn dòng khác có chung chỉ số thì
        chờ cả dòng, cộng hay lấy dòng nào chỉ hỏi khi đã đủ số."""
        o = set()
        for q in self.bao:
            if q["ma"] == "o-cho":
                self.khong_du |= {(q["phan"], la_qc(f)) for *_, f in q["dong"]}
                o |= {(q["trang"], r, g) for r, g, _ in q["dong"]} if q["cau"] == "CH12" else set()
        if not (ds := [(t, d) for t, d in self.dong if (t, d["hang"], d["nhom"]) in o]):
            return
        self._de_cho(ds)
        self.ly_cho.update(self._khoa(ds, "CH12"))
        co = lambda d: {f for f, v in d["gt"].items() if f not in KHOA and v[0] is not None}
        cung = self.nhom(lambda d: (self.ngay(d), d["shop_ma"]) if d.get("shop_ma") and self.ngay(d) else None)
        bo = {id(d) for _, d in ds if any(y is not d and co(y) & co(d) for _, y in cung.get((self.ngay(d), d.get("shop_ma")), ()))}
        self.dong = [x for x in self.dong if id(x[1]) not in bo]

    # ---- nhiều cột quảng cáo
    def _quang_cao(self) -> None:
        """Mỗi shop, mỗi ngày chỉ ghi 01 kiểu: từng loại (GMV Max, C Ads), hoặc 01 số chưa rõ loại. Có từ 02 số mà có cột chưa rõ loại thì xét trên
        cả tệp: 01 cột bằng đúng tổng các cột kia ở mọi ngày là cột tổng, không hỏi; còn lại hỏi 01 câu. Máy không tự cộng, không tự bỏ cột nào."""
        nhom = defaultdict(list)          # (shop, ngày) → [(cột, số, trang, dòng, trường)]
        for t, d in self.dong:
            if d.get("shop_ma") and self.ngay(d):
                nhom[d["shop_ma"], self.ngay(d)] += [((self.phan[id(d)].get("i"), f), x[0], t, d, f) for f, x in d["gt"].items() if la_qc(f) and x[0] is not None]
        self._gop_cot(nhom)
        ro = lambda k: k[1] in QC[:2]
        hoi, am = {}, []
        for khoa, ds in nhom.items():
            co = [x for x in ds if x[1]]
            if any(x[1] < 0 for x in co):
                am += co
            elif giu := self._qc_go(co):
                self._giu_qc(ds, giu)
            elif len(co) > 1 and not all(ro(x[0]) for x in co):
                hoi[khoa] = co
            elif ds:
                self._giu_qc(ds, co if not all(ro(x[0]) for x in co) else [x for x in ds if ro(x[0])] or ds[:1])
        self.hoi("CH12", "am", list({id(d): (t, d) for _, _, t, d, _ in am}.values()), {f for *_, f in am}, ly="am", chi=tuple({f for *_, f in am}))
        cot = {k for co in hoi.values() for k, *_ in co}
        for k in sorted(cot, key=lambda k: (ro(k), not tong_qc(self._cot_qc(k)[2]), *self._thu_tu(k))):
            if all(self._la_tong(co, k) for co in hoi.values()):
                for khoa, co in hoi.items():
                    con = [x for x in co if x[0] != k]
                    self._giu_qc(nhom[khoa], con if all(ro(x[0]) for x in con) else [x for x in co if x[0] == k], chung=not all(ro(x[0]) for x in con))
                return
        la = [k for k in cot if not ro(k)]
        if len(la) == 1 and tong_qc(self._cot_qc(la[0])[2]):
            self._tong_lech(nhom, hoi, la[0])
            return
        lan = 1
        while hoi:
            hoi = self._hoi_qc(nhom, hoi, "quangcao" if lan == 1 else f"quangcao:{lan}")
            lan += 1

    @staticmethod
    def _qc_go(co: list) -> list:
        """Người nạp gõ "lấy tổng các loại", "lấy cột tổng" cho ngày này → các ô được giữ; có từ 02 cột chưa rõ loại thì chưa biết cột nào là cột tổng."""
        cach = {x[3].get("qc_go") for x in co}
        if len(cach) != 1 or not (c := cach.pop()):
            return []
        giu = [x for x in co if (x[0][1] in QC[:2]) == (c == "lay_tong_loai")]
        return giu if c == "lay_tong_loai" or len({x[0] for x in giu}) == 1 else []

    @staticmethod
    def _la_tong(co: list, k: tuple) -> bool:
        """Cột `k` có số và bằng tổng các cột kia."""
        return any(x[0] == k for x in co) and abs(sum(x[1] if x[0] == k else -x[1] for x in co)) <= CO

    def _gop_cot(self, nhom: dict) -> None:
        """Cột cùng tên ở nhiều bảng mà không bảng nào có chung shop, ngày (mỗi tháng 01 trang) là 01 cột: hỏi chung, không hỏi từng trang."""
        o = defaultdict(set)
        for khoa, ds in nhom.items():
            for k, *_ in ds:
                o[k].add(khoa)
        self.ve, self.gom = {}, defaultdict(list)       # cột → cột đại diện; cột đại diện → các cột
        co = defaultdict(list)                          # (tên, trường khi rõ loại) → [[đại diện, các shop + ngày]]
        for k in sorted(o, key=self._thu_tu):
            ten = self._cot_qc(k)[2], k[1] if k[1] in QC[:2] else None
            x = next((x for x in co[ten] if not x[1] & o[k]), None)
            if x is None:
                co[ten].append(x := [k, set()])
            x[1].update(o[k])
            self.ve[k] = x[0]
            self.gom[x[0]].append(k)
        for khoa, ds in nhom.items():
            nhom[khoa] = [(self.ve[x[0]], *x[1:]) for x in ds]

    def _cot_qc(self, k: tuple) -> list:
        """[cột, tên cột, tên để so] của 01 cột quảng cáo (phần, trường)."""
        x = next((x for x in self.kq["khoi"] if x.get("i") == k[0]), {})
        return (x.get("qc") or {}).get(k[1]) or [k[1], None, ""]

    def _thu_tu(self, k: tuple) -> tuple:
        """Theo thứ tự phần rồi tới cột; phần máy lập thêm từ hàng ngoài bảng (mã chữ) đứng sau."""
        c = self._cot_qc(k)[0]
        return isinstance(k[0], str), str(k[0]).zfill(8), len(c), c

    def _ma_qc(self, k: tuple) -> str:
        return f"cot:{next((x['trang'] for x in self.kq['khoi'] if x.get('i') == k[0]), '')}!{self._cot_qc(k)[0]}"

    def _giu_qc(self, ds: list, giu: list, chung: bool = False) -> None:
        """Chỉ giữ các ô `giu` của 01 shop, 01 ngày. `chung` = ghi là chưa rõ loại; mỗi dòng giữ phần của mình nên cộng các dòng ra đúng 01 số."""
        chung = chung or any(x[0][1] not in QC[:2] for x in giu)
        for d in {id(x[3]): x[3] for x in ds}.values():
            lay = {f: d["gt"][f] for _, _, _, e, f in giu if e is d}
            d["gt"] = {f: x for f, x in d["gt"].items() if not la_qc(f)}
            if chung and lay:
                if d.get("so_go"):
                    d["so_go"][QC[2]] = sum(d["so_go"].get(f, 0) for f in lay)
                    d["qc_lay"] = set(lay)          # các cột thành số quảng cáo chung: lúc ghi cần để tìm lại số trong tệp
                if d.get("tung"):
                    d["tung"][QC[2]] = [x for f in lay for x in d["tung"].get(f, ())]
                lay = {QC[2]: (sum(y[0] for y in lay.values()), *next(iter(lay.values()))[1:])}
            d["gt"] |= lay

    @staticmethod
    def _cong_tien(ds) -> list:
        ra = defaultdict(Decimal)
        for _, v, _, d, _ in ds:
            ra[d.get("tien_ma")] += v
        return [{"tien": t, "so": str(v)} for t, v in sorted(ra.items(), key=lambda x: x[0] or "")]

    def _dong_mau(self, hoi: dict, so) -> list:
        ds = sorted(((n, self.shop[s]["ten"], s, co) for (s, n), co in hoi.items()), key=lambda x: x[:3])[:DONG_MAU]
        return [{"ngay": n, "shop": s, "ten": ten, "tien": co[0][3].get("tien_ma"), "so": [None if v is None else str(v) for v in so(co)]} for n, ten, s, co in ds]

    @staticmethod
    def _hang_qc(hoi: dict) -> list:
        return list({id(d): (t, d) for co in hoi.values() for _, _, t, d, _ in co}.values())

    def _tong_lech(self, nhom: dict, hoi: dict, tong: tuple) -> None:
        """Cột ghi là tổng, các cột kia đều rõ loại mà cộng không khớp: hỏi 01 câu cho các ngày lệch; ngày khớp ghi từng loại."""
        chon, co_chon = self.tra("CH11", "qc_tong"), ("lay_cot_tong", "lay_tong_loai")
        lay = lambda co, la: [x for x in co if (x[0] == tong) == la]
        lech = {k: co for k, co in hoi.items() if not self._la_tong(co, tong)}
        for k, co in hoi.items():
            if k not in lech or chon in co_chon:
                self._giu_qc(nhom[k], lay(co, k in lech and chon == "lay_cot_tong"))
        if chon in co_chon:
            return
        so = [self._cong_tien(x for co in lech.values() for x in lay(co, la)) for la in (True, False)]
        self.hoi("CH11", "qc_tong", self._hang_qc(lech), {f for co in lech.values() for *_, f in co}, co_chon, chi_qc=True, ly="qc_tong", ketqua=dict(zip(co_chon, so)),
                 dong_mau=self._dong_mau(lech, lambda co: [sum(x[1] for x in lay(co, la)) for la in (True, False)]))

    def _hoi_qc(self, nhom: dict, hoi: dict, khoa: str) -> dict:
        """Hỏi, hoặc áp câu trả lời cho các ngày `hoi` → các ngày còn phải hỏi tiếp vì cột được chọn không có số trong ngày đó."""
        cot = sorted({k for co in hoi.values() for k, *_ in co}, key=self._thu_tu)
        het = {k: [x for co in hoi.values() for x in co if x[0] == k] for k in cot}
        ro = [k for k in cot if k[1] in QC[:2]]
        la = [k for k in cot if k not in ro]
        nut = {self._ma_qc(k): [k] for k in (cot if len(cot) == 2 else [max(la, key=lambda k: sum(x[1] for x in het[k]))])}
        nut |= {"ro_loai": ro} if len(cot) > 2 and ro else {}
        nut["cong"] = cot
        trai = [m for m, ks in nut.items() if self._trai(hoi, m, ks, la)]
        chon = self.tra("CH2", khoa)
        if chon is None and (nho := self.tl.get(f"nho:CH2::{khoa}")):
            ve = {self._ma_qc(k): self._ma_qc(x) for x in cot for k in self.gom[x]}
            chon = ve.get(nho["chon"], nho["chon"])
            if chon in trai or not set(ve) <= {f"cot:{c}" for c in nho["cot"]}:       # số trái với cách đã chọn, có thêm cột: hỏi lại
                chon = None
        if chon not in nut:
            trang = lambda k: t[0] if len(t := list({self._ma_qc(x)[4:].rpartition("!")[0] for x in self.gom[k]})) == 1 else None
            self.hoi("CH2", khoa, self._hang_qc(hoi), {f for co in hoi.values() for *_, f in co}, list(nut), chi_qc=True, ly="quangcao", trai=trai,
                     ketqua={m: self._cong_tien(x for k in ks for x in het[k]) for m, ks in nut.items()},
                     qc=[{"trang": trang(k), "cot": self._cot_qc(k)[0], "tieu_de": self._cot_qc(k)[1], "loai": k[1] if k in ro else None, **s} for k in cot for s in self._cong_tien(het[k])],
                     dong_mau=self._dong_mau(hoi, lambda co: [sum(v) if (v := [x[1] for x in co if x[0] == k]) else None for k in cot]))
            return {}
        con = {}
        for k, co in hoi.items():
            if giu := [x for x in co if x[0] in nut[chon]]:
                self._giu_qc(nhom[k], giu)
            else:
                con[k] = co
        return con

    @staticmethod
    def _trai(hoi: dict, m: str, ks: list, la: list) -> bool:
        """Cách chọn trái với số: lấy 01 cột chưa rõ loại làm tổng mà có ngày cột đó nhỏ hơn tổng các cột kia; cộng cả mà có 01 cột đã bằng tổng các cột kia."""
        if m == "cong":
            return any(all(_Kiem._la_tong(co, k) for co in hoi.values()) for k in ks)
        return ks[0] in la and any(any(x[0] == ks[0] for x in co) and sum(x[1] if x[0] == ks[0] else -x[1] for x in co) < -CO for co in hoi.values())

    def _bao_bo(self, n: int, ds: list) -> None:
        """Các hàng không ghi: số hàng kèm GMV, quảng cáo bị bỏ theo từng loại tiền (QĐ935 điểm 2). `ds` = [(dòng, là phần quảng cáo)]: hàng chỉ bị bỏ phần
        quảng cáo thì GMV vẫn ghi, không nêu."""
        tien = {"gmv": defaultdict(Decimal), "quangcao": defaultdict(Decimal)}
        for d, qc in ds:
            v = [x for f, x in self._khong_tong(self._co(d, qc).values()) if qc or f == "gmv"]
            if d.get("tien_ma") and v:
                tien["quangcao" if qc else "gmv"][d["tien_ma"]] += sum(v)
        self.bao.append({"ma": "hang-bo", "trang": "", "hang": [], "so_dong": n, "tien": {k: {m: str(x) for m, x in sorted(y.items())} for k, y in tien.items()}})

    def _bo_dong(self) -> None:
        """Các ngày người nạp đã bỏ vì số giống hết số đã có (CH15): không ghi, không hỏi tiếp."""
        bo = {tuple(x) for x in (self.tl.get(BO_TRUNG_SO) or {}).get("dong", ())}
        co = lambda d: bo and (self.phan[id(d)].get("i"), d.get("shop_ma"), self.ngay(d)) in bo
        if not (ds := [d for _, d in self.dong if co(d)]):
            return
        self.khong_du |= {(self.phan[id(d)].get("i"), qc) for d in ds for qc in (False, True)}
        self._bao_bo(len(ds), [(d, qc) for d in ds for qc in (False, True)])
        self.dong = [x for x in self.dong if not co(x[1])]

    def _khai(self) -> None:
        """So với phần khai shop: loại tiền (CH3), công ty (CH9), ngày bắt đầu (CH10). Shop không có mục đó trong `shop` thì phép không chạy."""
        go = lambda x: "tien" in (self.td.get((x[0], x[1]["hang"], x[1]["nhom"])) or {})
        for ma, ds in self.nhom(lambda d: d.get("shop_ma")).items():
            s, khac = self.shop[ma], defaultdict(list)          # mỗi loại tiền tệp ghi khác phần khai 01 câu: trả lời cho hàng VND thì hàng USD giữ nguyên
            for x in ds if s.get("tien") else ():
                if x[1].get("tien_ma") and x[1]["tien_ma"] != s["tien"] and not x[1].get("tien_tl"):       # đã trả lời ở câu của bảng thì thôi
                    khac[x[1]["tien_ma"]].append(x)
            for tien, y in sorted(khac.items()):
                khoa, y = f"{ma}:{tien}", [x for x in y if not go(x)] if self.td else y           # người nạp đã gõ rõ loại tiền của dòng thì không hỏi
                if (tl := self.tra("CH3", khoa)) in (None, "de_cho"):
                    self.hoi("CH3", khoa, y, TIEN, list(dict.fromkeys([s["tien"], tien, *ds_tien(self.shop.values())])), shop=ma, ghi=tien, ly="khac_khai")
                    continue
                for _, d in y:
                    d["tien_ma"] = tl
            con = lambda: [x for x in self.dong if x[1].get("shop_ma") == ma]
            if "congty" in s and not s["congty"]:
                self.hoi("CH9", ma, con(), ("shop",), shop=ma)
            if s.get("tu") and self.tra("CH10", ma) != "dung":
                self.hoi("CH10", ma, [x for x in con() if (n := self.dau_cuoi(x[1])) and n[1] < s["tu"]], ("ngay",), ("dung",), shop=ma)

    def _chon_lai(self) -> None:
        """Người nạp thấy số lệch cỡ và bấm chọn lại (CH11): hỏi lại loại tiền, đơn vị của đúng shop đó, đủ 02 câu mới tính lại."""
        for ma, khoa_co, cu, ds in self._muc_cu():
            ds = [x for x in ds if x[1].get("tien_ma")]
            if self.tra("CH11", f"{khoa_co}:co") != "chon_lai" or not ds:
                continue
            _, lech, thuong = self._lech_co(ds, cu)
            doi = {"gmv" if f == "gmv_don" else f for f in lech} if lech and thuong else TIEN          # có cột đang đúng cỡ: chỉ đổi đơn vị của cột lệch; không thì cả bảng chung 01 đơn vị
            tl, dv = self.tra("CH3", f"{khoa_co}:lai") if doi is TIEN else None, self.tra("CH14", f"{khoa_co}:lai")
            if doi is not TIEN and dv not in (None, "de_cho"):
                for _, d in ds:
                    k = self.phan[id(d)]
                    self.lai_cot.setdefault(khoa_co, defaultdict(set))[k.get("i")] |= {tudogop.khoa_dv(k, d, f) for f in doi & set(d["gt"])} - {None}
                    if self._doi_don_vi(k, d, doi, dv):
                        self.khong_du |= {(k.get("i"), qc) for qc in (False, True)}
                continue
            if tl and dv and "de_cho" not in (tl, dv):
                for _, d in ds:
                    k = self.phan[id(d)]
                    if self._doi_don_vi(k, d, TIEN, dv) or d["tien_ma"] != tl:
                        self.khong_du |= {(k.get("i"), qc) for qc in (False, True)}
                    d["tien_ma"] = tl
                continue
            if doi is TIEN and (tl is None or tl == "de_cho"):
                self.hoi("CH3", f"{khoa_co}:lai", ds, TIEN, sorted({d["tien_ma"] for _, d in ds}), shop=ma, ly="chon_lai")
            if tl != "de_cho" and (dv is None or dv == "de_cho"):
                theo = lambda d, f, n: self._theo_dv(self.phan[id(d)], d, f, n)[0]          # số của ô khi cột theo đơn vị `n`; n = 1 là số trong ô
                mau = [(*x[2], d, f) for _, d in ds for f, x in d["gt"].items() if f in doi and isinstance(x[0], Decimal) and x[2]][:DONG_MAU]
                co = lambda f: [d for _, d in ds if f in d["gt"] and isinstance(d["gt"][f][0], Decimal)]
                don = sum((d["gt"]["so_don"][0] for d in co("so_don")), Decimal(0))
                khoa = defaultdict(set)
                for _, d in ds:
                    khoa[self.phan[id(d)]["i"]] |= {tudogop.khoa_dv(self.phan[id(d)], d, f) for f in doi & set(d["gt"])} - {None}
                self.hoi("CH14", f"{khoa_co}:lai", ds, doi, (1, 1000, 1_000_000), shop=ma, ly="chon_lai", khoa_dv={i: sorted(y) for i, y in khoa.items()}, mau_o=[(r, c, str(theo(d, f, 1))) for r, c, d, f in mau],
                         thu=[(n, {"mau": [(r, c, str(theo(d, f, n))) for r, c, d, f in mau], "gmv_don": str(sum((theo(d, "gmv", n) for d in co("gmv")), Decimal(0)) / don) if don and "gmv" in doi else None}) for n in (1, 1000, 1_000_000)])

    def _theo_dv(self, k: dict, d: dict, f: str, dv: int, rieng: tuple | None = None) -> tuple:
        """(số tiền `f` của dòng khi cột theo đơn vị `dv`, số lần nhân của số trong tệp so với đơn vị đang dùng). Đơn vị mới thay cho đơn vị cột đang dùng, không nhân chồng lên
        (QĐ986, QĐ924); số người nạp gõ thay, ô tự ghi đơn vị đã đủ thì giữ nguyên. `rieng` = 01 hàng trong dòng cộng (`tung`)."""
        if self.san is None:
            self.san = tudogop.giu_don_vi(self.tl), {}
        giu, o_du = self.san
        if k["i"] not in o_du:
            o_du[k["i"]] = {(r, c): Decimal(n) for r, c, n in k.get("o_du") or ()}
        o_du, (v, _, o), go = o_du[k["i"]], d["gt"][f], d.get("so_go") or {}
        nay = tudogop.don_vi_o(k, d, f, self.tl, giu)
        lan = 1 if o and (o[0], o[1]) in o_du else dv // nay if dv % nay == 0 else Decimal(dv) / nay
        hang = {o[0], *(r for r, _ in d.get("nguon") or ())} if o else ()          # dòng cộng từ nhiều hàng: các ô cùng cột
        if rieng:
            hang, v, go = hang & {rieng[0]}, rieng[2], {f: rieng[3]}
        tay = {(z["hang"], c) for _, c, _, z in d.get("so_xet") or ()}          # ô người nạp đã gõ số thay: số của ô không còn trong dòng
        du = go.get(f, 0) + sum((o_du.get((r, o[1]), 0) for r in hang if (r, tudogop.chu_cot(o[1])) not in tay), Decimal(0))
        return v if dv == nay or v == du else (v - du) * dv / nay + du, lan

    def _doi_don_vi(self, k: dict, d: dict, cot, dv: int) -> bool:
        """Đổi các số tiền `cot` của dòng sang đơn vị `dv`; `dv_lai` = số lần nhân của từng số so với trước khi đổi. Trả về có số nào đổi không."""
        moi = {f: self._theo_dv(k, d, f, dv) for f, x in d["gt"].items() if f in cot and isinstance(x[0], Decimal)}
        d["dv_lai"] = {f: n for f, (_, n) in moi.items() if n != 1}
        doi = any(v != d["gt"][f][0] for f, (v, _) in moi.items())
        if d.get("tung"):
            d["tung"] = {f: [(*x[:2], self._theo_dv(k, d, f, dv, x)[0], x[3]) for x in ds] if f in moi else ds for f, ds in d["tung"].items()}
        d["gt"] |= {f: (v, *d["gt"][f][1:]) for f, (v, _) in moi.items()}
        return doi

    def _khoang(self) -> None:
        """K9: giá trị không thể có → CH12, không có lựa chọn "vẫn ghi"."""
        for ly, f, ds in self._ly_do():
            self.hoi("CH12", ly, ds, (f,), ly=ly, chi=() if f in KHOA else (f,))

    def _ly_do(self):
        ra = defaultdict(list)
        for t, d in self.dong:
            for f, x in d["gt"].items():
                v = x[0]
                if f == "ngay":
                    ly = "sau_homnay" if self.hom_nay and (n := docgia.dau_cuoi(v or "")) and n[0] > self.hom_nay else None
                elif not isinstance(v, Decimal):
                    continue
                else:
                    le = docgia.SO_LE.get(d.get("tien_ma"), 2) if f in TIEN else 0
                    ly = ("am" if v < 0 else "qua_lon" if v.scaleb(le) > SO_TOIDA else "so_le" if f in NGUYEN and v != v.to_integral_value()
                          else "ngoai_thang" if f == "diem_shop" and v > 5 else None)
                if ly:
                    ra[ly, f].append((t, d))
                    break
        return [(ly, f, ds) for (ly, f), ds in ra.items()]

    def _lech(self) -> None:
        """Quan hệ máy tự biết, không cần AI khai: 0 đơn mà có tiền, hủy hoặc hoàn nhiều hơn đơn, giá trị hủy và hoàn lớn hơn doanh thu → CH11."""
        def v(d, f):
            return (d["gt"].get(f) or (None,))[0]
        phep = (("don_0", ("so_don", "gmv"), lambda d: v(d, "so_don") == 0 and (v(d, "gmv") or 0) > 0),
                ("huy_qua_don", ("so_don", "don_huy", "don_hoan"),
                 lambda d: v(d, "so_don") is not None and max(v(d, "don_huy") or 0, v(d, "don_hoan") or 0) > v(d, "so_don")),
                ("huy_qua_gmv", ("gmv", "giatri_huy", "giatri_hoan"),
                 lambda d: v(d, "gmv") is not None and (v(d, "giatri_huy") or 0) + (v(d, "giatri_hoan") or 0) > v(d, "gmv")))
        for ten, cot, sai in phep:
            for ma, ds in self.nhom(lambda d: d.get("shop_ma")).items():
                if self.tra("CH11", f"{ma}:{ten}") != "dung":
                    self.hoi("CH11", f"{ma}:{ten}", [x for x in ds if sai(x[1])], cot, ("dung",), shop=ma, ly=ten)

    def _muc_cu(self) -> list[tuple]:
        """[(shop, khóa câu hỏi, mức thường ngày, các dòng)]: mỗi shop, mỗi loại tiền 01 phép so với mức của chính loại đó. Tệp chỉ có 01 loại: khóa là mã
        shop; từ 02 loại: mã shop@loại tiền. Dòng không có số tiền đi theo loại shop khai."""
        ra = []
        for ma, ds in self.nhom(lambda d: d.get("shop_ma")).items():
            cu, khai = self.cu.get(ma) or {}, self.shop[ma].get("tien")
            co = sorted({d["tien_ma"] for _, d in ds if d.get("tien_ma")}) or [khai]
            for t in co:
                ra.append((ma, ma if len(co) == 1 else f"{ma}@{t}", cu if t == khai else (cu.get("tien") or {}).get(t) or {},
                           ds if len(co) == 1 else [x for x in ds if (x[1].get("tien_ma") or khai) == t]))
        return ra

    def _cung_co(self) -> None:
        """K4: tiền cùng cỡ với số đã có của chính shop đó, cùng loại tiền; cột nào lệch thì câu hỏi chỉ đúng cột đó, kèm số trong tệp và số thường ngày. Chưa đủ 14 ngày số
        cũ thì ghi là chưa so, trừ cột lệch từ 30 lần so với mọi ngày đã có."""
        thieu = []
        for ma, khoa_co, cu, ds in self._muc_cu():
            it = (cu.get("so_ngay") or 0) < NGAY_SO_CU
            lai = self.tra("CH11", f"{khoa_co}:co") == "chon_lai"           # đã chọn lại 01 lần: chỉ còn "đúng" hoặc để chờ
            if self.tra("CH11", f"{khoa_co}:co2" if lai else f"{khoa_co}:co") == "dung":
                thieu += [ma] if it else []
                continue
            hang, lech, _ = self._lech_co(ds, cu)
            if not hang and (it or not Decimal(str(cu.get("aov") or 0)) and not any(Decimal(str(x)) for x in (cu.get("tb") or {}).values())):
                thieu.append(ma)
            cot = [g for f in lech for g in (("gmv", "so_don") if f == "gmv_don" else (f,))]
            self.hoi("CH11", f"{khoa_co}:co2" if lai else f"{khoa_co}:co", hang, cot, ("dung",) if lai else ("dung", "chon_lai"), shop=ma, ly="lech_co",
                     cot_lech=[{"truong": f, "cot": docgia_cot(xs[0][1], "gmv" if f == "gmv_don" else f), "nhan": self._ten_nhan(xs[0], "gmv" if f == "gmv_don" else f), "tep": str(a), "thuong": str(b), "so_dong": len(xs)} for f, (xs, a, b) in lech.items()],
                     mau_o=[(*x[2], str(x[0])) for f, (xs, *_) in lech.items() for _, d in xs[:DONG_MAU] if (x := d["gt"].get("gmv" if f == "gmv_don" else f)) and x[2]][:DONG_MAU])
        if thieu:
            self.bao.append({"ma": "K4-chua-so", "trang": "", "hang": [], "shop": list(dict.fromkeys(thieu))})

    def _ten_nhan(self, x: tuple, f: str) -> str | None:
        """Bảng ghi tên chỉ số theo hàng: tên chỉ số ghi trong tệp của trường `f`."""
        k = self.phan[id(x[1])]
        co = [y["tieu_de"] for y in k.get("cot") or () if y["cot"] == docgia_cot(x[1], f)]
        return next((y["tieu_de"] for y in k.get("cot") or () if y["cot"] == docgia_cot(x[1], f) and y["truong"] == f.partition("@")[0]), None) if len(co) > 1 else None

    def _con_so(self, d: dict, f: str):
        """Số của chỉ số `f` do tệp ghi: số tiền người nạp đã gõ thay là đã rõ, không đem so cỡ và không kéo bình quân che các dòng còn lại (QĐ915, QĐ990)."""
        x, go = (d["gt"].get(f) or (None,))[0], (d.get("so_go") or {}).get(f)
        return x if go is None or f not in TIEN or not isinstance(x, Decimal) else x - go or None

    def _lech_co(self, ds: list, cu: dict) -> tuple[list, dict, set]:
        """Các cột tiền lệch cỡ so với mức thường ngày `cu` → (các dòng phải hỏi, {trường, hoặc "gmv_don" khi so GMV ÷ số đơn: (các dòng, số trong tệp, số thường ngày)},
        các trường so rồi mà không lệch). Đủ 14 ngày số cũ thì so từng dòng: GMV ÷ số đơn, không có số đơn và cột tiền khác thì so thẳng, lệch từ 30 lần; cả lô so tổng ÷ tổng."""
        if (cu.get("so_ngay") or 0) < NGAY_SO_CU:
            return self._co_nho(ds, cu)
        aov, tb = Decimal(str(cu.get("aov") or 0)), {f: Decimal(str(x)) for f, x in (cu.get("tb") or {}).items() if x}
        co, xet, tong, don, co_don = defaultdict(list), set(), Decimal(0), Decimal(0), []
        for x in ds:
            gt = x[1]["gt"]
            n, g = (gt.get("so_don") or (None,))[0], self._con_so(x[1], "gmv")
            if n and g is not None:
                tong, don = tong + g, don + n
                co_don.append(x)
                if g > 0 and aov > 0:
                    xet.add("gmv")
                    lan = LAN_DU_DON if n >= DU_DON else LAN_IT_DON
                    if g / n > aov * lan or g / n * lan < aov:
                        co["gmv_don"].append((x, g / n))
            for f in TIEN if not docgia.la_tong(self.ngay(x[1]) or " " * 10) else ():       # mức thường ngày không so với số cả tháng, cả tuần
                if isinstance(v := self._con_so(x[1], f), Decimal) and v > 0 and tb.get(f, 0) > 0 and not (f == "gmv" and n):
                    xet.add(f)
                    if v >= tb[f] * LAN_KHONG_DON or v * LAN_KHONG_DON <= tb[f]:
                        co[f].append((x, v))
        if don >= DU_DON and tong > 0 and aov > 0 and (tong / don > aov * LAN_DU_DON or tong / don * LAN_DU_DON < aov):
            co["gmv_don"] = [(x, tong / don) for x in co_don]
        lech = {}
        for f in sorted(co, key=("gmv_don", *sorted(TIEN)).index):
            goc = aov if f == "gmv_don" else tb[f]
            cung = [(x, v) for x, v in co[f] if (v > goc) == (co[f][0][1] > goc)]          # dòng cao, dòng thấp không lấy bình quân chung
            lech[f] = [x for x, _ in co[f]], sum(v for _, v in cung) / len(cung), goc
        la = {id(x[1]) for xs, *_ in lech.values() for x in xs}
        return [x for x in ds if id(x[1]) in la], lech, xet - {"gmv" if f == "gmv_don" else f for f in lech}

    def _co_nho(self, ds: list, cu: dict) -> tuple[list, dict, set]:
        """Như `_lech_co`, cho shop có 1–13 ngày số cũ. Dòng có loại tiền, đơn vị lấy theo lần trước: so từng dòng và cả lô với mức chung. Mọi dòng còn lại (QĐ990): mỗi bảng,
        mỗi cột tiền 01 phép so, hỏi khi lệch từ 30 lần so với mọi ngày đã có; có số đơn thì so GMV ÷ số đơn, không có thì so bình quân 01 ngày. Cột mà người nạp vừa nói
        đơn vị ở tệp này thì không so."""
        lech, xet = {}, set()
        if not cu:
            return [], lech, xet
        v = lambda d, f: x if isinstance(x := self._con_so(d, f), Decimal) else None
        aov, tb = Decimal(str(cu.get("aov") or 0)), {f: Decimal(str(x)) for f, x in (cu.get("tb") or {}).items()}
        chia = lambda don: sum(g for g, _ in don) / sum(n for _, n in don)
        co = lambda f: [x for x in ds if v(x[1], f) is not None]

        def ngay(xs: list, f: str) -> Decimal:
            ky = {docgia.khoang(n) for n in {self.ngay(d) for _, d in xs} if n and docgia.la_ky(n)}
            so = sum((date.fromisoformat(b) - date.fromisoformat(a)).days + 1 for a, b in ky)
            return sum((v(d, f) for _, d in xs), Decimal(0)) / so if so else Decimal(0)
        if lan := min((n for _, d in ds if (n := self._lan_nho(d))), default=None):
            khac = lambda a, b: a > 0 and b > 0 and (a >= b * lan or a * lan <= b)
            if aov and (don := [(v(d, "gmv"), n) for _, d in co("gmv") if (n := v(d, "so_don"))]):
                xet.add("gmv")
                if a := next((a for a in (chia(don), *(g / n for g, n in don)) if khac(a, aov)), None):
                    lech["gmv_don"] = [x for x in co("gmv") if v(x[1], "so_don")], a, aov
            else:
                for f in ("gmv",) if tb.get("gmv") and any(v(d, "gmv") for _, d in ds) else tuple(f for f in QC if tb.get(f)):
                    xet |= {f} if co(f) else set()
                    if co(f) and khac(a := ngay(co(f), f), tb[f]):
                        lech[f] = co(f), a, tb[f]
        bang = defaultdict(list)
        for x in ds:
            for f in TIEN & set(x[1]["gt"]):
                if v(x[1], f) is not None:
                    if self._da_noi(x[1], f):
                        xet.add(f)
                    else:
                        bang[id(self.phan[id(x[1])]), f].append(x)
        for (_, f), xs in bang.items():
            don = [(v(d, f), n) for _, d in xs if (n := v(d, "so_don"))] if f == "gmv" and aov else []
            a, ten = chia(don) if don else ngay(xs, f), "gmv_don" if don else f
            thap, cao = (Decimal(str(y)) for y in (cu.get("khoang") or {}).get("aov" if don else f) or (0, 0))
            if a > 0 and cao > 0:
                xet.add(f)
                if (a >= cao * LAN_NHO_DV or a * LAN_NHO_DV <= thap) and ten not in lech:
                    lech[ten] = [x for x in xs if not don or v(x[1], "so_don")], a, aov if don else tb[f]
        la = {id(x[1]) for xs, *_ in lech.values() for x in xs}
        return [x for x in ds if id(x[1]) in la], dict(sorted(lech.items(), key=lambda y: ("gmv_don", *sorted(TIEN)).index(y[0]))), xet - {"gmv" if f == "gmv_don" else f for f in lech}

    def _da_noi(self, d: dict, f: str) -> bool:
        """Đơn vị của cột này do chính người nạp nói ở tệp này: đã rõ, không so lại."""
        k = self.phan[id(d)]
        khoa = tudogop.khoa_dv(k, d, f)
        if tudogop.don_vi(d.get("he_so_go"), khoa):
            return True
        phan = {str(k["i"]), str(tudogop.bang_cua(self.kq["khoi"]).get(k["i"]))}
        return any(x["cot"] == khoa if "cot" in x else True for x in ((self.tl.get(tudogop.DONG) or {}).get("ct") or ()) if "he_so" in x and str(x["phan"]) in phan) \
            or any(x.get("boi") != "ai" and not x.get("nho") and not x.get("tep_truoc") for p in phan if (x := self.tl.get(f"CH14:{k['trang']}:{p}:{khoa}")))

    def _lan_nho(self, d: dict) -> int | None:
        """Ngưỡng lệch của dòng có loại tiền hoặc đơn vị đã nhân lấy theo lần trước."""
        k = self.phan[id(d)]
        dau, ten = f":{k['trang']}:{k['i']}", ten_gon(str((d["gt"].get("shop") or ("",))[0] or ""))
        nho = lambda x: ten in ((x or {}).get("nho") or ())
        if any(i.startswith(f"CH14{dau}:") and nho(x) and x["chon"] != 1 for i, x in self.tl.items()):
            return LAN_NHO_DV
        return LAN_NHO_TIEN if d.get("tien_tl") and nho(self.tl.get(f"CH3{dau}")) else None


def docgia_cot(d: dict, f: str) -> str | None:
    """Tên cột của ô ghi trường `f` ở dòng `d`."""
    from maychu.hethong.mohinh.docchu import chu_cot
    x = d["gt"].get(f)
    return chu_cot(x[2][1]) if x and x[2] else None


def kiem_so(kq: dict, shop=(), so_cu=(), tra_loi: dict | None = None, hom_nay: str | None = None) -> dict:
    """`kq` của `apcach.ap` → cùng dạng, thêm câu hỏi (`ds` = đúng các dòng của câu), `dang_hoi` = mọi dòng đang hỏi ở bước này, điều chỉ báo; dòng nhận có thêm `shop`, `shop_ma`. `shop` = [{ma, ten, ten_khac, tien, congty, tu,
    ngung}]; `so_cu` = [{ma hoặc shop, so_ngay, aov, tb: {trường: mức thường ngày}}], tiền theo loại tiền của shop; `hom_nay` = "YYYY-MM-DD"."""
    return _Kiem(kq, shop, so_cu, tra_loi, hom_nay).chay()


def cham_loi(kq: dict) -> int:
    """Số chỗ cho thấy cách tách có thể sai, để so 02 câu trả lời của AI: ít hơn là tốt hơn."""
    return sum(q["so_dong"] for q in kq["cau"] if q["ma"] in ("CH2", "CH7") and q.get("ly") != "quangcao" and not q.get("ai_hoi")) + sum(len(q["hang"]) for q in kq["bao"] if q["ma"] == "K5")


def ly_do_sua(kq: dict) -> list[tuple[str, str]]:
    """Kết quả tự kiểm → [(trang tính, lý do cho AI sửa)]. Chỉ nêu vị trí, không chép chữ nào của tệp: chữ trong tệp chỉ vào đề qua bản nhìn đã che."""
    ra = []

    def hang(ds):
        return "hàng " + ", ".join(map(str, ds[:12])) + (f" và {len(ds) - 12} hàng nữa" if len(ds) > 12 else "")
    ngoai = defaultdict(lambda: (set(), set()))
    for q in kq["cau"]:
        if q["ma"] == "CH7" and q.get("ly") == "ngoai":        # nhiều cụm hàng ngoài bảng ở 01 trang: 01 dòng lý do
            ngoai[q["trang"]][0].update(q["cot"])
            ngoai[q["trang"]][1].update(q["hang"])
    for q in [*kq["cau"], *({"ma": "CH7", "trang": t, "cot": sorted(c, key=lambda x: (len(x), x)), "hang": sorted(h)} for t, (c, h) in ngoai.items())]:
        if q["ma"] == "CH7" and q.get("ly") == "ngoai" or q["ma"] == "CH1" or q.get("ai_hoi"):         # AI đã nói tệp không ghi là số gì: người nạp trả lời
            continue
        cot = "cột " + ", ".join(q["cot"][:20])
        if q["ma"] == "CH7":
            ra.append((q["trang"], f"{cot}, {hang(q['hang'])} có số mà bị bỏ ngoài: chưa thuộc khối nào, bị điều kiện bỏ hàng loại, hoặc khai là hàng tổng mà số không bằng tổng"))
        elif q["ma"] == "CH2" and "quan_he" in q:
            ra.append((q["trang"], f"{cot}: quan hệ đã khai không khớp ở phần lớn các hàng; xem lại cột nào là trường nào, hoặc bỏ quan hệ đó"))
        elif q["ma"] == "CH2" and q.get("nhan"):
            ra.append((q["trang"], f"{cot}, {hang(q['hang_tep'])}: tên chỉ số có số mà chưa khai: thêm tên đó vào truong_theo_nhan.nhan, khai đúng trường, số khác thì khong_dung"))
        elif q["ma"] == "CH2" and q.get("ly") == "chua_biet":
            ra.append((q["trang"], f"{cot}: có số mà chưa khai: khai đúng trường, quảng cáo chưa rõ loại thì qc_gmvmax, số khác thì khong_dung"))
        elif q["ma"] == "CH2" and q.get("ly") != "quangcao":
            ra.append((q["trang"], f"{cot}: khai cùng 01 trường cho nhiều cột"))
    k5 = defaultdict(lambda: (set(), set()))
    for q in kq["bao"]:
        if q["ma"] == "K5":
            k5[q["trang"]][0].update(q["cot"])
            k5[q["trang"]][1].update(q["hang"])
    for t, (c, h) in k5.items():
        ra.append((t, f"cột {', '.join(sorted(c))}, {hang(sorted(h))}: hàng tổng không bằng số máy cộng lại; xem có sót hoặc thừa hàng, hoặc nhầm cột không"))
    return ra
