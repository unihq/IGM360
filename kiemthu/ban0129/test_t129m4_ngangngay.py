"""Bảng ngang mỗi ngày 01 nhóm cột: đơn vị, dấu số của 01 cột chỉ hỏi 01 lần, không lặp theo ngày (0.12.9 M4; KT-0129-148, QĐ924, QĐ931)."""
import unittest
from contextlib import nullcontext
from unittest import mock

from kiemthu.ban0129.test_t129m4_bangy import NenBang, T, doc_
from kiemthu.ban0129.test_t129tdc_thu import x
from maychu.hethong import bocuc

GMV, DON, HUY = ("gmv", "tien"), ("so_don", "so"), ("giatri_huy", "tien")
A_, B_ = {"cho": {"ten": "Shop A"}}, {"cho": {"ten": "Shop B"}}


class KiemNgangNgay(NenBang):
    def ngang(self, td, truong, o, ngay=4, ten="a.csv", nho=False, tu=13):
        """Mỗi hàng 01 shop, mỗi ngày 01 nhóm cột `td`; `o` = {shop: các ô của 01 ngày}."""
        m = len(td)
        than = [["", *(y for i in range(ngay) for y in [f"{tu + i}/12/2026", *[""] * (m - 1)])], ["Shop", *td * ngay], *([s, *v * ngay] for s, v in o.items())]
        k = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1, 2], "hang_dau": 3, "cot": [{"cot": "A", "truong": "shop", "kieu": "chu"}],
             "nhom_lap": {"cot_dau": "B", "cot_cuoi": "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[m * ngay], "buoc": m, "tieu_de": [{"truong": "ngay", "hang": 1, "kieu": "ngay", "kieu_ngay": ["dd/mm/yyyy"]}],
                          "cot": [{"lech": i, "truong": f, "kieu": q} for i, (f, q) in enumerate(truong)]}}
        return self.mo_tep(than, k, ten, nho)

    def mo_tep(self, than, k, ten="a.csv", nho=False):
        lo = self.lo_moi("\n".join(";".join(map(str, r)) for r in than).encode(), ten)
        with nullcontext() if nho else mock.patch.object(bocuc, "tim", return_value=None):
            self.doc(lo, {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": [k]})
        return lo

    def con(self, m):
        return [(q["ma"], q["dulieu"]["tieu_de"], q["con_lai"]) for q in m["cau"] if q["con_lai"]]

    def gmv(self, m):
        return {s["shop"]: s["gmv"] and s["gmv"]["so"] for s in m["theo_shop"] or ()}

    def test_hoi_mot_lan(self):
        """Đơn vị ở tiêu đề, đơn vị trong ô, dấu số: mỗi cột 01 câu, nêu tên cột không kèm ngày, đếm hàng của tệp; bấm nút áp mọi ngày; Đổi thì mở lại cả câu."""
        for td, gia, ma, nut, so in ((["GMV (nghìn RM)", "Số đơn"], 100, "CH14", 1000, 100_000), (["GMV (RM)", "Số đơn"], "100k", "CH14", "theo_o", 100_000), (["GMV (RM)", "Số đơn"], "1.234", "CH4", "cham", 1234)):
            with self.subTest(td[0], gia=gia):
                self.doCleanups(); self.setUp()
                lo = self.ngang(td, [GMV, DON], {"Shop A": [gia, 5], "Shop B": [gia, 5]})
                m = self.xem(lo)
                self.assertEqual(self.con(m), [(ma, td[0], 2)])
                q, = m["cau"]
                m = self.tra(lo, q["id"], nut)
                self.assertEqual((self.con(m), [y["traloi"]["chon"] for y in m["cau"]], self.gmv(m)), ([], [nut], {"S1": so * 400, "S2": so * 400}))
                m = self.tra(lo, q["id"], None)
                self.assertEqual(self.con(m), [(ma, td[0], 2)])

    def test_hai_cot_van_hai_cau(self):
        lo = self.ngang(["GMV (nghìn RM)", "Hủy (nghìn RM)"], [GMV, HUY], {"Shop A": [100, 5], "Shop B": [100, 5]})
        m = self.xem(lo)
        self.assertEqual([y[1] for y in self.con(m)], ["GMV (nghìn RM)", "Hủy (nghìn RM)"])
        self.assertEqual([y[1] for y in self.con(self.tra(lo, m["cau"][0]["id"], 1000))], ["Hủy (nghìn RM)"])

    def test_de_cho(self):
        """Để chờ: 01 dòng "Chờ xác nhận", đếm 02 hàng của tệp; số đơn vẫn ghi."""
        lo = self.ngang(["GMV (nghìn RM)", "Số đơn"], [GMV, DON], {"Shop A": [100, 5], "Shop B": [100, 5]})
        q, = self.xem(lo)["cau"]
        m = self.tra(lo, q["id"], "de_cho")
        self.assertEqual((self.con(m), m["cau"][0]["so_dong"], [y["so_dong"] for y in m["cho"]]), ([], 2, [2]))
        self.ghi(lo)
        self.assertEqual({y[2] for y in self.so_kho()}, {"so_don"})

    def test_go_ca_cot(self):
        for goc, y, so in (("theo nghìn", doc_(he_so=1000), 100_000), ("số đã đủ", doc_(he_so=1), 100)):
            with self.subTest(goc):
                self.doCleanups(); self.setUp()
                lo = self.ngang(["GMV (nghìn RM)", "Số đơn"], [GMV, DON], {"Shop A": [100, 5], "Shop B": [100, 5]})
                m = self.ap(lo, self.go_y(lo, goc, [y], ma="CH14"))
                self.assertEqual((self.con(m), len(m["cau"]), self.gmv(m)), ([], 1, {"S1": so * 400, "S2": so * 400}))

    def test_go_tung_shop(self):
        """Gõ cho 01 shop thì còn đúng 01 câu cho shop kia, ở mọi ngày; trả lời nốt bằng nút hoặc bằng chữ."""
        for nut in (True, False):
            with self.subTest(nut=nut):
                self.doCleanups(); self.setUp()
                lo = self.ngang(["GMV (nghìn RM)", "Số đơn"], [GMV, DON], {"Shop A": [100, 5], "Shop B": [100, 5]})
                m = self.ap(lo, self.go_y(lo, "Shop A theo nghìn", [doc_(he_so=1000) | A_], ma="CH14"))
                self.assertEqual(self.con(m), [("CH14", "GMV (nghìn RM)", 1)])
                q = next(q for q in m["cau"] if q["con_lai"])
                self.assertEqual(q["dulieu"]["ten_shop"], "Shop B")
                m = self.tra(lo, q["id"], 1) if nut else self.ap(lo, self.go_y(lo, "Shop B số đã đủ", [doc_(he_so=1) | B_], ma="CH14"))
                self.assertEqual((self.con(m), self.gmv(m)), ([], {"S1": 40_000_000, "S2": 40_000}))

    def test_go_de_cho_mot_shop(self):
        lo = self.ngang(["GMV (nghìn RM)", "Số đơn"], [GMV, DON], {"Shop A": [100, 5], "Shop B": [100, 5]})
        m = self.ap(lo, self.go_y(lo, "Shop B để chờ", [x("de_cho", {"ten": "Shop B"})], ma="CH14"))
        self.assertEqual(self.con(m), [("CH14", "GMV (nghìn RM)", 1)])
        m = self.tra(lo, next(q["id"] for q in m["cau"] if q["con_lai"]), 1000)
        self.assertEqual((self.con(m), self.gmv(m)), ([], {"S1": 40_000_000, "S2": None}))
        self.ghi(lo)
        self.assertEqual({y[:1] + y[2:] for y in self.so_kho()}, {("S1", "gmv"), ("S1", "so_don"), ("S2", "so_don")})

    def test_go_thay_so_mot_ngay(self):
        """Gõ số của 01 ngày kèm đơn vị: ngày đó theo số gõ, mọi ngày khác vẫn là 01 câu, trả lời 01 lần."""
        lo = self.ngang(["GMV (nghìn RM)", "Số đơn"], [GMV, DON], {"Shop A": [100, 5], "Shop B": [100, 5]})
        m = self.ap(lo, self.go_y(lo, "bỏ ngày 14/12", [x("hang", {"tu": "2026-12-14", "den": "2026-12-14"}, lay=False)], ma="CH14"))
        self.assertEqual(self.con(m), [("CH14", "GMV (nghìn RM)", 2)])
        m = self.tra(lo, next(q["id"] for q in m["cau"] if q["con_lai"]), 1000)
        self.assertEqual((self.con(m), self.gmv(m)), ([], {"S1": 30_000_000, "S2": 30_000_000}))

    def test_tep_sau(self):
        """Tệp trước mới rõ đơn vị của Shop A: tệp sau hỏi Shop B 01 câu dù có 02, 04 hay 06 ngày; trả lời xong thì tệp sau nữa không hỏi."""
        lo = self.ngang(["GMV (RM)", "Số đơn"], [GMV, DON], {"Shop A": [100, 5]})
        self.ap(lo, self.go_y(lo, "Shop A ghi theo nghìn", [doc_(he_so=1000) | A_], phan="p1"))
        self.ghi(lo)
        for i, n in enumerate((2, 6, 4)):
            m = self.xem(lo := self.ngang(["GMV (RM)", "Số đơn"], [GMV, DON], {"Shop A": [101 + i, 5], "Shop B": [100, 5]}, n, f"b{n}.csv", True, 17))
            if i == 0:
                self.assertEqual([(q["ma"], q["dulieu"]["ten_shop"], q["con_lai"]) for q in m["cau"] if q["con_lai"]], [("CH14", "Shop B", 1)])
                m = self.tra(lo, next(q["id"] for q in m["cau"] if q["con_lai"]), 1000)
            self.assertEqual((self.con(m), self.gmv(m)), ([], {"S1": (101 + i) * n * 100_000, "S2": n * 10_000_000}))
            self.ghi(lo)

    def test_moi_shop_mot_nhom_cot(self):
        """Tên shop ở đầu nhóm cột: 02 shop có thể ghi 02 đơn vị nên vẫn mỗi shop 01 câu, nêu đủ tên shop."""
        k = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1, 2], "hang_dau": 3, "cot": [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}],
             "nhom_lap": {"cot_dau": "B", "cot_cuoi": "E", "buoc": 2, "tieu_de": [{"truong": "shop", "hang": 1, "kieu": "chu"}], "cot": [{"lech": 0, "truong": "gmv", "kieu": "tien"}, {"lech": 1, "truong": "so_don", "kieu": "so"}]}}
        lo = self.mo_tep([["", "Shop A", "", "Shop B", ""], ["Ngày", *["GMV (nghìn RM)", "Số đơn"] * 2], *([f"2026-12-{n}", 100, 5, 100, 5] for n in (14, 15, 16))], k)
        m = self.xem(lo)
        self.assertEqual([(q["dulieu"]["tieu_de"], q["dulieu"]["ten_shop"], q["con_lai"]) for q in m["cau"]], [("Shop A / GMV (nghìn RM)", "Shop A", 3), ("Shop B / GMV (nghìn RM)", "Shop B", 3)])


if __name__ == "__main__":
    unittest.main()
