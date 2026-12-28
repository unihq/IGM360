"""Kết quả đọc 01 lô cho màn Cổng nạp: số sẽ ghi, câu hỏi, câu trả lời (0.12.9 T129-B2; QĐ903, QĐ905, QĐ35, QĐ50).

Việc đọc (`doctep`) lưu ở G02 phần máy đã chép từ tệp (`dong_goi`). Mỗi lần xem, máy tự kiểm lại trên phần đó với shop đang khai và ngày hôm nay, nên khai
thêm shop ở Bộ mã chung là câu hỏi hết ngay. Mọi số ở đây chỉ để xem; lúc ghi thì tính lại từ tệp gốc.

Tiền trả ra là số nguyên theo đơn vị nhỏ nhất kèm loại tiền: {"tien": "MYR", "so": 5521220} = 55.212,20 MYR. Không trả câu chữ, không trả chữ do AI viết."""
from __future__ import annotations

import hashlib
import json
import re
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal

from maychu.hethong.mohinh import apcach, bannhin, cachtach, docgia, tudogop, tukiem
from maychu.hethong.mohinh.apcach import QC
from maychu.hethong.mohinh.docchu import chu_cot

NGAY_NEU = 10          # câu thiếu ngày nêu nhiều nhất ngần này ngày
BAN_GOI = 2            # đổi khuôn phần lưu thì tăng 01: lần đọc cũ phải đọc lại
LOAI_SO = "chiso_shop_ngay"
BAN_HANG = ("gmv", "so_don", "don_huy", "giatri_huy", "don_hoan", "giatri_hoan", "diem_shop", "so_koc", "so_video")
HUY_HOAN = ("don_huy", "giatri_huy", "don_hoan", "giatri_hoan")
# Bản ghi được từng loại số liệu, từng kiểu tệp; không có ở đây = chưa xếp bản
_BAN_LOAI = {"chiso_shop_ngay": (0, 12, 9)} | dict.fromkeys(("chi_phi_chung", "hoadon_quangcao", "luong", "don_mua", "chi_phi_mua", "ton_kho", "danh_muc"), (0, 12, 10)) \
    | dict.fromkeys(("don_hang", "van_don", "quyet_toan_san", "so_quy"), (0, 12, 12))
_BAN_TEP = dict.fromkeys(("xlsx", "xlsm", "xls", "csv"), (0, 12, 9)) | dict.fromkeys(("docx", "docm", "pdf", "png", "jpg", "jpeg", "webp", "heic"), (0, 12, 12))
_DANG_MO = (0, 12, 9)
NGANG = frozenset(("CH4", "CH14"))          # câu hỏi riêng từng cột mà bảng ngang lặp lại ở mỗi ngày: màn hỏi 01 lần
TU_BIET = frozenset(("CH3", "CH4", "CH5", "CH10", "CH11", "CH12", "CH14"))      # câu máy có thể tự trả lời: `_Xem.tu_biet`
CAN_MAY = ("nho", "khai", "tep")      # máy tự trả lời theo: lần trước, phần khai shop, đúng số trong tệp
GO_DU, GO_THEO, GO_GIU, GO_DOI = NUT_GO = ("go_du", "go_theo", "go_giu", "go_doi")          # nút trả lời câu hỏi lại số đã gõ: đủ đơn vị, theo đơn vị của cột; giữ chỉ số đã nói, theo nghĩa mới của cột
TU_DO = "tudo"          # `chon` của câu trả lời bằng câu gõ tự do; còn dòng chưa nói tới mà bấm nút thì `chon` là mã nút, phần câu gõ giữ ở `td`
KHO, STT_KHO = "kho", -1       # số gõ thay ở tệp trước, máy tự dùng lại: đứng trước mọi câu gõ của tệp này
GIU_TRANG = "TD::trang"          # {id câu: các trang nằm lại theo câu đó} trong câu trả lời dạng của máy
MO_LAI = "nho:mo"       # các câu người nạp đã mở lại: máy không tự trả lời nữa
PHAN_DONG = ("dong", "hoi_dong", "cho_dong", "bo_dong")
NGAY_CHO = 100          # số ngày nêu tên ở phần báo hàng để chờ; `so_ngay` luôn đếm đủ


# ------------------------------------------------------------------ phần lưu ở G02
def _o_ra(v, r: int, c0: int | None):
    """1.250 ở đúng hàng, đúng cột thường gặp → "#1250"; còn lại kèm lý do, địa chỉ ô."""
    gt, ly, o = v
    s = f"#{gt}" if isinstance(gt, Decimal) else None if gt is None else f"={gt}"
    return s if ly is None and o and o[0] == r and o[1] == c0 else [s, ly, list(o) if o else None]


def _o_vao(x, r: int, c0: int | None):
    s, ly, o = x if isinstance(x, list) else (x, None, (r, c0))
    return (None if s is None else Decimal(s[1:]) if s[0] == "#" else s[1:]), ly, tuple(o) if o else None


def _dong_ra(ds: list, truong: list, cot: list, dv: list) -> list:
    """Ô thứ tư: 1 = dòng có số, thêm 2 = loại tiền lấy theo câu trả lời, tệp không ghi; thêm 4 × thứ tự ở `dv`, tính từ 1 = đơn vị người nạp gõ cho các cột của dòng."""
    return [[d["hang"], d["nhom"], d.get("tien_ma"), int(d["so"]) | 2 * bool(d.get("tien_tl")) | 4 * (1 + dv.index(d["he_so_go"]) if d.get("he_so_go") else 0), *(_o_ra(d["gt"][f], d["hang"], c) if f in d["gt"] else 0 for f, c in zip(truong, cot))] for d in ds]


def _dong_vao(ds: list, truong: list, cot: list, dv: list) -> list:
    return [{"hang": r, "nhom": g, "so": bool(so & 1), "gt": {f: _o_vao(x, r, c) for f, c, x in zip(truong, cot, o) if x != 0}} | ({"tien_ma": t} if t else {}) | ({"tien_tl": True} if so & 2 else {}) | ({"he_so_go": dv[(so >> 2) - 1]} if so >> 2 else {})
            for r, g, t, so, *o in ds]


def dong_goi(kq: dict) -> dict:
    """Kết quả của `apcach.ap` → bản gọn để lưu (JSON). Phải gọi trước `tukiem.kiem_so`: bước đó sửa thẳng vào các dòng."""
    khoi = []
    for k in kq["khoi"]:
        ds = {x: k.get(x) or [] for x in PHAN_DONG}
        tat = [d for x in ds.values() for d in x]
        truong = sorted({f for d in tat for f in d["gt"]})
        cot = [next((d["gt"][f][2][1] for d in tat if f in d["gt"] and d["gt"][f][2] and d["gt"][f][2][0] == d["hang"]), None) for f in truong]
        dv: list = []
        for d in tat:
            if d.get("he_so_go") and d["he_so_go"] not in dv:
                dv.append(d["he_so_go"])
        khoi.append({x: k.get(x) for x in ("i", "trang", "khuon", "canh", "lap", "nhan_dv", "nhan_hang", "cot", "mau", "vung", "tong", "hang_tong", "nhan_tong", "tong_ngay", "tieu_de", "so_dong", "so_dl", "qc", "loai_ky", "o_ngay", "so_mau")}
                    | {x: k[x] for x in ("shop_tep", "o_du", "khoang_cot") if k.get(x)}
                    | {"truong": truong, "c": cot, "dv": dv} | {x: _dong_ra(y, truong, cot, dv) for x, y in ds.items()})
    ra = {"ban": BAN_GOI, "khoi": khoi, "cau": kq["cau"], "bao": kq["bao"], "cho": kq["cho"], "cho_cua": kq["cho_cua"], "o_tep": kq["o_tep"], "chua_doc": kq["chua_doc"]}
    return json.loads(json.dumps(ra, ensure_ascii=False, default=str))


def so_trong_tep(goi: dict, ds: list, lai=()) -> list:
    """Các số đã gõ thay của 01 câu gõ, như lúc ghi Kho sạch: `cu` = số trong tệp theo đơn vị cột đang dùng, cả hai số theo loại tiền đang dùng; đơn vị, loại tiền
    có thể rõ sau khi gõ số (QĐ1005). `lai` = `_Xem.o_lai`: đơn vị, loại tiền người nạp chọn lại ở câu số lệch cỡ, sau bước tách."""
    dv_lai = {(t, r, c): (n, ma) for t, r, c, n, ma in lai}
    o, ra = {(t, r, c): (v, ma) for t, r, c, v, ma in goi.get("o_tep") or ()}, []
    for y in ds:
        v, ma = o.get((y["trang"], y["hang"], y["cot"])) or (None, None)
        if y["truong"] not in tukiem.TIEN:
            hien, cu = (lambda s: s), v and {"tien": None, "so": int(n) if (n := Decimal(v)) == int(n) else float(n)}
        else:
            n, tl = dv_lai.get((y["trang"], y["hang"], y["cot"])) or (1, None)
            v, ma = v and str(Decimal(v) * n), tl or ma or y["moi"]["tien"]          # số trong tệp theo loại tiền của cột, dù người nạp gõ loại tiền khác
            hien, cu = (lambda s, ma=ma: s if s is None or s["tien"] else tien(Decimal(s["so"]).scaleb(-2), ma)), v and tien(Decimal(v), ma)
        ra.append(y | {"cu": cu if cu and y.get("cu") else hien(y.get("cu")), "moi": hien(y["moi"])})
    return ra


def phan_cua(goi: dict) -> dict:
    """{(trang, hàng, nhóm): thứ tự bảng} của mọi dòng đã đọc; xem `tudogop.bang_cua`."""
    bang = tudogop.bang_cua(goi["khoi"])
    return {(k["trang"], d[0], d[1]): bang[k["i"]] for k in goi["khoi"] if k["i"] in bang for x in PHAN_DONG for d in k.get(x) or ()}


def mo_goi(g: dict) -> dict:
    """Ngược lại `dong_goi`: dạng `tukiem.kiem_so` nhận."""
    khoi = [k | {"bo": {}} | {x: _dong_vao(k.get(x) or (), k["truong"], k["c"], k.get("dv") or ()) for x in PHAN_DONG} for k in g["khoi"]]
    return {"khoi": khoi, "cau": [dict(q) for q in g["cau"]], "bao": [dict(q) for q in g["bao"]], "cho": [tuple(x) for x in g["cho"]], "cho_cua": {i: tudogop.mo(x) for i, x in (g.get("cho_cua") or {}).items()}, "chua_doc": g["chua_doc"],
            "ghi_duoc": not g["cau"] and not g["chua_doc"]}


# ------------------------------------------------------------------ câu trả lời
def dang_dung(tl: dict | None) -> dict:
    """Các câu trả lời đang tính vào số. `treo` = đã trả lời, nhưng câu tạm chưa hiện vì còn câu khác phải trả lời trước: giữ lại, khi câu hiện ra thì tự áp."""
    return {i: x for i, x in (tl or {}).items() if not x.get("treo")}


def tra_loi_may(nho: dict | None, tl: dict | None) -> dict:
    """Câu trả lời của người nạp, dạng của màn → dạng của máy. `nho` = câu đã nhớ ở tệp trước cùng bố cục. Câu đang treo thì chưa tính."""
    ra, go, cua, ct, tl = {i: x | {"tep_truoc": True} if i.startswith("CH14:") else x for i, x in (nho or {}).items()}, [], {}, [], dang_dung(tl)
    for y in sorted((y | {"cau": i} for i, x in (tl or {}).items() for y in x.get("td") or ()), key=lambda y: y["stt"]):       # câu gõ tự do, câu gõ sau thắng
        go += [{"stt": y["stt"], "ap": y["ap"]}] if y["ap"] else []
        ct += y.get("ct") or ()
        ra.update(y.get("tl") or {})
        if tl[y["cau"]].get("cua"):
            cua[y["cau"]] = tl[y["cau"]]["cua"]
    if go or ct:
        ra[tudogop.DONG] = {"ds": go, "cua": cua, "ct": ct}
    for i, x in (tl or {}).items():
        chon, them = x["chon"], x.get("them") or {}
        if chon == TU_DO:           # phần câu gõ nói tới đã ở trên; phần còn lại máy vẫn hỏi
            continue
        if i.startswith("CH5:") and chon == "nam_khac":
            chon = them.get("nam")
        elif i.startswith("CH2:") and ":qh" in i and chon not in ("dung", "de_cho"):     # cột kết quả là số khác: đổi nghĩa cột, phép so này coi như xong
            goc, _, _ = i.rpartition(":qh")
            ra[f"{goc}:{them['cot']}"], chon = {"chon": chon}, "dung"
        ra[i] = {"chon": chon} | ({"them": them} if chon == "theo_shop" else {}) | ({"nho": x["nho"]} if x.get("nho") else {}) | ({"boi": "ai"} if x.get("boi") == "ai" else {})
    if giu := {i: x["giu_trang"] for i, x in (tl or {}).items() if x.get("giu_trang")}:
        ra[GIU_TRANG] = {"trang": giu}
    return ra


def kiem_chon(q: dict, chon, them: dict | None) -> dict | None:
    """Câu trả lời hợp lệ → dạng lưu; không hợp lệ → None. `q` = câu như màn đang thấy."""
    theo = chon == "theo_shop" and q["ma"] == "CH3" and "::" not in q["id"]       # trả lời theo từng tên shop: luôn được
    if not theo and not any(type(x["ma"]) is type(chon) and x["ma"] == chon for x in q["chon"]):
        return None
    ra = {"chon": chon, "them": None}
    them = them if isinstance(them, dict) else {}
    if chon == "nam_khac":
        nam = them.get("nam")
        if type(nam) is not int or not 2000 <= nam <= 2100:
            return None
        ra["them"] = {"nam": nam}
    elif chon == "theo_shop":
        shop = {x["ten_tep"] for x in q["dulieu"]["shop"]}
        if set(them) != shop or not set(them.values()) <= {x["ma"] for x in q["chon"]} - {"theo_shop"}:
            return None
        ra["them"] = dict(them)
    elif q["ma"] == "CH2" and q["dulieu"].get("lech") and chon not in ("dung", "de_cho"):
        ra["them"] = {"cot": q["dulieu"]["cot"]}
    return ra


# ------------------------------------------------------------------ tiền
def tien(v: Decimal | None, ma: str | None) -> dict | None:
    return None if v is None else {"tien": ma, "so": int(v.scaleb(docgia.SO_LE.get(ma, 2)).to_integral_value(ROUND_HALF_EVEN))}


def khoang_ra(k) -> dict:
    """Tuần trong tệp lệch tuần thứ Hai tới Chủ nhật: nêu khoảng ngày thật, 02 bên khác khoảng ngày nên không báo lệch số (QĐ929)."""
    return {"khoang": {"tu": k[0], "den": k[1]}} if k else {}


def _gt(d: dict, f: str) -> Decimal | None:
    x = d["gt"].get(f)
    return x[0] if x and isinstance(x[0], Decimal) else None


def _hang_nguon(d: dict, qc: bool | None = None) -> set[int]:
    """Các hàng trong tệp đã vào dòng này: cộng nhiều hàng cùng shop, cùng ngày thì đủ các hàng đó (`qc` = riêng số quảng cáo hay số còn lại)."""
    return {r for r, x in d.get("nguon", ()) if qc in (None, x)} | ({d["hang"]} if qc is None or not any(x == qc for _, x in d.get("nguon", ())) else set())


def quang_cao(d: dict) -> dict[str, Decimal]:
    """Quảng cáo sẽ ghi của 01 dòng: có từng loại thì chỉ lấy từng loại, cột tổng chỉ để so; không có loại nào thì lấy số chưa rõ loại."""
    loai = {f: v for f in QC[:2] if (v := _gt(d, f)) is not None}
    return loai or ({QC[2]: v} if (v := _gt(d, QC[2])) is not None else {})


# ------------------------------------------------------------------ dựng kết quả
def _loai_ky(n: str | None) -> str | None:
    """Ngày của dòng → "tuan", "thang"; tuần của tệp chưa khớp tuần trên màn, hoặc chỉ ghi số tuần, cũng là "tuan". Từng ngày → None."""
    if not n or len(n) == 10:
        return None
    if docgia.la_ky(n):
        return docgia.loai_ky(n)
    kh = docgia.dau_cuoi(n)
    return "tuan" if "W" in n or kh and kh[0] and (date.fromisoformat(kh[1]) - date.fromisoformat(kh[0])).days == 6 else None


