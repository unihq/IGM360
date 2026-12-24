"""Bản nhìn rút gọn của 01 tệp bảng để AI đọc bố cục (0.12.9; QĐ903, QĐ905, QĐ35, QĐ887).

AI chỉ chỗ, máy chép: bản này đủ để biết tệp là gì, tiêu đề, khối, hàng tổng ở đâu; không dùng để lấy số. Hàng lạ hiện đủ ô, hàng
cùng dạng gộp lại, kèm dạng giá trị từng cột. Nói rõ ô gộp, loại tiền ở định dạng ô, phần ẩn. Phần nào không vừa thì nêu tên ở
`chua_doc`, không cắt im lặng. Giá trị có thể là mật khẩu thay bằng "•••" hoặc bí danh "[mã che N]" chỉ ở bản này; bảng đã đọc và tệp gốc
giữ nguyên."""
from __future__ import annotations

import re
import unicodedata
from collections import Counter

from maychu.hethong.mohinh import docchu

DE_TOIDA = 30_000        # ký tự 01 đề gửi AI, gồm cả lời dặn
LOI_DAN_TOIDA = 8_300    # CTO đặt: phần dành cho lời dặn trong đề
O_DAI = 1_000            # CTO đặt: ô dài hơn thì ghi vào `chua_doc` (bản nhìn chỉ có phần đầu ô; máy vẫn giữ đủ)
CHE = "•••"
TEN_CSV = "(tệp CSV)"
# Các mức rút gọn: hàng đầu, hàng cuối, hàng mỗi dạng, ký tự mỗi ô, số vùng gộp nêu, gộp các cột liền nhau cùng dạng
_MUC = ((25, 8, 3, 80, 60, False), (12, 5, 2, 60, 30, False), (8, 3, 2, 40, 15, True), (4, 2, 1, 30, 8, True), (3, 1, 1, 16, 5, True))

# ------------------------------------------------------------------ che giá trị mật khẩu
# Chỉ các chữ này là nhắc tới mật khẩu (QĐ919): ô bắt đầu bằng, hết từ; hoặc cả ô đúng bằng. Mọi ô khác là chữ thường.
_DAU_MK = re.compile(r"(?:mật khẩu|password)(?![^\W_])")
_CA_O_MK = {"mật mã", "mat khau", "mat_khau", "matkhau"}
_DAU_O_MK = 80   # số ký tự đầu ô đủ để xét
_TU_NHAN = re.compile(r"(?:%s)(?![a-z0-9])" % "|".join((
    "stt", "ngay", "thang", "tuan", "nam", "date", "shop", "cua hang", "gian hang", "kenh", "san", "ma", "ten", "gmv", "doanh thu", "doanh so", "so don",
    "don", "quang cao", "chi phi", "phi", "ads", "roi", "roas", "aov", "koc", "video", "ty le", "huy", "hoan", "tong", "cong", "gia", "loi nhuan", "san pham",
    "so luong", "so tien", "tien", "ton", "tai khoan", "dang nhap", "user", "username", "email", "mail", "sdt", "dien thoai", "so dien thoai", "ghi chu",
    "ghi", "link", "nguoi", "trang thai", "vai tro", "quyen", "tinh trang", "note", "tiktok", "shopee", "loai", "nha cung cap", "muc dich")))
_DAU_GIATRI = re.compile(r"\s*[:=：]\s*\S")
# Chữ được đứng cạnh "mật khẩu" trong 01 tên cột; ngoài danh sách này coi như có thể là giá trị và che
_SAU_MK = re.compile(r"(?:s(?![a-z0-9]))?\d{0,2}[\s*:=：()/\-]*(?:(?:cua |cho )?(?:shop|cua hang|gian hang|kenh|san|dang nhap|tai khoan|email|mail|ung dung|app|web|seller|moi|cu|chinh|phu|hien tai))?[\s*:=：()]*")
BAN_CHE = 3     # đổi quy tắc che thì tăng 01: số bí danh lệch nên kết quả đọc cũ không dùng lại
MK_TRANG = 1_000_000    # CTO đặt: trang có nhắc mật khẩu nhiều chữ hơn thì không dò từng bí danh, coi hết là có thể là mật khẩu
NHAN_DAI = 30   # bảng luật che: phần chữ sau từ khóa dài hơn thì là câu ghi chú, không phải nhãn
MK_DAI = 500    # CTO đặt: ô có nhắc mật khẩu mà dài hơn thì che cả ô, không dò tiếp
# Tên cột chỉ có ở bảng số liệu: dấu hiệu chắc chắn đã sang bảng khác
_SO_LIEU = re.compile(r"[\s%(]*(?:ngay|gmv|doanh thu|doanh so|so don|quang cao|chi phi|so tien|so luong|ton kho|don gia|thanh tien|roi|roas|aov)(?![a-z0-9])")
# Tên cột, nhãn đầu hàng của số: số đứng dưới, đứng sau thì không che (trừ mã đơn, mã hàng)
_TEN_SO = re.compile(r"(?:(?:tong|cong) )?(?:ngay|thang|gmv|doanh thu|doanh so|so don|quang cao|chi phi|chi tieu|so tien|so luong|thanh tien|don gia|loi nhuan|phu cap|khau tru|luot xem|roi|roas|aov|cpc|cpm|cpa"
                     r"|luong co ban|thuc linh|thuc nhan|tam ung|bhxh|bhyt|date|spend|revenue|orders|impressions|clicks|views|amount|quantity|qty|price|cost)(?![a-z0-9])")
