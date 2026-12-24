"""Đọc số, ngày, loại tiền trong ô của tệp nạp (0.12.9 T129-H3; QĐ903, QĐ905, QĐ35).

Ô có đúng 01 cách đọc mới ra giá trị; còn lại trả mã lý do để hỏi người nạp. Không xóa dấu rồi ghép số ("4,7" không thành 47), không
tự đoán năm, thứ tự ngày / tháng, đơn vị nghìn. Số giữ bằng `Decimal`."""
from __future__ import annotations

import calendar
import datetime as dt
import re
import unicodedata
from collections import Counter
from decimal import Context, Decimal, InvalidOperation
from functools import lru_cache

from maychu.hethong.mohinh import docchu

# mã lý do
MO_HO = "mo_ho"          # dấu số có 02 cách đọc
LAN = "lan"              # cột lẫn 02 kiểu dấu số
DON_VI = "don_vi"        # ô tự ghi nghìn, triệu
LOI = "loi"              # không phải số / ngày, ô lỗi
THIEU_NAM = "thieu_nam"
DAO = "dao"              # ngày và tháng đảo được

SO_LE = {"VND": 0}       # số lẻ của đơn vị nhỏ nhất; loại khác: 02
_EXCEL = Context(prec=15)   # Excel chỉ giữ 15 chữ số; phần sau là lỗi số thực, không phải số trong tệp
_DON_VI = {"k": 1_000, "nghin": 1_000, "ngan": 1_000, "tr": 1_000_000, "trieu": 1_000_000, "ty": 1_000_000_000, "ti": 1_000_000_000}
_DUOI = re.compile(r"(?i)(?<=[\d\s])(k|nghìn|ngàn|triệu|tr|tỷ|tỉ)$")
_DEM = re.compile(r"(?i)\s*(?:đơn hàng|đơn|video|koc|lần|điểm|cái|sp)$")
_THAN = re.compile(r"[0-9]+(?:[.,][0-9]+)*")
_CACH = re.compile(r"[0-9]{1,3}(?:([ '’])[0-9]{3})(?:\1[0-9]{3})*(?:[.,][0-9]+)?")
_TRONG = frozenset(("", "-", "–", "—", "−"))
_TIEN_THEM = re.compile(r"\bringgit\b", re.I)
_NGHIN_DONG = re.compile(r"(?<![^\W\d_])(?:ng|tr)\.?đ(?![^\W\d_])", re.I)   # "ngđ", "trđ"
_DONG = re.compile(r"(?<![^\W\d_])đồng(?![^\W\d_])", re.I)
_NGAN = re.compile(r"([()\[\]{}:;=,/|]|\s[-–—]\s)")
_DOAN_DONG = re.compile(r"(?:.*(?<![^\W\d_]))?(?:(?:việt\s+nam|vn)\s+đồng|đồng\s+(?:việt\s+nam|vn)|(?:nghìn|ngàn|ng|triệu|tr|tỷ|tỉ)(?:\.\s*|\s+)đồng)[\s.]*"
                        r"|\s*(?:[-+−]?\d[\d.,\s]*)?đồng[\s.]*", re.I | re.S)
_KY_HIEU = re.compile(r"[$¥£€₩฿₱₫]")
# chỗ ghi đơn vị nghìn, triệu trong tiêu đề, ghi chú, sau khi `don_vi_trong` đổi chữ về dạng chung
_CHU_DV = {"nghìn": "nghin", "ngàn": "nghin", "triệu": "trieu", "tỷ": "tyy", "tỉ": "tyy", "nghin": "nghin", "trieu": "trieu", "ngan": "ngan", "ty": "ty", "ti": "ty"}
_CHU = re.compile(r"[^\W\d_]+")
_DAU_DOAN = r"(?:^|[()\[\]{}:;=,/|]|\s[-–—]\s)\s*"
_MA_TIEN = r"(?:dong|d|vnd|rm|myr|usd|ringgit)(?![^\W\d_])"
_DOAN_DV = re.compile(rf"\s*(?:{_MA_TIEN} )?(ngan|ty)(?: {_MA_TIEN})?[\s.]*")
_GHI_NGHIN = re.compile(rf"(?<![^\W\d_])nghin(?![^\W\d_])|(?<![^\W\d_])ngan dong(?![^\W\d_])|{_DAU_DOAN}ngan {_MA_TIEN}"
                        r"|(?<!\d)[x*]? ?1[.,]?000(?![\d.,]*\d)|(?<![\d.,])000(?!\d)"
                        r"|(?<![^\W\d_])ng[. ]*(?:d|dong|vnd)(?![^\W\d_])|[(\[/ ]k(?![^\W\d_])")
