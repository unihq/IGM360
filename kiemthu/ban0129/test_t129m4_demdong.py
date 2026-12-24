"""T129-M4: "dòng" là số liệu sẽ ghi của 01 shop trong 01 ngày hoặc 01 kỳ, không phải hàng của tệp (QĐ983).

AI giả, Drive giả, tệp giả, số giả, 0 mạng."""
import unittest

from kiemthu.ban0129 import test_t129c1_tong as tong
from kiemthu.ban0129.test_t129c1_ghiso import NenGhi


class KiemDemDong(NenGhi):
    def dem(self, lo):
        """(số dòng trước khi ghi, sau khi ghi)."""
        return self.xem(lo)["so_dong_ghi"], self.ghi(lo)["da_ghi"]["so_dong"]

    def test_mot_ngay_nhieu_hang(self):
        lo = self.nap_doc((5, "Shop A", 100, None), (5, "Shop A", None, 2), (6, "Shop A", 70, 1))
        self.assertEqual(self.xem(lo)["so_dong"], 3, "số hàng của tệp giữ nguyên")
        self.assertEqual(self.dem(lo), (2, 2))
        self.assertEqual(self.dc("SELECT so_dong_nhan FROM lonap"), [(2,)])
        b = self.nap_doc((7, "Shop A", 100, None), (7, "Shop A", None, 2), ten="b.csv", bocuc_cu=True)
        self.assertEqual(self.xem(b)["bocuc"]["dong"], 2, "số dòng đã ghi bằng bố cục này")

    def test_mot_ngay_cong_cac_hang(self):
        lo = self.nap_doc((5, "Shop A", 100, 4), (5, "Shop A", 20, 1), (6, "Shop A", 70, 1))
        q, = self.xem(lo)["cau"]
        self.assertEqual(self.xem(lo)["so_dong_ghi"], 2, "đang hỏi cũng đếm theo ngày")
        self.tra(lo, q["id"], "cong")
        self.assertEqual(self.dem(lo), (2, 2))

    def test_mot_hang_mot_ngay(self):
        lo = self.nap_doc((5, "Shop A", 100, 4), (6, "Shop A", 20, 1), (6, "Shop B", 70, 1))
        self.assertEqual(self.dem(lo), (3, 3))

    def test_ghi_de(self):
        """Nạp lại: dòng mới + đổi số + giữ nguyên = số dòng đã ghi của tệp sau; tệp trước giữ số lúc ghi."""
        a = self.nap_ghi((5, "Shop A", 100, 4), (6, "Shop A", 20, 1))
        b = self.nap_doc((5, "Shop A", 100, None), (5, "Shop A", None, 4), (6, "Shop A", 30, 1), (7, "Shop A", 9, 1), ten="b.csv")
        s = self.xem(b)["sosanh"]
        self.assertEqual((s["moi"], s["doi"], s["giu"], self.xem(b)["so_dong_ghi"]), (1, 1, 1, 3))
        self.assertEqual((self.ghi(b)["da_ghi"]["so_dong"], self.xem(a)["da_ghi"]["so_dong"]), (3, 2))


class KiemDemKy(tong.NenTong):
    def test_tong_thang(self):
        lo = self.thang_(("11/2026", "Shop A", 55000, 61), ("11/2026", "Shop B", 7000, 9))
        x = self.xem(lo)
        self.assertEqual(x["cau"], [])
        self.ghi(lo)
        self.assertEqual((x["so_dong_ghi"], self.xem(lo)["da_ghi"]["so_dong"]), (2, 2))


if __name__ == "__main__":
    unittest.main()
