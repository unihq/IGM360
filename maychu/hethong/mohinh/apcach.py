"""Máy áp cách tách lên mọi hàng của tệp (0.12.9 T129-H3; QĐ903, QĐ905, QĐ35).

AI chỉ chỗ, máy chép: mọi giá trị lấy từ ô trong tệp, kèm địa chỉ ô. Điều tệp không ghi rõ thì thành câu hỏi, hàng đó chưa nhận; hàng, ô
có số mà bị bỏ ngoài thì hỏi, không mất im lặng. Câu trả lời của người nạp chỉ đổi cách đọc, số vẫn tính lại từ tệp.

Mã câu hỏi (thứ tự ưu tiên): CH2 cột là số gì · CH3 loại tiền · CH14 đơn vị tiền · CH4 dấu số · CH5 ngày · CH6 ô shop, ngày trống · CH7 hàng, ô có
số bị bỏ ngoài · CH11 số có đúng không · CH12 ô không đọc được."""
from __future__ import annotations

import re
import unicodedata
from bisect import bisect_left
from collections import Counter, defaultdict
from decimal import Decimal

from maychu.hethong.mohinh import bannhin, cachtach, docgia, tudogop
from maychu.hethong.mohinh.docchu import chia_o, chu_cot, le_o, tien_o
from maychu.hethong.mohinh.docgia import CotNgay, CotSo, bo_dau, la_so, tien_trong

THU_TU = ("CH1", "CH2", "CH3", "CH14", "CH4", "CH5", "CH6", "CH7", "CH11", "CH12")
THEO_HANG = frozenset(("CH6", "CH7", "CH11", "CH12"))   # câu về từng hàng: 01 hàng chỉ vào 01 câu
TIEN = frozenset(("gmv", "qc_gmvmax", "qc_cads", "qc_chung", "giatri_huy", "giatri_hoan"))
CHUA_BIET = cachtach.CHUA_RO          # cột có số mà chưa biết là số gì: hỏi người nạp
_LOAI_CH1 = {"doichieu": "doi_chieu", "giu_goc": "bo_qua"}         # câu trả lời CH1 → khuôn; mã khác là tên khuôn
CUM_TOIDA = 20          # số cụm hàng ngoài bảng hỏi riêng ở 01 trang; quá mức này thì các cụm sau chung 01 câu, chỉ bỏ hoặc để chờ
KHUON_MO = ("chiso_shop_ngay",)                         # khuôn ghi được ở bản này; khuôn khác chỉ báo, không hỏi
NGUYEN = frozenset(("so_don", "don_huy", "don_hoan", "so_koc", "so_video", "so_luong"))
KHONG_CONG = frozenset(("diem_shop", "ton", "ty_gia", "don_gia", "gia_von", "gia"))
SO = ("tien", "so", "phantram")
QC = ("qc_gmvmax", "qc_cads", "qc_chung")   # `qc_chung` = quảng cáo chưa rõ loại: chỉ máy đặt, không có trong đề gửi AI
# Tên đích danh của từng loại quảng cáo: cả tên cột phải khớp [trước] + loại + [sau], đủ dấu; ngoài mẫu này là chưa rõ loại.
_QC_TRUOC = r"(?:chi phí quảng cáo|chi phí qc|chi phí ads|quảng cáo|chi phí|chi tiêu|qc|ads|tiktok|shopee)"
_QC_SAU = r"(?:ads spend|ads cost|ads|cost|spend|chi phí|chi tiêu)"
_QC_LOAI = {f: re.compile(rf"(?:{_QC_TRUOC} )?(?:{loai})(?: {_QC_SAU})?|(?:quảng cáo|qc|ads|chi phí quảng cáo|chi phí qc|chi phí ads) {duoi}")
            for f, loai, duoi in (("qc_gmvmax", "gmv ?max", "chính"), ("qc_cads", "c ?ads|consideration(?: ?ads)?", "phụ"))}
_CHU_DON_VI = re.compile(r"(?:dvt|don vi|unit)(?![^\W\d_])")
MOT_DON = {"VND": 1000}   # tiền ÷ số đơn dưới mức này (loại tiền khác: dưới 1) thì phải hỏi đơn vị
_DC = re.compile(r"([A-Z]{1,3})?(\d+)?(?::([A-Z]{1,3})?(\d+)?)?")
CO = Decimal("0.011")   # sai số làm tròn 01 đơn vị nhỏ nhất
LOI_TOIDA = 100         # số ô lỗi gửi ra màn cho 01 câu; số đếm luôn đủ
MOC_GAN = 60            # CTO đặt: khi xét 01 hàng bị bỏ có phải hàng tổng không, thử từng này hàng tổng, hàng bị bỏ gần nhất ở mỗi phía


def _co_ngay(x) -> bool:
    """Ô mang 01 ngày đọc được (không tính số đứng một mình)."""
    return x[1] == "ngay" or x[1] == "chu" and (docgia._tach_ngay(x[0]) or ("le",))[0] != "le"


def _doi_ky(k: dict) -> dict:
    """Cột tháng, cột tuần đọc như cột ngày, kèm `loai_ky`; 02 cột tuần (từ ngày, đến ngày) đọc chung thành 01 cột."""
    la = lambda q: isinstance(q, dict) and q.get("truong") in cachtach.TRUONG_KY
    doi = lambda q: {**q, "truong": "ngay", "kieu": "ngay", "loai_ky": q["truong"]} if la(q) else q

    def ds(x):
        tuan = [q for q in x if la(q) and q["truong"] == "tuan" and "cot" in q and "phep" not in q]
        if len(tuan) == 2:
            x = [{**q, "den_cot": tuan[1]["cot"]} if q is tuan[0] else q for q in x if q is not tuan[1]]
        return [doi(q) for q in x]
    ra = {**k, **{x: ds(k[x]) for x in ("cot", "co_dinh_o", "hang_ngucanh") if k.get(x)}}
    for x, y in (("nhom_lap", ("tieu_de", "cot")), ("truong_theo_nhan", ("nhan",))):
        if k.get(x):
            ra[x] = {**k[x], **{z: ds(k[x][z]) for z in y if k[x].get(z)}}
    return ra


def la_qc(truong: str) -> bool:
    """Trường quảng cáo, kể cả tên tạm "qc_chung@2" của cột chưa rõ loại thứ hai trong cùng 01 bảng."""
    return truong.startswith("qc_")


def _ten_qc(ten: str) -> list[str]:
    """Tên cột chữ thường, bỏ dấu ngoặc và loại tiền ở cuối ("GMV Max (RM)", "GMV Max RM")."""
    x = re.sub(r"[(\[](.*?)[)\]]", lambda m: " " if tien_trong(m[1]) else f" {m[1]} ", unicodedata.normalize("NFC", ten).casefold())
    x = re.sub(r"[_\-]", " ", x).split()
    while len(x) > 1 and tien_trong(x[-1]):
        x.pop()
    return x


def loai_qc(truong: str, ten: str) -> str:
    """Loại quảng cáo chỉ lấy từ ô tên cột sát dữ liệu, hoặc nhãn; không theo AI, hàng tiêu đề phía trên, tên bảng, tên trang tính. Tên không
    đích danh thì là chưa rõ loại, không đoán: nhận nhầm cột tổng thành 01 loại sẽ cộng đôi."""
    if truong not in QC:
        return truong
    x = " ".join(_ten_qc(ten))
    return next((f for f, mau in _QC_LOAI.items() if mau.fullmatch(x)), "qc_chung")


_TONG_DUNG = frozenset(("tong", "tong cong", "tong so", "tong ngay", "cong", "total", "grand total", "subtotal", "sum", "tat ca", "all"))
_TU_KY = frozenset(("ngay", "tuan", "thang", "quy", "nam", "ky"))
_TONG_DAU = ("tong ", "total ", "tat ca ", "all ")


def tong_qc(ten: str) -> bool:
    """Tên cột (đã qua `_ten_qc`) bắt đầu bằng chữ tổng."""
    return ten.split(" ")[0] in ("tổng", "tong", "total")


class _Cong:
    """Tổng cộng dồn, thêm bớt từng hàng nhanh (cây Fenwick): mỗi nút giữ 01 dãy số theo cột."""

    def __init__(self, n: int, cot: int):
        self.n, self.cay = n, [[0] * cot for _ in range(n + 1)]

    def them(self, i: int, v, dau: int = 1) -> None:
        i += 1
        while i <= self.n:
            nut = self.cay[i]
            for j, x in enumerate(v):
                nut[j] += x if dau > 0 else -x
            i += i & -i

    def den(self, i: int) -> list:
        """Tổng của các hàng ở vị trí 0 … i − 1."""
        ra = [0] * len(self.cay[0])
        while i > 0:
            ra = [a + b for a, b in zip(ra, self.cay[i])]
            i -= i & -i
        return ra


def _tach_o(o: str) -> tuple[str | None, str]:
    """"'Ghi chú'!B2" → (tên trang, địa chỉ); không ghi trang → (None, địa chỉ)."""
    ten, co, dc = o.rpartition("!")
    return (ten[1:-1].replace("''", "'") if ten[:1] == "'" else ten) if co else None, dc


def _vung(dc: str) -> tuple[int, int, int, int]:
    """"D2", "H", "D2:E76" → (hàng đầu, cột đầu, hàng cuối, cột cuối)."""
    a, b, c, d = _DC.fullmatch(dc).groups()
    if ":" not in dc:
        c, d = a, b
    r1, r2 = int(b or 1), int(d or 10 ** 7)
    c1, c2 = cachtach._so_cot(a or "A"), cachtach._so_cot(c or "XFD")
    return min(r1, r2), min(c1, c2), max(r1, r2), max(c1, c2)


class _Trang:
    """01 trang tính, tra ô nhanh; ô toàn khoảng trắng coi như trống."""

    def __init__(self, t: dict, ten: str):
        self.t, self.ten = t, ten
        self.o = {r: {c: x for c, x in h.items() if x[1] == "loi" or x[0].strip()} for r, h in t["hang"]}
        self.hang = [r for r in self.o if self.o[r]]
        self.phu = defaultdict(list)          # hàng → [(cột đầu, cột cuối)] đã thuộc 01 phần
        self.o_phu: set[tuple[int, int]] = set()
        self.vung_bo: list[tuple[int, int, int, int]] = []
        self.cac_khoi: list = []              # các bảng đã đọc ở trang này
        self.chu_la: set[int] = set()         # hàng chỉ có chữ, không số, không ngày, lọt vào phần đang lấy
        self.nhan_la: set[tuple[int, int]] = set()      # ô ghi tên chỉ số có số mà chưa biết là số gì
        self.ve: dict[tuple, tuple] = {}      # bảng ghi mỗi chỉ số 01 hàng: (hàng, nhóm) → (hàng đầu, nhóm) của dòng số liệu chứa hàng đó

    def chu(self, r: int, c: int) -> str:
        x = self.o.get(r, {}).get(c)
        return " ".join(x[0].split()) if x else ""

    def trong_khoang(self, r1: int, r2: int) -> list[int]:
        i = bisect_left(self.hang, r1)
        j = bisect_left(self.hang, r2 + 1)
        return self.hang[i:j]

    def cuoi_bang(self, k: dict, dau: int, cuoi: int) -> int:
        """Hàng cuối còn ô ở các cột của bảng `k`: bảng bên cạnh dài hơn thì các hàng dưới đó không phải hàng của bảng này."""
        if "cot_dau" not in k:
            return cuoi
        c1, c2 = cachtach._so_cot(k["cot_dau"]), cachtach._so_cot(k["cot_cuoi"])
        return next((r for r in reversed(self.trong_khoang(dau, cuoi)) if any(c1 <= c <= c2 for c in self.o[r])), cuoi)

    def cac_o(self, v: tuple[int, int, int, int]):
        r1, c1, r2, c2 = v
        for r in self.trong_khoang(r1, r2):
            for c in self.o[r]:
                if c1 <= c <= c2:
                    yield r, c

    def bo(self, r: int, c: int) -> bool:
        return any(r1 <= r <= r2 and c1 <= c <= c2 for r1, c1, r2, c2 in self.vung_bo)


class _Ve(dict):
    """Khóa (hàng, nhóm) trong 01 bảng → khóa của dòng số liệu dùng ở mọi chỗ khác: bảng ghi mỗi chỉ số 01 hàng thì về hàng đầu của dòng; bảng đứng cạnh bảng khác cùng
    hàng thì nhóm là cột đầu của bảng (`canh`), để câu trả lời, để chờ ở bảng này không chạm hàng cùng số của bảng kia."""

    def __init__(self, canh: int | None = None):
        super().__init__()
        self.canh = canh

    def __bool__(self) -> bool:
        return self.canh is not None or len(self) > 0

    def get(self, khoa, _=None):
        r, g = super().get(khoa, khoa)
        return r, self.canh if g is None else g


