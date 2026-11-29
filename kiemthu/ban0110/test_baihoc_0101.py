"""Bài kiểm 0.11.0 phần P0 – lỗi đã gặp ở 0.10.1 thành bài kiểm tự chặn cả LOẠI lỗi (QĐ681 (4); phiếu dựng mục 4).

Tệp này giữ 06 bài dự kiến XANH trên mã d9a2bc5: G01 luật ẩn trạng thái bị luật khác đè · G02 số làm tròn khi đặt biến
kích thước · G05 dấu vết mã gốc trong maychu · G10 giữ khóa API trò chuyện · G12 lớp `.dn` chỉ dùng cho trang đăng nhập ·
G13 lùi lề trên phần tử rộng 100% phải kèm width:auto. Mỗi bài có 01 ca giả chứng minh bài bắt được lỗi.
P3 thêm G04 (nhãn vai gửi AI không đại từ) – bài hỏng viết trước: ĐỎ trên d9a2bc5 / df89e00, XANH sau P3.
Bài cũ của 0.10.1 (`kiemthu/ban0101/test_baihoc_0100.py`) giữ chạy.
"""
import ast
import re
import unittest
from html.parser import HTMLParser
from pathlib import Path
from unittest import mock

import kiemthu.ban087.test_n0_luot as n0
from kiemthu.ban0101.test_baihoc_0100 import quy_tac
from kiemthu.ban0101.test_p4_thanhtrai import do_manh, luat_le

GOC = Path(__file__).resolve().parents[2]
GD = GOC / "maychu" / "web" / "giaodien"


def doc(p):
    return p.read_text(encoding="utf-8").replace("\r\n", "\n")


# ---------- Công cụ đọc bộ chọn CSS ----------
def bo_not(c):
    return re.sub(r":not\([^)]*\)", "", c)


def phan(c):
    """Các khối của bộ chọn (tách ở khoảng trắng, >, +, ~)."""
    return [x for x in re.split(r"[\s>+~]+", c.strip()) if x]


def sach(x):
    """01 khối bỏ :not(…), lớp giả, phần tử giả, thuộc tính."""
    return re.sub(r":not\([^)]*\)|::?[\w-]+(?:\([^)]*\))?|\[[^\]]*\]", "", x)


def ten(x):
    """Tập lớp (.a) và mã (#b) của 01 khối."""
    x = sach(x)
    return frozenset(re.findall(r"[.#][\w-]+", x))


def the(x):
    m = re.match(r"[a-z][\w-]*", sach(x))
    return m.group(0) if m else None


def gia_tri(than, thuoc):
    """Giá trị khai báo cuối của 01 thuộc tính trong thân luật (None nếu không có)."""
    ds = re.findall(r"(?<![\w-])" + re.escape(thuoc) + r"\s*:\s*([^;]+)", than)
    return ds[-1].strip() if ds else None


# ---------- G01 ----------
TRANG_THAI = {"thu": r"\.thu(?![\w-])", "thu-cot": r"\.thu-cot(?![\w-])", "hidden": r"\[hidden\]", "mb": r"\.mb(?![\w-])"}
PHU_DINH = {"thu": ":not(.thu)", "thu-cot": ":not(.thu-cot)", "hidden": ":not([hidden])", "mb": ":not(.mb)"}
# Chụp 01 lần trên d9a2bc5 (0.10.1): 02 chỗ luật khác mạnh hơn luật ẩn trạng thái, có chủ ý. {(trạng thái, bộ chọn đè): lý do}
DE_CO_CHU_Y = {
    ("hidden", ".thu .nhom-ds.gap>.muc"):
        "Mục menu .muc không bao giờ mang thuộc tính hidden (app.js không gán hidden cho .muc, nút .muc không có data-s);"
        " luật !important để hiện mục của nhóm đang gập khi thanh trái thu gọn (QĐ671)",
    ("mb", "#s01 .loi-ich"):
        "Dòng lợi ích nằm trong .the-doi .kx, khối này ẩn ở khổ <= 900 px (@media (max-width:900px) #s01 .the-doi .kx"
        " display:none), còn .mb chỉ bật khi màn < 700 px (app.js dòng 9) – trên điện thoại khung cha đã ẩn",
}