# Chữ chỉ số ngắn cũng là tên người, địa danh khi bỏ dấu (Huy, Thu, Tiến, Gia): tên cột chỉ gồm các chữ ở dòng 2, 3 và có ít nhất 01 chữ
# ở dòng 1 (đúng dấu) thì mới là tên của số. "Thu ngân", "Tổng đài", "KOC Lan" không phải.
_CHU_SO = frozenset("tổng cộng tiền phí giá vốn đơn hủy hu\u1ef7 thuế tồn thưởng hàng sàn sl ads koc video sđ dt gt qc cp".split())
_CHU_KEM = frozenset("""tong cong tien phi gia von don huy thue ton thuong hang san sl ads koc video chi thu hoan luong ban nhap mua kho cuoi dau ky doanh so luong quang cao
thang ngay tuan quy nam truoc sau gop rong rm myr vnd usd k nghin trieu dong dich vu van chuyen tra ve no co phai da chua d sd dt gt qc cp""".split())
# Tên sàn sau "mật khẩu": vẫn là tên cột cho các ô khác, nhưng có thể chính là mật khẩu nên che
_SAN_MK = re.compile(r"(?<![a-z])(?:tiktok|shopee|lazada|tiki|facebook|zalo|gmail|google)(?![a-z0-9])")
_NGAY_CHU = re.compile(r"\s*\d{1,4}[/.\-]\d{1,2}(?:[/.\-]\d{1,4})?(?:[ T]\d\d?:.*)?\s*")
# Từ hay đi liền với số trong bảng số liệu ("RM1,250", "T12/2026", "GMV(RM)"); không thêm tên sàn, "admin", "user"
_TU_SO = frozenset("""gmv nmv roas roi aov ctr cvr cpc cpm cpa cpo ads ad max gmvmax cads qc live video koc kol kocs aff affiliate cod dvvc vat thue sku top cot column
don so phi chi chiphi gia tien soluong sl sodon doanh thu doanhthu doanhso tong total sum tb avg ngay thang tuan quy nam thg ngaythang date day days week month year
quarter q t w wk n d h m y s cn am pm z gmt utc jan feb mar apr may jun jul aug sep sept oct nov dec january february march april june july august september october
november december mon tue tues wed thu thur thurs fri sat sun monday tuesday wednesday thursday friday saturday sunday rm myr vnd vn dong usd us sgd cny rmb thb idr php
eur gbp k tr trieu ty nghin ngan kg g gr ml l cm mm pcs cai chiec hop goi x p""".split())
_DAU_LA = re.compile(r"[@#!^~?=|\\<>{};'\"$`]")
_CUM_CHU = re.compile(r"[^\W\d_]+")
_MANH = re.compile(r"(?:(?!\s[-–]\s)[^\n\r/(),;:|])+")
_DON_VI_KEP = re.compile(r"\d\d?h\d\d?[mp]?(?:\d\d?s)?|\d{1,3}(?:x\d{1,3}){1,2}(?:cm|mm|m)?")   # 10h30m, 30x40x50cm

# Trang có nhắc mật khẩu: chữ, số ngoài các danh sách dưới đây thì che (lớp 2)
_TU_BIET = _CHU_KEM | frozenset("""stt tt gmv nmv thu don hang chi tieu tien ton gia thanh cong phu cap khau tru loi nhuan roi roas aov cpc cpm cpa ctr cvr kol xem thuan giam dat giao hien tai du kien muc
ke hoach thuc te ty le trung binh moi mot 1 vn xuat nop the hoa affiliate live tiktok shopee lazada shop no date day days time month week year order orders id sku code name product item qty quantity price unit
cost revenue sales sale amount total sum net gross fee fees tax discount status note notes remark channel platform store seller customer from to of the and by per
bao cao lieu bang bieu theo hop tiet danh sach lich su nhat thong tin ghi chu luu y ma ten pham mat loai nhom nhan vien khach nguoi trach quan trang thai tinh kenh gian cua
tai khoan dang nhap vai tro quyen user username email mail sdt dien thoai link dia nha cung van phien bat ket thuc ngung hoat dong con het cho xu ly nua dau vi tinh cot
tu toi den cac nguon dich tham sanh chenh lech tang phan tram trong ngoai bien hong voucher rut gmvmax max campaign chien clip creator booking mau qc dt sd gt sp cp ln tk diem
impression impressions click clicks view views gpm spend cancelled refund returned returns paid ban ra hanh""".split()) | {"anh"}
_TU_DON = frozenset("""stt tt kho ngay thang tuan nam quy ky huy date month week year shop store kenh san ma ten gmv nmv don ads roi roas aov cpc cpm cpa ctr cvr koc kol video live tong cong total sum gia von thue phi
tien sl ton luong thuong lai note status sku qty price revenue sales orders amount id user username email mail sdt link loai nguon qc dt sd diem spend impressions clicks views myr rm vnd usd sgd thb idr php cny
d tiktok shopee lazada tiki facebook""".split())
# Bỏ dấu thì trùng chữ khác (hoa, huy, san, mai): chỉ nhận khi đúng dấu
_TU_DAU = {"hoa": ("hóa", "ho\u00e1"), "huy": ("hủy", "hu\u1ef7"), "mai": ("mại",), "thu": ("thu", "thứ"), "san": ("sàn", "sản")}
_NAM, _NAM2, _D, _M = r"20(?:1[5-9]|2\d|3[0-5])", r"(?:1[5-9]|2\d|3[0-5])", r"(?:0?[1-9]|[12]\d|3[01])", r"(?:0?[1-9]|1[0-2])"
_GIO = r"\d\d?:[0-5]\d(?::[0-5]\d(?:\.\d{1,6})?)?(?:\s?[AP]M|Z)?"
_KH_TIEN = r"(?:RM|MYR|US\$|USD|\$|₫|VNĐ|VND|đồng|đ)"
_NGAN = r"(?:\d{1,3}(?:[.,]\d{3})+(?:[.,]\d{1,2})?|\d+[.,]\d{1,2})"
# Ngày, kỳ (năm 2015–2035 hoặc không ghi năm); tiền có ký hiệu và có dấu ngăn hay phần lẻ
_KY_TIEN = re.compile(r"(?<![^\s(,;:|])(?:" + "|".join((
    rf"(?:{_NAM}([/.\-]){_M}\1{_D}|{_D}([/.\-]){_M}\2(?:{_NAM}|{_NAM2})|{_M}([/\-]){_D}\3{_NAM}|{_D}[/\-]{_M})(?:[ T]{_GIO})?", rf"{_M}[/\-]{_NAM}", rf"{_NAM}[/\-]{_M}",
    rf"(?:tháng|thang|tuần|tuan|ngày|ngay|week|month|t|w)\s?\d{{1,2}}(?:\s?[-–]\s?t?\d{{1,2}})?(?:[/.\-]{_NAM}|/{_NAM2})?", rf"(?:quý|quy|q)\s?[1-4](?:[/.\-]{_NAM}|/{_NAM2})?", rf"(?:năm|nam|year)\s?{_NAM}",
    rf"[(\-]?{_KH_TIEN}\s?-?{_NGAN}\)?", rf"-?{_NGAN}\s?{_KH_TIEN}")) + r")(?![^\s),;:|])", re.I)
