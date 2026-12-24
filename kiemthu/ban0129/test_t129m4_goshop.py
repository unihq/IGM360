"""Câu gõ "là Shop A" ở câu về tên shop (CH6, CH8, CH9) nói về cái tên, không theo danh sách hàng lúc gõ (KT-0129-169, 171; QĐ915, QĐ935, QĐ956): trả lời câu khác trước hay
sau, mở lại, ghi lại đều ra như tệp ghi thẳng tên shop đó. Số bịa, tên giả, AI giả, 0 mạng."""
import unittest
from unittest import mock

from kiemthu.ban0129.test_t129m4_bangy import NGAY, T, NenBang, khoang, x
from maychu.hethong import bocuc

TEN = {"CH6": None, "CH8": "Tiệm X", "CH9": "Shop B"}
O = {"CH14": ("95k", "theo_o", {NGAY[1]: 95000}), "CH12": ("abc", "de_cho", {})}


class Nen:
    def dau_ca(self, kieu):
        self.doCleanups()
        self.setUp()
        self.dc("UPDATE shop SET tien_ma = 'MYR' WHERE ma = 'S1'")
        if kieu == "CH9":
            self.dc("UPDATE shop SET congty_id = NULL WHERE ma = 'S2'")

    def cau(self, lo, ma):
        return next((i for i in self.hoi(self.xem(lo)) if i.startswith(ma)), None)

    def go_a(self, lo, kieu, them=(), chu=""):
        r = self.go_y(lo, "là Shop A" + chu, [x("shop", shop="Shop A"), *them], cau=self.cau(lo, kieu))
        self.assertEqual(r["trangthai"], "cho_ap", r["loi_ma"])
        return self.ap(lo, r)

    def kiem_ghi(self, lo, mong, kieu):
        """Ghi 01 lần là vào đủ; mở lại, ghi lại không hỏi thêm, sổ nguyên; thẻ câu vừa gõ còn ở phần đã trả lời."""
        m = self.xem(lo)
        self.assertEqual(self.hoi(m), [])
        self.assertIn((kieu, "tudo"), {(q["ma"], q["traloi"]["chon"]) for q in m["cau"]})
        self.ghi(lo)
        so = self.so_kho()
        self.assertEqual({(s, n): v[1] / 100 for (s, n, f), v in so.items() if f == "gmv"}, mong)
        self.assertEqual(self.hoi(self.xem(lo)), [])
        self.ghi(lo, ghi_lai=True)
        self.assertEqual(self.so_kho(), so)