def trang_thai(c):
    return [t for t, m in TRANG_THAI.items() if re.search(m, bo_not(c))]


def neo(c):
    """Khóa phần tử bị ẩn: (tập lớp / mã của khối cuối, None); khối cuối chỉ có thẻ → (lớp khối trước gần nhất, thẻ hoặc *);
    không lớp nào ([hidden]) → (None, '*') – mọi phần tử."""
    p = phan(c)
    if ten(p[-1]):
        return (ten(p[-1]), None)
    for x in reversed(p[:-1]):
        if ten(x):
            return (ten(x), the(p[-1]) or "*")
    return (None, "*")


def khop(k, c):
    lop, th = k
    p = phan(c)
    if lop is None:
        return True
    if th is None:
        return lop <= ten(p[-1])
    if th != "*" and the(p[-1]) != th:
        return False
    return any(lop <= ten(x) for x in p[:-1])


def loai_tru(t, an, de):
    """Luật đè không thể cùng áp với luật ẩn: phủ định đúng trạng thái, hoặc 01 luật điện thoại – 01 luật máy tính."""
    if PHU_DINH[t] in de:
        return True
    if t in ("thu", "thu-cot") and re.search(TRANG_THAI["mb"], bo_not(de)):   # thu gọn chỉ có ở máy tính
        return True
    if ":not(.mb)" in an and re.search(TRANG_THAI["mb"], bo_not(de)):
        return True
    return bool(re.search(TRANG_THAI["mb"], bo_not(an)) and ":not(.mb)" in de)


def an_bi_de(html):
    """[(trạng thái, bộ chọn đè, thân)] – luật display khác none, khác trạng thái, cùng phần tử, thắng MỌI luật ẩn của
    trạng thái đó (độ mạnh lớn hơn, bằng mà đứng sau, hoặc !important)."""
    ds = luat_le(quy_tac(html))
    an = {}
    for i, c, b in ds:
        if re.search(r"display:\s*none", b):
            for t in trang_thai(c):
                an.setdefault((t, neo(c)), []).append((do_manh(c), i, "!important" in b, c))
    loi = []
    for i, c, b in ds:
        d = re.findall(r"display:\s*([\w-]+)", b)
        if not d or d[-1] == "none":
            continue
        qt = "!important" in b
        for (t, k), ds_an in an.items():
            if t in trang_thai(c) or not khop(k, c):
                continue
            con = [h for h in ds_an if not loai_tru(t, h[3], c)]
            if con and not any((h[2] if h[2] != qt else (h[0], h[1]) > (do_manh(c), i)) for h in con):
                loi.append((t, c, b.strip()))
    return loi


