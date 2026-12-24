"""T129-R3: màn 03 Bảng điều hành, phần giao diện (QĐ922, QĐ926, QĐ927, QĐ928, QĐ929, QĐ133, QĐ137).

Số đi đúng đường thật: thêm dòng giả vào Kho sạch → `GET /api/dieuhanh/solieu` → khối `// <BDH>` của app.js chạy bằng node → soát chữ trên màn.
Tên giả, số giả, 0 mạng, 0 trình duyệt.
"""
import json
import math
import pathlib
import re
import shutil
import subprocess
import unittest

from kiemthu.ban0129.khung_t129r import ngay
from kiemthu.ban0129.test_t129r1_solieu import NenSoLieu

GOC = pathlib.Path(__file__).resolve().parents[2]


def doc(ten: str) -> str:
    return (GOC / ten).read_text(encoding="utf-8").replace("\r\n", "\n")


GD = "maychu/web/giaodien/"
APP, HTML, API = doc(GD + "app.js"), doc(GD + "index.html"), doc("maychu/web/api.py")


def khoi(chu: str, dau: str, cuoi: str) -> str:
    return chu.split(dau, 1)[1].split(cuoi, 1)[0] if dau in chu else ""


BDH = khoi(APP, "// <BDH>", "// </BDH>")
CSS = khoi(HTML, "/* <BDH>", "/* </BDH> */")
P03 = HTML.split('id="p03"', 1)[1].split('id="p04"', 1)[0]
COT = re.compile(r'class="c(?: [^"]*)?"')   # 01 cột của biểu đồ
HAM_CHUNG = ("const hai = ", "const esc = ", "const icoMau = ", "const bmcChu = ", "const ngay = ", "const tgLui = ")
VH = {"ocung": {"tyle": 42, "luc": "2026-12-22T08:00:00+07:00", "muc": "tot"}, "saoluu": {"ketqua": "dat", "luc": "2026-12-22T02:00:00+07:00"},
      "cuacho": 0, "tygia": {"ngay": "2026-12-22", "la_giacu": False}, "ai": 1}


def nen_node() -> str:
    """Đoạn mở đầu cho node: hàm dùng chung thật của app.js + khối BDH, trang giả tối thiểu."""
    dong = [next((d for d in APP.splitlines() if d.startswith(x)), "") for x in HAM_CHUNG]
    svg = "const svgLucide = t => '<svg data-ic=\"' + t + '\" width=\"20\" height=\"20\" stroke=\"x\" style=\"color:x\"></svg>';"
    ico = "const ICON = new Proxy({}, {get: (o, k) => o[k] || svgLucide(k), set: (o, k, v) => { o[k] = v; return true; }});"
    gia = ("const hien = s => String(s || ''), gio = s => hien(s).slice(11, 16), S = {xem: 'dt', trang: '03', g: '02'}, $ = () => null, homNay = () => '2026-12-22', O = {};"
           "const document = {addEventListener: (k, f) => { O[k] = f; }}, addEventListener = () => {}, localStorage = {getItem: k => O.ls || null, setItem: (k, v) => { O.ls = v; }, removeItem: () => { O.ls = null; }};")
    return "\n".join([*dong, svg, ico, gia, "// <BDH>" + BDH])


