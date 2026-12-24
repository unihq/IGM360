"""T129-C1 (QĐ927, QĐ931): ngày trong tệp là ngày thường, hay là tên của cả tuần, cả tháng. Tệp không nói rõ thì hỏi, nhớ theo bố cục."""
from kiemthu.ban0129 import test_t129c1_ghiso as c1g
from kiemthu.ban0129 import test_t129c1_trungdong as c1t
from kiemthu.ban0129.test_t129h2_doctep import NenDoc
from kiemthu.ban0129.test_t129h3_chepso import TD, NenChep

ADS = ["Ngày", "Shop", "GMV Max (RM)"]
K_ADS = {"cot": [*c1t.COT[:2], c1t.GMAX | {"cot": "C"}]}


def h(*ngay, shop="Shop A", so=100):
    return [[n, shop, so, 4] for n in ngay]


class KiemKy(NenChep):
    HOI_MOT_NGAY = True
    xem, tra, so, chon = c1t.KiemTrungDong.xem, c1t.KiemTrungDong.tra, staticmethod(c1t.KiemTrungDong.so), c1t.KiemTrungDong.chon

    def cau(self, *trang):
        return [(q["ly"], q["so_dong"], (q["dulieu"]["shop"] or {}).get("shop")) for q in self.xem(*trang)["cau"]]

    def test_mot_ngay_hoi_mot_cau_ca_tep(self):
        """Bán hàng và quảng cáo cùng ngày 23/11 ở 02 trang: 01 câu; "là ngày" thì ghi, "để chờ" thì 0 số."""
        ds = (("Bán", [TD, *h("2026-11-23", so=7000)], {}), ("Ads", [ADS, ["2026-11-23", "Shop A", 50]], K_ADS))
        q, = self.xem(*ds)["cau"]
        d = q["dulieu"]
        self.assertEqual((q["id"], q["ma"], q["ly"], q["so_dong"], d["trang"], d["ngay"], d["so_ngay"], [c["ma"] for c in q["chon"]]), ("CH5::tep:mot_ngay", "CH5", "mot_ngay", 2, None, ["2026-11-23"], 1, ["dung", "tuan_dau", "thang", "de_cho"]))
        y = self.tra(ds, "dung")
        self.assertEqual((y["cau"], y["theo_shop"][0]["gmv"]["so"], y["theo_shop"][0]["quangcao"]["so"], y["duoc_ghi"]), ([], 700000, 5000, True))
        y = self.tra(ds, "de_cho")
        self.assertEqual((y["cau"], y["theo_shop"], y["duoc_ghi"]), ([], [], False))

    def test_con_ngay_chua_ro_thi_chua_hoi_ky(self):
        """01 ngày rõ (11/11), 01 ngày chưa rõ thứ tự ngày, tháng (12/11): chỉ hỏi thứ tự, đếm đúng 02 shop; trả lời xong là 02 ngày thường."""
        ds = (("T", [TD, *(y for n in ("11/11/2026", "12/11/2026") for y in (*h(n), *h(n, shop="Shop B")))], {"cot": [c1t.COT[0] | {"kieu_ngay": ["dd/mm/yyyy"]}, *c1t.COT[1:]]}),)
        x = self.xem(*ds)
        self.assertEqual(([(q["ma"], q["ly"]) for q in x["cau"]], x["so_shop"]), ([("CH5", "dao")], 2))
        y = self.tra(ds, "dm")
        self.assertEqual((y["cau"], y["so_shop"], y["tu"], y["den"]), ([], 2, "2026-11-11", "2026-11-12"))

    def test_moi_trang_mot_ngay(self):
        trang = lambda *ngay: [(f"T{i}", [TD, *h(n)], {}) for i, n in enumerate(ngay)]
        self.assertEqual(self.cau(*trang(*(f"2026-12-{n:02d}" for n in range(7, 14)))), [], "mỗi ngày 01 trang")
        self.assertEqual(self.cau(*trang("2026-11-16", "2026-11-23", "2026-11-30", "2026-12-07")), [("tuan", 4, None)])
        self.assertEqual(self.cau(*trang("2026-10-31", "2026-11-30")), [("thang", 2, None)])

    def test_trang_moi_co_mot_ngay_ben_trang_du_ngay(self):
        """Trang tháng 11 ghi đủ ngày, trang tháng 12 cùng tên cột mới có ngày 01/12: không hỏi. Trang khác tên cột thì vẫn hỏi."""
        t11 = ("T11", [TD, *h("2026-11-28", "2026-11-29", "2026-11-30")], {})
        self.assertEqual(self.cau(t11, ("T12", [TD, *h("2026-12-01")], {})), [])
        self.assertEqual(self.cau(t11, ("Ads", [ADS, ["2026-12-01", "Shop A", 50]], K_ADS)), [("mot_ngay", 1, None)])
        self.assertEqual(self.cau(("T11", [TD, *h("2026-11-16", "2026-11-23", "2026-11-30")], {}), ("T12", [TD, *h("2026-12-07")], {})), [("tuan", 3, None), ("mot_ngay", 1, None)])

    def test_shop_ghi_tuan_trong_so_ngay(self):
        """Shop A ghi đủ ngày, Shop B chỉ có 03 ngày thứ Hai: hỏi riêng Shop B, số của Shop A không đổi."""
        ds = (("T", [TD, *h(*(f"2026-11-{n:02d}" for n in range(1, 31))), *h("2026-11-16", "2026-11-23", "2026-11-30", shop="Shop B", so=700)], {}),)
        self.assertEqual(self.cau(*ds), [("tuan_shop", 3, "S2")])
        a, b = self.tra(ds, "dung"), self.tra(ds, "de_cho")
        self.assertEqual(([(s["shop"], s["gmv"]["so"]) for s in a["theo_shop"]], [(s["shop"], s["gmv"]["so"]) for s in b["theo_shop"]]), ([("S1", 300000), ("S2", 210000)], [("S1", 300000)]))
        t = ds[0][1]
        self.assertEqual(self.cau(("T", [*t, ["2026-11-17", "Shop B", 0, 0]], {})), [], "hàng ghi số 0 cho biết là sổ ngày")
        self.assertEqual(self.cau(("T", t[:-1], {})), [], "02 ngày cách nhau 07 ngày của riêng 01 shop: không hỏi")
        hai = (("T10", [TD, *h("2026-10-05", "2026-10-06"), *h("2026-10-12", shop="Shop B")], {}), ("T11", [TD, *h("2026-11-03", "2026-11-04"), *h("2026-11-09", "2026-11-16", shop="Shop B")], {}))
        self.assertEqual(self.cau(*hai), [("tuan_shop", 3, "S2")], "gom mọi trang, 01 shop 01 câu")

    def test_xet_ca_dong_dang_hoi_ten_shop(self):
        """Bảng có 30 ngày mà phần lớn thuộc shop chưa rõ: không vì vậy mà tưởng bảng chỉ có 01 ngày."""
        x = self.xem(("T", [TD, *h("2026-11-10", "2026-11-11", shop="Shop Lạ"), *h("2026-11-12")], {}))
        self.assertEqual([q["ma"] for q in x["cau"]], ["CH8"])