# Cả ô là 01 số, có thể kèm ký hiệu tiền, đơn vị
_SO_CHU = re.compile(rf"\s*[(\-]?\s*{_KH_TIEN}?\s*[(\-]?\d[\d\s.,/:()\-]*(?:%|{_KH_TIEN}|k|tr|triệu|tỷ|nghìn)?\s*\)?\s*", re.I)
_NGAN_DAU = re.compile(r"(\D*)(\d[\d.,]*\d)(\D*)")
SO_CHU_DAI = 60   # CTO đặt: chữ dài hơn thì không coi là 01 con số
_DAU_QUEN = re.compile(r"[\s%/().,:&+\-–#*₫$_]*")
MAU_BI_DANH = re.compile(r"\[mã che (\d+)\]")


class _BoKyTu(dict):
    """Bảng bỏ ký tự cho `str.translate`, mỗi ký tự chỉ xét 01 lần: dấu rời, và ký tự không nhìn thấy khi `an`."""

    def __init__(self, an: bool):
        super().__init__()
        self.an = an

    def __missing__(self, n: int):
        c = chr(n)
        self[n] = None if unicodedata.combining(c) or self.an and unicodedata.category(c) == "Cf" else n
        return self[n]


_BO_DAU, _BO_AN = _BoKyTu(False), _BoKyTu(True)


def _chuan(s: str) -> str:
    """Chữ thường, bỏ dấu, bỏ ký tự không nhìn thấy; giữ dấu câu."""
    if s.isascii():
        return s.lower()
    # bỏ dấu rời trước: chuỗi dài toàn dấu rời làm bước chuẩn hóa chậm hẳn
    return unicodedata.normalize("NFKD", s.translate(_BO_DAU).casefold().replace("đ", "d")).translate(_BO_AN)


def _la_nhan(s: str) -> bool:
    """Chữ là tên cột / nhãn quen thuộc: bắt đầu bằng 01 từ trong danh sách, không có chữ số."""
    if len(s) > 200:
        return False
    s = _chuan(s).strip(" \t%#*(:")
    return len(s) <= 60 and not re.search(r"[^a-z\s%/(),:₫]", s) and bool(_TU_NHAN.match(s))


def _tim_mk(s: str) -> tuple[int, int] | None:
    """Ô nhắc tới mật khẩu → (đầu, cuối) của từ khóa trong chữ gốc. So đúng dấu; hoa thường, khoảng trắng, dấu dựng sẵn hay dấu rời đều như nhau."""
    bd = len(s) - len(s.lstrip())
    cum: list[list] = []                                   # chữ cái kèm dấu rời của nó, chỗ bắt đầu
    for i, c in enumerate(s[bd:bd + _DAU_O_MK], bd):
        if cum and unicodedata.combining(c):
            cum[-1][0] += c
        else:
            cum.append([c, i])
    chu, vt = "", []
    for n, (x, _) in enumerate(cum):
        for c in unicodedata.normalize("NFKC", x).casefold():
            if unicodedata.category(c) == "Cf" or c.isspace() and (not chu or chu[-1] == " "):
                continue
            chu += " " if c.isspace() else c
            vt.append(n)
    if m := _DAU_MK.match(chu):
        sau = vt[m.end() - 1] + 1
        return cum[vt[0]][1], cum[sau][1] if sau < len(cum) else min(len(s), bd + _DAU_O_MK)
    return (cum[vt[0]][1], len(s.rstrip())) if chu.strip() in _CA_O_MK and len(s) - bd <= _DAU_O_MK else None


def _sau_ngan(sau: str) -> bool:
    """Phần sau từ khóa ngắn, không chữ số, không dấu câu, không phải giá trị ngay sau dấu hai chấm: cả ô vẫn là nhãn ("Mật khẩu file")."""
    x = sau.strip()
    return len(x) <= NHAN_DAI and not re.search(r"[\d,;.!?]", x) and not _DAU_GIATRI.match(sau)


def _nhan_mk(s: str) -> tuple[str, bool] | None:
    """Ô có nhắc tới mật khẩu → (chữ đã che, nhãn chắc hay không); không → None. Nhãn chắc = sau từ khóa chỉ có chữ hay đi kèm ở tên cột,
    hoặc phần sau ngắn (`_sau_ngan`); ghi chú trong ngoặc ở cuối thì bỏ qua khi xét. Chỉ nhãn chắc mới làm che các ô khác."""
    m = _tim_mk(s)
    if not m:
        return None
    if len(s) > MK_DAI:
        return CHE, False
    sau = s[m[1]:]
    if _SAU_MK.fullmatch(_chuan(sau)) and not _DAU_GIATRI.match(sau):   # sau dấu hai chấm là giá trị, dù chữ là gì
        return s, True
    gon = _chuan(sau)
    gon = re.sub(r"\s*\([^()]*\)\s*$", "", gon) if not _DAU_GIATRI.match(gon) else gon   # "Mật khẩu (đổi hằng tháng)"
    return s[:m[1]] + (": " if _DAU_GIATRI.match(sau) else " ") + CHE, _sau_ngan(gon) or bool(_SAU_MK.fullmatch(" ".join(_SAN_MK.sub(" ", gon).split())))


