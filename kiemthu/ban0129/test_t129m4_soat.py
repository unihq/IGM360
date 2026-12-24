"""T129-M4: các chỗ màn 04 nêu sai số hoặc khác bản đã duyệt (QĐ921, QĐ939, QĐ940, QĐ941, QĐ951).

Số trong bài đều tính tay. AI giả, Drive giả, tên giả, số giả, 0 mạng, 0 trình duyệt.
"""
import json
import re
import unittest

from kiemthu.ban0129 import test_t129c1_tong as c1t
from kiemthu.ban0129 import test_t129c1_trungdong as trung
from kiemthu.ban0129 import test_t129m4_man04 as m
from kiemthu.ban0129.test_t129c1_tong import ng
from kiemthu.ban0129.test_t129h3_chepso import COT, TD, NenChep
from kiemthu.ban0129.test_t129r3_man03 import APP

NGAY, THANG = m.NGAY, m.THANG


def bao(x, ma):
    return [b for b in x["bao"] if b["ma"] == ma]


class KiemKhopTong(NenChep):
    """Số "Khớp tổng" là tổng của đúng các dòng sẽ ghi; không so được thì nói chưa so (QĐ921)."""
    xem, chu_ = m.KiemHangBo.xem, m.KiemHangBo.chu_
    H1 = (["14/12/2026", "Shop A", 100.1, 2], ["14/12/2026", "Shop B", 70.2, 1])
    H2 = (["15/12/2026", "Shop A", 200.3, 3], ["15/12/2026", "Shop B", 190.3, 4])

    def bang_(self, *hang):
        return self.xem(("T", [TD, *map(list, hang)], {"hang_tong": [{"cot": "A", "phep": "bat_dau", "gia_tri": ["Tổng"]}]}))

    def khop(self, x):
        return [(k["cot"], k["tep"]["so"], k["lech"]) for k in x["khop"] or ()]

    def test_mot_ngay_co_hang_tong(self):
        x = self.bang_(*self.H1, ["Tổng", None, 170.3, 3], *self.H2)
        self.assertEqual((self.khop(x), x["tong_chua_so"], bao(x, "lech_tong"), x["theo_shop_tong"][0]["gmv"]["so"]), ([], True, [], 56090))
        t = self.chu_(x)
        self.assertIn("Chưa so tổng trong tệpTính được 560,90 MYR", t)
        self.assertNotIn("Khớp tổng", t)

    def test_cot_toan_0_khong_du_hang_tong(self):
        """KT-0129-87: chỉ ngày đầu có hàng tổng, đơn hủy và giá trị hủy toàn 0: 0 = 0 không phải là khớp tổng cả tệp."""
        huy = {"cot": [*COT, {"cot": "E", "truong": "don_huy", "kieu": "so"}, {"cot": "F", "truong": "giatri_huy", "kieu": "tien"}], "hang_tong": [{"cot": "A", "phep": "bat_dau", "gia_tri": ["Tổng"]}]}
        td, k0 = [*TD, "Đơn hủy", "Giá trị hủy (RM)"], lambda ds: [[*y, 0, 0] for y in ds]
        x = self.xem(("T", [td, *k0(self.H1), ["Tổng", None, 170.3, 3, 0, 0], *k0(self.H2)], huy))
        self.assertEqual((self.khop(x), x["tong_chua_so"]), ([], True))
        self.assertIn("Chưa so tổng trong tệp", self.chu_(x))
        x = self.xem(("T", [td, *k0(self.H1), ["Tổng", None, 170.3, 3, 0, 0], *k0(self.H2), ["Tổng", None, 390.6, 7, 0, 0]], huy))
        self.assertEqual(self.khop(x), [("gmv", 56090, False), ("so_don", 10, False), ("don_huy", 0, False), ("giatri_huy", 0, False)], "đủ hàng tổng thì cột toàn 0 vẫn so")

    def test_du_hai_ngay_co_hang_tong(self):
        x = self.bang_(*self.H1, ["Tổng", None, 170.3, 3], *self.H2, ["Tổng", None, 390.6, 7])
        self.assertEqual((self.khop(x), x["tong_chua_so"]), ([("gmv", 56090, False), ("so_don", 10, False)], False))
        self.assertIn("Khớp tổng GMV trong tệp560,90 MYR", self.chu_(x))

    def test_tong_ngay_va_tong_tuan(self):
        """Tổng ngày 14 = 170, tổng tuần một = 370, tổng tuần hai = 110: cả tệp 480, không lấy 170 + 110."""
        x = self.bang_(["14/12/2026", "Shop A", 100, 1], ["14/12/2026", "Shop B", 70, 1], ["Tổng ngày", None, 170, 2], ["15/12/2026", "Shop A", 200, 1], ["Tổng tuần 1", None, 370, 3],
                       ["21/12/2026", "Shop A", 50, 1], ["22/12/2026", "Shop A", 60, 1], ["Tổng tuần 2", None, 110, 2])
        self.assertEqual(self.khop(x), [("gmv", 48000, False), ("so_don", 5, False)])

    def test_tep_khong_co_hang_tong(self):
        x = self.bang_(*self.H1)
        self.assertEqual((self.khop(x), x["tong_chua_so"]), ([], False))
        self.assertIn("Tệp không có hàng tổngTính được 170,30 MYR", self.chu_(x))

    def test_lech_vai_ngay_luon_hien(self):
        """GMV của 01 ngày lệch không bị che khi trường đang nêu ở đầu trang là trường khác (QĐ939)."""
        x = {k: v for k, v in self.bang_(*self.H1).items()}
        b = {"ma": "lech_tong", "so": 1, "them": {"trang": "T", "hang": 4, "cot": "C", "tieu_de": "GMV (RM)", "tep": "180.3", "tinh": "170.3", "truong": "gmv"}}
        so = lambda t, a: {"tien": t, "so": a}
        cau = "Hàng tổng (hàng 4), cột GMV (RM): trong tệp 180,30, cộng các hàng được 170,30"      # QĐ991
        for cot, tien, thay in (("so_don", None, True), ("gmv", "MYR", False)):
            t = self.chu_(x | {"bao": [b], "khop": [{"cot": cot, "tep": so(tien, 9), "tinh": so(tien, 3), "lech": True}]})
            self.assertEqual(cau in t, thay, t)