class _Ap:
    def __init__(self, bang: dict, ct: dict, bi_danh: dict | None, tra_loi: dict | None, shop_biet, da_xem: dict | None, phai_hoi: dict | None = None, nam_nay: int | None = None):
        self.da_xem, self.phai_hoi, self.nam_nay = da_xem or {}, phai_hoi or {}, nam_nay
        self.goc: dict[str, str] = {}
        self.chua_doc = [{"trang": t["ten"] or bannhin.TEN_CSV, "hang": None if t["loi"] else t["hang_chua_doc"], "da_doc": len(t["hang"])} for t in bang["sheet"] if t["loi"] or t["cat"]]
        self.kiem = cachtach._Kiem(bang, bi_danh)
        self.trang = {self.kiem.ten(t): _Trang(t, self.kiem.ten(t)) for t in bang["sheet"] if t["hang"]}
        self.ct, self.bi_danh, self.tl = tudogop.sua_ct(ct, tra_loi), bi_danh or {}, tra_loi or {}
        self.td = tudogop.cua_may(self.tl)      # (trang, hàng, nhóm) → việc người nạp đã gõ cho dòng đó
        self.shop_biet = {bo_dau(x) for x in shop_biet}
        self.cau: dict[str, dict] = {}
        self.bao: list[dict] = []
        self.cot_vao: dict[str, str] = {}
        self.chu_ngoai: list[tuple] = []      # ô chỉ có chữ, không thuộc phần nào: (trang, hàng, cột)
        self.dau: dict[str, dict] = {}        # số thứ tự phần → dấu hiệu từng cột: dấu số, thứ tự ngày, đơn vị, loại tiền, kiểu ô
        self.khoi: list[dict] = []
        self.cho: set[tuple] = set()          # hàng người nạp để chờ
        self.o_tep: list[list] = []          # [trang, hàng, cột, số trong tệp theo đơn vị đang dùng (None: ô trống, lỗi), loại tiền của dòng] của các ô đã gõ số thay
        self.cho_cua: dict[str, set] = defaultdict(set)          # mã câu → các dòng có số nằm lại vì câu đó để chờ (kể cả dòng mà số khác vẫn ghi)
        self.canh = self._bang_canh(ct)
        self.dau_de: list[tuple] = []         # tiêu đề các phần đang lấy, để nhận ra bảng giống vậy bị bỏ ngoài

    def lay_trang(self, ten) -> _Trang:
        return self.trang[self.kiem.ten(self.kiem.tim_trang(ten))]

    def _bang_canh(self, ct: dict) -> dict[int, int]:
        """{thứ tự phần: cột đầu của bảng} cho các bảng cùng trang có hàng trùng nhau; tính từ cách tách lúc đầu, trước mọi câu trả lời, nên bỏ 01 bảng thì khóa của bảng
        kia vẫn như cũ."""
        ds = []
        for i, k in enumerate(ct.get("khoi") or (), 1):
            if k["khuon_dich"] != "bo_qua":
                t, nhan, lap = self.lay_trang(k["sheet"]), k.get("truong_theo_nhan") or {}, k.get("nhom_lap") or {}
                cot = [k["cot_dau"]] if "cot_dau" in k else [c for c in (*(d["cot"] for d in k.get("cot") or ()), nhan.get("cot_nhan"), lap.get("cot_dau")) if c]
                cuoi = k.get("hang_cuoi") or 1 << 30
                cuoi = t.cuoi_bang(k, k["hang_dau"], cuoi if cuoi < self.da_xem.get(t.t["ten"], 1 << 30) else t.hang[-1])
                ds.append((i, t.ten, k["hang_dau"], cuoi, min(map(cachtach._so_cot, cot), default=0)))
        return {i: c for i, t, a, b, c in ds if any(t == t2 and c != c2 and a <= b2 and a2 <= b for _, t2, a2, b2, c2 in ds)}

    def _nhom_cum(self, t: _Trang, hang: list[int], vung: tuple | None, so: dict) -> int | None:
        """Nhóm của cụm hàng ngoài bảng: dưới 01 trong các bảng cạnh nhau thì như bảng đó; đứng cạnh hàng của 01 bảng thì là cột đầu của cụm."""
        cot = {c for r in hang for c in so.get(r, ()) if not vung or vung[0] <= c <= vung[1]}
        for kh in t.cac_khoi:
            if kh.ve.canh is not None and cot and kh.c1 <= min(cot) and max(cot) <= kh.c2:
                return kh.ve.canh
        return min(cot, default=None) if any(t.phu.get(r) for r in hang) else None

    def that(self, s: str) -> str:
        """Chữ để so trong cách tách: bí danh đổi ra chữ thật của ô."""
        return bannhin.MAU_BI_DANH.sub(lambda m: self.bi_danh.get(m[0]) or m[0], s)

    def hoi(self, ma: str, t: _Trang, khoa: str, dv, cot=(), chon=(), **them) -> bool:
        """Ghi hàng vào câu hỏi. Người nạp đã trả lời "để chờ" thì hàng chờ, không hỏi nữa. `dv` = (hàng, nhóm)."""
        i = f"{ma}:{t.ten}:{khoa}"
        tep, dv = (dv, {t.ve.get(x, x) for x in dv}) if t.ve else ((), dv)
        if self.td and not (dv := [x for x in dv if not tudogop.bo_qua(v := self.td.get((t.ten, *x))) and f"cho_so:{i}" not in (v or ())]):
            return False
        if (self.tl.get(i) or {}).get("chon") == "de_cho":
            self.cho.update((t.ten, *x) for x in dv)
            self.cho_cua[i].update((t.ten, *x) for x in dv)
            return False
        q = self.cau.setdefault(i, {"id": i, "ma": ma, "trang": t.ten, "dv": set(), "cot": set(), "chon": list(chon), **them})
        q["dv"].update((t.ten, *x) for x in dv)
        if tep:                               # ô mẫu lấy ở đúng hàng đang hỏi, không ở hàng đầu của dòng số liệu
            q["hang_tep"] = sorted({*q.get("hang_tep", ()), *(r for r, *_ in tep)})
        q["cot"].update(cot)
        return True

    def tra(self, ma: str, t: _Trang, khoa: str) -> dict:
        x = self.tl.get(f"{ma}:{t.ten}:{khoa}") or {}
        return {} if x.get("chon") == "de_cho" else x

    def cho_cau(self, ma: str, t: _Trang, khoa: str) -> bool:
        return (self.tl.get(f"{ma}:{t.ten}:{khoa}") or {}).get("chon") == "de_cho"

    def ghi_bao(self, ma: str, t: _Trang, **du) -> None:
        self.bao.append({"ma": ma, "trang": t.ten, **du})

    # ------------------------------------------------------------------ cả tệp
    def chay(self) -> dict:
        for v in self.ct.get("vung_bo") or ():
            ten, dc = _tach_o(v["vung"])
            if dc != "ten_sheet":
                self.lay_trang(ten or v["sheet"]).vung_bo.append(_vung(dc))
        for i, k in enumerate(self.ct.get("khoi") or (), 1):
            t = self.lay_trang(k["sheet"])
            if k["khuon_dich"] == "bo_qua":        # cùng luật với vùng bỏ
                c1, c2 = (cachtach._so_cot(k["cot_dau"]), cachtach._so_cot(k["cot_cuoi"])) if "cot_dau" in k else (0, 1 << 20)
                t.vung_bo += [(r, c1, r, c2) for r in k.get("hang_tieu_de") or ()] + [(k["hang_dau"], c1, k.get("hang_cuoi") or t.hang[-1], c2)]
                self.khoi.append({"ten": k.get("ten"), "trang": t.ten, "khuon": "bo_qua", "dong": [], "bo": {}, "i": i, "vung": [k["hang_dau"], k.get("hang_cuoi") or t.hang[-1]]})
            elif k.get("con_hop") and (self.tl.get(f"CH1:{t.ten}:{i}:loai") or {}).get("chon") != "chiso_shop":
                self.khoi.append(self._loai(k, i, t))
            elif k["khuon_dich"] in KHUON_MO:
                t.cac_khoi.append(kh := _Khoi(self, k, i, t))
                self.khoi.append(kh.chay())
            elif k["khuon_dich"] in cachtach.KHUON_KHAC:
                (kh := _Khoi(self, k, i, t)).phu()
                dau, cuoi = k["hang_dau"], k.get("hang_cuoi") or t.hang[-1]
                self.khoi.append({"ten": k.get("ten"), "trang": t.ten, "khuon": k["khuon_dich"], "dong": [], "bo": {}, "i": i, "vung": [dau, cuoi], "so_dong": sum(dau <= r <= cuoi for r in t.hang), "so_mau": kh.so_mau(dau, cuoi)})
            else:   # khuôn chưa mở: vẫn đọc để biết số dòng, câu hỏi của phần đó chưa cần
                cau, bao = self.cau, self.bao
                self.cau, self.bao = {}, []
                kq = _Khoi(self, k, i, t).chay()
                self.cau, self.bao = cau, bao
                self.ghi_bao("chua-mo", t, khuon=k["khuon_dich"], so_dong=len(kq["dong"]))
                self.khoi.append(kq | {"dong": [], "so_dong": len(kq["dong"])})
        cat = {t.ten for t in self.trang.values() if t.t["loi"] or t.t["cat"]}
        for t in self.trang.values():
            self._ngoai(t)
        for k in self.khoi:   # chưa đọc đủ hàng của trang thì cả phần đó chưa nhận dòng nào
            if k["trang"] in cat:
                k["dong"] = []
        return self._xong()

    def _ngoai(self, t: _Trang) -> None:
        """K1: mọi ô có chữ phải thuộc 01 phần hoặc vùng bỏ. Mỗi cụm hàng liền nhau có số ở ngoài là 01 câu hỏi; người nạp bảo là số liệu thì cụm đó
        thành 01 phần mới, đọc như bảng. Trang nào có ô số nằm trong vùng bỏ thì luôn báo số ô, không chặn ghi."""
        while True:
            so, chu, o_bo = self._o_ngoai(t)
            cum = self._cum(t, so)
            ghi = [y for c in cum[:CUM_TOIDA] for y in ([c] if self.tra("CH7", t, f"ngoai:{c[0]}").get("chon") == "ghi" else self._cum_go(t, c, self._nhom_cum(t, *c[1:], so)) if self.td else ())]
            if not ghi:
                break
            for ma, hang, vung in ghi:
                k, _ = self._phan_moi(t, hang, vung)
                i = f"n{ma.replace(':', '')}"
                if "_goc" in k:
                    self.goc[i] = k["_goc"]
                kh = _Khoi(self, k, i, t, self._nhom_cum(t, hang, vung, so))
                self._go_duoi(kh)
                self.khoi.append(kh.chay())
        if o_bo:
            self.ghi_bao("so-khong-dung", t, hang=sorted({r for r, _ in o_bo}), so=[str(len(o_bo))])
        du_lieu: set[tuple[int, int]] = set()
        t.ve = _Ve()
        con = [(cum[CUM_TOIDA][0], sorted({r for _, x, _ in cum[CUM_TOIDA:] for r in x}), None)] if cum[CUM_TOIDA:] else []
        for n, (ma, hang, vung) in enumerate([*cum[:CUM_TOIDA], *con]):
            g = self._nhom_cum(t, hang, vung, so)
            if self.td and not (hang := [r for r in hang if not tudogop.bo_qua(self.td.get((t.ten, r, g)))]):
                continue
            if self.tra("CH7", t, f"ngoai:{ma}").get("chon") != "bo":
                rieng = n < CUM_TOIDA
                k = self._phan_moi(t, hang, vung)[0] if rieng else {}
                if tren := next((x for x in t.cac_khoi if x.ma == k.get("_goc")), None):          # hàng đúng kiểu của bảng ngay trên: ngày, tên shop ở đúng cột là dữ liệu đang hỏi, không phải ghi chú lạ
                    cot = {d["truong"]: c for c, d, _ in tren.doc_cot if d["truong"] in ("ngay", "shop")}
                    du_lieu |= {(r, c) for r in hang if cot.get("ngay") in t.o[r] for c in cot.values()}
                o = [c for r in hang for c in so[r] if not vung or vung[0] <= c <= vung[1]]
                self.hoi("CH7", t, f"ngoai:{ma}", [(r, g) for r in hang], {chu_cot(c) for c in o}, ("ghi", "bo") if rieng else ("bo",), ly="ngoai",
                         so_o=len(o), cot_tien=self._phan_moi(t, hang, vung)[1] if rieng else None)
        self.chu_ngoai += [(t.ten, r, c) for r, c in sorted(chu - du_lieu | {(r, c) for r in t.chu_la for c in t.o[r]} | t.nhan_la)]
        if chu or t.chu_la:
            self.ghi_bao("K1", t, hang=sorted({r for r, _ in chu} | t.chu_la), so_o=len(chu) + sum(len(t.o[r]) for r in t.chu_la))

    def _go_duoi(self, kh: _Khoi) -> None:
        """Hàng dưới bảng đọc theo cột của bảng phía trên: đơn vị, loại tiền người nạp gõ cho shop nào thì hàng của đúng shop đó theo; shop không có trong bảng chỉ
        theo khi đơn vị gõ cho cả bảng (QĐ958, QĐ990). Gõ riêng cho vài ngày, vài hàng thì không theo."""
        tren = next((x for x in kh.t.cac_khoi if x.ma == kh.k.get("_goc")), None) if self.td else None
        if not tren:
            return
        gon = lambda s: bo_dau(" ".join(str(s or "").split()))
        cot = next((kh.cot_i(c["cot"]) for c in kh.k["cot"] if c["truong"] == "shop"), None)
        cua = defaultdict(list)
        for (r, g), d in tren.dong.items():
            if d["so"] and not tudogop.bo_qua(v := tren._go(r, g)):
                cua[g, gon((d["gt"].get("shop") or (None,))[0])].append(v)
        for r in (r for r in kh.t.hang if kh.r1 <= r <= kh.r2):
            for g in tren.nhom:
                o = kh.t.o[r].get(cot) if cot is not None else None
                het = [(ten, v) for (g2, ten), ds in cua.items() if g2 == g for v in ds]
                cung = [v for ten, v in het if (o and ten == gon(o[0]) if cot is not None else len({x for x, _ in het}) == 1)]
                goc = tudogop.ds_don_vi(kh._go(r, g))
                for f in ("he_so", "tien"):
                    gia = {None if v.get(f"{f}:rieng") else v.get(f) for v in cung or [v for _, v in het if v.get(f"{f}:bang")]}
                    if len(gia) == 1 and (n := gia.pop()) is not None and f not in kh._go(r, g):
                        self.td[(kh.t.ten, *kh.ve.get((r, g)))] = kh._go(r, g) | {f: n}
                for khoa in sorted({x for _, v in het for x in tudogop.ds_don_vi(v)} - {"*"}):          # đơn vị gõ cho riêng 01 cột: cũng chỉ theo ở đúng cột đó
                    dv = lambda v: tudogop.don_vi(tudogop.ds_don_vi(v), khoa) or [None, "rieng"]
                    gia = {None if y[1] == "rieng" else y[0] for y in map(dv, cung or [v for _, v in het if dv(v)[1] == "bang"])}
                    if len(gia) == 1 and (n := gia.pop()) is not None and khoa not in goc and "*" not in goc:
                        self.td[(kh.t.ten, *kh.ve.get((r, g)))] = kh._go(r, g) | tudogop.viec_don_vi([khoa], n, "")

    def _cum_go(self, t: _Trang, cum: tuple, g: int | None) -> list[tuple]:
        """Phần của cụm mà người nạp gõ rõ là số liệu: mỗi đoạn hàng liền nhau 01 cụm; các hàng còn lại hỏi tiếp."""
        ma, hang, vung = cum
        ra, truoc = [], False
        for r in hang:
            la = (self.td.get((t.ten, r, g)) or {}).get("lay") is True
            if la and not truoc:
                ra.append((ma if r == hang[0] else f"{r}:{chu_cot(vung[0])}" if vung else str(r), [], vung))
            if la:
                ra[-1][1].append(r)
            truoc = la
        return ra

    @staticmethod
    def _cum(t: _Trang, so: dict) -> list[tuple]:
        """Các hàng có số ở ngoài → từng cụm liền nhau (mã, các hàng, dải cột); hàng trống ở giữa không tách cụm. Phía trên cụm có từ 02 bảng cạnh nhau
        thì mỗi bảng 01 cụm riêng theo dải cột của bảng đó."""
        ra, truoc = [], None
        for i, r in enumerate(t.hang):
            if r in so:
                if truoc == i - 1:
                    ra[-1].append(r)
                else:
                    ra.append([r])
                truoc = i
        kq = []
        for hang in ra:
            dai = sorted({(kh.c1, kh.c2) for kh in t.cac_khoi if kh.hang and kh.hang[-1] < hang[0]})
            dai = [d for d in dai if any(d[0] <= c <= d[1] for r in hang for c in so[r])]
            if len(dai) > 1 and all(a[1] < b[0] for a, b in zip(dai, dai[1:])) and all(any(a <= c <= b for a, b in dai) for r in hang for c in so[r]):
                for n, (a, b) in enumerate(dai):
                    x = [r for r in hang if any(a <= c <= b for c in so[r])]
                    kq.append((f"{x[0]}:{chu_cot(a)}" if n else str(x[0]), x, (a, b)))
            else:
                kq.append((str(hang[0]), hang, None))
        return kq

    def _phan_moi(self, t: _Trang, hang: list[int], vung: tuple | None = None) -> tuple[dict, str | None]:
        """Cụm hàng ngoài bảng → (cách đọc như 01 phần mới, cột GMV nếu biết). Cột lấy theo tên khi ngay trên cụm có hàng tiêu đề riêng trùng đủ
        tên với 01 bảng cùng trang; không có tiêu đề riêng thì theo vị trí cột của bảng ngay phía trên khi mọi ô đúng kiểu; còn lại hỏi từng cột số,
        không đoán. Shop, ngày chỉ lấy ở chính hàng đó, hoặc shop ghi ở tên trang tính."""
        o = {(r, c): x for r in hang for c, x in t.o[r].items() if (r, c) not in t.o_phu and not any(a <= c <= b for a, b in t.phu.get(r, ())) and (not vung or vung[0] <= c <= vung[1])}
        cs = sorted({c for _, c in o})
        nen = {"ten": None, "sheet": t.ten, "khuon_dich": KHUON_MO[0], "hang_dau": hang[0], "hang_cuoi": hang[-1], "cot_dau": chu_cot(cs[0]), "cot_cuoi": chu_cot(cs[-1]), "_ngoai": True}
        i = t.hang.index(hang[0])
        p = t.hang[i - 1] if i else None
        dau = {c: x for c, x in t.o[p].items() if cs[0] <= c <= cs[-1]} if p else {}
        rieng = len(dau) >= 2 and all(x[1] == "chu" and not la_so(x) and not _co_ngay(x) for x in dau.values()) and not any(p in kh.hang for kh in t.cac_khoi)
        chung_cot = lambda kh: len({c for c, _, _ in kh.doc_cot} & set(cs))
        tren = max((kh for kh in t.cac_khoi if kh.hang and kh.hang[-1] < hang[0] and chung_cot(kh)), key=lambda kh: (kh.hang[-1], chung_cot(kh)), default=None)

        def chung(kh) -> dict:
            ra = {x: kh.k[x] for x in ("tien_ma", "nam_thang_o") if x in kh.k} | {"co_dinh_o": [q for q in kh.k.get("co_dinh_o") or () if q["o"] == "ten_sheet" and q["truong"] == "shop"]}
            o_ = (ra.get("tien_ma") or {}).get("o")
            if o_ and o_ != "ten_sheet" and (v := kh._o(o_)[1])[0] < v[2] and v[1] == v[3]:       # loại tiền ghi theo từng hàng: cụm này đọc ở hàng của nó
                ra["tien_ma"] = {"o": f"{o_.rpartition('!')[0]}{'!' if '!' in o_ else ''}{chu_cot(v[1])}"}
            return ra
        lay = lambda kh: [(c, d) for c, d, g in kh.doc_cot if g is None and not kh.nhan]
        if rieng:
            for kh in t.cac_khoi:
                ten = defaultdict(list)
                for c in {c for r in kh.dl[:200] for c in t.o[r]} | {c for c, _ in lay(kh)}:
                    if td := kh._tieu_hang(c):
                        ten[bo_dau(td[-1])].append(c)
                tim = {c: bo_dau(t.chu(p, c)) for c in cs}
                if not kh.lap and not kh.nhan and len(set(tim.values())) == len(tim) and all(len(ten.get(s, ())) == 1 for s in tim.values()):
                    cua = {c: d for c, d in lay(kh)}
                    cot = [{**cua[g], "cot": chu_cot(c)} for c, s in tim.items() if (g := ten[s][0]) in cua]
                    return nen | chung(kh) | {"hang_tieu_de": [p], "cot": cot}, next((q["cot"] for q in cot if q["truong"] == "gmv"), None)
        elif tren and not tren.nhan:
            so_cot = {c for c, d, _ in tren.doc_cot if d["kieu"] in SO}
            giua = [r for r in t.hang if tren.hang[-1] < r < hang[0]]
            kieu = {c: d["truong"] if d["truong"] in ("shop", "ngay") else d["kieu"] for c, d, _ in tren.doc_cot}
            loai = next((d["loai_ky"] for _, d, _ in tren.doc_cot if d.get("loai_ky")), None)
            dung = lambda x, k: _co_ngay(x) or x[1] in ("chu", "so") and docgia.tach_ky(x[0], loai) is not None if k == "ngay" else not la_so(x) if k == "shop" else la_so(x) if k in SO else True
            xen = any(t.phu.get(r) or any(c in t.o[r] and t.o[r][c][1] == "chu" and not la_so(t.o[r][c]) for c in so_cot) for r in giua)
            if not xen and all(dung(x, kieu.get(c)) for (_, c), x in o.items()):
                rong = {c for r in tren.dl for c in t.o[r] if tren.c1 <= c <= tren.c2} | set(kieu)
                them = [self._cot_hoi(c) for c in cs if c > max(rong) or c < min(rong)]
                if tren.lap:
                    g0 = tren.nhom[0]
                    lap = {**tren.lap, "cot": [{**d, "lech": c - g0} for c, d, g in tren.doc_cot if g == g0]}
                    return nen | chung(tren) | {"hang_tieu_de": tren.tieu, "cot": [{**d, "cot": chu_cot(c)} for c, d in lay(tren)] + them, "nhom_lap": lap, "_goc": tren.ma}, None
                cot = [{**d, "cot": chu_cot(c)} for c, d in lay(tren)]
                return nen | chung(tren) | {"hang_tieu_de": tren.tieu, "cot": cot + them, "_goc": tren.ma}, next((q["cot"] for q in cot if q["truong"] == "gmv"), None)
        theo = {c: [x for (_, y), x in o.items() if y == c] for c in cs}
        ngay = [c for c in cs if all(_co_ngay(x) for x in theo[c])]
        chu = [c for c in cs if c not in ngay and not any(la_so(x) for x in theo[c])]
        shop = [c for c in chu if any(bo_dau(x[0]) in self.shop_biet for x in theo[c])] or chu
        cot = [{"cot": chu_cot(ngay[0]), "truong": "ngay", "kieu": "ngay"}] if len(ngay) == 1 else []
        cot += [{"cot": chu_cot(shop[0]), "truong": "shop", "kieu": "chu"}] if len(shop) == 1 else []
        cot += [self._cot_hoi(c) for c in cs if c not in ngay and any(la_so(x) for x in theo[c])]
        ten = tren or next(iter(t.cac_khoi), None)
        return nen | (chung(ten) if ten else {}) | {"hang_tieu_de": [p] if rieng else [], "cot": cot}, None

    @staticmethod
    def _cot_hoi(c: int) -> dict:
        """Cột chưa biết là số gì: hỏi người nạp."""
        return {"cot": chu_cot(c), "truong": CHUA_BIET, "kieu": "so"}

    def _o_ngoai(self, t: _Trang) -> tuple[dict, set, list]:
        """Ô nằm ngoài mọi phần → (hàng: các cột có số phải hỏi, ô chỉ có chữ, ô số trong vùng bỏ). Vùng bỏ mà có số ở cột đang lấy, có bảng cùng tiêu
        đề với phần đang lấy, hoặc có ngày và số chung hàng hay chung cột, thì cũng hỏi."""
        so, chu = defaultdict(set), set()
        o_bo = [(r, c, x) for r in t.hang for c, x in t.o[r].items() if t.bo(r, c) and (r, c) not in t.o_phu
                and not any(a <= c <= b for a, b in t.phu.get(r, ()))] if t.vung_bo else []
        ngay_h, ngay_c = {r for r, _, x in o_bo if _co_ngay(x)}, {c for _, c, x in o_bo if _co_ngay(x)}
        o_bo = [(r, c) for r, c, x in o_bo if la_so(x) and not _co_ngay(x)]
        for r, c in o_bo:
            if r in ngay_h or c in ngay_c:
                so[r].add(c)
        for r in t.hang:
            kh = t.phu.get(r, ())
            for c, x in t.o[r].items():
                if (r, c) in t.o_phu or any(a <= c <= b for a, b in kh):
                    continue
                if t.bo(r, c):
                    if not la_so(x) or not (c in self.cot_lay(t) or self._giong_bang(t, r, c)):
                        continue
                elif not la_so(x):
                    chu.add((r, c))
                    continue
                so[r].add(c)
        return {r: cs for r, cs in so.items() if cs}, chu, o_bo

    def cot_lay(self, t: _Trang) -> set[int]:
        return getattr(t, "cot_lay", set())

    def _giong_bang(self, t: _Trang, r: int, c: int) -> bool:
        """Ô nằm dưới 01 hàng tiêu đề trùng ít nhất 02 tên cột, và quá nửa số tên, với phần đang lấy (trang tháng khác bị xếp vào vùng bỏ)."""
        if not hasattr(t, "td_giong"):
            t.td_giong = []
            for h in t.hang:
                co = {bo_dau(x[0]) for x in t.o[h].values() if x[1] == "chu"}
                if any(len(co & td) >= 2 and 2 * len(co & td) >= len(td) for td in self.dau_de):
                    t.td_giong.append(h)
        return any(h < r for h in t.td_giong)

    def _loai(self, k: dict, i: int, t: _Trang) -> dict:
        """CH1: phần chưa rõ là số bán hay là loại khác. Mọi câu khác của phần chờ câu này; trả lời là loại khác thì không câu nào của phần còn phải hỏi."""
        chon, giu = (self.tl.get(f"CH1:{t.ten}:{i}:loai") or {}).get("chon"), (self.cau, self.bao, set(self.cho))
        self.cau, self.bao = {}, []
        kq = (kh := _Khoi(self, k, i, t)).chay()
        self.cau, self.bao, self.cho = giu
        kq["dong"] = [kh.dong_ra(z, d) for z, d in kh.dong.items()]
        khuon = _LOAI_CH1.get(chon, chon)
        if khuon in cachtach.KHUON_KHAC or khuon in cachtach.KHUON:
            if khuon in cachtach.KHUON:
                self.ghi_bao("chua-mo", t, khuon=khuon, so_dong=len(kh.dl))
            return kq | {"khuon": khuon, "dong": [], "so_dong": len(kh.dl)}
        khac = [m for m, x in _LOAI_CH1.items() if x == k["con_hop"]] or [k["con_hop"]]
        self.hoi("CH1", t, f"{i}:loai", [(r, g) for r in kh.dl for g in kh.nhom], [chu_cot(c) for c, _, g in (*kh.doc_cot, *((c, 0, None) for c in kh.cot_la)) if g in (None, kh.nhom[0])],
                 ["chiso_shop", *khac, "giu_goc"], con_hop=k["con_hop"])
        return kq

    def _xong(self) -> dict:
        """Xếp câu hỏi theo thứ tự ưu tiên, mỗi hàng chỉ vào 01 câu về hàng; dòng còn câu hỏi thì chưa nhận."""
        ra, da, sau = [], set(), set()
        self.cho.update(k for k, v in self.td.items() if v.get("cho"))
        chua_shop = set().union(*(q["dv"] for q in self.cau.values() if q["ma"] == "CH6" and q.get("truong") == "shop")) - self.cho
        for q in sorted(self.cau.values(), key=lambda q: THU_TU.index(q["ma"])):
            if q["ma"] in ("CH3", "CH14") and q["dv"] & chua_shop and self._nho_shop(q):          # loại tiền, đơn vị nhớ theo shop: hỏi shop của dòng trống trước, rõ shop rồi mới biết có phải hỏi không
                sau |= q["dv"]
                continue
            if q["ma"] in THEO_HANG:
                q["dv"] -= da | self.cho
                if not q["dv"]:
                    continue
            elif q["dv"] and q["dv"] <= self.cho:
                continue
            da |= q["dv"]
            hang = sorted({x[1] for x in q["dv"]})
            cot = sorted(q["cot"], key=lambda c: (len(c), c))
            nhom = [[r, g] for _, r, g in q["dv"]] if any(g is not None for *_, g in q["dv"]) else None       # bảng ngang: 01 hàng có số của nhiều nhóm cột
            goc = self.goc.get(q["id"][len(f"{q['ma']}:{q['trang']}:"):].partition(":")[0])           # hàng dưới bảng: số thứ tự của bảng phía trên
            tep = q.get("hang_tep") or hang
            ra.append({k: v for k, v in q.items() if k != "dv"} | ({"goc": goc} if goc else {}) | {"hang": hang, "so_dong": len(q["dv"]), "cot": cot, "nhom": nhom and sorted(nhom, key=str)}
                      | self._mau_cau(q, tep, cot))
        da |= sau
        for k in self.khoi:
            k["hoi_dong"] = [d for d in k["dong"] if (x := (k["trang"], d["hang"], d["nhom"])) in da and x not in self.cho]
            k["cho_dong"] = [d for d in k["dong"] if (k["trang"], d["hang"], d["nhom"]) in self.cho]
            k["dong"] = [d for d in k["dong"] if (x := (k["trang"], d["hang"], d["nhom"])) not in da and x not in self.cho]
        return {"khoi": self.khoi, "cau": ra, "bao": self.bao, "cot_vao": self.cot_vao, "cho": sorted(self.cho, key=str), "o_tep": self.o_tep, "cho_cua": {i: tudogop.gon(x) for i, x in self.cho_cua.items() if x},
                "chua_doc": self.chua_doc, "ghi_duoc": not ra and not self.chua_doc, "dau": self.dau, "chu_ngoai": self.chu_ngoai}


    def _nho_shop(self, q: dict) -> bool:
        phan, _, cot = q["id"][len(q["trang"]) + len(q["ma"]) + 2:].partition(":")
        khoa = [f"{q['trang']}:{phan}", phan, *([self.goc[phan]] if phan in self.goc else ())]
        return any(x.get("shop") and (x.get("dv_chu") or "") == (q.get("dv_chu") or "") for i in khoa for x in [self.tl.get(f"nho:{q['ma']}:{i}" + (f":{cot}" if cot else "")) or {}])

    def _mau_cau(self, q: dict, hang: list[int], cot: list[str]) -> dict:
        """Ô mẫu, hàng mẫu nguyên chữ trong tệp để người nạp nhìn; phần có số bị bỏ ngoài thì thêm tổng cột số đầu tiên."""
        t = self.trang[q["trang"]]
        cs = [cachtach._so_cot(c) for c in cot]
        o = [(r, c, x[0]) for r in hang for c in cs if (x := t.o.get(r, {}).get(c))]
        if q.get("ly") == "doi":
            ro, mo_ho = [x for x in o if _chung_minh(q["ma"], x[2])], [x for x in o if not _chung_minh(q["ma"], x[2])]
            o = [*ro[:1], *mo_ho[:1], *ro[1:], *mo_ho[1:]]
        ra = {"mau_o": o[:LOI_TOIDA if q["ma"] == "CH12" else 3], "so_o_loi": len(o),
              "hang_mau": [[r, [x[0] for _, x in sorted(t.o[r].items())][:30], [chu_cot(c) for c in sorted(t.o[r])][:30]] for r in hang if t.o.get(r)][:3]}
        if q["ma"] == "CH2" and "quan_he" not in q:
            kem = [cachtach._so_cot(c) for c in q.get("cot_kem") or ()]
            cot_mau = [*(c for c in kem if c not in cs), *cs]
            ra["mau_cot"] = [[r, [x[0] if (x := t.o[r].get(c)) else None for c in cot_mau], [chu_cot(c) for c in cot_mau]] for r in [r for r in hang if any(c in t.o.get(r, {}) for c in cs)][:3]]
        if q["ma"] == "CH7":
            for c in [cachtach._so_cot(q["cot_tien"])] if q.get("cot_tien") else cs:
                b = CotSo([x for r in hang if (x := t.o[r].get(c))])
                so = [n for r in hang if (x := t.o[r].get(c)) and (v := b.doc(x))[1] is None and (n := v[0]) is not None]
                if so:
                    ra["tong"] = [chu_cot(c), str(sum(so))]
                    break
        return ra