class KiemGoShop(Nen, NenBang):
    def test_tra_loi_cau_khac_truoc_hoac_sau(self):
        """Hàng giữa còn chờ câu khác nên câu về tên shop chưa nêu; trả lời câu đó sau khi gõ thì hàng giữa cũng là Shop A."""
        for ma, (o, chon, them) in O.items():
            for kieu, ten in TEN.items():
                for truoc in False, True:
                    with self.subTest(kieu=kieu, ma=ma, cau_kia_truoc=truoc):
                        self.dau_ca(kieu)
                        lo = self.nap_bang([(n, ten, g, 5) for n, g in zip(NGAY, ("94100", o, "96300"))])
                        for viec in ("kia", "go", "kia") if truoc else ("go", "kia"):          # câu kia có khi chỉ hiện sau khi đã rõ shop
                            if viec == "go":
                                self.go_a(lo, kieu)
                            elif i := self.cau(lo, ma):
                                self.tra(lo, i, chon)
                        self.kiem_ghi(lo, {("S1", n): g for n, g in ({NGAY[0]: 94100, NGAY[2]: 96300} | them).items()}, kieu)

    def test_neu_hang_rieng_thi_chi_hang_do(self):
        """Gõ "hàng 2 là Shop A": các hàng khác cùng tên vẫn hỏi."""
        for truoc in False, True:
            with self.subTest(cau_kia_truoc=truoc):
                self.dau_ca("CH8")
                lo = self.nap_bang([(n, "Tiệm X", g, 5) for n, g in zip(NGAY, ("94100", "95k", "96300"))])
                for viec in ("kia", "go") if truoc else ("go", "kia"):
                    if viec == "kia":
                        m = self.tra(lo, self.cau(lo, "CH14"), "theo_o")
                    else:
                        m = self.ap(lo, self.go_y(lo, "hàng 2 là Shop A", [x("shop", {"hang": [[2, 2]]}, shop="Shop A")], cau="CH8::Tiệm X"))
                self.assertEqual([(q["ma"], q["con_lai"]) for q in m["cau"] if q["con_lai"]], [("CH8", 2)])
                self.assertFalse(m["duoc_ghi"])

    def test_go_kem_tien_don_vi(self):
        """Gõ tên shop kèm loại tiền, đơn vị: cả câu gõ dùng chung 01 danh sách hàng, hàng còn chờ câu khác cũng theo; trả lời câu kia trước hay sau ra 01 kết quả."""
        for kieu in "CH6", "CH8":
            for chu, them in ("tiền USD", [x("cach_doc", tien="USD")]), ("số ghi theo nghìn", [x("cach_doc", he_so=1000)]):
                ra = []
                for truoc in True, False:
                    with self.subTest(kieu=kieu, chu=chu, cau_kia_truoc=truoc):
                        self.dau_ca(kieu)
                        lo = self.nap_bang([(n, TEN[kieu], g, 5, h) for n, g, h in zip(NGAY, ("94100", "95k", "96000"), (3, 4, 5))], e="Hoàn (RM)")
                        for viec in ("kia", "go") if truoc else ("go", "kia"):
                            if viec == "go":
                                self.go_a(lo, kieu, them, ", " + chu)
                            elif i := self.cau(lo, "CH14"):
                                self.tra(lo, i, "theo_o")
                        while i := next(iter(self.hoi(self.xem(lo))), None):
                            self.assertTrue(i.startswith("CH3"), i)
                            self.tra(lo, i, "USD")
                        self.ghi(lo)
                        ra.append(self.so_kho())
                        self.assertEqual({s for s, *_ in ra[-1]}, {"S1"})
                        self.assertEqual({n for _, n, _ in ra[-1]}, {*NGAY})
                        tien = {f: {n: v[1] for (_, n, y), v in ra[-1].items() if y == f} for f in ("giatri_hoan",)}["giatri_hoan"]
                        self.assertEqual([tien[n] for n in NGAY], [y * (100_000 if "nghìn" in chu else 100) for y in (3, 4, 5)])
                        self.assertEqual({v[0] for (_, _, f), v in ra[-1].items() if f in ("gmv", "giatri_hoan")}, {"USD" if "USD" in chu else "MYR"})
                self.assertEqual(ra[0], ra[-1])

    def test_cau_tien_cua_shop_cu_dung_truoc(self):
        """Câu loại tiền của Shop B trả lời trước, rồi gõ hàng đó là Shop A: máy hỏi loại tiền theo Shop A, bấm Ghi 01 lần là vào Shop A."""
        for them, chu in ((), ""), ((x("nghia_cot", cot="D", truong="so_video"),), ", cột D là số video"):
            with self.subTest(chu=chu):
                self.dau_ca("CH9")
                self.dc("UPDATE shop SET tien_ma = 'VND' WHERE ma = 'S2'")
                lo = self.nap_bang([(n, "Shop B", g, 5) for n, g in zip(NGAY, (94100, 95200, 96300))], gmv="GMV (USD)")
                self.assertEqual(self.cau(lo, "CH3"), "CH3::S2:USD")
                self.tra(lo, "CH3::S2:USD", "USD")
                self.go_a(lo, "CH9", them, chu)
                self.assertEqual(self.hoi(self.xem(lo)), ["CH3::S1:USD"])
                self.tra(lo, "CH3::S1:USD", "USD")
                self.kiem_ghi(lo, {("S1", n): g for n, g in zip(NGAY, (94100, 95200, 96300))}, "CH9")
                self.assertEqual({v[0] for (_, _, f), v in self.so_kho().items() if f == "gmv"}, {"USD"})