class KiemTongKy(c1t.NenTong):
    HOI_MOT_NGAY = True
    man = m.KiemMan.man

    def test_dau_trang_neu_tong_thang_lech(self):
        """Cột tổng tháng trong tệp lệch tổng các ngày: đầu trang nói lệch, không nói tệp không có hàng tổng."""
        hang = [h for h in ng(12, 1, 12, 100) if h[0][-2:] not in ("08", "09")] + ng(12, 1, 12, 33, "Shop B")
        x = self.xem(self.nap_ky((NGAY, hang), (THANG, [("12/2026", "Shop A", 1217, 22)])))
        self.man(x, co=("Lệch tổng GMV trong tệpTính lại 1.000,00 · trong tệp 1.217,00 · lệch 217,00 MYR",), khong=("Tệp không có hàng tổng",))

    def test_hai_shop_lech_bu_nhau(self):
        hang = ng(12, 1, 10, 100) + ng(12, 1, 10, 50, "Shop B")
        x = self.xem(self.nap_ky((NGAY, hang), (THANG, [("12/2026", "Shop A", 1100, 20), ("12/2026", "Shop B", 400, 20)])))
        t = "\n".join(self.man(x))
        self.assertRegex(t, r"Lệch tổng GMV trong tệpTính lại (1\.000,00 · trong tệp 1\.100,00|500,00 · trong tệp 400,00) · lệch 100,00 MYR")

    def test_cau_ve_ngay_van_hien_tong(self):
        """Câu về ngày, tuần không làm đổi tổng: vẫn hiện tổng và số theo shop, chỉ ngày của shop được hỏi còn chờ (QĐ921, QĐ940)."""
        x = self.xem(self.ngay_(ng(11, 1, 30, 100) + [(f"2026-11-{n}", "Shop B", 700, 4) for n in (16, 23, 30)]))
        self.assertEqual([q["ma"] for q in x["cau"]], ["CH5"])
        self.assertFalse(x["duoc_ghi"])
        self.man(x, co=("Tệp không có hàng tổngTính được 5.100,00 MYR", "Shop A | 30 ngày, 01/11–30/11 | 30 | 3.000,00 | 60 | 50,00", "Shop B | Chờ trả lời | 3 | 2.100,00 | 12 | 175,00"),
                 khong=("Tổng GMV trong tệp",))

    def test_tuan_lech_van_la_tuan(self):
        x = self.xem(self.tuan_(("28/11/2026 - 04/12/2026", "Shop A", 700, 30)))
        self.assertEqual([q["ly"] for q in x["cau"]], ["tuan_lech"])
        self.man(x, co=("Bán hàng theo tuần 01 hàng Chỉ số shop Chờ trả lời Sửa cách hiểu", "Tệp chỉ có tổng tuần. Số này chỉ hiện ở kỳ Tuần, không có ở kỳ Tháng, kỳ ngày và biểu đồ ngày.", "Shop A | Chờ trả lời | 1 | 700,00 | 30 | 23,33"))      # QĐ991

    def test_ngay_thanh_tong_tuan(self):
        """Chính lô đã ghi số ngày, trả lời lại là số cả tuần: khối theo tuần đã nêu, không báo mất số (QĐ941)."""
        lo = self.ngay_([("2026-11-23", "Shop A", 7000, 90)])
        i = self.xem(lo)["cau"][0]["id"]
        self.tra(lo, i, "dung")
        self.ghi(lo)
        x = self.tra(lo, i, "tuan_dau")
        s = x["sosanh"]
        self.assertEqual((s["khong_con"], s["dong"], [(y["truoc"], y["sau"]) for y in s["tong"]], x["duoc_ghi"]), (0, [], [(700_000, 700_000), (90, 90)], True))
        self.man(x, khong=("Không còn", "Tổng GMV", "−7.000,00"))
        self.ghi(lo, ghi_lai=True)
        self.assertEqual(self.kho(), {("S1", "2026-W48", None): 7000})

    def test_so_ngay_duoi_10(self):
        self.ghi_(self.ngay_([(f"2026-11-{n}", "Shop A", 100, 2) for n in (24, 26, 27)]))
        x = self.xem(self.tuan_(("23/11 - 29/11/2026", "Shop A", 7000, 90)))
        t = "\n".join(self.man(x))
        self.assertIn("tổng 03/07 ngày", t)