def node(ma: str):
    nd = shutil.which("node")
    if not nd:
        raise unittest.SkipTest("máy không có node")
    r = subprocess.run([nd, "-"], input=nen_node() + "\n" + ma, capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr[-3000:]
    return json.loads(r.stdout)


def chu(h: str) -> str:
    """HTML → chữ người dùng đọc: thẻ thành khoảng trắng, khoảng trắng cứng về thường."""
    h = re.sub(r"<select.*?</select>", " ", h, flags=re.S)
    h = re.sub(r"<[^>]+>", " ", h).replace("\u00a0", " ").replace("&nbsp;", " ").replace("&amp;", "&").replace("&gt;", ">").replace("&lt;", "<")
    return re.sub(r"\s+", " ", h).strip()


def lam(v: float) -> int:
    return math.floor(v + 0.5)


def bo_mau():
    """Bộ số mẫu của bản vẽ đã duyệt: 21 ngày × 03 shop, thiếu 05 cặp (shop, ngày) → (shop, ngày, số)."""
    hat, ra = 7, []

    def ng():
        nonlocal hat
        hat = hat * 16807 % 2147483647
        return hat / 2147483647
    thieu = {(1, 8), (1, 9), (2, 19), (2, 20), (2, 21)}
    for i, (co, tl) in enumerate(((98000, .165), (83000, .235), (66000, .12))):
        for d in range(1, 22):
            cuoi, a, b, c, e = 1.22 if d in (5, 6, 12, 13, 19, 20) else 1, ng(), ng(), ng(), ng()
            if (i, d) in thieu:
                continue
            gmv = lam(co * cuoi * (.82 + a * .42) / 10) * 10
            dh, dt = 1 + lam(b) if b > .45 else 0, 1 if c > .6 else 0
            ra.append(("S" + str(i + 1), f"2026-12-{d:02d}", {"gmv": gmv, "so_don": lam(gmv / 2550), "giatri_huy": dh * 2540, "giatri_hoan": dt * 2610, "don_huy": dh, "don_hoan": dt,
                                                             "qc_gmvmax": lam(gmv * tl * (.9 + e * .2))}))
    return ra


DU = {"gmv": 200000, "so_don": 80, "giatri_huy": 5000, "giatri_hoan": 3000, "don_huy": 2, "don_hoan": 1, "qc_gmvmax": 30000}


class NenMan(NenSoLieu):
    def ba_shop(self):
        self.shop("S2", "Shop B")
        self.shop("S3", "Shop C", kenh="k2")

    def mau(self):
        self.ba_shop()
        self.nhieu(bo_mau())
        self.tygia("2026-12", 5850)
        self.tygia("2026-11", 5812)
        for s, v in (("S1", 97000), ("S2", 79000), ("S3", 63000)):
            self.moi_ngay(s, "2026-11-01", "2026-11-30", gmv=v, so_don=38, giatri_huy=1200, giatri_hoan=600, don_huy=1, don_hoan=1, qc_gmvmax=15000)

    def ve(self, d, **v):
        """Vẽ cả màn → (HTML, chữ)."""
        x = {"loc": {"ky": "", "san": "", "shop": ""}, "hn": "2026-12-22", "cach": "bo", "mb": False, "chat": False, "loi": "", "vh": VH, "vhLoi": False} | v
        h = node(f"console.log(JSON.stringify(bdhThan({json.dumps(d, ensure_ascii=False)}, {json.dumps(x, ensure_ascii=False)})));")
        for cam in ("undefined", "NaN", "null", "Infinity", "[object"):
            self.assertNotIn(cam, h)
        return h, chu(h)

    def man(self, ve=None, **q):
        d = self.tra(**q)
        return (d, *self.ve(d, **({"loc": {"ky": q.get("ky", ""), "san": q.get("san", ""), "shop": q.get("shop", "")}} | (ve or {}))))


class KiemKhung(unittest.TestCase):
    def test_man_het_khoi_cho(self):
        self.assertNotIn("cho-dung", P03)
        self.assertIn('<div class="phu t13">Doanh thu, quảng cáo, hủy, hoàn theo shop</div>', P03)
        self.assertIn('id="bdh"', P03)

    def test_noi_vao_trang(self):
        ve = APP.split("\nfunction ve() {", 1)[1].split("\n}", 1)[0]
        self.assertIn("bdhVao()", ve)
        self.assertLess(ve.index("bdhVao()"), ve.index("veNhom();"), "veNhom giữ cuối ve()")
        self.assertIn("else if (S.trang === '03' && await nutBdh(t, d))", APP)
        for duong in re.findall(r"api\('(/dieuhanh/\w+)'", BDH):
            self.assertIn(f'"{duong}"', API)
        self.assertEqual(sorted(set(re.findall(r"'(/dieuhanh/\w+)", BDH))), ["/dieuhanh/dong", "/dieuhanh/solieu", "/dieuhanh/vanhanh"])

    def test_cham_nut_i_hien_giai_thich(self):   # điện thoại không có rê chuột: chạm nút (i) mở hộp thông tin sẵn có
        self.assertIn("else if (d.tsI) { const x = d.tsI === 'bdh' ? {nut_i: t.title} : ", APP)
        self.assertIn('data-ts-i="bdh" title="${esc(c)}"', BDH)

    def test_mau_va_khong_vach_trai(self):
        self.assertTrue(CSS)
        self.assertIsNone(re.search(r"#[0-9a-fA-F]{6}\b", CSS))   # chỉ dùng biến chung
        self.assertIn("--bdh-tt:#000000;--bdh-sp:#EE4D2D", HTML[HTML.index(":root{"):HTML.index("}", HTML.index(":root{"))])                       # màu 02 sàn (QĐ92)
        self.assertIn("html.toi{color-scheme:dark;--bdh-tt:#FFFFFF;", HTML)                    # nền Tối: TikTok trắng (QĐ688)
        self.assertNotIn("border-left:", CSS)
        self.assertIsNone(re.search(r"#[0-9a-fA-F]{6}\b", BDH))

    def test_logo_dung_net_tep_goc(self):
        for san, tep in (("tiktokshop", "tiktok"), ("shopee", "shopee")):
            net = re.search(r'<path[^>]* d="([^"]+)"', doc(GD + f"logo/{tep}.svg")).group(1)
            self.assertIn(net, BDH, san)

    def test_so_bam_duoc_co_gach_chan_cham(self):   # QĐ922: chỉ số bấm được mới gạch chân chấm
        self.assertEqual([x.strip() for x in re.findall(r"([^{}]+)\{text-decoration:underline dotted", CSS)], ["button.bdh-so b", "button.bdh-d b,.bdh-c button.n"])


class KiemSo(NenMan):
    def test_dung_so_ban_ve_da_duyet(self):
        self.mau()
        d, h, c = self.man()
        for x in ("Độ phủ GMV 58/63 · 92%", "53.114,00 MYR 310.716.900 VND", "TikTok Shop 76% Shopee 24%", "GMV 55.212,20 MYR", "Số đơn 2.162", "9.734,60 MYR 56.947.410 VND", "TikTok Shop 84% Shopee 16%",
                  "%Ads trước thuế 18,3%", "Thuế quảng cáo Thiếu hóa đơn", "2.098,20 MYR 12.274.470 VND", "Hủy 73% Hoàn 27%", "Tỷ lệ hủy 2,8% · 60 đơn", "Tỷ lệ hoàn 1% · 22 đơn",
                  "Chưa tính được Thiếu giá vốn, phí sàn Giá vốn Chưa có số Phí sàn Chưa có số", "Doanh thu ngày (MYR)", "Hôm qua 1.803,60 · cao nhất 3.232,10 ngày 05/12 · bình quân 2.529,24 /ngày",
                  "03 shop TikTok Shop 76% · Shopee 24%", "4,50 MYR %Ads trước thuế 18,3%", "Thiếu dữ liệu 05", "Máy chủ · ổ cứng 42%", "Đã sao lưu 02:00", "Chờ duyệt 0 việc", "Tỷ giá 22/12", "01 tác vụ AI đang chạy",
                  "Sắp có: cần xử lý, số dư sàn, cơ cấu chi phí."):
            self.assertIn(x, c)
        self.assertIn("Không tính hôm nay. Còn thiếu: Shop B 08, 09/12 · Shop C 19, 20, 21/12.", h.replace("\u00a0", " "))
        self.assertIn('data-t="21/12: 1.803,60 MYR · có 02/03 shop"', h.replace("\u00a0", " "))
        self.assertEqual((h.count('<span class="c x"'), len(re.findall(r'class="c[^"]* t"', h)), h.count('class="c q')), (10, 5, 1))
        self.assertNotIn("Tạm tính", c)

    def test_mot_cong_thuc_ty_trong(self):
        self.assertEqual(node("console.log(JSON.stringify([[3333,3333,3334],[7649,2351],[10000,null],[10000,0],[9980,20],[5000,5000]].map(bdhPhan)))"),
                         [["33%", "33%", "34%"], ["76%", "24%"], ["100%", None], ["100%", "0%"], ["99,8%", "0,2%"], ["50%", "50%"]])

    def test_dinh_dang(self):
        self.assertEqual(node("console.log(JSON.stringify([bdhPt(1833), bdhPt(100), bdhPt(0), bdhPt(3), bdhPt(12000), bdhGon(4000), bdhGon(2.5), bdhGon(5812.25), bdhGon(100), bdhDem(0), bdhDem(5), bdhDem(1234),"
                              "bdhTien({tien_le: {MYR: 2, VND: 0}}, {tien: 'MYR', so: -5}), bdhTien({tien_le: {MYR: 2, VND: 0}}, {tien: 'VND', so: 1234567})]))"),
                         ["18,3%", "1%", "0%", "0,03%", "120%", "4.000", "2,5", "5.812,25", "100", "0", "05", "1.234", "−0,05\u00a0MYR", "1.234.567\u00a0VND"])

    def test_ky(self):
        self.assertEqual(node("console.log(JSON.stringify([bdhDsKy('2026-12-22', '2026-12'), bdhDsKy('2026-12-22', '2026-10'), bdhDsKy('2027-01-01', '2027-01'), bdhTuanTu('2026-W51'), bdhTuan('2027-01-01'), bdhTuan('2024-12-30')]))"),
                         [["2026-12", "2026-11", "2026-W51", "2026-12-21"], ["2026-10", "2026-12", "2026-11", "2026-W51", "2026-12-21"], ["2027-01", "2026-12", "2026-W52", "2026-12-31"], "2026-12-14", "2026-W53", "2025-W01"])
        self.assertEqual(node("console.log(JSON.stringify(['2026-12', '2026-11', '2026-W51', '2026-12-21', '2026-12-20'].flatMap(k => [bdhTenKy(k, '2026-12-22', false), bdhTenKy(k, '2026-12-22', true)])))"),
                         ["Tháng 12/2026 · đến 21/12"] * 2 + ["Tháng 11/2026"] * 2 + ["Tuần 51", "Tuần 51 · 14/12–20/12", "Hôm qua", "Hôm qua · 21/12", "20/12/2026", "20/12/2026"])
        # tuần đang chạy ghi tới hôm qua như tháng (QĐ927); thứ Hai chưa có ngày nào qua thì ghi cả khoảng
        self.assertEqual(node("console.log(JSON.stringify([bdhTenKy('2026-W52', '2026-12-22', true), bdhTenKy('2026-W52', '2026-12-27', false), bdhTenKy('2026-W52', '2026-12-21', true), bdhTenKy('2026-W52', '2026-12-28', true)]))"),
                         ["Tuần 52 · đến 21/12", "Tuần 52 · đến 26/12", "Tuần 52 · 21/12–27/12", "Tuần 52 · 21/12–27/12"])


class KiemTrangThai(NenMan):
    def test_rong_loi_tai_quyen(self):
        _, h, c = self.man()
        self.assertIn("Chưa có dữ liệu Nạp tệp dữ liệu kinh doanh ở Cổng nạp để xem báo cáo. Nạp tệp", c)
        self.assertIn('data-trang="04"', h)
        self.assertNotIn("Độ phủ", c)
        h, c = self.ve(None, loi="loi")
        self.assertIn("Chưa tải được số liệu. Kiểm tra mạng rồi bấm Thử lại. Thử lại", c)
        self.assertIn("data-bdh-lai", h)
        h, c = self.ve(None)
        self.assertIn('aria-busy="true"', h)
        self.assertEqual(c, "Kỳ Sàn Shop")
        self.assertEqual(self.ve(None, loi="quyen")[1], "Cần quyền xem")

    def test_dai_van_hanh_hong_rieng(self):
        self.mau()
        d = self.tra()
        c = self.ve(d, vh=None, vhLoi=True)[1]
        self.assertIn("Vận hành Thiếu dữ liệu 05 Chưa tải được số liệu. Thử lại", c)
        self.assertIn("53.114,00 MYR", c)
        c = self.ve(d, vhLoi=True)[1]
        self.assertIn("Chờ duyệt", c, "đang xem thì mất mạng: chip cũ ở lại")
        self.assertNotIn("Chưa tải được", c)
        c = self.ve(d, vh={"ocung": None, "saoluu": None, "cuacho": 3, "tygia": None, "ai": 0})[1]
        self.assertIn("Máy chủ chưa có số Chưa sao lưu Chờ duyệt 03 việc Thiếu dữ liệu 05 Tỷ giá chưa có số 0 tác vụ AI đang chạy", c)
        c = self.ve(d, vh=VH | {"saoluu": {"ketqua": "loi", "luc": "2026-12-22T02:00:00+07:00"}, "tygia": {"ngay": "2026-12-20", "la_giacu": True}})[1]
        self.assertIn("Sao lưu lỗi 02:00", c)
        self.assertIn("Tỷ giá quá hạn · 20/12", c)
        self.assertIn("Đã sao lưu 21/12 02:00", self.ve(d, vh=VH | {"saoluu": {"ketqua": "dat", "luc": "2026-12-21T02:00:00+07:00"}})[1])

    def test_so_cung_ky_02_cach(self):   # QĐ926 điểm 4, QĐ928, QĐ929
        self.mau()
        d, h, c = self.man()
        ck = d["the"]["doanhthu"]["cungky"]
        self.assertGreater(ck["ngay_thieu"], 0)
        pt = lambda v: (f"{abs(v) / 100:.1f}".replace(".", ",").replace(",0", "") + "%")
        self.assertIn(f"{'▲' if ck['bo']['tyle'] > 0 else '▼'} {pt(ck['bo']['tyle'])} so cùng kỳ tháng 11", c)
        self.assertNotIn("có thể lệch", c)
        self.assertIn(f">Bỏ {ck['ngay_thieu']:02d} ngày thiếu</option>", h.replace("\u00a0", " "))
        h2, c2 = self.ve(d, cach="giu")
        self.assertIn(f"{'▲' if ck['giu']['tyle'] > 0 else '▼'} {pt(ck['giu']['tyle'])} so cùng kỳ tháng 11 · có thể lệch", c2)
        self.assertIn('<option value="giu" selected>', h2)

    def ck(self, thieu=0, tyle=400, ky="2026-11", i=False, **x):
        k = {"ky": ky, "ngay_thieu": thieu, "bang0": {"truoc": x.get("truoc", []), "nay": x.get("nay", [])}, "it_ngay": {"truoc": x.get("it_truoc", []), "nay": x.get("it_nay", [])},
             **{c: {"tyle": tyle, "nay": None, "truoc": None} for c in ("bo", "giu")}}
        ham = f"bdhLuuY({json.dumps(k)}, true).join('')" if i else f"bdhCungKy({json.dumps(k)}, 'bo', false)"
        return node(f"console.log(JSON.stringify({ham}))").replace("\u00a0", " ")

    def test_cho_chon_cach_so_chi_hien_khi_co_ngay_thieu(self):   # QĐ949: không shop nào bị để ngoài, nên hết ngày thiếu thì 02 cách bằng nhau
        self.assertIn(">Bỏ 05 ngày thiếu</option>", self.ck(5))
        self.assertNotIn("data-bdh-ss", self.ck(0, truoc=[{"shop": "S2", "ten": "Shop B", "ngay_dau": None}], it_nay=[{"shop": "S3", "ten": "Shop C", "so_ngay": 21}]))
        self.assertEqual(self.ck(0, None), "")

    def test_luu_y_tinh_0(self):   # QĐ944, QĐ945, QĐ947
        s = [{"shop": "S2", "ten": "Shop B", "ngay_dau": None}, {"shop": "S3", "ten": "Shop C", "ngay_dau": None}]
        for ky, chu_ in (("2026-11", "tháng"), ("2026-W50", "tuần")):
            x = self.ck(0, 21500, ky, truoc=s)
            self.assertIn(f'<b class="bdh-l0">02 shop {chu_} trước chưa có số, tính 0</b>', x)
            self.assertNotIn(f"{chu_} này", x)
            x = self.ck(0, 21500, ky, truoc=s, nay=s[:1])
            self.assertIn(f'<b class="bdh-l0">02 shop {chu_} trước chưa có số, tính 0</b><b class="bdh-l0">01 shop {chu_} này chưa có số, tính 0</b>', x)
        x = {"truoc": [s[0], {"shop": "S3", "ten": "Shop C", "ngay_dau": 21}]}
        self.assertIn('<b class="bdh-l0">01 shop tháng trước chưa có số, tính 0</b><b class="bdh-l0">01 shop chưa có số của 21 ngày đầu tháng trước, tính 0</b>', self.ck(0, 21500, **x))
        self.assertEqual(self.ck(i=True, **x), " Tháng trước chưa có số, tính 0: Shop B. Chưa có số của 21 ngày đầu tháng trước, tính 0: Shop C.")

    def test_luu_y_ky_it_ngay_hon(self):   # QĐ949
        s = lambda *n: [{"shop": f"S{i}", "ten": "Shop " + "BCDE"[i], "so_ngay": x} for i, x in enumerate(n)]
        cau = lambda **x: re.findall(r'<b class="bdh-l0">(.*?)</b>', self.ck(0, -1600, **x))
        self.assertEqual(cau(it_nay=s(21)), ["Shop B: tháng này chỉ có dữ liệu của 21 ngày nên có kết quả như trên."])
        self.assertEqual(cau(it_nay=s(21, 21)), ["02 shop: tháng này chỉ có dữ liệu của 21 ngày nên có kết quả như trên."])
        self.assertEqual(cau(it_nay=s(21, 19), it_truoc=s(8)), ["Shop B: tháng trước chỉ có dữ liệu của 08 ngày nên có kết quả như trên.", "02 shop: tháng này chỉ có dữ liệu của 19 đến 21 ngày nên có kết quả như trên."])
        self.assertEqual(cau(it_nay=s(5), ky="2026-W50"), ["Shop B: tuần này chỉ có dữ liệu của 05 ngày nên có kết quả như trên."])
        self.assertEqual(self.ck(i=True, it_nay=s(21, 19)), " Số ngày có dữ liệu tháng này: Shop B 21 ngày, Shop C 19 ngày.")

    def test_tam_tinh(self):   # QĐ137: thiếu phần nào nói đúng phần đó
        self.ba_shop()
        self.tygia("2026-12", 5850)
        self.moi_ngay("S1", "2026-12-01", "2026-12-21", **DU)
        self.moi_ngay("S2", "2026-12-01", "2026-12-18", **DU)
        self.moi_ngay("S2", "2026-12-19", "2026-12-21", gmv=200000, so_don=80, qc_gmvmax=30000)
        self.moi_ngay("S3", "2026-12-01", "2026-12-21", **{k: v for k, v in DU.items() if k != "qc_gmvmax"})
        d, h, c = self.man()
        self.assertIn("Tạm tính thiếu hủy, hoàn 03 ngày", c)
        self.assertIn("%Ads tạm tính", c)
        self.assertIn("· tạm tính", c.split("04 · Chi phí/đơn", 1)[1].split("05 ·", 1)[0])
        self.assertIn("Shopee chưa có số", c)
        self.assertEqual(c.count("Tạm tính thiếu hủy, hoàn 03 ngày"), 2)   # thẻ Doanh thu, thẻ Hủy hoàn

    def test_chi_co_gia_tri_huy(self):
        """Tệp không có giá trị hoàn: nói rõ số chưa gồm hoàn, không vẽ thanh chia, không ghi hoàn 0%; số đơn hoàn vẫn hiện."""
        self.moi_ngay("S1", "2026-12-01", "2026-12-21", **{k: v for k, v in DU.items() if k != "giatri_hoan"})
        c = self.man()[2].split(" Hủy, hoàn ", 1)[1].split("Lợi nhuận", 1)[0]
        self.assertTrue(c.startswith("1.050,00 MYR"), c)
        self.assertIn("Tạm tính chưa gồm hoàn Hủy 1.050,00 Hoàn chưa có số Tỷ lệ hủy 2,5% · 42 đơn Tỷ lệ hoàn 1,3% · 21 đơn", c)
        self.assertNotIn("100%", c)
        self.assertEqual(c.count("Tạm tính"), 1, "01 dòng tạm tính, không ghi 02 lần")
        self.assertIn("Tạm tính thiếu hoàn", self.man()[2].split(" Quảng cáo ", 1)[0])

    def test_hoan_bang_0_la_co_so(self):
        self.moi_ngay("S1", "2026-12-01", "2026-12-21", **{**DU, "giatri_hoan": 0})
        c = self.man()[2]
        self.assertIn("Hủy 100% Hoàn 0%", c)
        self.assertNotIn("chưa gồm hoàn", c)

    def test_khong_co_huy_hoan(self):
        self.moi_ngay("S1", "2026-12-01", "2026-12-21", gmv=200000, so_don=80)
        self.tygia("2026-12", 5850)
        d, h, c = self.man()
        the = c.split("Hủy, hoàn Chưa có số", 1)[1]
        self.assertTrue(the.startswith(" Thiếu hủy, hoàn Tỷ lệ hủy Chưa có số Tỷ lệ hoàn Chưa có số"), the[:90])
        self.assertIn("Quảng cáo Chưa có số Thiếu quảng cáo %Ads trước thuế Chưa có số", c)
        self.assertIn("04 · Chi phí/đơn Chưa có số Thiếu quảng cáo", c)

    def test_ty_gia_thang_truoc(self):
        self.moi_ngay("S1", "2026-12-01", "2026-12-21", **DU)
        self.tygia("2026-11", 5812)
        _, h, c = self.man()
        self.assertIn("Đang dùng tỷ giá tháng trước Thiếu tỷ giá quản trị tháng 12/2026, VND tính theo tháng 11/2026: 5.812 VND/MYR. Nhập tỷ giá tháng", c)      # QĐ992
        self.assertIn('data-trang="07"', h)

    def test_thieu_ty_gia_02_loai_tien(self):
        self.shop("S3", "Shop C", kenh="k2", tien="VND")
        self.moi_ngay("S1", "2026-12-01", "2026-12-21", **DU)
        self.moi_ngay("S3", "2026-12-01", "2026-12-21", tien="VND", **{**DU, "gmv": 9000000, "giatri_huy": 200000, "giatri_hoan": 0, "qc_gmvmax": 1000000})
        d, h, c = self.man()
        self.assertIn("Thiếu tỷ giá quản trị tháng 12/2026 Nhập tỷ giá tháng", c)      # QĐ995
        self.assertNotIn("Chưa cộng chung", c)
        self.assertEqual((h.count('class="bdh-chia"'), h.count('class="bdh-ck'), "trophy" in h), (0, 0, False), "chưa có tỷ giá: không thanh chia sàn, không so cùng kỳ, không thứ hạng (QĐ995)")
        self.assertEqual(re.findall(r'<span class="h">(.*?)</span>', h), ["–"] * 2)
        self.assertIn("40.320,00 MYR 184.800.000 VND Chưa quy đổi VND", c)
        self.assertIn("GMV 42.000,00 MYR 189.000.000 VND", c)
        self.assertIn("Doanh thu ngày Có tỷ giá thì phần mềm quy đổi, cộng chung và vẽ biểu đồ.", c)
        self.assertIn("%Ads trước thuế Thiếu tỷ giá", c)
        self.assertIn("02 shop TikTok Shop, Shopee", c)
        self.assertNotIn("bdh-cot", h)
        self.assertIn("04 · Chi phí/đơn Chưa có số Thiếu tỷ giá", c)
        self.tygia("2026-12", 5850)
        d, h, c = self.man()
        self.assertIn("Tổng quy đổi 420.672.000 VND", c)
        self.assertIn("Doanh thu ngày (VND)", c)
        self.assertRegex(c, r"\d tr ")

    def test_tong_thang(self):   # QĐ926 điểm 3, QĐ928
        self.ba_shop()
        self.tygia("2026-11", 5812)
        self.moi_ngay("S1", "2026-11-01", "2026-11-30", **DU)
        self.moi_ngay("S2", "2026-11-01", "2026-11-30", **DU)
        self.them("S3", "2026-11", gmv=6000000, so_don=2400, giatri_huy=90000, giatri_hoan=60000, don_huy=30, don_hoan=20, qc_gmvmax=700000)
        d, h, c = self.man(ky="2026-11")
        self.assertIn("Shop C chỉ có tổng tháng 58.500,00 MYR , không có trong biểu đồ ngày.", c)
        self.assertIn("Shopee · tổng tháng", c)
        self.assertNotIn('class="c t', h)
        self.assertIn('class="bdh-cg" hidden', h)
        self.assertIn("Shop C chỉ có tổng tháng, tính là đủ cả tháng.", h.replace("\u00a0", " "))
        self.assertIn("Cao nhất 3.840,00 ", c)
        self.moi_ngay("S3", "2026-11-01", "2026-11-12", **DU)
        d, h, c = self.man(ky="2026-11")
        self.assertIn("Shop C dùng tổng tháng 58.500,00 MYR . Số theo ngày mới có 12/30 ngày. Tổng các cột nhỏ hơn số trên thẻ.", c)      # QĐ1009
        self.assertIn("Shop C dùng tổng tháng, tính là đủ cả tháng. Số theo ngày mới có 12/30 ngày.", h.replace("\u00a0", " "))
        self.assertNotIn("Shop C chỉ có tổng tháng", h.replace("\u00a0", " "))

    def test_tuan_va_ngay(self):
        self.mau()
        d, h, c = self.man(ky="2026-W51")
        self.assertIn("so cùng kỳ tuần 50" if d["the"]["doanhthu"]["cungky"]["bo"]["tyle"] is not None else "Chưa so được", c)
        self.assertEqual(len(COT.findall(h)), 7)
        self.assertNotIn("Hôm qua 1", c)
        self.assertIn("14/12 15/12 16/12 17/12 18/12 19/12 20/12", c)
        d, h, c = self.man(ky="2026-12-21")
        self.assertEqual((len(COT.findall(h)), h.count('class="c q')), (1, 1))
        self.assertIn("Hôm qua 1.803,60", c)
        self.assertIn('data-t="21/12: 1.803,60 MYR · có 02/03 shop"', h.replace("\u00a0", " "))
        self.assertNotIn("cao nhất", c)
        self.assertNotIn("Các ngày trước", c)
        self.assertRegex(c, r"– Shop C Shopee Chưa có số")

    def test_hop_thieu_du_lieu(self):
        self.mau()
        h = node(f"console.log(JSON.stringify(bdhHopThieu({json.dumps(self.tra(), ensure_ascii=False)})))")
        self.assertIn("Dữ liệu đang thiếu · 05 Đếm theo kỳ, sàn, shop đang chọn. Nạp đủ thì dòng tự đóng.", chu(h))
        self.assertIn("Shop B TikTok Shop 08/12 Nạp Shop B TikTok Shop 09/12 Nạp Shop C Shopee 19/12 Nạp", chu(h))
        self.assertEqual(h.count('data-trang="04"'), 5)

    def test_ten_shop_co_ky_tu_la(self):
        self.shop("S9", "<img src=x onerror=1> & \"B\"")
        self.moi_ngay("S9", "2026-12-01", "2026-12-05", **DU)
        self.tygia("2026-12", 5850)
        d, h, _ = self.man()
        self.assertNotIn("<img", h + node(f"console.log(JSON.stringify(bdhHopThieu({json.dumps(d, ensure_ascii=False)})))"))

    def test_san_tiktok_truoc_va_ten_shop_xuong_hang(self):
        self.mau()
        h = self.ve(self.tra())[0]
        self.assertLess(h.index('<option value="tiktokshop"'), h.index('<option value="shopee"'))
        self.assertIn(">Shop A</b>", h, "tên shop có khoảng trắng thường: xuống hàng giữa hai chữ")

    def test_tong_nap_giua_thang_chua_co_ngay_sau(self):   # QĐ984: "nạp 10/12", không có chữ "ngày"
        self.lo("T", "2026-12-10")
        self.them("S1", "2026-12", "T", gmv=90000)
        self.assertIn("tổng tháng, nạp 10/12", self.man(ky="2026-12")[2])

    def test_tong_giua_thang_cong_cac_ngay_sau(self):   # QĐ938, chữ QĐ984
        self.lo("T", "2026-12-10")
        self.them("S1", "2026-12", "T", gmv=90000)
        self.moi_ngay("S1", "2026-12-08", "2026-12-15", gmv=10000)
        for v in ({}, {"chat": True, "mb": True}):
            _, h, c = self.man(v, ky="2026-12")
            self.assertIn("Shop A: tổng tháng nạp 10/12 cộng 05 ngày sau đó, được 1.400,00 MYR . Số từng ngày đến hết 10/12 không cộng thêm.", c)
            self.assertIn("<em>tổng tháng + 05 ngày</em>", h.replace("\u00a0", " "), "đứng dòng riêng dưới tên sàn")
            self.assertNotIn("Tổng các cột nhỏ hơn", c)
            self.assertIn("Tính trước thuế vì chưa có hóa đơn quảng cáo.", h.replace("\u00a0", " "))      # QĐ987
            self.assertIn("Tỷ lệ hủy = số đơn hủy ÷ số đơn. Tỷ lệ hoàn = số đơn hoàn ÷ số đơn.", h.replace("\u00a0", " "))
            self.assertNotIn("Shop A dùng tổng tháng", c)      # chữ mới của câu này theo QĐ1009

    def test_tong_giua_thang_chua_co_ngay_truoc_do(self):   # QĐ984: chưa có số từng ngày nào đến ngày nạp thì không nhắc
        self.lo("T", "2026-12-10")
        self.them("S1", "2026-12", "T", gmv=90000)
        self.moi_ngay("S1", "2026-12-11", "2026-12-15", gmv=10000)
        _, _, c = self.man(ky="2026-12")
        self.assertIn("Shop A: tổng tháng nạp 10/12 cộng 05 ngày sau đó, được 1.400,00 MYR . Tổng các cột nhỏ hơn số trên thẻ.", c)
        self.assertNotIn("không cộng thêm", c)

    def test_tuan_lech_ghi_khoang_ngay(self):   # QĐ929
        self.ba_shop()
        self.tygia("2026-12", 5850)
        self.them("S3", "2026-W50", gmv=6000000, so_don=2400)
        d = self.tra(ky="2026-W50")
        self.assertTrue(d["the"]["doanhthu"]["tong"])
        self.assertNotIn("số của", self.ve(d)[1])
        d["the"]["doanhthu"]["tong"][0]["khoang"] = {"tu": "2026-12-06", "den": "2026-12-12"}
        _, c = self.ve(d)
        self.assertIn("Kỳ này chỉ có tổng tuần, chưa có số theo ngày. Shop C: số của 06/12 – 12/12.", c)
        self.moi_ngay("S1", "2026-12-07", "2026-12-13", **DU)
        d = self.tra(ky="2026-W50")
        d["the"]["doanhthu"]["tong"][0]["khoang"] = {"tu": "2026-12-06", "den": "2026-12-12"}
        self.assertIn("(số của 06/12 – 12/12)", self.ve(d)[1])

    def test_chi_co_tong_khong_do_ty_gia(self):   # QĐ35: 01 loại tiền, kỳ không có số ngày → nói theo dòng tổng, không vẽ trục trống
        self.them("S1", "2026-W50", gmv=1200000, so_don=120)
        for gia in (0, 5850):
            if gia:
                self.tygia("2026-12", gia)
            _, h, c = self.man(ky="2026-W50")
            self.assertIn("Doanh thu ngày Kỳ này chỉ có tổng tuần, chưa có số theo ngày. 10 câu hỏi", c)   # 01 câu; số từng shop đã có ở Doanh thu shop
            self.assertNotIn("Shop A chỉ có tổng tuần 12.000", c)
            self.assertNotIn("Có tỷ giá thì", c)
            self.assertNotIn("bdh-cot", h)

    def test_cot_ten_rong_hon_khi_co_hang_tong(self):   # "TikTok Shop · tổng tháng" nằm trên 01 dòng
        self.them("S1", "2026-W50", gmv=1200000, so_don=120)
        self.moi_ngay("S1", "2026-12-14", "2026-12-20", **DU)
        self.tygia("2026-12", 5850)
        for ky, co in (("2026-W50", 1), ("2026-W51", 0)):
            self.assertEqual(self.man(ky=ky)[1].count("bdh-kx bdh-kt"), co)
        self.assertIn("#p03:not(.chat) .bdh-kt .bdh-xh{grid-template-columns:28px 176px", CSS)

    def test_dong_vnd_trong_the_duoc_xuong_dong(self):
        self.mau()
        h = self.man()[1]
        self.assertIn('<div class="bdh-v">310.716.900 VND</div>', h)
        self.assertIn(".bdh-t .bdh-v{white-space:normal}", CSS)

    def chon_ky(self, h):
        """Ô Kỳ → [(tên nhóm, [(mã, chữ, đang chọn)])]; tên nhóm trống = phần trên."""
        s = re.search(r'<select data-bdh-loc="ky".*?</select>', h).group(0).replace("\u00a0", " ")
        ds = lambda x: [(m, t, " selected" in k) for m, k, t in re.findall(r'<option value="([^"]*)"([^>]*)>([^<]*)</option>', x)]
        return [("", ds(s.split("<optgroup", 1)[0]))] + [(n, ds(x)) for n, x in re.findall(r'<optgroup label="([^"]+)">(.*?)</optgroup>', s)]

    def test_o_ky_co_thang_tuan_da_co_so(self):   # QĐ926 điểm 3, QĐ927
        self.moi_ngay("S1", "2026-12-01", "2026-12-21", **DU)
        self.them("S1", "2026-09", gmv=1000000, so_don=100)
        self.them("S1", "2025-W49", gmv=500000, so_don=50)
        top, thang, tuan = self.chon_ky(self.man()[1])
        self.assertEqual([x[0] for x in top[1]], ["", "2026-11", "2026-W51", "2026-12-21"])
        self.assertEqual((thang[0], thang[1][0]), ("Tháng", ("2026-09", "Tháng 09/2026", False)))
        self.assertEqual(tuan[0], "Tuần")
        self.assertIn(("2026-W50", "Tuần 50 · 07/12–13/12", False), tuan[1])
        self.assertIn(("2025-W49", "Tuần 49/2025 · 01/12–07/12", False), tuan[1])
        self.assertFalse({x[0] for x in thang[1] + tuan[1]} & {"2026-12", "2026-11", "2026-W51"}, "không lặp kỳ ở phần trên")
        chon = [x for _, ds in self.chon_ky(self.man(ky="2025-W49")[1]) for x in ds]
        self.assertEqual([x[0] for x in chon if x[2]], ["2025-W49"])
        self.assertEqual(len([x for x in chon if x[0] == "2025-W49"]), 1, "kỳ đang xem chỉ hiện 01 lần")
        la = self.chon_ky(self.man(ky="2026-05")[1])
        self.assertEqual(la[0][1][0], ("2026-05", "Tháng 05/2026", True), "kỳ chưa có số vẫn hiện đúng tên")

    def test_o_ky_khong_co_ky_nao_thi_an_nhom(self):
        self.assertEqual([n for n, _ in self.chon_ky(self.man()[1])], [""])

    def test_loc_theo_san(self):
        self.mau()
        _, h, c = self.man(san="shopee")
        shop = re.search(r'<select data-bdh-loc="shop".*?</select>', h).group(0)
        self.assertEqual(re.findall(r">([^<]+)</option>", shop), ["Tất cả shop", "Shop C"])
        self.assertIn('<option value="shopee" selected>', h)
        self.assertIn("Shopee 100%", c)


class KiemHanhVi(unittest.TestCase):
    def test_tai_so_giu_so_cu_khi_loi(self):   # đổi bộ lọc hỏng mạng: số cũ ở lại, bộ lọc về đúng số đang hiện
        kq = node("""
          const goi = [], tb = []; let hong = null;
          globalThis.api = async d => { goi.push(d); if (d === '/dieuhanh/vanhanh') return {}; if (hong) throw hong; return {co_dulieu: true, n: goi.length}; };
          globalThis.bao = (t, l) => tb.push([t, l]);
          (async () => { const ra = {};
            await napBdh(); ra.dau = [BDH.d.n, BDH.loi]; BDH.loc.shop = 'S2'; hong = {status: 500}; await napBdh(); ra.loi = [BDH.d.n, BDH.loc.shop, BDH.loi]; ra.tb = tb.length;
            BDH.loc.shop = 'S9'; hong = {status: 404}; const p = napBdh(); hong = null; await p; ra.goi = goi.filter(x => x.includes('solieu'));
            hong = {status: 403}; await napBdh(); ra.quyen = [BDH.d, BDH.loi]; BDH.loi = ''; hong = {status: 500}; await napBdh(); ra.trang = [BDH.d, BDH.loi];
            bdhQuen(); ra.quen = [BDH.d, BDH.vao, BDH.loi]; O.ls = 'la'; ra.cach = [bdhCach()]; O.ls = 'giu'; ra.cach.push(bdhCach());
            console.log(JSON.stringify(ra)); })();""")
        self.assertEqual(kq["dau"], [2, ""])
        self.assertEqual((kq["loi"], kq["tb"]), ([2, "", ""], 1))
        self.assertEqual(kq["goi"][:3], ["/dieuhanh/solieu", "/dieuhanh/solieu?shop=S2", "/dieuhanh/solieu?shop=S9"])
        self.assertEqual((kq["quyen"], kq["trang"], kq["quen"]), ([None, "quyen"], [None, "loi"], [None, False, ""]))
        self.assertEqual(kq["cach"], ["bo", "giu"])


if __name__ == "__main__":
    unittest.main()