class _BiDanh:
    """Bí danh "[mã che N]" cho chữ trông giống mật khẩu, mã, tên viết liền: cùng chữ trong cả tệp thì cùng số, để AI vẫn thấy ô nào
    trùng nhau. Chữ thật chỉ ở máy (`that`). Số nào tệp đã có sẵn chữ giống hệt thì bỏ qua."""

    def __init__(self, bang: dict):
        self.co = {int(n) for t in bang["sheet"] for _, h in t["hang"] for x in h.values() if "che" in x[0] and "[" in x[0]
                   for n in re.findall(r"\[ma che (\d{1,9})\]", _chuan(x[0]))}
        self.so, self.that, self.nho, self.nho_ds, self.nho_tu, self.n = {}, {}, {}, {}, {}, 0
        self.dau, self.trang_mk = {}, set()    # bí danh → (trang, ô) gặp đầu tiên; chữ của các trang có nhắc mật khẩu

    def dat(self, chu: str) -> str:
        if chu not in self.so:
            self.n += 1
            while self.n in self.co:
                self.n += 1
            self.so[chu] = f"[mã che {self.n}]"
            self.that[self.so[chu]] = chu
        return self.so[chu]

    def theo_dang(self, s: str) -> str:
        """Che theo hình dạng từng chữ, mọi trang tính, mọi ô: không cần biết tên cột."""
        if s not in self.nho:
            self.nho[s] = re.sub(r"\S{3,}", lambda m: self.dat(m[0]) if _giong_ma(m[0]) else m[0], s)
        return self.nho[s]

    def theo_danh_sach(self, s: str) -> str:
        """Trang có nhắc mật khẩu: xét từng mảnh (tách ở xuống dòng, " - " và / ( ) , ; : |). Ngày, kỳ, tiền thì hiện; mảnh chỉ gồm từ đã
        biết thì hiện; mảnh có từ 03 từ đã biết và chiếm từ một nửa thì hiện các từ đó, cụm lạ thành bí danh; còn lại che cả mảnh."""
        if s not in self.nho_ds:
            giu = []

            def cat(m):   # chỗ được giữ tạm thay bằng 01 ký tự riêng để không bị tách đôi
                giu.append(m[0])
                return chr(0xE000 + len(giu) - 1)
            if len(s) > O_DAI or _RIENG.search(s):
                self.nho_ds[s] = self.dat(s)
            else:
                x = _MANH.sub(lambda m: self._manh(m[0], giu), _KY_TIEN.sub(cat, s))
                if CHE in x:
                    x = re.sub(rf"{CHE}(?:[\s.,/\-–:]*{CHE})+", CHE, x)
                self.nho_ds[s] = _tra(x, giu)
        return self.nho_ds[s]

    def loai(self, t: str) -> int | None:
        if t not in self.nho_tu:
            self.nho_tu[t] = _loai_tu(t)
        return self.nho_tu[t]

    def _manh(self, m: str, giu: list[str]) -> str:
        x = m.strip(" \t-–")
        if not x:
            return m
        tu = x.split()
        loai = [self.loai(t) for t in tu]   # số từ đã biết; None = số nhỏ, năm; -1 = lạ
        chu = [y for y in _CUM_TU.findall(x) if y.isalpha()]
        ky = sum(len(g.split()) for i, g in enumerate(giu) if chr(0xE000 + i) in x) if giu else 0
        if not chu and not ky:
            return m.replace(x, CHE if re.search(r"\d", x) else self.dat(x)) if _CUM_TU.search(x) or not _DAU_QUEN.fullmatch(x) else m
        if -1 not in loai and (len(chu) > 1 or None not in loai and all(_chuan(y) in _TU_DON for y in chu)):
            return m
        biet = sum(n for n in loai if n and n > 0) + ky
        if biet < 3 or biet * 2 < biet + sum(n in (None, -1) for n in loai):
            return m.replace(x, self.dat(_tra(x, giu)))
        ra, la = [], []
        for t, n in [*zip(tu, loai), ("", 0)]:
            if n in (None, -1):
                la.append(t)
                continue
            if la:
                ra.append(self.dat(" ".join(la)))
                la = []
            ra.append(t)
        return m.replace(x, " ".join(ra).strip())


def _don_vi(c: str, cum: list[str]) -> bool:
    """Mọi cụm chữ cái là từ hay đi liền với số ("RM1250", "T10-T12/2026"), trừ kiểu xen kẽ của mật khẩu máy sinh ("k7m2x9")."""
    if not _TU_SO.issuperset(cum):
        return False
    if len({x for x in cum if len(x) == 1}) > 2:
        return False
    for x in re.split(r"[\W_]+", c):
        k = _CUM_CHU.findall(x)
        if (len(k) > 2 or sum(len(y) == 1 for y in k) > 1) and not _DON_VI_KEP.fullmatch(x):
            return False
    return True


def _ten_cua_so(s: str) -> bool:
    c = _chuan(s).strip(" \t\r\n%(*:=-")
    if _TEN_SO.match(c):
        return True
    ds = _CUM_CHU.findall(unicodedata.normalize("NFC", s[:200]).lower())
    return bool(ds) and not _CHU_SO.isdisjoint(ds) and _CHU_KEM.issuperset(map(_chuan, ds))


def _giong_ma(tu: str) -> bool:
    """Từ 6 ký tự, có chữ cái kèm chữ số hoặc dấu lạ; trừ khi mọi cụm chữ cái đều là từ hay đi liền với số ở bảng số liệu."""
    if len(tu) < 6 and tu.isascii() or tu.isalpha():
        return False
    c = _chuan(tu).strip("*#.,;:()[]\"'")
    if len(c) < 6 or not (cum := _CUM_CHU.findall(c)):
        return False
    la = _DAU_LA.findall(c)
    return bool(la or re.search(r"\d", c)) and not (all(x == "$" for x in la) and _don_vi(c, cum))