def _chung_minh(ma: str, chu: str) -> bool:
    """Ô tự nó cho biết dấu số (CH4) hoặc thứ tự ngày, tháng (CH5) của tệp: câu "lần trước …, tệp này …" nêu ô này, bảng mẫu xếp ô này lên đầu (QĐ1036)."""
    if ma == "CH5":
        g = docgia._tach_ngay(chu.strip())
        return bool(g) and g[0] == "hai" and max(g[1:3]) > 12
    try:
        return bool((g := docgia._go(chu)) and (x := docgia._ro(g[0])) and x[1])
    except ValueError:
        return False


class _Khoi:
    """01 phần của tệp có khuôn đích."""

    def __init__(self, ap: _Ap, k: dict, i: int, t: _Trang, canh: int | None = None):
        self.ap, self.k, self.i, self.t = ap, (k := _doi_ky(k)), i, t
        self.khuon = k["khuon_dich"]
        self.tieu = sorted(set(k.get("hang_tieu_de") or ()))
        self.r1, self.r2 = k["hang_dau"], k.get("hang_cuoi") or t.hang[-1]
        if not k.get("_ngoai") and self.r2 >= ap.da_xem.get(t.t["ten"], 1 << 30):   # AI chỉ xem phần đầu tệp dài: bảng tới hàng cuối AI thấy là tới hết trang
            self.r2 = t.hang[-1]
        self.r2 = t.cuoi_bang(k, self.r1, self.r2)
        self.lap, self.nhan = k.get("nhom_lap") or {}, k.get("truong_theo_nhan") or {}
        self.bo_: dict[int, str] = {}
        self.ma = f"{i}"
        self.ve = _Ve(ap.canh.get(i, canh))

    def cot_i(self, c: str) -> int:
        return cachtach._so_cot(c)

    def _go(self, r: int, g=None) -> dict:
        """Việc người nạp gõ cho dòng này."""
        return self.ap.td.get((self.t.ten, *self.ve.get((r, g)))) or {}

    def dong_ra(self, z: tuple, d: dict) -> dict:
        return {"hang": z[0], "nhom": self.ve.canh if z[1] is None else z[1], **d}

    def _tra_cot(self, ma: str, khoa: str) -> dict:
        """Câu trả lời về đơn vị, loại tiền. Hàng dưới bảng đọc theo đúng các cột của bảng ngay phía trên thì theo câu người nạp đã trả lời cho bảng đó, không hỏi
        lại; câu máy tự trả lời theo từng shop thì không theo: hàng đó có thể của shop khác."""
        rieng = f"{self.ma}{khoa}"
        if "_goc" not in self.k or f"{ma}:{self.t.ten}:{rieng}" in self.ap.tl:
            return self.ap.tra(ma, self.t, rieng)
        x = self.ap.tra(ma, self.t, f"{self.k['_goc']}{khoa}")
        return {} if x.get("nho") or f"giu:{ma}:{self.t.ten}:{self.k['_goc']}{khoa}" in self.ap.tl or ma == "CH3" and x.get("boi") == "ai" else x

    def _phai_hoi(self, khoa: str) -> list | None:
        phai = self.ap.phai_hoi
        return phai.get(f"CH14:{self.t.ten}:{self.ma}:{khoa}") or ("_goc" in self.k and phai.get(f"CH14:{self.t.ten}:{self.k['_goc']}:{khoa}")) or None

    def dc(self, r: int, c: int) -> str:
        return f"{chu_cot(c)}{r}"

    # ---- vùng phủ, hàng ngữ cảnh đứng trước hàng dữ liệu đầu
    def so_mau(self, dau: int, cuoi: int) -> dict | None:
        """Phần không ghi mà chỉ vài hàng (hàng ví dụ, dòng tổng rời): tên và chữ gốc của cột tiền đầu tiên, để người nạp thấy số nào không ghi (QĐ935 điểm 2)."""
        cot = next((self.cot_i(c["cot"]) for c in self.k.get("cot") or () if c.get("kieu") == "tien"), None)
        hang = self.t.trong_khoang(dau, cuoi)
        chu = [x for r in hang if la_so(self.t.o[r].get(cot, ("", ""))) and (x := self.t.chu(r, cot))] if cot is not None and len(hang) <= 3 else []
        return {"cot": self._tieu_cot(cot) or None, "chu": chu} if chu else None

    def phu(self) -> None:
        k, t = self.k, self.t
        for q in k.get("hang_ngucanh") or ():
            q["_chu"] = [bo_dau(self.ap.that(x)) for x in q.get("gia_tri") or ()]
        tren = max((r for r in self.tieu if r < self.r1), default=0)
        for r in reversed(t.trong_khoang(tren + 1, self.r1 - 1)):
            if t.phu.get(r) or not any(self._khop(r, q) for q in k.get("hang_ngucanh") or ()):
                break
            self.r1 = r
        self.c1, self.c2 = (self.cot_i(k["cot_dau"]), self.cot_i(k["cot_cuoi"])) if "cot_dau" in k else (0, 1 << 20)
        self.hang = [r for r in t.trong_khoang(self.r1, self.r2) if r not in self.tieu and (self.ve.canh is None or any(self.c1 <= c <= self.c2 for c in t.o[r]))]
        for r in (*self.tieu, *self.hang):
            t.phu[r].append((self.c1, self.c2))
        for q in (k.get("tien_ma") or {}, *(k.get("co_dinh_o") or ()), *(k.get("cot") or ()), *(self.lap.get("cot") or ()), *(self.nhan.get("nhan") or ())):
            for o in (q.get("o"), q.get("he_so_o")):
                self._phu_o(o)
        for o in k.get("nam_thang_o") or ():
            self._phu_o(o)

    def _o(self, o: str) -> tuple[_Trang, tuple]:
        ten, dc = _tach_o(o)
        return (self.ap.lay_trang(ten) if ten else self.t), _vung(dc)

    def _phu_o(self, o) -> None:
        if o and o != "ten_sheet":
            t, v = self._o(o)
            if v[2] - v[0] < 1000:
                t.o_phu.update(t.cac_o(v))

    def chu_o(self, o: str) -> str:
        """Chữ ở chỗ AI chỉ: tên trang tính, 01 ô, cả cột hoặc vùng (tối đa 200 ô)."""
        if o == "ten_sheet":
            return self.t.ten
        t, v = self._o(o)
        ra = []
        for r, c in t.cac_o(v):
            ra.append(t.chu(r, c))
            if len(ra) >= 200:
                break
        return " | ".join(ra)

    # ---- phân loại hàng
    def _khop(self, r: int, q: dict) -> bool:
        c = self.cot_i(q["cot"])
        x, p = self.t.o.get(r, {}).get(c), q["phep"]
        if p == "trong":
            return x is None
        if p == "co_gia_tri":
            return x is not None
        if x is None:
            return False
        if p == "la_so":
            return la_so(x)
        if p == "la_ngay":
            return _co_ngay(x)
        if "_chu" not in q:
            q["_chu"] = [bo_dau(self.ap.that(y)) for y in q.get("gia_tri") or ()]
        s = bo_dau(x[0])
        return any(y and (s.startswith(y) if p == "bat_dau" else y in s if p == "chua" else s == y) for y in q["_chu"])

    def _la_shop(self, r: int, q: dict) -> bool:
        """Điều kiện trúng vào ô ghi đúng tên 01 shop đã khai ("Tổng Kho …"): là hàng số liệu, không phải hàng tổng."""
        c = self.cot_i(q["cot"])
        return c in self.cot_shop and bo_dau(self.t.chu(r, c)) in self.ap.shop_biet

    def _nhan(self, r: int) -> str:
        """Chữ đầu tiên của hàng, bỏ chữ số, ngày: để ghép các hàng tổng cùng bậc ("Tổng tuần 1", "Tổng tuần 2")."""
        s = next((x[0] for c, x in sorted(self.t.o[r].items()) if self.c1 <= c <= self.c2 and x[1] == "chu" and not la_so(x)), "")
        return " ".join(re.sub(r"[\d/.\-:()]+", " ", bo_dau(s)).split())

    def _co_khoa(self, r: int) -> tuple[bool, bool, bool]:
        """(hàng có thể là số liệu của 01 shop: ô shop có chữ, hoặc bảng không có cột shop mà ô ngày đọc được; đủ mọi cột shop, ngày; có ít nhất 01)."""
        co = {}
        for c, d, _ in self.doc_cot:
            if d["truong"] in ("shop", "ngay"):
                x = self.t.o[r].get(c)
                co[d["truong"]] = x is not None and x[1] != "loi" and (
                    d["truong"] == "shop" and not la_so_don(x) or _co_ngay(x) or "loai_ky" in d and docgia.tach_ky(x[0], d["loai_ky"]) is not None)
        return co.get("shop", co.get("ngay", False)), bool(co) and all(co.values()), any(co.values())

    def _phan_loai(self) -> None:
        k = self.k
        ngu, tong, bo, giu = ([dict(q) for q in k.get(x) or ()] for x in ("hang_ngucanh", "hang_tong", "bo_hang", "giu_hang"))
        self._keo_tong(tong)
        self.loai: dict[int, tuple] = {}
        xet: dict[int, tuple] = {}
        for r in self.hang:
            if q := next((q for q in ngu if self._khop(r, q)), None):
                self.loai[r] = ("ngucanh", q)
            elif (n := next((n for n, q in enumerate(tong) if self._khop(r, q) and not self._la_shop(r, q)), None)) is not None:
                self.loai[r] = ("tong", (n, tong[n], False))
                if self._co_khoa(r)[0]:
                    xet[r] = n, tong[n]
            elif q := next((q for q in bo if self._khop(r, q) and not self._la_shop(r, q)), None) or next((q for q in giu if not self._khop(r, q)), None):
                self.loai[r] = ("bo", q)
                xet[r] = -1, {}
            else:
                self.loai[r] = ("dulieu", None)
        self._xet_tong({r: x for r, x in xet.items() if self._co_so(r)})
        self._tong_ngay()

    def _chu_tong(self, r: int) -> str | None:
        """Hàng có ô chữ (không phải ô shop) ghi đúng chữ tổng → "dung"; chỉ mở đầu bằng chữ tổng ("Tổng kho Mai") → "dau"."""
        o = [" ".join(re.sub(r"[\d/.\-:()]+", " ", bo_dau(x[0])).split()) for c, x in self.t.o[r].items() if self.c1 <= c <= self.c2 and c not in self.cot_shop and x[1] == "chu"]
        return "dung" if any(x in _TONG_DUNG for x in o) else "dau" if any(x.startswith(_TONG_DAU) for x in o) else None

    def _duoc_bo(self, r: int, so_hang: int, tien_khop: bool) -> bool:
        """Luật chung (QĐ919): hàng chỉ được bỏ như hàng tổng mà không hỏi khi mọi số đã khớp tổng các hàng khác VÀ có 01 trong 02 căn cứ: (1) hàng tự ghi là tổng; (2) hàng
        không ghi shop, không ghi ngày, có số tiền, và là tổng của từ 02 hàng khác 0. Còn lại đều hỏi. `so_hang` = số hàng khác 0 được cộng, `tien_khop` = có số tiền khác 0 khớp."""
        if self._chu_tong(r) or any(self._ten_tong(r, c) for c in self.cot_shop):
            return True
        return tien_khop and so_hang >= 2 and not self._co_khoa(r)[2]

    def _ten_tong(self, r: int, c: int) -> bool:
        """Ô shop ghi đúng chữ tổng, kèm hay không kèm loại tiền, tên kỳ, tên 01 shop ở hàng khác ("Tổng MYR", "Tổng tháng 12", "Tổng Shop A"); "Tổng kho Mai" thì không."""
        gon = lambda s: " ".join(re.sub(r"[\d/.\-:()]+", " ", bo_dau(s or "")).split())
        x = " ".join(w for w in gon(self.t.chu(r, c)).split() if w not in _TU_KY and not tien_trong(w.upper()))
        dau = next((y for y in sorted(_TONG_DUNG, key=len, reverse=True) if x == y or x.startswith(y + " ")), None)
        return dau is not None and (x == dau or any(gon(self.t.chu(y, c)) == x[len(dau) + 1:] for y in self.hang if y != r))

    def _tong_ngay(self) -> None:
        """Bảng nhiều hàng 01 ngày (Video, Live, Tổng): hàng mang chữ tổng mà mọi số bằng tổng các hàng cùng shop, cùng ngày, tính cả làm tròn, là hàng tổng của
        ngày đó, không cộng và không hỏi: `tong_ngay` = [(hàng, [(chỉ số, số trong tệp, số máy cộng)], các hàng con)]. Số lệch thì để lại, ghi vào `nhan_tong`
        cho bước xét trùng."""
        self.nhan_tong, self.tong_ngay, self.shop_tep = {}, [], []
        khoa = [c for c, d, _ in self.doc_cot if d["truong"] in ("shop", "ngay")]
        cot = [(c, d) for c, d, _ in self.doc_cot if d["kieu"] in ("tien", "so") and d["truong"] not in KHONG_CONG]
        if self.nhan or self.lap or not khoa or not cot:
            return
        nhom = defaultdict(list)
        for r in self.hang:
            if self.loai[r][0] == "dulieu" and all(self.t.chu(r, c).strip() for c in khoa):
                nhom[tuple(self.t.chu(r, c).strip() for c in khoa)].append(r)
        co = []
        for ds in nhom.values():
            chu = {r: x for r in ds if (x := self._chu_tong(r))} if len(ds) > 1 else {}
            if len(chu) == 1:
                (r, x), = chu.items()
                self.nhan_tong[r] = x
                co.append((r, [y for y in ds if y != r]))
        if not co:
            return
        so = {}
        for c, d in cot:
            doc = docgia.CotSo([x for r in self.hang if (x := self.t.o[r].get(c))], d["truong"] in NGUYEN)
            for r in {y for r, ds in co for y in (r, *ds)}:
                n, ly, _ = doc.doc(x) if (x := self.t.o[r].get(c)) else (None, None, 1)
                so[r, c] = None if ly else n
        mu = lambda v: Decimal(v).normalize().as_tuple().exponent
        don_vi = {}
        for c, d in cot:
            lon, con = [mu(so[r, c]) for r, _ in co if so[r, c]], [mu(so[y, c]) for _, ds in co for y in ds if so[y, c]]
            don_vi[c] = (Decimal(1).scaleb(max(sorted(set(lon)), key=lon.count)), Decimal(1).scaleb(min(con))) if lon and con and d["truong"] not in NGUYEN else (Decimal(0),) * 2
        for r, ds in co:
            cap = [(d["truong"], Decimal(so[r, c]), sum(Decimal(so[y, c] or 0) for y in ds), max(CO, min((don_vi[c][0] + len(ds) * don_vi[c][1]) / 2, abs(Decimal(so[r, c])) / 100)))
                   for c, d in cot if so[r, c] is not None]
            if any(a for _, a, _, _ in cap) and all(abs(a - b) <= cho for _, a, b, cho in cap):
                self.loai[r] = ("tong", (-3, {}, True))
                self.tong_ngay.append((r, [(f, str(a), str(b)) for f, a, b, _ in cap], ds))
                del self.nhan_tong[r]

    def _keo_tong(self, tong: list[dict]) -> None:
        """AI cho bảng dừng ngay trên hàng nó khai là hàng tổng: lấy thêm hàng đó để so tổng. Số không khớp thì `_tong` trả hàng về ngoài bảng."""
        t, self.keo = self.t, set()
        khac = [(min([k["hang_dau"], *(k.get("hang_tieu_de") or ())]), k.get("hang_cuoi") or t.hang[-1]) for k in self.ap.ct["khoi"]
                if k is not self.k and self.ap.lay_trang(k["sheet"]) is t]
        for r in t.trong_khoang(self.r2 + 1, t.hang[-1]):
            if any(a <= r <= b for a, b in khac) or not any(q["phep"] in cachtach.PHEP_CAN_CHU and self._khop(r, q) and not self._la_shop(r, q) for q in tong) \
                    or not self._co_so(r) or self._co_khoa(r)[2]:
                break
            self.keo.add(r)
            self.hang.append(r)
            t.phu[r].append((self.c1, self.c2))

    def _xet_tong(self, xet: dict[int, tuple]) -> None:
        """Hàng có số bị điều kiện bỏ hàng loại, hoặc bị khai là hàng tổng mà ô shop có chữ: là hàng tổng khi mọi số bằng đúng số máy cộng, từ 02 hàng trở lên
        khi hàng có ghi ngày hoặc shop. Còn lại có thể là số liệu ("Công ty Lan", "Tổng kho Mai"): đưa vào câu hỏi CH7, người nạp bảo ghi thì thành hàng số liệu."""
        if not xet:
            return
        cot = [] if self.nhan else [(c, d) for c, d, _ in self.doc_cot if d["kieu"] in ("tien", "so") and d["truong"] not in KHONG_CONG]
        doc = {c: docgia.CotSo([x for r in self.hang if (x := self.t.o[r].get(c))], d["truong"] in NGUYEN) for c, d in cot}

        def so(r, c):
            x = self.t.o[r].get(c)
            n, ly, _ = doc[c].doc(x) if x else (None, None, 1)
            return None if ly else n
        ds, la_tong = [r for r in self.hang if self.loai[r][0] == "dulieu" or r in xet] if cot else [], set()
        gt = {r: [so(r, c) for c, _ in cot] for r in ds}
        moc = [bisect_left(ds, y) for y in self.hang if self.loai[y][0] in ("tong", "bo")]
        cong = _Cong(len(ds), len(cot) + 2)      # cột đầu: số hàng; cột cuối: số hàng khác 0
        cua = {r: [1, *(n or 0 for n in v), int(any(v))] for r, v in gt.items()}
        la_tien = [d["kieu"] == "tien" for _, d in cot]
        for i, r in enumerate(ds):
            if r not in xet:
                cong.them(i, cua[r])
        for them in (False, True):       # lần sau: tổng gồm cả các hàng còn đang nghi
            if them:
                for i, r in enumerate(ds):
                    if r in xet and r not in la_tong:
                        cong.them(i, cua[r])
            for i, r in enumerate(ds):
                if r not in xet or r in la_tong:
                    continue
                _, du, mot = self._co_khoa(r)
                co = [(j, n) for j, n in enumerate(gt[r], 1) if n is not None]
                if not co or du and not any(n for _, n in co):
                    continue
                j = bisect_left(moc, i)
                dau, toi, sau = cong.den(0), cong.den(i), cong.den(i + 1)
                cuoi = cong.den(len(ds))
                khoang = [(cong.den(a), toi) for a in {0, *moc[max(0, j - MOC_GAN):j]} if a < i]
                khoang += [(sau, cong.den(b)) for b in {len(ds), *moc[j:j + MOC_GAN]} if b > i]
                khoang.append((dau, [x - y + z for x, y, z in zip(cuoi, sau, toi)]))
                tien = not any(la_tien) or any(n and la_tien[j - 1] for j, n in co)
                if any(b[0] > a[0] and all(abs(n - b[j] + a[j]) <= CO for j, n in co) and (not any(n for _, n in co) and b[0] - a[0] > mot or self._duoc_bo(r, b[-1] - a[-1], tien)) for a, b in khoang):
                    la_tong.add(r)
                    if them:
                        cong.them(i, cua[r], -1)
        self._xet_tong_tien(xet, la_tong, ds, gt, la_tien, moc)
        ghi = self.ap.tra("CH7", self.t, f"{self.ma}:bo").get("chon") == "ghi"
        for r, (n, q) in xet.items():
            self.loai[r] = ("tong", (n, q, True)) if r in la_tong else ("dulieu", None) if ghi or self._go(r).get("lay") else ("bo", q)

    def _xet_tong_tien(self, xet: dict, la_tong: set, ds: list, gt: dict, la_tien: list, moc: list) -> None:
        """Như `_xet_tong`, khi các hàng có từ 02 loại tiền: hàng tổng chỉ gồm các hàng cùng loại tiền (QĐ50)."""
        con = [i for i, r in enumerate(ds) if r in xet and r not in la_tong]
        if not con or self.lap or not any(la_tien):
            return
        lay = self._tien_hang()
        ma = [None if r in xet else lay(r) for r in ds]
        loai = sorted({x for x in ma if x})
        if len(loai) < 2:
            return
        dem = lambda i, dung: [int(dung), *((n or 0) if dung else 0 for n in gt[ds[i]]), int(dung and any(gt[ds[i]]))]
        cong = {x: [[0] * (len(la_tien) + 2)] for x in (None, *loai)}
        for i, r in enumerate(ds):
            for x, ra in cong.items():
                ra.append([a + b for a, b in zip(ra[-1], dem(i, r not in xet and (x is None or ma[i] == x)))])
        for i in con:
            r, (n, _) = ds[i], xet[ds[i]]
            co = [(j, v) for j, v in enumerate(gt[r], 1) if v is not None]
            if not any(v for _, v in co):
                continue
            j = bisect_left(moc, i)
            khoang = [(a, i) for a in {0, *moc[max(0, j - MOC_GAN):j]} if a < i] + [(i + 1, b) for b in {len(ds), *moc[j:j + MOC_GAN]} if b > i + 1] + [(0, len(ds))]
            tien = any(v and la_tien[c - 1] for c, v in co)
            khop = lambda x, o: any(cong[x][b][0] > cong[x][a][0] and all(abs(v - cong[x][b][c] + cong[x][a][c]) <= CO for c, v in o) and self._duoc_bo(r, cong[x][b][-1] - cong[x][a][-1], tien) for a, b in khoang)
            ghi = self._tien_ghi(r)
            dem_ = [(c, v) for c, v in co if not la_tien[c - 1]]
            if len([x for x in ([ghi] if ghi in loai else () if ghi else loai) if khop(x, co)]) == 1 or self._nhan(r) in _TONG_DUNG and not ghi and any(v for _, v in dem_) and khop(None, dem_):
                la_tong.add(r)

    def _tien_cho(self) -> tuple[set, int | None]:
        """Chỗ AI chỉ là nơi ghi loại tiền → (loại tiền chung của khối, cột mà mỗi hàng đọc ô của chính hàng đó)."""
        t = self.t
        if o := (self.k.get("tien_ma") or {}).get("o"):
            t2, v = (t, None) if o == "ten_sheet" else self._o(o)
            if v and t2 is t and v[2] > v[0] and v[1] == v[3] and sum(r in self.loai for r in t.trong_khoang(v[0], v[2])) > 1:
                return set(), v[1]
            return tien_trong(self.chu_o(o)), None
        return set(), None

    @staticmethod
    def _ma_tien(s) -> set[str]:
        """Loại tiền ghi trong ô của cột loại tiền; mã 03 chữ mà máy chưa biết thì để nguyên mã."""
        return tien_trong(str(s)) or ({str(s).upper()} if re.fullmatch(r"[A-Za-z]{3}", str(s)) else set()) if s else set()

    def _tien_hang(self):
        """Hàm (hàng) → loại tiền của hàng số liệu trong bảng dọc; "" = hàng không có số tiền; None = chưa rõ. Cùng thứ tự với `_tien`, đọc được trước khi có `dong`."""
        t, (khoi, cot_tien) = self.t, self._tien_cho()
        cot = {f: [c for c, d, _ in self.doc_cot if (d["kieu"] == "tien" if f == "tien" else d["truong"] == f)] for f in ("tien", "tien_ma", "shop")}
        td = {c: tien_trong(self._tieu_cot(c)) for c in cot["tien"]}
        tl = self._tra_cot("CH3", "")

        def lay(r: int) -> str | None:
            o = [(c, x) for c in cot["tien"] if (x := t.o[r].get(c))]
            if not o:          # hàng không có số tiền: chỉ biết loại tiền khi cột loại tiền có ghi
                co = set().union(*(self._ma_tien(t.chu(r, c)) for c in cot["tien_ma"]))
                return next(iter(co)) if len(co) == 1 and co != {"?"} else ""
            if go := self._go(r).get("tien"):
                return go
            co = set().union(*(td[c] | (tien_trong(x[0]) if x[1] == "chu" else {y} if "tien" in t.t and (y := tien_o(t.t, r, c)) else set()) for c, x in o),
                             *(self._ma_tien(t.chu(r, c)) for c in cot["tien_ma"]), tien_trong(t.chu(r, cot_tien)) if cot_tien is not None else ())
            co = co or (khoi if cot_tien is None and not cot["tien_ma"] else set())
            if len(co) == 1 and co != {"?"}:
                return next(iter(co))
            if tl.get("chon") != "theo_shop":
                return tl.get("chon")
            x = (tl.get("them") or {}).get(" ".join(unicodedata.normalize("NFC", "".join(t.chu(r, c) or "" for c in cot["shop"][:1])).split()))
            return None if x == "de_cho" else x
        return lay

    def _tien_ghi(self, r: int) -> str | None:
        """Loại tiền ghi trong chính hàng tổng ("Tổng MYR", ô loại tiền, định dạng ô); không ghi hoặc ghi từ 02 loại thì None."""
        t, co = self.t, set()
        ma = {c for c, d, _ in self.doc_cot if d["truong"] == "tien_ma"}
        for c, x in t.o[r].items():
            if self.c1 <= c <= self.c2 or c in ma:
                co |= self._ma_tien(x[0]) if c in ma else tien_trong(x[0]) if x[1] == "chu" else {y} if "tien" in t.t and (y := tien_o(t.t, r, c)) else set()
        return next(iter(co)) if len(co) == 1 and co != {"?"} else None

    # ---- cột
    def _cot(self) -> None:
        """Danh sách chỗ đọc: (khóa, cột | None, định nghĩa, nhóm). Bảng ngang: mỗi nhóm cột 01 bộ."""
        k, ap, t = self.k, self.ap, self.t
        self.nhom = [None]
        if self.lap:
            dau, cuoi, buoc = self.cot_i(self.lap["cot_dau"]), self.cot_i(self.lap["cot_cuoi"]), self.lap["buoc"]
            if ap.tra("CH7", t, f"{self.ma}:cot").get("chon") == "ghi" and (sau := self._nhom_sau()):     # các nhóm cột bên phải cũng là số liệu
                cuoi = sau[-1][0] + buoc - 1
                self.lap = {**self.lap, "cot_cuoi": chu_cot(cuoi)}
                if cuoi > self.c2:
                    for r in (*self.tieu, *self.hang):
                        t.phu[r].remove((self.c1, self.c2))
                        t.phu[r].append((self.c1, cuoi))
                    self.c2 = cuoi
            self.nhom = list(range(dau, cuoi + 1, buoc))
        self.doc_cot = []
        for d in k.get("cot") or ():
            self.doc_cot.append((self.cot_i(d["cot"]), dict(d), None))
        if not self.nhan:
            for d in self.lap.get("cot") or ():
                self.doc_cot += [(g + d.get("lech", 0), dict(d), g) for g in self.nhom]
        self.ai_hoi = {c for c, d, _ in self.doc_cot if d["truong"] == CHUA_BIET}         # AI đã đọc cả tệp mà không thấy chữ nào nói là số gì
        self._cot_quen()
        self.cot_cho: list[tuple] = []       # (khóa câu, cột, định nghĩa, nhóm): cột người nạp để chờ, số khác cùng dòng vẫn ghi (QĐ956)
        # người nạp chọn lại cột là số gì
        for c, d, g in self.doc_cot:       # bảng ngang: trả lời ở 01 nhóm cột là cho cột cùng vị trí ở mọi nhóm
            khoa = [f"{self.ma}:{chu_cot(c if y is None else c - g + y)}" for y in (self.nhom if g is not None else [None])]
            khoa_cho = [*khoa, *(f"{self.ma}:qh{n}" for n, q in enumerate(k.get("quan_he") or (), 1) if self.cot_i(q["ket"]) == (c if g is None else c - g + self.nhom[0]))]
            if i := next((x for x in khoa_cho if ap.cho_cau("CH2", t, x)), None):
                self.cot_cho.append((i, c, d, g))
                continue
            tl = next((x for y in khoa if (x := ap.tra("CH2", t, y)).get("chon")), {})
            moi = tl.get("chon")
            if moi and tl.get("boi") == "ai":          # AI trả lời: loại quảng cáo vẫn chỉ lấy từ tên cột
                moi = loai_qc(moi, (self._tieu_hang(c) or [""])[-1])
            if moi and moi != "khong_dung":
                d["ro"], d["kieu"] = moi != QC[2], "tien" if moi in TIEN or la_qc(moi) else "so"
            d["truong"] = moi or loai_qc(d["truong"], (self._tieu_hang(c) or [""])[-1])
        cho = {c for _, c, *_ in self.cot_cho}
        self.doc_cot = [x for x in self.doc_cot if x[0] not in cho]
        self.cot_chua_ro = {c for c, d, _ in self.doc_cot if d["truong"] == CHUA_BIET}
        self.cot_la_tien = {c for c, d, _ in self.doc_cot if d["kieu"] == "tien"}
        self.cot_la = [c for c, d, g in self.doc_cot if d["truong"] == CHUA_BIET and g in (None, self.nhom[0])]          # bảng ngang: hỏi ở nhóm cột đầu, trả lời là cho mọi nhóm
        self.doc_cot = [x for x in self.doc_cot if x[1]["truong"] not in ("khong_dung", CHUA_BIET)]
        for g in self.nhom:
            self._ten_tam(d for _, d, y in sorted(self.doc_cot, key=lambda x: x[2] is not None) if y in (None, g))
        dem = defaultdict(set)
        for c, d, g in self.doc_cot:
            dem[d["truong"], g].add(c)
        self.trung_cot = {}
        for (f, g), cs in dem.items():     # nhiều cột cùng 01 trường: hỏi người nạp, bảng ngang hỏi ở nhóm cột đầu
            if len(cs) > 1:
                self.trung_cot.setdefault(f, (g, cs))
        for f, (g0, cs) in list(self.trung_cot.items()):     # 02 cột cùng 01 loại quảng cáo: chỉ ra cột đúng; số khác thì hỏi từng cột là số gì
            if f not in QC:
                continue
            if ap.cho_cau("CH2", t, i := self._ma_trung(cs)):
                self.cot_cho += [(i, *x) for x in self.doc_cot if x[1]["truong"] == f]
                self.doc_cot = [x for x in self.doc_cot if x[1]["truong"] != f]
                del self.trung_cot[f]
                continue
            giu = ap.tra("CH2", t, i).get("chon")
            if giu in {chu_cot(c) for c in cs}:
                lech = self.cot_i(giu) - (g0 or 0)
                self.doc_cot = [x for x in self.doc_cot if x[1]["truong"] != f or x[0] - (x[2] or 0) == lech]
                del self.trung_cot[f]
        for c, d, g in self.doc_cot:
            ap.cot_vao[f"{t.ten}!{chu_cot(c)}"] = d["truong"].partition("@")[0]
        self.cot_shop = {c for c, d, _ in self.doc_cot if d["truong"] == "shop"}
        self.nhan_ds, self.nhan_hoi, self.nhan_cho, self.nhan_bo = {}, {}, {}, []
        if self.nhan:
            self.cn = self.cot_i(self.nhan["cot_nhan"])
            self.cgt = self.cot_i(self.nhan["cot_gia_tri"]) if "cot_gia_tri" in self.nhan else None
        lay = {c for c, d, _ in self.doc_cot if d["kieu"] in SO}
        if self.nhan:
            lay |= {self.cgt} if self.cgt is not None else set(self.nhom)
        self.lay = lay
        t.cot_lay = getattr(t, "cot_lay", set()) | lay
        ap.dau_de += [td for r in self.tieu if len(td := {bo_dau(t.chu(r, c)) for c, _, _ in self.doc_cot} - {""}) >= 2]

    def _ten_chi_so(self) -> None:
        """Bảng ghi tên chỉ số ở 01 cột, mỗi chỉ số 01 hàng: tên nào là số gì. Tên có số mà cách tách không khai thì hỏi như cột chưa biết, để chờ thì chỉ số đó nằm
        lại; tên khai không dùng thì nêu tên. Cả bảng không tên nào là chỉ số thì tên khai không dùng cũng phải hỏi."""
        t, ap, khai = self.t, self.ap, {}
        for q in self.nhan["nhan"]:
            ten = ap.that(q["nhan"])
            khai[bo_dau(ten)] = q | {"truong": loai_qc(q["truong"], ten)}
        co: dict[str, tuple[str, list]] = {}          # tên → (chữ trong tệp, các hàng có số)
        for r in self.dl:
            if (ten := t.chu(r, self.cn)) and self._co_so(r):
                co.setdefault(bo_dau(ten), (ten, []))[1].append(r)
        self.nhan_ds, self.nhan_hoi, self.nhan_cho, self.nhan_bo, self.nhan_co = {}, {}, {}, [], set(co)
        tl = {x: self._tra_cot("CH2", f":nhãn {ten}") for x, (ten, _) in co.items()}
        that = any(q["truong"] != "khong_dung" and x in co for x, q in khai.items()) or any(y.get("chon") not in (None, "khong_dung") for y in tl.values())
        for x, (ten, hang) in co.items():
            f = tl[x].get("chon")
            if ap.cho_cau("CH2", t, f"{self.ma}:nhãn {ten}"):
                self.nhan_cho[x] = ten, hang
            elif f == "khong_dung" or not f and that and x in khai and khai[x]["truong"] == "khong_dung":
                self.nhan_bo.append(ten)
            elif f:
                f = loai_qc(f, ten) if tl[x].get("boi") == "ai" else f
                self.nhan_ds[x] = {"nhan": ten, "truong": f, "kieu": "tien" if f in TIEN or la_qc(f) else "so"}
            elif x in khai and khai[x]["truong"] != "khong_dung":
                self.nhan_ds[x] = khai[x]
            else:
                self.nhan_hoi[x] = ten, hang
        self._ten_tam(self.nhan_ds.values())
        t.nhan_la |= {(r, self.cn) for ds in (self.nhan_hoi, self.nhan_cho) for _, hang in ds.values() for r in hang}

    @staticmethod
    def _ten_tam(ds) -> None:
        """Nhiều cột quảng cáo chưa rõ loại trong 01 bảng: mỗi cột 01 tên riêng để giữ đủ số tới bước tự kiểm."""
        for n, d in enumerate((d for d in ds if d["truong"].partition("@")[0] == "qc_chung"), 1):
            d["truong"] = "qc_chung" if n == 1 else f"qc_chung@{n}"

    def _ma_trung(self, cs) -> str:
        return f"{self.ma}:{'+'.join(chu_cot(c) for c in sorted(cs))}"

    def _tieu_cot(self, c: int) -> str:
        return " / ".join(self._tieu_hang(c))

    def _tieu_hang(self, c: int) -> list[str]:
        """Tiêu đề của cột, từng hàng từ trên xuống; ô tiêu đề gộp ngang thì lấy ô đầu vùng gộp."""
        ra = []
        for r in self.tieu:
            s = self.t.chu(r, c)
            if not s:
                g = next((g for g in self.t.t.get("gop") or () if g[0] <= r <= g[2] and g[1] <= c <= g[3]), None)
                s = self.t.chu(g[0], g[1]) if g else ""
            if s:
                ra.append(s)
        return ra

    def _co_so(self, r: int) -> bool:
        h = self.t.o.get(r, {})
        return any(c in h and la_so(h[c]) for c in self.lay)

    def _khac_khong(self, r: int) -> bool:
        h = self.t.o.get(r, {})
        return any(c in h and la_so(h[c]) and (h[c][1] != "so" or docgia.so_excel(h[c][2] or h[c][0])) for c in self.lay)

    # ---- đơn vị nghìn, triệu
    def _don_vi(self) -> None:
        """Hỏi riêng từng cột tiền; chỉ nhân khi người nạp trả lời. Ô Excel đã tự chia khi hiện thì số trong ô đã đủ, không cho nhân. Trên bảng có ô
        "Đơn vị", "ĐVT" thì luôn hỏi, kể cả khi máy không đọc ra là nghìn hay triệu."""
        t, ap = self.t, self.ap
        self.he_so: dict = {}
        self.da_hoi: set = set()          # cột đã hỏi hoặc đã có câu trả lời về đơn vị
        self.dv: dict[str, list] = {}     # cột → [đơn vị đọc được, chữ ghi đơn vị]
        self.so_cho: list[tuple] = []     # câu người nạp để chờ mà chỉ các ô đó nằm lại, số khác cùng dòng vẫn ghi: (mã, khóa, các ô, các cột, tên cột hoặc None)
        ghi_chu = []
        chon_lai = self._tra_cot("CH14", ":aov").get("chon")
        dau = min((*self.tieu, self.r1))
        chung, co_o = 1, False
        for r in t.trong_khoang(max(1, dau - 15), self.r1 - 1):
            if r not in self.tieu and not t.phu.get(r):
                chu = sorted(t.o[r].items())
                for i, (_, x) in enumerate(chu):
                    if x[1] == "chu" and _CHU_DON_VI.search(bo_dau(x[0])):
                        co_o = True
                        ghi_chu.append(bo_dau(x[0]))
                        chung = max(chung, docgia.don_vi_trong(x[0], True))
                        if i + 1 < len(chu):       # ô ngay sau chữ "Đơn vị": là lời ghi đơn vị, không phải số liệu bị sót
                            chung = max(chung, docgia.don_vi_trong(f"({chu[i + 1][1][0]})", True))
                            t.o_phu.add((r, chu[i + 1][0]))
                            ghi_chu.append(bo_dau(chu[i + 1][1][0]))
        chung = max(chung, docgia.don_vi_trong(t.ten, True) if re.search(r"[(\[]", t.ten) else 1)
        ds = [(chu_cot(c), [c], d, self._tieu_cot(c)) for c, d, _ in self.doc_cot] + \
            [(f"nhãn {q['nhan']}", [self.cgt] if self.cgt is not None else self.nhom, q, f"{q['nhan']}") for q in self.nhan_ds.values()]
        da_bao = set()
        for khoa, cs, d, tieu in ds:
            if d["kieu"] != "tien":
                continue
            rieng = docgia.don_vi_trong(tieu)
            if "he_so_o" in d:
                rieng = max(rieng, docgia.don_vi_trong(self.chu_o(d["he_so_o"]), True))
            if rieng == 1 and (dv := docgia.don_vi_khong_dau(tieu)) != 1:       # chữ không dấu: AI đã khai, kể cả khai là 1, thì theo AI; AI không khai thì hỏi
                rieng = d.get("he_so", dv)
            nhan = None if "nhan" not in d else bo_dau(ap.that(d["nhan"]))
            hang = [r for r in self.dl if nhan is None or bo_dau(t.chu(r, self.cn)) == nhan]
            o = [(r, c) for r in hang for c in cs if c in t.o[r] and la_so(t.o[r][c])]
            du = [x for x in o if chia_o(t.t, *x)] if "chia" in t.t else []
            # Excel hiện số nhỏ hơn số trong ô: báo với mọi cột tiền (QĐ1030), số mẫu là ô đầu tiên khác 0; bảng ngang thì mỗi loại số báo 01 lần
            if d["truong"] not in da_bao and (mau := next(((so, x) for x in du if (so := CotSo(()).doc(t.o[x[0]][x[1]])[0])), None)):
                da_bao.add(d["truong"])
                ap.ghi_bao("chia", t, cot=[chu_cot(c) for c in cs], hang=[r for r, _ in du], vd=[str(mau[0]), chia_o(t.t, *mau[1]), le_o(t.t, *mau[1])])
            dv = rieng if rieng != 1 else chung
            if dv == 1:
                dv = d.get("he_so", 1)
            if dv == 1:
                dv = 1000 if co_o else 1
            chu = re.sub(r"\d+", "#", bo_dau(tieu)) if rieng != 1 else "ghi: " + " | ".join(ghi_chu) if co_o or chung != 1 else ""
            self.dv[khoa] = [int(dv), chu]
            if dv == 1:
                dv = chon_lai if chon_lai in (1000, 1_000_000) else (self._phai_hoi(khoa) or [1])[-1]
            if dv == 1:
                continue
            con = sorted(set(o) - set(du))
            if ap.td:                   # dòng người nạp đã gõ rõ đơn vị: không hỏi nữa
                con = [x for x in con if not all(self._dv_go(khoa, *y) for y in self._dv([x]))]
            x = ap.tl.get(f"giu:CH14:{t.ten}:{self.ma}:{khoa}") or {}
            giu = {(r, g): n for n, ds in x.get("ds", ()) for r, g in ds}          # dòng của shop đã nhớ đơn vị: theo điều đã nhớ, câu chỉ hỏi các shop còn lại
            if giu:
                con = [y for y in con if not all(t.ve.get(z, z) in giu for z in self._dv([y]))]
                self.he_so[khoa] = (Decimal(1), set(du), giu)
                self.da_hoi.add(khoa)
                self._bao_giu(x, o, khoa)
            if all(CotSo(()).doc(t.o[r][c])[0] == 0 for r, c in con):          # hết ô phải hỏi, hoặc các ô còn lại toàn số 0: đủ hay theo nghìn đều là 0 (QĐ935)
                continue
            self.da_hoi.add(khoa)
            tl = self._tra_cot("CH14", f":{khoa}").get("chon", chon_lai if rieng == chung == 1 and not co_o else None)
            if tl in (1, dv):
                self.he_so[khoa] = (Decimal(tl), set(du), giu)
            elif ap.cho_cau("CH14", t, f"{self.ma}:{khoa}"):
                self.so_cho.append(("CH14", khoa, set(con), cs, d.get("nhan") or tieu))
            else:
                ap.hoi("CH14", t, f"{self.ma}:{khoa}", self._dv(con), [chu_cot(c) for c in cs], (1, dv), dv_chu=chu)

    def _dv_go(self, khoa: str, r: int, g) -> list | None:
        """[đơn vị, cách] người nạp gõ cho cột `khoa` ở 01 dòng; chưa nói tới thì None."""
        return tudogop.don_vi(tudogop.ds_don_vi(self._go(r, g)), khoa)

    def _nhan_hang(self) -> list:
        """Bảng mỗi chỉ số 01 hàng: [[hàng đầu, nhóm, các hàng khác của dòng đó, kể cả hàng có ô trống]]."""
        ra = defaultdict(set)
        if self.nhan:
            for (r, g), z in self.t.ve.items():
                if z in self.dong and r != z[0] and self.hang[0] <= r <= self.hang[-1]:
                    ra[z].add(r)
            for (r0, g, _), (r, _) in self.nhan_o.items():
                ra[r0, g].add(r)
        return [[r, self.ve.canh if g is None else g, sorted(ds)] for (r, g), ds in sorted(ra.items(), key=str)]

    def _khoa_dv(self, f: str, o: tuple) -> str:
        return self.nhan_dv.get(f) or chu_cot(o[1])

    @property
    def nhan_dv(self) -> dict[str, str]:
        """Bảng ghi tên chỉ số theo hàng: {số: khóa câu đơn vị của tên đó}."""
        ra = {q["truong"]: f"nhãn {q['nhan']}" for q in self.nhan_ds.values()} if self.nhan else {}
        return {f.partition("@")[0]: x for f, x in ra.items()} | ra

    def _bao_giu(self, x: dict, o: list, khoa: str) -> None:
        """Dòng nhân theo đơn vị đã nhớ của riêng shop đó: màn phải nêu, kèm 01 số ví dụ (QĐ935); mỗi bảng báo 01 lần, ở cột tiền đầu."""
        if any(q["ma"] == "don-vi-go" and q.get("giu") == self.ma and q["trang"] == self.t.ten for q in self.ap.bao):
            return
        for n, ds in x["ds"]:
            hang = {(r, g) for r, g in ds if not self._dv_go(khoa, r, g)}          # dòng người nạp gõ đơn vị khác thì theo câu gõ
            v = next((v for r, c in o if self.t.ve.get(z := self._dv([(r, c)])[0], z) in hang and (v := CotSo(()).doc(self.t.o[r][c])[0])), None)
            if n != 1 and v is not None:
                ten = [y for y, m in x["ten"].items() if m == n]
                self.ap.ghi_bao("don-vi-go", self.t, so_dong=len(hang), he_so=n, mau=[format(z.normalize(), "f") for z in (v, v * n)], giu=self.ma, ten=ten[0] if len(ten) == 1 else None)

    def _dv(self, o) -> list[tuple]:
        """Các ô → đơn vị nhận / chờ (hàng, nhóm cột)."""
        ra = set()
        for r, c in o:
            g = None
            if self.lap:
                a = self.nhom[0]
                g = a + (c - a) // self.lap["buoc"] * self.lap["buoc"] if a <= c <= self.nhom[-1] + self.lap["buoc"] - 1 else "*"
            ra |= {(r, y) for y in self.nhom} if g == "*" else {(r, g)}
        return list(ra)

    # ---- áp
    def chay(self) -> dict:
        k, t, ap = self.k, self.t, self.ap
        self.ve.clear()
        t.ve = self.ve          # mỗi bảng 01 bản riêng: hàng gộp theo tên chỉ số của bảng này không áp cho bảng bên cạnh
        self.phu()
        self._cot()
        self._phan_loai()
        bao, self.vong, self.o_go = len(ap.bao), 1, []
        while True:
            self.tong_ghi: set[int] = set()
            self._doc_so()
            if not self.tong_ghi:
                break
            del ap.bao[bao:]              # hàng AI coi là hàng tổng mà người nạp bảo là số liệu: đọc lại, có thêm các hàng đó
            for r in self.tong_ghi:
                self.loai[r] = ("dulieu", None)
            self.vong += 1                # thêm hàng thì hàng tổng khác có thể lệch theo: đó là câu mới, không lấy câu trả lời này
        if ap.td:
            self._shop_go()
            self._don_vi_go()
            self._so_go()
            self._cho_go()
        self._loi_o()
        self._doi_dau("CH4")
        if self.so_cho:
            self._so_nam_lai()
        self._doi_dau("CH5")
        self._trong()
        self._quan_he()
        self._tien()
        self.ap.o_tep += [[t.ten, r, chu_cot(c), cu, self.dong[z].get("tien_ma")] for z, (r, c), cu in self.o_go]
        self._bo_ngoai()
        self._cot_thua()
        if self.trung_cot or self.cot_la:
            self._hoi_trung()
        for ten, hang in self.nhan_hoi.values():
            self._hoi_nhan(ten, hang)
        rieng = self._cot_nam_lai() if self.cot_cho or self.nhan_cho else set()
        rieng |= {(r, g) for r in self.dl if self.bo_.get(r) == "nhan_trong" for g in self.nhom}
        self._dau_hieu()
        self._thu_chon()
        can = cachtach.KHUON[self.khuon][1]
        loai = {d["loai_ky"] for x in (k.get("cot"), k.get("co_dinh_o"), k.get("hang_ngucanh"), self.lap.get("tieu_de")) for d in x or () if "loai_ky" in d}
        return {"ten": k.get("ten"), "trang": t.ten, "khuon": self.khuon, "bo": self.bo_, "loai_ky": loai.pop() if len(loai) == 1 else None, **self._hien(), "bo_dong": self.bo_dong,
                "dong": [self.dong_ra(z, d) for z, d in self.dong.items() if d["so"] or z in rieng or not any(f in ("shop", "ngay") for f in can)]}

    def _doc_so(self) -> None:
        k = self.k
        self.dl = [r for r in self.hang if self.loai[r][0] == "dulieu"]
        self.bo_.clear()
        nam = thang = None
        for o in k.get("nam_thang_o") or ():
            y, m = docgia.nam_thang(self.chu_o(o))
            nam, thang = nam or y, thang or m
        self.nam, self.thang = nam, thang
        if self.nhan:                     # đọc trước 01 lượt để biết hàng nào thuộc dòng số liệu nào, rồi mới xét đơn vị, câu gõ
            self._ten_chi_so()
            self.he_so = {}
            self._trong_so()
            self._doc_dong()
        self._don_vi()
        self.bo_.clear()
        self._trong_so()
        self._doc_dong()
        self._tong()

    def _trong_so(self) -> None:
        self.bo_doc: dict = {}
        self.o_doc: dict = {}             # khóa cột → (định nghĩa, các ô): để đọc thử theo từng lựa chọn
        self.tong_ds: list = []           # hàng tổng đã so: [hàng, cột, trường, số tệp ghi, số máy cộng, số dòng gồm trong đó, vị trí đầu, cuối, loại tiền khi bảng có từ 02 loại]
        self.loi: dict[tuple, dict] = {}
        self.o_doi: dict[str, dict] = {}          # khóa cột có dấu số khác lần đã nhớ → các ô mà dấu đó quyết định số
        self.dong: dict[tuple, dict] = {}
        self.o_du: dict[tuple, Decimal] = {}          # ô tiền tự ghi đơn vị, hoặc Excel đã chia khi hiện: số đã đủ, không theo đơn vị của cột
        self.o_tien: dict[tuple, tuple] = {}      # ô tiền → (số đọc được, đơn vị ghi trong chính ô đó, lý do chưa chắc), trước khi nhân đơn vị
        self.dong_nhan, self._vt = {}, {}
        self.nhan_o: dict[tuple, list] = defaultdict(list)          # bảng mỗi chỉ số 01 hàng: {nhóm: [(chỉ số, hàng, cột)] của các ô trống}

    def _hoi_trung(self) -> None:
        """02 cột cùng tên: giữ cột đầu, hỏi các cột sau là số gì. Người nạp bảo cột sau đúng là số đó thì hỏi lại cột đầu."""
        for f, (_, cs) in self.trung_cot.items():
            if f in QC:
                self.ap.hoi("CH2", self.t, self._ma_trung(cs), self.dong, [chu_cot(c) for c in cs], [chu_cot(c) for c in sorted(cs)], truong=f)
                continue
            ro = {c for c, d, _ in self.doc_cot if c in cs and d.get("ro")}
            for c in [c for c in sorted(cs) if c not in ro][0 if ro else 1:] or sorted(cs)[1:]:
                self._hoi_cot(c, cs, f, [f] if ro else [])
        for c in self.cot_la:
            self._hoi_cot(c, [c], None, [], [(r, g) for r in self.dl if c in self.t.o[r] for g in self.nhom])

    def _cot_nam_lai(self) -> set[tuple]:
        """Cột để chờ: báo cột nào, mấy dòng, tổng đúng như tệp → các dòng không còn số nào khác nên chờ cả dòng. Dòng còn câu hỏi về cột khác thì chưa tính là chờ."""
        t, ap, gom = self.t, self.ap, defaultdict(list)
        hoi = {(r, g) for q in ap.cau.values() if q["ma"] == "CH2" and q["id"].startswith(f"CH2:{t.ten}:{self.ma}:") for _, r, g in q["dv"]}
        rieng: set[tuple] = set()
        con_hoi = lambda x: self.ve.get(x) in hoi
        for ten, hang in self.nhan_cho.values():
            tong, dong, tien, o = self._tong_nhan(ten, hang)
            ap.cho_cua[f"CH2:{t.ten}:{self.ma}:nhãn {ten}"].update((t.ten, *self.ve.get(x)) for x in dong)
            ap.ghi_bao("cot-cho", t, phan=self.i, cau=f"CH2:{t.ten}:{self.ma}:nhãn {ten}", cot=self._cot_gia(), ten=ten[:200], so_dong=len(dong), tong=format(tong.normalize(), "f") if tong else "0",
                       tien=self._mot_tien(tien), la_tien=False, rieng=self._rieng_tien(o, ten) if tien else [])
            rieng |= {x for x in dong if x in self.dong and not self.dong[x]["so"] and not con_hoi(x)}
        for i, *x in self.cot_cho:
            gom[i].append(x)
        for i, ds in gom.items():
            tong, dong, tien, o = self._tong_cot(ds)
            la_tien = all(d["kieu"] == "tien" for _, d, _ in ds)
            cot = list(dict.fromkeys(chu_cot(c) for c, _, _ in ds))
            ap.cho_cua[f"CH2:{t.ten}:{i}"].update((t.ten, *self.ve.get(x)) for x in dong)
            ap.ghi_bao("cot-cho", t, phan=self.i, cau=f"CH2:{t.ten}:{i}", cot=cot, ten=self._tieu_cot(ds[0][0])[:200], so_dong=len(dong), tong=format(tong.normalize(), "f") if tong else "0",
                       tien=self._mot_tien(tien), la_tien=not tien and la_tien, rieng=self._rieng_tien(o) if tien or la_tien else [])
            rieng |= {x for x in dong if x in self.dong and not self.dong[x]["so"] and not con_hoi(x)}
        ap.cho.update((t.ten, *self.ve.get(x)) for x in rieng)
        for r, _ in rieng:
            self.bo_.pop(r, None)
        return rieng

    def _tong_cot(self, ds, cau: str = "") -> tuple[Decimal, set[tuple], set[str], list]:
        """Các (cột, định nghĩa, nhóm) → (tổng đúng như tệp, chưa nhân đơn vị; các dòng có số; các loại tiền ghi ở ô hoặc tên cột; [(dòng, ô, số)]). `cau` = câu
        đang hỏi: không tính các dòng đã gõ để chờ ở câu đó."""
        t, tong, dong, tien, o = self.t, Decimal(0), set(), set(), []
        for c, _, g in ds:
            b = CotSo([x for r in self.dl if (x := t.o[r].get(c))])
            for r in self.dl:
                khoa = [(r, y) for y in ([g] if g is not None else self.nhom) if not tudogop.bo_qua(v := self._go(r, y)) and not (cau and f"cho_so:{cau}" in v)]
                if khoa and (so := self._so_tho(r, c, b)) is not None:
                    tong += so
                    o.append((khoa[0], (r, c), so))
                    dong.update(khoa)
                    tien |= self._tien_o(r, c)
            tien |= tien_trong(self._tieu_cot(c))
        return tong, dong, tien, o

    def _tien_o(self, r: int, c: int) -> set[str]:
        """Loại tiền ghi trong chính ô số: chữ trong ô, hoặc định dạng ô."""
        x = self.t.o[r].get(c)
        return tien_trong(x[0]) if x and x[1] == "chu" else {y} if "tien" in self.t.t and (y := tien_o(self.t.t, r, c)) else set()

    def _rieng_tien(self, o, ten: str = "") -> list:
        """Các (dòng, ô, số) → [[loại tiền ghi trong tệp | None, tổng, 01 dòng mẫu]], mỗi loại tiền, mỗi shop 01 mục: không cộng chung 02 loại tiền. Loại tiền lấy ở ô, ở tên cột
        (`ten` = tên chỉ số ghi theo hàng), rồi ở các ô khác cùng hàng; None thì bên hiện số theo loại tiền shop khai."""
        t, ra, tieu = self.t, {}, {}
        lay = self._tien_hang() if not self.lap and not self.nhan else lambda r: None
        shop = [(c, g) for c, d, g in self.doc_cot if d["truong"] == "shop"]
        for z, (r, c), so in o:
            if so is None:
                continue
            if c not in tieu:
                tieu[c] = tien_trong(ten or self._tieu_cot(c))
            co = self._tien_o(r, c) or tieu[c]
            ma = next(iter(co)) if len(co) == 1 else None if co else lay(r)
            ma = ma if re.fullmatch("[A-Z]{3}", ma or "") else None
            go = self._go(*z).get("shop")          # hàng trống tên shop, hàng gõ riêng shop: để riêng, không theo shop của hàng khác
            y = ra.setdefault((ma, z[1], str(go), *(t.chu(r, k) or r for k, g in shop if g in (None, z[1]))), [ma, Decimal(0), z])
            y[1] += so
        return [[ma, str(so), [*self.ve.get(z)]] for ma, so, z in ra.values()]

    def _cot_gia(self) -> list[str]:
        """Bảng ghi tên chỉ số theo hàng: các cột chứa số."""
        return [chu_cot(c) for c in ([self.cgt] if self.cgt is not None else self.nhom)]

    def _tong_nhan(self, ten: str, hang: list[int], cau: str = "") -> tuple[Decimal, set[tuple], set[str], list]:
        """Như `_tong_cot`, cho 01 tên chỉ số ghi ở các hàng `hang`."""
        t, tong, dong, tien = self.t, Decimal(0), set(), tien_trong(ten)
        o = [(r, g, x) for r in hang for g in self.nhom if (x := t.o[r].get(self.cgt if g is None else g)) and not tudogop.bo_qua(v := self._go(r, g)) and not (cau and f"cho_so:{cau}" in v)]
        b, ds = CotSo([x for *_, x in o]), []
        for r, g, x in o:
            n, ly, _ = b.doc(x)
            if not ly and n is not None:
                tong += n
                ds.append(((r, g), (r, self.cgt if g is None else g), n))
                dong.add(dict.get(self.ve, (r, g), (r, g)))
                tien |= self._tien_o(r, self.cgt if g is None else g)
        return tong, dong, tien, ds

    def _hoi_nhan(self, ten: str, hang: list[int]) -> None:
        """Hỏi 01 tên chỉ số là số gì: cùng câu, cùng lựa chọn như cột chưa biết; số mà tên khác trong bảng đã là thì không nêu."""
        tru = {q["truong"].partition("@")[0] for x, q in self.nhan_ds.items() if x in self.nhan_co} - {QC[2]}
        chon = [f for x in cachtach.KHUON[self.khuon][2] for f in ((QC[2], x) if x == QC[0] else (x,)) if f not in tru and f not in (*cachtach.KHUON[self.khuon][1], *cachtach.TRUONG_KY, "tien_ma")]
        tong, _, tien, o = self._tong_nhan(ten, hang, f"CH2:{self.t.ten}:{self.ma}:nhãn {ten}")
        cot = self._cot_gia()
        ngay = [c for c, d, g in self.doc_cot if d["truong"] == "ngay" and g is None]
        dv = [(r, g) for r in hang for g in self.nhom if (x := self.t.o[r].get(self.cgt if g is None else g)) and la_so(x)]
        hoi = self.ap.hoi("CH2", self.t, f"{self.ma}:nhãn {ten}", dv, cot, [*chon, "khong_dung"], truong=None, tong=format(tong.normalize(), "f") if tong else "0", tien_cot=self._mot_tien(tien),
                    cot_kem=[chu_cot(c) for c in dict.fromkeys((*ngay, self.cn))], ly="chua_biet", hoi_cot=cot[0], nhan=ten, rieng=self._rieng_tien(o, ten) if tien else [])
        if not hoi and (cho := list(dict.fromkeys(r for r, g in dv if f"cho_so:CH2:{self.t.ten}:{self.ma}:nhãn {ten}" in (v := self._go(r, g)) and not tudogop.bo_qua(v)))):          # như `_hoi_cot`: chỉ khoản đó nằm lại trong tệp
            self.nhan_cho[bo_dau(ten)] = ten, cho

    @staticmethod
    def _mot_tien(tien: set[str]) -> str | None:
        return next(iter(tien)) if len(tien) == 1 and tien != {"?"} else None

    def _da_ro(self, tru_cot: int) -> set[str]:
        return {d["truong"] for c, d, _ in self.doc_cot if d.get("ro") and c != tru_cot}

    def _hoi_cot(self, c: int, cs, truong: str | None, tru, dv=None) -> None:
        """Hỏi 01 cột là số gì: mọi số phần mềm đang nhận mà chưa có cột khác được người nạp chỉ là số đó, hoặc không dùng."""
        tru = {*tru, *self._da_ro(c)}
        chon = [f for x in cachtach.KHUON[self.khuon][2] for f in ((QC[2], x) if x == QC[0] else (x,)) if f not in tru and f not in (*cachtach.KHUON[self.khuon][1], *cachtach.TRUONG_KY, "tien_ma")]
        lech = [c + g - self.nhom[0] for g in self.nhom] if self.lap and c >= self.nhom[0] else [c]         # bảng ngang: câu hỏi là cho cột cùng vị trí ở mọi nhóm
        tong, _, tien, o = self._tong_cot([(y, None, g if self.lap and c >= self.nhom[0] else None) for y, g in zip(lech, self.nhom)], f"CH2:{self.t.ten}:{self.ma}:{chu_cot(c)}")
        kem = [x for f in ("ngay", "gmv") for x, d, g in self.doc_cot if d["truong"] == f and g in (None, self.nhom[0])]
        hoi = self.ap.hoi("CH2", self.t, khoa := f"{self.ma}:{chu_cot(c)}", self.dong if dv is None else dv, [chu_cot(x) for x in cs], [*chon, "khong_dung"], truong=truong,
                    tong=format(tong.normalize(), "f") if tong else "0", tien_cot=self._mot_tien(tien), cot_kem=[chu_cot(x) for x in dict.fromkeys(kem)],
                    ly="trung_ten" if truong else "chua_biet", hoi_cot=chu_cot(c), rieng=self._rieng_tien(o) if tien or c in self.cot_la_tien else [],
                    **({"ai_hoi": True} if c in self.ai_hoi else {}))
        if not hoi and truong is None and any(f"cho_so:CH2:{self.t.ten}:{khoa}" in (v := self._go(*z)) and not tudogop.bo_qua(v) for z in self.dong):          # các dòng kia đã bỏ, dòng còn lại gõ để chờ: cột nằm lại trong tệp (QĐ956)
            self.cot_cho += [(khoa, y, {"kieu": "tien" if y in self.cot_la_tien else "so"}, g if self.lap and c >= self.nhom[0] else None) for y, g in zip(lech, self.nhom)]

    # ---- phần để hiện trên màn
    def _hien(self) -> dict:
        """Cột nào ghi vào đâu, 03 hàng mẫu nguyên chữ, vùng, các hàng tổng: chỉ để xem trước, không dùng để tính."""
        t = self.t
        ds = [(c, d, chu_cot(c)) for c, d, g in self.doc_cot if g is None or g == self.nhom[0]]
        if self.nhan:
            ds += [(self.cgt if self.cgt is not None else self.nhom[0], d, f"nhãn {d['nhan']}") for d in self.nhan_ds.values()]
        lap = [self.nhom[0], self.lap["buoc"], self.nhom[-1]] if self.lap and not self.nhan else None
        dv_go = [(g, y) for (_, g), d in self.dong.items() if d["so"] for y in [d.get("he_so_go")]] if self.ap.td else []

        def go(khoa):          # người nạp gõ 01 đơn vị cho cột này ở mọi dòng
            n = {(tudogop.don_vi(y, tudogop.cot_nhom({"lap": lap}, khoa, g, True)) or [None])[0] for g, y in dv_go}
            return n.pop() if len(n) == 1 else None
        he = lambda khoa, d: d["kieu"] == "tien" and go(khoa) or (int(self.he_so[khoa][0]) if khoa in self.he_so else 1)
        chu = lambda r, c: x[0] if (x := t.o.get(r, {}).get(c)) else None
        ten = lambda c, d: self.ap.that(d["nhan"]) if "nhan" in d else self._tieu_cot(c)
        cot = [{"cot": chu_cot(c), "tieu_de": ten(c, d), "truong": d["truong"].partition("@")[0], "he_so": he(k, d)} for c, d, k in ds]
        sat = lambda c, d: self.ap.that(d["nhan"]) if "nhan" in d else (self._tieu_hang(c) or [""])[-1]
        qc = {d["truong"]: [k, ten(c, d), " ".join(_ten_qc(sat(c, d)))] for c, d, k in ds if la_qc(d["truong"])}       # [cột, tên cột, tên để so]
        if self.nhan:
            mau = [[r, None, [chu(r, self.cn), chu(r, c)]] for r, c in ((r, self.cgt if self.cgt is not None else self.nhom[0]) for r in self.dl[:3])]
        elif self.lap:
            r = next(iter(self.dl), None)
            mau = [[None, chu_cot(g), [chu(r, c + (g - self.nhom[0]) * (nh is not None)) for c, _, nh in self.doc_cot if nh is None or nh == self.nhom[0]]]
                   for g in self.nhom[:3]] if r else []
        else:
            mau = [[r, None, [chu(r, c) for c, _, _ in ds]] for r in sorted({r for (r, _), d in self.dong.items() if d["so"]})[:3]]
        dung = {c for c, _, _ in self.doc_cot}
        o_ngay = next(([f"{chu_cot(c)}{r}", s] for c, d, _ in ds if d["truong"] == "ngay" for r in reversed(self.tieu) if (s := t.chu(r, c))), None)
        het_cot = {self.c1, self.c2} if "cot_dau" in self.k else {c for c, _, _ in self.doc_cot if c is not None} | {self.cot_i(self.nhan[x]) for x in ("cot_nhan", "cot_gia_tri") if self.nhan.get(x)}
        return {"i": self.i, "khoang_cot": [chu_cot(min(het_cot)), chu_cot(max(het_cot))] if self.ve.canh is not None and het_cot else None, "shop_tep": self.shop_tep, "o_du": [[*o, str(n)] for o, n in sorted(self.o_du.items())], "o_ngay": o_ngay, "canh": self.ve.canh, "lap": lap, "nhan_dv": self.nhan_dv, "nhan_hang": self._nhan_hang(), "cot": cot, "qc": qc, "mau": mau, "so_dl": len(self.dl), "vung": [self.hang[0], self.hang[-1]] if self.hang else None, "tong": self.tong_ds,
                "hang_tong": [r for r in self.hang if self.loai[r][0] == "tong"], "nhan_tong": sorted(self.nhan_tong.items()), "tong_ngay": self.tong_ngay,
                "tieu_de": {chu_cot(c): self._tieu_cot(c) for c in {c for r in self.dl[:200] for c in t.o[r] if self.c1 <= c <= self.c2} | dung}}

    def _thu_chon(self) -> None:
        """Câu có nhiều cách đọc (dấu số, ngày, đơn vị): đọc thử theo từng lựa chọn để người nạp so. Chỉ để xem; trả lời xong máy tính lại từ tệp."""
        ap, t = self.ap, self.t
        cot = {chu_cot(c): d for c, d, _ in self.doc_cot}
        for q in ap.cau.values():
            dau = f"{q['ma']}:{t.ten}:{self.ma}:"
            if q["ma"] not in ("CH4", "CH5", "CH14") or not q["id"].startswith(dau):
                continue
            khoa = q["id"][len(dau):]
            khoa, _, kieu = khoa.partition(":") if q["ma"] == "CH5" else (khoa.removeprefix("o:"), "", "")
            d, o = self.o_doc.get(khoa, (cot.get(khoa) or {}, []))
            if kieu == "nam":
                moi = [ap.nam_nay - i for i in range(3)] if ap.nam_nay else []
                q["thu"] = [[y, self._khoang(CotNgay(o, y, self.thang, (ap.tra("CH5", t, f"{self.ma}:{khoa}:dao")).get("chon"), True, d.get("loai_ky")), o)] for y in moi]
            elif kieu == "dao":
                nam = ap.tra("CH5", t, f"{self.ma}:{khoa}:nam").get("chon")
                q["thu"] = [[x, self._khoang(CotNgay(o, nam or self.nam, self.thang, x, bool(nam), d.get("loai_ky")), o)] for x in q["chon"]]
            elif q["ma"] == "CH4":
                vt = next((x["o"] for (ly, k), x in self.loi.items() if k == khoa and ly in (docgia.MO_HO, docgia.LAN)), None) if q.get("ly") != "doi" else sorted(
                    self.o_doi.get(khoa, {}).get("o", ()), key=lambda x: not _chung_minh("CH4", t.o[x[0]][x[1]][0]))
                vt = vt or self.o_doi.get(khoa, {}).get("o") or [
                    (r, self.cot_i(khoa)) for r in self.dl if khoa in cot and self.cot_i(khoa) in t.o[r]]
                vt = [(r, c) for r, c in vt if c >= 0][:3]
                doc = {x: CotSo(o, d.get("truong") in NGUYEN, {"cham": ",", "phay": "."}[x]) for x in q["chon"]}
                q["thu"] = [[x, {"mau": [[r, c, str(v) if (v := b.doc(t.o[r][c])[0]) is not None else None] for r, c in vt]}] for x, b in doc.items()]
            else:
                self._thu_don_vi(q, khoa, d, kieu_o=q["id"][len(dau):].startswith("o:"))

    @staticmethod
    def _khoang(b: CotNgay, o: list) -> list:
        ds = [y for x in o if (v := b.doc(x)[0]) and (y := docgia.dau_cuoi(v))]
        return [min(ds)[0], max(y for _, y in ds), max(ds)[0]] if ds else [None, None, None]

    def _thu_don_vi(self, q: dict, khoa: str, d: dict, kieu_o: bool) -> None:
        cs = [khoa] if khoa in {chu_cot(c) for c, _, _ in self.doc_cot} else q["cot"]
        cs = {self.cot_i(c) for c in cs}
        ten = next((y["truong"] for y in self.nhan_ds.values() if khoa == f"nhãn {y['nhan']}"), None)          # bảng ghi tên chỉ số theo hàng: chỉ số của đúng tên đang hỏi
        dong = [y for k, y in self.dong.items() if (self.t.ten, *k) in q["dv"]]          # chỉ các dòng đang hỏi: dòng của shop đã nhớ đơn vị thì đã nhân rồi
        o = [(x[2][0], c, x[0]) for y in dong for f, x in y["gt"].items() if x[2] and isinstance(x[0], Decimal) and (c := x[2][1]) in cs and ten in (None, f)]
        gmv = [(y["gt"]["gmv"][0], y["gt"]["so_don"][0]) for y in dong if (y["gt"].get("gmv") or (None,))[0] and (y["gt"].get("so_don") or (None,))[0]
               and y["gt"]["gmv"][2] and y["gt"]["gmv"][2][1] in cs and ten in (None, "gmv")]
        tong, don = sum(x for x, _ in gmv), sum(x for _, x in gmv)
        q["thu"] = [] if kieu_o else [[n, {"mau": [[r, c, str(v * n)] for r, c, v in o[:3]], "gmv_don": str(tong * n / don) if don else None}] for n in q["chon"]]

    def _doc(self, khoa, d: dict, o_ds):
        """Bộ đọc của 01 cột: quy ước dấu số, thứ tự ngày xét trên mọi ô của cột."""
        if khoa not in self.bo_doc:
            o = [x for x in o_ds() if x]
            self.o_doc[khoa] = d, o
            if d["kieu"] in SO:
                dau = {"cham": ",", "phay": "."}.get(self.ap.tra("CH4", self.t, f"{self.ma}:{khoa}").get("chon"))   # dấu chấm / phẩy là dấu ngăn nghìn
                b = docgia.CotSo(o, d["truong"] in NGUYEN, dau)
            elif d["kieu"] == "ngay":
                a, n = (self.ap.tra("CH5", self.t, f"{self.ma}:{khoa}:{x}") for x in ("dao", "nam"))
                b = docgia.CotNgay(o, n.get("chon") or self.nam, self.thang, a.get("chon"), bool(n.get("chon")), d.get("loai_ky"))
            else:
                b = None
            self.bo_doc[khoa] = b
        return self.bo_doc[khoa]

    def _o_cot(self, d: dict, r: int, c: int):
        """01 ô của cột; bảng ghi "từ ngày", "đến ngày" ở 02 cột thì ghép thành 01 khoảng ngày."""
        x = self.t.o.get(r, {}).get(c)
        den = self.t.o.get(r, {}).get(self.cot_i(d["den_cot"])) if x and "den_cot" in d else None
        return _ghep(x, den) if den else x

    def _gia(self, khoa: str, d: dict, bd, r: int, c: int, x=None, im: bool = False):
        """Giá trị 01 ô: None = trống. Không đọc được chắc chắn thì ghi lý do vào `loi`."""
        x = x or self._o_cot(d, r, c)
        if x is None:
            return None
        if d["kieu"] in SO:
            n, ly, dv = bd.doc(x)
            if self.ap.td and d["kieu"] == "tien":
                self.o_tien[r, c] = n, dv, ly
            if ly == docgia.DON_VI and (tl := self.ap.tra("CH14", self.t, f"{self.ma}:o:{khoa}").get("chon")):
                n, ly = n * (dv if tl != 1 else 1), None
            if n is not None and d["kieu"] == "tien" and (dv != 1 or "chia" in self.t.t and chia_o(self.t.t, r, c)):
                self.o_du[r, c] = n
            if n is not None and dv == 1 and khoa in self.he_so and (r, c) not in self.he_so[khoa][1]:
                n *= self.he_so[khoa][2].get(self.t.ve.get(z := self._dv([(r, c)])[0], z), self.he_so[khoa][0]) if self.he_so[khoa][2] else self.he_so[khoa][0]
        elif d["kieu"] == "ngay":
            n, ly = bd.doc(x)
        elif x[1] == "loi":
            n, ly = None, docgia.LOI
        else:
            s = " ".join(x[0].split())
            n, ly = (re.sub(r"\.0+$", "", s) if x[1] == "so" else s) or None, None
        if ly and not im:
            self.loi.setdefault((ly, khoa), {"o": [], "d": d})["o"].append((r, c))
        if not im and self.ap.phai_hoi and self._theo_dau(khoa, d, x):
            self.o_doi.setdefault(khoa, {"o": [], "d": d})["o"].append((r, c))
        return (n, ly)

    def _theo_dau(self, khoa: str, d: dict, x) -> bool:
        """Cột phải hỏi lại dấu số vì khác lần đã nhớ: ô này có dấu đó, hoặc đọc khác đi theo dấu kia, không ("300" thì không)."""
        if d["kieu"] not in SO or f"CH4:{self.t.ten}:{self.ma}:{khoa}" not in self.ap.phai_hoi:
            return False
        b = CotSo([x], d["truong"] in NGUYEN)
        return bool(b.dau) or b.doc(x)[1] == docgia.MO_HO

    def _bo_dau_chu(self, d: dict, s: str) -> str:
        """Bỏ phần chữ dẫn đầu ô ("Shop: Hạ Vy Store" → "Hạ Vy Store")."""
        dan = self.ap.that(d.get("bo_dau_chu") or "").strip()
        s = " ".join(s.split())
        return re.sub(r"^\s*[:：\-–]?\s*", "", s[len(dan):]) if dan and s.casefold().startswith(dan.casefold()) else s

    def _chung(self, d: dict, t: _Trang, r: int, c: int, ten: str | None = None):
        """01 ô (hoặc tên trang tính) áp cho nhiều hàng → (giá trị, lý do, ô)."""
        x = (ten, "chu", ten) if ten is not None else t.o.get(r, {}).get(c)
        if x is None:
            return None
        if x[1] == "chu" and d.get("bo_dau_chu"):
            s = self._bo_dau_chu(d, x[0])
            # "Ngày 05/11": chữ "Ngày" đứng ngay trước cho biết ngày viết trước tháng
            x = (f"Ngày {s}" if d.get("kieu") == "ngay" and bo_dau(x[0]).startswith("ngay ") else s, "chu", s)
        return x, (r, c) if ten is None else None

    def _doc_dong(self) -> None:
        k, t = self.k, self.t
        chung = {}
        for d in k.get("co_dinh_o") or ():
            d = {"kieu": "ngay" if d["truong"].startswith("ngay") else "chu", **d}
            if d["o"] == "ten_sheet":
                y = self._chung(d, t, 0, 0, t.t["ten"] or t.ten)
            else:
                t2, v = self._o(d["o"])
                rc = next(t2.cac_o(v), None)
                y = self._chung(d, t2, *rc) if rc else None
            if y and d.get("loai_ky") == "tuan" and d["truong"] in chung and chung[d["truong"]][0].get("loai_ky") == "tuan":
                y = _ghep(chung[d["truong"]][1], y[0]), chung[d["truong"]][2]
            if y:
                chung[d["truong"]] = (d, *y)
        ngu, truoc = [q for q in k.get("hang_ngucanh") or ()], {}
        ngu_o: dict[str, list] = defaultdict(list)
        theo_hang = {}
        for r in self.hang:
            lo, q = self.loai[r]
            if lo == "ngucanh":
                d = {"kieu": "ngay" if q["truong"].startswith("ngay") else "chu", **q}
                c = self.cot_i(d.get("lay_cot") or d["cot"])
                y = self._chung(d, t, r, c)
                if y:
                    truoc = {**truoc, d["truong"]: (d, *y)}
                    ngu_o[d["truong"]].append(y[0])
                self.bo_[r] = "ngucanh"
            elif lo in ("dulieu", "bo"):
                theo_hang[r] = truoc
        tieu_lap = {}
        for i, d in enumerate(self.lap.get("tieu_de") or ()):
            d = {"kieu": "ngay" if d["truong"].startswith("ngay") else "chu", **d}
            for g in self.nhom:
                c = g
                if d["hang"] in t.o and c not in t.o[d["hang"]]:   # ô tiêu đề gộp ngang: lấy ô đầu vùng gộp
                    v = next((v for v in t.t.get("gop") or () if v[0] <= d["hang"] <= v[2] and v[1] <= c <= v[3]), None)
                    c = v[1] if v else c
                y = self._chung(d, t, d["hang"], c)
                if y:
                    tieu_lap.setdefault(g, {})[d["truong"]] = (d, *y)
                    ngu_o[d["truong"]].append(y[0])
        for f, (d, x, _) in chung.items():
            ngu_o[f].append(x)

        def lay_chung(f, y, r):
            d, x, o = y
            bd = self._doc(f"chung {f}", d, lambda: ngu_o[f])
            g = self._gia(f"chung {f}", d, bd, r, -1, x)
            return g and (*g, o)
        self.tren: dict[int, tuple] = {}
        self.bo_dong: list[dict] = []
        cot_o = lambda c, d: (lambda: [self._o_cot(d, r, c) for r in self.dl])
        dien, cho_dong = {}, []
        for r in self.hang:
            lo = self.loai[r][0]
            h = t.o[r]
            for c, d, g in self.doc_cot:   # "như hàng trên": chữ gần nhất phía trên, không lấy ở hàng tổng
                if d["truong"] in ("shop", "ngay") and lo in ("dulieu", "bo") and c in h and not la_so_don(h[c]):
                    dien[c] = r
            if lo != "dulieu":
                if lo == "bo" and not self.lap and not self.nhan and self._co_so(r):         # hàng bị bỏ mà có số: chỉ để giải thích cột tổng lệch
                    gt = {f: v for f, y in {**chung, **theo_hang[r]}.items() if (v := lay_chung(f, y, r))}
                    gt |= {d["truong"]: (*v, (r, c)) for c, d, _ in self.doc_cot if c in h and (v := self._gia(chu_cot(c), d, self._doc(chu_cot(c), d, cot_o(c, d)), r, c, im=True))}
                    self.bo_dong.append(self.dong_ra((r, None), {"gt": gt, "so": True}))
                continue
            goc = {f: v for f, y in {**chung, **theo_hang[r]}.items() if (v := lay_chung(f, y, r))}
            nh = self.nhan_ds.get(bo_dau(t.chu(r, self.cn))) if self.nhan else None
            if self.nhan and nh is None:            # tên chưa biết, để chờ, không dùng, hoặc ô tên trống
                self.bo_[r] = "nhan_la"
                x = bo_dau(t.chu(r, self.cn))
                if x in self.nhan_hoi or x in self.nhan_cho or not x and self._co_so(r):
                    self.bo_[r] = "nhan_la" if x else "nhan_trong"
                    cho_dong.append((r, x, goc))
                continue
            for g0 in self.nhom:
                gt = dict(goc) | {f: v for f, y in tieu_lap.get(g0, {}).items() if (v := lay_chung(f, y, r))}
                so = False
                for c, d, g in self.doc_cot:
                    if g is not None and g != g0:
                        continue
                    khoa = chu_cot(c)
                    v = self._gia(khoa, d, self._doc(khoa, d, cot_o(c, d)), r, c) if c in h else None
                    if v is None and d["truong"] in ("shop", "ngay") and c in dien and dien[c] != r and "tren" in (self._go(r, g0).get(d["truong"]), *(["tren"] if self.ap.tra("CH6", t, f"{self.ma}:{d['truong']}").get("chon") == "nhu_hang_tren" else ())):
                        v = self._gia(khoa, d, self._doc(khoa, d, cot_o(c, d)), dien[c], c, im=True)
                        if v:
                            gt[d["truong"]] = (*v, (dien[c], c))
                        continue
                    if v is not None:
                        gt[d["truong"]] = (*v, (r, c))
                        so = so or d["kieu"] in SO and v != (None, None)
                    if c in dien and dien[c] != r and d["truong"] in ("shop", "ngay"):
                        self.tren[r, g0, d["truong"]] = (dien[c], c)
                if self.nhan:
                    c = self.cgt if g0 is None else g0
                    khoa = f"nhãn {nh['nhan']}"
                    rs = [y for y in self.dl if bo_dau(t.chu(y, self.cn)) == bo_dau(self.ap.that(nh["nhan"]))]
                    cs = [self.cgt] if self.cgt is not None else self.nhom
                    v = self._gia(khoa, nh, self._doc(khoa, nh, lambda: [t.o[y].get(z) for y in rs for z in cs]), r, c) if c in h else None
                    if v is None or v == (None, None):
                        self.nhan_o[self._khoa_nhan(g0, gt)].append((nh["truong"], r, c))
                        continue
                    self._gop_nhan(r, g0, gt, nh["truong"], (*v, (r, c)))
                    continue
                self.dong[r, g0] = {"gt": gt, "so": so}
        if self.nhan:
            for r, x, goc in cho_dong:
                self._gan_nhan(r, x, goc, tieu_lap, lay_chung, cot_o)
            self.dong = self.dong_nhan
            self.nhan_o = {(self._vt[k], k[0], f.partition("@")[0]): (r, c) for k, ds in self.nhan_o.items() if k in self._vt for f, r, c in reversed(ds) if f not in self.dong[self._vt[k], k[0]]["gt"]}

    def _gan_nhan(self, r: int, ten: str, goc: dict, tieu_lap: dict, lay_chung, cot_o) -> None:
        """Hàng có số mà tên chỉ số chưa biết: gắn vào dòng số liệu cùng shop, cùng ngày để câu hỏi đi cùng dòng đó; chưa có dòng nào, hoặc ô tên trống, thì đứng riêng."""
        h = self.t.o[r]
        for g in self.nhom:
            if (self.cgt if g is None else g) not in h:
                continue
            gt = dict(goc) | {f: v for f, y in tieu_lap.get(g, {}).items() if (v := lay_chung(f, y, r))}
            gt |= {d["truong"]: (*v, (r, c)) for c, d, y in self.doc_cot if y in (None, g) and c in h and (v := self._gia(chu_cot(c), d, self._doc(chu_cot(c), d, cot_o(c, d)), r, c)) is not None}
            khoa = self._khoa_nhan(g, gt)
            r0 = self._vt.get(khoa) if ten else None
            if r0 is None:
                r0 = r
                self.dong_nhan[r, g] = {"gt": gt, "so": False}
                if ten:
                    self._vt[khoa] = r
            self.t.ve[r, g] = r0, g

    @staticmethod
    def _khoa_nhan(g, gt: dict) -> tuple:
        return g, tuple(sorted((f, str(x[0]), x[1] or "") for f, x in gt.items()))

    def _gop_nhan(self, r: int, g, gt: dict, truong: str, v: tuple) -> None:
        """Mỗi chỉ số 01 hàng: các hàng cùng shop, cùng ngày gộp thành 01 dòng, đứng ở hàng đầu."""
        khoa = self._khoa_nhan(g, gt)
        r0 = self._vt.get(khoa)
        if r0 is not None and truong in self.dong_nhan[r0, g]["gt"]:   # chỉ số lặp lại: sang nhóm mới
            r0 = None
        if r0 is None:
            r0 = self._vt[khoa] = r
            self.dong_nhan[r, g] = {"gt": dict(gt), "so": True}
        self.dong_nhan[r0, g]["gt"][truong] = v
        self.t.ve[r, g] = r0, g

    # ---- hàng tổng (K5)
    def _khop_trung(self, dl: list[int], o: list) -> bool:
        """Bảng có nhiều hàng cùng shop, cùng ngày: hàng dưới bảng vẫn là hàng tổng khi khớp tổng của các hàng đầu, hoặc của các hàng cuối."""
        if self.lap or not o:
            return False
        for thu in (dl[::-1], dl):              # hàng xét sau đè hàng xét trước: lấy hàng đầu, rồi lấy hàng cuối
            for c, d, v in o:
                so = {}
                for r in thu:
                    gt = (self.dong.get((r, None)) or {"gt": {}})["gt"]
                    if (x := gt.get(d["truong"])) and x[0] is not None and x[2] and x[2][1] == c:
                        so[tuple(str((gt.get(f) or (None,))[0]) for f in ("shop", "ngay"))] = x[0]
                if abs(sum(so.values()) - v) > CO:
                    break
            else:
                return True
        return False

    def _tong(self) -> None:
        """So từng ô ở hàng tổng với số máy cộng. Tệp có nhiều bậc tổng (ngày, tuần, tháng): thử các khoảng cộng, lấy khoảng khớp nhiều ô
        nhất. AI nhận ra bằng chữ trong hàng mà không khớp thì báo 02 số; nhận ra bằng ô trống mà không khớp thì hỏi."""
        t = self.t
        cot = [(c, d, g) for c, d, g in self.doc_cot if d["kieu"] in ("tien", "so") and d["truong"] not in KHONG_CONG]
        if self.nhan or not cot:
            for r in self.hang:
                if self.loai[r][0] == "tong":
                    self.bo_[r] = "tong"
            return
        # hàng thiếu shop hoặc ngày mà cộng khớp mọi ô, từ 02 hàng: là hàng tổng AI chưa khai
        can = [f for f in cachtach.KHUON[self.khuon][1] if f in ("shop", "ngay")]
        nghi = {r for r in self.dl if any((r, g) in self.dong and self.dong[r, g]["so"] for g in self.nhom)
                and any(f not in self.dong[r, self.nhom[0]]["gt"] for f in can)} if not self.lap else set()
        dl = self.dl_tong = [r for r in self.dl if r not in nghi]
        cong = {}
        for c, d, g in cot:
            s, hong, ra, rh = Decimal(0), 0, [Decimal(0)], [0]
            for r in dl:
                v = (self.dong.get((r, g if self.lap else None)) or {"gt": {}})["gt"].get(d["truong"])
                if v and v[2] and v[2][1] == c:
                    s, hong = s + (v[0] or 0), hong + bool(v[1])
                ra.append(s)
                rh.append(hong)
            cong[c] = ra, rh
        truoc: dict = {}
        ds = [r for r in self.hang if self.loai[r][0] == "tong" or r in nghi]
        self.tien_dl, rieng = self._cong_tien(cot, dl) if ds and not self.lap else ((), {})      # bảng có từ 02 loại tiền: cộng riêng từng loại (QĐ50)
        cot_t = {c for c, d, _ in cot if d["kieu"] == "tien"}
        nhan_cua = {r: self._nhan(r) for r in ds}
        sau, gan = {}, {}                 # hàng → vị trí hàng tổng kế tiếp: cùng luật, cùng nhãn, bất kỳ
        for r in reversed(ds):
            tong = self.loai[r][0] == "tong"
            khoa = (("luat", self.loai[r][1][0]) if tong else ("luat", -2), ("nhan", nhan_cua[r]), "moi")
            sau[r] = [gan.get(x, len(dl)) for x in khoa]
            gan["moi"] = bisect_left(dl, r)
            if tong:
                gan[khoa[0]] = gan[khoa[1]] = gan["moi"]
        khac0 = [any((self.dong.get((x, g if self.lap else None)) or {"gt": {}})["gt"].get(d["truong"], (0,))[0] for _, d, g in cot) for x in dl] if ds else []
        for r in ds:
            n, q, khop = self.loai[r][1] if self.loai[r][0] == "tong" else (-2, {}, False)
            nhan = nhan_cua[r]
            i = bisect_left(dl, r)
            tren = [(truoc.get(("luat", n), 0), i), (truoc.get(("nhan", nhan), 0), i), (truoc.get("moi", 0), i)]
            duoi = [(i, x) for x in sau[r]]
            pv = q.get("pham_vi")
            khoang = [*duoi, *tren] if pv == "den_tong_sau" else [(0, len(dl)), *tren, *duoi] if pv == "toan_khoi" else [*tren, *duoi]
            khoang = [x for x in dict.fromkeys((*khoang, (0, i), (0, len(dl)))) if x[0] < x[1]] or [(0, 0)]
            o, khong = [], []
            for c, d, g in cot:
                x = t.o[r].get(c)
                if x is None or x[1] == "chu" and not la_so(x):
                    continue
                v = self._gia(chu_cot(c), d, self._doc(chu_cot(c), d, lambda: []), r, c, im=True)
                (o if v[0] is not None and not v[1] else khong).append((c, d, v[0]))
            tot, hay, ab, loai, bo_tien = (), None, (0, 0), None, False
            ghi = self._tien_ghi(r) if rieng else None
            for a, b in khoang:
                lay = lambda so, cs=None: [(c, v, so[c][0][b] - so[c][0][a]) for c, d, v in o if (cs is None or c in cs) and so[c][1][b] == so[c][1][a]]
                co_tien = [x for x, so in rieng.items() if so["dem"][b] > so["dem"][a]]
                x = ghi if ghi in co_tien else None
                if len(co_tien) == 1 and not ghi:
                    x = co_tien[0]
                elif rieng and not ghi and None not in co_tien:
                    hop = [y for y in co_tien if (z := lay(rieng[y], cot_t)) and any(v for _, v, _ in z) and all(abs(v - s) <= CO for _, v, s in z)]
                    x = hop[0] if len(hop) == 1 else None
                chua = bool(rieng) and x is None            # không biết hàng tổng là của loại tiền nào: không so tiền; hàng ghi rõ 01 loại mà khoảng này không có thì không so gì
                k = (lay(cong, {c for c, *_ in cot} - cot_t) if not ghi else []) if chua else lay(rieng[x]) if x else lay(cong)
                kh = [abs(v - s) <= CO for _, v, s in k]
                if hay is None or sum(kh) > sum(hay):
                    tot, hay, ab, loai, bo_tien = k, kh, (a, b), x, chua and any(c in cot_t for c, *_ in o)
            so_hang = rieng[loai]["dem"][ab[1]] - rieng[loai]["dem"][ab[0]] if loai else ab[1] - ab[0]
            co = bool(hay)
            du = co and all(hay)
            duoc = du and (not any(v for _, v, _ in tot) or self._duoc_bo(r, sum(khac0[x] for x in range(*ab) if not loai or self.tien_dl[x] == loai), not cot_t or any(v for c, v, _ in tot if c in cot_t)))
            if r in nghi:
                if duoc and not bo_tien and any(v for _, v, _ in tot):
                    self.loai[r] = ("tong", (n, q, True))
                    self.bo_[r] = "tong"
                    self.dl.remove(r)
                    self._ghi_tong(r, tot, ab, loai, so_hang)
                    for g in self.nhom:
                        self.dong.pop((r, g), None)
                continue
            if r in self.keo and not (du and not khong and len(tot) + (bo_tien and sum(c in cot_t for c, *_ in o)) == len(o)) and (khong or not self._khop_trung(dl, o)):
                t.phu[r].remove((self.c1, self.c2))
                self.hang.remove(r)
                continue
            truoc["luat", n] = truoc["nhan", nhan] = truoc["moi"] = i
            self.bo_[r] = "tong"
            if khop:
                self._ghi_tong(r, tot if du else [], ab, loai, so_hang)
                continue
            if q.get("phep") not in cachtach.PHEP_CAN_CHU and not duoc and (o or khong) and not (bo_tien and not tot and nhan in _TONG_DUNG):
                khoa = f"{self.ma}:tong" + (f":{self.vong}" if self.vong > 1 else "")
                tl = "ghi" if self._go(r).get("lay") else self.ap.tra("CH7", t, khoa).get("chon")
                if tl == "ghi":
                    self.tong_ghi.add(r)
                elif tl != "bo" and self.ap.hoi("CH7", t, khoa, [(r, None)], [chu_cot(c) for c, *_ in (*o, *khong)], ("ghi", "bo"), ly="tong", cong=[]):
                    truong = {c: d["truong"].partition("@")[0] for c, d, _ in cot}
                    self.ap.cau[f"CH7:{t.ten}:{khoa}"]["cong"].append([r, so_hang, [[chu_cot(c), truong[c], str(v), str(s)] for c, v, s in tot]])
                continue
            self._ghi_tong(r, tot, ab, loai, so_hang)
            for (c, v, s), dung in zip(tot, hay or ()):
                if not dung:
                    self.ap.ghi_bao("K5", t, hang=[r], cot=[chu_cot(c)], so=[str(v), str(s)], tien=loai if c in cot_t else None)
            thieu = [c for c, *_ in khong] + [c for c, _, _ in o if c not in {x[0] for x in tot}]
            if thieu:
                self.ap.ghi_bao("K5-khong-so", t, hang=[r], cot=[chu_cot(c) for c in thieu])

    def _cong_tien(self, cot: list, dl: list[int]) -> tuple[list, dict]:
        """→ (loại tiền từng hàng số liệu, {loại tiền: {cột: (tổng dồn, số ô chưa đọc chắc), "dem": số hàng dồn}}); bảng có dưới 02 loại tiền thì không tách. Khóa None = hàng chưa rõ loại."""
        lay = self._tien_hang()
        ma = [lay(r) for r in dl]
        if len({x for x in ma if x}) < 2:
            return (), {}
        ra = {x: {"dem": [0], **{c: ([Decimal(0)], [0]) for c, *_ in cot}} for x in dict.fromkeys(x for x in ma if x != "")}
        for r, m in zip(dl, ma):
            gt = (self.dong.get((r, None)) or {"gt": {}})["gt"]
            for x, so in ra.items():
                so["dem"].append(so["dem"][-1] + (x == m))
                for c, d, _ in cot:
                    v = gt.get(d["truong"]) if x == m else None
                    co = v and v[2] and v[2][1] == c
                    so[c][0].append(so[c][0][-1] + (v[0] or 0 if co else 0))
                    so[c][1].append(so[c][1][-1] + bool(co and v[1]))
        return ma, ra

    def _ghi_tong(self, r: int, tot, ab: tuple[int, int], tien: str | None, so_hang: int) -> None:
        self.tong_ds += [[r, chu_cot(c), next(d["truong"] for x, d, _ in self.doc_cot if x == c), str(v), str(s), so_hang, *ab, tien] for c, v, s in tot]

    # ---- câu hỏi theo ô
    def _shop_go(self) -> None:
        """Hàng người nạp gõ chuyển sang shop khác: mang tên shop đó ngay từ bước chép, để mọi điều máy nhớ, máy tự chọn theo shop đi như tệp ghi thẳng tên shop đó
        (QĐ924, QĐ935)."""
        ten = self.ap.tl.get("ten_shop") or {}
        for z, d in self.dong.items():
            if isinstance(s := self._go(*z).get("shop"), list) and s[0] in ten:
                cu = d["gt"].get("shop") or (None, None, None)
                self.shop_tep.append([*z, cu[0]])
                d["gt"]["shop"] = (ten[s[0]], None, cu[2])

    def _don_vi_go(self) -> None:
        """Đơn vị người nạp gõ cho từng dòng, thay đơn vị của cả cột. Ô Excel đã tự chia khi hiện, ô tự ghi đơn vị thì số đã đủ, không nhân. Hàng tổng gồm toàn dòng
        nhân như nhau thì nhân theo; gồm dòng nhân khác nhau thì giữ số trong tệp."""
        t, kieu = self.t, {d["truong"]: d["kieu"] for d in (*(d for _, d, _ in self.doc_cot), *self.nhan_ds.values())}
        co = []
        for (r, g), d in self.dong.items():
            if y := tudogop.ds_don_vi(v := self._go(r, g)):
                d["he_so_go"] = y
                co.append((y, d["gt"], tudogop.bo_qua(v)))
        if not co:
            return
        nhan_go, mau = {}, {}
        lan, xong, tien = {}, set(), lambda gt: ((f, x) for f, x in gt.items() if kieu.get(f) == "tien" and x[2] and isinstance(x[0], Decimal))
        for i, (go, gt, bo) in enumerate(co):
            for f, (cu, ly, o) in list(tien(gt)):
                if not (y := tudogop.don_vi(go, self._khoa_dv(f, o))):
                    continue
                hs = y[0]
                n, dv, vi = self.o_tien.get(o) or (None, 1, None)
                if n is None or vi == docgia.DON_VI and dv != hs:          # ô tự ghi đơn vị khác điều người nạp gõ: vẫn hỏi
                    continue
                if vi == docgia.DON_VI:
                    moi, ly = n * dv, None
                    xong.add(o)
                else:
                    moi = n * hs if dv == 1 and not ("chia" in t.t and chia_o(t.t, *o)) else cu
                gt[f] = (moi, ly, o)
                if cu:
                    lan[o] = moi / cu
                    if moi != cu and not bo:
                        nhan_go.setdefault(hs, set()).add(i)
                        mau.setdefault(hs, [format(x.normalize(), "f") for x in (cu, moi)])
        for hs, ds in nhan_go.items():
            self.ap.ghi_bao("don-vi-go", t, so_dong=len(ds), he_so=hs, mau=mau[hs])
        for x in self.loi.values() if xong else ():
            x["o"] = [o for o in x["o"] if o not in xong]
        co_so = {x[2] for d in self.dong.values() for _, x in tien(d["gt"]) if x[0]} if self.tong_ds else ()
        for y in self.tong_ds:
            c = self.cot_i(y[1])
            nhan = {lan.get((r, c), 1) for i, r in enumerate(self.dl_tong[y[6]:y[7]], y[6]) if (r, c) in co_so and (y[8] is None or self.tien_dl[i] == y[8])}
            if len(nhan) == 1 and (k := nhan.pop()) != 1:
                y[3], y[4] = (format(Decimal(v) * k, "f") for v in (y[3], y[4]))
                for q in self.ap.bao:
                    if q["ma"] == "K5" and q["trang"] == t.ten and q["hang"] == [y[0]] and q["cot"] == [y[1]]:
                        q["so"] = [y[3], y[4]]

    def _so_go(self) -> None:          # self.o_go: loại tiền của dòng rõ sau bước `_tien`
        """Số người nạp gõ thay số ở ô của tệp: ô đó không còn phải hỏi cách đọc."""
        cot = {(d["truong"].partition("@")[0], g): c for c, d, g in self.doc_cot}
        nhan = {f.partition("@")[0] for f in self.nhan_dv}
        thay = set()
        for (r, g), d in self.dong.items():
            for f, (gia, *_) in tudogop.so_go(self._go(r, g)).items():
                cu = (d["gt"].get(f) or (None,))[0]
                if (c := cot.get((f, g), cot.get((f, None)))) is not None:
                    d["gt"][f], d["so"] = (Decimal(gia), None, (r, c)), True
                    thay.add((r, c))
                elif f in nhan:          # mỗi chỉ số 01 hàng: ô của đúng tên chỉ số đó; nhóm không có hàng của chỉ số đó thì như ô trống
                    o = d["gt"][f][2] if f in d["gt"] else self.nhan_o.get((r, g, f))
                    d["gt"][f], d["so"] = (Decimal(gia), None, o or (r, self.cgt if g is None else g)), True
                    thay |= {o} - {None}
                if f in d["gt"] and (o := d["gt"][f][2]):
                    self.o_go.append(((r, g), o, format(cu, "f") if isinstance(cu, Decimal) else None))
        for x in self.loi.values() if thay else ():
            x["o"] = [o for o in x["o"] if o not in thay]

    def _loi_o(self) -> None:
        """Lý do chưa đọc chắc ở từng ô → câu hỏi theo cột (dấu số, ngày, đơn vị) hoặc theo hàng (ô không đọc được)."""
        moi = {docgia.MO_HO: ("CH4", "", ("cham", "phay")), docgia.LAN: ("CH4", "", ("cham", "phay")), docgia.DON_VI: ("CH14", "o:", (1, "theo_o")),
               docgia.THIEU_NAM: ("CH5", ":nam", ()), docgia.DAO: ("CH5", ":dao", ("dm", "md")), docgia.LOI: ("CH12", "", ())}
        for (ly, khoa), x in self.loi.items():
            ma, duoi, chon = moi[ly]
            self._hoi_o(ma, "o" if ma == "CH12" else f"o:{khoa}" if ma == "CH14" else khoa + duoi, x, chon, ly)

    def _hoi_o(self, ma: str, i: str, x: dict, chon, ly: str) -> None:
        """Câu về cách đọc của đúng các ô `x["o"]`; người nạp để chờ thì chỉ số ở các ô đó nằm lại, số khác cùng dòng vẫn ghi (QĐ956)."""
        o = [(r, c) for r, c in x["o"] if self.loai[r][0] == "dulieu" and (self.nhan or any(self.dong.get((r, g), {}).get("so") for g in self.nhom))]
        if not o:
            return
        if ma in ("CH4", "CH12", "CH14") and x["d"]["kieu"] in SO and self.ap.cho_cau(ma, self.t, f"{self.ma}:{i}"):
            self.so_cho.append((ma, i, set(o), sorted({c for _, c in o}), None))
            return
        self.ap.hoi(ma, self.t, f"{self.ma}:{i}", self._dv(o) if o[0][1] >= 0 else [(r, g) for r, _ in o for g in self.nhom],
                    [chu_cot(c) for _, c in o if c >= 0], chon, ly=ly)

    def _so_nam_lai(self) -> None:
        """Số ở các ô để chờ nằm lại, số khác cùng dòng vẫn ghi; dòng không còn số nào thì chờ cả dòng (QĐ956)."""
        cua, da = {o: n for n, x in enumerate(self.so_cho) for o in x[2]}, set()
        lai, het = defaultdict(list), defaultdict(set)
        for z, d in self.dong.items():
            cho = {f: cua[v[2]] for f, v in d["gt"].items() if v[2] in cua and f not in tudogop.so_go(self._go(*z))}
            da |= {d["gt"][f][2] for f in cho}
            con = any(isinstance(v[0], Decimal) for f, v in d["gt"].items() if f not in cho)
            for f, n in cho.items():
                if con:
                    lai[n].append((z, f, d["gt"][f][2], d["gt"][f][0]))
                    del d["gt"][f]
                else:
                    het[n].add(z)
        for n, (ma, i, o, cs, ten) in enumerate(self.so_cho):
            if dong := [*het[n], *self._dv([x for x in o if x not in da])]:
                self.ap.hoi(ma, self.t, f"{self.ma}:{i}", dong)
            if lai[n]:
                self.ap.cho_cua[f"{ma}:{self.t.ten}:{self.ma}:{i}"].update((self.t.ten, *self.ve.get(z)) for z, *_ in lai[n])
                self.ap.ghi_bao("o-cho", self.t, phan=self.i, cau=ma, dong=[[*self.ve.get(z), f] for z, f, *_ in lai[n]])
                if ten is not None:
                    tong = sum((v for *_, v in lai[n] if v is not None), Decimal(0))
                    self.ap.ghi_bao("cot-cho", self.t, phan=self.i, cau=f"{ma}:{self.t.ten}:{self.ma}:{i}", cot=[chu_cot(c) for c in cs], ten=ten[:200], so_dong=len({z for z, *_ in lai[n]}),
                                    tong=format(tong.normalize(), "f") if tong else "0", tien=None, la_tien=True, rieng=self._rieng_tien([(z, o_, v) for z, _, o_, v in lai[n] if isinstance(v, Decimal)]))

    def _hoi_so(self, ma: str, khoa: str, dv: list, truong, cot=(), chon=(), **them) -> None:
        """Câu chỉ nghi các số `truong`: để chờ thì chỉ các số đó nằm lại, số khác cùng dòng vẫn ghi (QĐ956)."""
        if self.ap.cho_cau(ma, self.t, khoa):
            dv = self._nam_lai(ma, khoa, dv, truong)
        if dv:
            self.ap.hoi(ma, self.t, khoa, dv, cot, chon, nghi=sorted(truong), **them)

    def _cho_go(self) -> None:
        """Người nạp gõ "Shop A để chờ" ở 01 câu: chỉ các số câu đó đang nghi của các dòng đó nằm lại."""
        ds, nhan = defaultdict(dict), {f"CH2:{self.t.ten}:{self.ma}:nhãn {self.ap.that(q['nhan'])}": q["truong"] for q in self.nhan_ds.values()}
        for z in self.dong:
            for i, y in tudogop.ds_cho_so(self._go(*z)).items():
                y = y | {"so": [nhan[i].partition("@")[0]]} if i in nhan else y          # tên chỉ số nay đã rõ là số gì
                if "::" not in i:          # câu của bước tự kiểm: tukiem lấy số ra
                    ds[i][z] = y
        for i, dv in ds.items():
            self.ap.cho.update(het := [(self.t.ten, *self.ve.get(z)) for z in self._nam_lai(i.partition(":")[0], i, [*dv], (), dv)])
            self.ap.cho_cua[i].update(het)

    def _nam_lai(self, ma: str, khoa: str, dv: list, truong, go=None) -> list:
        """Lấy các số `truong` ra khỏi các dòng `dv` → các dòng không còn số nào khác, phải chờ cả dòng."""
        het, lai = [], []
        for z in dv:
            gt = self.dong[z]["gt"]
            cho = tudogop.cho_so(self.dong[z], go[z]) if go else [f for f in gt if f.partition("@")[0] in truong]
            if go and not cho:
                continue
            if any(isinstance(v[0], Decimal) for f, v in gt.items() if f not in cho):
                lai += [(z, f, *gt.pop(f)) for f in cho]
            else:
                het.append(z)
        if lai:
            cot = sorted({x[4][1] for x in lai if x[4] and x[4][1] >= 0})
            tong = sum((x[2] for x in lai if isinstance(x[2], Decimal)), Decimal(0))
            self.ap.cho_cua[khoa if go else f"{ma}:{self.t.ten}:{khoa}"].update((self.t.ten, *self.ve.get(x[0])) for x in lai)
            self.ap.ghi_bao("o-cho", self.t, phan=self.i, cau=ma, dong=[[*self.ve.get(x[0]), x[1]] for x in lai])
            self.ap.ghi_bao("cot-cho", self.t, phan=self.i, cau=khoa if go else f"{ma}:{self.t.ten}:{khoa}", cot=[chu_cot(c) for c in cot], ten=" · ".join(self._tieu_cot(c) for c in cot)[:200],
                            so_dong=len({x[0] for x in lai}), tong=format(tong.normalize(), "f") if tong else "0", tien=None, la_tien=True,
                            rieng=self._rieng_tien([(x[0], x[4], x[2]) for x in lai if isinstance(x[2], Decimal) and x[4] and x[1].partition("@")[0] in TIEN]))
        return het

    def _doi_dau(self, ma: str) -> None:
        """Dấu số hoặc thứ tự ngày, tháng đọc được chắc nhưng khác lần đã nhớ: vẫn phải hỏi lại, lựa chọn chỉ có cách đọc đúng của tệp này.
        Dấu số: chỉ hỏi các ô theo dấu đó; thứ tự ngày, tháng: hỏi cả cột, vì sai thứ tự thì sai ngày của cả bảng."""
        dau = f"{ma}:{self.t.ten}:{self.ma}:"
        for i, chon in self.ap.phai_hoi.items():
            if i.startswith(dau) and self.ap.tl.get(i, {}).get("chon") not in chon:
                khoa = i[len(dau):]
                if ma == "CH5":
                    self.ap.hoi(ma, self.t, f"{self.ma}:{khoa}", [x for x, d in self.dong.items() if d["so"]], [khoa.split(":")[0]], chon, ly="doi")
                elif khoa in self.o_doi:
                    self._hoi_o(ma, khoa, self.o_doi[khoa], chon, "doi")

    def _dau_hieu(self) -> None:
        ra = defaultdict(dict)
        for khoa, b in self.bo_doc.items():
            if isinstance(b, CotSo):
                ra[khoa]["so"] = b.dau
            elif isinstance(b, CotNgay):
                ra[khoa]["ngay"] = b.thu_tu
        for khoa, x in self.dv.items():
            ra[khoa]["dv"] = x
        for c, _, _ in self.doc_cot:
            dem = Counter(x[1] for r in self.dl if (x := self.t.o[r].get(c)) and x[1] != "loi")
            ra[chu_cot(c)]["kieu"] = dem.most_common(1)[0][0] if dem else None
        self.ap.dau[self.ma] = {"cot": dict(ra), "tien": sorted(self.tien_doc)}

    # ---- ô shop, ngày trống
    def _trong(self) -> None:
        can = [f for f in cachtach.KHUON[self.khuon][1]]
        for (r, g), d in list(self.dong.items()):
            if not d["so"]:
                if self.bo_.get(r) == "nhan_trong":
                    self.ap.hoi("CH12", self.t, f"{self.ma}:o", [(r, g)], (), ly="thieu")
                elif self.bo_.get(r) != "nhan_la":
                    self.bo_[r] = "khong_so"
                continue
            thieu = [f for f in can if f not in d["gt"] or d["gt"][f][:2] == (None, None)]
            if not thieu:
                continue
            if set(thieu) >= {"shop", "ngay"} and not self.nhan and not self._khac_khong(r):   # hàng công thức để sẵn: không shop, không ngày, toàn số 0
                self.bo_[r] = "khong_so"
                d["so"] = False
                continue
            for f in thieu:
                if (y := self._go(r, g).get(f)) and y != "tren":
                    d["gt"][f] = (y[1] if f == "shop" else y, None, None)
                    continue
                if self.ap.tra("CH6", self.t, f"{self.ma}:{f}").get("chon") == "bo":
                    self.bo_[r] = "nguoi_nap_bo"
                    self.dong.pop((r, g), None)
                    for q in self.ap.cau.values():             # hàng đã bỏ thì ô lỗi khác của hàng đó không hỏi nữa
                        if q["ma"] in THEO_HANG:
                            q["dv"].discard((self.t.ten, r, g))
                    break
                if f in ("shop", "ngay") or f.startswith("ngay"):
                    co = (r, g, f) in self.tren
                    cot = [chu_cot(c) for c, x, _ in self.doc_cot if x["truong"] == f]
                    self.ap.hoi("CH6", self.t, f"{self.ma}:{f}", [(r, g)], cot, ("nhu_hang_tren", "bo") if co else ("bo",), truong=f)
                else:
                    self.ap.hoi("CH12", self.t, f"{self.ma}:o", [(r, g)], (), ly="thieu")
        for r in [r for r, x in self.bo_.items() if x == "khong_so"]:   # ghi chú, tiêu đề xen giữa: chỉ có chữ, không có ngày đọc được
            ng = [d["gt"].get("ngay") for (a, _), d in self.dong.items() if a == r] if len(self.nhom) == 1 else [1]
            if all(v is None or v != 1 and v[0] is None for v in ng) and "ngay" in can:
                self.bo_[r] = "chu_la"
                self.t.chu_la.add(r)
        kho = sorted(r for r, x in self.bo_.items() if x in ("khong_so", "nhan_la"))
        if kho:
            self.ap.ghi_bao("K2", self.t, hang=kho)

    # ---- quan hệ giữa các cột (K10)
    def _so_tho(self, r: int, c: int, bd: docgia.CotSo):
        x = self.t.o[r].get(c)
        n, ly, _ = bd.doc(x) if x else (None, None, 1)
        return None if ly else n

    def _moi_nhom(self, cs: list[int]) -> list[tuple]:
        """Bảng ngang: quan hệ AI khai ở 01 nhóm cột được kiểm ở mọi nhóm → [(nhóm, các cột)]; quan hệ nối nhiều nhóm thì giữ nguyên."""
        trong = lambda c: self.nhom[0] <= c < self.nhom[-1] + self.lap["buoc"]
        cua = {(c - self.nhom[0]) // self.lap["buoc"] for c in cs if trong(c)} if self.lap else set()
        if len(cua) != 1:
            return [(None, cs)]
        g0 = self.nhom[next(iter(cua))]
        return [(g, [c - g0 + g if trong(c) else c for c in cs]) for g in self.nhom]

    def _quan_he(self) -> None:
        ap, t, da = self.ap, self.t, set()
        nam_lai = {i for i, *_ in self.cot_cho}
        for n, q in enumerate(self.k.get("quan_he") or ()):
            if f"{self.ma}:qh{n + 1}" in nam_lai:
                continue
            ket = self.cot_i(q["ket"])
            p = q.get("phep")
            cong = [self.cot_i(c) for c in q.get("cong") or (q["tu"] if p == "tong" else q["tu"][:1] if p == "hieu" else ())]
            tru = [self.cot_i(c) for c in q.get("tru") or (q["tu"][1:] if p == "hieu" else ())]
            tu = [*cong, *tru] or [self.cot_i(c) for c in q["tu"]]
            if p in ("nhan", "chia") and len(tu) != 2 or len(tu) < 1:
                continue
            if {ket, *tu} <= {c for c, d, _ in self.doc_cot if la_qc(d["truong"])}:       # cột tổng quảng cáo: bước tự kiểm xét chung cả tệp
                continue
            hang, cac_nhom = [], []
            for g, ds in self._moi_nhom([ket, *tu]):
                if tuple(ds) in da:
                    continue
                da.add(tuple(ds))
                cac_nhom += self.nhom if g is None else [g]
                bd = {c: docgia.CotSo([x for r in self.dl if (x := t.o[r].get(c))]) for c in ds}
                for r in self.dl:
                    v = [self._so_tho(r, c, bd[c]) for c in ds]
                    if v[0] is None or any(x is None for x in v[1:]) and (p in ("nhan", "chia") or all(x is None for x in v[1:])) or p == "chia" and not v[2]:
                        continue
                    a = [x or Decimal(0) for x in v[1:]]
                    s = a[0] * a[1] if p == "nhan" else a[0] / a[1] if p == "chia" else sum(a[:len(cong)]) - sum(a[len(cong):])
                    hang.append(((r, g, ds[0]), v[0], s))
            if not hang:
                continue

            def sai(hs):
                ra = []
                for r, v, s in hang:
                    if p in ("nhan", "chia"):   # kết quả ghi trong tệp thường đã làm tròn
                        co = max(Decimal(5).scaleb(min(v.as_tuple().exponent, 0) - 1) * Decimal("1.01"), abs(v) / 100)
                    else:
                        co = CO * len(tu)
                    if abs(v - s * hs) > co:
                        ra.append((r, v, s * hs))
                return ra
            lech = min((sai(hs) for hs in ((1, 100) if p == "chia" else (1,))), key=len)
            if not lech:
                continue
            cot = [chu_cot(c) for c in (ket, *tu)]
            lay = [chu_cot(c) for c in (ket, *tu) if c in self.lay]
            mau_lech, lech = [[r, str(v), str(s), chu_cot(c)] for (r, _, c), v, s in lech[:3]], [(r, g) for (r, g, _), *_ in lech]
            khoa = f"{self.ma}:qh{n + 1}"
            ma = "CH2" if 2 * len(lech) > len(hang) else "CH11"
            if not lay or ap.tra(ma, t, khoa).get("chon") == "dung":
                ap.ghi_bao("K10", t, hang=sorted({r for r, _ in lech}), cot=cot)
            else:
                ap.hoi(ma, t, khoa, [(r, y) for r, g in (lech if ma == "CH11" else [(r, g) for r in self.dl for g in cac_nhom]) for y in ([g] if g is not None else self.nhom)
                                  if (r, y) in self.dong], cot, ("dung",), quan_he=n + 1,
                       lech=mau_lech, so_lech=len(lech), da_ro=sorted(self._da_ro(ket)))

    # ---- loại tiền
    def _tien(self) -> None:
        """Loại tiền từng dòng: ghi ở ô số, định dạng ô, cột loại tiền, tiêu đề cột; không có thì chỗ AI chỉ, khi chỗ đó thật có ghi. Không ghi
        hoặc ghi khác nhau trong 01 dòng thì hỏi, không lấy theo hàng trên."""
        t, ap = self.t, self.ap
        khoi, cot_tien = self._tien_cho()
        self.tien_doc: set[str] = set()       # loại tiền tệp có ghi, "" = không ghi
        td = {c: tien_trong(self._tieu_cot(c)) for c in {x[2][1] for d in self.dong.values() for x in d["gt"].values() if x[2]}}
        co_cot = {d["truong"]: d for _, d, _ in self.doc_cot} | {d["truong"]: d for d in self.nhan_ds.values()}
        thieu, lan, khac = [], [], defaultdict(set)
        for (r, g), d in self.dong.items():
            if not d["so"]:
                continue
            tien = [(f, x[2]) for f, x in d["gt"].items() if (f in TIEN or la_qc(f) or co_cot.get(f, {}).get("kieu") == "tien") and x[2] and x[:2] != (None, None)]          # cùng điều kiện với lúc ghi: số tiền phải có loại tiền
            rieng = d["gt"].pop("tien_ma", None)
            if not tien:
                continue
            o_, tieu = set(), set()
            for f, (a, c) in tien:
                tieu |= td[c] | (tien_trong(co_cot[f]["nhan"]) if "nhan" in co_cot.get(f, ()) else set())
                if (x := t.o[a].get(c)) is None:           # ô trống, số do người nạp gõ
                    continue
                o_ |= tien_trong(x[0]) if x[1] == "chu" else ({y} if "tien" in t.t and (y := tien_o(t.t, a, c)) else set())
            hang = self._ma_tien(rieng and rieng[0])
            if cot_tien is not None:
                hang |= tien_trong(t.chu(r, cot_tien))
            co = o_ | hang | tieu
            if not co and cot_tien is None and "tien_ma" not in co_cot:
                co = khoi
            self.tien_doc |= co or {""}
            if go := self._go(r, g).get("tien"):              # người nạp gõ rõ: đứng trên chữ trong tệp, khác nhau thì báo
                d["tien_ma"], d["tien_tl"] = go, True
                if (y := sorted(co - {go, "?"})) and not tudogop.bo_qua(self._go(r, g)):
                    khac[go, ", ".join(y)].add(r)
            elif len(co) == 1 and co != {"?"}:
                d["tien_ma"] = next(iter(co))
            elif (tl := self._tra_cot("CH3", "")).get("chon") == "theo_shop":     # các shop khai khác loại tiền: trả lời theo từng tên shop
                ten = " ".join(unicodedata.normalize("NFC", str((d["gt"].get("shop") or ("",))[0] or "")).split())
                tl = (tl.get("them") or {}).get(ten)
                if not ten:              # ô shop trống: đang hỏi ở CH6
                    continue
                if tl == "de_cho":
                    if self._nam_lai("CH3", f"{self.ma}", [(r, g)], TIEN):
                        ap.cho.add(z := (t.ten, *self.ve.get((r, g))))
                        ap.cho_cua[f"CH3:{t.ten}:{self.ma}"].add(z)
                elif tl:
                    d["tien_ma"], d["tien_tl"] = tl, True
                else:
                    (lan if co else thieu).append((r, g))
            elif not co and self._tien_go(r, g, [f for f, _ in tien]):
                d["tien_ma"] = self._tien_go(r, g, [f for f, _ in tien])
            elif tl := tl.get("chon"):
                d["tien_ma"], d["tien_tl"] = tl, True         # tệp không ghi, lấy theo câu trả lời
            else:
                (lan if co else thieu).append((r, g))
        for (go, tep), hang in khac.items():
            ap.ghi_bao("tien-go", t, hang=sorted(hang)[:20], so_dong=len(hang), tien=go, tep=tep)
        if thieu or lan:
            self._hoi_so("CH3", f"{self.ma}", [*thieu, *lan], TIEN, sorted({chu_cot(c) for c, d, _ in self.doc_cot if d["kieu"] == "tien"}), khong_ghi=len(thieu), khac_nhau=len(lan))
        le = [(r, x[2][1]) for (r, _), d in self.dong.items() if d.get("tien_ma") for f, x in d["gt"].items()
              if co_cot.get(f, {}).get("kieu") == "tien" and isinstance(x[0], Decimal) and x[0] and x[0].normalize().as_tuple().exponent < -docgia.SO_LE.get(d["tien_ma"], 2)]
        self._mot_don(co_cot)
        if le:
            ap.ghi_bao("le", t, hang=sorted({r for r, _ in le}), cot=sorted({chu_cot(c) for _, c in le}))

    def _tien_go(self, r: int, g, truong: list[str]) -> str | None:
        """Loại tiền người nạp gõ kèm số, khi mọi số tiền của dòng đều là số gõ cùng 01 loại tiền."""
        go = tudogop.so_go(self._go(r, g)) if self.ap.td else {}
        loai = {(go.get(f) or (None, None))[1] for f in truong}
        return next(iter(loai)) if len(loai) == 1 else None

    def _mot_don(self, co_cot: dict) -> None:
        """Tiền ÷ số đơn nhỏ tới mức không có thật: cả cột thì hỏi đơn vị (số trong tệp có thể là nghìn), vài hàng thì hỏi số có đúng không."""
        t, ap = self.t, self.ap
        if co_cot.get("gmv", {}).get("kieu") != "tien" or self._tra_cot("CH14", ":aov").get("chon"):
            return
        so, nho, co_tien = 0, [], False
        for k, d in self.dong.items():
            g, n = d["gt"].get("gmv"), d["gt"].get("so_don")
            if not (d["so"] and d.get("tien_ma") and g and g[0] and g[2]):
                continue
            khoa = f"nhãn {co_cot['gmv']['nhan']}" if "nhan" in co_cot["gmv"] else chu_cot(g[2][1])
            if khoa in self.da_hoi or self._dv_go(khoa, *k):
                continue
            co_tien = True
            if not (n and n[0] and g[0] > 0 and n[0] > 0):
                continue
            so += 1
            if g[0] / n[0] < MOT_DON.get(d["tien_ma"], 1):
                nho.append((k, g[2][1], n[2][1] if n[2] else g[2][1]))
        buoc = self._phai_hoi("aov") is not None and co_tien
        if not nho and not buoc:
            return
        if buoc or 2 * len(nho) > so:
            cot = sorted({chu_cot(c) for c, d, _ in self.doc_cot if d["kieu"] == "tien" and chu_cot(c) not in self.da_hoi} | {chu_cot(c) for _, c, _ in nho})
            self._hoi_so("CH14", f"{self.ma}:aov", [k for k, d in self.dong.items() if d["so"]], TIEN, cot, (1, 1000, 1_000_000), ly="mot_don_nho")
        elif ap.tra("CH11", t, f"{self.ma}:aov").get("chon") != "dung" and (nho := [x for x in nho if self.dong[x[0]]["tien_ma"] in MOT_DON]):
            self._hoi_so("CH11", f"{self.ma}:aov", [k for k, _, _ in nho], ("gmv", "so_don"), {chu_cot(c) for _, *cs in nho for c in cs}, ("dung",), ly="mot_don_nho")

    # ---- hàng, ô bị bỏ ngoài mà có số (N1)
    def _bo_ngoai(self) -> None:
        t, ap = self.t, self.ap
        tl = ap.tra("CH7", t, f"{self.ma}:bo").get("chon")
        cot = sorted(chu_cot(c) for c in self.lay)
        for r in self.hang:
            if self.loai[r][0] != "bo":
                continue
            self.bo_[r] = "bo"
            if self._co_so(r) and tl != "bo" and (self._khac_khong(r) or any(c in t.o[r] for c, d, _ in self.doc_cot if d["truong"] in ("shop", "ngay"))):
                ap.hoi("CH7", t, f"{self.ma}:bo", [(r, None)], cot, ("ghi", "bo"), ly="loc")
        if self.lap and ap.tra("CH7", t, f"{self.ma}:cot").get("chon") != "bo":
            if sau := [(r, c) for _, o in self._nhom_sau() for r, c in o if self.loai[r][0] == "dulieu"]:
                ap.hoi("CH7", t, f"{self.ma}:cot", [(r, None) for r, _ in sau], {chu_cot(c) for _, c in sau}, ("ghi", "bo"), ly="cot")

    def _nhom_sau(self) -> list[tuple[int, list]]:
        """Bảng ngang còn nhóm cột liền bên phải, cùng tên cột với các nhóm đang lấy mà AI chưa khai → [(cột đầu nhóm, các ô có số)]."""
        t, buoc = self.t, self.lap["buoc"]
        c0 = self.cot_i(self.lap["cot_dau"])
        g = c0 + ((self.cot_i(self.lap["cot_cuoi"]) - c0) // buoc + 1) * buoc
        td = {bo_dau(t.chu(r, c)) for r in self.tieu for c in range(c0, g)} - {""}
        ra = []
        while True:
            o = [(r, c) for r in self.hang for c in range(g, g + buoc) if c in t.o[r] and la_so(t.o[r][c])]
            if not o or not any(bo_dau(t.chu(r, c)) in td for r in self.tieu for c in {c for _, c in o}):
                return ra
            ra.append((g, o))
            g += buoc

    def _cot_quen(self) -> None:
        """Cột có số mà cách tách không nhắc tới (không khai trường, không khai `khong_dung`, không nằm trong quan hệ cột): coi là chưa biết là số gì, không bỏ
        im lặng. AI được sửa lại trước; vẫn chưa rõ thì thành câu hỏi, chưa trả lời thì chưa ghi."""
        if self.nhan or self.k.get("_ngoai"):
            return
        biet = {c for c, *_ in self.doc_cot} | {self.cot_i(d["den_cot"]) for _, d, _ in self.doc_cot if "den_cot" in d}
        for q in self.k.get("quan_he") or ():
            biet |= {self.cot_i(c) for c in (q["ket"], *(q.get("tu") or ()), *(q.get("cong") or ()), *(q.get("tru") or ()))}
        biet |= {self.cot_i(q["cot"]) for x in ("hang_ngucanh", "hang_tong", "bo_hang", "giu_hang") for q in self.k.get(x) or () if q.get("cot")}
        if (o := (self.k.get("tien_ma") or {}).get("o")) and o != "ten_sheet":
            t2, v = self._o(o)
            biet |= {v[1]} if t2 is self.t and v[1] == v[3] and self.t.o[v[0]].get(v[1], ("", ""))[1] == "chu" and v[0] not in self.tieu else set()
        g0, buoc = self.nhom[0], (self.lap or {}).get("buoc", 0)
        o = lambda c: None if g0 is None or c < g0 else (c - g0) % buoc if c < self.nhom[-1] + buoc else -1          # bảng ngang: vị trí cột trong nhóm; -1 = nhóm cột bên phải, đã có câu riêng
        lech = {o(c) for c in biet} - {None}
        dem = defaultdict(lambda: [0, 0])
        for r in self.hang:
            for c, x in self.t.o[r].items():
                if self.c1 <= c <= self.c2 and c not in biet and o(c) != -1 and o(c) not in lech:
                    dem[c if o(c) is None else g0 + o(c)][not la_so(x)] += 1
        for c, (so, chu) in sorted(dem.items()):
            if so > chu:
                self.doc_cot += [(c + g - g0, {"cot": chu_cot(c + g - g0), "truong": CHUA_BIET, "kieu": "so"}, g) for g in self.nhom] if o(c) is not None else [(c, {"cot": chu_cot(c), "truong": CHUA_BIET, "kieu": "so"}, None)]

    def _cot_thua(self) -> None:
        """Cột có trong phần này mà phần mềm chưa dùng: báo tên cột."""
        dung = {c for c, _, _ in self.doc_cot} | self.cot_chua_ro | {c for _, c, *_ in self.cot_cho} | {self.cot_i(d["den_cot"]) for _, d, _ in self.doc_cot if "den_cot" in d} | ({self.cn, *([self.cgt] if self.cgt is not None else self.nhom)} if self.nhan else set())
        if self.k.get("tien_ma", {}).get("o") and self.k["tien_ma"]["o"] != "ten_sheet":
            t2, v = self._o(self.k["tien_ma"]["o"])
            dung |= {v[1]} if t2 is self.t and v[1] == v[3] else set()
        thua = sorted({c for r in self.dl for c in self.t.o[r] if self.c1 <= c <= self.c2} - dung)
        if thua:
            self.ap.ghi_bao("chua-dung", self.t, cot=[chu_cot(c) for c in thua], ten=[self._tieu_cot(c)[:200] for c in thua])
        if self.nhan_bo:                  # tên chỉ số không dùng
            self.ap.ghi_bao("chua-dung", self.t, phan=self.i, cot=self._cot_gia()[:1] * len(self.nhan_bo), ten=[x[:200] for x in self.nhan_bo])


def _ghep(tu, den) -> tuple:
    """Ô "từ ngày" và ô "đến ngày" → 01 ô ghi khoảng ngày."""
    chu = lambda x: re.split("[ T]", x[0])[0] if x[1] == "ngay" else x[0]
    s = f"{chu(tu)} - {chu(den)}"
    return s, "chu", s


def la_so_don(x) -> bool:
    """Ô chỉ có dấu gạch: coi như trống khi điền theo hàng trên."""
    return x[1] == "chu" and x[0].strip() in docgia._TRONG


def doc_o(i: str) -> bool:
    """Câu về cách đọc chữ trong ô: dấu số, thứ tự ngày tháng, ô có chữ "nghìn"."""
    return i.startswith("CH4:") or i.startswith("CH5:") and i.endswith(":dao") or i.startswith("CH14:") and ":o:" in i


def ap(bang: dict, ct: dict, bi_danh: dict | None = None, tra_loi: dict | None = None, shop_biet=(), da_xem: dict | None = None, phai_hoi: dict | None = None,
       nam_nay: int | None = None) -> dict:
    """`bang` = `docchu.doc_bang(…, day_du=True, moi_hang=True)`: đủ mọi hàng, không phải bản đã cắt cho AI xem; `ct` = cách tách đã qua
    `cachtach.kiem`; `tra_loi` = {id câu: {"chon": …}}; `da_xem` = {`ten` trong `bang` của trang bị cắt lúc AI xem: hàng cuối AI thấy};
    `phai_hoi` = {id câu: [lựa chọn]}: câu phải hỏi dù tệp đọc được, vì khác lần đã nhớ (`bocuc`); `nam_nay` = năm gợi ý
    khi tệp thiếu năm.
    → {khoi: [{ten, trang, khuon, dong: [{hang, nhom, gt: {trường: (giá trị, lý do, ô)}, tien_ma}], bo: {hàng: lý do}}], cau: [câu hỏi theo thứ
    tự], bao: [điều chỉ báo], cot_vao: {"trang!cột": trường}, cho, chua_doc: [{trang, hang: số hàng chưa đọc | None}], ghi_duoc}. `dong` chỉ gồm dòng không còn câu hỏi
    nào; trang chưa đọc đủ hàng thì không có dòng nào và không ghi được."""
    return _Ap(bang, ct, bi_danh, tra_loi, shop_biet, da_xem, phai_hoi, nam_nay).chay()
