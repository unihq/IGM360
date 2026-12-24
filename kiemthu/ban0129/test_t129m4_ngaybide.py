"""KT-0129-201: tệp ghi nhầm mốc đè số khác lên vài ngày đúng. Nạp lại số đó ở mốc đúng, chọn "Bỏ số lần trước" thì các ngày bị đè sẽ trống: màn phải nêu các ngày đó và tệp còn
số, trước và sau khi ghi; ghi lại tệp đó thì đủ số (QĐ937).

AI giả, tệp giả dựng trong bài, 0 mạng, 0 CLI."""
from kiemthu.ban0129.test_t129c1_ghiso import NenGhi
from kiemthu.ban0129.test_t129c1_trungso import so_ngay
from kiemthu.ban0129.test_t129m4_man04 import chu, ve
from maychu.dulieu import ketnoi
from maychu.hethong import ghiso

DUNG = {10 + i: 100 + 7 * i for i in range(9)}          # số đúng 10–18/12: 1.152
NHAM = [(41 + 3 * i, 11 + i % 2) for i in range(5)]          # 05 ngày của tệp ghi nhầm mốc


def nham(tu, thang=12, shop="Shop A"):
    return [(f"{thang:02d}-{tu + i:02d}", shop, *NHAM[i]) for i in range(5)]


def la(tu):
    return {tu + i: g for i, (g, _) in enumerate(NHAM)}