_CUM_TU, _RIENG = re.compile(r"[^\W_\ue000-\uf8ff]+"), re.compile("[\ue000-\uf8ff]")


def _tra(s: str, giu: list[str]) -> str:
    """Đưa chữ được giữ về chỗ cũ."""
    return _RIENG.sub(lambda m: giu[ord(m[0]) - 0xE000], s) if giu else s


def _biet(tu: str) -> bool:
    c = _chuan(tu)
    return c in _TU_BIET and (c not in _TU_DAU or unicodedata.normalize("NFC", tu).lower() in _TU_DAU[c])


def _loai_tu(t: str) -> int | None:
    """01 chữ giữa hai dấu cách → số từ đã biết trong đó; None = số nhỏ, năm; -1 = lạ."""
    if t.isalpha():
        return 1 if _biet(t) else -1
    ds = _CUM_TU.findall(t)
    if not _DAU_QUEN.fullmatch(_RIENG.sub("", _CUM_TU.sub("", t))):
        return -1
    if len(ds) == 1 and re.fullmatch(rf"[0-9]{{1,2}}|{_NAM}", ds[0]):
        return None
    return len(ds) if all(map(_biet, ds)) else -1


def _la_so_chu(v: str) -> bool:
    return len(v) <= SO_CHU_DAI and bool(_SO_CHU.fullmatch(v))


def _dang_so(v: str) -> str:
    """Dạng dấu ngăn của số đã che ("0.000,00"), để vẫn biết dấu chia của tệp; không cho biết chữ số nào."""
    m = _NGAN_DAU.fullmatch(v.strip())
    return " " + re.sub(r"\d+", lambda q: "0" * min(len(q[0]), 3), m[2]) if m and re.search(r"[.,]", m[2]) else ""


def ten_sach(ten: str) -> str:
    """Tên tệp, tên trang tính để ghi vào đề: che phần có thể là mật khẩu."""
    m = _nhan_mk(ten)
    return m[0] if m else ten