class KiemSoCu(m.KiemDaGhi):
    """Tệp nạp lại: dòng đang hỏi ghi "Chờ trả lời", đếm đủ dòng không còn trong tệp."""
    for _t in [k for k in vars(m.KiemDaGhi) if k.startswith("test")]:
        locals()[_t] = None
    del _t

    def test_dong_dang_hoi(self):
        self.nap_ghi((15, "Shop A", 100, 4), (16, "Shop A", 200, 5), (18, "Shop A", 300, 5))
        lo = self.nap_doc((15, "Shop A", 100, 4), (17, "Shop A", 200, 5), (18, "Shop A", 300, 5), ten="b.csv")
        x = self.xem(lo)
        t = m.chu(m.ve(x))
        self.assertIn("Shop A · 16/12 | GMV (MYR) | 200,00 | Chờ trả lời", t)
        self.assertIn("Bán hàng theo ngày 03 hàng Chỉ số shop Chờ trả lời Sửa cách hiểu", t)      # QĐ991
        for gon in (False, True):
            self.assertIn("Bỏ 01 dòng GMV 600,00 Giữ 01 dòng GMV 800,00 Trả lời khác", " ".join(m.chu(m.ve(x, gon))), "tổng GMV của tệp theo từng cách (QĐ921)")
        t = m.chu(m.ve(self.tra(lo, "CH13::dong_mat", "giu")))
        self.assertTrue(any(y.startswith("Dòng Shop A ngày 16/12 không còn trong tệp: giữ 01 dòng") and "GMV" not in y for y in t), t)
        vang = x | {"cau": [q | {"chon": [c | {"ketqua": None} for c in q["chon"]]} for q in x["cau"]]}
        self.assertTrue(any(y.startswith("Bỏ 01 dòng Giữ 01 dòng") for y in m.chu(m.ve(vang))), "chưa có số thì nút như cũ")
        self.assertIn("Shop A · 16/12 | GMV (MYR) | 200,00 | 200,00 | 0,00", [y.replace("| 0", "| 0,00") if y.endswith("| 0") else y for y in t])
        self.assertIn("Bán hàng theo ngày 03 hàng Chỉ số shop Sẽ ghi Sửa cách hiểu", t)      # QĐ991
        t = m.chu(m.ve(self.tra(lo, "CH13::dong_mat", "bo")))
        self.assertIn("Shop A · 16/12 | GMV (MYR) | 200,00 | Không còn", t)

    def test_tep_cu_hon(self):
        self.nap_ghi((15, "Shop A", 100, 4), (16, "Shop A", 100, 4), (17, "Shop A", 100, 4))
        x = self.xem(self.nap_doc((15, "Shop A", 100, 4), (16, "Shop A", 100, 4), ten="c.csv"))
        self.assertIn("01 Không còn trong tệp · giữ số cũ", "\n".join(m.chu(m.ve(x))))