class KiemGoShopNgang(Nen, NenBang):
    def ngang(self, than, cuoi="G"):
        k = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1, 2], "hang_dau": 3, "cot": [{"cot": "A", "truong": "shop", "kieu": "chu"}],
             "nhom_lap": {"cot_dau": "B", "cot_cuoi": cuoi, "buoc": 2, "tieu_de": [{"truong": "ngay", "hang": 1, "kieu": "ngay", "kieu_ngay": ["dd/mm/yyyy"]}],
                          "cot": [{"lech": 0, "truong": "gmv", "kieu": "tien"}, {"lech": 1, "truong": "so_don", "kieu": "so"}]}}
        lo = self.lo_moi("\n".join(";".join(map(str, r)) for r in than).encode(), "a.csv")
        with mock.patch.object(bocuc, "tim", return_value=None):
            self.doc(lo, {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": [k]})
        return lo

    def test_neu_hang_dang_cho_cau_khac(self):
        """Hàng gõ tên còn chờ câu đơn vị: vẫn nhận; hàng chưa nói shop nào thì còn hỏi, gõ trước hay sau câu đơn vị ra 01 kết quả."""
        a, b = x("shop", {"hang": [[3, 3]]}, shop="Shop A"), x("shop", {"hang": [[4, 4]]}, shop="Shop B")
        du = {("S1", NGAY[0]): 95000, ("S1", NGAY[1]): 94200, ("S2", NGAY[0]): 94300, ("S2", NGAY[1]): 94400}
        for ten, buoc in {"một hàng": (("hàng 3 là Shop A", [a]), ("hàng 4 là Shop B", [b])), "hàng kia trước": (("hàng 4 là Shop B", [b]), ("hàng 3 là Shop A", [a])),
                          "hai hàng": (("hàng 3 là Shop A, hàng 4 là Shop B", [a, b]),)}.items():
            for luc in range(len(buoc) + 1):
                with self.subTest(go=ten, tra_loi_don_vi_truoc_buoc=luc):
                    self.dau_ca("CH6")
                    self.dc("UPDATE shop SET tien_ma = 'USD' WHERE ma = 'S2'")
                    k = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1, 2], "hang_dau": 3,
                         "cot": [{"cot": "A", "truong": "shop", "kieu": "chu"}, {"cot": "B", "truong": "tien_ma", "kieu": "chu"}],
                         "nhom_lap": {"cot_dau": "C", "cot_cuoi": "F", "buoc": 2, "tieu_de": [{"truong": "ngay", "hang": 1, "kieu": "ngay", "kieu_ngay": ["dd/mm/yyyy"]}],
                                      "cot": [{"lech": 0, "truong": "gmv", "kieu": "tien"}, {"lech": 1, "truong": "so_don", "kieu": "so"}]}}
                    than = [["", "", "14/12/2026", "", "15/12/2026", ""], ["Shop", "Loại tiền", *["GMV", "Số đơn"] * 2], ["", "MYR", "95k", 280, 94200, 279], ["", "USD", 94300, 281, 94400, 282]]
                    lo = self.lo_moi("\n".join(";".join(map(str, r)) for r in than).encode(), "a.csv")
                    with mock.patch.object(bocuc, "tim", return_value=None):
                        self.doc(lo, {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": [k]})
                    for n in range(len(buoc) + 1):
                        if n == luc and (i := self.cau(lo, "CH14")):
                            self.tra(lo, i, "theo_o")
                        if n < len(buoc):
                            r = self.go_y(lo, *buoc[n], cau="CH6:(tệp CSV):1:shop")
                            self.assertEqual(r["trangthai"], "cho_ap", r["loi_ma"])
                            m = self.ap(lo, r)
                            if n + 1 < len(buoc):
                                self.assertIn("CH6", [q["ma"] for q in m["cau"] if q["con_lai"]])
                                self.assertFalse(m["duoc_ghi"])
                    m = self.xem(lo)
                    self.assertEqual((self.hoi(m), [q["id"] for q in m["cau"] if q["con_lai"]]), ([], []))
                    self.ghi(lo)
                    so = self.so_kho()
                    self.assertEqual({(s, n): v[1] / 100 for (s, n, f), v in so.items() if f == "gmv"}, du)

    def test_nhom_cot_ngoai_phan_lay(self):
        """Nhóm cột bên phải AI chưa lấy: cột Tổng chọn "bỏ", hoặc thêm 01 ngày chọn "ghi" thì ngày đó cũng là Shop A."""
        for dau, nut in ("Tổng", "bo"), ("16/12/2026", "ghi"):
            for kieu, ten in TEN.items():
                for truoc in False, True:
                    with self.subTest(kieu=kieu, nut=nut, cau_kia_truoc=truoc):
                        self.dau_ca(kieu)
                        lo = self.ngang([["", "14/12/2026", "", "15/12/2026", "", dau, ""], ["Shop", *["GMV (RM)", "Số đơn"] * 3], [ten or "", 94100, 280, 95000, 281, 999999, 9]], "E")
                        for viec in ("kia", "go") if truoc else ("go", "kia"):
                            if viec == "go":
                                self.go_a(lo, kieu)
                            else:
                                self.tra(lo, self.cau(lo, "CH7"), nut)
                        self.kiem_ghi(lo, {("S1", n): g for n, g in zip(NGAY, (94100, 95000, 999999)[:2 if nut == "bo" else 3])}, kieu)

    def test_don_vi_mot_cot(self):
        """Gõ tên shop kèm đơn vị của 01 cột: ngày vào số liệu sau cũng theo đơn vị đó, ở cột cùng vị trí; câu gõ nêu rõ ngày thì chỉ ngày đó (QĐ958)."""
        cd = lambda **cho: x("cach_doc", cho, he_so=1000)
        for chu, y, nhan in (", cột B theo nghìn", cd(cot="B"), (1000, 1000, 1000)), (", ngày 14/12 cột B theo nghìn", cd(**khoang(NGAY[0]), cot="B"), (1000, 1, 1)):
            for kieu, ten in TEN.items():
                for truoc in False, True:
                    with self.subTest(go=chu, kieu=kieu, cau_kia_truoc=truoc):
                        self.dau_ca(kieu)
                        lo = self.ngang([["", "14/12/2026", "", "15/12/2026", "", "16/12/2026", ""], ["Shop", *["GMV (RM)", "Số đơn"] * 3], [ten or "", 94100, 280, 95000, 281, 96000, 9]], "E")
                        for viec in ("kia", "go") if truoc else ("go", "kia"):
                            if viec == "kia":
                                self.tra(lo, self.cau(lo, "CH7"), "ghi")
                            else:
                                t = self.go_y(lo, "là Shop A" + chu, [x("shop", shop="Shop A"), y], cau=self.cau(lo, kieu))
                                self.assertEqual(t["trangthai"], "cho_ap", t["loi_ma"])
                                self.ap(lo, t)
                        self.kiem_ghi(lo, {("S1", n): g * k for n, g, k in zip(NGAY, (94100, 95000, 96000), nhan)}, kieu)

    def test_bang_ngang(self):
        """Mỗi ngày 01 nhóm cột: ngày hai còn chờ câu khác."""
        for ma, (o, chon, them) in O.items():
            for kieu, ten in TEN.items():
                with self.subTest(kieu=kieu, ma=ma):
                    self.dau_ca(kieu)
                    lo = self.ngang([["", "14/12/2026", "", "15/12/2026", "", "16/12/2026", ""], ["Shop", *["GMV (RM)", "Số đơn"] * 3], [ten or "", "94100", 5, o, 5, "96300", 5]])
                    self.go_a(lo, kieu)
                    if i := self.cau(lo, ma):
                        self.tra(lo, i, chon)
                    self.kiem_ghi(lo, {("S1", n): g for n, g in ({NGAY[0]: 94100, NGAY[2]: 96300} | them).items()}, kieu)


if __name__ == "__main__":
    unittest.main()