def _che(t: dict, bd: _BiDanh) -> tuple[list, list[str]]:
    """Hàng của trang tính sau khi che, và các ô có nhắc mật khẩu. Không rõ thì che. Vị trí ô quyết định trước, hình chữ xét sau: ô nằm
    trong vùng của lớp 1 luôn che, không miễn loại chữ nào. Ba lớp, chạy lần lượt:
    1. Nhãn chắc ("Mật khẩu shop") che mọi ô bên dưới bề rộng của nó, qua cả hàng trống, tới khi có hàng trống ngăn rồi gặp hàng
       tiêu đề bảng số liệu, hoặc gặp ngay hàng đủ điều kiện `bang_moi`; và mọi ô bên phải ở hàng của nó, hàng trong vùng gộp dọc, các hàng sau khi ô dưới nhãn còn
       trống (tới hàng trống), trừ hàng tiêu đề của bảng có số bên dưới (`hang_td`). Tên trang tính có nhắc mật khẩu: che cả trang tới hàng tiêu đề bảng số liệu.
    2. Trang có nhắc mật khẩu: chỉ hiện tên cột ở hàng tiêu đề (kể cả tên lạ, nếu hàng đó không nhắc mật khẩu), chữ thuộc bảng từ, ngày và kỳ, tiền, số có tên cột
       hay đầu hàng là tên của số. Chữ khác thành bí danh, số khác che giá trị, vẫn ghi là số.
    3. Trang không nhắc mật khẩu: chữ có hình dạng giống mật khẩu, mã → bí danh."""
    nho: dict[str, tuple] = {}

    def co_so(x) -> bool:
        return bool(x) and (x[1] == "so" or x[1] == "chu" and _la_so_chu(x[0]))

    def bang_moi(h, x_, duoi) -> bool:
        """Hàng chắc chắn là tiêu đề bảng số liệu nằm sát dưới khối mật khẩu, đủ cả: từ 03 ô, ô nào cũng là tên cột đã biết; có cột
        ngày; từ 02 tên của số khác nhau; hàng ngay dưới có ngày hợp lệ ở cột ngày và có số ở mọi cột số. Thiếu 01 điều thì không."""
        if len(h) < 3 or sum(m[3] for m in x_.values()) < 3 or not all(m[4] and not m[0] for m in x_.values()):
            return False
        ngay = {c for c in h if re.match(r"\W*ngay(?![a-z0-9])", _chuan(h[c][0]))}
        so = {c: _chuan(h[c][0]).strip() for c, m in x_.items() if m[3] and c not in ngay}
        return bool(ngay) and len(set(so.values())) >= 2 \
            and all(c in duoi and duoi[c][1] in ("ngay", "chu") and _KY_TIEN.fullmatch(duoi[c][0].strip()) and re.search(_NAM + r"|/\d\d$", duoi[c][0]) for c in ngay) \
            and all(co_so(duoi.get(c)) for c in so) and all(bd.theo_danh_sach(x[0]) == x[0] for x in h.values())

    def xet(x):   # (nhắc mật khẩu, nhãn quen, tên cột số liệu, tên của số, có chữ cái, là ngày)
        if x[1] != "chu":
            return None, False, False, False, False, x[1] == "ngay"
        if x[0] not in nho:
            c = _chuan(x[0][:200])
            la = bool(re.search(r"[@#!^~?=|\\<>{};]", c.lstrip("#* "))) or any(map(_giong_ma, x[0][:200].split()))   # "cpc@3485" không phải tên cột
            nho[x[0]] = (_nhan_mk(x[0]), _la_nhan(x[0]), not la and bool(_SO_LIEU.match(c)), not la and _ten_cua_so(x[0]),
                         not re.fullmatch(r"[\d\s.,/\-:]*", x[0]) and not _la_so_chu(x[0]), bool(_NGAY_CHU.fullmatch(x[0])))
        return nho[x[0]]

    ca_trang = bool(_tim_mk(t["ten"]))
    if not ca_trang and not any(xet(x)[0] for _, h in t["hang"] for x in h.values()):
        return [(r, {c: (bd.theo_dang(x[0]), "chu", x[2]) if x[1] == "chu" else x for c, x in h.items()}) for r, h in t["hang"]], []
    bd.trang_mk.update(x[0] for _, h in t["hang"] for x in h.values())
    gop = {(r1, c1): (r2, c2) for r1, c1, r2, c2 in t["gop"]}
    dang, ben, ra, cho, truoc, rong = set(), [], [], [], 0, 1 + max((c for _, h in t["hang"] for c in h), default=0)
    ten_cot, dung_ten = {}, True   # cột → tên của số; tên cột còn dùng được
    for i, (r, h) in enumerate(t["hang"]):
        x_ = {c: xet(x) for c, x in h.items()}
        duoi = t["hang"][i + 1][1] if i + 1 < len(t["hang"]) and t["hang"][i + 1][0] == r + 1 else {}
        la_mk, cach, truoc = {c: m[0] for c, m in x_.items() if m[0]}, r > truoc + 1, r
        toan_chu = all(m[4] for m in x_.values())
        sl = len({h[c][0] for c, m in x_.items() if m[2]}) if toan_chu else 0
        if sl >= 2 and (sl == len(h) or sum(m[1] for m in x_.values()) >= 3):   # tiêu đề của bảng số liệu
            ca_trang = False
            if cach:
                dang -= set(range(min(h), max(h) + 1)) - set(la_mk)
        if (dang or ca_trang) and bang_moi(h, x_, duoi):
            ca_trang = False
            dang -= set(range(min(h), max(h) + 1))
        # tiêu đề của bảng có số ngay bên dưới: cột mật khẩu chỉ che bên dưới; tên cột lạ hiện, trừ khi chính hàng này nhắc mật khẩu
        hang_td = toan_chu and len(h) >= 3 and sum(m[3] for m in x_.values()) >= 2 and len({_chuan(h[c][0]).strip() for c, m in x_.items() if m[3] and not m[0]}) >= 2 \
            and any(x[1] == "ngay" or co_so(x) for x in duoi.values())
        dung_ten = (dung_ten and not cach) or any(m[3] or m[5] for m in x_.values())
        ten_cot.update({c: m[3] for c, m in x_.items() if m[1] or m[3] or toan_chu and len(h) > 1})
        ben = [b for b in ben if r <= b[1] or not cach and b[0] not in h]   # (cột nhãn, hàng cuối vùng gộp dọc)
        # bảng tài khoản: nhãn mật khẩu thứ hai trở đi ở cùng hàng vẫn là tên cột (mọi ô là nhãn quen, dưới mỗi nhãn đều có ô); ô khác thì che
        nhieu_nhan = len(h) >= 3 and all(m[0] or m[1] for m in x_.values()) and all(c in duoi and not xet(duoi[c])[0] for c in la_mk)
        moi, cot, them = dict(h), sorted(h), []
        for j, c in enumerate(cot):
            v, k, goc = h[c]
            trong_vung = ca_trang or c in dang or any(c > b[0] for b in ben) or bool(them) and not (nhieu_nhan and c in la_mk)
            if trong_vung:
                moi[c] = CHE, "chu", CHE
            if c in la_mk:
                chu, chac = la_mk[c]
                if not trong_vung:
                    moi[c] = chu, "chu", chu
                    cho.append(f"{docchu.chu_cot(c)}{r}")
                if chac:   # đã che thì vẫn có thể là nhãn của các ô khác
                    r2, c2 = gop.get((r, c), (r, c))
                    dang.update(range(c, c2 + 1 if c2 > c else cot[j + 1] if j + 1 < len(cot) else rong))
                    if not hang_td:
                        them.append((c, r2))
            elif trong_vung:
                pass
            elif not v.strip():
                pass
            elif hang_td and la_mk:   # mật khẩu có thể nằm ngay cạnh nhãn: chỉ hiện ô mà cả ô là tên cột đã biết, tên sàn
                if re.search(r"\d", v) or bd.theo_danh_sach(v) != v:
                    moi[c] = bd.dat(v), k, goc
            elif k == "ngay" or k == "loi":
                if not (_KY_TIEN.fullmatch(v.strip()) if k == "ngay" else v.startswith("#")):
                    moi[c] = CHE, k, CHE
            elif k == "so" or _la_so_chu(v):
                if k == "chu" and _KY_TIEN.fullmatch(v.strip()) or k == "so" and docchu.tien_o(t, r, c):
                    continue
                if "/" in v or ":" in v or not (dung_ten and ten_cot.get(c) or j and not la_mk and x_[cot[0]][3]):
                    moi[c] = CHE, "so" if k == "so" else "chuso" + _dang_so(v), CHE
            elif not (hang_td and len(v) <= 40 and not re.search(r"\d", v) and not _giong_ma("".join(v.split()))):
                moi[c] = bd.theo_danh_sach(v), k, goc
        ben += them
        ra.append((r, moi))
    return ra, cho


# ------------------------------------------------------------------ dạng giá trị
_TONG = re.compile(r"(?i)\s*(tổng|cộng|tong|cong|total|sum|tháng|tuần|quý|trung bình|tb\b|ghi chú|lưu ý|l[uũ][yỹ] kế|shop|kênh|cửa hàng)")