class KiemNhoKy(NenDoc):
    HOI_MOT_NGAY = True
    nap_doc, goi_api, ghi, tra, dc, so, hoi = (getattr(c1g.KiemGhi, x) for x in ("nap_doc", "goi_api", "ghi", "tra", "dc", "so", "hoi"))

    def test_tep_sau_cung_bo_cuc_khong_hoi_lai(self):
        lo = self.nap_doc((15, "Shop A", 100, 4))
        self.assertEqual(self.hoi(self.xem(lo)), ["CH5::tep:mot_ngay"])
        self.assertEqual(self.hoi(self.xem(self.nap_doc((16, "Shop A", 100, 4), ten="a2.csv", bocuc_cu=True))), ["CH5::tep:mot_ngay"], "chưa ghi số thì chưa nhớ")
        self.tra(lo, "CH5::tep:mot_ngay", "dung")
        self.ghi(lo)
        b = self.nap_doc((17, "Shop A", 100, 4), ten="b.csv", bocuc_cu=True)
        x = self.xem(b)
        self.assertEqual((x["luot"], x["cau"], x["duoc_ghi"]), (0, [], True))
        c = self.nap_doc((1, "Shop A", 100, 4), (8, "Shop A", 100, 4), (15, "Shop A", 100, 4), ten="c.csv", bocuc_cu=True)
        self.assertEqual(self.hoi(self.xem(c)), ["CH5::1:tuan"], "mỗi kiểu câu nhớ riêng")

    def test_nho_rieng_tung_shop(self):
        ngay = [(n, "Shop A", 100, 4) for n in range(1, 21)]
        lo = self.nap_doc(*ngay, *((n, "Shop B", 100, 4) for n in (1, 8, 15)))
        self.assertEqual(self.hoi(self.xem(lo)), ["CH5::tuan_shop:S2"])
        self.tra(lo, "CH5::tuan_shop:S2", "dung")
        self.ghi(lo)
        hai = self.xem(self.nap_doc(*ngay, *((n, "Shop B", 100, 4) for n in (2, 9, 16)), ten="b.csv", bocuc_cu=True))
        self.assertEqual((hai["luot"], [q["ma"] for q in hai["cau"]]), (0, ["CH13"]), "chỉ hỏi số cũ không còn trong tệp")
        ba = self.nap_doc(*((n, "Shop B", 100, 4) for n in range(1, 21)), *((n, "Shop A", 100, 4) for n in (1, 8, 15)), ten="c.csv", bocuc_cu=True)
        self.assertEqual(self.hoi(self.xem(ba)), ["CH5::tuan_shop:S1"])

    def test_de_cho_thi_khong_nho(self):
        lo = self.nap_doc(*((n, "Shop A", 100, 4) for n in range(1, 21)), *((n, "Shop B", 100, 4) for n in (1, 8, 15)))
        self.tra(lo, "CH5::tuan_shop:S2", "de_cho")
        self.ghi(lo)
        x = self.xem(self.nap_doc(*((n, "Shop A", 100, 5) for n in range(1, 21)), *((n, "Shop B", 100, 4) for n in (1, 8, 15)), ten="b.csv", bocuc_cu=True))
        self.assertEqual(self.hoi(x), ["CH5::tuan_shop:S2"])

    def test_ai_doc_lai_van_nho(self):
        """Bấm "Để AI đọc lại": câu đã trả lời ở bố cục cũ vẫn áp được."""
        lo = self.nap_doc((15, "Shop A", 100, 4))
        self.tra(lo, "CH5::tep:mot_ngay", "dung")
        self.ghi(lo)
        x = self.xem(self.nap_doc((17, "Shop A", 100, 4), ten="b.csv"))
        self.assertEqual((x["luot"], x["cau"]), (1, []))