class KiemPhan(NenChep):
    """Phần nào có câu chưa trả lời mới ghi "Chờ trả lời"; số dòng của phần kể cả dòng đang hỏi (QĐ921, QĐ924)."""
    xem, chu_, chon, tra = m.KiemHangBo.xem, m.KiemHangBo.chu_, m.KiemHangBo.chon, m.KiemHangBo.tra

    def phan(self, x):
        return [(p["ghi_vao"], p["tinhtrang"], p["so_dong"]) for p in x["phan"]]

    def test_cau_quang_cao(self):
        ds = (("T", [[*TD, "GMV Max (RM)"], ["14/12/2026", "Shop A", 100, 4, 9], ["15/12/2026", "Shop A", 100, 4, 9], ["15/12/2026", "Shop A", None, None, 5]], {"cot": [*COT, trung.GMAX]}),)
        x = self.xem(*ds)
        self.assertEqual([(q["ma"], q["dulieu"]["nhom"]) for q in x["cau"]], [("CH16", "quangcao")])
        self.assertEqual(self.phan(x), [("chiso_shop", "se_ghi", 2), ("quangcao_tieu", "cho_traloi", 3)])
        self.assertFalse(x["duoc_ghi"])

    def test_cau_nhieu_hang(self):
        x = self.xem(("T", [TD, *(["15/12/2026", "Shop A", v, n] for v, n in ((100, 4), (20, 1), (7.5, 1)))], {}))
        self.assertEqual([q["ma"] for q in x["cau"]], ["CH16"])
        self.assertEqual(self.phan(x), [("chiso_shop", "cho_traloi", 3)])


