"""T129-M4, phần máy chủ cho thẻ "AI hiểu là" (QĐ939, QĐ936): vì sao cột tổng trong tệp lệch tổng các ngày, và dòng "số của từng ngày". Chỉ để giải thích:
không đổi số ghi, không khóa nút Ghi.

AI giả, Drive giả, tệp giả, số giả, 0 mạng."""
from unittest import mock

from kiemthu.ban0129 import test_t129c1_tong as c1t
from kiemthu.ban0129.test_t129c1_tong import ng
from maychu.hethong.mohinh import bannhin

TEN = c1t.TEN | {"giatri_huy": "Hủy (RM)", "giatri_hoan": "Hoàn (RM)", "qc_cads": "C Ads (RM)"}
KIEU = c1t.KIEU | dict.fromkeys(("giatri_huy", "giatri_hoan", "qc_cads"), "tien")
NGAY, THANG = ("ngay", "shop", "gmv", "so_don"), ("thang", "shop", "gmv", "so_don")


class KiemLyDo(c1t.NenTong):
    def setUp(self):
        super().setUp()
        mock.patch.multiple(c1t, TEN=TEN, KIEU=KIEU).start()

    def dong(self, x):
        b = self.bao(x, "tong_doichieu")
        return b["them"]["dong"]

    def ly(self, *bang, chon=None):
        lo = self.nap_ky(*bang)
        x = self.xem(lo)
        if chon:
            for q in x["cau"]:
                self.tra(lo, q["id"], chon)
            x = self.xem(lo)
        d, = [d for d in self.dong(x) if d["lech"]]
        self.assertTrue(x["duoc_ghi"])
        return d["ly"]

    def trang(self):
        return None

    def test_hang_de_cho(self):
        ngay = [*ng(12, 1, 5, 100), ("2026-12-06", "Shop A", 70, 0)]
        self.assertEqual(self.ly((NGAY, ngay), (THANG, [("12/2026", "Shop A", 570, 12)]), chon="de_cho"),
                         {"ma": "hang_khac", "chac": True, "hang": [{"trang": self.trang(), "hang": 7}], "so_hang": 1})

    def test_hang_bi_bo(self):
        """Hàng AI khai là bỏ, người nạp xác nhận không phải số liệu: đúng là phần cột tổng tính thêm."""
        dong = ["Ngày;Shop;GMV (RM);Số đơn", *(f"{n}/12/2026;Shop A;{100 + n};2" for n in range(14, 18)), "18/12/2026;Shop A;77;1;tạm", "", "Tháng;Shop;GMV (RM);Số đơn", "12/2026;Shop A;539;9"]
        cot = [{"cot": "ABCD"[i], "truong": f, "kieu": KIEU[f]} for i, f in enumerate(NGAY)]
        khoi = {"sheet": bannhin.TEN_CSV, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2, "hang_cuoi": 6, "ten": "b1", "cot": cot, "bo_hang": [{"cot": "E", "phep": "bang", "gia_tri": ["tạm"]}]}
        lo = self.lo_moi("\n".join(dong).encode(), "bo.csv")
        self.doc(lo, {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": [khoi, khoi | {
            "ten": "b2", "hang_tieu_de": [8], "hang_dau": 9, "hang_cuoi": 9, "bo_hang": [], "cot": [cot[0] | {"truong": "thang"}, *cot[1:]]}]})
        for q in self.xem(lo)["cau"]:
            self.assertIn("bo", [c["ma"] for c in q["chon"]], q)
            self.tra(lo, q["id"], "bo")
        x = self.xem(lo)
        self.assertEqual((self.hoi(x), [d["ly"] for d in self.dong(x)]), ([], [{"ma": "hang_khac", "chac": True, "hang": [{"trang": self.trang(), "hang": 6}], "so_hang": 1}]))

    def test_tru_huy_hoan(self):
        cot = ("ngay", "shop", "gmv", "so_don", "giatri_huy", "giatri_hoan")
        ngay = [(f"2026-12-0{n}", "Shop A", 100, 2, 7, 3) for n in (1, 2, 3)]
        for tong, can in ((279, ["giatri_huy"]), (291, ["giatri_hoan"]), (270, ["giatri_huy", "giatri_hoan"])):
            with self.subTest(tong):
                self.assertEqual(self.ly((cot, ngay), (THANG, [("12/2026", "Shop A", tong, 6)])), {"ma": "khac_cot", "chac": True, "cot": can})

    def test_gom_shop_khac(self):
        ngay = [*ng(12, 1, 3, 100), *ng(12, 1, 3, 41, "Shop B")]
        self.assertEqual(self.ly((NGAY, ngay), (THANG, [("12/2026", "Shop A", 423, 12)])), {"ma": "shop_khac", "chac": True, "shop": ["Shop B"]})

    def test_thua_thieu_mot_ngay(self):
        ngay = [(f"2026-12-0{n}", "Shop A", 100 + n, 2) for n in range(1, 6)]
        self.assertEqual(self.ly((NGAY, ngay), (THANG, [("12/2026", "Shop A", 515 + 103, 12)])), {"ma": "mot_ngay", "chac": True, "ngay": ["2026-12-03"], "cong": True})
        self.assertEqual(self.ly((NGAY, ngay), (THANG, [("12/2026", "Shop A", 515 - 104, 8)])), {"ma": "mot_ngay", "chac": True, "ngay": ["2026-12-04"], "cong": False})

    def test_hai_ngay_cung_so_thi_khong_doan(self):
        self.assertEqual(self.ly((NGAY, ng(12, 1, 5, 100)), (THANG, [("12/2026", "Shop A", 400, 8)])), {"ma": "chua_ro", "chac": False})

    def test_thieu_ngay(self):
        ngay = [*ng(12, 1, 7, 100), *ng(12, 10, 12, 100), *ng(12, 1, 12, 33, "Shop B")]
        self.assertEqual(self.ly((NGAY, ngay), (THANG, [("12/2026", "Shop A", 1217, 24)])),
                         {"ma": "thieu_ngay", "chac": False, "ngay": ["2026-12-08", "2026-12-09"], "so_ngay": 2})

    def test_lech_le_khong_ro(self):
        self.assertEqual(self.ly((NGAY, ng(12, 1, 5, 100)), (THANG, [("12/2026", "Shop A", 500.03, 10)])), {"ma": "chua_ro", "chac": False})

    def test_quang_cao_khong_xet_huy_hoan(self):
        cot = ("ngay", "shop", "gmv", "so_don", "qc_gmvmax", "giatri_huy")
        ngay = [(f"2026-12-0{n}", "Shop A", 100, 2, 50 + n, 156 if n == 1 else 0) for n in (1, 2, 3)]
        lo = self.nap_ky((cot, ngay), (("thang", "shop", "qc_gmvmax"), [("12/2026", "Shop A", 208)]))
        d, = [d for d in self.dong(self.xem(lo)) if d["nhom"] == "qc"]
        self.assertEqual(d["ly"], {"ma": "mot_ngay", "chac": True, "ngay": ["2026-12-02"], "cong": True})

    def test_ten_cot_theo_dung_bang(self):
        """01 trang có 02 bảng: câu hỏi về cột A của bảng trên phải nêu tên cột của bảng trên."""
        x = self.xem(self.nap_ky((NGAY, [("01/12/2026", "Shop A", 100, 2), ("02/12/2026", "Shop A", 100, 2)]), (THANG, [("11/2026", "Shop A", 300, 6)])))
        q, = [q for q in x["cau"] if q["ly"] == "dao"]
        self.assertEqual((q["dulieu"]["tieu_de"], q["dulieu"]["cac_cot"]), ("Ngày", [{"cot": "A", "tieu_de": "Ngày"}]))

    def test_khop_thi_khong_co_ly(self):
        lo = self.nap_ky((NGAY, ng(12, 1, 5, 100)), (THANG, [("12/2026", "Shop A", 500, 10)]))
        d, = self.dong(self.xem(lo))
        self.assertEqual((d["lech"], d.get("ly")), (False, None))

    # ---- dòng "số của từng ngày"
    def test_hieu_ngay(self):
        x = self.xem(self.nap_ky(NGAY, ng(12, 1, 21, 100)))
        self.assertEqual(x["hieu_ngay"], [{"trang": self.trang(), "o": "A1", "chu": "Ngày", "so_ngay": 21, "tu": "2026-12-01", "den": "2026-12-21", "lien": True}])

    def test_hieu_ngay_khuyet(self):
        x = self.xem(self.nap_ky(NGAY, [*ng(12, 1, 3, 100), *ng(12, 6, 9, 100)]))
        h, = x["hieu_ngay"]
        self.assertEqual((h["so_ngay"], h["lien"]), (7, False))

    def test_hieu_ngay_moi_bang_mot_dong(self):
        x = self.xem(self.nap_ky((NGAY, ng(12, 1, 3, 100)), (THANG, [("12/2026", "Shop A", 300, 6)]), (NGAY, ng(12, 1, 4, 50, "Shop B"))))
        self.assertEqual([(h["o"], h["so_ngay"]) for h in x["hieu_ngay"]], [("A1", 3), ("A9", 4)])

    def test_mot_ngay_hoac_la_tuan_thi_khong_co(self):
        self.assertEqual(self.xem(self.nap_ky(NGAY, ng(12, 5, 5, 100)))["hieu_ngay"], [])
        tuan = [(f"2026-12-{n:02d}", "Shop A", 100, 2) for n in (1, 8, 15)]
        self.assertEqual(self.xem(self.nap_ky(NGAY, tuan, ten="t.csv"))["hieu_ngay"], [])


if __name__ == "__main__":
    c1t.unittest.main()
