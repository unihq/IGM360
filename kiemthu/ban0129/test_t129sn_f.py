"""KT-0129-S13 (QĐ1036 mục 4, QĐ1006): tệp không loại bỏ được thì máy chủ nêu tên mọi tệp đang có số chung, tệp ghi trước đứng trước; làm đúng 02 cách trong hộp thì sổ về như lúc chưa nạp tệp nhầm."""
import unittest

from kiemthu.ban0129 import test_t129c1_ghiso as goc


class KiemTepChung(goc.NenGhi):
    def chan(self, lo, *ten):
        r = self.goi_api(lo, "loaibo", {})
        self.assertEqual((r.status_code, r.json()["detail"]), (409, {"loi": "con_lo_khac", "tep_chung": list(ten)}))
        g = self.xem(lo)["da_ghi"]
        self.assertEqual((g["loaibo_duoc"], g["tep_chung"]), (False, list(ten)))

    def nap2(self):
        a = self.nap_ghi((15, "Shop A", 100, 4), (16, "Shop A", 200, 5), ten="So_Ban_A.csv")
        so = self.so()
        return a, so, self.nap_ghi((15, "Shop A", 990, 4), (16, "Shop A", 890, 5), ten="nham.csv")

    def test_mot_tep_khac(self):
        a, _, b = self.nap2()
        self.chan(b, "So_Ban_A.csv")
        g = self.xem(a)["da_ghi"]
        self.assertEqual((g["loaibo_duoc"], g["tep_chung"]), (True, []))

    def test_hai_tep_khac_theo_thu_tu_ghi(self):
        self.nap_ghi((16, "Shop A", 200, 5), ten="Z.csv")
        self.nap_ghi((15, "Shop A", 100, 4), ten="A.csv")
        self.nap_ghi((18, "Shop A", 100, 4), ten="rieng.csv")
        self.chan(self.nap_ghi((15, "Shop A", 990, 4), (16, "Shop A", 890, 5), ten="nham.csv"), "Z.csv", "A.csv")

    def test_cach_1_ghi_lai_tep_kia_roi_loai_bo(self):
        a, so, b = self.nap2()
        self.ghi(a, ghi_lai=True)
        self.assertEqual(self.goi_api(b, "loaibo", {}).status_code, 200)
        self.assertEqual(self.so(), so)

    def test_cach_2_loai_bo_ca_hai_roi_nap_lai(self):
        a, so, b = self.nap2()
        self.ghi(b, ghi_lai=True)
        self.assertEqual([self.goi_api(i, "loaibo", {}).status_code for i in (a, b)], [200, 200])
        self.assertEqual(self.so(), {})
        self.nap_ghi((15, "Shop A", 100, 4), (16, "Shop A", 200, 5), ten="So_Ban_A.csv")
        self.assertEqual(self.so(), so)


if __name__ == "__main__":
    unittest.main()
