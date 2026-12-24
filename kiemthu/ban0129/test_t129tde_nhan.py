"""0.12.9 TD-e: gõ số thay ở bảng mỗi chỉ số 01 hàng (QĐ915). Số bịa, tên giả, AI giả, 0 mạng."""
from unittest import mock

from kiemthu.ban0129.test_t129tdc_thu import hang, ngay, x
from kiemthu.ban0129.test_t129tdd_caugo import NenGo, tt
from maychu.hethong import bocuc
from maychu.hethong.mohinh import bannhin

NHAN = [{"nhan": "GMV (RM)", "truong": "gmv", "kieu": "tien"}, {"nhan": "Số đơn", "truong": "so_don", "kieu": "so"}, {"nhan": "Hủy (RM)", "truong": "giatri_huy", "kieu": "tien"}]


class KiemNhan(NenGo):
    def nap_nhan(self, *ds, nhan=NHAN):
        k = {"ten": "chính", "sheet": bannhin.TEN_CSV, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2,
             "cot": [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}, {"cot": "B", "truong": "shop", "kieu": "chu"}],
             "truong_theo_nhan": {"cot_nhan": "C", "cot_gia_tri": "D", "nhan": list(nhan)}}
        lo = self.lo_moi("\n".join(["Ngày;Shop;Chỉ số;Giá trị", *(f"2026-12-{n:02d};{s};{t};{v}" for n, s, t, v in ds)]).encode(), "n.csv")
        with mock.patch.object(bocuc, "tim", return_value=None):
            self.doc(lo, {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": [k]})
        return lo

    def go_so(self, lo, goc, cho, truong="gmv", cum="s2", **o):
        return self.go(lo, goc, tt(x("so", cho, truong=truong, cum=cum)), **(o or {"phan": "p1"}))

    def kho(self):
        return {(n % 100, f): so for (_, n, f), (_, so) in ((k, v if isinstance(v, tuple) else (None, v)) for k, v in self.so().items())}

    BON = ((15, "Shop A", "GMV (RM)", 1000), (15, "Shop A", "Số đơn", 5), (16, "Shop A", "GMV (RM)", 2000), (16, "Shop A", "Số đơn", 7))

    def test_moi_cach_goi_dong(self):
        """Gõ theo shop, ngày, theo hàng của chính chỉ số đó hoặc hàng khác của dòng đó: chỉ ô đó đổi; màn nêu đúng hàng trong tệp."""
        for goc, cho, truong, cum, mong, o in (("GMV Shop A ngày 15 là 900", {"ten": "Shop A", **ngay(15)}, "gmv", "s2", (90_000, 5), (2, 100_000, 90_000)), ("GMV hàng 2 là 900", hang(2), "gmv", "s2", (90_000, 5), (2, 100_000, 90_000)),
                                               ("GMV hàng 3 là 900", hang(3), "gmv", "s2", (90_000, 5), (2, 100_000, 90_000)), ("số đơn hàng 3 là 6", hang(3), "so_don", "s2", (100_000, 6), (3, 5, 6))):
            with self.subTest(goc):
                self.doCleanups()
                self.setUp()
                lo = self.nap_nhan(*self.BON)
                t = self.go_so(lo, goc, cho, truong, cum)
                self.assertEqual(t["trangthai"], "cho_ap", t["hoi"] or t["loi_ma"])
                y, = t["so_doi"]
                self.assertEqual((y["hang"], y["cot"], y["cu"]["so"], y["moi"]["so"]), (o[0], "D", *o[1:]))
                self.ap(lo, t)
                self.ghi(lo)
                self.assertEqual(self.kho(), {(15, "gmv"): mong[0], (15, "so_don"): mong[1], (16, "gmv"): 200_000, (16, "so_don"): 7})

    def test_nhom_khong_co_hang_do(self):
        lo = self.nap_nhan(*self.BON, (16, "Shop A", "Hủy (RM)", 50))
        t = self.go_so(lo, "hủy Shop A ngày 15 là 30", {"ten": "Shop A", **ngay(15)}, "giatri_huy")
        self.assertEqual((t["trangthai"], [(y["cu"], y["moi"]["so"]) for y in t["so_doi"]]), ("cho_ap", [(None, 3000)]))
        self.ap(lo, t)
        self.ghi(lo)
        self.assertEqual({f: v for (n, f), v in self.kho().items() if n == 15}, {"gmv": 100_000, "so_don": 5, "giatri_huy": 3000})

    def test_hai_hang_cung_ten(self):
        """02 hàng GMV cùng shop, cùng ngày: không tự chọn."""
        lo = self.nap_nhan(self.BON[0], (15, "Shop A", "GMV (RM)", 300), *self.BON[1:])
        self.assertNotEqual(self.go_so(lo, "GMV Shop A ngày 15 là 900", {"ten": "Shop A", **ngay(15)})["trangthai"], "cho_ap")

    def test_o_loi(self):
        """Ô chưa đọc được: gõ theo shop, ngày hay theo hàng đều vào đúng ô, số khác cùng ngày giữ nguyên."""
        for truoc in (True, False):
            for goc, cho in (("GMV Shop A ngày 15 là 900", {"ten": "Shop A", **ngay(15)}), ("GMV hàng 2 là 900", hang(2 if truoc else 3))):
                with self.subTest(goc, truoc=truoc):
                    self.doCleanups()
                    self.setUp()
                    hai = [(15, "Shop A", "GMV (RM)", "abc"), self.BON[1]]
                    lo = self.nap_nhan(*(hai if truoc else hai[::-1]), *self.BON[2:])
                    self.assertEqual([i.partition(":")[0] for i in self.hoi(self.xem(lo))], ["CH12"])
                    t = self.go_so(lo, goc if truoc else goc.replace("hàng 2", "hàng 3"), cho, ma="CH12")
                    self.assertEqual((t["trangthai"], [(y["hang"], y.get("chu"), y["cu"], y["moi"]["so"]) for y in t.get("so_doi") or ()]), ("cho_ap", [(2 if truoc else 3, "abc", None, 90_000)]), t["hoi"])
                    m = self.ap(lo, t)
                    self.assertEqual(self.hoi(m), [])
                    self.ghi(lo)
                    self.assertEqual(self.kho(), {(15, "gmv"): 90_000, (15, "so_don"): 5, (16, "gmv"): 200_000, (16, "so_don"): 7})

    def test_o_trong(self):
        """Ô trống ở hàng 3: màn nêu hàng 3, không nêu hàng đầu của dòng."""
        lo = self.nap_nhan(self.BON[1], (15, "Shop A", "GMV (RM)", ""), *self.BON[2:])
        t = self.go_so(lo, "GMV hàng 3 là 900", hang(3))
        self.assertEqual((t["trangthai"], [(y["hang"], y["cu"], y["moi"]["so"]) for y in t.get("so_doi") or ()]), ("cho_ap", [(3, None, 90_000)]), t["hoi"])
        self.ap(lo, t)
        self.ghi(lo)
        self.assertEqual({f: v for (n, f), v in self.kho().items() if n == 15}, {"gmv": 90_000, "so_don": 5})

    def test_chi_co_01_hang_ma_loi(self):
        lo = self.nap_nhan((15, "Shop A", "GMV (RM)", "abc"), *self.BON[2:])
        t = self.go_so(lo, "GMV hàng 2 là 900", hang(2), ma="CH12")
        self.assertEqual(t["trangthai"], "cho_ap", t["hoi"] or t["loi_ma"])
        self.assertEqual(self.hoi(self.ap(lo, t)), [])
        self.ghi(lo)
        self.assertEqual(self.kho(), {(15, "gmv"): 90_000, (16, "gmv"): 200_000, (16, "so_don"): 7})
