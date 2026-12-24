"""Nhớ đơn vị ở mọi kiểu bảng, và so với số đã có của shop trước khi ghi (0.12.9 M4; QĐ990, QĐ931, QĐ958). Số bịa, tên giả, AI giả, 0 mạng."""
import tempfile
from contextlib import nullcontext
from pathlib import Path
from unittest import mock

from kiemthu.ban0128.test_t12801_bang import xlsx
from kiemthu.ban0129.test_t129h1_bannhin import hang as hang_xml
from kiemthu.ban0129.test_t129h3_chepso import o_ref
from kiemthu.ban0129.test_t129m4_bangy import NGAY, T, NenBang, bang, doc_
from kiemthu.ban0129.test_t129tdc_thu import hang
from maychu.hethong import bocuc

N2, N3 = (tuple(f"2026-{t}" for t in ds) for ds in (("12-01", "12-02", "12-04"), ("11-03", "11-04", "11-06")))
hai = lambda n: [*bang("Shop A", n), *bang("Shop B", n)]
NGHIN, DU = 330_000_000, 330_000


class KiemNhoSo(NenBang):
    def so(self, m):
        return {s["shop"]: s["gmv"] and s["gmv"]["so"] for s in m["theo_shop"] or ()}

    def loai(self, m):
        return sorted({i.partition(":")[0] for i in self.hoi(m)})

    def moi(self):
        self.doCleanups()
        self.setUp()

    # ---- hàng nằm dưới bảng
    def duoi(self, truoc, y, shop="Shop B", **k):
        """Bảng hàng 2–5, hàng 6 nằm dưới bảng; gõ `y` trước hoặc sau khi bấm "ghi" cho hàng 6."""
        lo = self.nap_bang([*hai(NGAY)[:4], ["2026-12-20", shop, 60, 1, 1]], cuoi=5, **k)
        i, = (i for i in self.hoi(self.xem(lo)) if i.startswith("CH7"))
        go = lambda: self.ap(lo, self.go_y(lo, "số ghi theo nghìn", [y], phan="p1"))
        if truoc:
            go()
        m = self.tra(lo, i, "ghi")
        return lo, m if truoc else go()

    def test_go_ca_bang_gom_hang_duoi(self):
        for truoc in (True, False):
            for shop, mong in (("Shop B", {"S1": NGHIN, "S2": 106_000_000}), ("Shop A", {"S1": 336_000_000, "S2": 100_000_000})):
                with self.subTest(truoc=truoc, shop=shop):
                    self.moi()
                    lo, m = self.duoi(truoc, doc_(he_so=1000), shop)
                    self.assertEqual((self.hoi(m), self.so(m)), ([], mong))

    def test_go_mot_shop_thi_hang_duoi_theo_dung_shop(self):
        y = doc_(he_so=1000) | {"cho": {"ten": "Shop A"}}
        for truoc in (True, False):
            with self.subTest(truoc):
                self.moi()
                _, m = self.duoi(truoc, y)
                self.assertEqual(self.so(m), {"S1": NGHIN, "S2": 106_000})

    def test_hang_duoi_ghi_roi_nap_tep_sau(self):
        lo, m = self.duoi(False, doc_(he_so=1000))
        self.ghi(lo)
        b = self.nap_bang([*hai(N2)[:4], ["2026-12-08", "Shop B", 60, 1, 1]], cuoi=5, nho=True, ten="b.csv")
        m = self.xem(b)
        self.assertEqual(self.loai(m), ["CH7"])
        m = self.tra(b, self.hoi(m)[0], "ghi")
        self.assertEqual((self.hoi(m), self.so(m)), ([], {"S1": NGHIN, "S2": 106_000_000}))

    def test_hang_duoi_tep_sau_khong_goi_ai(self):
        """QĐ994: tệp cùng bố cục không dùng lượt AI, kể cả khi có hàng dưới bảng (vẫn hỏi hàng đó). Hàng dưới có chữ ghi chú lạ thì AI đọc lại."""
        lo, m = self.duoi(False, doc_(he_so=1000))
        self.ghi(lo)
        for n, (duoi, ai) in enumerate(((["2026-12-08", "Shop B", 60, 1, 1], 0), (["2026-12-08", "Shop A", 60, 1, 1], 0), (["", "Số trên tính theo triệu", 60, 1, 1], 1), (["Tính theo triệu", "Shop B", 60, 1, 1], 1))):
            with self.subTest(duoi=duoi):
                self.goi.clear()
                b = self.nap_bang([*hai(N2)[:4], duoi], cuoi=5, nho=True, ten=f"b{n}.csv")
                self.assertEqual((self.loai(self.xem(b)), any("Máy đã chép số từ tệp và còn các câu" not in g[0] for g in self.goi)), (["CH7"], bool(ai)))          # lượt AI thử trả lời câu còn chờ không tính là đọc lại tệp

    def test_go_mot_shop_hang_duoi_cua_shop_khac(self):
        """Bảng chỉ có Shop A, câu gõ nêu Shop A, hàng dưới là Shop B: không nhân số của Shop B. Câu gõ không nêu shop thì cả bảng, gồm hàng dưới (QĐ958)."""
        for cho, mong in (({"ten": "Shop A"}, 6_000), ({}, 6_000_000)):
            for truoc in (True, False):
                with self.subTest(cho=cho, truoc=truoc):
                    self.moi()
                    lo = self.nap_bang([*bang("Shop A", NGAY), ["2026-12-20", "Shop B", 60, 1, 1]], cuoi=4)
                    go = lambda: self.ap(lo, self.go_y(lo, "số ghi theo nghìn", [doc_(he_so=1000) | {"cho": cho}], phan="p1"))
                    i, = (i for i in self.hoi(self.xem(lo)) if i.startswith("CH7"))
                    if truoc:
                        go()
                    m = self.tra(lo, i, "ghi")
                    m = m if truoc else go()
                    self.assertEqual((self.hoi(m), self.so(m)), ([], {"S1": NGHIN, "S2": mong}))

    # ---- bảng ngang: mỗi shop 01 cột
    def ngang(self, n, gia, ten, nho=True):
        lap = {"cot_dau": "B", "cot_cuoi": "C", "buoc": 1, "tieu_de": [{"truong": "shop", "hang": 1, "kieu": "chu"}], "cot": [{"lech": 0, "truong": "gmv", "kieu": "tien"}]}
        k = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1, 2], "hang_dau": 3, "cot": [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}], "nhom_lap": lap}
        lo = self.lo_moi("\n".join([";Shop A;Shop B", "Ngày;GMV (RM);GMV (RM)", *(f"{d};{g};{g}" for d, g in zip(n, gia))]).encode(), ten)
        with nullcontext() if nho else mock.patch.object(bocuc, "tim", return_value=None):
            self.doc(lo, {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": [k]})
        return lo, self.xem(lo)

    def test_bang_ngang_go_roi_nap_tep_sau(self):
        for bo_cuc in (True, False):
            for cho, hoi, mong in (({}, [], {"S1": NGHIN, "S2": NGHIN}), ({"ten": "Shop A"}, ["CH14"], None)):
                with self.subTest(bo_cuc=bo_cuc, cho=cho):
                    self.moi()
                    lo, m = self.ngang(NGAY, (1000, 1100, 1200), "a.csv", False)
                    m = self.ap(lo, self.go_y(lo, "số ghi theo nghìn", [doc_(he_so=1000) | {"cho": cho}], phan="p1"))
                    self.ghi(lo)
                    lo, m = self.ngang(N2, (1000, 1100, 1200), "b.csv", bo_cuc)
                    self.assertEqual(self.loai(m), hoi)
                    if mong:
                        self.assertEqual(self.so(m), mong)
                    else:
                        self.assertEqual(self.so(self.tra(lo, self.hoi(m)[0], 1)), {"S1": NGHIN, "S2": DU}, "chỉ hỏi Shop B")

    # ---- nhiều trang tính, tiêu đề giống hệt nhau
    def nhieu_trang(self, n, trang, ten, bo_cuc=True):
        """`trang` = [(tên trang tính, shop)]"""
        ds = [(t, [["Ngày", "Shop", "GMV (RM)", "Số đơn"], *([d, s, g, 5] for d, g in zip(n, (1000, 1100, 1200)))]) for t, s in trang]
        cot = [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}, {"cot": "B", "truong": "shop", "kieu": "chu"}, {"cot": "C", "truong": "gmv", "kieu": "tien"},
               {"cot": "D", "truong": "so_don", "kieu": "so"}]
        k = [{"ten": t, "sheet": t, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2, "cot": [dict(c) for c in cot]} for t, _ in trang]
        with tempfile.TemporaryDirectory() as d:
            than = xlsx(Path(d) / "t.xlsx", [(t, hang_xml(o_ref(h))) for t, h in ds]).read_bytes()
        lo = self.lo_moi(than, ten)
        with nullcontext() if bo_cuc else mock.patch.object(bocuc, "tim", return_value=None):
            self.doc(lo, {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": k})
        return lo, self.xem(lo)

    def test_nhieu_trang_giong_tieu_de(self):
        """Mỗi trang 01 shop: AI đọc lại, đảo thứ tự hay đổi tên trang thì mỗi shop vẫn còn đơn vị đã nói; trang của shop chưa nói thì hỏi hoặc giữ, không lặng lẽ ghi."""
        A, B, dung = ("Trang A", "Shop A"), ("Trang B", "Shop B"), {"S1": NGHIN, "S2": NGHIN}
        for ten, bo_cuc, sau in (("bố cục", True, [A, B]), ("đọc lại", False, [A, B]), ("đảo thứ tự", False, [B, A]), ("đổi tên trang", False, [("Tháng 1", "Shop A"), ("Tháng 2", "Shop B")])):
            with self.subTest(ten):
                self.moi()
                lo, m = self.nhieu_trang(NGAY, [A, B], "a.xlsx", False)
                for p in ("p1", "p2"):
                    m = self.ap(lo, self.go_y(lo, "số ghi theo nghìn", [doc_(he_so=1000)], phan=p))
                self.ghi(lo)
                _, m = self.nhieu_trang(N2, sau, "b.xlsx", bo_cuc)
                self.assertEqual((self.hoi(m), self.so(m)), ([], dung))

    def test_them_trang_cung_shop(self):
        """Tệp trước 01 trang, tệp sau thêm trang cùng tiêu đề, cùng shop: trang thêm cũng theo đơn vị đã nói."""
        lo, _ = self.nhieu_trang(NGAY, [("Trang A", "Shop A")], "a.xlsx", False)
        self.ap(lo, self.go_y(lo, "số ghi theo nghìn", [doc_(he_so=1000)], phan="p1"))
        self.ghi(lo)
        n = [("Trang A", "Shop A"), ("Trang B", "Shop A")]
        with mock.patch.object(self, "so", self.so):
            _, m = self.nhieu_trang(N2, n, "b.xlsx", False)
        self.assertEqual({i.partition(":")[0] for i in self.hoi(m)} - {"CH16"}, set())

    # ---- so với số đã có
    def dau(self, don_vi=1000):
        lo = self.nap_bang(hai(NGAY))
        self.ap(lo, self.go_y(lo, "số ghi theo nghìn" if don_vi > 1 else "số đã đủ", [doc_(he_so=don_vi)], phan="p1"))
        self.ghi(lo)

    def test_doi_chu_tieu_de_thi_hoi(self):
        """Tệp sau đổi chữ tiêu đề nên không còn khớp điều đã nhớ: số nhỏ hơn 1.000 lần thì hỏi, không lặng lẽ ghi."""
        self.dau()
        lo = self.nap_bang(hai(N2), gmv="Doanh thu (RM)", ten="b.csv")
        m = self.xem(lo)
        self.assertEqual((bool({*self.loai(m)} & {"CH11", "CH14"}), m["duoc_ghi"]), (True, False))

    def test_da_du_ma_tep_sau_theo_nghin_thi_hoi(self):
        self.dau(1)
        lo = self.nap_bang([[n, s, g / 1000, d, e] for n, s, g, d, e in hai(N2)], ten="b.csv", nho=True)
        m = self.xem(lo)
        self.assertEqual((bool({*self.loai(m)} & {"CH11", "CH14"}), m["duoc_ghi"]), (True, False))

    def test_mot_cot_lech_cung_hoi(self):
        """GMV đúng cỡ, riêng cột hoàn nhỏ hơn 1.000 lần: cũng hỏi."""
        lo = self.nap_bang([[*h[:4], 200] for h in hai(NGAY)])
        self.ghi(lo)
        lo = self.nap_bang([[*h[:4], 0.2] for h in hai(N2)], ten="b.csv", nho=True)
        self.assertEqual(self.loai(self.xem(lo)), ["CH11"])

    def test_nguoi_nap_vua_noi_thi_khong_hoi_lai(self):
        self.dau()
        lo = self.nap_bang(hai(N2), gmv="Doanh thu (RM)", ten="b.csv")
        m = self.ap(lo, self.go_y(lo, "số đã đủ", [doc_(he_so=1)], phan="p1"))
        self.assertEqual((self.hoi(m), self.so(m)), ([], {"S1": DU, "S2": DU}))

    def test_bam_nut_don_vi_o_tep_nay_thi_khong_hoi_lai(self):
        """Tệp trước ghi đủ đồng, tệp này GMV quá nhỏ nên máy hỏi đơn vị: bấm nút xong thì thôi, không hỏi thêm câu lệch cỡ."""
        lo = self.nap_bang([[n, s, g * 1000, d, e] for n, s, g, d, e in hai(NGAY)])
        self.ghi(lo)
        lo = self.nap_bang(hai(N2), gmv="GMV (RM, nghìn)", ten="b.csv")
        i = next(i for i in self.hoi(self.xem(lo)) if i.startswith("CH14"))
        for nut, mong in ((1000, NGHIN), (1, DU)):
            with self.subTest(nut):
                m = self.tra(lo, i, nut)
                self.assertEqual((self.hoi(m), self.so(m)), ([], {"S1": mong, "S2": mong}))

    def test_mot_don_nho_khong_hoi(self):
        """01 ngày chỉ có 01 đơn rất nhỏ là chuyện thường: xét cả bảng, không xét từng ngày."""
        self.ghi(self.nap_bang(hai(NGAY)))
        lo = self.nap_bang([*hai(N2), ["2026-12-05", "Shop A", 2, 1, 1]], ten="b.csv", nho=True)
        self.assertEqual(self.hoi(self.xem(lo)), [])

    def test_lech_duoi_30_lan_khong_hoi_tu_30_lan_thi_hoi(self):
        self.ghi(self.nap_bang([[*h[:4], 200] for h in hai(NGAY)]))
        for ten, hoan, hoi in (("b", 7, []), ("c", 6, ["CH11"])):
            with self.subTest(hoan):
                lo = self.nap_bang([[*h[:4], hoan] for h in hai(N2)], ten=f"{ten}.csv", nho=True)
                self.assertEqual(self.loai(self.xem(lo)), hoi)

    def test_shop_chua_co_so_thi_khong_co_gi_de_so(self):
        m = self.xem(self.nap_bang(hai(NGAY)))
        self.assertEqual((self.hoi(m), self.so(m)), ([], {"S1": DU, "S2": DU}))

    def test_so_binh_thuong_khong_hoi(self):
        self.dau()
        lo = self.nap_bang([[n, s, g * 3, d, e * 4] for n, s, g, d, e in hai(N2)], ten="b.csv", nho=True)
        m = self.xem(lo)
        self.assertEqual((self.hoi(m), self.so(m)), ([], {"S1": NGHIN * 3, "S2": NGHIN * 3}))