_GHI_TRIEU = re.compile(r"(?<![^\W\d_])(?:trieu|trd|tr|mil|million)(?![^\W\d_])|1[.,]?000[.,]?000|['’]000[.,'’]000")
_GHI_TY = re.compile(rf"(?<![^\W\d_])tyy {_MA_TIEN}|{_DAU_DOAN}ty {_MA_TIEN}|\((?:tyy|ty)\)")


def bo_dau(s) -> str:
    """Chữ thường, bỏ dấu tiếng Việt, gộp khoảng trắng: để so chữ."""
    s = unicodedata.normalize("NFD", str(s).casefold().replace("đ", "d"))
    return " ".join("".join(c for c in s if not unicodedata.combining(c)).split())


def tien_trong(s: str) -> set[str]:
    """Các loại tiền ghi trong chữ; "?" = có ký hiệu tiền nhưng nhiều nước dùng chung. Chữ "đồng" chỉ là VND ở đúng 03 dạng (QĐ50, QĐ919), tính theo
    đoạn chữ giữa các dấu ngăn: đoạn kết thúc bằng "Việt Nam đồng" / "đồng Việt Nam", kết thúc bằng nghìn, triệu, tỷ + "đồng", hoặc cả đoạn là "đồng", số + "đồng"."""
    s = unicodedata.normalize("NFC", s)
    if _DONG.search(s):
        s = "".join(x if _DOAN_DONG.fullmatch(x) else _DONG.sub(" ", x) for x in _NGAN.split(s))
    ra = {m for m, x in docchu._TIEN if x.search(s)} | ({"MYR"} if _TIEN_THEM.search(s) else set()) | ({"VND"} if _NGHIN_DONG.search(s) else set())
    return ra or ({"?"} if _KY_HIEU.search(s) else set())


def _thuong(s) -> str:
    return unicodedata.normalize("NFC", str(s)).casefold()


def don_vi_trong(s: str, khong_dau: bool = False) -> int:
    """Đơn vị ghi trong tiêu đề, ghi chú: 1.000, 1.000.000, 1.000.000.000; 1 = không ghi. Chỉ nhận chữ viết đúng dấu (nghìn, ngàn, triệu, tỷ, tỉ) và cách viết tắt;
    "ngắn", "ngân", "triều" không phải đơn vị. `khong_dau` = chỗ chỉ để ghi đơn vị ("ĐVT: …", ô AI chỉ ra): nhận cả nghin, trieu, và ngan, ty đứng riêng hoặc
    liền loại tiền."""
    def doi(m) -> str:
        b = bo_dau(m[0])
        return b if b not in _CHU_DV else "#" if b == m[0] and not khong_dau else _CHU_DV.get(m[0], "#")
    s = " ".join(_CHU.sub(doi, _thuong(s)).split())
    if khong_dau and (m := next((x for y in _NGAN.split(s) if (x := _DOAN_DV.fullmatch(y))), None)):
        return 1_000 if m[1] == "ngan" else 1_000_000_000
    return 1_000_000_000 if _GHI_TY.search(s) else 1_000_000 if _GHI_TRIEU.search(s) else 1_000 if _GHI_NGHIN.search(s) else 1


def don_vi_khong_dau(s: str) -> int:
    """Tiêu đề có chữ đơn vị viết không dấu ("RM ngan", "video ngan", "trieu dong"): đơn vị có thể có, chưa chắc; 1 = không có chữ nào như thế."""
    return max(don_vi_trong(s, True), 1_000 if "ngan" in _CHU.findall(_thuong(s)) else 1)


