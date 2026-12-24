"""Mỗi shop nhớ riêng đơn vị, loại tiền của mình (0.12.9 M4; QĐ924, QĐ931, QĐ935, QĐ958): trả lời cho shop này không đổi số của shop kia, tệp sau không hỏi lại điều
đã trả lời. Số bịa, tên giả, AI giả, 0 mạng."""
from unittest import mock

from kiemthu.ban0129.test_t129m4_bangy import NGAY, NenBang, bang, doc_
from kiemthu.ban0129.test_t129tdc_thu import hang, x
from maychu.hethong import doctep

N2, N3, N4, N5 = (tuple(f"2026-{t}" for t in ds) for ds in (("12-01", "12-02", "12-04"), ("11-03", "11-04", "11-06"), ("11-10", "11-11", "11-13"), ("11-17", "11-18", "11-20")))
hai = lambda n: [*bang("Shop A", n), *bang("Shop B", n)]
trong = lambda n: [*bang("Shop A", n)[:2], [n[2], None, 1200, 5, 5]]          # dòng cuối trống tên shop
NGHIN, DU = 330_000_000, 330_000


class KiemNhoRieng(NenBang):
    def so(self, m):
        return {s["shop"]: s["gmv"] and s["gmv"]["so"] for s in m["theo_shop"] or ()}

    def tep(self, hang_, **k):
        lo = self.nap_bang(hang_, ten=f"{hang_[0][0]}.csv", nho=True, **k)
        return lo, self.xem(lo)

    def tra_het(self, lo, m, **chon):
        """Trả lời hết câu hỏi theo loại câu → (các loại câu đã hỏi, màn cuối)."""
        ma = []
        while hoi := self.hoi(m):
            c = hoi[0].partition(":")[0]
            self.assertLess(len(ma), 8, hoi)
            ma, y = [*ma, c], chon[c]
            m = self.ap(lo, self.go_y(lo, f"là {y}", [x("dien_trong", hang(4), truong="shop", shop=y)], ma=c)) if str(y)[:4] == "Shop" else self.tra(lo, hoi[0], y)
        return ma, m

    def a_nghin(self):
        """Tệp 1: Shop A theo nghìn."""
        lo = self.nap_bang(trong(NGAY))
        self.ap(lo, self.go_y(lo, "hàng 4 là Shop A, số ghi theo nghìn", [x("dien_trong", hang(4), truong="shop", shop="Shop A"), doc_(he_so=1000)], ma="CH6"))
        self.ghi(lo)

    def a_b(self, don_vi):
        """Tệp 2: Shop A đã nhớ theo nghìn, Shop B trả lời `don_vi`."""
        self.a_nghin()
        lo, m = self.tep(hai(N2))
        ma, m = self.tra_het(lo, m, CH14=don_vi)
        self.assertEqual(({*ma}, self.so(m)), ({"CH14"}, {"S1": NGHIN, "S2": DU * don_vi}))
        return lo

    def test_dong_trong_la_shop_da_nho(self):
        self.a_nghin()
        lo, m = self.tep(trong(N2))
        ma, m = self.tra_het(lo, m, CH6="Shop A")
        self.assertEqual((ma, self.so(m)), (["CH6"], {"S1": NGHIN}))

    def test_dong_trong_la_shop_khac(self):
        for don_vi in (1, 1000):
            with self.subTest(don_vi):
                self.doCleanups()
                self.setUp()
                self.a_nghin()
                lo, m = self.tep(trong(N2))
                ma, m = self.tra_het(lo, m, CH6="Shop B", CH14=don_vi)
                self.assertEqual((ma[0], {*ma}, self.so(m)), ("CH6", {"CH6", "CH14"}, {"S1": 210_000_000, "S2": 120_000 * don_vi}))
                self.ghi(lo)
                self.assertEqual((lambda lo, m: (self.hoi(m), self.so(m)))(*self.tep(hai(N3))), ([], {"S1": NGHIN, "S2": DU * don_vi}))

    def test_hai_shop_khac_don_vi_qua_nhieu_tep(self):
        """Mỗi tệp sau đều 0 câu hỏi, số đúng đơn vị của từng shop, màn nêu shop nào đang nhân."""
        self.ghi(self.a_b(1))
        for n in (N3, N4, N5):
            lo, m = self.tep(hai(n))
            self.assertEqual((self.hoi(m), self.so(m), [(b["them"]["he_so"], b["them"]["ten"]) for b in m["bao"] if b["ma"] == "don_vi_go"]), ([], {"S1": NGHIN, "S2": DU}, [(1000, "Shop A")]), n)
            self.ghi(lo)
        for ten, mong in (("Shop A", {"S1": NGHIN}), ("Shop B", {"S2": DU})):
            _, m = self.tep(bang(ten, ("2026-10-06", "2026-10-07", "2026-10-09")))
            self.assertEqual((self.hoi(m), self.so(m)), ([], mong), ten)

    def test_go_du_ca_cot_thi_thay_dieu_da_nho(self):
        """Gõ "số đã đủ" cho cả bảng sau khi máy áp điều đã nhớ: mọi shop theo câu gõ, màn không còn báo theo nghìn, tệp sau theo câu gõ (QĐ958)."""
        lo = self.a_b(1)
        m = self.ap(lo, self.go_y(lo, "số đã đủ", [doc_(he_so=1)], phan="p1"))
        ma, m = self.tra_het(lo, m, CH14=1)
        self.assertEqual((ma, self.so(m), [b for b in m["bao"] if b["ma"] == "don_vi_go"]), ([], {"S1": DU, "S2": DU}, []))
        self.ghi(lo)
        _, m = self.tep(hai(N3))
        self.assertEqual((self.hoi(m), self.so(m)), ([], {"S1": DU, "S2": DU}))

    def test_go_rieng_cho_shop_da_nho(self):
        """Shop B còn đang hỏi, gõ "Shop A số đã đủ": Shop A theo câu gõ, màn không còn báo Shop A theo nghìn, tệp sau nhớ câu gõ."""
        self.a_nghin()
        lo, m = self.tep(hai(N2))
        self.assertEqual([b["them"]["ten"] for b in m["bao"] if b["ma"] == "don_vi_go"], ["Shop A"])
        m = self.ap(lo, self.go_y(lo, "Shop A số đã đủ", [doc_(he_so=1) | {"cho": {"ten": "Shop A"}}], phan="p1"))
        self.assertEqual([b for b in m["bao"] if b["ma"] == "don_vi_go"], [])
        _, m = self.tra_het(lo, m, CH14=1)
        self.assertEqual(self.so(m), {"S1": DU, "S2": DU})
        self.ghi(lo)
        _, m = self.tep(hai(N3))
        self.assertEqual((self.hoi(m), self.so(m)), ([], {"S1": DU, "S2": DU}))

    def test_go_o_cau_don_vi(self):
        for goc, y, mong in (("Shop B theo nghìn", doc_(he_so=1000) | {"cho": {"ten": "Shop B"}}, NGHIN), ("Shop B số đã đủ", doc_(he_so=1) | {"cho": {"ten": "Shop B"}}, DU), ("số đã đủ", doc_(he_so=1), DU)):
            with self.subTest(goc):
                self.doCleanups()
                self.setUp()
                self.a_nghin()
                lo, m = self.tep(hai(N2))
                m = self.ap(lo, self.go_y(lo, goc, [y], ma="CH14"))
                _, m = self.tra_het(lo, m, CH14=mong // DU)
                self.assertEqual(self.so(m), {"S1": NGHIN, "S2": mong})
                self.ghi(lo)
                _, m = self.tep(hai(N3))
                self.assertEqual((self.hoi(m), self.so(m)), ([], {"S1": NGHIN, "S2": mong}))

    def test_shop_khong_co_so_o_cot_dau_van_bi_hoi(self):
        """Shop B không có GMV, chỉ có hoàn: câu đơn vị của cột hoàn vẫn hỏi Shop B, không suy từ câu của shop khác."""
        self.a_nghin()
        lo, m = self.tep([*bang("Shop A", N2), *([n, "Shop B", None, 5, 5] for n in N2)])
        hoi = self.hoi(m)
        self.assertEqual(([i.partition(":")[0] for i in hoi], [q["dulieu"]["ten_shop"] for q in m["cau"] if q["id"] in hoi]), (["CH14"], ["Shop B"]))
        self.assertEqual(self.so(self.tra(lo, hoi[0], 1))["S1"], NGHIN)

    def test_tien_khi_trong_shop_hoac_ngay(self):
        """Tiêu đề không ghi loại tiền, có ô trống phải hỏi: tiền đã trả lời ở tệp 1 thì tệp sau không hỏi lại (QĐ939)."""
        k = {"gmv": "GMV", "e": "Hoàn"}
        ngay = lambda n: [*bang("Shop A", n)[:2], [None, "Shop A", 1200, 5, 5]]
        for ten, bang_, o in (("trống shop", trong, "shop"), ("trống ngày", ngay, "ngay")):
            for go in (True, False):
                with self.subTest(f"{ten}, {'gõ' if go else 'nút'}"):
                    self.doCleanups()
                    self.setUp()
                    lo = self.nap_bang(bang_(NGAY), **k)
                    if go:
                        self.ap(lo, self.go_y(lo, "hàng 4 như hàng trên, tiền USD", [x("dien_trong", hang(4), truong=o, theo_tren=True), doc_(tien="USD")], ma="CH3"))
                    ma, m = self.tra_het(lo, self.xem(lo), CH3="USD", CH6="nhu_hang_tren", CH16="cong")
                    self.assertEqual(self.so(m), {"S1": DU})
                    self.ghi(lo)
                    lo, m = self.tep(bang_(N2), **k)
                    ma, m = self.tra_het(lo, m, CH16="cong")
                    self.assertEqual((self.so(m), {s["tien"] for s in m["theo_shop"]} if "tien" in m["theo_shop"][0] else m["theo_shop"][0]["gmv"]["tien"]), ({"S1": DU}, "USD"))

    def test_shop_chua_khai_cong_ty(self):
        """Shop chưa khai công ty: số để chờ, đơn vị đã trả lời thì tệp sau không hỏi lại, chỉ hỏi công ty (QĐ931)."""
        for go in (True, False):
            with self.subTest("gõ" if go else "nút"):
                self.doCleanups()
                self.setUp()
                with mock.patch.object(doctep, "_shop", side_effect=lambda t, g=doctep._shop: [s | ({"congty": None} if s["ma"] == "S1" else {}) for s in g(t)]):
                    lo = self.nap_bang(hai(NGAY), gmv="GMV (RM, nghìn)" if not go else "GMV (RM)")
                    if go:
                        self.ap(lo, self.go_y(lo, "số ghi theo nghìn", [doc_(he_so=1000)], phan="p1"))
                    self.tra_het(lo, self.xem(lo), CH9="de_cho", CH14=1000)
                    self.ghi(lo)
                    lo, m = self.tep(hai(N2), gmv="GMV (RM, nghìn)" if not go else "GMV (RM)")
                    self.assertEqual({i.partition(":")[0] for i in self.hoi(m)}, {"CH9"})
                m = self.xem(lo)          # khai công ty xong: không hỏi lại đơn vị
                self.assertEqual((self.hoi(m), self.so(m)), ([], {"S1": NGHIN, "S2": NGHIN}))
