"""T129-S02, S09 (QĐ1034): tệp tháng không hỏi lại thứ tự ngày, tháng; câu báo nêu đúng số Excel hiện ra."""
import unittest

from kiemthu.ban0129.test_t129m4_bangy import NenBang
from maychu.hethong.mohinh import docchu


class KiemTepThang(NenBang):
    def nap_(self, ngay, tra="thang", ten="a.csv"):
        """Nạp các ngày, trả lời ngày trước tháng sau rồi số của kỳ → các câu máy đã hỏi."""
        a = self.nap_bang([(n, "Shop A", 3000 + 100 * i, 60) for i, n in enumerate(ngay)], gmv="Tiền bán (RM)", ten=ten)
        m, da = self.xem(a), []
        while h := self.hoi(m):
            q = next(q for q in m["cau"] if q["id"] == h[0])
            da.append(h[0].rpartition(":")[2])
            m = self.tra(a, h[0], "dm" if da[-1] == "dao" else tra)
        self.ghi(a)
        return da

    def test_tep_thang_thu_hai_khong_hoi(self):
        self.assertEqual(self.nap_(("01/09/2026", "01/10/2026")), ["dao", "thang"])
        self.assertEqual(self.nap_(("01/11/2026", "01/12/2026"), ten="b.csv"), [])
        self.assertEqual({(n, v[1]) for (_, n, f), v in self.so_kho().items() if f == "gmv"}, {("2026-09", 300000), ("2026-10", 310000), ("2026-11", 300000), ("2026-12", 310000)})

    def test_tep_ngay_doc_cach_xa_van_hoi(self):
        """Tệp trước là số từng ngày: 01/11, 01/12 đọc theo lần trước ra cách nhau 30 ngày, đọc ngược lại ra 02 ngày liền nhau → phải hỏi."""
        self.nap_(("05/10/2026", "06/10/2026"), "dung")
        self.assertIn("dao", self.nap_(("01/11/2026", "01/12/2026"), "dung", "b.csv"))


class KiemSoExcelHien(unittest.TestCase):
    def test_khuon_chia_nghin(self):
        for khuon, chia, le in (("#,##0,", 1, 1), ("#,##0.0,", 1, 2), ('0.00,,"M"', 2, 3), ('"RM"#,##0.0#,;[Red]-0,', 1, 3), ('[$RM-43E]#,##0,', 1, 1), ("#,##0", 0, 0), ("#,##0.00", 0, 0), ("General", 0, 0), ("", 0, 0)):
            with self.subTest(khuon):
                self.assertEqual((docchu._chia_cua_khuon(khuon), docchu._le_cua_khuon(khuon)), (chia, le))


if __name__ == "__main__":
    unittest.main()
