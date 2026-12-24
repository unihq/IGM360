"""Mở lại, ghi lại tệp có shop đang theo đơn vị đã nhớ (0.12.9 M4; QĐ924, QĐ935, QĐ937): đơn vị của shop đó như lúc trả lời, không lấy câu trả lời cho shop khác."""
import unittest

from kiemthu.ban0129.test_t129m4_bangy import NGAY, bang, doc_
from kiemthu.ban0129.test_t129m4_ngangngay import DON, GMV, KiemNgangNgay

SAU = ("2026-12-17", "2026-12-18", "2026-12-19")
KHOI = "như lần đọc trước"
DUNG = {"S1": 330_000_000, "S2": 330_000}


class KiemNhoGhiLai(KiemNgangNgay):
    def doc(self, lo, *t):
        if t == (KHOI,):
            t = self.da_doc[lo]
        self.__dict__.setdefault("da_doc", {})[lo] = t
        return super().doc(lo, *t)

    def tep_dau(self, ngay=NGAY, ten="a.csv"):
        a = self.nap_bang(bang("Shop A", ngay), nho=True, ten=ten)
        self.ap(a, self.go_y(a, "số ghi theo nghìn", [doc_(he_so=1000)], phan="p1"))
        self.ghi(a)
        return a

    def tep_sau(self, ngay=NGAY, chon=1):
        """Shop A đã nhớ theo nghìn, câu đơn vị chỉ hỏi Shop B."""
        b = self.nap_bang([*bang("Shop A", ngay), *bang("Shop B", ngay)], nho=True, ten="b.csv")
        self.tra_don_vi(b, chon)
        return b

    def tra_don_vi(self, lo, chon=1):
        while i := self.hoi(self.xem(lo)):
            self.assertEqual(i[0][:4], "CH14")
            self.tra(lo, i[0], chon)

    def cot_hoan(self, lo, cot="E"):
        return next(q["id"] for q in self.xem(lo)["cau"] if q["ma"] == "CH14" and q["id"].endswith(f":{cot}"))

    def con_lai(self, m):
        return {q["id"][-1]: q["con_lai"] for q in m["cau"] if q["traloi"] is None}

    def test_ghi_lai_khong_doi_so(self):
        """Tệp sau thay hết các ngày của tệp trước nên sổ không còn số cũ của Shop A: ghi lại, hoặc đổi câu của cột khác, Shop A vẫn theo nghìn."""
        for ngay in (NGAY, SAU):
            for doi in (False, True):
                with self.subTest(trung_ngay=ngay == NGAY, doi=doi):
                    self.doCleanups()
                    self.setUp()
                    self.tep_dau()
                    b = self.tep_sau(ngay)
                    self.assertEqual(self.gmv(self.xem(b)), DUNG)
                    self.ghi(b)
                    truoc = self.so_kho()
                    if doi:
                        i = self.cot_hoan(b)
                        self.tra(b, i, None)
                        self.tra(b, i, 1)
                    self.assertEqual(self.gmv(self.xem(b)), DUNG)
                    self.ghi(b, ghi_lai=True)
                    self.assertEqual(self.so_kho(), truoc)

    def test_bo_tep_dau(self):
        """Tệp trước bị loại bỏ: lô đã ghi giữ đơn vị đã ghi; lô chưa ghi thì hỏi lại cả 02 shop, không tự nhân, không tự lấy câu của Shop B."""
        for da_ghi in (True, False):
            with self.subTest(da_ghi=da_ghi):
                self.doCleanups()
                self.setUp()
                a = self.tep_dau()
                b = self.tep_sau(SAU)
                if da_ghi:
                    self.ghi(b)
                self.assertEqual(self.goi_api(a, "loaibo", {}).status_code, 200)
                i = self.cot_hoan(b)
                m = self.tra(b, i, None)
                self.assertEqual(self.con_lai(m), {"E": 3} if da_ghi else {"C": 6, "E": 6})
                if da_ghi:
                    self.assertEqual(self.gmv(self.tra(b, i, 1)), DUNG)

    def test_doi_chinh_cau_don_vi(self):
        """Bấm Đổi chính câu đơn vị: vẫn chỉ hỏi các dòng câu đó đã hỏi (Shop B), Shop A theo đơn vị đã nhớ; chọn đơn vị khác thì chỉ Shop B đổi."""
        for ngay in (NGAY, SAU):
            for da_ghi in (True, False):
                with self.subTest(trung_ngay=ngay == NGAY, da_ghi=da_ghi):
                    self.doCleanups()
                    self.setUp()
                    self.tep_dau()
                    b = self.tep_sau(ngay)
                    if da_ghi:
                        self.ghi(b)
                    i = self.cot_hoan(b, "C")
                    self.assertEqual(self.con_lai(self.tra(b, i, None)), {"C": 3})
                    self.assertEqual(self.gmv(self.tra(b, i, 1)), DUNG)
                    if da_ghi:
                        truoc = self.so_kho()
                        self.ghi(b, ghi_lai=True)
                        self.assertEqual(self.so_kho(), truoc)
                    self.tra(b, i, None)
                    self.tra(b, i, 1000)
                    for _ in range(3):
                        if hoi := self.hoi(self.xem(b)):
                            self.tra(b, hoi[0], "dung")
                    self.assertEqual(self.gmv(self.xem(b)), {"S1": 330_000_000, "S2": 330_000_000})

    def test_doc_lai_sau_khi_tep_khac_day_don_vi(self):
        """Tệp b chưa ghi, đã trả lời cho cả 02 shop; tệp a dạy Shop A theo nghìn rồi mới bấm đọc lại tệp b: câu đã trả lời giữ nguyên, kể cả câu vừa bấm Đổi."""
        for doi in (False, True):
            with self.subTest(doi=doi):
                self.doCleanups()
                self.setUp()
                self.assertEqual(self.goi_api(self.tep_dau(), "loaibo", {}).status_code, 200)
                b = self.tep_sau()
                if doi:
                    self.tra(b, self.cot_hoan(b, "C"), None)
                self.tep_dau(SAU, "c.csv")
                self.doc(b, KHOI)
                if doi:
                    self.assertEqual(self.con_lai(self.xem(b)), {"C": 6})
                    self.tra(b, self.cot_hoan(b, "C"), 1)
                self.assertEqual(self.gmv(self.xem(b)), {"S1": 330_000, "S2": 330_000})

    def test_da_tra_loi_ca_hai_shop_thi_dieu_da_nho_khong_chen_vao(self):
        """Tệp dạy đơn vị đã bị loại bỏ nên tệp b hỏi cả 02 shop; sau đó Shop A có số từ tệp khác: mở lại tệp b, Shop A vẫn theo câu đã trả lời."""
        a = self.tep_dau()
        self.assertEqual(self.goi_api(a, "loaibo", {}).status_code, 200)
        b = self.tep_sau()
        self.assertEqual(self.gmv(self.xem(b)), {"S1": 330_000, "S2": 330_000})
        self.ghi(b)
        c = self.nap_bang(bang("Shop A", SAU), nho=True, ten="c.csv")
        self.tra_don_vi(c)
        self.ghi(c)
        i = self.cot_hoan(b)
        self.tra(b, i, None)
        for _ in range(4):
            if not (hoi := self.hoi(self.xem(b))):
                break
            self.tra(b, hoi[0], 1 if hoi[0].startswith("CH14") else "dung")
        self.assertEqual(self.gmv(self.xem(b)), {"S1": 330_000, "S2": 330_000})

    def test_bang_ngang(self):
        """Mỗi ngày 01 nhóm cột: cùng kết quả ở mọi ngày."""
        a = self.ngang(["GMV", "Số đơn"], [GMV, DON], {"Shop A": [1000, 5]}, nho=True)
        self.tra_het_tien(a)
        self.ap(a, self.go_y(a, "số ghi theo nghìn", [doc_(he_so=1000)], phan="p1"))
        self.ghi(a)
        b = self.ngang(["GMV", "Số đơn"], [GMV, DON], {"Shop A": [1000, 5], "Shop B": [1000, 5]}, nho=True, ten="b.csv")
        self.tra_het_tien(b)
        self.assertEqual(self.gmv(self.xem(b)), {"S1": 400_000_000, "S2": 400_000})
        self.ghi(b)
        truoc = self.so_kho()
        self.ghi(b, ghi_lai=True)
        self.assertEqual(self.so_kho(), truoc)

    def tra_het_tien(self, lo):
        while i := self.hoi(self.xem(lo)):
            self.tra(lo, i[0], "MYR" if i[0].startswith("CH3") else 1)


for _n in [n for n in dir(KiemNgangNgay) if n.startswith("test_")]:          # chỉ mượn phần nền
    setattr(KiemNhoGhiLai, _n, None)
del KiemNgangNgay


if __name__ == "__main__":
    unittest.main()