class _Xem:
    def __init__(self, goi: dict, shop: list[dict], tl: dict, hom_nay: str, ten_tep: str, dinhdang: str, so_cu=()):
        self.goi, self.shop, self.tl, self.hom_nay = goi, {s["ma"]: s for s in shop}, tl, hom_nay
        self.ten_tep, self.dinhdang = ten_tep, dinhdang
        self.so_cu = {x["ma"]: x for x in so_cu if "ma" in x}
        self.go_loi = next((x["go_loi"] for x in so_cu if "go_loi" in x), {})
        self.lo_da_ghi = any("da_ghi" in x for x in so_cu)
        self.goc = mo_goi(goi)
        self.dau_vao = {(k["i"], x): list(k[x]) for k in self.goc["khoi"] for x in PHAN_DONG}
        self.het = [(k, d) for k in self.goc["khoi"] for x in ("dong", "hoi_dong") for d in k[x]]
        self.gt_dau = {id(d): dict(d["gt"]) for _, d in self.het}          # bước kiểm lấy số ra khỏi dòng đang hỏi trùng, dòng bị bỏ
        td, ten = tudogop.cua_may(tl), {(k["trang"], r, g): t for k in self.goc["khoi"] for r, g, t in k.get("shop_tep") or ()}
        for k, d in self.het if ten else ():          # hàng gõ chuyển shop: số đi theo shop mới, màn vẫn hiện tên ghi trong tệp
            if (z := (k["trang"], d["hang"], d["nhom"])) in ten and isinstance(s := (td.get(z) or {}).get("shop"), list) and s[0] in self.shop:
                d["shop_tep"] = ten[z]
                d["shop_doi"], d["shop_moi"] = (self._shop_theo(ten[z]) or {}).get("ma") != s[0], s[0]
        self.kq = tukiem.kiem_so(self.goc, shop, so_cu, tl, hom_nay)
        self._giu_trang()
        nhan = {id(d) for k in self.kq["khoi"] for d in k["dong"]}
        self.nhan = [(k, d) for k, d in self.het if id(d) in nhan]
        hoi = {id(d) for d in self.kq["dang_hoi"]} | {id(d) for k in self.goc["khoi"] for d in k["hoi_dong"]}
        self.co = [(k, d) for k, d in self.het if (id(d) in nhan or id(d) in hoi) and d["so"]]       # sẽ ghi hoặc đang hỏi; không tính dòng để chờ, dòng trùng
        self.tien_le: set[str] = set()
        self._dong_o: dict | None = None
        self._vitri = {id(d): i for i, (_, d) in enumerate(self.het)}
        self._khoa: dict[int, frozenset] = {}               # tệp nhiều shop chưa rõ là hàng trăm câu: dòng của mỗi câu chỉ tính 01 lần
        self._khoa_ma: dict[str, frozenset] = {}
        for q in self.kq["cau"]:
            ds = self._khoa[id(q)] = frozenset(self.khoa_cua(q))
            self._khoa_ma[q["id"]] = self._khoa_ma.get(q["id"], frozenset()) | ds
        self._dem_khoa = Counter(x for ds in self._khoa_ma.values() for x in ds)            # mỗi dòng đang thuộc mấy câu

    def _giu_trang(self) -> None:
        """Câu đã gõ mà AI lỗi, chưa hiểu có thể nói tới mọi hàng của trang đang hỏi: cả trang nằm lại, thuộc câu đó; trang khác vẫn ghi (QĐ1158). Câu hỏi khác của trang giữ nguyên."""
        for i, ds in (self.tl.get(GIU_TRANG) or {}).get("trang", {}).items():
            giu = {(k["trang"], d["hang"], d["nhom"]) for k in self.kq["khoi"] if k["trang"] in ds for d in k["dong"]}
            for k in self.kq["khoi"]:
                if k["trang"] in ds:
                    k["cho_dong"], k["dong"] = [*k["cho_dong"], *k["dong"]], []
            self.kq["cho"] = [*self.kq["cho"], *giu]
            self.kq["cho_cua"] = self.kq["cho_cua"] | {i: {*self.kq["cho_cua"].get(i, ()), *giu}}

    def _tieu(self, trang: str, cot, hang=()) -> str | None:
        """Tiêu đề của cột; 01 trang có nhiều bảng thì lấy của bảng chứa hàng đang nói tới."""
        cua = [k for k in self.goc["khoi"] if k["trang"] == trang and cot in (k["tieu_de"] or {})]
        r = min(hang, default=None)
        return next((k["tieu_de"][cot] for k in cua if r is not None and k.get("vung") and k["vung"][0] <= r <= k["vung"][1]), cua[-1]["tieu_de"][cot] if cua else None)

    def tien(self, v, ma) -> dict | None:
        if ma:
            self.tien_le.add(ma)
        return tien(v, ma)

    @staticmethod
    def dem(ds) -> int:
        return len({(k["trang"], r) for k, d in ds for r in _hang_nguon(d)})

    def dem_ghi(self, ds) -> int:
        """Số dòng sẽ ghi: 01 shop trong 01 ngày hoặc 01 kỳ là 01 dòng, dù tệp ghi ở mấy hàng (QĐ983). Chưa rõ shop, ngày thì tính theo hàng của tệp."""
        khoa = lambda k, d: ((s := self._shop_cua(d)) and s["ma"] or self.ten_shop(d), (d["gt"].get("ngay") or (None,))[0])
        return len({x if all(x := khoa(k, d)) else (k["trang"], d["hang"], d["nhom"]) for k, d in ds})

    def ten_shop(self, d: dict) -> str | None:
        """Tên shop ghi trong tệp."""
        return tukiem.ten_gon(str(d["shop_tep"])) if d.get("shop_tep") else self.ten_moi(d)

    @staticmethod
    def ten_moi(d: dict) -> str | None:
        """Tên shop đang dùng để chép số: hàng gõ chuyển shop thì là tên shop mới."""
        x = d["gt"].get("shop")
        return tukiem.ten_gon(str(x[0])) if x and x[0] else None

    # ---- theo shop, theo loại tiền
    @staticmethod
    def _bo_chong(ds) -> list:
        """Tệp có cả tổng tuần và tổng tháng của cùng shop: mỗi số chỉ dùng cho kỳ của nó, nên cộng tổng thì bỏ phần tuần nằm trong tháng."""
        khoa = lambda d, qc: (d.get("shop_ma"), qc, tukiem._Kiem.ngay(d))
        chong = docgia.tuan_chong({khoa(d, apcach.la_qc(f)) for _, d in ds for f in d["gt"] if f not in ("shop", "ngay")})
        return [(k, d | {"gt": {f: v for f, v in d["gt"].items() if khoa(d, apcach.la_qc(f)) not in chong}}) for k, d in ds] if chong else ds

    @staticmethod
    def _ngay_co_so(ds) -> dict:
        """Số sẽ ghi là số của những ngày, tuần, tháng nào: {ngay, tuan, thang: {so, tu, den} | None}."""
        ra = {x: sorted({n for _, d in ds if (n := tukiem._Kiem.ngay(d)) and docgia.la_ky(n) and docgia.loai_ky(n) == x}) for x in ("ngay", "tuan", "thang")}
        return {x: {"so": len(y), "tu": docgia.khoang(y[0])[0], "den": docgia.khoang(y[-1])[1]} if y else None for x, y in ra.items()}

    def theo_shop(self, ds) -> tuple[list, list]:
        nhom, tong, tien = defaultdict(list), defaultdict(list), defaultdict(set)
        for _, d in ds:
            tien[d.get("shop_ma")] |= {d["tien_ma"]} if d.get("tien_ma") else set()
        for k, d in ds:             # hàng chỉ có số đơn không có loại tiền: đi cùng loại tiền của shop đó
            t = d.get("tien_ma") or min(tien[d.get("shop_ma")], default=None)
            if d.get("shop_ma"):
                nhom[d["shop_ma"], t].append((k, d))
            tong[t].append((k, d))
        ten = lambda x: (self.shop.get(x[0]) or {}).get("ten") or ""
        return ([{"shop": x[0], "ten": ten(x), **self._ngay_co_so(y), **self._cong(y, x[1])} for x, y in sorted(nhom.items(), key=lambda z: (ten(z[0]), z[0][0], z[0][1] or ""))],
                [{"tien": t, **self._cong(y, t)} for t, y in sorted(tong.items(), key=lambda z: z[0] or "")])

    def _cong(self, ds, ma) -> dict:
        """Tiền làm tròn từng dòng rồi mới cộng, như lúc ghi, để tổng trên màn bằng tổng trong Kho sạch."""
        so_dong, ds = self.dem(ds), self._bo_chong(ds)
        tron = lambda v: Decimal(tien(v, ma)["so"]).scaleb(-docgia.SO_LE.get(ma, 2)) if ma else v

        def cong(*f):
            v = [x if y == "so_don" else tron(x) for _, d in ds for y in f if (x := _gt(d, y)) is not None]
            return sum(v) if v else None
        qc = [tron(v) for _, d in ds for v in quang_cao(d).values()]
        # GMV trên 01 đơn chỉ tính trên các dòng có đủ cả hai
        du = [(tron(g), n) for _, d in ds if (g := _gt(d, "gmv")) is not None and (n := _gt(d, "so_don")) is not None]
        don = sum(n for _, n in du)
        so_don = cong("so_don")
        return {"so_dong": so_dong, "gmv": self.tien(cong("gmv"), ma), "so_don": None if so_don is None else int(so_don),
                "quangcao": self.tien(sum(qc) if qc else None, ma), "huyhoan": self.tien(cong("giatri_huy", "giatri_hoan"), ma),
                "gmv_don": self.tien(sum(g for g, _ in du) / don, ma) if don else None}

    # ---- so với hàng tổng trong tệp
    def khop(self, ds) -> list:
        """Mỗi trường 01 dòng, tệp có từ 02 loại tiền thì mỗi cột tiền mỗi loại 01 dòng (QĐ50, QĐ995): hàng tổng gồm mọi dòng của bảng; không có thì cộng các hàng tổng nhỏ không chồng nhau. Bảng ngang: cộng cột của mọi
        shop. Các hàng tổng không gồm đủ, hoặc gồm thừa so với số sẽ ghi (dòng trùng, dòng để chờ, chỉ vài ngày có hàng tổng) thì không so."""
        loai = sorted({d["tien_ma"] for _, d in ds if d.get("tien_ma")})
        if not loai:
            return []
        gom, ky, gop, cua = defaultdict(list), defaultdict(set), Counter(), defaultdict(set)
        rieng = lambda f, x: x if len(loai) > 1 and f in tukiem.TIEN else None              # khóa loại tiền của 01 dòng so: None = chung
        for k, d in ds:
            cua[k["i"]] |= {d.get("tien_ma")} - {None}
            ky[k["i"]].add(docgia.loai_ky(tukiem._Kiem.ngay(d) or " " * 10))
        co_thang = any("thang" in x for x in ky.values())
        for k in self.goc["khoi"]:
            if co_thang and ky[k["i"]] == {"tuan"}:         # cùng số đó đã có ở bảng tháng
                continue
            theo = defaultdict(list)
            for _, c, f, v, s, n, a, b, m in k["tong"] or ():
                if (k["i"], apcach.la_qc(f)) not in self.kq["khong_du"]:
                    theo[f, c].append((n, a, b, Decimal(v), Decimal(s), m or (next(iter(cua[k["i"]])) if len(cua[k["i"]]) == 1 else None)))
            for (f, _), ts in theo.items():
                lay, f = [], f.partition("@")[0]
                for x in sorted(ts, key=lambda x: -x[0]):          # tổng gồm nhiều dòng lấy trước; tổng của 02 loại tiền khác nhau không chồng nhau
                    if all(x[2] <= y[1] or x[1] >= y[2] or None not in (x[5], y[5]) and x[5] != y[5] for y in lay):
                        lay.append(x)
                        gom[f, rieng(f, x[5])].append(x)
                        gop[f, rieng(f, x[5]), k["i"]] += x[0]
        ra, ghi = [], self._bo_chong(ds)
        co = {f for f, _ in gom}
        so_dong, tong = Counter(), Counter()
        for k, d in ghi:
            for f in co:
                if (v := _gt(d, f)) is not None:
                    so_dong[f, rieng(f, d.get("tien_ma")), k["i"]] += 1
                    tong[f, rieng(f, d.get("tien_ma"))] += v
        for f in (*BAN_HANG, *QC):
            for ma in (loai if rieng(f, 1) else (None,)):
                if not (ts := gom.get((f, ma))):
                    continue
                tep, tinh = sum(x[3] for x in ts), sum(x[4] for x in ts)
                if tong[f, ma] != tinh:       # tổng trong tệp không phải của đúng số sẽ ghi
                    continue
                if any(n > gop[y] for y, n in so_dong.items() if y[:2] == (f, ma)):              # hàng tổng không gồm đủ dòng: cột toàn 0 thì 02 bên vẫn bằng nhau mà chưa phải tổng cả tệp
                    continue
                so = (lambda v: self.tien(v, ma or loai[0])) if f in tukiem.TIEN else (lambda v: {"tien": None, "so": int(v)})
                ra.append({"cot": f, "tinh": so(tinh), "tep": so(tep), "lech": any(abs(x[3] - x[4]) > apcach.CO for x in ts)})
        return ra

    def _chi_quangcao(self, q: dict) -> bool:
        """Câu chỉ hỏi về các cột quảng cáo: tổng của các cột khác đã so được, trả lời câu này không làm đổi."""
        if q["ma"] == "CH16":
            return q["loai"] == "quangcao"
        cot = {(k["trang"], x["cot"]): x["truong"] for k in self.goc["khoi"] for x in k["cot"] or ()}
        truong = [cot.get((t, c)) for t in q.get("theo_trang") or (q["trang"],) for c in q["cot"]]
        return bool(truong) and all(f and apcach.la_qc(f) for f in truong)

    def _phan_cho(self) -> set[tuple]:
        """Các phần còn câu chưa trả lời: {(bảng, là phần quảng cáo)}. Câu chỉ hỏi về cột quảng cáo thì phần bán hàng không phải chờ, và ngược lại."""
        cot, ra = {(k["trang"], x["cot"]): x["truong"] for k in self.goc["khoi"] for x in k["cot"] or ()}, set()
        for q in self.kq["cau"]:
            truong = [cot.get((t, c)) for t in q.get("theo_trang") or (q["trang"],) for c in q["cot"]]
            if q["ma"] == "CH1":
                nhom = {False, True}
            elif q["ma"] == "CH16":
                nhom = {q["loai"] == "quangcao"}
            else:
                nhom = {apcach.la_qc(f) for f in truong} if truong and all(f and f not in ("shop", "ngay", "tien_ma") for f in truong) else {False, True}
            ra |= {(i, x) for i in {k["i"] for k, _ in self.dong_cua(q)} or {k["i"] for k in self.goc["khoi"] if not q["trang"] or k["trang"] == q["trang"]} for x in nhom}
        return ra

    # ---- các phần trong tệp
    def _doi_phan(self, k: dict, qc: bool) -> list:
        """Phần tổng tháng, tổng tuần không ghi vì đã có số từng ngày. Số ngày ở chính tệp này thì bán hàng, quảng cáo gộp 01 phần."""
        cua = [x for x in self.kq["doi_tong"] if k["vung"] and x["trang"] == k["trang"] and k.get("canh") in (None, x["nhom"]) and k["vung"][0] <= x["hang"] <= k["vung"][1]]
        ra = []
        for trong_tep in (True, False):
            ds = [x for x in cua if x["trong_tep"] == trong_tep and x["qc"] == qc or trong_tep and x["trong_tep"]]
            if not ds or trong_tep and qc and any(not x["qc"] for x in ds):
                continue
            ky = {docgia.loai_ky(x["ky"]) for x in ds}
            ra.append({"ma": f"p{k['i']}{'d' if trong_tep else 'qk' if qc else 'k'}", "loai": "doi_chieu" if trong_tep else k["khuon"], "ghi_vao": "doichieu", "tinhtrang": "khong_ghi", "so_dong": len({x["hang"] for x in ds}),
                       "cot": [], "mau": [], "cot_bo": [], "tu_ban": None, "trang": [k["trang"]], "vung": {"trang": k["trang"], "tu": min(x["hang"] for x in ds), "den": max(x["hang"] for x in ds)}, "sua": None,
                       "ky": ky.pop() if len(ky) == 1 else None})
        return ra

    def _hang_cho(self, k: dict, qc: bool | None) -> int:
        """Số hàng người nạp để chờ mà nằm ở phần này (`qc` None = phần chưa rõ là số gì): cả dòng chờ, hoặc chỉ các số của phần chờ. Tiền chưa ghi được đã báo riêng."""
        cho, nhan = set(self.kq["cho"]), tukiem.ds_tien(self.shop.values())
        la = lambda d: qc is None or not (so := {apcach.la_qc(f) for f in self.gt_dau.get(id(d), {}) | d["gt"] if f not in tukiem.KHOA}) or qc in so
        o = {(r, g) for q in self.kq["bao"] if q["ma"] == "o-cho" and q["phan"] == k["i"] for r, g, f in q["dong"] if qc in (None, apcach.la_qc(f))}
        ds = [d for x in ("dong", "hoi_dong", "cho_dong") for d in self.dau_vao[k["i"], x] if (d["hang"], d["nhom"]) in o or (k["trang"], d["hang"], d["nhom"]) in cho and la(d)]
        return len({r for d in ds if d.get("tien_ma") in (None, *nhan) for r in _hang_nguon(d, qc)})

    def hang_cho(self) -> dict[str, list]:
        """{mã câu: các hàng trong tệp còn số nằm lại vì câu đó để chờ}; "" = hàng để chờ không thuộc câu nào. Hàng có loại tiền chưa ghi được là phần riêng (`tien_chua_ghi`)."""
        cua, td = {i: {*x} for i, x in self.kq["cho_cua"].items()}, {k for k, v in tudogop.cua_may(self.tl).items() if v.get("cho")}
        for i, y in ((self.tl.get(tudogop.DONG) or {}).get("cua") or {}).items() if td else ():          # gõ để chờ cả dòng, ở câu nào thì thuộc câu đó
            if i != tudogop.SUA and (x := td & set(tudogop.mo(y))):
                cua.setdefault(i, set()).update(x)
        nhan, co = (None, *tukiem.ds_tien(self.shop.values())), {z[:2] for x in cua.values() for z in x}
        la = {(k["trang"], d["hang"], d["nhom"]) for k in self.goc["khoi"] for x in PHAN_DONG for d in self.dau_vao[k["i"], x] if d.get("tien_ma") not in nhan}
        if roi := {z for z in self.kq["cho"] if z[:2] not in co and (z in td or z not in la)}:
            cua[""] = roi
        return {i: tudogop.gon({(t, r, None) for t, r, _ in x}) for i, x in cua.items() if x}

    def _tt_cho(self, k: dict, qc: bool | None) -> dict:
        """Phần không có số nào ghi: còn hàng để chờ thì chờ xác nhận (QĐ955, QĐ957), không thì không ghi."""
        return {"tinhtrang": "de_cho", "so_dong": n} if (n := self._hang_cho(k, qc)) else {"tinhtrang": "khong_ghi"}

    def phan(self, da_ghi: bool) -> list:
        ra, cho = [], self._phan_cho()
        for k in self.goc["khoi"]:
            nen = {"trang": [k["trang"]], "vung": k["vung"] and {"trang": k["trang"], "tu": k["vung"][0], "den": k["vung"][1]} | ({"cot": k["khoang_cot"]} if k.get("khoang_cot") else {}), "sua": None}
            cot, i = k["cot"] or [], f"p{k['i']}"
            if k["khuon"] != "chiso_shop_ngay":
                khac = k["khuon"] in cachtach.KHUON_KHAC
                ra.append({"ma": i, "loai": k["khuon"], "ghi_vao": "doichieu" if k["khuon"] == "doi_chieu" else "giu_goc", "tinhtrang": "khong_ghi", "so_dong": k["so_dong"] or 0,
                           "cot": cot, "mau": self._mau(k, range(len(cot))), "cot_bo": self._cot_bo(k), "tu_ban": None if khac else ban_ghi(k["khuon"], self.dinhdang), **nen})
                continue
            nhan = {id(d) for x, d in self.nhan if x["i"] == k["i"]}
            co, truoc = [d for x, d in self.co if x["i"] == k["i"]], len(ra)
            for duoi, vao, thuoc, truong in (("", "chiso_shop", lambda f: f not in QC, BAN_HANG), ("q", "quangcao_tieu", lambda f: f in QC or f in ("shop", "ngay", "tien_ma"), QC)):
                if not any(x["truong"] in truong for x in cot):
                    continue
                hoi = (k["i"], bool(duoi)) in cho                      # phần còn câu: đếm cả dòng mà bước kiểm đã lấy số ra để hỏi
                ds = [(d | {"gt": self.gt_dau.get(id(d), {}) | d["gt"]} if hoi else d, id(d) in nhan) for d in co]
                ds = [(d, y) for d, y in ds if any(f.partition("@")[0] in truong and _gt(d, f) is not None for f in d["gt"])]
                if (doi := self._doi_phan(k, bool(duoi))) and not ds:          # cả phần là tổng tháng, tổng tuần của các ngày đã có số: chỉ để so
                    ra += doi
                    continue
                chi = [j for j, x in enumerate(cot) if thuoc(x["truong"])]
                ghi, ds = any(y for _, y in ds), [d for d, _ in ds]
                ky = {x for d in ds if (x := _loai_ky(tukiem._Kiem.ngay(d)))}
                ra.append({"ma": i + duoi, "loai": k["khuon"], "ghi_vao": vao, "tinhtrang": "cho_traloi" if hoi else "khong_ghi" if not ds else "da_ghi" if da_ghi else "se_ghi",
                           "so_dong": len({r for d in ds for r in _hang_nguon(d, bool(duoi))}) or (k["so_dl"] or 0 if hoi else 0), "cot": [cot[j] for j in chi], "mau": self._mau(k, chi), "cot_bo": self._cot_bo(k) if not duoi else [], "tu_ban": None, **nen, "ky": ky.pop() if len(ky) == 1 else None}
                          | ({} if hoi or ds else self._tt_cho(k, bool(duoi))))
                ra += doi
            if len(ra) == truoc:                      # chưa cột nào rõ là số bán, quảng cáo: phần vẫn ở màn để trả lời, để đổi lại
                ra.append({"ma": i, "loai": k["khuon"], "ghi_vao": "chiso_shop", "tinhtrang": "cho_traloi", "so_dong": k["so_dl"] or 0,
                           "cot": cot, "mau": self._mau(k, range(len(cot))), "cot_bo": self._cot_bo(k), "tu_ban": None, **nen, "ky": None}
                          | ({} if {(k["i"], False), (k["i"], True)} & cho else self._tt_cho(k, None)))
            if k["hang_tong"]:
                ra.append({"ma": i + "t", "loai": "doi_chieu", "ghi_vao": "doichieu", "tinhtrang": "khong_ghi", "so_dong": len(k["hang_tong"]), "cot": [], "mau": [], "cot_bo": [],
                           "tu_ban": None, **nen, "vung": {"trang": k["trang"], "tu": k["hang_tong"][0], "den": k["hang_tong"][-1]}})
        return ra

    @staticmethod
    def _mau(k: dict, chi) -> list:
        return [{"hang": r, "cot": c, "o": [o[j] if j < len(o) else None for j in chi] if k["cot"] else o} for r, c, o in k["mau"] or ()]

    def _cot_bo(self, k: dict) -> list:
        return [t or c for q in self.goc["bao"] if q["ma"] == "chua-dung" and q["trang"] == k["trang"] and k["vung"] and q.get("phan") in (None, k["i"]) for c, t in zip(q["cot"], q["ten"])]

    def _mot_shop(self, chi) -> str | None:
        """Các dòng thỏa `chi` của đúng 01 shop đã biết → tên shop."""
        shop = {d.get("shop_ma") for k, d in self.het if chi(k, d)}
        return self.shop[ma]["ten"] if len(shop) == 1 and (ma := shop.pop()) in self.shop else None

    # ---- điều chỉ báo
    @staticmethod
    def _gom_cho(bao: list, cua: dict) -> list:
        """01 câu có thể để chờ nhiều lần (vài dòng gõ, phần còn lại bấm nút; từng shop): gom thành 01 dòng báo, đếm đủ số dòng, dòng chờ ở 02 cột vẫn là 01 dòng.
        `cua` = {câu: các dòng đang chờ}."""
        ra, co = [], {}
        for q in bao:
            if q["ma"] != "cot-cho":
                ra.append(q)
            elif x := co.get(q["cau"]):
                x |= {"so_dong": len(cua.get(q["cau"]) or ()) or x["so_dong"] + q["so_dong"], "tong": format((Decimal(x["tong"]) + Decimal(q["tong"])).normalize(), "f"), "rieng": [*(x.get("rieng") or ()), *(q.get("rieng") or ())], **({k: q[k] for k in ("cot", "ten")} if len(q["cot"]) > len(x["cot"]) else {})}
            else:
                ra.append(co.setdefault(q["cau"], dict(q)))
        return ra

    def bao(self, khac: int) -> list:
        ra, la, dv = [], [], {}
        them = lambda ma, so_, **x: ra.append({"ma": ma, "so": so_, "them": x or None})
        cua_tong = {(k["trang"], x[0], x[1]): x[2].partition("@")[0] for k in self.goc["khoi"] for x in k["tong"] or ()}
        for q in self._gom_cho(self.kq["bao"], self.kq["cho_cua"]):
            t, ma = q["trang"], q["ma"]
            if ma == "K5":
                them("lech_tong", len(q["hang"]), trang=t, hang=q["hang"][0], cot=q["cot"][0], tieu_de=self._tieu(t, q["cot"][0], q["hang"]), tep=q["so"][0], tinh=q["so"][1], tien=q["tien"], truong=cua_tong.get((t, q["hang"][0], q["cot"][0])))
            elif ma == "so-khong-dung":
                them("so_khong_dung", int(q["so"][0]), trang=t)
            elif ma == "chua-dung":
                them("cot_bo", len(q["cot"]), trang=t, cot=q["cot"], tieu_de=q["ten"])
            elif ma == "chua-mo":
                them("chua_mo", q["so_dong"], trang=t, loai=q["khuon"], tu_ban=ban_ghi(q["khuon"], self.dinhdang))
            elif ma == "chia":
                so, lan, le = (*q["vd"], None)[:3]
                hien = Decimal(so) / 1000 ** max(lan, 0)
                if le is not None:          # số Excel hiện ra: làm tròn theo số chữ số lẻ của khuôn
                    hien = hien.quantize(Decimal(1).scaleb(-le), ROUND_HALF_UP)
                them("chia_hienthi", len(q["hang"]), trang=t, cot=q["cot"][0], tieu_de=self._tieu(t, q["cot"][0], q["hang"]), so=so,
                     hien=format(hien.normalize(), "f") if lan > 0 else None)      # định dạng tùy số lớn nhỏ thì không nêu số hiện
            elif ma in ("ky-khac", "tuan-trung"):         # quý, năm, khoảng ngày chưa ghi được; tuần đã nhường cho tuần trùng nhiều ngày hơn
                them(ma.replace("-", "_"), q["so_dong"], trang=t, hang=q["hang"], ky=[{"tu": x[0], "den": x[1]} if (x := docgia.dau_cuoi(y)) else {"chu": y} for y in q["ky"]])
            elif ma == "tien-chua-ghi":
                la.append(q)
            elif ma == "cot-cho":            # tổng đúng như tệp, chưa nhân đơn vị: chưa rõ là số gì
                cua = [(k, d) for k in self.goc["khoi"] if k["i"] == q["phan"] for x in ("dong", "hoi_dong", "cho_dong") for d in k[x]] if q["la_tien"] else ()
                them("cot_cho", q["so_dong"], cau=q["cau"], trang=t, cot=q["cot"][0] if q["cot"] else None, cac_cot=q["cot"], tieu_de=q["ten"], so_dong=q["so_dong"], **({"tong": q["tong"], "tien": q["tien"] or (self._tien_ds(cua) if cua else None)} | self._tong_tien(q)))
            elif ma == "tien-go":
                them("tien_khac_tep", q["so_dong"], trang=t, tien=q["tien"], tep=q["tep"], ten=self._mot_shop(lambda k, d: k["trang"] == t and d.get("tien_tl") and d.get("tien_ma") == q["tien"]))
            elif ma == "don-vi-go":
                dv.setdefault(q["he_so"], []).append(q)
            elif ma == "khong-cong":
                them("khong_cong", q["so_dong"])
            elif ma == "hang-bo":
                them("hang_bo", q["so_dong"], **{k: [self.tien(Decimal(v), t) for t, v in x.items()] for k, x in q["tien"].items()})
        for hs, ds in sorted(dv.items()):          # số đang nhân theo đơn vị người nạp gõ: màn luôn nêu, kèm 01 số ví dụ
            them("don_vi_go", sum(q["so_dong"] for q in ds), he_so=hs, mau=ds[0]["mau"], ten=(ds[0]["ten"] if len(ds) == 1 and ds[0].get("ten") else None) or self._mot_shop(lambda k, d: any(y[0] == hs for y in (d.get("he_so_go") or {}).values())))
        if la:          # loại tiền Kho sạch chưa nhận: các hàng nằm chờ
            ten = lambda ma: self.shop[ma]["ten"] if ma in self.shop else None
            them("tien_chua_ghi", sum(q["so_dong"] for q in la), cac_trang=sorted({t for q in la for t in q.get("cac_trang") or ()}), dong=[{"tien": q["tien"], "shop": q["shop"], "ten": ten(q["shop"]), "so_dong": q["so_dong"]} for q in la])
        if cho := set(self.kq["cho"]):          # hàng để chờ; ngày vẫn ghi mà còn hàng để chờ thì số của ngày đó có thể thiếu
            ngay = sorted(self.kq["ngay_cho"] & {(tukiem._Kiem.ngay(d), d.get("shop_ma")) for _, d in self.nhan})
            nhan = tukiem.ds_tien(self.shop.values())
            cung = len(cho & {(k["trang"], d["hang"], d["nhom"]) for k, d in self.het if d.get("tien_ma") not in (None, *nhan)}) if la else 0      # đã đếm ở `tien_chua_ghi`
            them("cho", len(cho), so_ngay=len(ngay), ngay=[{"shop": s, "ten": self.shop[s]["ten"], "ngay": n} for n, s in ngay[:NGAY_CHO]], **({"cung_tien": cung} if cung else {}))
        if tong := self._tong_doichieu():
            dong = sorted(tong, key=lambda x: not x["lech"])[:NGAY_CHO]
            vi_sao = self._vi_sao() if dong[0]["lech"] else None
            them("tong_doichieu", len(tong), nguon="tep", lech=sum(x["lech"] for x in tong), **self._dau_lech(tong), dong=[x | {"ly": vi_sao(**x.pop("_"))} if x["lech"] else x for x in dong])
        if tong := self._tong_ngay():
            them("tong_ngay", sum(x["so_ngay"] for x in tong), dong=tong[:NGAY_CHO])
        if x := [k for k in self.goc["khoi"] if k["khuon"] == "doi_chieu"]:          # máy chưa so các bảng này với số nào
            them("tonghop", len(x), dong=[{"trang": k["trang"], "so_dong": k["so_dong"] or 0, "so_mau": k.get("so_mau")} for k in x])
        if khac:
            them("bocuc_doi", khac)
        for x in self.goi["chua_doc"]:
            them("chua_het", x["hang"], trang=x["trang"])
        co_cot = {x["truong"] for k in self.goc["khoi"] if k["khuon"] == "chiso_shop_ngay" for x in k["cot"] or ()}
        ngay = lambda dk: Counter(docgia.la_tong(n) for n in {d["gt"]["ngay"][0] for _, d in self.nhan if "ngay" in d["gt"] and dk(d)})
        tam = lambda x, ly: them("tamtinh", x[False], loai=ly, **({"ky_dai": x[True]} if x[True] else {}))           # `ky_dai` = số tổng tuần, tổng tháng
        co_don = lambda d: _gt(d, "so_don") is not None or _gt(d, "gmv") is not None
        thieu_hh = ngay(lambda d: co_don(d) and all(_gt(d, f) is None for f in HUY_HOAN))
        if thieu_hh:
            tam(thieu_hh, "thieu_huyhoan" if co_cot & set(HUY_HOAN) else "khong_cot_huyhoan")
        if thieu_qc := ngay(lambda d: co_don(d) and not quang_cao(d)):
            tam(thieu_qc, "thieu_quangcao")
        return ra

    def _tong_ngay(self) -> list:
        """Hàng tổng của từng ngày (Video, Live, Tổng) đã nhận ra nhờ nhãn và số khớp nên không cộng: theo shop, số ở các hàng đó và số máy cộng các hàng còn lại."""
        cua = {(k["trang"], d["hang"]): d for k, d in self.het}
        gom = defaultdict(lambda: [set(), Decimal(0), Decimal(0)])
        for k in self.goc["khoi"]:
            for _, cap, con in k.get("tong_ngay") or ():
                if not (d := next((d for r in con if (d := cua.get((k["trang"], r)))), None)):
                    continue
                co = {f for f, _, _ in cap}
                f = next((f for f in ("gmv", "so_don") if f in co), None) or "quangcao"
                x = gom[d.get("shop_ma"), self.ten_shop(d), f, d.get("tien_ma")]
                x[0].add(tukiem._Kiem.ngay(d))
                for g, a, b in cap:
                    if g == f or f == "quangcao" and g in QC:
                        x[1] += Decimal(a)
                        x[2] += Decimal(b)
        so = lambda v, f, t: {"tien": None, "so": int(v)} if f == "so_don" else self.tien(v, t)
        return [{"shop": ma, "ten": self.shop[ma]["ten"] if ma in self.shop else ten, "cot": f, "so_ngay": len(n), "tep": so(a, f, t), "tinh": so(b, f, t)} for (ma, ten, f, t), (n, a, b) in gom.items()]

    def _tong_doichieu(self) -> list:
        """Tổng tháng, tổng tuần của shop có số ngày trong tệp (QĐ936): so với tổng các ngày trong tệp, theo GMV (không có thì số đơn), quảng cáo theo tổng quảng cáo."""
        cua = [x for x in self.kq["doi_tong"] if x["trong_tep"]]
        ngay = defaultdict(list)
        for _, d in self.co if cua else ():
            if (n := tukiem._Kiem.ngay(d)) and len(n) == 10:
                ngay[d.get("shop_ma")].append((n, d))
        ra = []
        for x in cua:
            tu, den = docgia.khoang(x["ky"])
            ds = [d for n, d in ngay[x["shop"]] if tu <= n <= den]
            f = None if x["qc"] else next((f for f in ("gmv", "so_don") if x["so"].get(f) is not None and any(_gt(d, f) is not None for d in ds)), None)
            tep = sum(quang_cao({"gt": {g: (v,) for g, v in x["so"].items()}}).values()) if x["qc"] else x["so"].get(f)
            co = [v for d in ds for v in ([_gt(d, f)] if f else quang_cao(d).values() if x["qc"] else ()) if v is not None]
            if tep is None or not co:
                continue
            la_tien = x["qc"] or f == "gmv"
            so = lambda v: self.tien(v, x["tien"]) if la_tien else {"tien": None, "so": int(v)}
            lech = not x["khoang"] and abs(tep - sum(co)) > apcach.CO
            ra.append(({"_": {"shop": x["shop"], "tu": tu, "den": den, "f": f or "qc", "tep": tep, "ngay": sum(co)}} if lech else {}) | {"shop": x["shop"], "ten": self.shop[x["shop"]]["ten"], "ky": x["ky"], "nhom": "qc" if x["qc"] else "ban", "so_ngay": len({n for n, _ in ngay[x["shop"]] if tu <= n <= den}),
                       "tep": so(tep), "ngay": so(sum(co)), "lech": lech} | khoang_ra(x["khoang"]))
        return ra

    @staticmethod
    def _dau_lech(tong: list) -> dict:
        """01 dòng cho đầu trang khi tổng trong tệp lệch: cộng mọi tổng cùng loại số, cùng loại kỳ, kể cả shop khớp; ưu tiên GMV, rồi số đơn, quảng cáo."""
        loai = lambda x: (x["nhom"] == "qc", x["tep"]["tien"] is None, docgia.loai_ky(x["ky"]) != "thang", x["tep"]["tien"] or "")
        lech = sorted((x for x in tong if x["lech"]), key=loai)
        if not lech:
            return {}
        cua = list({(x["shop"], x["ky"]): x for x in sorted(tong, key=lambda x: x["lech"]) if loai(x) == loai(lech[0])}.values())
        cong = lambda ds, c: {"tien": lech[0]["tep"]["tien"], "so": sum(x[c]["so"] for x in ds)}
        if cong(cua, "tep") == cong(cua, "ngay"):          # 02 chỗ lệch bù nhau vẫn là lệch: nêu 01 chỗ
            cua = lech[:1]
        return {"dau": {"cot": "quangcao" if lech[0]["nhom"] == "qc" else "gmv" if lech[0]["tep"]["tien"] else "so_don", "tep": cong(cua, "tep"), "tinh": cong(cua, "ngay")}}

    def _vi_sao(self):
        """Vì sao tổng trong tệp lệch tổng các ngày (QĐ939): máy tự tìm, tự cộng lại, lấy lý do đầu tiên đúng. Chỉ để giải thích, không đổi số ghi."""
        so = lambda d, f: (sum(q.values()) if (q := quang_cao(d)) else None) if f == "qc" else _gt(d, f)
        khac = lambda a, b: abs(a - b) > apcach.CO
        cua, tung, ngoai, ten = {id(d) for _, d in self.co}, defaultdict(Counter), defaultdict(list), {}
        tien = defaultdict(set)
        goc = mo_goi(self.goi)["khoi"]          # số trước khi các phép kiểm bỏ bớt
        for _, d in self.co:
            ten.setdefault(self.ten_moi(d), d.get("shop_ma"))
            tien[d.get("shop_ma")] |= {d.get("tien_ma")} - {None}
        for k, k0 in zip(self.goc["khoi"], goc):
            for x in PHAN_DONG:
                for d, d0 in zip(self.dau_vao[k0["i"], x], k0[x]):
                    n, s = tukiem._Kiem.ngay(d), d.get("shop_ma") or ten.get(self.ten_moi(d))
                    if not s or not n or len(n) != 10:
                        continue
                    for f in ("gmv", "so_don", "giatri_huy", "giatri_hoan", "qc"):
                        if id(d) in cua and (v := so(d, f)) is not None:
                            tung[s, f][n] += v
                        elif v := so(d0, f):
                            ngoai[s, f].append((n, v, k["trang"], d["hang"]))
        co_so = sorted({n for x in tung.values() for n in x})

        def xet(shop, tu, den, f, tep, ngay) -> dict:
            trong, lech = lambda n: tu <= n <= den, tep - ngay
            tong = lambda s, g: sum((v for n, v in tung.get((s, g), {}).items() if trong(n)), Decimal(0))
            if (ds := [x for x in ngoai.get((shop, f), ()) if trong(x[0])]) and not khac(sum(x[1] for x in ds), lech):
                hang = sorted({(t, r) for _, _, t, r in ds})
                return {"ma": "hang_khac", "chac": True, "hang": [{"trang": t, "hang": r} for t, r in hang[:NGAY_CHO]], "so_hang": len(hang)}
            if f == "gmv":
                huy, hoan = tong(shop, "giatri_huy"), tong(shop, "giatri_hoan")
                for cot, v in ((("giatri_huy",), huy), (("giatri_hoan",), hoan), (("giatri_huy", "giatri_hoan"), huy + hoan)):
                    if v and not khac(v, -lech):
                        return {"ma": "khac_cot", "chac": True, "cot": list(cot)}
            con = {s: v for (s, g) in tung if g == f and s not in (None, shop) and tien[s] == tien[shop] and (v := tong(s, f))}
            for s in (*([s] for s in con), list(con)):
                if s and not khac(sum(con[x] for x in s), lech):
                    return {"ma": "shop_khac", "chac": True, "shop": [self.shop[x]["ten"] for x in s]}
            mot = [n for n, v in tung.get((shop, f), {}).items() if trong(n) and v and not khac(v, abs(lech))]
            if len(mot) == 1:
                return {"ma": "mot_ngay", "chac": True, "ngay": mot, "cong": lech > 0}
            if lech > 0:
                a, b = (date.fromisoformat(x) for x in (max(tu, co_so[0]), min(den, co_so[-1])))
                if thieu := [n for i in range((b - a).days + 1) if (n := (a + timedelta(i)).isoformat()) not in tung.get((shop, f), {})]:
                    return {"ma": "thieu_ngay", "chac": False, "ngay": thieu[:NGAY_NEU], "so_ngay": len(thieu)}
            return {"ma": "chua_ro", "chac": False}
        return xet

    def _hieu_ngay(self) -> list:
        """Bảng ghi số của từng ngày, không câu nào hỏi: màn vẫn nêu cách hiểu này (QĐ939). Mỗi bảng 01 dòng."""
        cua = {k["i"]: k for k in self.goc["khoi"]}
        ra = []
        for i, n in self.kq["la_ngay"]:
            o, chu = cua[i].get("o_ngay") or (None, None)
            ra.append({"trang": cua[i]["trang"], "o": o, "chu": chu, "so_ngay": len(n), "tu": n[0], "den": n[-1], "lien": (date.fromisoformat(n[-1]) - date.fromisoformat(n[0])).days == len(n) - 1})
        return ra

    def _ky_nho(self) -> list:
        """Kỳ của số lấy theo câu trả lời ở tệp trước: mỗi trang, mỗi cách hiểu 01 dòng; `ten` = tên các shop khi không phải mọi shop của tệp."""
        ra, het = defaultdict(list), {d.get("shop_ma") for _, d in self.het}
        for chon, ds in self.kq["ky_nho"]:
            for t, d in ds:
                ra[t, {"dung": "ngay", "tuan_dau": "tuan", "tuan_cuoi": "tuan"}.get(chon, chon)].append(d)
        return [{"trang": t, "ky": ky, "so_dong": len(ds), "ten": None if (co := {d.get("shop_ma") for d in ds}) >= het else [s["ten"] for s in self.shop.values() if s["ma"] in co]}
                for (t, ky), ds in ra.items() if ky in ("ngay", "tuan", "thang")]

    def o_lai(self) -> list:
        """[[trang, hàng, cột, hệ số, loại tiền]] của các ô đã gõ số thay ở dòng mà người nạp chọn lại loại tiền, đơn vị (CH11)."""
        return [[k["trang"], v[2][0], chu_cot(v[2][1]), d["dv_lai"].get(f, 1), d.get("tien_ma")] for k, d in self.het if d.get("so_go") and "dv_lai" in d for f, v in d["gt"].items() if f in tukiem.TIEN and v[2]]

    # ---- câu hỏi
    def dong_cua(self, q: dict) -> list:
        if "cung" in q:
            return [x for y in q["cung"] for x in self.dong_cua(y)]
        if "ds" in q:
            return [self.het[i] for i in sorted({self._vitri[id(d)] for d in q["ds"] if id(d) in self._vitri})]
        o = {tuple(x) for x in q["nhom"]} if q["nhom"] else set(q["hang"])
        return [(k, d) for k, d in self.het if k["trang"] == q["trang"] and ((d["hang"], d["nhom"]) if q["nhom"] else d["hang"]) in o]

    def khoa_cua(self, q: dict) -> set[tuple]:
        """Các dòng của câu: (trang, hàng, nhóm); câu về hàng bị bỏ thì hàng chưa là dòng số liệu nào."""
        if "cung" in q:
            return set().union(*map(self.khoa_cua, q["cung"]))
        if id(q) in self._khoa:
            return set(self._khoa[id(q)])
        if "ds" in q:
            return {(k["trang"], d["hang"], d["nhom"]) for k, d in self.dong_cua(q)}
        return {(q["trang"], *x) for x in q["nhom"]} if q["nhom"] else {(q["trang"], r, None) for r in q["hang"]}

    # ---- 01 cột trùng ở nhiều trang tính, ở nhiều ngày của bảng ngang: hỏi 01 lần (QĐ924, QĐ931)
    def cau_gop(self) -> list[dict]:
        """Các câu còn hỏi, đúng thứ tự; câu về nghĩa 01 cột trùng nhau ở nhiều trang thì gộp vào câu của trang đầu, câu đơn vị, dấu số của cùng 01 cột ở mọi ngày của bảng ngang gộp vào câu của ngày đầu; thêm `cung` = các câu đó. Bên trong vẫn 01 câu, 01 khóa."""
        ra, nhom, dem = [], {}, defaultdict(int)
        for q in self.kq["cau"]:
            if khoa := self._khoa_gop(q):
                dem[khoa, q["trang"]] += q["ma"] == "CH2"            # 01 trang có 02 bảng giống nhau: bảng thứ mấy đi với bảng thứ đó
                khoa = khoa, dem[khoa, q["trang"]]
                if khoa in nhom:
                    nhom[khoa].append(q)
                    continue
                nhom[khoa] = [q]
            ra.append((khoa, q))
        return [q | {"cung": ds, "so_dong": sum(y["so_dong"] for y in ds) if q["ma"] == "CH2" else len({z[:2] for z in self.khoa_cua({"cung": ds})})} if khoa and len(ds := nhom[khoa]) > 1 else q for khoa, q in ra]

    def _khoa_gop(self, q: dict) -> str | None:
        """02 câu ở 02 trang gộp được khi cùng khóa này: cùng kiểu câu, cùng cột, cùng lựa chọn, chưa trả lời phần nào; tiêu đề cả bảng, loại số liệu giống hệt; tên trang chỉ khác
        tên shop và chữ số (trang "Doanh thu", trang "Quảng cáo" có cùng cột "Số tiền" thì vẫn là 02 câu)."""
        if q["ma"] in NGANG:
            return self._khoa_ngang(q)
        if q["ma"] != "CH2" or q.get("ly") == "quangcao" or q["id"] in ((self.tl.get(tudogop.DONG) or {}).get("cua") or {}):
            return None
        phan = q["id"][len(f"CH2:{q['trang']}:"):].partition(":")[0]
        k = next((k for k in self.goc["khoi"] if str(k["i"]) == phan and k["trang"] == q["trang"]), None)
        if not k or not k["tieu_de"]:
            return None
        cot = q["lech"][0][3] if "quan_he" in q else q.get("hoi_cot")
        return json.dumps([q.get("ly"), "quan_he" in q, cot, q.get("nhan"), q["cot"], q["chon"] if "chon" in q else None, sorted(q.get("da_ro") or ()), k["khuon"], sorted(k["tieu_de"].items()), self._ten_trang(q["trang"])],
                          ensure_ascii=False, default=str)

    def _khoa_ngang(self, q: dict) -> str | None:
        """Bảng ngang: các câu ở cột cùng vị trí của mỗi nhóm cột gộp được khi cùng khóa này. Tên shop nằm ở đầu nhóm cột thì mỗi shop vẫn 01 câu: 02 shop có thể ghi 02 đơn vị."""
        phan, _, cot = q["id"][len(f"{q['ma']}:{q['trang']}:"):].partition(":")
        k, c = next((k for k in self.goc["khoi"] if str(k["i"]) == phan and k["trang"] == q["trang"]), None), cot.removeprefix("o:")
        if not k or not k.get("lap") or not (c.isalpha() and c.isupper()):
            return None
        (dau, buoc, cuoi), c = k["lap"], cachtach._so_cot(c)
        trong = lambda y: dau <= y < cuoi + buoc
        if not trong(c):
            return None
        shop = sorted({str(d["gt"]["shop"][0]) for _, d in self.dong_cua(q) if "shop" in d["gt"] and d["gt"]["shop"][2] and trong(d["gt"]["shop"][2][1])})
        return json.dumps([q["ma"], q["trang"], phan, cot[:2] == "o:", (c - dau) % buoc, q.get("ly"), q["chon"], q.get("dv_chu"), shop, [y["id"] for y in (self.tl.get(q["id"]) or {}).get("td") or ()]], ensure_ascii=False, default=str)

    def _ten_trang(self, trang: str) -> str:
        """Tên trang tính, bỏ tên shop của chính các dòng ở trang đó, bỏ chữ số."""
        ten = f" {' '.join(re.findall(r'[^\W_]+', tukiem.ten_gon(trang)))} "
        for s in sorted({x for k, d in self.het if k["trang"] == trang and (x := self.ten_shop(d)) and (d["gt"]["shop"][2] or self._shop_cua(d))}, key=len, reverse=True):
            ten = ten.replace(f" {' '.join(re.findall(r'[^\W_]+', s))} ", " ")
        return " ".join(re.sub(r"\d+", " ", ten).split())

    @staticmethod
    def dem_hang(ds: list[dict]) -> int:
        """Số hàng của các câu như màn thấy; 01 hàng của bảng ngang nằm ở mọi ngày: chỉ đếm 01 lần."""
        return len({(q["dulieu"]["trang"], r) for q in ds for a, b in q.get("cac_hang") or () for r in range(a, b + 1)}) or sum(q["so_dong"] for q in ds)

    @staticmethod
    def gop_man(ds: list[dict]) -> dict:
        """Các câu như màn thấy, mỗi trang (bảng ngang: mỗi ngày) 01 câu → 01 câu: `trang_ds`, `cung` = mã các câu, tổng của mọi trang; khác loại tiền thì `tong_ds` ghi riêng từng loại."""
        dl, tong = dict(ds[0]["dulieu"]), defaultdict(Decimal)
        for q in ds:
            for y in q["dulieu"].get("tong_ds") or [{"tien": q["dulieu"].get("tien") or q["dulieu"].get("tien_shop"), "tong": q["dulieu"].get("tong") or 0}]:
                tong[y["tien"]] += Decimal(y["tong"])
        chu = lambda v: format(v.normalize(), "f") if v else "0"
        if "tong" in dl:
            dl |= {"tong": chu(next(iter(tong.values())))} if len(tong) == 1 else {"tong": None, "tien": None, "tong_ds": [{"tien": t, "tong": chu(v)} for t, v in tong.items()]}
        if dl.get("lech"):
            dl["lech"] = dl["lech"] | {"so_dong": sum(q["dulieu"]["lech"]["so_dong"] for q in ds)}
        ten = [str(q["dulieu"].get("tieu_de") or "").split(" / ") for q in ds]
        if len({*map(tuple, ten)}) > 1 and (chung := " / ".join(x for x in ten[0] if all(x in y for y in ten))):          # bảng ngang: phần tiêu đề mọi ngày đều có, không nêu 01 ngày
            dl |= {"tieu_de": chung, "cac_cot": [x | ({"tieu_de": chung} if x["tieu_de"] == dl["tieu_de"] else {}) for x in dl.get("cac_cot") or ()]}
        if len({q["dulieu"].get("ten_shop") for q in ds}) > 1:
            dl["ten_shop"] = None
        return ds[0] | {"dulieu": dl, "so_dong": _Xem.dem_hang(ds), "con_ro": any(q.get("con_ro") for q in ds), "cung": [q["id"] for q in ds], "dau_cung": {q["id"]: q["dau"] for q in ds},
                        "trang_ds": [*dict.fromkeys(q["dulieu"]["trang"] for q in ds)]}

    def cau(self, q: dict) -> dict:
        if "cung" in q:
            return self.gop_man([self.cau(y) for y in q["cung"]])
        ma, ds, cot = q["ma"], self.dong_cua(q), q["cot"]
        c0 = cot[0] if cot else None
        mau = q.get("mau_o")
        if mau is None:
            f0 = {tukiem.docgia_cot(d, f): f for _, d in ds[:3] for f in d["gt"]}
            mau = [(d["gt"][f][2][0], d["gt"][f][2][1], str(d["gt"][f][0])) for _, d in ds for c in cot if (f := f0.get(c)) and f in d["gt"] and d["gt"][f][2] and d["gt"][f][0] is not None]
        dl = {"trang": q["trang"] or None, "cot": c0, "tieu_de": self._tieu(q["trang"], c0, q["hang"]), "mau": [{"o": f"{chu_cot(c)}{r}", "chu": x} for r, c, x in mau[:3]] or None,
              "cac_cot": [{"cot": c, "tieu_de": self._tieu(q["trang"], c, q["hang"])} for c in cot]}
        if ten := q.get("nhan") or q["id"][len(f"{ma}:{q['trang']}:"):].partition(":nhãn ")[2]:          # bảng ghi tên chỉ số theo hàng: tên đang hỏi thay tiêu đề cột
            dl |= {"tieu_de": ten, "nhan": ten, "cac_cot": [x | {"tieu_de": ten} for x in dl["cac_cot"]]}
        chon = getattr(self, f"_{ma.lower()}")(q, ds, dl, mau)
        if len(q.get("theo_trang") or ()) > 1:
            dl["trang"] = None
        chon = [*chon, self._c("de_cho")]
        return {"id": q["id"], "ma": ma, "ly": q.get("ly"), "so_dong": q["so_dong"], "dulieu": dl, "chon": chon, "traloi": None, "dau": self._dau_cau(q, ds), "con_ro": self._con_ro(q)} \
            | ({"cac_hang": tudogop.gon((None, r, None) for _, r, _ in self.khoa_cua(q))[0][2]} if ma in NGANG and self._khoa_ngang(q) else {})

    def _con_ro(self, q: dict) -> bool:
        """Để riêng câu này chờ thì còn số nào ghi được không, tính trên các dòng không thuộc câu khác (QĐ955): không còn thì màn không hiện nút "Ghi nhận phần đã rõ"."""
        so = lambda d, bo=lambda f: False: any(isinstance(x[0], Decimal) and not bo(f) for f, x in (self.gt_dau.get(id(d), {}) | d["gt"]).items() if f.partition("@")[0] in (*BAN_HANG, *QC))
        if any(so(d) for _, d in self.nhan):
            return True
        rieng = self._khoa_ma.get(q["id"], ())
        con = [d for k, d in self.dong_cua(q) if self._dem_khoa[z := (k["trang"], d["hang"], d["nhom"])] <= (z in rieng)]
        if q["ma"] == "CH16":                # các ngày mọi trang ghi giống nhau vẫn ghi; chỉ trùng quảng cáo thì số bán vẫn ghi
            return bool(con) and (q["loai"] == "quangcao" and any(so(d, apcach.la_qc) for d in con) or q["ngay_ro"] > 0)
        if q.get("ly") in ("qc_tong", "quangcao"):
            return any(so(d, apcach.la_qc) for d in con)
        if q["ma"] == "CH2":                 # chỉ cột đang hỏi nằm lại
            cua = {q["lech"][0][3]} if "quan_he" in q else set() if q.get("nhan") else {q["hoi_cot"]} if q.get("hoi_cot") else {*q["cot"]}
            return any(so(d, lambda f: tukiem.docgia_cot(d, f) in cua) for d in con)
        if q["ma"] == "CH14" and q["id"].rpartition(":")[2] not in ("aov", "lai"):          # chỉ cột đang hỏi đơn vị nằm lại
            khoa, k_cua = q["id"].split(":", 3)[3], {id(d): k for k, d in self.dong_cua(q)}
            return any(so(d, lambda f: tukiem.docgia_cot(d, f) == khoa[2:] if khoa.startswith("o:") else tudogop.khoa_dv(k_cua[id(d)], d, f) == khoa) for d in con)
        if q["ma"] in ("CH3", "CH11", "CH14") and q.get("nghi"):          # chỉ các số đang nghi nằm lại
            return any(so(d, lambda f: f.partition("@")[0] in q["nghi"]) for d in con)
        if q["ma"] == "CH4":
            return any(so(d, lambda f: tukiem.docgia_cot(d, f) in q["cot"]) for d in con)
        if q["ma"] == "CH12":                # chỉ ô không đọc được nằm lại; thiếu shop, thiếu ngày thì cả dòng nằm lại
            ro = lambda d: all(x[0] is not None for f, x in d["gt"].items() if f in tukiem.KHOA)
            return any(ro(d) and so(d, lambda f: "ds" in q and tukiem.docgia_cot(d, f) in q["cot"]) for d in con)
        return False

    @staticmethod
    def _dau_cau(q: dict, ds: list) -> str | None:
        """Dấu của đúng các hàng, các số mà câu này hỏi. Câu trả lời "số này đúng" hoặc "bỏ hàng này" chỉ có giá trị khi hàng và số còn y như lúc
        trả lời; câu về cách đọc (nghĩa cột, dấu số, loại tiền, tên shop) thì không theo từng số."""
        i, ma = q["id"], q["ma"]
        if "o_go" in q:                   # số đã gõ nay hiểu được 02 cách: gõ thêm số trần khác, đổi đơn vị lần nữa thì hỏi lại; bớt số thì vẫn là câu đó
            return bam([q["lai"]], 16) + ":" + "".join(sorted({bam([*o, str(v)], 6) for o, v in zip(q["o_go"], q["gia_go"])}))
        if "trai" in q:                   # chọn cột quảng cáo: theo các cột, và số có trái với cách nào không
            x = [q["chon"], q["trai"]]
        elif ma == "CH16":
            x = [q["chon"], q["so"]]
        elif q.get("ly") in tukiem.KY:
            x = [q["ly"], q["ngay_ky"]]
        elif ma in ("CH6", "CH7"):
            x = [q["hang"], q["nhom"], q.get("tong")]
        elif i.startswith("CH3::"):          # số đó là loại tiền gì: cách đọc của shop, của loại tiền trong mã câu, không theo từng số
            x = [q["chon"], q.get("ly")]
        elif ma in ("CH10", "CH11") or ma == "CH2" and "quan_he" in q or i.endswith((":aov", ":ngung")):
            nghi = set(q.get("nghi") or ())
            vet = {bam([k["trang"], d["hang"], d["nhom"], d.get("tien_ma") if f in tukiem.TIEN else None, f, str(y[0])], 6) for k, d in ds for f, y in d["gt"].items()
                   if (not nghi or f.partition("@")[0] in nghi) and f not in (d.get("so_go") or ())}          # số người nạp gõ thay không phải số câu này hỏi
            return bam([q["chon"], q.get("ly")], 16) + ":" + "".join(sorted(vet))
        else:
            return None
        return bam(x, 16)

    @staticmethod
    def _c(ma, goiy=False, ketqua=None) -> dict:
        return {"ma": ma, "goiy": goiy, "ketqua": ketqua}

    @staticmethod
    def _dem(v: str) -> int | float:
        return int(x) if (x := Decimal(v)) == x.to_integral_value() else float(x)

    def _hang_mau(self, q: dict) -> list:
        return [{"hang": r, "cot": None, "o": o, "o_cot": c} for r, o, c in q.get("hang_mau") or ()]

    def _tong_tien(self, q: dict) -> dict:
        """Tổng của phần đang hỏi, đang chờ theo từng loại tiền: loại tiền của hàng trước, không ghi thì theo loại tiền shop khai. 01 loại → {tien}; từ 02 loại → {tong: None, tien: None,
        tong_ds}; không có số tiền → {}."""
        if not (ds := q.get("rieng")):
            return {}
        if self._dong_o is None:
            self._dong_o = {(k["trang"], d["hang"], d["nhom"]): d for k in self.goc["khoi"] for x in ("dong", "hoi_dong", "cho_dong") for d in k[x] or ()}
        g = defaultdict(Decimal)
        for ma, so, z in ds:
            if not ma and (d := self._dong_o.get((q["trang"], *z))):
                ma = d.get("tien_ma") or (self._shop_cua(d) or {}).get("tien")
            g[ma] += Decimal(so)
        if len(g) == 1:
            return {"tien": t} if (t := next(iter(g))) else {}
        return {"tong": None, "tien": None, "tong_ds": [{"tien": t, "tong": format(v.normalize(), "f") if v else "0"} for t, v in g.items()]}

    def _tien_ds(self, ds) -> str | None:
        """Loại tiền của các dòng khi chỉ có 01 loại; chưa rõ thì theo shop đang khai khi mọi shop cùng 01 loại."""
        co = {d["tien_ma"] for _, d in ds if d.get("tien_ma")} or {s["tien"] for _, d in ds if (s := self._shop_cua(d)) and s.get("tien")}
        return next(iter(co)) if len(co) == 1 else None

    def _shop_cua(self, d: dict) -> dict | None:
        if ma := d.get("shop_ma") or d.get("shop_moi"):
            return self.shop.get(ma)
        return self._shop_theo(self.ten_moi(d))

    def _shop_theo(self, ten) -> dict | None:
        ten = ten and tukiem.ten_gon(str(ten))
        co = [s for s in self.shop.values() if ten and ten in {tukiem.ten_gon(x) for x in (s["ten"], *(s.get("ten_khac") or ()))}]
        return co[0] if len(co) == 1 else None

    # ---- hàng gõ chuyển sang shop khác sau khi câu loại tiền, đơn vị đã có câu trả lời
    def dau_go(self, q: dict) -> str:
        """Dấu của các hàng đang được gõ chuyển shop ở trang của câu; không có hàng nào thì rỗng."""
        ds = sorted(([d["hang"], d["nhom"], d["shop_moi"]] for k, d in self.het if d.get("shop_doi") and k["trang"] == q["trang"]), key=str)
        return bam(ds, 16) if ds else ""

    def doi_shop(self, q: dict, t: dict | None) -> bool:
        """Từ lúc trả lời câu loại tiền, đơn vị này tới nay có hàng được gõ chuyển shop, hoặc trả về shop cũ. Câu người nạp vừa trả lời chưa mang dấu: không phải."""
        return bool(t) and q["ma"] in ("CH3", "CH14") and "::" not in q["id"] and not q["id"].endswith(":aov") and t["chon"] != TU_DO and ("shop_go" in t or t.get("boi") == "ai") and t.get("shop_go", "") != self.dau_go(q)

    def shop_co(self, q: dict) -> list:
        """Mã các shop đang có trong câu, lưu kèm câu người nạp trả lời: câu đó nói về các shop này, kể cả shop của hàng đã gõ chuyển tới (QĐ931)."""
        return sorted({s["ma"] for _, d in self.dong_cua(q) if (s := self._shop_cua(d))})

    def _shop_moi(self, q: dict, t: dict) -> tuple[set, set]:
        """(mã các shop của những hàng không chuyển, hoặc đã có trong câu lúc người nạp trả lời `t`; mã các shop chỉ có ở hàng chuyển tới sau đó)."""
        ds = [(s["ma"], d.get("shop_doi")) for _, d in self.dong_cua(q) if (s := self._shop_cua(d))]
        cu = {ma for ma, doi in ds if not doi or ma in (t.get("shop_co") or ())}
        return cu, {ma for ma, _ in ds} - cu

    def giu_nay(self, q: dict, t: dict) -> dict:
        """{mã shop: đơn vị} áp riêng sau khi hàng chuyển shop: shop mới theo đơn vị đã nhớ của nó; shop mới chưa biết mà câu do máy trả lời thì các shop còn lại giữ
        đơn vị đang dùng, chỉ hỏi shop mới (QĐ924, QĐ935)."""
        t = t.get("goc") or t
        x, (cu, moi) = self._nho_dv(q), self._shop_moi(q, t)
        nho = {ma: n for ma in moi if (x.get("dv_chu") or "") == (q.get("dv_chu") or "") and self._tin_nho(self.shop[ma], x) and (n := (x.get("shop") or {}).get(ma))}
        ra = {ma: n for ma, n in (t.get("giu") or {}).items() if ma in cu} | {ma: n for ma, n in nho.items() if n != t["chon"]}
        return ra | {ma: t["chon"] for ma in cu - {*ra}} if moi - {*nho} and t.get("boi") == "ai" and type(t["chon"]) is int else ra

    def tra_loi_nay(self, q: dict, c: dict, t: dict) -> dict | None:
        """Câu trả lời `t` sau khi hàng chuyển shop. Các shop cũ giữ điều đang dùng; shop mới đã biết thì theo đúng shop mới, chưa biết thì hỏi riêng shop đó nếu câu do
        máy trả lời, còn câu người nạp đã trả lời thì giữ, không hỏi lại (QĐ924, QĐ931, QĐ935). None = xét lại từ đầu."""
        t = t.get("goc") or t
        cu, moi = self._shop_moi(q, t)
        may = t.get("boi") == "ai"
        if q["ma"] == "CH14":
            if (giu := {*(t.get("giu") or ())}) and giu >= cu | moi:          # câu trả lời chỉ nói về shop nay không còn
                return self.tu_biet(q, c, True)
            y = None if cu or not moi else self.tu_biet(q, c, True)
            return y or (None if may and moi else t)
        if not moi or t["chon"] == "de_cho":
            return t
        ten = {self.ten_moi(d): s["ma"] for _, d in self.dong_cua(q) if (s := self._shop_cua(d))}
        y = self.tu_biet(q, c, True) or {"chon": "theo_shop", "them": {}}
        them = {n: v for n, ma in ten.items() if (v := (t["them"].get(n) if t["chon"] == "theo_shop" else t["chon"]) if ma in cu else (y["them"].get(n) if y["chon"] == "theo_shop" else y["chon"]))}
        if len({*ten.values()}) < len(cu | moi) or not {*them} & {n for n, ma in ten.items() if ma in moi}:          # 02 shop trùng tên, hoặc chưa biết gì về shop mới
            return t if not may else {"chon": "theo_shop", "them": them, "boi": "ai", "can": t["can"], "goc": t} if them and len({*ten.values()}) == len(cu | moi) else None
        if not may and t["chon"] != "theo_shop":
            them = {n: t["chon"] for n in ten} | them
        return {k: v for k, v in y.items() if k in ("can", "nho", "cho_ct")} | {"chon": "theo_shop", "them": them, "boi": "ai", "goc": t}

    def _ch1(self, q, ds, dl, mau):
        dl |= {"loai": q["con_hop"], "hang_mau": self._hang_mau(q)}
        return [self._c(c) for c in q["chon"]]

    def _ch2(self, q, ds, dl, mau):
        truong = [f for f in cachtach.KHUON["chiso_shop_ngay"][2] if f not in cachtach.TRUONG_KY]
        dl["lech"] = dl["qc"] = None
        if q.get("ly") == "quangcao":
            dl |= {"cot": None, "tieu_de": None, "qc": [x | self._nho_nhat(x) for x in q["qc"]], "dong_mau": self._dong_mau(q)}
            return [self._c(c, ketqua=[self._nho_nhat(x) for x in q["ketqua"][c]]) for c in q["chon"]]
        if "quan_he" in q:
            r, tep, tinh, ket = q["lech"][0]          # bảng ngang: cột kết quả của nhóm có số lệch
            dl |= {"cot": ket, "tieu_de": self._tieu(q["trang"], ket, q["hang"]), "lech": {"hang": r, "tinh": tinh, "tep": tep, "so_dong": q["so_lech"],
                                                                                      "mau": [{"hang": r, "tep": a, "tinh": b} for r, a, b, _ in q["lech"]]}}
            return [self._c("dung"), *(self._c(f) for f in truong if f not in q["da_ro"]), self._c("khong_dung")]
        dl |= {"truong": q.get("truong"), "hang_mau": [{"hang": r, "cot": None, "o": o, "o_cot": c} for r, o, c in q.get("mau_cot") or ()]}
        if c := q.get("hoi_cot"):              # 01 cột chưa rõ là số gì; tổng đúng như tệp, chưa nhân đơn vị
            dl |= {"cot": c, "tieu_de": q.get("nhan") or self._tieu(q["trang"], c, q["hang"]), "tong": q["tong"], "tien": q["tien_cot"], "tien_shop": self._tien_ds(ds)}
            if "tong_ds" in (y := self._tong_tien(q)) or not dl["tien"] and y.get("tien") not in (None, dl["tien_shop"]):          # tệp ghi loại tiền khác loại shop khai
                dl |= y
        return [self._c(c) for c in q["chon"]]

    def _nho_nhat(self, x: dict) -> dict:
        """{tien, so: số thập phân} → {tien, so: số nguyên theo đơn vị nhỏ nhất}."""
        return self.tien(Decimal(x["so"]), x["tien"])

    def _dong_mau(self, q: dict) -> list:
        return [x | {"so": [None if v is None else self.tien(Decimal(v), x["tien"])["so"] for v in x["so"]]} for x in q["dong_mau"]]

    def _ch3(self, q, ds, dl, mau):
        theo: dict = {}
        for _, d in ds:
            s = self._shop_cua(d)
            theo.setdefault(self.ten_moi(d), [s, 0, []])[1] += 1
        dl["shop"] = [{"shop": s and s["ma"], "ten": s and s["ten"], "ten_tep": t, "tien": s and s.get("tien"), "so_dong": n} for t, (s, n, _) in theo.items() if t]
        dem = defaultdict(int)
        for _, d in self.het:
            if d.get("tien_ma"):
                dem[d["tien_ma"]] += 1
        khai = [x["tien"] for x in dl["shop"] if x["tien"]]
        goiy = khai[0] if khai and len(set(khai)) == 1 and len(khai) == len(dl["shop"]) else None
        if q.get("ly") == "chon_lai":
            goiy = None
        elif "::" in q["id"]:            # tệp có ghi loại tiền, khác loại shop đang khai
            s = self.shop[q["shop"]]
            dl["dong"] = [{"ghi": m, "so": n} for m, n in sorted(dem.items()) if m in (s["tien"], q["ghi"])]
            dl["ghi"] = q["ghi"]
            dl["khai"] = {"shop": s["ma"], "ten": s["ten"], "tien": s["tien"]}
            return [self._c(m) for m in q["chon"]]
        dl["dong"] = [{"ghi": m, "so": n} for m, n in sorted(dem.items())] + [{"ghi": x, "so": q[f]} for x, f in ((None, "khong_ghi"), ("khac_nhau", "khac_nhau")) if q.get(f)]
        ghi = tukiem.ds_tien(self.shop.values())
        ds_tien = [m for m in dict.fromkeys([*khai, *ghi]) if m in ghi]
        if q.get("ly") == "chon_lai":
            return [self._c(m) for m in ds_tien]
        theo_shop = [self._c("theo_shop", ketqua={x["ten_tep"]: x["tien"] for x in dl["shop"]})] if len(set(khai)) > 1 else []
        return [*theo_shop, *(self._c(m, m == goiy) for m in ds_tien)]

    def _tin_nho(self, s: dict | None, x: dict) -> bool:
        """Điều đã nhớ (`x`, khóa "nho:…") của shop dùng được: shop còn số trong sổ, hoặc lúc nhớ shop chưa khai công ty nên số của tệp trước còn chờ."""
        return bool(s) and bool((self.so_cu.get(s["ma"]) or {}).get("co") or s["ma"] in x.get("cho_ct", ()))

    # ---- câu máy tự trả lời, 0 lượt AI
    def tu_biet(self, q: dict, c: dict, ca_mo: bool = False) -> dict | None:
        """Câu có đúng 01 cách trả lời theo điều đã biết (QĐ935, QĐ924): loại tiền, đơn vị đã trả lời ở tệp trước của đúng shop, đúng bố cục; loại tiền shop
        khai khi shop đã đủ số cũ; số trước ngày khai shop; vài hàng số bất thường thì ghi đúng như tệp. Màn vẫn hiện câu và cách máy đã chọn, người nạp đổi
        được; câu người nạp đã mở lại thì thôi, trừ khi hỏi riêng cho shop mới gõ vào (`ca_mo`) → {chon, them, boi: "ai", can: "nho" | "khai" | "tep", nho: [tên shop]}. Không chắc thì None: hỏi người nạp."""
        i, ma, ly = q["id"], q["ma"], q.get("ly")
        if i in (self.tl.get(MO_LAI) or {}).get("ds", ()) and not ca_mo:
            return None
        ra = lambda chon, can, them=None, ten=(): {"chon": chon, "them": them, "boi": "ai", "can": can} | ({"nho": sorted(ten)} if ten else {}) | ({"cho_ct": nho["cho_ct"]} if nho.get("cho_ct") else {})
        phan = i[len(q["trang"]) + len(ma) + 2:]
        nho = self.tl.get(f"nho:{i}") or self.tl.get(f"nho:{ma}:{phan}") or "goc" in q and self.tl.get(f"nho:{ma}:{q['goc']}{phan[len(phan.partition(':')[0]):]}") or {}
        if ly == "khac_khai":
            nho = self.tl.get(f"nho:CH3::{q['shop']}:{q['ghi']}") or {}
        co_cu = lambda s: self._tin_nho(s, nho)
        if apcach.doc_o(i):
            return ra(nho["chon"], "nho") if nho.get("lua") == list(q["chon"]) and nho["chon"] in q["chon"] and not (ma == "CH5" and self._ngay_trai(q, nho["chon"])) else None
        if ma == "CH12":
            return self._so_da_go(q, c) if KHO not in (self.tl.get(MO_LAI) or {}).get("ds", ()) else None
        if ma == "CH10":
            return ra("dung", "khai")
        if ma == "CH11" and ly in ("don_0", "huy_qua_don", "huy_qua_gmv"):
            la, con = {id(d) for d in q["ds"]}, [d for _, d in self.co if d.get("shop_ma") == q["shop"]]          # chỉ hàng sẽ ghi, không tính hàng đã bỏ, hàng để chờ
            return ra("dung", "tep") if 2 * sum(id(d) in la for d in con) <= len(con) else None
        if ma == "CH3" and ly == "khac_khai":
            return ra(nho["chon"], "nho") if nho.get("lua") == q["chon"] and nho["chon"] in q["chon"] and co_cu(self.shop.get(q["shop"])) else None
        if "::" in i or ma == "CH3" and q.get("khac_nhau") or ma == "CH14" and (q.get("dv_chu") or "") != (nho.get("dv_chu") or "") or ma not in ("CH3", "CH14"):
            return None
        shop = {self.ten_moi(d): self._shop_cua(d) for _, d in self.dong_cua(q)}
        if len({s["ma"] for _, d in self.dong_cua(q) if (s := self._shop_cua(d))}) > len(shop):          # 02 shop trùng tên: không trả lời theo tên được
            return None
        da = {t: nho["shop"][s["ma"]] for t, s in shop.items() if t and co_cu(s) and s["ma"] in nho.get("shop", {})}
        if ma == "CH14":
            if not da and None not in shop and (n := self._vua_ro(q, {s["ma"] if s else None for s in shop.values()}, nho.get("shop") or {})):
                return ra(n, "nho")
            return ra(next(iter(da.values())), "nho", ten=da) if da and len(da) == len(shop) and len(set(da.values())) == 1 and next(iter(da.values())) in q["chon"] else None
        khai = {t: s["tien"] for t, s in shop.items() if t and t not in da and s and s.get("tien") and (self.so_cu.get(s["ma"]) or {}).get("so_ngay", 0) >= tukiem.NGAY_SO_CU}
        if not da and not khai or None in shop:
            return None
        het, can = da | khai, "nho" if da else "khai"
        if len(het) == len(shop) and len(set(het.values())) == 1:
            return ra(next(iter(het.values())), can, ten=da)
        return ra("theo_shop", can, het, da)          # shop chưa biết thì câu vẫn hiện, chỉ hỏi shop đó

    def _ngay_trai(self, q: dict, chon: str) -> bool:
        """Thứ tự ngày, tháng đã nhớ trái với chính các ngày của tệp: ra ngày chưa tới, hoặc các ngày cách xa nhau hơn, còn cách đọc kia thì không. Tệp trước đã trả lời ngày 01 là số cả
        tháng mà tệp này cũng chỉ có ngày 01 thì cách xa là đúng, không phải trái."""
        k = {c: x for c, x in q.get("thu") or () if x[0]}
        if chon not in k or len(k) < 2:
            return False
        a, b = k[chon], next(x for c, x in k.items() if c != chon)
        xa = lambda x: (date.fromisoformat(x[1]) - date.fromisoformat(x[0])).days
        toi = lambda x: bool(self.hom_nay) and x[1] > self.hom_nay
        if toi(a) != toi(b):
            return toi(a)
        ngay_01 = all(x[8:10] == "01" for x in a[:2]) and all(x[5:7] == "01" for x in b[:2])          # đọc kia ra toàn tháng 01, tức đọc này ra toàn ngày 01
        dau = f"CH5::{q['id'][len(q['trang']) + 5:].partition(':')[0]}:"
        return xa(a) > xa(b) and not (ngay_01 and any(i.startswith(dau) and x.get("chon") == "thang" and x.get("mau") == "ngay01" for i, x in self.tl.items()))

    def _so_da_go(self, q: dict, c: dict) -> dict | None:
        """Mọi ô chưa đọc được của câu CH12 đều đã có số gõ thay ở tệp trước, cùng shop, ngày, chỉ số, chữ trong ô vẫn y như lúc gõ: dùng số đó, không hỏi lại (QĐ915)."""
        chu, nghi, ap, so = {(r, k): s for r, k, s in q.get("mau_o") or ()}, set(q.get("nghi") or ()), [], []
        for k, d in self.dong_cua(q) if self.go_loi else ():
            s, viec = self._shop_cua(d), {}
            for f, v in d["gt"].items():
                x, t = s and self.go_loi.get((s["ma"], tukiem._Kiem.ngay(d), f)), d.get("tien_ma") if f in tukiem.TIEN else None
                if v[2] and (v[0] is None if chu else f in nghi and isinstance(v[0], Decimal)):
                    cu = None if v[0] is None else (tien(v[0], t)["so"] if t else float(v[0]))
                    if not x or (x["chu"] != chu.get(tuple(v[2])) if cu is None else x["cu"] != cu) or x["tien"] and t not in (None, x["tien"]):
                        if chu or v[0] < 0 or v[0] % 1:
                            return None
                        continue
                    gia = Decimal(x["so"]).scaleb(-docgia.SO_LE.get(x["tien"], 2)) if x["tien"] else Decimal(x["so"]) / 100
                    viec[f"so:{f}"] = [str(gia), x["tien"], None if v[0] is None else str(v[0]), chu_cot(v[2][1]), False, x["chu"]]
                    so.append({"trang": k["trang"], "hang": v[2][0], "cot": chu_cot(v[2][1]), "shop": s["ma"], "ten": self.ten_shop(d), "ngay": tukiem._Kiem.ngay(d), "truong": f, "cu": None if cu is None else {"tien": t, "so": cu},
                               "moi": {"tien": x["tien"], "so": x["so"] if x["tien"] else float(gia) if gia % 1 else int(gia)}} | ({"chu": x["chu"]} if x["chu"] else {}))
            if not viec:
                return None
            ap.append({"dong": tudogop.gon([(k["trang"], d["hang"], d["nhom"])]), "viec": viec})
        return {"chon": TU_DO, "them": {"so": so}, "boi": "ai", "can": "nho", "dau0": c["dau"], "td": [{"id": KHO, "stt": STT_KHO, "ap": ap}], "cua": tudogop.gon(self.khoa_cua(q)), "cua_cot": sorted(cot_cau(q))} if ap else None

    def giu_dv(self, q: dict, luc_tra: dict | None = None, vua: bool = False) -> dict | None:
        """Câu đơn vị của bảng có shop đã nhớ và shop chưa nhớ, hoặc các shop nhớ khác nhau: dòng của shop đã nhớ theo đúng điều đã nhớ, không theo câu trả lời
        cho shop khác (QĐ924, QĐ935). `luc_tra` = {mã shop: đơn vị} đang áp lúc người nạp trả lời câu này: theo đúng phần đó, vì số cũ của shop có khi đã bị chính
        lô này thay nên không còn thấy ở sổ; lô chưa ghi thì shop vẫn phải còn số cũ → {ds: [[đơn vị, [[hàng, nhóm], …]], …], shop: {mã shop: đơn vị}, ten: {tên shop: đơn vị}}."""
        i = q["id"]
        if q["ma"] != "CH14" or "::" in i or "aov" == i.rpartition(":")[2]:
            return None
        x = self._nho_dv(q)
        nho = x.get("shop") or {}
        if (x.get("dv_chu") or "") != (q.get("dv_chu") or ""):          # tệp ghi đơn vị khác lần nhớ: hỏi lại
            return None
        if luc_tra is not None:
            nho = luc_tra
        ds = [(d, s := self._shop_cua(d), nho.get(s["ma"]) if self._tin_nho(s, x) or s and luc_tra and (vua or self.lo_da_ghi) else None) for _, d in self.dong_cua(q)]
        muc = {n for *_, n in ds}
        if len(muc) < 2:
            return None
        return {"ds": [[n, sorted(([d["hang"], d["nhom"]] for d, _, y in ds if y == n), key=str)] for n in sorted(muc - {None})], "shop": {s["ma"]: n for _, s, n in ds if n}, "ten": {s["ten"]: n for _, s, n in ds if n}}

    def _nho_dv(self, q: dict) -> dict:
        """Đơn vị đã nhớ theo mã shop cho câu này; hàng dưới bảng thì theo bảng ngay phía trên."""
        i = q["id"][len(q["trang"]) + 6:]
        ds = (f"nho:{q['id']}", f"nho:CH14:{i}", *([f"nho:CH14:{q['goc']}:{i.partition(':')[2]}"] if "goc" in q else ()))
        return next((x for y in ds if (x := self.tl.get(y) or {}).get("shop")), {})

    def _vua_ro(self, q: dict, con: set, nho: dict) -> int | None:
        """Cột tiền khác cùng bảng (hàng dưới bảng thì cả bảng phía trên): mọi shop `con` chưa có trong điều đã nhớ đều có số ở cột đó và người nạp, không phải máy,
        vừa trả lời đúng đơn vị đang nhớ ở bảng này → đơn vị đó, khỏi hỏi lại; không thì None."""
        t, muc = q["trang"], set(nho.values())
        if not con or None in con or con & {*nho}:
            return None
        phan, ra = [q["id"][len(t) + 6:].partition(":")[0], *([q["goc"]] if "goc" in q else ())], defaultdict(set)
        for i, x in self.tl.items():
            p, _, cot = i[len(t) + 6:].partition(":") if i.startswith(f"CH14:{t}:") else ("", "", "")
            if i != q["id"] and p in phan and cot.isalpha() and cot.isupper() and x.get("boi") != "ai":
                c = cachtach._so_cot(cot)
                for k, d in self.het:
                    if k["trang"] == t and str(k["i"]) in phan and (s := self._shop_cua(d)) and s["ma"] in con and any(o and o[1] == c and isinstance(v, Decimal) for v, _, o in d["gt"].values()):
                        ra[s["ma"]].add(x.get("chon"))
        tl = set().union(*ra.values())
        return next(iter(tl)) if {*ra} == con and len(tl) == 1 and tl <= muc and tl <= {*q["chon"]} else None

    def _lan_truoc_doc(self, q: dict, ds: list, kia: dict) -> dict:
        """Tệp này đọc khác lần trước → {truoc: cách đọc lần trước}. Tệp đầu tiên của shop thì không có lần trước."""
        chon = [x for x in q["chon"] if x in kia]
        co = q.get("ly") == "doi" and len(chon) == 1 and any((self.so_cu.get(s["ma"]) or {}).get("co") for _, d in ds if (s := self._shop_cua(d)))
        return {"truoc": kia[chon[0]]} if co else {}

    def _ch4(self, q, ds, dl, mau):
        dl |= self._lan_truoc_doc(q, ds, {"cham": "phay", "phay": "cham"})
        t = self._tien_ds(ds)
        thu = dict(map(tuple, q.get("thu") or ()))
        return [self._c(x, ketqua={"mau": self._mau_so(y["mau"], t)} if (y := thu.get(x)) else None) for x in q["chon"]]

    @staticmethod
    def _mau_so(ds: list, t: str | None) -> list:
        """Ô mẫu đọc theo 01 cách: số thập phân viết đủ chữ số, chưa chắc là tiền nên không đổi ra đơn vị nhỏ nhất."""
        return [{"o": f"{chu_cot(c)}{r}", "tien": t, "chu": None if v is None else format(Decimal(v).normalize(), "f")} for r, c, v in ds]

    def _ch14(self, q, ds, dl, mau):
        t = self._tien_ds(ds)
        thu = {x: y for x, y in q.get("thu") or ()}
        gd = lambda y: self.tien(Decimal(y["gmv_don"]), t) if t and y.get("gmv_don") else None
        dl["ten_shop"] = next(iter(ten)) if len(ten := {(self._shop_cua(d) or {}).get("ten") for _, d in ds}) == 1 else None          # các dòng của cùng 01 shop thì màn nêu tên shop
        return [self._c(x, ketqua={"mau": self._mau_so(y["mau"], t), "gmv_don": gd(y)} if (y := thu.get(x)) else None) for x in q["chon"]]

    def _ch5(self, q, ds, dl, mau):
        if q.get("ly") in tukiem.KY:                    # ngày trong tệp có thể là tên của cả tháng, cả tuần
            s = self.shop.get(q.get("shop"))
            kh = lambda x: {"tu": x[0], "den": x[1]} if x else None
            dl |= {"kieu": q["ly"], "ngay": q["ngay_ky"][:5], "so_ngay": len(q["ngay_ky"]), "shop": s and {"shop": s["ma"], "ten": s["ten"]}, "khoang": None, "tuan": None}
            if q["ly"] == "tuan_lech":
                dl |= {"ngay": [], "khoang": [kh(docgia.dau_cuoi(x)) for x in q["ngay_ky"][:5]]}
            elif q["ly"] == "so_tuan":
                dl |= {"ngay": [], "tuan": [dict(zip(("so", "nam"), map(int, x[1:].split("/")))) for x in q["ngay_ky"][:5]]}
            dl |= {"dong_mau": self._mau_ky(ds, q["ly"]), "gmv": self._gmv(ds)}
            if q["ly"] == "tuan_lech":          # mọi tuần của tệp lệch như nhau thì nêu số ngày trùng với tuần trên màn
                trung = {(tukiem._Kiem._tuan_gan(x)[0], date.fromisoformat((y := docgia.dau_cuoi(x))[0]).weekday(), date.fromisoformat(y[1]).weekday()) for x in q["ngay_ky"]}
                dl["trung"] = next(iter(trung))[0] if len(trung) == 1 else None
            # mỗi nút kèm khoảng ngày của ngày sớm nhất trong tệp
            return [self._c(x, ketqua=kh((q.get("khoang") or {}).get(x))) for x in q["chon"]]
        thu = [(x, {"tu": y[0], "den": y[1]} if y[0] else None) for x, y in q.get("thu") or ()]
        dl["kieu"] = "thieu_nam" if q["id"].endswith(":nam") else "dao"
        if dl["kieu"] == "dao":
            dl |= self._lan_truoc_doc(q, ds, {"dm": "md", "md": "dm"})
            return [self._c(x, ketqua=y) for x, y in thu] or [self._c(x) for x in q["chon"]]
        co = _nam_thu(q, self.hom_nay)
        return [*(self._c(x, x == co[0], y) for x, y in thu if x in co), self._c("nam_khac")]

    def _mau_ky(self, ds, ly: str) -> list:
        """Số của vài ngày, vài tuần đầu để người nạp nhận ra đó là số của ngày hay của cả kỳ (QĐ940); tệp chỉ có 01 ngày thì theo từng shop."""
        gom = defaultdict(list)
        for k, d in ds:
            if n := tukiem._Kiem.ngay(d):
                gom[n, self.ten_shop(d) if ly == "mot_ngay" else None].append((k, d))
        ra = []
        for (n, ten), o in sorted(gom.items(), key=lambda x: x[0][0])[:NGAY_CHO]:
            don = [x for _, d in o if (x := _gt(d, "so_don")) is not None]
            kh = docgia.dau_cuoi(n)
            ra.append({"ten": ten, "ky": n, "tu": kh and kh[0], "den": kh and kh[1], "man": dict(zip(("tu", "den"), docgia.khoang(tukiem._Kiem._tuan_gan(n)[1]))) if ly == "tuan_lech" else None,
                       "gmv": self._gmv(o), "so_don": int(sum(don)) if don else None})
        return ra

    def _ch6(self, q, ds, dl, mau):
        dl |= {"thieu": q.get("truong"), "hang_tren": q.get("hang_tren"), "hang_mau": self._hang_mau(q)}
        return [self._c(x) for x in q["chon"]]

    def _ch7(self, q, ds, dl, mau):
        t = {d["tien_ma"] for _, d in self.het if d.get("tien_ma")}
        tong = q.get("tong")
        dl |= {"hang": q["hang"][:apcach.LOI_TOIDA], "so_hang": len(q["hang"]), "hang_mau": self._hang_mau(q),
               "tong": self.tien(Decimal(tong[1]), next(iter(t))) if tong and len(t) == 1 else None, "cong": None}
        if q.get("cong"):                      # hàng giống hàng tổng mà cộng không khớp: tệp ghi bao nhiêu, máy cộng bao nhiêu dòng ra bao nhiêu
            ma = next(iter(t)) if len(t) == 1 else None
            so = lambda f, v: {"tien": ma, "so": self.tien(Decimal(v), ma)["so"] if ma else None, "chu": v} if f in tukiem.TIEN else {"tien": None, "so": int(Decimal(v)), "chu": v}
            dl["cong"] = [{"hang": r, "so_dong": n, "cot": [{"cot": c, "tieu_de": self._tieu(q["trang"], c, [r]), "truong": f, "tep": so(f, a), "tinh": so(f, b)} for c, f, a, b in cs]}
                          for r, n, cs in q["cong"][:3]]
        return [self._c(x) for x in q["chon"]]

    def _gmv(self, ds):
        t, v = {d.get("tien_ma") for _, d in ds}, [x for _, d in ds if (x := _gt(d, "gmv")) is not None]
        return self.tien(sum(v), next(iter(t))) if v and len(t) == 1 else None

    def _khoang(self, ds) -> dict:
        n = [x for _, d in ds if (x := tukiem._Kiem.dau_cuoi(d))]
        return {"tu": min(n)[0] if n else None, "den": max(x for _, x in n) if n else None}

    def _ch8(self, q, ds, dl, mau):
        dl |= {"ten_tep": q.get("ten"), **self._khoang(ds), "gmv": self._gmv(ds),
               "shop": [{"shop": s["ma"], "ten": s["ten"], "san": s.get("san"), "tien": s.get("tien"), "ngung": s.get("ngung")} for s in self.shop.values()]}
        if q.get("ly") == "da_ngung":
            return [self._c("dung")]
        return [self._c(s) for s in self.shop]

    def _ch9(self, q, ds, dl, mau):
        s = self.shop[q["shop"]]
        dl |= {"ten_tep": s["ten"], **self._khoang(ds), "gmv": self._gmv(ds), "shop": [{"shop": s["ma"], "ten": s["ten"], "san": s.get("san"), "tien": s.get("tien")}]}
        return []

    def _ch10(self, q, ds, dl, mau):
        s = self.shop[q["shop"]]
        dl |= {"shop": s["ma"], "ten": s["ten"], "hieuluc_tu": s.get("tu"), "som_nhat": self._khoang(ds)["tu"], **self._khoang(ds)}
        return [self._c("dung")]

    def _ch11(self, q, ds, dl, mau):
        s = self.shop.get(q.get("shop")) or {}
        t = self._tien_ds(ds)
        dl |= {"shop": s.get("ma"), "ten": s.get("ten"), "lan": None, "gmv_don": None, "gmv_don_thuong": None, "hai_so": None}
        cong = lambda *f: sum((x for _, d in ds for y in f if (x := _gt(d, y)) is not None), Decimal(0))
        so = lambda f, v: {"truong": f, "tien": t if f in tukiem.TIEN else None, "so": self.tien(v, t)["so"] if f in tukiem.TIEN else int(v)}
        ly, don = q.get("ly"), cong("so_don")
        if ly == "qc_tong":                # cột tổng quảng cáo lệch tổng các loại: 01 câu cho cả tệp, mỗi loại tiền 02 số
            cap = list(zip(*q["ketqua"].values()))
            dl |= {"hai_so": [{"truong": f, **self._nho_nhat(x)} for hai in cap for f, x in zip(("qc_chung", "qc_gmvmax"), hai)], "dong_mau": self._dong_mau(q),
                   "chenh": [self.tien(Decimal(a["so"]) - Decimal(b["so"]), a["tien"]) for a, b in cap]}
            return [self._c(c, ketqua=[self._nho_nhat(x) for x in q["ketqua"][c]]) for c in q["chon"]]
        cap = {"don_0": ("so_don", "gmv"), "huy_qua_gmv": ("gmv", "giatri_huy"), "huy_qua_don": ("so_don", "don_huy")}.get(ly)
        if cap and (t or ly == "huy_qua_don"):
            sau = {"huy_qua_gmv": ("giatri_huy", "giatri_hoan"), "huy_qua_don": ("don_huy", "don_hoan")}.get(ly, cap[1:])
            dl["hai_so"] = [so(cap[0], cong(cap[0])), so(cap[1], cong(*sau))]
            gop = lambda d, f: (lambda x: sum(x) if x else None)([v for y in f if (v := _gt(d, y)) is not None])
            hang = sorted(((tukiem._Kiem.ngay(d) or "", self.ten_shop(d) or "", d) for _, d in ds), key=lambda x: x[:2])[:3]
            dl["dong_mau"] = [{"ten": s, "ngay": n, "so": [None if (v := gop(d, f)) is None else so(f[0], v)["so"] for f in (cap[:1], sau)]} for n, s, d in hang]
        elif ly == "lech_co":              # cột nào lệch, số trong tệp và số thường ngày của đúng cột đó
            lan = lambda a, b: int(max(a / b, b / a))
            cap = [(x, Decimal(x["tep"]), Decimal(x["thuong"])) for x in q["cot_lech"]]
            dl["cot_lech"] = [{"truong": x["truong"], "cot": x["cot"], "tieu_de": x["nhan"] or self._tieu(q["trang"], x["cot"], q["hang"]), "tep": self.tien(a, t), "thuong": self.tien(b, t),
                               "lan": lan(a, b), "cao": a > b, "so_dong": x["so_dong"]} for x, a, b in cap]
            x, a, b = cap[0]
            dl["lan"] = lan(a, b)
            if x["truong"] == "gmv_don":
                dl |= {"gmv_don": self.tien(a, t), "gmv_don_thuong": self.tien(b, t)}
        elif ly == "mot_don_nho" and don:
            dl["gmv_don"] = self.tien(cong("gmv") / don, t)
        return [self._c(x) for x in q["chon"]]

    def _ch16(self, q, ds, dl, mau):
        """Trùng shop, ngày: mỗi cách kèm GMV, số đơn, quảng cáo sẽ ghi của các ngày trùng."""
        so = lambda t, v: None if v is None else self.tien(Decimal(v), t)["so"]
        kq = lambda x: {"gmv": [self._nho_nhat(y) for y in x["gmv"]], "quangcao": [self._nho_nhat(y) for y in x["quangcao"]], "so_don": None if x["so_don"] is None else int(Decimal(x["so_don"]))}
        dl |= {"nhom": q["loai"], "so_ngay": q["so_ngay"], **{k: q[k] for k in ("ngay_lech", "ngay_lich_lech", "so_shop", "tu", "den", "chua_hien") if k in q}, "bang": q["bang"],
               "dong_mau": [x | {"hang": [y | {"gmv": so(y["tien"], y["gmv"]), "quangcao": so(y["tien"], y["quangcao"]), "so_don": None if y["so_don"] is None else int(Decimal(y["so_don"]))}
                                          for y in x["hang"]]} | ({"lech": [z | {"hang": [y | {"so": so(y["tien"], y["so"]) if z["truong"] in tukiem.TIEN else self._dem(y["so"])} for y in z["hang"]]}
                                                                              for z in x["lech"]]} if "lech" in x else {}) for x in q["dong_mau"]]}
        if x := q.get("tong_ghi"):          # các hàng ghi đúng chữ tổng mà số lệch: "cộng" không gồm các hàng này
            t = next((d["tien_ma"] for _, d in ds if d.get("tien_ma")), None)
            doi = lambda y: {f: None if y[f] is None else self.tien(Decimal(y[f]), t) for f in ("gmv", "quangcao")}
            dl["tong_ghi"] = {"so_hang": x["so_hang"]} | doi(x) | {"may": doi(x["may"])}
        return [self._c(c, c == q["goiy"], kq(q["ketqua"][c])) for c in q["chon"]]

    def _ch12(self, q, ds, dl, mau):
        ly = q.get("ly")
        dl["dong"] = [{"trang": q["trang"], "hang": r, "cot": chu_cot(c), "chu": x, "ly_do": ly} for r, c, x in mau[:apcach.LOI_TOIDA]] or \
            [{"trang": k["trang"], "hang": d["hang"], "cot": None, "chu": None, "ly_do": ly} for k, d in ds[:apcach.LOI_TOIDA]]
        dl["con"] = (q.get("so_o_loi") or len(mau)) > len(dl["dong"])
        return self._hoi_so_go(q, dl) if "o_go" in q else []

    def _hoi_so_go(self, q: dict, dl: dict) -> list:
        """Số đã gõ thay nay hiểu được 02 cách, vì đơn vị hoặc nghĩa cột đổi sau đó: nêu từng số, cách hiểu còn lại (`lai`) và 02 nút. `lai` = None khi các ô không cùng 01 cách."""
        f, viec, cua = q["nghi"][0], tudogop.cua_may(self.tl), {(k["trang"], d["hang"], d["nhom"]): d for k, d in self.het}
        ds, don_vi = [], q["ly"] == "don_vi_khac"
        for t, r, g in q["o_go"]:
            d, (gia, tien_, cu, cot, _, chu) = cua[t, r, g], tudogop.so_go(viec[t, r, g])[f]
            hien = lambda v: None if v is None else tien(Decimal(v), d.get("tien_ma") or tien_) if f in tukiem.TIEN else {"tien": None, "so": self._dem(v)}
            ds.append({"trang": t, "hang": r, "cot": cot, "shop": d.get("shop_ma"), "ten": self.ten_shop(d), "ngay": tukiem._Kiem.ngay(d), "truong": f, "cu": hien(cu), "moi": hien(gia)} | ({"chu": chu} if chu else {}))
        lai = q["lai"]
        dl |= {"so_go": ds[:apcach.LOI_TOIDA], "so_o": len(ds), "cot_go": q["cot_go"], "lai": {"he_so" if don_vi else "truong": lai} if lai else None}
        return [self._c(m) for m in ((GO_DU, GO_THEO) if don_vi and lai else (GO_GIU, GO_DOI) if lai else () if don_vi else (GO_GIU,))]

    # ---- cả màn
    def dung(self, da_ghi: bool, khac: int, thu: dict | None = None, gop: bool = True) -> dict:
        """Phần không phụ thuộc người xem. `gop` = câu trùng ở nhiều trang đưa ra 01 lần. `thu` = kết quả tính thử (năm gợi ý) khi mọi câu còn lại chỉ thiếu năm."""
        du, xem = not self.kq["cau"], self
        if not du and thu and all(_thieu_nam(q) for q in self.kq["cau"]):
            xem = _Xem(thu, list(self.shop.values()), self.tl, "9999-12-31", self.ten_tep, self.dinhdang)
            du = not xem.kq["cau"]
        chi_ngay = not du and all(q["ma"] == "CH5" and not _thieu_nam(q) for q in self.kq["cau"])      # câu về ngày không làm đổi tổng: vẫn hiện tổng, số theo shop
        co = [(k, d if d.get("shop_ma") or not (s := self._shop_cua(d)) else d | {"shop_ma": s["ma"]}) for k, d in self.co] if chi_ngay else []
        shop, tong = xem.theo_shop(xem.nhan) if du else self.theo_shop(co) if chi_ngay else (None, None)
        khop = xem.khop(xem.nhan) if du else self.khop(co) if chi_ngay else [x for x in self.khop(self.co) if x["cot"] not in QC] if all(map(self._chi_quangcao, self.kq["cau"])) else None
        khoang = self._khoang(self.co)
        phan = self.phan(da_ghi)
        ra = {"so_dong": self.dem(self.co), "so_dong_ghi": self.dem_ghi(self.co), "so_shop": len({(self._shop_cua(d) or {}).get("ma") or self.ten_shop(d) for _, d in self.co} - {None}), **khoang,
              "khop": khop, "tong_chua_so": khop == [] and any(k["tong"] for k in self.goc["khoi"]), "phan": phan, "theo_shop": shop, "theo_shop_tong": tong, "hieu_ngay": self._hieu_ngay(), "ky_nho": self._ky_nho(),
              "bao": self.bao(khac), "hang_cho": self.hang_cho(), "cau": [self.cau(q) for q in (self.cau_gop() if gop else self.kq["cau"])], "sosanh": None, "o_lai": self.o_lai(),
              "duoc_ghi": self.kq["ghi_duoc"] and any(x["tinhtrang"] in ("se_ghi", "da_ghi") for x in phan)}
        self.tien_le |= xem.tien_le
        return ra | {"tien_le": {t: docgia.SO_LE.get(t, 2) for t in sorted(self.tien_le)}}

    def dau(self) -> str:
        """Dấu của đúng bộ số đang hiện: câu đã trả lời và mọi số sẽ ghi."""
        so = sorted((d["shop_ma"], d["gt"]["ngay"][0], d.get("tien_ma") or "", k["trang"], d["hang"], *(f"{f}={_gt(d, f)}" for f in (*BAN_HANG, *QC) if _gt(d, f) is not None))
                    for k, d in self.nhan if d.get("shop_ma") and "ngay" in d["gt"])
        return hashlib.sha256(json.dumps([{i: x if i != tudogop.DONG else {"ds": [y["ap"] for y in x["ds"]], "ct": x["ct"]} for i, x in self.tl.items() if i != MO_LAI}, so], ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:32]


def _thieu_nam(q: dict) -> bool:
    return q["ma"] == "CH5" and q["id"].endswith(":nam")


def _nam_thu(q: dict, hom_nay: str) -> list[int]:
    """Tệp chỉ ghi ngày, tháng: 02 năm gần nhất mà mọi ngày trong tệp đã qua, năm gần trước."""
    thu = q.get("thu") or ()
    return ([y for y, k in thu if k[-1] and k[-1] <= hom_nay] or [y for y, _ in thu])[:2]


def nam_goiy(q: dict, hom_nay: str) -> int | None:
    return next(iter(_nam_thu(q, hom_nay)), None)


def tinh(bang: dict, ct: dict, bi_danh: dict | None, shop: list[dict], hom_nay: str, nho: dict | None = None, traloi: dict | None = None,
         da_xem: dict | None = None, phai: dict | None = None, so_cu=(), da: tuple = ({}, {}), xong_cu: dict | None = None) -> dict:
    """Chép số từ tệp gốc rồi trả lời lại lần lượt những câu người nạp đã trả lời (`traloi`, dạng của màn), mỗi câu khi nó hiện ra. Câu không còn
    hiện ra mà tệp hết câu hỏi thì câu trả lời cũ bị bỏ; còn câu hỏi thì giữ ở dạng treo (`dang_dung`) → {goi, goi_thu, giu_dv: {id câu đơn vị: {mã shop: đơn vị đã nhớ đang áp riêng}}, so, traloi, xong: {id câu: câu lúc được trả lời}}."""
    ten, nam, traloi, dung, xong = [s["ten"] for s in shop], int(hom_nay[:4]), tudogop.theo_phan(_bo_kho(_bo_treo(traloi)), ct), *map(dict, da)
    if traloi.get(tudogop.SUA):
        dung[tudogop.SUA] = traloi[tudogop.SUA]
    # hàng nào thuộc shop nào là cách đọc hàng đó: câu gõ đã nhận thì có trước mọi câu hỏi, không chờ câu của nó hiện lại (câu khác trả lời sau làm câu đó đổi hàng, đổi thứ tự)
    for i, t in traloi.items():
        if i in (xong_cu or {}) and i not in dung and _noi_shop(t) and cua_go(t):
            dung[i], xong[i] = {"chon": TU_DO, "them": None, "boi": "nguoi", "dau0": t["dau0"], "td": t["td"]} | cua_go(t) | ({"cung": t["cung"]} if t.get("cung") else {}), xong_cu[i]
    giu, luc_mo = {}, ((nho or {}).get(MO_LAI) or {}).get("giu") or {}
    chep = lambda them: apcach.ap(bang, ct, bi_danh, tra_loi_may(nho, dung) | {"ten_shop": {s["ma"]: s["ten"] for s in shop}} | giu | them, ten, da_xem, phai, nam)
    while True:
        kq = chep({})
        goi = dong_goi(kq)
        x = _Xem(goi, shop, tra_loi_may(nho, dung), hom_nay, "", "", so_cu)
        if _mo_ten(x, dung):
            continue
        if moi := {f"giu:{q['id']}": ds for q in goi["cau"] if f"giu:{q['id']}" not in giu and (ds := x.giu_dv(q, x.giu_nay(q, t), True) if x.doi_shop(q, t := traloi.get(q["id"])) else
                                                                                               x.giu_dv(q, (t or {}).get("giu", luc_mo.get(q["id"]))))}:
            giu |= moi
        elif not _nhan(x, goi["cau"], traloi, dung, xong, giu):
            break
    thu = None
    if goi["cau"] and all(_thieu_nam(q) for q in goi["cau"]):       # chỉ còn thiếu năm: tính thử với năm gợi ý để người nạp thấy số
        thu = dong_goi(chep({q["id"]: {"chon": nam_goiy(q, hom_nay)} for q in goi["cau"]}))
    ra = tinh_lai(goi, shop, hom_nay, nho, traloi, dung, xong, so_cu)
    hoi = {q["id"]: q["cot"] for q in ra["so"]["cau"]}
    con = {y["id"] for i, t in ra["traloi"].items() if i != tudogop.SUA for y in t.get("td") or ()}
    roi = {y["cau"] for y in (traloi.get(tudogop.SUA) or {}).get("td") or () if y.get("cau") in hoi and y["id"] not in con}
    if roi := sorted(roi | {i for i in {*hoi} & {*traloi} - {*ra["traloi"]} if traloi[i].get("td")}):       # câu gõ bị hỏi lại: chỉ bỏ ý câu đó hỏi, ý khác gõ cùng câu còn nguyên
        for i in roi:
            traloi = tudogop.doi_y({j: x for j, x in traloi.items() if j != i}, i, traloi.get(i), phan_cua(goi), ct["khoi"], hoi[i])
        return tinh(bang, ct, bi_danh, shop, hom_nay, nho, traloi, da_xem, phai, so_cu, xong_cu=xong_cu)
    # câu trả lời ở bước tự kiểm gỡ số đã gõ mà bước chép đã đặt vào ô: chép lại, ô đó về số trong tệp, chưa đọc được thì hỏi (QĐ1005); chuyển hàng sang shop khác thì
    # chép lại để mọi điều theo shop đi theo shop mới (QĐ935)
    sau = {i: t for i, t in dang_dung(ra["traloi"]).items() if i not in dung and go_so(t)}
    if any(_go_shop(t) for t in sau.values()) or sau and _o_da_go(nho, dung) - _o_da_go(nho, ra["traloi"]):
        return tinh(bang, ct, bi_danh, shop, hom_nay, nho, traloi, da_xem, phai, so_cu, (da[0] | sau, da[1] | {i: ra["xong"][i] for i in sau if i in ra["xong"]}), xong_cu)
    return {"goi": goi, "goi_thu": thu, "giu_dv": {i[4:]: x["shop"] for i, x in giu.items()}} | ra


def mo_lai(nho: dict | None, ds, giu: dict | None = None) -> dict:
    """Thêm các câu `ds` vào phần đã mở lại. `giu` = {id câu đơn vị: {mã shop: đơn vị đã nhớ đang áp riêng lúc câu được trả lời}}: mở lại câu thì vẫn chỉ hỏi
    các shop câu đó đã hỏi (QĐ924)."""
    cu = (nho or {}).get(MO_LAI) or {}
    g = {**(cu.get("giu") or {}), **(giu or {})}
    return {MO_LAI: {"chon": "mo", "ds": [*cu.get("ds", ()), *ds]} | ({"giu": g} if g else {})}


DV_COT = "he_so:cot:"          # việc "đơn vị của 01 cột" (`tudogop.viec_don_vi`)


def cau_ten(q: dict) -> bool:
    """Câu hỏi về cái tên shop: ô tên trống, tên lạ, shop chưa thuộc công ty; câu shop đã ngừng chỉ hỏi các hàng sau ngày ngừng nên không phải."""
    return q["ma"] in ("CH8", "CH9") and q.get("ly") != "da_ngung" or q["ma"] == "CH6" and q["id"].endswith(":shop")


def cung_ten(x: _Xem, dong: set) -> set[tuple]:
    """Mọi hàng khác cùng tên shop trong tệp với `dong` (ô trống: cùng bảng), kể cả hàng còn chờ câu khác (QĐ915, QĐ935); hàng câu gõ đã nói shop thì giữ. Danh sách hàng
    của câu về tên shop, và của mọi ý gõ ở câu đó, chỉ tính ở đây."""
    bang, da = tudogop.bang_cua(x.goc["khoi"]), {z for z, v in tudogop.cua_may(x.tl).items() if "shop" in v}
    # tên ghi trong tệp: hàng câu gõ đã nói shop mà không có tên ghi trong tệp là hàng để trống ô tên
    ten = {z: d.get("shop_tep") or z not in da and x.ten_shop(d) or (k["trang"], bang.get(k["i"])) for k, d in x.het for z in [(k["trang"], d["hang"], d["nhom"])]}
    cung = {ten[z] for z in dong & {*ten}}
    return {z for z, n in ten.items() if n in cung} - da - dong


def _mo_ten(x: _Xem, dung: dict) -> bool:
    """Câu gõ nói tên này là shop nào (`ca`): hàng cùng tên vào số liệu sau lúc gõ cũng theo câu đó, đủ mọi ý gõ cùng câu (shop, loại tiền, đơn vị) → có thêm hàng nào không."""
    them, bo = {}, {z for z, v in tudogop.cua_may(x.tl).items() if tudogop.bo_qua(v)}          # hàng đã bỏ, đã để chờ thì giữ
    for t in dung.values():
        for y in t.get("td") or ():
            for a in y["ap"]:
                if a.get("ca") and "shop" in a["viec"] and (ds := cung_ten(x, set(tudogop.mo(a["dong"]))) - set(tudogop.mo(t.get("cua") or ())) - bo - {z for d in them.values() for z in d}):
                    them.setdefault(y["id"], set()).update(ds)

    khoi = {(k["trang"], d["hang"], d["nhom"]): k for k, d in x.het}

    def mo(ap: list, ds: set) -> list:
        ra, da = [], set()
        for a in ap:
            if not a.get("ca"):
                ra.append(a)
                continue
            cu, theo = set(tudogop.mo(a["dong"])), defaultdict(set)
            cot = [f for f in a["viec"] if f.startswith(DV_COT)]
            for z in ds if not cot else {z for z in ds if z[0] in {y[0] for y in cu}}:      # đơn vị của 01 cột: nhóm cột khác của bảng ngang thì là cột cùng vị trí (QĐ958)
                theo[tuple(DV_COT + tudogop.cot_nhom(khoi.get(z), f.removeprefix(DV_COT), z[2], True) for f in cot)].add(z)
            for ten, dong in {tuple(cot): cu, **{k: v for k, v in theo.items() if k != tuple(cot)}}.items():
                dong = {z for z in dong | (theo.get(ten) or set()) if not cot or (z, ten) not in da}
                da |= {(z, ten) for z in dong}
                if dong:
                    ra.append(a | {"dong": tudogop.gon(dong), "viec": {f: v for f, v in a["viec"].items() if f not in cot} | {y: a["viec"][f] for y, f in zip(ten, cot)}})
        return ra
    if them:
        dung |= {i: t | {"td": [y | {"ap": mo(y["ap"], them[y["id"]])} if y["id"] in them else y for y in t["td"]]} for i, t in dung.items() if t.get("td")}
    return bool(them)


def _noi_shop(t: dict) -> bool:
    return any("shop" in a["viec"] for y in t.get("td") or () for a in y["ap"])


def cua_go(t: dict | None) -> dict:
    """Các hàng, các cột câu đang hỏi lúc câu gõ được nhận; chưa nhận lần nào thì rỗng."""
    return {k: t[k] for k in ("cua", "cua_cot") if k in t} if (t or {}).get("td") and "cua" in t else {}


def _go_shop(t: dict) -> bool:
    return any(isinstance(a["viec"].get("shop"), list) for y in t.get("td") or () for a in y["ap"])


def go_so(t: dict | None) -> bool:
    """Câu trả lời có đổi điều bước chép phải biết không: gỡ số đã gõ (chuyển sang chỉ số khác, lấy lại số trong tệp), chuyển hàng sang shop khác."""
    return any(k == "shop" and isinstance(gt, list) or k.startswith("go:") or k.startswith("so:") and (gt is None or k == "so:*") for y in (t or {}).get("td") or () for a in y["ap"] for k, gt in a["viec"].items())


def _o_da_go(nho: dict | None, tl: dict) -> set[tuple]:
    """{(dòng, chỉ số)} đang mang số người nạp gõ thay."""
    return {(z, f) for z, v in tudogop.cua_may(tra_loi_may(nho, tl)).items() for f in tudogop.so_go(v)}


def _bo_kho(tl: dict) -> dict:
    """Số gõ ở tệp trước luôn lấy lại từ Kho sạch, không theo bản đã lưu."""
    return {i: x for i, x in tl.items() if not (x.get("boi") == "ai" and x.get("td"))}


def _bo_treo(tl: dict | None) -> dict:
    return {i: {k: v for k, v in x.items() if k != "treo"} for i, x in (tl or {}).items()}


def tinh_lai(goi: dict, shop: list[dict], hom_nay: str, nho: dict | None, traloi: dict, dung: dict, xong: dict, so_cu=()) -> dict:
    """Bước tự kiểm trên phần đã lưu, trả lời lại các câu thuộc bước này (tên shop, ngày, số bất thường). `dung`, `xong` = phần đã nhận ở bước chép."""
    dung, xong, traloi = dict(dung), dict(xong), _bo_kho(_bo_treo(traloi))
    while True:
        x = _Xem(goi, shop, tra_loi_may(nho, dung), hom_nay, "", "", so_cu)
        if not _nhan(x, x.kq["cau"], traloi, dung, xong):
            for i, y in dung.items():
                if y.get("cua"):
                    dung[i] = y | {"con_lai": len(con_hoi(x, i.partition(":")[0], set(tudogop.mo(y["cua"])), {*y.get("cua_cot", ())}))}
            if hoi := {q["id"] for q in x.kq["cau"]}:
                dung |= {i: t | {"treo": True} for i, t in traloi.items() if i not in dung and i not in hoi}
            return {"so": x.kq, "con": [q["ma"] for q in x.cau_gop()], "traloi": dung, "xong": xong}


def cot_cau(q: dict) -> set[str]:
    """Cột, hoặc tên chỉ số ở bảng mỗi chỉ số 01 hàng, mà câu đang hỏi; câu hỏi về cả dòng (tên shop, ngày trống) thì rỗng."""
    return {q["nhan"]} if q.get("nhan") else {q["hoi_cot"]} if q.get("hoi_cot") else {*q["cot"]}


def con_hoi(x: _Xem, ma: str, cua: set, cot: set) -> set[tuple]:
    """Các dòng trong `cua` mà máy còn hỏi đúng điều đã hỏi: cùng loại câu, cùng dòng và cùng cột. 02 cột chưa rõ ở cùng các dòng là 02 câu, trả lời câu này
    thì câu kia còn hỏi không làm câu này chưa xong (QĐ931)."""
    return {z for q in x.kq["cau"] if q["ma"] == ma for y in q.get("cung") or [q] if not cot or not cot_cau(y) or cot & cot_cau(y) for z in x.khoa_cua(y)} & cua


_THU_TU_CH11 = ("aov", "don_0", "huy_qua_don", "huy_qua_gmv", "co", "co2")


def _bac(q: dict) -> int:
    """Thứ tự nhận câu trả lời: câu về cách đọc trước, rồi tới câu về từng hàng, từng số, đúng thứ tự máy xét. Nhận cùng lúc thì câu sau chưa thấy đủ
    hàng: các hàng mới vào thêm sẽ được coi là đã trả lời mà người nạp chưa từng thấy."""
    ma, i, duoi = q["ma"], q["id"], q["id"].rpartition(":")[2]
    if ma == "CH16" or q.get("ly") in ("quangcao", "qc_tong"):
        return 6
    if q.get("ly") in tukiem.KY:
        return 5.6 if q["ly"] == "tuan_lech" else 5.4 if q["ly"] == "so_tuan" else 5.5
    if ma == "CH11":
        return 10 + (_THU_TU_CH11.index(duoi) if duoi in _THU_TU_CH11 else 0)
    return {"CH7": 1, "CH6": 2, "CH2": 3 if "quan_he" in q else 0, "CH14": 4 if duoi == "aov" else 0, "CH8": 5 if q.get("ly") == "da_ngung" else 0,
            "CH3": 7 if i.startswith("CH3::") else 0, "CH10": 8}.get(ma, 0)


COT_CHO = ("CH3", "CH11", "CH12", "CH14")          # câu chỉ nghi một số cột của hàng: phần chờ nêu tên cột (QĐ956, QĐ1010)


def _muc_cho(q: dict) -> dict:
    """Chữ để gọi tên phần chờ của câu `q`: đủ cho màn tệp và danh sách lần nạp dùng chung 01 hàm chữ."""
    dl, ma, ly = q.get("dulieu") or {}, q["ma"], q.get("ly")
    ra = {"cau": q["id"], "ma": ma, "trang": dl.get("trang"), "cot": None, "tieu_de": None}
    if ma in COT_CHO and dl.get("cac_cot"):
        cho = dl.get("cho_cot")          # chỉ một số cột của câu còn chờ, cột khác đã ghi
        return ra | {f: (dl | (cho or [{}])[0]).get(f) for f in ("cot", "tieu_de")} | {"ly": ly, "cac_cot": cho or dl["cac_cot"], "cho_cot": cho, "cot_lech": [{"truong": y["truong"]} for y in cho or dl.get("cot_lech") or () if y["truong"]]}
    if ma == "CH2" and (ly == "quangcao" or any(str(c["ma"]).isalpha() and str(c["ma"]).isupper() for c in q["chon"])):
        return ra | {"so_cot": len(dl.get("qc") or dl.get("cac_cot") or ())}
    if ma in ("CH2", "CH4") or ma == "CH5" and dl.get("kieu") in ("thieu_nam", "dao"):
        return ra | {"cot": dl.get("cot"), "tieu_de": dl.get("tieu_de")} | ({"ly": ly} if ly == "trung_ten" else {})
    s, mau = dl.get("shop"), dl.get("dong_mau") or ()
    ten = {"CH8": dl.get("ten_tep"), "CH9": (s[0].get("ten") if isinstance(s, list) and s else None) or dl.get("ten_tep"), "CH10": dl.get("ten"), "CH5": s.get("ten") if isinstance(s, dict) else None,
           "CH16": next((x.get("ten") for x in mau), None)}.get(ma)
    so = dl.get("so_shop") or len({x.get("shop") for x in mau}) if ma == "CH16" else 0
    return ra | {k: v for k, v in (("ly", ly), ("shop", ten if so < 2 else None), ("so_shop", so if so > 1 else None), ("thieu", dl.get("thieu") if ma == "CH6" else None), ("cong", bool(dl.get("cong")) if ma == "CH7" else None)) if v}


def gop_cho(hang: dict[str, list], cau: list[dict], bao: list[dict]) -> list[dict]:
    """Các phần đang chờ xác nhận của tệp, màn chỉ hiện. `hang` = `_Xem.hang_cho`, `cau` = các câu như màn thấy. Đơn vị là hàng trong tệp: 01 hàng ở 02 câu cùng cột đếm 01 lần, ở 02 cột
    thì mỗi cột 01 phần, kể cả khi 02 cột của cùng trang trùng tên (khi đó phần chờ nêu cả chữ cột); hàng không thuộc câu nào là 01 phần, `cau` rỗng. Câu về ngày đã ghi (CH13, CH15) đếm dòng đã ghi."""
    hang, cot, ra = {i: {z[:2] for z in tudogop.mo(x)} for i, x in hang.items()}, {b["them"]["cau"]: b["them"] for b in bao if b["ma"] == "cot_cho"}, {}
    trung = defaultdict(set)          # (trang, tên cột) → các cột đang chờ mang tên đó
    for i, y in [*((i, q.get("dulieu") or {}) for q in cau if q["ma"] == "CH2" for i in q.get("cung") or [q["id"]]), *cot.items()]:
        if hang.get(i) and y.get("cot"):
            trung[y.get("trang"), y.get("tieu_de")].add(y["cot"])

    def them(muc: dict, cung: list, o) -> None:
        ds = [c.get("tieu_de") or f"cột {c.get('cot')}" for c in muc.get("cac_cot") or ([muc] if muc["tieu_de"] or muc["cot"] else ())]
        khoa = tuple(sorted({*ds})) or muc["cau"]
        if muc["ma"] == "CH2" and muc["cot"] and len(trung[muc["trang"], muc["tieu_de"]]) > 1:
            khoa, muc = (khoa, muc["trang"], muc["cot"]), muc | {"ly": "trung_ten"}
        x = ra.setdefault(khoa, [muc, [], 0, set(), 0])
        x[1], x[2] = [*x[1], *cung], x[2] + 1
        if isinstance(o, int):
            x[4] += o
        else:
            x[3] |= o
        if x[0]["trang"] != muc["trang"]:
            x[0] = x[0] | {"trang": None}
    for q in cau:
        cung = q.get("cung") or [q["id"]]
        o = set().union(*(hang.pop(i, ()) for i in cung))
        if q["ma"] in ("CH13", "CH15"):
            o = q["so_dong"] if (q.get("traloi") or {}).get("chon") == "de_cho" else ()
        if o:
            them(_muc_cho(q), cung, o)
    for i in [i for i in hang if i in cot]:          # cột nằm lại mà câu không còn trên màn
        them({"cau": i, "ma": i.partition(":")[0]} | {k: cot[i].get(k) for k in ("trang", "cot", "tieu_de")}, [i], hang.pop(i))
    if con := set().union(*hang.values()):
        them({"cau": "", "ma": None, "trang": None, "cot": None, "tieu_de": None}, [], con)
    return [_bo_ten_csv(muc) | {"so_dong": len(o) + n} | ({"cung": cung} if len(cung) > 1 else {}) | ({"so_cau": so} if so > 1 else {}) for muc, cung, so, o, n in ra.values()]


def bam(x, n: int) -> str:
    return hashlib.sha256(json.dumps(x, ensure_ascii=False, default=str).encode()).hexdigest()[:n]


def cung_hoi(cu: str | None, nay: str | None) -> bool:
    """Câu đã trả lời có còn hỏi đúng các số cũ không: hỏi ít đi (vài số đã gõ thay, vài dòng để chờ) thì vẫn là câu đó; thêm 01 số mới, đổi 01 số thì không."""
    if cu == nay or not cu or not nay or ":" not in nay or ":" not in cu:
        return cu == nay
    (a, x), (b, y) = cu.split(":"), nay.split(":")
    tach = lambda s: {s[i:i + 6] for i in range(0, len(s), 6)}
    return a == b and tach(y) <= tach(x)


def _nhan(x: _Xem, cau: list, traloi: dict, dung: dict, xong: dict, giu: dict | None = None) -> bool:
    """Nhận các câu trả lời cho những câu đang hiện, chỉ khi lựa chọn đó còn trong câu và câu vẫn hỏi đúng các hàng, các số cũ; câu chưa ai trả lời mà máy
    tự biết thì máy trả lời → có nhận thêm câu nào không. `giu` = đơn vị đã nhớ đang áp riêng (`_Xem.giu_dv`), lưu kèm câu trả lời: câu trả lời đó không nói tới
    các shop này; nay shop nào không còn chỗ dựa để theo đơn vị đã nhớ thì hỏi lại, không lấy câu trả lời cho shop khác (QĐ924)."""
    dang_giu = lambda i: (giu.get(f"giu:{i}") or {}).get("shop") or {}
    kem = lambda q: {"giu": dang_giu(q["id"])} if giu is not None and q["ma"] == "CH14" else {}
    con = lambda i: i not in dung or dung[i]["chon"] == TU_DO and traloi.get(i, dung[i])["chon"] != TU_DO        # câu gõ tự do rồi bấm nút cho phần còn lại
    ds = sorted((q for q in cau if con(q["id"]) and (q["id"] in traloi or q["ma"] in TU_BIET)), key=_bac)
    bac = None
    for q in ds:
        if bac not in (None, _bac(q)):
            break
        t, c = traloi.get(q["id"]), x.cau(q)
        if giu is not None and x.doi_shop(q, t):
            t = x.tra_loi_nay(q, c, t)
            t = t and t | {"giu": dang_giu(q["id"])} if q["ma"] == "CH14" else t
        if t and giu is not None and t.get("giu") and {*t["giu"]} - {*dang_giu(q["id"])}:
            continue
        if t and t.get("td"):
            if q["id"] not in dung:
                if cung_hoi(t["dau0"], c["dau"]):
                    dung[q["id"]] = {"chon": TU_DO, "them": None, "boi": "nguoi", "dau0": t["dau0"], "td": t["td"], "cua": tudogop.gon(x.khoa_cua(q)), "cua_cot": sorted(cot_cau(q))} | {k: t[k] for k in ("cung", "giu_trang") if t.get(k)} | kem(q)
                    xong[q["id"]], bac = c, _bac(q)
            elif cung_hoi(t.get("dau"), c["dau"]) and (y := kiem_chon(c, t["chon"], t.get("them"))):
                dung[q["id"]], bac = dung[q["id"]] | y | {"dau": t["dau"]}, _bac(q)
            if bac is not None and q["ma"] == "CH2":
                break
            continue
        khac = bool(t) and "dau" in t and not cung_hoi(t["dau"], c["dau"])
        if khac and t.get("can") not in CAN_MAY:      # hàng hoặc số đã khác lúc trả lời: hỏi lại
            continue
        if not t or khac:
            t = x.tu_biet(q, c)
        if t and (y := t if t.get("boi") == "ai" else kiem_chon(c, t["chon"], t.get("them"))):
            dung[q["id"]], xong[q["id"]], bac = y | {k: t[k] for k in ("boi", "can", "nho", "cho_ct", "goc", "cung", "giu_trang") if k in t} | ({"shop_go": x.dau_go(q)} | ({} if t.get("boi") == "ai" else {"shop_co": t.get("shop_co") or x.shop_co(q)}) if giu is not None and q["ma"] in ("CH3", "CH14") else {}) | {"dau": t.get("dau") or c["dau"]} | (kem(q) if y is not t else {}), c, _bac(q)
            if q["ma"] == "CH2":             # chọn cột này là số gì làm đổi lựa chọn của cột khác: nhận từng câu
                break
    return bac is not None


def ban_ghi(loai: str, dinhdang: str) -> str | None:
    """Bản phần mềm ghi được số loại này từ kiểu tệp này: lấy bản muộn hơn; ghi được rồi hoặc chưa xếp bản → None."""
    a, b = _BAN_LOAI.get(loai), _BAN_TEP.get((dinhdang or "").lower())
    return ".".join(map(str, max(a, b))) if a and b and max(a, b) > _DANG_MO else None


def _bo_ten_csv(x):
    """Tệp CSV không có tên trang: trả None để màn tự đặt chữ."""
    if isinstance(x, dict):
        return {k: (None if v == bannhin.TEN_CSV else [y for y in v if y != bannhin.TEN_CSV] if isinstance(v, list) and v and isinstance(v[0], str) else v) if k == "trang"
                else _bo_ten_csv(v) for k, v in x.items()}
    return [_bo_ten_csv(y) for y in x] if isinstance(x, list) else x


def xem(goi: dict, shop: list[dict], tl: dict, hom_nay: str, ten_tep: str, dinhdang: str, da_ghi: bool = False, khac: int = 0, thu: dict | None = None, so_cu=(), them=None, san=None, gop: bool = True) -> dict:
    """Phần đã lưu + shop đang khai + câu trả lời (dạng của máy) → kết quả cho màn, thêm `dau_xem` (None khi còn câu hỏi). `them(x, ra)`: phần so với Kho
    sạch, chạy khi tệp hết câu hỏi. `san` = `_Xem` đã dựng từ đúng các phần này."""
    x = san or _Xem(goi, shop, tl, hom_nay, ten_tep, dinhdang, so_cu)
    ra = _bo_ten_csv(x.dung(da_ghi, khac, thu, gop))
    ra["dau_xem"] = None if ra["cau"] else x.dau()
    return them(x, ra) if them and not ra["cau"] else ra