def _dang(v: str, k: str) -> str:
    if k == "loi":
        return "LỖI"
    if k == "so":
        return "số Excel"
    if k == "ngay":
        return "ngày Excel"
    if v == CHE:
        return "chữ-số ĐÃ CHE" + k[5:] if k.startswith("chuso") else "ĐÃ CHE"
    if MAU_BI_DANH.fullmatch(v):
        return "MÃ CHE"
    if len(v) > 60:
        return "chữ"
    if re.fullmatch(r"\d{4}-\d\d?-\d\d?", v):
        return "nnnn-tt-dd"
    if re.fullmatch(r"\d{1,2}[/.\-]\d{1,2}[/.\-]\d{2,4}", v):
        return "00/00/nnnn"
    if re.fullmatch(r"\d{1,2}/\d{1,2}", v):
        return "0/0"
    if re.fullmatch(r"\d{15,}", v):
        return "MÃ-SỐ-DÀI"
    m = re.fullmatch(r"([^\d\s.,()\-]{0,4})\s*[(\-]?\s*([\d.,]*\d)\s*\)?\s*([^\d\s]{0,6})", v)
    if m:
        return f"chữ-số {m[1]}" + re.sub(r"\d+", lambda q: "0" * min(len(q[0]), 3), m[2]) + m[3]
    if re.fullmatch(r"[A-Z]{2,6}[-_]?\d{3,}", v):
        return re.match("[A-Z]+", v)[0] + "#"
    return "chữ"


def _gom(k: str) -> str:
    """Dạng dùng để so hàng với hàng: mọi kiểu số là 01, vẫn phân biệt loại tiền."""
    return "số" + (k[k.find("["):] if "[" in k else "") if k.startswith(("số", "chữ-số")) else k


def _mot_dong(s: str, dai: int) -> str:
    """Chữ trên đúng 01 dòng; ô nhiều dòng thì hiện ký hiệu xuống dòng – chữ trong ô không tạo ra được hàng giả."""
    s = s.strip()
    con = len(s) - dai
    s = s[:dai]
    s = repr(s) if len(s.splitlines()) > 1 else re.sub(r"\s", " ", s)
    return s + (f"…(còn {con} ký tự)" if con > 0 else "")


class _Nhin:
    """01 trang tính đã che, tính sẵn dạng từng ô để viết lại ở nhiều mức rút gọn."""

    def __init__(self, t: dict, ten: str, bd: _BiDanh):
        self.t, self.ten = t, ten
        hang, cho = _che(t, bd)
        self.che = [f"{self.ten}!{o}" for o in cho]
        for r, h in hang:
            for c, x in h.items():
                for m in MAU_BI_DANH.finditer(x[0]) if "[mã che" in x[0] else ():
                    bd.dau.setdefault(m[0], (ten, f"{docchu.chu_cot(c)}{r}"))
        nho: dict = {}
        self.hang, self.cot, self.o_dai = [], {}, 0
        for r, h in hang:
            o = []
            for c in sorted(h):
                v, k = h[c][0].strip(), h[c][1]
                if not v and k != "loi":
                    continue
                if (v, k) not in nho:
                    nho[v, k] = _dang(v, k)
                d, tien = nho[v, k], docchu.tien_o(t, r, c) if k == "so" and t["tien"] else None
                d += f" [{tien}]" if tien else ""
                if k == "so" and t["chia"] and (n := docchu.chia_o(t, r, c)):
                    d += f" [Excel hiện nhỏ đi {'.'.join(['1', *['000'] * n]) + ' lần' if n > 0 else 'tùy số lớn hay nhỏ'}, số trong ô đã đủ]"
                self.o_dai += len(v) > O_DAI
                self.cot.setdefault(c, Counter())[d] += 1
                o.append((c, v or "LỖI", d, tien))
            if o:
                self.hang.append((r, o))

    def _kieu(self, o: list) -> tuple:
        dau = re.sub(r"[\d/\-().]+", "#", " ".join(o[0][1][:200].split()))[:40] if o[0][2] == "chữ" else ""
        return dau if _TONG.match(dau) else "", tuple((c, _gom(d)) for c, _, d, _ in o)

    def viet(self, muc: tuple) -> str:
        dau, cuoi, mau, dai, so_gop, gop_cot = muc
        t, n = self.t, len(self.hang)
        ra, da_co, dem, goc, doan, truoc = [], set(), Counter(), {}, None, 0

        def xa():
            nonlocal doan
            if doan:
                ds = list(doan[2])
                ra.append(f"h{doan[0]}" + (f"–h{doan[1]}" if doan[1] > doan[0] else "") + ": cùng dạng " + ", ".join(f"h{x}" for x in ds[:6])
                          + (f" và {len(ds) - 6} dạng khác" if len(ds) > 6 else ""))
                doan = None

        for i, (r, o) in enumerate(self.hang, 1):
            nhan, k = self._kieu(o)
            la = not da_co.issuperset(k)
            da_co.update(k)
            kh = (nhan, k)
            dem[kh] += 1
            if la or dem[kh] <= mau or i <= dau or i > n - cuoi:
                goc.setdefault(kh, r)
                xa()
                if r > truoc + 1:
                    ra.append(f"h{truoc + 1}" + (f"–h{r - 1}" if r - 1 > truoc + 1 else "") + ": (trống)")
                ra.append(f"h{r}| " + " | ".join(
                    f"{docchu.chu_cot(c)}={_mot_dong(v, dai)}" + (f" [định dạng tiền {'chưa rõ loại' if m == '?' else m}]" if m else "") for c, v, _, m in o))
            elif doan and (goc[kh] in doan[2] or n > 300):
                doan[1] = r
                doan[2][goc[kh]] = 1
            else:
                xa()
                doan = [r, r, {goc[kh]: 1}]
            truoc = r
        xa()
        tt = [f'TRANG TÍNH "{_mot_dong(self.ten, 200)}"' + (" (đang ẩn)" if t["an"] else "") + f", hàng có chữ: {n}, hàng cuối: {truoc}"]
        if t["cat"]:
            con = t["hang_chua_doc"]
            tt.append("Tệp dài, đây là phần đầu: " + ("không rõ còn bao nhiêu hàng chưa đọc" if con is None else f"còn {con} hàng chưa đọc"))
        if t["hang_an"] or t["cot_an"]:
            tt.append("Đang ẩn trong Excel: " + "; ".join(
                f"{ten} " + ", ".join(f"{chu(a)}" + (f"–{chu(b)}" if b > a else "") for a, b in ds[:20]) + (f" và {len(ds) - 20} chỗ nữa" if len(ds) > 20 else "")
                for ten, ds, chu in (("hàng", t["hang_an"], str), ("cột", t["cot_an"], docchu.chu_cot)) if ds))
        if t["gop"]:
            tt.append("Ô GỘP (chỉ ô đầu có chữ): " + ", ".join(f"{docchu.chu_cot(c1)}{r1}:{docchu.chu_cot(c2)}{r2}" for r1, c1, r2, c2 in t["gop"][:so_gop])
                      + (f" và {t['so_gop'] - so_gop} vùng nữa" if (t["so_gop"] or 0) > so_gop else ""))
        elif t["so_gop"] is None:
            tt.append("Ô GỘP: chưa đọc được vì trang quá dài")
        return "\n".join(tt + ra + ["DẠNG GIÁ TRỊ TỪNG CỘT (dạng×số ô)"] + self._dang_cot(gop_cot))

    def _dang_cot(self, gop_cot: bool) -> list[str]:
        if not gop_cot:
            return [f"{docchu.chu_cot(c)}: " + ", ".join(f"{k}×{v}" for k, v in self.cot[c].most_common(6)) for c in sorted(self.cot)]
        ra: list = []
        for c in sorted(self.cot):
            k = ", ".join(sorted({_gom(x) for x in self.cot[c]}))
            if ra and ra[-1][1] == c - 1 and ra[-1][2] == k:
                ra[-1][1] = c
            else:
                ra.append([c, c, k])
        return [docchu.chu_cot(a) + (f"–{docchu.chu_cot(b)}" if b > a else "") + f": {k}" for a, b, k in ra]


