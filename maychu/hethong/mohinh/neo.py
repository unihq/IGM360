"""Nhớ cách tách để dùng cho tệp sau cùng bố cục mà không gọi AI (0.12.9 T129-H3; QĐ903, QĐ905, QĐ35).

Cách tách AI viết có số hàng nên chỉ đúng cho chính tệp đó. Bản lưu không có số hàng: mỗi phần được tìm lại bằng chữ ở hàng tiêu đề,
vùng bỏ bằng chữ đầu từng hàng, hết bảng thì tới hết trang hoặc tới chữ đứng ngay sau. Không lấy chữ của hàng dữ liệu làm mốc. Chỉ lưu khi áp bản lưu lên chính tệp
đó ra giống hệt: cùng hàng nhận, cùng từng ô, cùng hàng bỏ, cùng câu hỏi. Tệp sau không khớp, hoặc 01 mốc có ở 02 chỗ, thì không dùng: AI đọc lại.

Số ngày không phải là bố cục (QĐ931). Ngày nằm dọc: số hàng không lưu. Ngày nằm ngang: các nhóm cột ngày giống nhau thì bản lưu giữ 01 nhóm mẫu, cột đứng sau
lùi về liền nhóm đó (`Ngang`); tệp sau có bao nhiêu nhóm ngày liền nhau cũng được, mọi cột còn lại phải đúng tên, đúng thứ tự. Bảng xếp chồng: chỗ trên tiêu đề
chỉ so phần nằm giữa 02 bảng.

Tiêu đề cột tiền so sau khi bỏ chữ ghi loại tiền, đơn vị: "GMV (RM)" đổi thành "GMV (₫)" vẫn là bố cục cũ, `bocuc` hỏi lại đúng chỗ đổi. Chữ ở vùng bỏ,
ở ngay sau bảng chỉ lưu mã băm."""
from __future__ import annotations

import copy
import hashlib
import re
import unicodedata
from collections import Counter
from functools import lru_cache

from maychu.hethong.mohinh import apcach, bannhin, cachtach, docchu, docgia
from maychu.hethong.mohinh.apcach import _tach_o, _vung
from maychu.hethong.mohinh.docchu import chu_cot

BAN = 2                # đổi khuôn bản lưu thì tăng 01: bản cũ không dùng lại
VUNG_BO_TOIDA = 300    # CTO đặt: số hàng của vùng bỏ được nhớ; nhiều hơn thì không lưu
_DK = ("hang_tong", "bo_hang", "giu_hang", "hang_ngucanh")
_DON_VI = re.compile(r"(?<![^\W\d_])(?:nghìn|ngàn|nghin|ngan|triệu|trieu|tr|k|tỷ|tỉ)(?![^\W\d_])|(?<!\d)[x*]? ?1[.,]?000(?:[.,]?000)?(?![\d.,]*\d)|['’]000(?:['’]000)*")
_THU = "\x1f"          # ngăn chữ tiêu đề với thứ tự của con số
_MOI, _DAU, _MOT = "\x1e*", "\x1e1", "\x1e?"          # ô tiêu đề có ở mọi nhóm ngày · chỉ ở nhóm đầu · tệp chỉ có 01 nhóm nên chưa biết
_NGOAC = re.compile(r"[(\[{][^\w%]*[)\]}]")


class _KhongLuu(Exception):
    """Không lưu, không dùng lại được; chữ = mã lý do."""


@lru_cache(maxsize=1 << 17)
def _mau(s: str) -> str:
    """Chữ để so mốc: bỏ khác biệt hoa thường, khoảng trắng, xuống dòng, dấu tổ hợp; số nào cũng như nhau ("Tháng 11" = "Tháng 12")."""
    return re.sub(r"\d+", "#", " ".join(unicodedata.normalize("NFKC", s).casefold().split()))


@lru_cache(maxsize=1 << 17)
def _bo_tien(s: str) -> str:
    """Chữ để so, bỏ ký hiệu loại tiền và chữ ghi đơn vị nghìn, triệu; giữ dấu %."""
    s = docgia._NGHIN_DONG.sub(" ", unicodedata.normalize("NFKC", s))
    for _, x in docchu._TIEN:
        s = x.sub(" ", s)
    s = _DON_VI.sub(" ", docgia._KY_HIEU.sub(" ", s).casefold())
    return _mau(_NGOAC.sub(" ", s)).strip(" -–:/,.;")