def so_excel(goc: str) -> Decimal | None:
    try:
        d = _EXCEL.create_decimal(goc)
    except (InvalidOperation, ValueError):
        return None
    return d if d.is_finite() else None


@lru_cache(maxsize=1 << 17)
def _go(v: str):
    """Chữ trong ô → (thân số, âm, đơn vị ghi trong ô, là phần trăm); None = không phải 01 số."""
    t = unicodedata.normalize("NFC", v)
    t = " ".join(re.sub("[−–]", "-", t).split())
    for _, x in docchu._TIEN:
        t = x.sub(" ", t, count=1)
    t = _KY_HIEU.sub(" ", t, count=1).strip()
    am = pt = False
    if t.startswith("(") and t.endswith(")"):
        am, t = True, t[1:-1].strip()
    if t.endswith("%"):
        pt, t = True, t[:-1].strip()
    t = _DEM.sub("", t)
    dv = 1
    if m := _DUOI.search(t):
        dv, t = _DON_VI[bo_dau(m[1])], t[:m.start()].strip()
    if t[:1] in "+-" and t or t.endswith("-"):
        if am or t[:1] in "+-" and t.endswith("-"):
            return None
        am, t = t[:1] == "-" or t.endswith("-"), (t[1:] if t[:1] in "+-" else t[:-1]).strip()
    if m := _CACH.fullmatch(t):   # "1 250,5": nghìn ngăn bằng dấu cách, dấu còn lại chỉ có thể là thập phân
        t = t.replace(m[1], "")
        return (t.replace(",", "."), am, dv, pt, True)
    return (t, am, dv, pt, False) if _THAN.fullmatch(t) else None


def _ro(t: str) -> tuple[Decimal, str | None] | None:
    """Thân số chỉ có 01 cách đọc → (số, dấu thập phân "." | "," | None); 01 dấu và đúng 03 số cuối → None. Sai dạng → ValueError."""
    d, c = t.count("."), t.count(",")
    if not d and not c:
        return Decimal(t), None
    if d and c:
        tp = "." if t.rfind(".") > t.rfind(",") else ","
        ng = "," if tp == "." else "."
        if t.count(tp) != 1 or not re.fullmatch(rf"\d{{1,3}}(?:{re.escape(ng)}\d{{3}})+{re.escape(tp)}\d+", t):
            raise ValueError
        return Decimal(t.replace(ng, "").replace(tp, ".")), tp
    s = "." if d else ","
    if d + c > 1:
        if not re.fullmatch(rf"\d{{1,3}}(?:{re.escape(s)}\d{{3}})+", t):
            raise ValueError
        return Decimal(t.replace(s, "")), "," if s == "." else "."
    a, b = t.split(s)
    if len(b) != 3 or len(a) > 3 or a.startswith("0"):
        return Decimal(f"{a}.{b}"), s
    return None


def la_so(x) -> bool:
    """Ô có mang số (kể cả số mơ hồ cách đọc)."""
    return x[1] == "so" and bool(x[0]) or x[1] == "chu" and any(c.isdigit() for c in x[0]) and _go(x[0]) is not None