class G01AnKhongBiDe(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = doc(GD / "index.html")

    def test_g01_an_khong_bi_de(self):
        loi = [f"{t}: {c}{{{b}}}" for t, c, b in an_bi_de(self.html) if (t, c) not in DE_CO_CHU_Y]
        self.assertEqual(loi, [], "luật mới đè luật ẩn trạng thái (.thu, .thu-cot, [hidden], .mb)")
        for k, ly_do in DE_CO_CHU_Y.items():   # danh sách có chủ ý: mỗi mục ghi lý do
            self.assertGreater(len(ly_do), 40, k)

    def test_g01_bai_bat_duoc_loi_cu(self):   # L01 0.10.1: luật mới (1-3-1) đè .thu .gd-sau (0-2-0) khi chưa có luật ẩn mạnh
        moc = "#app.thu:not(.mb) nav.menu .gd-sau{display:none}"
        self.assertEqual(self.html.count(moc), 1)
        cu = self.html.replace(moc, "", 1)
        self.assertIn(("thu", "#app:not(.mb) nav.menu .gd-sau"), {(t, c) for t, c, _ in an_bi_de(cu)})
        gia = ("<style>[hidden]{display:none!important}.x-gia{display:flex!important}.mb .loi-gia{display:none}#app .loi-gia{display:flex}"
               "#app:not(.mb) .loi-gia{display:grid}</style>")
        bat = {(t, c) for t, c, _ in an_bi_de(gia)}
        self.assertIn(("hidden", ".x-gia"), bat)   # mọi !important display đè [hidden] của trang
        self.assertIn(("mb", "#app .loi-gia"), bat)
        self.assertNotIn(("mb", "#app:not(.mb) .loi-gia"), bat)   # luật máy tính không áp ở điện thoại


# ---------- G02 ----------
DO_LAM_TRON = re.compile(r"\b(?:offsetHeight|offsetWidth|clientHeight|clientWidth)\b")


def gan_bien_lam_tron(js):
    """[(dòng, tên biến)] – `setProperty('--…', …)` có đối số đọc offsetHeight / offsetWidth / clientHeight / clientWidth
    (số đã làm tròn – L02 0.10.1 lệch 0,5 px)."""
    kq = []
    for m in re.finditer(r"setProperty\(\s*(['\"])(--[\w-]+)\1", js):
        sau, k = 1, m.end()
        while k < len(js) and sau:
            sau += {"(": 1, ")": -1}.get(js[k], 0)
            k += 1
        if DO_LAM_TRON.search(js[m.end():k]):
            kq.append((js[:m.start()].count("\n") + 1, m.group(2)))
    return kq


class G02KhongLamTron(unittest.TestCase):
    def test_g02_khong_lam_tron(self):
        self.assertEqual(gan_bien_lam_tron(doc(GD / "app.js")), [], "dùng getBoundingClientRect() (số thô)")

    def test_g02_bai_bat_duoc_loi_cu(self):
        gia = "a();\ndocument.documentElement.style.setProperty('--cao-tab', t.offsetHeight + 'px');\n" \
              "p.style.setProperty(\"--tc-cot\", Math.min(k, tc.clientWidth) + 'px');\n" \
              "p.style.setProperty('--tot', t.getBoundingClientRect().height + 'px'); x(tc.clientWidth);\n"
        self.assertEqual(gan_bien_lam_tron(gia), [(2, "--cao-tab"), (3, "--tc-cot")])


# ---------- G05 ----------
# 08 mẫu dấu vết mã gốc (phiếu PD03, BV mục 19 ②), ghép từ mảnh lúc chạy để tệp kiểm không chứa chuỗi cấm.
# Cùng mẫu với máy quét Congcu_Kin/quet_truocday.py (hàm quet_ten_maygoc).
MAU_MAYGOC = (
    ("tien_to_bien", re.compile(re.escape("JA" + "VIS_"))),
    ("ten_ma_goc", re.compile("ja" + "vis", re.IGNORECASE)),
    ("tien_to_lop", re.compile(r"(?<![\w-])" + re.escape("j" + "v-"))),
    ("bien_thumuc", re.compile(re.escape("ST" + "ATE_DIR"))),
    ("duong_pet", re.compile(re.escape("/p" + "et/"))),
    ("duong_phien", re.compile(re.escape("/sess" + "ions/"))),
    ("ham_dinhdang", re.compile(re.escape("locale" + "fmt"))),
    ("ham_lop", re.compile(r"(?<![\w$])" + re.escape("t" + "w("))),
)


def dau_vet(noi):
    return [ten_mau for ten_mau, rx in MAU_MAYGOC if rx.search(noi)]


class G05DauVetMayGoc(unittest.TestCase):
    def test_g05_dau_vet_maygoc(self):
        pham = []
        for tep in sorted((GOC / "maychu").rglob("*")):
            if not tep.is_file() or "__pycache__" in tep.parts:
                continue
            try:
                noi = tep.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for ten_mau in dau_vet(noi + "\n" + tep.name):
                pham.append(f"{tep.relative_to(GOC).as_posix()} · {ten_mau}")
        self.assertEqual(pham, [], "dấu vết mã gốc lọt vào maychu – đổi thành tên IGM360 (QĐ471)")

    def test_g05_bai_bat_du_08_mau(self):
        gia = "\n".join(["x = os.environ['" + "JA" + "VIS_" + "X']", "<div class='" + "j" + "v-" + "nut'>",
                         "d = " + "ST" + "ATE_DIR", "u = '/p" + "et/a'", "p = '/sess" + "ions/1'", "f = locale" + "fmt(1)",
                         "c = t" + "w('a')"])
        self.assertEqual(dau_vet(gia), [t for t, _ in MAU_MAYGOC])
        self.assertEqual(dau_vet("Ja" + "Vis"), ["ten_ma_goc"])
        self.assertEqual(dau_vet("setw(1); a.newjv-x; bitw(2); /pets/ /sessions"), [])   # không khớp giữa chữ


# ---------- G10 ----------
class G10GiuKhoaApi(n0.Nen):   # Nen (ban087) chỉ dựng thư mục dữ liệu tạm, không có bài kiểm riêng
    def setUp(self):
        super().setUp()
        from fastapi.testclient import TestClient
        from maychu import khoidong
        from maychu.web import api
        khoidong.app.dependency_overrides[api.can_dang_nhap] = lambda: {"nguoidung_id": self.ng}
        self.addCleanup(khoidong.app.dependency_overrides.clear)
        self.c = TestClient(khoidong.app)

    def test_g10_giu_khoa_api(self):   # QĐ685: người gọi cũ ngay06/test_congai.py 187, 228; ban087/test_n0_luot.py 311, 315
        with mock.patch.object(n0.congai, "goi", return_value=dict(n0.TL)):
            r = self.c.post("/api/trochuyen", json={"noidung": "Câu 01"}, headers={"X-IGM360": "1"})
        self.assertEqual(r.status_code, 200, r.text)
        ma = r.json()["hoithoai_id"]
        ds = self.c.get("/api/trochuyen").json()
        self.assertIsInstance(ds.get("hoithoai"), list)
        self.assertEqual(ds["hoithoai"][0]["id"], ma)
        x = self.c.get("/api/trochuyen/" + ma).json()
        self.assertLessEqual({"id", "tieude", "tinnhan", "luot_dang"}, set(x))
        self.assertIsInstance(x["tinnhan"], list)
        # A03: thêm khi làm P14 – GET /api/trochuyen/tim?q=x trả khuôn {ketqua, con_nua}, không phải 404 của xem_trochuyen


# ---------- G12 ----------
# Khối khung chứa trang đăng nhập (#s01 nằm trong #app › .cuon): bộ chọn có .dn chỉ được đứng sau các khối này
KHUNG_DN = {"html", "html.toi", "body", "body.dien-thoai", "#app", "#app.mb", ".mb", "#app:not(.mb)", ".cuon"}


def css_dn_ngoai(html):
    """Bộ chọn có lớp .dn mà khối chứa .dn không phải #s01, không nằm trong #s01, không chỉ đứng sau khối khung."""
    loi = []
    for _, c, _b in luat_le(quy_tac(html)):
        p = phan(c)
        for k, x in enumerate(p):
            if ".dn" not in ten(x):
                continue
            if "#s01" in ten(x) or any("#s01" in ten(y) for y in p[:k]) or all(y in KHUNG_DN for y in p[:k]):
                continue
            loi.append(c)
    return loi


class _TimDn(HTMLParser):
    """Phần tử có lớp dn mà không phải #s01, không nằm trong #s01."""
    RONG = {"img", "br", "input", "meta", "link", "hr", "path", "circle", "rect", "line", "polyline", "polygon", "ellipse",
            "use", "source", "stop"}

    def __init__(self):
        super().__init__()
        self.ngan, self.loi = [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        trong = any(i == "s01" for _, i in self.ngan)
        if "dn" in (a.get("class") or "").split() and a.get("id") != "s01" and not trong:
            self.loi.append(self.getpos()[0])
        if tag not in self.RONG:
            self.ngan.append((tag, a.get("id")))

    def handle_endtag(self, tag):
        for k in range(len(self.ngan) - 1, -1, -1):
            if self.ngan[k][0] == tag:
                del self.ngan[k:]
                break


def html_dn_ngoai(html):
    t = _TimDn()
    t.feed(html)
    return t.loi


CHUOI_JS = re.compile(r"'(?:[^'\\\n]|\\.)*'|\"(?:[^\"\\\n]|\\.)*\"|`(?:[^`\\\n]|\\.)*`|//[^\n]*|/\*.*?\*/", re.S)   # chuỗi 01 dòng


def js_dn(js):
    """[(dòng, chuỗi)] – chuỗi trong app.js đặt lớp dn (class="… dn …", classList(…'dn'), bộ chọn '.dn').
    S.dn, D.dn là biến trạng thái, không phải lớp CSS: không xét (chỉ đọc bên trong chuỗi)."""
    kq = []
    for m in CHUOI_JS.finditer(js):
        s = m.group(0)
        if s.startswith(("//", "/*")):
            continue
        dong = js[:m.start()].count("\n") + 1
        lop = [x for c in re.findall(r"class=\\?[\"']([^\"'\\]*)", s) for x in c.split()]
        if "dn" in lop or re.search(r"\.dn(?![\w-])", s) or s[1:-1] == "dn" and re.search(r"classList\.\w+\(\s*$", js[:m.start()]):
            kq.append((dong, s[:60]))
    return kq


class G12LopDangNhap(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = doc(GD / "index.html")
        cls.js = doc(GD / "app.js")
        cls.css3d = doc(GD / "dangnhap3d.css")

    def test_g12_khong_dung_dn_ngoai_dangnhap(self):   # lưu ý CDO 5.399: .dn là lớp trang đăng nhập (index.html 81, 115, 1117)
        self.assertEqual(css_dn_ngoai(self.html), [], "luật CSS dùng .dn ngoài trang đăng nhập #s01")
        self.assertEqual(css_dn_ngoai("<style>" + self.css3d + "</style>"), [], "dangnhap3d.css")
        self.assertEqual(html_dn_ngoai(self.html), [], "dòng HTML có class dn ngoài #s01")
        self.assertEqual(self.html.count('<section id="s01" class="dn">'), 1)
        self.assertEqual(js_dn(self.js), [], "app.js đặt lớp dn – màn mới dùng tên lớp khác (vd. kn-dong-loi)")

    def test_g12_bai_bat_duoc_loi(self):   # bản bấm thử màn 27 dùng .dn cho nhãn dòng lỗi (.bl li .dn, .sgl .dn)
        css = "<style>.dn{display:flex}.mb .dn{display:block}#s01 .dn-trai{x:1}#app:not(.mb) .cuon .dn{y:1}" \
              "#s01.dn .the{z:1}#p27 .bl li .dn{color:#000}.sgl .dn{color:#111}</style>"
        self.assertEqual(css_dn_ngoai(css), ["#p27 .bl li .dn", ".sgl .dn"])
        h = '<section id="s01" class="dn"><b class="dn">a</b></section><div id="p27"><span class="x dn">Dòng 4</span></div>'
        self.assertEqual(html_dn_ngoai(h), [1])
        js = ("S.dn = 'sai'; D.dn[g] = {};\nconst a = '<span class=\"dn\">Thân</span>';\ne.classList.add('dn');"
              " $$('#p27 .dn'); const u = 'https://x/'; // '.dn' trong chú thích\n")
        self.assertEqual([d for d, _ in js_dn(js)], [2, 3, 3])


# ---------- G13 ----------
# Chụp 01 lần trên d9a2bc5: lùi lề có chủ ý trên phần tử rộng 100%, đã bù bằng calc. {bộ chọn: lý do}
LUI_CO_CHU_Y = {
    "#app:not(.mb) nav.menu .muc":
        "Mục menu lùi 02 lề 08 px (margin:0 8px) và cùng luật đặt width:calc(100% - 16px) bù đúng tổng 02 lề – không tràn",
}


def khoa_phan_tu(c, ma_lop):
    """Tập lớp / mã khối cuối; mã #x thêm các lớp của phần tử id="x" trong HTML (#tc-tim mang lớp .o-nhap)."""
    k = set(ten(phan(c)[-1]))
    for x in list(k):
        if x.startswith("#"):
            k |= ma_lop.get(x[1:], set())
    return frozenset(k)


def lui_phai(than):
    """Thuộc tính lùi bên phải khác 0, khác auto: margin-right, margin-inline-end, right, margin (giá trị phải)."""
    kq = []
    rong = re.compile(r"(?:0(?:px|%|rem|em)?|auto)(?:\s*!important)?")
    for t in ("margin-right", "margin-inline-end", "right"):
        v = gia_tri(than, t)
        if v and not rong.fullmatch(v):
            kq.append(t)
    v = gia_tri(than, "margin")
    if v:
        p = v.replace("!important", "").split()
        if 2 <= len(p) <= 4 and not rong.fullmatch(p[1]):
            kq.append("margin")
    return kq


def lui_khong_auto(html):
    """[(bộ chọn lùi, bộ chọn width:100%)] – luật lùi phải cho phần tử mà luật khác có width:100%, không có luật width:auto
    (chính luật đó, hoặc luật sau có độ mạnh ≥) thắng luật width:100%."""
    ma_lop = {}
    for m in re.finditer(r"<[a-zA-Z][^>]*?\bid=\"([\w-]+)\"[^>]*>", html):
        cl = re.search(r"\bclass=\"([^\"]*)\"", m.group(0))
        ma_lop[m.group(1)] = {"." + x for x in (cl.group(1).split() if cl else [])}
    ds = luat_le(quy_tac(html))
    rong = [(i, c, ten(phan(c)[-1])) for i, c, b in ds if (gia_tri(b, "width") or "").replace(" ", "").startswith("100%")]
    tu_dong = [(i, c, khoa_phan_tu(c, ma_lop)) for i, c, b in ds if (gia_tri(b, "width") or "").startswith("auto")]
    loi = []
    for i, c, b in ds:
        if not lui_phai(b):
            continue
        k = khoa_phan_tu(c, ma_lop)
        for j, cw, kw in rong:
            if not kw or not kw <= k:
                continue
            bu = any(ka >= kw and (j2 == i or (j2 > i and do_manh(ca) >= do_manh(c))) and (do_manh(ca), j2) > (do_manh(cw), j)
                     for j2, ca, ka in tu_dong)
            if not bu:
                loi.append((c, cw))
    return loi


# ---------- G04 ----------
# Lý do QĐ221, Bổ sung QĐ598 lần 2: đại từ đứng làm nhãn trong lời gửi AI ("Bạn: …", "Bạn hỏi tiếp:") kéo AI xưng sai.
NHAN_DAI_TU = re.compile(r"(?<![\w-])(?:[Bb]ạn|[Aa]nh|[Ee]m)(?: hỏi tiếp| hỏi| nói)?[ \t]*:")
TEP_GUI_AI = (GOC / "maychu" / "hethong" / "mohinh" / "trochuyen.py", GOC / "maychu" / "hethong" / "mohinh" / "loidan.py")


def chuoi_co_dinh(p):
    """Mọi chuỗi cố định của 01 tệp .py (hằng chữ, phần chữ của chuỗi f), trừ chuỗi mô tả (docstring) – chú thích không
    nằm trong cây cú pháp."""
    cay = ast.parse(p.read_text(encoding="utf-8"))
    mota = {id(n.body[0].value) for n in ast.walk(cay)
            if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body
            and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
    return [n.value for n in ast.walk(cay) if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in mota]


class G04NhanTrungTinh(unittest.TestCase):
    def test_g04_nhan_trung_tinh(self):
        from maychu.hethong.mohinh import trochuyen
        for v in trochuyen.VAI_CHU.values():
            self.assertIsNone(re.fullmatch(r"(?i)bạn|anh|em|chị|mày|tao|tôi", v), v)
        loi = [(p.name, c) for p in TEP_GUI_AI if p.exists() for c in chuoi_co_dinh(p) if NHAN_DAI_TU.search(c)]
        self.assertEqual(loi, [], "đại từ đứng làm nhãn trong chữ cố định gửi AI")
        y38 = doc(GOC / "kiemthu" / "ban079" / "test_y38.py")
        self.assertIn("        self.assertIsNone(TU_ANH.search(cau[1]))\n", y38)   # câu ví dụ test_y38.py 932 giữ

    def test_g04_bai_bat_duoc_loi_cu(self):
        for cu in ("Bạn: Câu 01", "\n\nBạn hỏi tiếp:\nCâu 02", "Anh: x", "em :"):
            self.assertTrue(NHAN_DAI_TU.search(cu), cu)
        for tot in ("Người dùng: Câu 01", "\n\nCâu hỏi tiếp:\nCâu 02", "Trợ lý: Chào bạn", "anh Đạt: đã gửi", "nhanh:"):
            self.assertIsNone(NHAN_DAI_TU.search(tot), tot)


class G13LuiLe(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = doc(GD / "index.html")

    def test_g13_lui_le_kem_width_auto(self):   # bài học 0.10.1 P3: ô tìm tràn 11 px; .tc-than width:100% (đợt 3 lùi 36 px)
        loi = [f"{c} (width:100% ở {cw})" for c, cw in lui_khong_auto(self.html) if c not in LUI_CO_CHU_Y]
        self.assertEqual(loi, [], "lùi lề phải trên phần tử rộng 100% – thêm width:auto")

    def test_g13_bai_bat_duoc_loi_cu(self):
        moc = "#app:not(.mb) #p08 #tc-tim{flex:none;height:40px;margin:9px 12px 6px;width:auto}"
        self.assertEqual(self.html.count(moc), 1)
        cu = self.html.replace(moc, moc.replace(";width:auto", ""), 1)
        self.assertIn(("#app:not(.mb) #p08 #tc-tim", ".o-nhap"), lui_khong_auto(cu))
        gia = "<style>.tc-than{width:100%}#app:not(.mb) #p08 .tc-than{margin-right:36px}</style>"
        self.assertEqual(lui_khong_auto(gia), [("#app:not(.mb) #p08 .tc-than", ".tc-than")])
        tot = "<style>.tc-than{width:100%}#app:not(.mb) #p08 .tc-than{margin-right:36px;width:auto}.a{right:0}</style>"
        self.assertEqual(lui_khong_auto(tot), [])


# ---------- G03 ----------
# Lỗi đã gặp: WinError 32 khi dọn thư mục tạm trên Windows (ban087/test_n0_appserver; nhật ký CTO). 0.11.0 thêm thư mục lượt
# + dọn 03 ngày (PD21): tệp đang bị giữ không được làm vỡ hàm dọn, thư mục còn lại để lượt sau xóa.
class G03DonKhongVo(unittest.TestCase):
    def test_g03_don_khong_vo(self):
        import os
        import tempfile
        import time
        from maychu.hethong.mohinh import loidan
        with tempfile.TemporaryDirectory() as d:
            dl, bay = Path(d), time.time()
            luot = dl / "tam_luot" / "01LUOTCU"
            (luot / "_kynang").mkdir(parents=True)
            for t in (luot / "dinhkem.pdf", luot / "_kynang" / "k.md"):
                t.write_bytes(b"x")
            cu = bay - 72 * 3600 - 60
            for loi in (PermissionError(13, "đang bị giữ"), OSError(32, "tệp đang được tiến trình khác dùng")):
                os.utime(luot, (cu, cu))
                with mock.patch.object(Path, "unlink", side_effect=loi):
                    loidan.don_tam_luot(dl, bay)                                    # không ném lỗi
                self.assertTrue(luot.exists(), loi)                                  # thư mục còn
            os.utime(luot, (cu, cu))
            loidan.don_tam_luot(dl, bay)                                            # lượt sau: hết bị giữ → xóa được
            self.assertFalse(luot.exists())


if __name__ == "__main__":
    unittest.main()