def bam(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()[:16]


class Ngang:
    """Cụm cột ngày của bảng ngang: từ cột `d`, mỗi nhóm `b` cột, `n` nhóm. Bản lưu chỉ có 01 nhóm: `gon` đổi cột của tệp sang cột bản lưu, `mo` đổi ngược lại;
    `cuoi` = cột cuối của 01 vùng. Cột nằm giữa cụm thì không đổi được."""

    def __init__(self, d: int, b: int, n: int):
        self.d, self.b, self.n = d, b, n

    def gon(self, c: int, cuoi: bool = False) -> int:
        het = self.d + self.n * self.b
        if c >= het or cuoi and c == het - 1:
            return c - (self.n - 1) * self.b
        if c < (self.d if cuoi else self.d + self.b):
            return c
        raise _KhongLuu("giua_cum_ngay")

    def mo(self, c: int, cuoi: bool = False) -> int:
        return c if c < (self.d if cuoi else self.d + self.b) else c + (self.n - 1) * self.b

    def nhom(self, s) -> int | None:
        """Chữ cột trong câu hỏi, câu trả lời nằm ở nhóm ngày thứ mấy (từ 0); ngoài cụm ngày thì None."""
        m = re.match(r"([A-Z]{1,3})(?=$|[:@])", s) if isinstance(s, str) else None
        c = cachtach._so_cot(m[1]) if m else -1
        return (c - self.d) // self.b if self.d <= c < self.d + self.n * self.b else None

    def dau_nhom(self, s: str) -> str:
        """Cột cùng vị trí ở nhóm ngày đầu, theo chữ cột của bản lưu."""
        i = self.nhom(s)
        return self.gon_chu(s) if i is None else self._chu(lambda c: c - i * self.b, s)

    def moi_nhom(self, s) -> list:
        """Ngược lại: cột ở nhóm mẫu của bản lưu → cột cùng vị trí ở mọi nhóm ngày của tệp."""
        i = Ngang(self.d, self.b, 1).nhom(s)
        return [self.mo_chu(s)] if i is None else [self._chu(lambda c, k=k: c + k * self.b, s) for k in range(self.n)]

    def _chu(self, f, s):
        """Chữ cột đứng một mình, đứng đầu ("C:dao", "C@S1") hoặc ghép ("C+F") trong câu hỏi, câu trả lời; chữ khác giữ nguyên."""
        if not isinstance(s, str) or not (m := re.match(r"[A-Z]{1,3}(?:\+[A-Z]{1,3})*(?=$|[:@])", s)):
            return s
        return "+".join(chu_cot(f(cachtach._so_cot(x))) for x in m[0].split("+")) + s[m.end():]

    def gon_chu(self, s):
        return self._chu(self.gon, s)

    def mo_chu(self, s):
        return self._chu(self.mo, s)


def ngang(k: dict) -> Ngang | None:
    """Cụm cột ngày của 01 phần trong cách tách, None nếu cột lặp không phải là ngày."""
    lap = k.get("nhom_lap") or {}
    if not any(q["truong"] == "ngay" or q["truong"] in cachtach.TRUONG_KY for q in lap.get("tieu_de") or ()):
        return None
    d, c = cachtach._so_cot(lap["cot_dau"]), cachtach._so_cot(lap["cot_cuoi"])
    return Ngang(d, lap["buoc"], (c - d) // lap["buoc"] + 1)


def _hang_ngay(k: dict) -> int:
    return next(q["hang"] for q in k["nhom_lap"]["tieu_de"] if q["truong"] == "ngay" or q["truong"] in cachtach.TRUONG_KY)


def _dang(x) -> str:
    """Ô trong cụm cột ngày: 01 ngày, 01 thứ thì chỉ so loại ô; chữ khác so như thường."""
    s = x[0].strip()
    if x[1] == "ngay":
        return f"\x1fo{len(re.split(r'[ T]', s)[0])}"
    if (g := docgia._tach_ngay(s)) and g[0] != "le":
        return f"\x1f{g[0]}{'n' if g[3 if g[0] == 'hai' else 1] else ''}"
    return "\x1fthu" if not docgia._THU.sub("", apcach.bo_dau(s) + " ").strip() else _mau(s)


def _so_nhom(t: apcach._Trang, r: int, d: int, b: int) -> int:
    """Số nhóm ngày liền nhau ở hàng tiêu đề `r`: cùng loại ô với nhóm đầu, không ngày nào lặp lại."""
    o, da, n = t.o.get(r, {}), set(), 0
    dau = _dang(o[d]) if d in o else ""
    if not ("#" in dau or dau.startswith("\x1f") and dau != "\x1fthu"):
        return 0
    while (x := o.get(d + n * b)) and _dang(x) == dau and x[0] not in da:
        da.add(x[0])
        n += 1
    return n


def _gon_o(o: dict, g: Ngang) -> tuple[dict, dict]:
    """01 hàng tiêu đề, {cột: ô} → (các ô ngoài cụm ngày và của nhóm đầu, {cột: dấu có ở các nhóm nào}); các nhóm không giống nhau thì không gọn được."""
    ra, dau = {c: x for c, x in o.items() if c < g.d or c >= g.d + g.n * g.b}, {}
    for c in range(g.d, g.d + g.b):
        ds = [o.get(c + i * g.b) for i in range(g.n)]
        if not any(ds):
            continue
        if not ds[0] or any(ds[1:]) and (not all(ds) or len({_dang(x) for x in ds}) > 1):
            raise _KhongLuu("nhom_khac_nhau")
        ra[c], dau[c] = ds[0], _MOT if g.n == 1 else _MOI if any(ds[1:]) else _DAU
    return dict(sorted(ra.items())), dau


def _hang_gon(t: apcach._Trang, r: int, c1: int, c2: int, tien, g: Ngang) -> dict[str, str]:
    o, dau = _gon_o({c: x for c, x in t.o.get(r, {}).items() if c1 <= c <= c2}, g)
    chu = _chu_hang({c: x[0] for c, x in o.items()}, tien, dau)
    return {chu_cot(g.gon(c)): (d if c in dau and (d := _dang(o[c])).startswith("\x1f") else s) + dau.get(c, "") for c, s in chu.items()}


def cung(a, b) -> bool:
    """02 bộ tiêu đề là một; tệp chỉ có 01 nhóm ngày thì không biết ô ở nhóm đầu có lặp lại hay không."""
    if a == b:
        return True
    bo = lambda s: (s[:-2], s[-2:]) if s[-2:] in (_MOI, _DAU, _MOT) else (s, "")
    return len(a) == len(b) and all(x[0] == y[0] and x[1].keys() == y[1].keys() and all(
        p == q or bo(p)[0] == bo(q)[0] and "" not in (bo(p)[1], bo(q)[1]) and _MOT in (bo(p)[1], bo(q)[1]) for p, q in ((x[1][c], y[1][c]) for c in x[1])) for x, y in zip(a, b))


def _doi_cot(k: dict, f, f_ds) -> dict:
    """Đổi mọi chữ cột của 01 phần, trừ địa chỉ ô (`_cac_o`): `f(cột, là cột cuối)`, `f_ds(các cột đem cộng)`."""
    k = copy.deepcopy(k)
    mot = lambda c, cuoi=False: chu_cot(f(cachtach._so_cot(c), cuoi))
    for m in (k, k.get("nhom_lap") or {}):
        m |= {x: mot(m[x], x == "cot_cuoi") for x in ("cot_dau", "cot_cuoi") if x in m}
    for m in (*(k.get("cot") or ()), *(q for x in _DK for q in k.get(x) or ()), k.get("truong_theo_nhan") or {}):
        m |= {x: mot(m[x]) for x in ("cot", "den_cot", "lay_cot", "cot_nhan", "cot_gia_tri") if m.get(x)}
    for q in k.get("quan_he") or ():
        q["ket"] = mot(q["ket"])
        q |= {x: f_ds(q[x]) if x != "tu" or q.get("phep") == "tong" else [mot(c) for c in q[x]] for x in ("tu", "cong", "tru") if x in q}
    return k


def _gon_cot(k: dict, g: Ngang) -> dict:
    def ds(cot):
        ra, trong = [], {}
        for c in cot:
            i = cachtach._so_cot(c)
            if g.d <= i < g.d + g.n * g.b:
                trong.setdefault((i - g.d) % g.b, set()).add(i)
            else:
                ra.append(chu_cot(g.gon(i)))
        if any(len(x) != g.n for x in trong.values()):          # tổng của vài ngày: chỉ đúng với tệp này
            raise _KhongLuu("giua_cum_ngay")
        return ra + [chu_cot(g.d + i) + "*" for i in sorted(trong)]
    k = copy.deepcopy(k)
    k["nhom_lap"]["cot_cuoi"] = chu_cot(g.d + g.n * g.b - 1)
    return _doi_cot(k, g.gon, ds)


def _mo_cot(k: dict, g: Ngang) -> dict:
    return _doi_cot(k, g.mo, lambda cot: [y for c in cot for y in ([chu_cot(cachtach._so_cot(c[:-1]) + i * g.b) for i in range(g.n)] if c[-1] == "*" else [chu_cot(g.mo(cachtach._so_cot(c)))])])


def _hang_mau(t: apcach._Trang, r: int, c1: int, c2: int, tien=frozenset(), lap=frozenset()) -> dict[str, str]:
    return {chu_cot(c): s for c, s in _chu_hang({c: x[0] for c, x in t.o.get(r, {}).items() if c1 <= c <= c2}, tien, lap).items()}


def _chu_hang(o: dict[int, str], tien, lap) -> dict[int, str]:
    """Chữ của 01 hàng tiêu đề. 02 cột tiền chỉ khác nhau ở loại tiền, đơn vị thì giữ nguyên chữ; các cột chỉ khác nhau ở con số ("GMV 2025", "GMV 2026")
    thì thêm thứ tự nhỏ đến lớn của con số: đổi chỗ 02 cột đó là khác bố cục. Cột lặp của bảng ngang (`lap`) không xét, ngày của nó đọc từ tiêu đề."""
    gon = {c: _bo_tien(s) for c, s in o.items() if c in tien}
    dem = Counter(gon.values())
    ra, nhom = {c: gon[c] if dem[gon.get(c)] == 1 else _mau(s) for c, s in o.items()}, {}
    for c, s in o.items():
        if c not in lap and "#" in (g := _bo_tien(s)):
            nhom.setdefault(g, {})[c] = [int(x) for x in re.findall(r"\d+", unicodedata.normalize("NFKC", s))]
    for ds in nhom.values():
        thu = sorted({tuple(x) for x in ds.values()})
        if len(thu) > 1:
            ra |= {c: f"{ra[c]}{_THU}{thu.index(tuple(x))}" for c, x in ds.items()}
    return ra


def _cot_lap(k: dict) -> frozenset[int]:
    if not (lap := k.get("nhom_lap")):
        return frozenset()
    d, c = cachtach._so_cot(lap["cot_dau"]), cachtach._so_cot(lap["cot_cuoi"])
    return frozenset(range(d, d + ((c - d) // lap["buoc"] + 1) * lap["buoc"]))


def _cot_tien(k: dict) -> frozenset[int]:
    lap = k.get("nhom_lap") or {}
    ra = {cachtach._so_cot(d["cot"]) for d in k.get("cot") or () if d["kieu"] == "tien"}
    if any(d["kieu"] == "tien" for d in lap.get("cot") or ()):
        ra |= _cot_lap(k)
    return frozenset(ra)


def _dau_hang(t: apcach._Trang, r: int, c1: int, c2: int) -> tuple[str, str] | None:
    """Chữ đầu tiên của hàng (mã băm), bỏ qua ô số."""
    return next(((chu_cot(c), bam(_bo_tien(x[0]))) for c, x in sorted(t.o.get(r, {}).items()) if c1 <= c <= c2 and x[1] == "chu" and re.search(r"[^\W\d_]", x[0])), None)


def _dau_trang(t: apcach._Trang, c1: int, c2: int) -> dict[tuple[str, str], list[int]]:
    """{chữ đầu hàng: các hàng} của cả trang, tính 01 lần cho mỗi khoảng cột."""
    if not hasattr(t, "dau_hang"):
        t.dau_hang = {}
    if (c1, c2) not in t.dau_hang:
        ra = t.dau_hang[c1, c2] = {}
        for r in t.hang:
            if d := _dau_hang(t, r, c1, c2):
                ra.setdefault(d, []).append(r)
    return t.dau_hang[c1, c2]


def _cot_khoi(k: dict) -> tuple[int, int]:
    return (cachtach._so_cot(k["cot_dau"]), cachtach._so_cot(k["cot_cuoi"])) if "cot_dau" in k else (0, 1 << 20)


def _cac_o(k: dict):
    """Mọi chỗ trong 01 phần có ghi địa chỉ ô: (mục chứa, khóa)."""
    lap, nhan = k.get("nhom_lap") or {}, k.get("truong_theo_nhan") or {}
    for m in (k.get("tien_ma") or {}, *(k.get("co_dinh_o") or ())):
        yield m, "o"
    for m in (*(k.get("cot") or ()), *(lap.get("cot") or ()), *(nhan.get("nhan") or ())):
        yield m, "he_so_o"
    for i in range(len(k.get("nam_thang_o") or ())):
        yield k["nam_thang_o"], i


def _ngang_tep(k: dict, t: apcach._Trang) -> Ngang | None:
    """Cụm cột ngày của phần `k` gọn được: AI khai đúng hết các nhóm ngày có ở hàng tiêu đề."""
    if not (g := ngang(k)) or (r := _hang_ngay(k)) not in (k.get("hang_tieu_de") or ()) or _so_nhom(t, r, g.d, g.b) != g.n:
        return None
    try:
        _gon_cot({x: y for x, y in k.items() if x != "hang_tieu_de"}, g)
        for r in k["hang_tieu_de"]:
            _hang_gon(t, r, *_cot_khoi(k), _cot_tien(k), g)
    except _KhongLuu:
        return None
    return g


class _KhongGon(Exception):
    """Phần `j` không gọn được cụm cột ngày: lưu đủ từng cột như bảng dọc."""


class _Luu:
    def __init__(self, bang: dict, ct: dict, bi_danh: dict | None, da_xem: dict | None = None):
        self.da_xem = da_xem or {}
        self.kiem = cachtach._Kiem(bang, bi_danh)
        self.trang = {id(t): apcach._Trang(t, t["ten"] or bannhin.TEN_CSV) for t in bang["sheet"] if t["hang"]}
        self.ct = copy.deepcopy(ct)

    def lay(self, ten: str) -> apcach._Trang:
        t = self.kiem.tim_trang(ten)
        if bannhin.ten_sach(t["ten"]) != t["ten"]:
            raise _KhongLuu("ten_trang")
        return self.trang[id(t)]

    def chay(self) -> dict:
        ct, vung = self.ct, []
        khoi = []
        for k in ct.get("khoi") or ():
            t = self.lay(k["sheet"])
            if k.get("hang_cuoi", 0) >= self.da_xem.get(t.t["ten"], 1 << 30):   # AI chỉ xem phần đầu: bảng là tới hết trang
                del k["hang_cuoi"]
            if k["khuon_dich"] == "bo_qua":
                td = k.get("hang_tieu_de") or ()
                vung += [(t, (r, *_cot_khoi(k), r)) for r in td] + [(t, (k["hang_dau"], *_cot_khoi(k), k.get("hang_cuoi") or t.hang[-1]))]
            else:
                khoi.append((k, t))
        for v in ct.get("vung_bo") or ():
            ten, dc = _tach_o(v["vung"])
            if dc != "ten_sheet":
                r1, c1, r2, c2 = _vung(dc)
                vung.append((self.lay(ten or v["sheet"]), (r1, c1, c2, r2)))
        if not khoi:
            raise _KhongLuu("khong_co_phan")
        self.khoi, self.ngang = khoi, [_ngang_tep(k, t) for k, t in khoi]
        while True:
            try:
                self.bo = bo = [x for t, v in vung for x in self._bo(t, v)]
                if len(bo) > VUNG_BO_TOIDA:
                    raise _KhongLuu("vung_bo_dai")
                self.cuoi = [self._cuoi(j) for j in range(len(khoi))]
                self.can = set()          # các phần có ô được lấy ở trên tiêu đề
                ra = [self._khoi(j) for j in range(len(khoi))]
                for j in self.can:
                    ra[j]["tren"] = self._tren(j)
                return {"ban": BAN, "loai_tep": ct.get("loai_tep"), "nguon_tep": ct.get("nguon_tep"), "khoi": ra, "vung_bo": bo}
            except _KhongGon as e:
                self.ngang[e.args[0]] = None

    def _doi(self, j: int, c: int, cuoi: bool = False) -> str:
        """Chữ cột trong bản lưu của cột `c`, theo cụm cột ngày của phần `j`."""
        try:
            return chu_cot(self.ngang[j].gon(c, cuoi) if self.ngang[j] else c)
        except _KhongLuu:
            raise _KhongGon(j) from None

    def _h0(self, j: int) -> int:
        return min(self.khoi[j][0].get("hang_tieu_de") or (0,))

    def _dau_tren(self, j: int) -> int:
        """Hàng đầu của chỗ nằm trên tiêu đề phần `j`: từ đầu trang, hoặc từ ngay sau bảng đứng trên nó."""
        cach = [q["cach"] for q in self.cuoi if q["kieu"] == "phan" and q["phan"] == j]
        return self._h0(j) + min(cach) if cach else 1

    def _tren(self, j: int) -> dict:
        t, h0, g = self.khoi[j][1], self._h0(j), self.ngang[j]
        try:
            return {str(r - h0): _cac_cot(t, r, g) for r in t.trong_khoang(self._dau_tren(j), h0 - 1)}
        except _KhongLuu:
            raise _KhongGon(j) from None

    def _bo(self, t, v) -> list[dict]:
        r1, c1, c2, r2 = v
        c2, ra, trong = min(c2, 16383), [], set()
        for j, (k, t2) in enumerate(self.khoi):    # cột cạnh bảng bị bỏ ("Ghi chú"): nhớ theo cột, chữ từng hàng không là mốc
            a, b = _cot_khoi(k)
            td, cuoi = k.get("hang_tieu_de") or (), min(k.get("hang_cuoi") or t2.hang[-1], self.da_xem.get(t2.t["ten"], 1 << 30))
            if t2 is t and td and r1 <= k["hang_dau"] and r2 >= cuoi and (c2 < a or c1 > b):
                h0 = min(td)
                tu = max(r1, h0)
                ra.append({"phan": j, "cot_dau": self._doi(j, c1), "cot_cuoi": self._doi(j, c2, True), "tu": tu - h0,
                           "tieu_de": [[r - h0, {self._doi(j, cachtach._so_cot(c)): s for c, s in _hang_mau(t, r, c1, c2).items()}] for r in range(tu, k["hang_dau"])]})
                trong.update(t.trong_khoang(tu, cuoi))
        co = [j for j, (_, t2) in enumerate(self.khoi) if t2 is t and (g := self.ngang[j]) and c1 <= g.d and g.d + g.n * g.b - 1 <= c2 < 16383]          # hàng bỏ dài hết bảng ngang: tệp sau dài theo số ngày
        for r in t.trong_khoang(r1, r2):
            if r not in trong and (d := _dau_hang(t, r, c1, c2)):
                j = max((j for j in co if self._h0(j) <= r), key=self._h0, default=co[0] if co else None)
                ra.append({"sheet": t.ten, "cot": d[0], "chu": d[1], "cot_dau": chu_cot(c1), "cot_cuoi": chu_cot(c2)}
                          | ({"theo": j, "cot": self._doi(j, cachtach._so_cot(d[0])), "cot_cuoi": self._doi(j, c2, True)} if j is not None else {}))
        return ra

    def _khoi(self, j: int) -> dict:
        k, t = self.khoi[j]
        k, g = copy.deepcopy(k), self.ngang[j]
        td = sorted(set(k.get("hang_tieu_de") or ()))
        c1, c2, tien, lap = *_cot_khoi(k), _cot_tien(k), _cot_lap(k)
        if not td or not any(_hang_mau(t, r, c1, c2) for r in td):
            raise _KhongLuu("khong_tieu_de")
        h0 = td[0]
        ra = {"sheet": t.ten, "tieu_de": [[r - h0, _hang_gon(t, r, c1, c2, tien, g) if g else _hang_mau(t, r, c1, c2, tien, lap)] for r in td], "hang_dau": k["hang_dau"] - h0,
              "cuoi": self.cuoi[j]} | ({"ngang": _hang_ngay(k) - h0} if g else {})
        if k["hang_dau"] <= td[-1]:
            raise _KhongLuu("hang_dau")
        self._chu(k)
        for m, khoa in _cac_o(k):
            o = m[khoa] if isinstance(khoa, int) else m.get(khoa)
            if not o or o == "ten_sheet":
                continue
            ten, dc = _tach_o(o)
            t2 = self.lay(ten) if ten else t
            if t2 is not t:
                r1, a, r2, b = _vung(dc)
                m[khoa] = {"sheet": t2.ten, "o": dc, "co": {str(r): sorted(chu_cot(c) for c in t2.o[r]) for r in t2.trong_khoang(r1, r2)[:50]}}
                continue
            x, cd, y, cc = _vung(dc)
            if y - x >= 10 ** 6 and cd != cc:           # cả vài cột
                if g:
                    raise _KhongGon(j)
                m[khoa] = {"cot": dc}
            elif y - x >= 10 ** 6 or x >= k["hang_dau"] and cd == cc and (y > x or m is k.get("tien_ma")):   # cả cột, vùng trong bảng: tệp sau dài ngắn khác
                m[khoa] = {"cot": self._doi(j, cd)}
            elif y < k["hang_dau"]:          # ô ở trên tiêu đề tính từ bảng đứng ngay dưới ô đó: bảng nằm giữa dài ngắn khác nhau
                a = min((a for a, (_, t2) in enumerate(self.khoi) if t2 is t and self._h0(a) > y), key=lambda a: (self._h0(a), a != j), default=j)
                a = j if x >= h0 or self._h0(a) == h0 else a
                m[khoa] = {"hang": [x - self._h0(a), y - self._h0(a)], "cot2": [self._doi(a, cd), self._doi(a, cc, cc > cd) + ("*" if cc > cd else "")]} | ({"phan": a} if a != j else {})
                if x < self._h0(a):
                    self.can.add(a)
                    if x < self._dau_tren(a):
                        raise _KhongLuu("o_trong_bang")
            else:
                raise _KhongLuu("o_trong_bang")
        for q in (k.get("nhom_lap") or {}).get("tieu_de") or ():
            if q["hang"] >= k["hang_dau"] or q["hang"] < self._dau_tren(j):
                raise _KhongLuu("o_trong_bang")
            if q["hang"] < h0:   # lấy ô ở trên tiêu đề: chỗ đó phải còn đúng hình cũ
                self.can.add(j)
            q["hang"] -= h0
        k = {x: y for x, y in k.items() if x not in ("ten", "ly_do", "sheet", "hang_tieu_de", "hang_dau", "hang_cuoi")}
        ra["ct"] = _gon_cot(k, g) if g else k
        return ra

    def _chu(self, k: dict) -> None:
        """Chữ trong điều kiện lọc: không lưu bí danh; "Tổng tháng 11" lưu thành bắt đầu bằng "Tổng tháng"."""
        for q in (q for m in _DK for q in k.get(m) or ()):
            if any(bannhin.MAU_BI_DANH.search(x) for x in (*q.get("gia_tri", ()), q.get("bo_dau_chu") or "")):
                raise _KhongLuu("ma_che")
            if q["phep"] in ("bang", "bat_dau") and all(re.search(r"\d", x) and len(re.split(r"\d", x)[0].strip()) >= 3 for x in q["gia_tri"]):
                q["phep"], q["gia_tri"] = "bat_dau", sorted({re.split(r"\d", x)[0].strip() for x in q["gia_tri"]})
        for m in (*(k.get("co_dinh_o") or ()), *((k.get("nhom_lap") or {}).get("tieu_de") or ()), *((k.get("truong_theo_nhan") or {}).get("nhan") or ())):
            if any(bannhin.MAU_BI_DANH.search(m.get(x) or "") for x in ("bo_dau_chu", "nhan")):
                raise _KhongLuu("ma_che")

    def _cuoi(self, i: int) -> dict:
        k, t = self.khoi[i]
        c1, c2 = _cot_khoi(k)
        r2 = k.get("hang_cuoi") or t.hang[-1]
        sau = next((r for r in t.trong_khoang(r2 + 1, t.hang[-1]) if any(c1 <= c <= c2 for c in t.o[r])), None)
        if sau is None:
            return {"kieu": "het"}
        for j, (k2, t2) in enumerate(self.khoi):
            if t2 is t and k2 is not k and (h := min(k2.get("hang_tieu_de") or (0,))) > r2 and max(c1, _cot_khoi(k2)[0]) <= min(c2, _cot_khoi(k2)[1]) and sau <= h:
                return {"kieu": "phan", "phan": j, "cach": sau - h}
        if d := _dau_hang(t, sau, c1, c2):
            if any(b.get("sheet") == t.ten and (b["cot"], b["chu"]) == d for b in self.bo):
                return {"kieu": "chu", "cot": self._doi(i, cachtach._so_cot(d[0])), "chu": d[1]}
            co_ngay = any(c1 <= c <= c2 and apcach._co_ngay(x) for c, x in t.o[sau].items())       # hàng số liệu: tên shop ở đó có thể nằm giữa bảng của tệp sau
            if not co_ngay and len([r for r in _dau_trang(t, c1, c2)[d] if r >= k["hang_dau"]]) == 1:         # nhãn riêng của hàng đó, như "Tổng"
                return {"kieu": "chu", "cot": self._doi(i, cachtach._so_cot(d[0])), "chu": d[1]}
        return {"kieu": "dem", "n": len(t.trong_khoang(sau, t.hang[-1]))}         # hàng dưới bảng không có nhãn riêng: tệp sau chừa đúng số hàng đó để hỏi lại


def _cac_cot(t: apcach._Trang, r: int, g: Ngang | None) -> list[str]:
    """Các cột có chữ ở 01 hàng trên tiêu đề, theo cột của bản lưu."""
    if not g:
        return sorted(chu_cot(c) for c in t.o[r])
    o, dau = _gon_o({c: ("x", "chu") for c in t.o[r]}, g)
    return sorted(chu_cot(g.gon(c)) + dau.get(c, "") for c in o)


def _cung_cot(a: dict, b: dict) -> bool:
    """`_cac_cot` của mọi hàng là một, `_MOT` như ở `cung`."""
    doi = lambda x: [[r, {c[:-2] if c[-2:] in (_MOI, _DAU, _MOT) else c: c for c in ds}] for r, ds in sorted(x.items())]
    return cung([[r, {c: "x" + (y[-2:] if y != c else "") for c, y in o.items()}] for r, o in doi(a)], [[r, {c: "x" + (y[-2:] if y != c else "") for c, y in o.items()}] for r, o in doi(b)])


def _tim_trang(trang: dict, ten: str):
    """Đúng tên; không có thì tên chỉ khác phần số ("T11" và "T12"), khi ra đúng 01 trang."""
    if ten in trang:
        return trang[ten]
    ds = [t for x, t in trang.items() if _mau(x) == _mau(ten)]
    if len(ds) != 1:
        raise _KhongLuu("trang")
    return ds[0]


def cac_trang(bang: dict) -> dict[str, apcach._Trang]:
    return {t["ten"] or bannhin.TEN_CSV: apcach._Trang(t, t["ten"] or bannhin.TEN_CSV) for t in bang["sheet"] if t["hang"]}


def _hang_tieu_de(t: apcach._Trang, tieu_de: list, c1: int, c2: int, tien, lap) -> list[int]:
    """Các hàng đầu của chỗ có đúng bộ tiêu đề; so trước 01 ô cho nhanh."""
    lech0, dau = next((lech, o) for lech, o in tieu_de if o)
    c0, chu = next(iter(dau.items()))
    c0, chu = cachtach._so_cot(c0), chu.split(_THU)[0]
    co = [r - lech0 for r in t.hang if (x := t.o[r].get(c0)) and chu in (_mau(x[0]), _bo_tien(x[0]))]
    return [r for r in co if all(_hang_mau(t, r + lech, c1, c2, tien, lap) == o for lech, o in tieu_de)]


def _cung_cach(khoi: list, i: int, j: int) -> bool:
    """02 bảng tiêu đề giống hệt có cùng cách đọc: ô lấy thêm nằm cùng chỗ so với bảng của nó, hoặc là đúng cùng 01 ô (loại tiền ở đầu trang)."""
    def tach(n):
        k, o = copy.deepcopy(khoi[n]["ct"]), []
        for m, x in _cac_o(k):
            y = m[x] if isinstance(x, int) else m.get(x)
            if isinstance(y, dict) and "hang" in y:
                o.append((y, {"phan": n} | y))
                m[x] = None
        return k, o
    (a, oa), (b, ob) = tach(i), tach(j)
    return a == b and len(oa) == len(ob) and all(x == y or x2 == y2 for (x, x2), (y, y2) in zip(oa, ob))


def _hang_ngang(t: apcach._Trang, k: dict) -> dict[int, Ngang]:
    """Như `_hang_tieu_de` cho bảng ngang: {hàng tiêu đề đầu: cụm cột ngày của tệp này}, đếm số nhóm ngày ở từng chỗ."""
    g0, ra = ngang(k["ct"]), {}
    for r in t.hang:
        if not (n := _so_nhom(t, r, g0.d, g0.b)):
            continue
        h, g = r - k["ngang"], Ngang(g0.d, g0.b, n)
        x = _mo_cot(k["ct"], g)
        try:
            if cung(k["tieu_de"], [[lech, _hang_gon(t, h + lech, *_cot_khoi(x), _cot_tien(x), g)] for lech, _ in k["tieu_de"]]):
                ra[h] = g
        except _KhongLuu:
            pass
    return ra


def _tim(mau: dict, bang: dict, trang: dict | None = None) -> dict:
    trang = trang or cac_trang(bang)
    ra, vt = {"loai_tep": mau.get("loai_tep"), "nguon_tep": mau.get("nguon_tep"), "khoi": [], "vung_bo": []}, []
    cum = []
    for i, k in enumerate(mau["khoi"]):
        t = _tim_trang(trang, k["sheet"])
        co = _hang_ngang(t, k) if "ngang" in k else {}
        h = [*co] if "ngang" in k else _hang_tieu_de(t, k["tieu_de"], *_cot_khoi(k["ct"]), _cot_tien(k["ct"]), _cot_lap(k["ct"]))
        cung_td = [j for j, y in enumerate(mau["khoi"]) if (y["sheet"], y["tieu_de"]) == (k["sheet"], k["tieu_de"])]          # nhiều bảng tiêu đề giống hệt ở 01 trang: đủ số bảng, cùng cách đọc thì ghép theo thứ tự
        if len(h) != len(cung_td) or not all(_cung_cach(mau["khoi"], i, j) for j in cung_td):
            raise _KhongLuu("tieu_de")
        h = sorted(h)[cung_td.index(i)]
        cach = [y["cuoi"]["cach"] for y in mau["khoi"] if y["cuoi"].get("phan") == i]
        if "tren" in k:
            try:
                if not _cung_cot(k["tren"], {str(r - h): _cac_cot(t, r, co.get(h)) for r in t.trong_khoang(h + min(cach) if cach else 1, h - 1)}):
                    raise _KhongLuu("tren_tieu_de")
            except _KhongLuu:
                raise _KhongLuu("tren_tieu_de") from None
        x = _mo_cot(k["ct"], co[h]) if h in co else copy.deepcopy(k["ct"])
        vt.append((t, h, *_cot_khoi(x)))
        cum.append((co.get(h), x))
    mo = lambda j, c, cuoi=False: chu_cot(cum[j][0].mo(cachtach._so_cot(c), cuoi)) if cum[j][0] else c
    for j, (k, (t, h, c1, c2)) in enumerate(zip(mau["khoi"], vt)):
        x = cum[j][1]
        x |= {"sheet": t.ten, "hang_tieu_de": [h + lech for lech, _ in k["tieu_de"]], "hang_dau": h + k["hang_dau"]}
        q = k["cuoi"]
        if q["kieu"] == "phan":
            if vt[q["phan"]][0] is not t or vt[q["phan"]][1] <= h:
                raise _KhongLuu("thu_tu")
            x["hang_cuoi"] = vt[q["phan"]][1] + q["cach"] - 1
        elif q["kieu"] == "chu":
            ds = [r for r in _dau_trang(t, c1, c2).get((mo(j, q["cot"]), q["chu"]), ()) if r >= x["hang_dau"]]
            if len(ds) > 1:
                raise _KhongLuu("duoi_bang")
            if ds:
                x["hang_cuoi"] = ds[0] - 1
        elif q["kieu"] == "dem" and q["n"] < len(t.hang):
            x["hang_cuoi"] = t.hang[-q["n"]] - 1
        if x.get("hang_cuoi", x["hang_dau"]) < x["hang_dau"] or x["hang_dau"] > t.hang[-1]:
            raise _KhongLuu("khong_co_hang")
        for m, khoa in _cac_o(x):
            o = m[khoa] if isinstance(khoa, int) else m.get(khoa)
            if not isinstance(o, dict):
                continue
            if "sheet" in o:
                t2 = _tim_trang(trang, o["sheet"])
                r1, _, r2, _ = _vung(o["o"])
                if o["co"] != {str(r): sorted(chu_cot(c) for c in t2.o[r]) for r in t2.trong_khoang(r1, r2)[:50]}:
                    raise _KhongLuu("o_trang_khac")
                m[khoa] = "'" + t2.ten.replace("'", "''") + "'!" + o["o"]
            elif "cot" in o:
                m[khoa] = o["cot"] if ":" in o["cot"] else mo(j, o["cot"])
            else:
                (a, b), (c, d), i = o["hang"], o["cot2"], o.get("phan", j)
                h1, c, d = vt[i][1], mo(i, c), mo(i, d.rstrip("*"), d[-1] == "*")
                if h1 + a < 1:
                    raise _KhongLuu("tren_tieu_de")
                m[khoa] = f"{c}{h1 + a}" + (f":{d}{h1 + b}" if (a, c) != (b, d) else "")
        for q in (x.get("nhom_lap") or {}).get("tieu_de") or ():
            q["hang"] += h
        ra["khoi"].append(x)
    for b in mau["vung_bo"]:
        if "phan" in b:
            t, h, *_ = vt[b["phan"]]
            a, z = mo(b["phan"], b["cot_dau"]), mo(b["phan"], b["cot_cuoi"], True)
            if any(_hang_mau(t, h + lech, cachtach._so_cot(a), cachtach._so_cot(z)) != {mo(b["phan"], c): s for c, s in o.items()} for lech, o in b["tieu_de"]):
                raise _KhongLuu("cot_canh")
            ra["vung_bo"].append({"sheet": t.ten, "vung": f"{a}{h + b['tu']}:{z}{ra['khoi'][b['phan']].get('hang_cuoi') or t.hang[-1]}"})
            continue
        try:
            t = _tim_trang(trang, b["sheet"])
        except _KhongLuu:   # trang ghi chú không còn thì thôi
            continue
        a, z, c = b["cot_dau"], b["cot_cuoi"], b["cot"]
        if (j := b.get("theo")) is not None:
            z, c = mo(j, z, True), mo(j, c)
        ra["vung_bo"] += [{"sheet": t.ten, "vung": f"{a}{r}:{z}{r}"} for r in _dau_trang(t, cachtach._so_cot(a), cachtach._so_cot(z)).get((c, b["chu"]), ())]
    return ra


def _gon(kq: dict) -> tuple:
    """Phần phải giống hệt giữa 02 lần áp. Bỏ số thứ tự phần: vùng "bo_qua" không nằm trong bản lưu."""
    return ([(k["trang"], k["khuon"], k["dong"], k["bo"]) for k in kq["khoi"] if k["khuon"] != "bo_qua"],
            sorted((q["ma"], q["trang"], q["hang"], q["cot"], q["so_dong"]) for q in kq["cau"]), kq["cot_vao"])


def luu(bang: dict, ct: dict, bi_danh: dict | None = None, shop_biet=(), da_xem: dict | None = None) -> tuple[dict | None, str]:
    """Cách tách vừa dùng cho `bang` → (bản lưu, "") hoặc (None, mã lý do không lưu được)."""
    try:
        mau = _Luu(bang, ct, bi_danh, da_xem).chay()
        lai = _tim(mau, bang)
    except _KhongLuu as e:
        return None, str(e)
    if _gon(apcach.ap(bang, ct, bi_danh, None, shop_biet, da_xem)) != _gon(apcach.ap(bang, lai, None, None, shop_biet)):
        return None, "khong_giong"
    return mau, ""


def dung(mau: dict, bang: dict, trang: dict | None = None) -> tuple[dict | None, str]:
    """Bản lưu áp cho tệp mới → (cách tách có số hàng của tệp mới, "") hoặc (None, mã lý do): khi đó AI đọc lại cả tệp."""
    if mau.get("ban") != BAN:
        return None, "ban_cu"
    try:
        return _tim(mau, bang, trang), ""
    except _KhongLuu as e:
        return None, str(e)


def tieu_de(bang: dict, ct: dict, bi_danh: dict | None = None) -> list[tuple[int, str, list, Ngang | None]]:
    """[(số thứ tự phần, tên trang để so, tiêu đề như trong bản lưu, cụm cột ngày)] của mọi phần có tiêu đề."""
    x, ra = _Luu(bang, ct, bi_danh), []
    for i, k in enumerate(x.ct.get("khoi") or (), 1):
        td = sorted(set(k.get("hang_tieu_de") or ()))
        if td and k["khuon_dich"] != "bo_qua":
            t = x.trang[id(x.kiem.tim_trang(k["sheet"]))]
            g = _ngang_tep(k, t)
            ra.append((i, _mau(t.ten), [[r - td[0], _hang_gon(t, r, *_cot_khoi(k), _cot_tien(k), g) if g else _hang_mau(t, r, *_cot_khoi(k), _cot_tien(k), _cot_lap(k))] for r in td], g))
    return ra