class KiemNgayBiDe(NenGhi):
    def so_(self, thang=12, shop="S1"):
        cn = ketnoi.mo("Dulieu_Chinh", self.dl)
        try:
            return {int(c.ngay[8:]): c.so // 100 for c in ghiso.doc_kho(cn, [shop]) if c.con and c.truong == "gmv" and c.ngay[5:7] == f"{thang:02d}"}
        finally:
            cn.close()

    def bao(self, x):
        return [(y["so"], [(d["shop"], d["ngay"][5:], d["tep"]) for d in y["them"]["dong"]]) for y in x["bao"] if y["ma"] == "ngay_trong"]

    def c_(self, *hang, chon="thay", ten="c.csv"):
        c = self.nap_doc(*hang, ten=ten)
        return c, self.tra(c, "CH15::kho", chon)

    def test_neu_ngay_va_tep(self):
        a = self.nap_ghi(*so_ngay(10, 9), ten="a.csv")
        self.nap_ghi(*nham(14), ten="b.csv")
        c, x = self.c_(*nham(14, 11))
        mong = [(5, [("S1", f"12-{n}", "a.csv") for n in range(14, 19)])]
        self.assertEqual((self.bao(x), x["duoc_ghi"]), (mong, True))
        self.assertIn("05 ngày sẽ hết số", " ".join(chu(ve(x))))
        self.ghi(c)
        self.assertEqual((self.so_(), self.so_(11), self.bao(self.xem(c))), ({n: DUNG[n] for n in range(10, 14)}, la(14), mong))
        self.ghi(a, ghi_lai=True)
        self.assertEqual((self.so_(), self.so_(11), sum(DUNG.values()), self.bao(self.xem(c))), (DUNG, la(14), 1152, []))

    def test_ghi_lai_tep_cu_truoc(self):
        """Ghi lại A trước khi ghi C: hết ngày trống, C không báo nữa."""
        a = self.nap_ghi(*so_ngay(10, 9), ten="a.csv")
        self.nap_ghi(*nham(14), ten="b.csv")
        c, x = self.c_(*nham(14, 11))
        self.assertEqual(len(self.bao(x)), 1)
        self.ghi(a, ghi_lai=True)
        x = self.xem(c)
        while q := self.hoi(x):
            x = self.tra(c, q[0], "thay")
        self.assertEqual(self.bao(x), [])
        self.ghi(c)
        self.assertEqual((self.so_(), self.so_(11)), (DUNG, la(14)))

    def test_de_mot_phan_va_hai_shop(self):
        """Tệp cũ chỉ có 03 trong 05 ngày, 02 shop: nêu đúng các ngày có số, đúng shop."""
        self.nap_ghi(*[(n, s, 500 + n, 9) for s in ("Shop A", "Shop B") for n in (16, 17, 18)], ten="a.csv")
        self.nap_ghi(*nham(14), *nham(14, shop="Shop B"), ten="b.csv")
        _, x = self.c_(*nham(14, 11), *nham(14, 11, "Shop B"))
        self.assertEqual(self.bao(x), [(6, [(s, f"12-{n}", "a.csv") for n in (16, 17, 18) for s in ("S1", "S2")][:5])], "đủ số ngày, nêu 05 ngày đầu")

    def test_de_noi_tiep(self):
        """02 tệp cùng bị đè: nêu tệp ghi sau, và số về là của tệp đó."""
        self.nap_ghi(*so_ngay(10, 9), ten="a.csv")
        d = self.nap_ghi(*[(n, "Shop A", 900 + n, 9) for n in range(10, 19)], ten="d.csv")
        self.nap_ghi(*nham(14), ten="b.csv")
        c, x = self.c_(*nham(14, 11))
        self.assertEqual(self.bao(x), [(5, [("S1", f"12-{n}", "d.csv") for n in range(14, 19)])])
        self.ghi(c)
        self.ghi(d, ghi_lai=True)
        self.assertEqual(self.so_(), {n: 900 + n for n in range(10, 19)})

    def test_doi_y(self):
        """Đổi từ "Vẫn ghi" sang "Bỏ số lần trước" sau khi đã ghi, rồi đổi lại."""
        self.nap_ghi(*so_ngay(10, 9), ten="a.csv")
        self.nap_ghi(*nham(14), ten="b.csv")
        c, x = self.c_(*nham(14, 11), chon="ghi")
        self.assertEqual(self.bao(x), [])
        self.ghi(c)
        x = self.tra(c, "CH15::kho", "thay")
        self.assertEqual([n for n, _ in self.bao(x)], [5])
        self.assertEqual(self.bao(self.tra(c, "CH15::kho", "ghi")), [])

    def test_loai_bo_tep_dung_moc(self):
        """Loại bỏ C: báo cáo như chưa nạp C."""
        self.nap_ghi(*so_ngay(10, 9), ten="a.csv")
        self.nap_ghi(*nham(14), ten="b.csv")
        c, _ = self.c_(*nham(14, 11))
        self.ghi(c)
        self.assertEqual(self.goi_api(c, "loaibo", {}).status_code, 200)
        self.assertEqual((self.so_(), self.so_(11)), (DUNG | la(14), {}))

    def test_khong_bao_oan(self):
        """Tệp nhầm không đè ai; tệp nhầm nạp 02 lần: tệp kia cũng mang số đang rời nên không nêu."""
        for lan in (1, 2):
            with self.subTest(lan=lan):
                self.doCleanups()
                self.setUp()
                for i in range(lan):
                    self.nap_ghi(*nham(14), (20, "Shop B", 5 + i, 1), ten=f"b{i}.csv")
                c, x = self.c_(*nham(14, 11))
                self.assertEqual(self.bao(x), [])
                self.ghi(c)
                self.assertEqual((self.so_(), self.so_(11), self.bao(self.xem(c))), ({}, la(14), []))

    def test_bo_so_cu_khong_con(self):
        """Câu số cũ không còn trong tệp, chọn bỏ: ngày của tệp bị đè cũng trống nên nêu như trên."""
        a = self.nap_ghi(*so_ngay(10, 9), ten="a.csv")
        self.nap_ghi(*nham(14), ten="b.csv")
        c = self.nap_doc(*[(n, "Shop A", 300 + n, 7) for n in (14, 15, 17, 18)], ten="c.csv")
        x = self.xem(c)
        self.assertEqual(self.hoi(x), ["CH13::dong_mat"])
        x = self.tra(c, "CH13::dong_mat", "bo")
        self.assertEqual(self.bao(x), [(1, [("S1", "12-16", "a.csv")])])
        self.assertEqual(self.bao(self.tra(c, "CH13::dong_mat", "giu")), [])
        self.assertTrue(a)