class KiemCauHoi(unittest.TestCase):
    """Chữ của từng câu theo bản đã duyệt (QĐ921)."""

    def man(self, q, gon=False, mo=False, **d):
        q = {"id": q["ma"] + "::x", "so_dong": 21, "con_lai": 21, "ly": None, "ai": None, "traloi": None, "con_ro": True, **q}
        x = {"trangthai": "hoi", "nhap": None, "da_ghi": None, "sosanh": None, "bocuc": {"kieu": "moi"}, "luot": 1, "dau_xem": None, "so_dong": 21, "so_shop": 1, "tu": None, "den": None, "tep_la": "Số bán",
             "phan": [{"ma": "p1", "loai": "chiso_shop_ngay", "ghi_vao": "chiso_shop", "tinhtrang": "cho_traloi", "so_dong": 21, "cot": [], "mau": [], "trang": ["Chi QC"], "ky": None, "tu_ban": None}],
             "bao": [], "khop": None, "theo_shop": None, "theo_shop_tong": None, "duoc_ghi": False, "cau": [q], "tien_le": {"MYR": 2}, **d}
        t = "\n".join(m.chu(m.ve(x, gon, khac={q["id"]: 1} if mo else {})))
        self.assertIsNone(m.XAU.search(t), t)
        return t

    def test_ch1(self):
        q = {"ma": "CH1", "chon": [{"ma": c} for c in ("quangcao_tieu", "chiso_shop", "doichieu", "giu_goc", "de_cho")], "dulieu": {
            "trang": "Chi QC", "cac_cot": [{"cot": c, "tieu_de": t} for c, t in zip("ABC", ("Ngày", "Số tiền", "Số đơn"))],
            "hang_mau": [{"hang": n + 1, "o_cot": ["A", "B", "C"], "o": [f"2026-12-0{n}", str(n * 10), str(n)]} for n in (1, 2, 3)]}}
        t = self.man(q)
        self.assertIn("Trang tính “Chi QC” thuộc loại số liệu gì? 21 hàng · cột Ngày, Số tiền, Số đơn\nNgày | Số tiền | Số đơn\n01/12 | 10 | 1\n02/12 | 20 | 2\n03/12 | 30 | 3\n", t)      # QĐ991
        self.assertIn("\nCâu trả lờiGửi\nGhi nhận phần đã rõ Chờ xác nhận: 21 hàng ở trang tính “Chi QC”\n", t)      # ô gõ mở sẵn thay hàng nút (QĐ953, QĐ955) (QĐ991)
        for nut in ("Chi phí quảng cáo", "Chỉ để đối chiếu", "Giữ ở bản gốc", "Trả lời khác", "Để 21 hàng chờ"):      # QĐ991
            self.assertNotIn(nut, t)

    def shop(self, **k):
        return {"ma": "CH8", "ly": "ten_la", "so_dong": 18, "con_lai": 18, "chon": [{"ma": "S1"}, {"ma": "S2"}, {"ma": "de_cho"}], "dulieu": {"ten_tep": "Shop Mới", "tu": "2026-12-01", "den": "2026-12-18", "gmv": None, "shop": [
            {"shop": "S1", "ten": "Shop A", "san": "tiktokshop", "tien": "MYR"}, {"shop": "S2", "ten": "Shop C", "san": "shopee", "tien": "MYR"}]}, **k}

    def test_ten_shop(self):
        """Có gợi ý thì hiện nút đó và "Shop khác"; không có thì chỉ "Shop khác", bấm mới mở danh sách. Sàn ghi đúng tên (QĐ921, ảnh 604)."""
        t = self.man(self.shop(ai={"chon": "S2", "chon_san": True, "can": None}))
        self.assertIn("Shop C Shopee · MYR\nShop khác Trả lời khác\nGhi nhận phần đã rõ Chờ xác nhận: 18 hàng của “Shop Mới” 01/12–18/12\n", t)      # QĐ991
        self.assertNotIn("Shop A", t)
        t = self.man(self.shop())
        self.assertIn("Shop khác Trả lời khác\nGhi nhận phần đã rõ", t)
        self.assertNotIn("Shop A", t)
        self.assertNotIn("Khai shop mới", t)
        t = self.man(self.shop(), mo=True)
        self.assertIn("Shop A TikTok Shop · MYR", t)
        self.assertIn("Khai shop mới", t)
        self.assertNotIn("tiktokshop", t)

    def test_dao_ngay_thang(self):
        q = {"ma": "CH5", "ly": "dao", "chon": [{"ma": "dm"}, {"ma": "md"}], "dulieu": {"kieu": "dao", "mau": [{"o": "A2", "chu": "4/5/2026"}]}}
        self.assertIn("“4/5/2026” là ngày 04 tháng 5 hay ngày 05 tháng 4?", self.man(q))

    def test_trong_ten_shop(self):
        q = {"ma": "CH6", "so_dong": 6, "con_lai": 6, "chon": [{"ma": "nhu_hang_tren"}, {"ma": "bo"}, {"ma": "de_cho"}], "dulieu": {"thieu": "shop", "cot": "B", "trang": "", "hang_tren": "Shop B", "cac_cot": [
            {"cot": c, "tieu_de": x} for c, x in zip("ABCDE", ("Ngày", "Tên shop", "GMV", "Số đơn", "Quảng cáo"))], "hang_mau": [{"hang": h, "o_cot": list("ACDE"), "o": [f"2026-12-0{h - 1} 00:00:00", "10", "1", "2"]} for h in (3, 4)]}}
        t = self.man(q)
        self.assertIn("Hàng 3 đến hàng 4 · hàng trên ghi Shop B", t)
        self.assertIn("3 | 02/12 | Trống | 10", t)
        self.assertIn("\n3 | 02/12 | Trống | 10\n", self.man(q, True), "điện thoại chỉ đủ chỗ cho 03 cột")

    def test_trung_tep(self):
        q = {"ma": "CH15", "ly": "tep", "chon": [{"ma": "bo"}, {"ma": "thay"}, {"ma": "ghi"}], "dulieu": {"tep_cu": ["a.csv"], "bang": [], "doan": [], "dong": [
            {"ten": "Shop A", "ngay_cu": "2026-11-01", "ngay": "2026-12-01", "gmv": {"tien": "MYR", "so": 1000}, "so_don": {"tien": None, "so": 3}}]}}
        self.assertIn("Shop | Ngày ở tệp trước | Ngày ở tệp này | GMV | Số đơn", self.man(q))
        self.assertIn("Shop | Tệp trước | Tệp này | GMV | Đơn\nShop A | 01/11 | 01/12 | 10,00 | 3", self.man(q, True))

    def test_loai_tien_ca_tep(self):
        q = {"ma": "CH3", "chon": [{"ma": "MYR"}, {"ma": "VND"}, {"ma": "de_cho"}], "dulieu": {"khai": None, "dong": [], "mau": [{"chu": "803,60"}], "cac_cot": [{"cot": "C", "tieu_de": "GMV"}],
                                                                                                "shop": [{"ten_tep": f"Shop {c}", "ten": f"Shop {c}", "tien": "MYR", "so_dong": 1} for c in "AB"]}}
        self.assertIn("21 hàng · mẫu 803,60 · Shop A, Shop B đang khai MYR", self.man(q))      # QĐ991

    def test_dong_cho_khong_dem_hai_lan(self):
        """02 dòng THB vừa "để chờ" vừa "chưa ghi được loại tiền": chân trang chỉ nêu 01 lần, 01 dòng còn lại nêu riêng, cộng đủ 03 (QĐ955)."""
        thb = {"ma": "tien_chua_ghi", "so": 2, "them": {"dong": [{"tien": "THB", "shop": "S1", "ten": "Shop A", "so_dong": 2}]}}
        t = self.man({"ma": "CH1", "chon": [], "dulieu": {}}, cau=[], trangthai="xem", duoc_ghi=True, so_dong=5, so_dong_ghi=5, khop=[], bao=[thb, {"ma": "cho", "so": 3, "them": {"so_ngay": 2, "ngay": [], "cung_tien": 2}}], cho=[{"cau": "", "ma": None, "so_dong": 1}])
        self.assertIn("05 dòng mới Chờ xác nhận: 01 hàng Chưa ghi: 02 hàng của Shop A, tiền THB\n", t)      # QĐ991

    def test_so_cuoi_cau_khong_dinh_cau_sau(self):
        r = json.loads(json.dumps(m.ve({}, viec="""console.log(JSON.stringify([cnaNb('ngày 23/12. Báo'), cnaNb('02 dòng')]));""")))
        self.assertEqual([x.replace("\u00a0", "_") for x in r], ["ngày 23/12. Báo", "02_dòng"])


class KiemMenu(unittest.TestCase):
    def test_cong_nap_ve_danh_sach(self):
        """Đang đọc 01 tệp mà bấm "Cổng nạp" ở menu: cùng đường với nút quay lại; các trang khác giữ như cũ (QĐ951)."""
        a = APP.index("else if (d.trang === '04' && S.trang === '04' && S.g !== '01' && CNA.lo)")
        self.assertLess(a, APP.index("else if (d.trang) { if (S.g !== '01') { S.trang = d.trang;"))
        self.assertRegex(APP[a:a + 300], r"cnaLui\(\); \}")

    def test_cot_danh_sach(self):
        """Ô của từng hàng đúng thứ tự đầu cột: Tệp, Số liệu, Nạp lúc, Drive (QĐ921)."""
        h = re.search(r'return `<tr data-cgn-hang.*?</tr>', APP, re.S).group()
        ds = [h.index(x) for x in ("cgn-ten", "${cnaSl(r)}", "${cgnLuc(r.tao_luc)}", "${cgnDr(")]
        self.assertEqual(ds, sorted(ds))


if __name__ == "__main__":
    unittest.main()
