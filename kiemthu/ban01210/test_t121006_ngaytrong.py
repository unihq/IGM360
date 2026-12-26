"""T1210-06 lỗi 9, 13 (QĐ1087): câu báo ngày hết số. Quá 03 ngày thì nêu còn mấy ngày; ngày đã có GMV thì không báo; sau khi ghi thì nói "chưa có số".

AI giả, tệp giả dựng trong bài, 0 mạng, 0 CLI."""
from kiemthu.ban0129.test_t129c1_ghiso import NenGhi
from kiemthu.ban0129.test_t129c1_trungso import so_ngay
from kiemthu.ban0129.test_t129m4_man04 import chu, ve
from kiemthu.ban0129.test_t129m4_ngaybide import nham

QC = ("ngay", "shop", "gmv", "so_don", "qc_gmvmax")
CON = "Shop A 14/12, Shop A 15/12, Shop A 16/12 và 02 ngày khác. Ghi lại tệp a.csv để có số."


class KiemNgayTrong(NenGhi):
    def bao(self, x):
        return [y for y in x["bao"] if y["ma"] == "ngay_trong"]

    def cau(self, x, gon=False):
        return " ".join(chu(ve(x, gon)))

    def tra_het(self, lo, chon):
        x = self.xem(lo)
        while q := self.hoi(x):
            x = self.tra(lo, q[0], chon)
        return x

    def test_ngay_co_gmv_moi_thi_khong_bao(self):
        """Tệp mới có GMV của các ngày đó, chỉ quảng cáo cũ rời đi: các ngày vẫn có số nên không câu nào, trước và sau khi ghi."""
        self.nap_ghi(*[(n, "Shop A", 500 + n, 9, 20 + n) for n in range(14, 19)], cot=QC, ten="a.csv")
        self.nap_ghi(*[(n, "Shop A", 700 + n, 8, 40 + n) for n in range(14, 19)], cot=QC, ten="b.csv")
        c = self.nap_doc(*[(n, "Shop A", 900 + 3 * n, 7, None) for n in range(14, 19)], cot=QC, ten="c.csv")
        x = self.tra_het(c, "bo")
        self.assertEqual(self.bao(x), [])
        self.ghi(c)
        self.assertEqual(len(self.so("gmv")), 5)
        self.assertEqual(self.bao(self.xem(c)), [])

    def test_truoc_sau_khi_ghi(self):
        a = self.nap_ghi(*so_ngay(10, 9), ten="a.csv")
        self.nap_ghi(*nham(14), ten="b.csv")
        c = self.nap_doc(*nham(14, 11), ten="c.csv")
        x = self.tra(c, "CH15::kho", "thay")
        for gon in (False, True):
            self.assertIn("05 ngày sẽ hết số: " + CON, self.cau(x, gon))
        self.ghi(c)
        x = self.xem(c)
        for gon in (False, True):
            t = self.cau(x, gon)
            self.assertIn("05 ngày chưa có số: " + CON, t)
            self.assertNotIn("sẽ hết số", t)
        self.ghi(a, ghi_lai=True)
        t = self.cau(self.xem(c))
        self.assertFalse("chưa có số" in t or "hết số" in t, t)

    def test_so_ngay_o_duoi(self):
        """Đúng 03 ngày: không đuôi; 04 dòng của 02 ngày ở câu trùng tệp cũ: đuôi đếm dòng."""
        x = self.xem(self.nap_doc((15, "Shop A", 100, 4)))
        d = lambda *ngay: {"dong": [{"shop": "S1", "ten": "Shop A", "ngay": f"2026-12-{n:02d}", "tep": "cu.csv"} for n in ngay]}
        t = lambda ma, so, *ngay: self.cau(x | {"bao": [{"ma": ma, "so": so, "them": d(*ngay)}]})
        self.assertIn("03 ngày sẽ hết số: Shop A 01/12, Shop A 02/12, Shop A 03/12. Ghi lại tệp cu.csv", t("ngay_trong", 3, 1, 2, 3))
        self.assertIn("40 ngày sẽ hết số: Shop A 01/12, Shop A 02/12, Shop A 03/12 và 37 ngày khác. Ghi", t("ngay_trong", 40, 1, 2, 3, 4, 5))
        self.assertIn("nay tệp cũ không còn: Shop A 01/12, Shop A 02/12, Shop A 03/12 và 01 dòng khác.", t("bo_khong_con", 5, 1, 1, 2, 3, 4))
        self.assertIn("nay tệp cũ không còn: Shop A 01/12, Shop A 02/12.", t("bo_khong_con", 3, 1, 1, 2))