class CotSo:
    """Đọc 01 cột số theo 01 quy ước của cả cột: ô rõ nghĩa quyết cách đọc ô mơ hồ (K8)."""

    def __init__(self, o, nguyen: bool = False, dau: str | None = None):
        """`o` = các ô của cột; `nguyen` = cột số đếm; `dau` = dấu thập phân người nạp đã chọn."""
        C = Counter()
        for x in o:
            if x[1] != "chu" or (g := _go(x[0])) is None or g[4]:
                continue
            try:
                q = _ro(g[0])
            except ValueError:
                continue
            if q is None:   # số đếm "1.250": đọc thập phân ra số lẻ, nên dấu đó chỉ có thể là dấu ngăn nghìn
                if nguyen and not g[0].endswith("000"):
                    C["," if "." in g[0] else "."] += 1
            elif q[1]:
                C[q[1]] += 1
        self.lan = len(C) > 1 and not dau
        self.dau = next(iter(C)) if len(C) == 1 else dau

    def doc(self, x) -> tuple[Decimal | None, str | None, int]:
        """→ (số, lý do phải hỏi, đơn vị ghi ngay trong ô). (None, None, 1) = ô trống."""
        v, k, goc = x
        if k == "so":
            if not v:
                return None, None, 1
            n = so_excel(goc or v)
            return (n, None, 1) if n is not None else (None, LOI, 1)
        if k != "chu":
            return None, LOI, 1
        if v.strip() in _TRONG:
            return None, None, 1
        g = _go(v)
        if g is None:
            return None, LOI, 1
        t, am, dv, pt, cach = g
        ly = None
        try:
            q = (Decimal(t), None) if cach else _ro(t)
        except (ValueError, InvalidOperation):
            return None, LOI, 1
        if q is not None:
            n = q[0]
            ly = LAN if self.lan and q[1] else None
        elif self.dau:
            n = Decimal(t.replace(self.dau, ".")) if self.dau in t else Decimal(t.replace(".", "").replace(",", ""))
        else:
            return None, MO_HO, dv
        n = -n if am else n
        return (n / 100 if pt else n), ly or (DON_VI if dv != 1 else None), dv