def ban_nhin(bang: dict, tran: int = DE_TOIDA - LOI_DAN_TOIDA) -> dict:
    """`bang` = kết quả `docchu.doc_bang(…, day_du=True)` → {de, chua_doc, du, trong, da_che, bi_danh}.
    `de` = [{sheet: [tên], chu}], mỗi phần tối đa `tran` ký tự, không tách đôi 01 trang tính; `chua_doc` = [{sheet, lydo, hang}] với
    lydo: qua_dai (trang không vừa 01 đề dù đã rút gọn hết mức), nhieu_hang (`hang` = số hàng chưa đọc), qua_lon, cham_tran (cả tệp quá
    lớn), o_dai (`hang` = số ô quá dài, bản nhìn chỉ có phần đầu); `du` = mọi trang, mọi hàng đều đã đọc; `trong` = trang tính rỗng;
    `da_che` = các ô có nhắc mật khẩu; `bi_danh` = {chữ ghi trong đề: chữ thật}: "[mã che N]", và tên trang tính có mật khẩu ngay trong
    tên hoặc chỉ khác trang khác ở dấu cách. `bi_danh` chỉ ở máy, không đưa vào đề, nhật ký, cơ sở dữ liệu. `kin` = {"[mã che N]": ô} của các bí danh trong đề mà
    chữ thật có ở trang nào đó nhắc mật khẩu: có thể là mật khẩu nên chỉ được nêu địa chỉ ô."""
    de, chua, trong, che, bi_danh = [], [], [], [], {}
    co, bd = {t["ten"] for t in bang["sheet"]}, _BiDanh(bang)
    trung = Counter(_mot_dong(t["ten"], 200) for t in bang["sheet"])   # "T12" và "T12 " ghi ra đề giống nhau
    for i, t in enumerate(bang["sheet"], 1):
        ten = ten_de = t["ten"] or TEN_CSV
        if ten_sach(ten) != ten:
            ten_de = f"Trang tính {i}"
            while ten_de in co:
                ten_de += "*"
            bi_danh[ten_de] = ten
        elif trung[_mot_dong(ten, 200)] > 1:
            ten_de = f"{_mot_dong(ten, 180)} (trang {i})"
            while ten_de in co:
                ten_de += "*"
            bi_danh[ten_de] = ten
        if t["loi"]:
            chua.append({"sheet": ten, "lydo": "qua_lon", "hang": None})
            continue
        if t["cat"]:
            chua.append({"sheet": ten, "lydo": "nhieu_hang" if t["cat"] == "hang" else "cham_tran", "hang": t["hang_chua_doc"]})
        nh = _Nhin(t, ten_de, bd)
        che += nh.che
        if not nh.hang:
            if not t["cat"]:
                trong.append(ten)
            continue
        x = next((x for m in _MUC if len(x := nh.viet(m)) <= tran), None)
        if x is None:
            chua.append({"sheet": ten, "lydo": "qua_dai", "hang": len(nh.hang)})
            continue
        if nh.o_dai:
            chua.append({"sheet": ten, "lydo": "o_dai", "hang": nh.o_dai})
        if de and len(de[-1]["chu"]) + 2 + len(x) <= tran:
            de[-1]["sheet"].append(ten)
            de[-1]["chu"] += "\n\n" + x
        else:
            de.append({"sheet": [ten], "chu": x})
    mk, kin = "\n".join(bd.trang_mk), {}
    for m in {m[0] for d in de for m in MAU_BI_DANH.finditer(d["chu"])} if mk else ():
        if m in bd.that and (len(mk) > MK_TRANG or bd.that[m] in mk):
            trang, o = bd.dau.get(m, ("", ""))
            kin[m] = "tệp gốc" if not o else f"ô {o}" + (f", trang {trang}" if len(bang["sheet"]) > 1 else "")
    return {"de": de, "chua_doc": chua, "du": all(x["lydo"] == "o_dai" for x in chua), "trong": trong, "da_che": che, "bi_danh": bi_danh | bd.that, "kin": kin}