# ------------------------------------------------------------------ ngày
_THANG_ANH = {m: i for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
_GIO = re.compile(r"[ ,t]+\d{1,2}:\d{2}(?::\d{2}(?:\.\d+)?)?(?: ?[ap]m)?z?$")
_THU = re.compile(r"^(?:thu (?:hai|ba|tu|nam|sau|bay|[2-7])|chu nhat|cn|t[2-7]|(?:mon|tue|wed|thu|fri|sat|sun)[a-z]*)[ ,.\-]+")
_NAM_THANG = re.compile(r"(?:thang|month|\bth|\bt)[ .\-_]?0?(\d{1,2})(?!\d)|(?<!\d)0?(\d{1,2})[/.\-_](?=20\d\d(?!\d))|(?<!\d)20\d\d[/.\-_]0?(\d{1,2})(?!\d)")


def nam_thang(s: str) -> tuple[int | None, int | None]:
    """Năm, tháng ghi ở tiêu đề hay tên trang tính ("Tháng 11/2026")."""
    s = bo_dau(s)
    nam = {int(x) for x in re.findall(r"(?<!\d)(20\d\d)(?!\d)", s)}
    m = _NAM_THANG.search(s)
    th = int(next(g for g in m.groups() if g)) if m else 0
    return nam.pop() if len(nam) == 1 else None, th if 1 <= th <= 12 else None


def _ngay(y, m, d) -> str | None:
    """Ngày có thật, năm 2000 tới 2099 như các kỳ ở Kho sạch; năm khác là gõ nhầm, phải hỏi, không bỏ im lặng (QĐ956, QĐ990)."""
    try:
        return dt.date(y, m, d).isoformat() if 2000 <= y <= 2099 else None
    except ValueError:
        return None


@lru_cache(maxsize=1 << 17)
def _tach_ngay(v: str):
    """→ ("ro", năm | None, tháng, ngày) · ("hai", a, b, năm | None, có chữ "ngày" đứng trước) · ("le", số ngày) · None."""
    s = _GIO.sub("", _THU.sub("", bo_dau(v)))
    viet = s.startswith("ngay ")
    s = s.removeprefix("ngay ").strip()
    if not s.isascii():
        return None
    nam = lambda y: None if not y else int(y) + (2000 if len(y) == 2 else 0)
    if m := re.fullmatch(r"(\d{4})[-/.](\d\d?)[-/.](\d\d?)", s):
        return "ro", int(m[1]), int(m[2]), int(m[3])
    if m := re.fullmatch(r"(\d\d?) ?(?:thang|thg|th) ?\.?(\d\d?)(?:(?:,? nam |[/, \-]+)(\d{4}))?", s):
        return "ro", nam(m[3]), int(m[2]), int(m[1])
    if (m := re.fullmatch(r"(\d\d?)[ \-/]([a-z]{3})[a-z]*(?:[ ,\-/]+(\d{4}|\d\d))?", s)) and m[2] in _THANG_ANH:
        return "ro", nam(m[3]), _THANG_ANH[m[2]], int(m[1])
    if (m := re.fullmatch(r"([a-z]{3})[a-z]* (\d\d?)(?:, ?| )(\d{4})", s)) and m[1] in _THANG_ANH:
        return "ro", int(m[3]), _THANG_ANH[m[1]], int(m[2])
    if m := re.fullmatch(r"(\d\d?)([/.\-])(\d\d?)(?:\2(\d{4}|\d\d))?", s):
        return "hai", int(m[1]), int(m[3]), nam(m[4]), viet
    if m := re.fullmatch(r"\d\d?", s):
        return "le", int(s)
    return None


# ------------------------------------------------------------------ kỳ: 01 ngày, cả tuần, cả tháng
_KY = re.compile(r"(20[0-9]{2}|1999(?=-W52))-(?:([0-9]{2})(?:-([0-9]{2}))?|W([0-9]{2}))")      # 2000 tới 2099; 01/01/2000, 02/01/2000 thuộc tuần 52 của năm 1999


@lru_cache(maxsize=1 << 17)
def khoang(ky: str) -> tuple[str, str]:
    """(ngày đầu, ngày cuối) của 2026-11, 2026-W49 (tuần ISO, thứ Hai tới Chủ nhật), 2026-11-05. Sai dạng: ValueError."""
    m = _KY.fullmatch(ky) if isinstance(ky, str) else None
    if not m:
        raise ValueError("ky")
    nam, thang, ngay, tuan = (int(x) if x else None for x in m.groups())
    if tuan is not None:
        dau = dt.date.fromisocalendar(nam, tuan, 1)
        return dau.isoformat(), (dau + dt.timedelta(days=6)).isoformat()
    dau = dt.date(nam, thang, 1 if ngay is None else ngay)
    return dau.isoformat(), (dau if ngay is not None else dau.replace(day=calendar.monthrange(nam, thang)[1])).isoformat()


def la_ky(ky: str | None) -> bool:
    """Kỳ ghi được vào Kho sạch: 01 ngày, 01 tuần, 01 tháng."""
    try:
        return bool(khoang(ky))
    except (ValueError, TypeError):
        return False


def tuan_chong(khoa) -> set[tuple]:
    """`khoa` = {(…, kỳ)}: các khóa của tổng tuần có ngày chung với tổng tháng hoặc ngày có cùng phần đầu khóa. Cộng tổng thì phải bỏ chúng, nếu không 01 số vào 02 lần."""
    khac, ra = {}, set()
    for *dau, ky in khoa:
        if ky and "W" not in ky and la_ky(ky):
            khac.setdefault(tuple(dau), []).append(khoang(ky))
    for *dau, ky in khoa:
        if ky and "W" in ky and la_ky(ky):
            tu, den = khoang(ky)
            if any(a <= den and b >= tu for a, b in khac.get(tuple(dau), ())):
                ra.add((*dau, ky))
    return ra


def la_tong(ky: str) -> bool:
    """Số của cả tuần, cả tháng, không phải của 01 ngày."""
    return len(ky) != 10


def loai_ky(ky: str) -> str:
    return "ngay" if len(ky) == 10 else "tuan" if "W" in ky else "thang"


def tuan_cua(ngay: str) -> str:
    y, w, _ = dt.date.fromisoformat(ngay).isocalendar()
    return f"{y}-W{w:02d}"


def ky_cua(tu: str, den: str) -> str:
    """Khoảng ngày trong tệp → 01 ngày, trọn 01 tháng, đúng thứ Hai tới Chủ nhật; ngoài ra giữ "đầu/cuối" để xét tiếp."""
    return next((k for k in (tu, tu[:7], tuan_cua(tu)) if la_ky(k) and khoang(k) == (tu, den)), f"{tu}/{den}")


def dau_cuoi(ky: str) -> tuple[str, str] | None:
    """(ngày đầu, ngày cuối) của mọi dạng kỳ `CotNgay` đọc ra, kể cả "đầu/cuối"; chưa rõ khoảng ngày (số tuần, quý, năm) → None."""
    try:
        return khoang(ky)
    except ValueError:
        x = tuple(ky.split("/"))
        return x if len(x) == 2 and len(x[0]) == len(x[1]) == 10 else None


_ISO, _DM = r"(20\d\d)[-/.](\d\d?)[-/.](\d\d?)", r"(\d\d?)[/.\-](\d\d?)(?:[/.\-](20\d\d|\d\d))?"
_DOI = (re.compile(rf"(?<!\d){_ISO} ?- ?{_ISO}(?!\d)"), re.compile(rf"(?<!\d){_DM} ?- ?{_DM}(?!\d)"), re.compile(rf"(?<![\d/.\-])(\d\d?) ?- ?{_DM}(?!\d)"))
_QUANH = re.compile(r"[\s()\[\]:,;.\-]*(?:(?:(?:tuan|week|w)[ .\-]*(?:\d\d?(?!\d))?|tu ngay|tu|ngay|from|ky)[\s()\[\]:,;.\-]*)*")
_THANG = re.compile(r"(thang|thg|th|t|month)[ .\-_]?0?(\d\d?)(?:[ ,]*(?:nam |[/.\-_])? ?(20\d\d)|/([23]\d))?")
_TUAN = re.compile(r"(?:tuan|week|wk|w)[ .\-_]*(?:thu |so )?0?(\d\d?)(?:[ ,]*(?:nam |[/.\-_])? ?(20\d\d))?")
_KHAC = re.compile(r"(?:quy|quarter|q)[ .\-_]?(?:[1-4]|i{1,3}|iv)(?!\w).*|(?:ca )?nam 20\d\d|(?:nua|6 thang) .*20\d\d")


def tach_ky(v: str, loai: str | None = None):
    """Chữ nói về cả tháng, cả tuần, khoảng ngày → ("thang", năm | None, tháng) · ("tuan", năm | None, số tuần) · ("iso", năm, số tuần) · ("khoang", (năm, tháng,
    ngày), (năm, tháng, ngày), viết kiểu a/b) · ("khac", chữ): quý, năm · None. `loai` = cột đã khai là cột tháng hay cột tuần: nhận cả số đứng một mình,
    chữ dẫn đứng quanh."""
    s = re.sub(r"[‐-―−~→]", "-", bo_dau(v)).strip()
    s = re.sub(r"(?<=\d)\)? (?:den ngay|den|toi|to) (?=\d)", " - ", s)
    if not s.isascii():
        return None
    for i, mau in enumerate(_DOI):
        if (m := mau.search(s)) and (loai or _QUANH.fullmatch(s[:m.start()]) and _QUANH.fullmatch(s[m.end():])):
            g = [int(x) if x else None for x in m.groups()]
            nam = lambda y: y and y + 2000 * (y < 100)
            if i == 0:
                return "khoang", (g[0], g[1], g[2]), (g[3], g[4], g[5]), False
            if i == 1:
                return "khoang", (nam(g[2]), g[1], g[0]), (nam(g[5]), g[4], g[3]), True
            return "khoang", (nam(g[3]), None, g[0]), (nam(g[3]), g[2], g[1]), True
    if m := re.fullmatch(r"(20\d\d)[- ]?w(\d\d?)", s):
        return "iso", int(m[1]), int(m[2])
    if (m := _THANG.fullmatch(s)) and 1 <= int(m[2]) <= 12 and (loai == "thang" or m[3] or m[4] or m[1] != "t" or not 2 <= int(m[2]) <= 7):       # "T5" đứng một mình là thứ Năm hay tháng 5: chỉ nhận ở cột tháng
        return "thang", int(m[3]) if m[3] else 2000 + int(m[4]) if m[4] else None, int(m[2])
    if (m := re.fullmatch(r"0?(\d\d?)[/.\-](20\d\d)|(20\d\d)[/.\-]0?(\d\d?)", s)) and 1 <= int(m[1] or m[4]) <= 12:
        return "thang", int(m[2] or m[3]), int(m[1] or m[4])
    if (m := re.fullmatch(r"([a-z]{3})[a-z]*[ ,.\-/]*(20\d\d)" + (r"|([a-z]{3})[a-z]*(?:[\-/ ](\d\d))?" if loai == "thang" else ""), s)) and (ten := (m[1] or m[3])) in _THANG_ANH:
        return "thang", int(m[2]) if m[2] else 2000 + int(m[4]) if m[4] else None, _THANG_ANH[ten]
    if (m := _TUAN.fullmatch(s)) and 1 <= int(m[1]) <= 53:
        return "tuan", int(m[2]) if m[2] else None, int(m[1])
    if loai and (m := re.fullmatch(r"0?(\d\d?)", s)) and 1 <= int(m[1]) <= (12 if loai == "thang" else 53):
        return loai, None, int(m[1])
    if _KHAC.fullmatch(s) or loai and re.fullmatch(r"20\d\d", s):
        return "khac", " ".join(v.split())[:60]
    if loai == "thang" and not _tach_ngay(v) and (x := nam_thang(v))[1]:
        return "thang", *x
    return None


class CotNgay:
    """Đọc 01 cột ngày: thứ tự ngày / tháng xét cả cột; thiếu năm thì chỉ lấy năm có ghi trong tệp hoặc người nạp trả lời.

    Ô ghi cả tháng → "2026-11", cả tuần thứ Hai tới Chủ nhật → "2026-W49", khoảng ngày khác → "đầu/cuối", số tuần → "W49/2026" (mỗi nơi đánh số một kiểu: phải
    hỏi), quý, năm → "~" + chữ trong tệp (chưa ghi được)."""

    def __init__(self, o, nam: int | None = None, thang: int | None = None, thu_tu: str | None = None, nam_chac: bool = False, loai: str | None = None):
        """`thu_tu` = "dm" | "md" người nạp đã chọn; `nam_chac` = năm do người nạp trả lời, là năm của ngày đầu cột; `loai` = "thang" | "tuan" khi cột được
        khai là cột tháng, cột tuần."""
        self.nam, self.thang, self.chac, self.loai = nam, thang, nam_chac, loai
        dm = md = 0
        thieu, thang_ds, th_khoang = set(), [], set()
        for x in o:
            if x[1] not in ("chu", "so") or x[1] == "so" and not loai:
                continue
            g = self._ky(x)
            if g and g[0] == "thang" and g[1] is None and g[2] not in thang_ds[-1:]:
                thang_ds.append(g[2])
            if g and g[0] == "khoang" and g[3]:
                for _, b, a in g[1:3]:
                    dm += b is not None and a > 12 >= b
                    md += b is not None and b > 12 >= a
                if g[2][0] is None and g[1][0] is None and g[1][1]:
                    th_khoang.add(g[1][1])
            if g or x[1] != "chu" or not (g := _tach_ngay(x[0])):
                continue
            if g[0] == "hai":
                dm += g[1] > 12 >= g[2] or g[4]
                md += g[2] > 12 >= g[1]
                if g[3] is None:
                    thieu.add(x[0])
            elif g[0] == "ro" and g[1] is None:
                thieu.add(x[0])
        self.lan = bool(dm and md)
        self.thu_tu = thu_tu or ("dm" if dm and not md else "md" if md and not dm else None)
        # ngày không ghi năm trải từ tháng 12 sang tháng 01: 01 năm cho cả cột là sai
        th = {self._thang(_tach_ngay(v)) for v in thieu} | th_khoang
        self.qua_nam = {1, 12} <= th
        # cột tháng không ghi năm mà chạy tiếp từ tháng 12 sang tháng 01 đúng 01 lần: các tháng sau thuộc năm kế
        cat = [i for i in range(1, len(thang_ds)) if thang_ds[i] < thang_ds[i - 1]]
        self.nam_sau = set(thang_ds[cat[0]:]) if len(cat) == 1 and thang_ds[cat[0] - 1] == 12 and not set(thang_ds[:cat[0]]) & set(thang_ds[cat[0]:]) else set()

    def _ky(self, x):
        """`tach_ky` của 01 ô; cột ngày thường thì chữ đọc được là ngày luôn là ngày."""
        v = x[0].strip() if x[1] == "chu" else re.sub(r"\.0+$", "", x[0].strip())
        return None if v in _TRONG or not self.loai and _tach_ngay(v) else tach_ky(v, self.loai)

    def _thang(self, g) -> int:
        return g[2] if g[0] == "ro" or self.thu_tu != "md" else g[1]

    def _nam(self, thang: int) -> int | None:
        if self.qua_nam:
            return self.nam + (thang < 7) if self.chac else None
        return self.nam

    def _doc_ky(self, g) -> tuple[str | None, str | None]:
        """Chữ đã tách bằng `tach_ky` → (kỳ, lý do phải hỏi)."""
        if g[0] == "khac":
            return f"~{g[1]}", None
        if g[0] == "khoang":
            return self._doc_khoang(g)
        y = g[1] or self.nam
        if g[0] == "thang" and not g[1] and self.nam_sau:
            y = self.nam + (g[2] in self.nam_sau) if self.chac else None
        if y is None:
            return None, THIEU_NAM
        if g[0] == "tuan":
            return f"W{g[2]}/{y}", None
        if g[0] == "iso":
            try:
                return tuan_cua(dt.date.fromisocalendar(y, g[2], 1).isoformat()), None
            except ValueError:
                return None, LOI
        return f"{y}-{g[2]:02d}", None

    def _doc_khoang(self, g) -> tuple[str | None, str | None]:
        """Khoảng ngày: thiếu tháng, năm ở ngày đầu thì lấy theo ngày cuối; "02/11 - 08/11" chỉ có 01 cách đọc ra khoảng ngắn thì không phải hỏi."""
        thieu, ra = False, {}
        for thu in (self.thu_tu,) if self.thu_tu and g[3] else ("dm", "md") if g[3] else ("dm",):
            (y1, m1, d1), (y2, m2, d2) = g[1:3]
            if thu == "md":
                if m1 is None:
                    continue
                m1, d1, m2, d2 = d1, m1, d2, m2
            m1 = m1 or m2
            if not y1 and not y2:
                if (y1 := self._nam(m1)) is None:
                    thieu = thieu or m1 <= 12 and m2 <= 12
                    continue
            a, b = _ngay(y1 or y2 - (m1 > m2), m1, d1), _ngay(y2 or y1 + (m2 < m1), m2, d2)
            if a and b and a <= b:
                ra[a, b] = (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days
        gan = {k for k, n in ra.items() if n <= 30} or set(ra)
        return (None, DAO) if len(gan) > 1 else (ky_cua(*next(iter(gan))), None) if gan else (None, THIEU_NAM if thieu else LOI)

    def doc(self, x) -> tuple[str | None, str | None]:
        """→ (YYYY-MM-DD hoặc kỳ dài hơn, lý do phải hỏi). (None, None) = ô trống."""
        v, k, _ = x
        s = v.strip()
        if k == "ngay":
            m = re.match(r"(20\d\d-\d\d(?:-\d\d)?)(?![\d-])", s)
            return (m[1], None) if m else (None, LOI)
        if k == "loi":
            return None, LOI
        if s in _TRONG:
            return None, None
        if (k == "chu" or self.loai) and (g := self._ky(x)):
            return self._doc_ky(g)
        g = _tach_ngay(s if k == "chu" else re.sub(r"\.0+$", "", s))
        if g is None or k == "so" and g[0] != "le":
            return None, LOI
        if g[0] == "le":
            if not self.thang:
                return None, LOI
            g = ("ro", None, self.thang, g[1])
        if g[0] == "hai":
            _, a, b, y, viet = g
            thu = "dm" if a > 12 or viet and b <= 12 else "md" if b > 12 else self.thu_tu
            if thu is None and a != b:
                if y or self.nam:
                    return None, DAO
                return None, THIEU_NAM
            g = ("ro", y, *((a, b) if thu == "md" else (b, a)))
        _, y, m, d = g
        if not (1 <= m <= 12 and _ngay(2024, m, d)):
            return None, LOI
        y = y or self._nam(m)
        if y is None:
            return None, THIEU_NAM
        ra = _ngay(y, m, d)
        return (ra, None) if ra else (None, LOI)
