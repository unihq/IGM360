"""0.12.8 T128-04: phần chấm của ca đo M37 (màn Cổng nạp trên máy GitHub) phải bắt được từng kiểu lệch, không chỉ báo đạt.

Căn cứ: QĐ678 (bố cục cân đối), QĐ898, QĐ899. 0 mạng, 0 trình duyệt: số đo giả đưa thẳng vào hàm chấm.
"""
import unittest

from kiemthu.giaodien import maythu_ci


def so_do(**doi):
    g = {"W": 390, "cao": 844, "mb": True, "hang": 24, "bang": 20, "tran": False, "tran_o": [], "hop": [0, 0, 390, 844],
         "o4": [[14, 388, 165, 87], [187, 388, 165, 87], [14, 483, 165, 87], [187, 483, 165, 87]], "nut": [["Chọn tệp", 120, 44]], "day": {"cuon": 900, "cuoi": 759, "tab": 784, "dau": [0, 0]}}
    return {"ten": "M37_congnap", "kho": "390x844", "chedo": "sang", "gt": {**g, **doi}}


class KiemChamM36(unittest.TestCase):
    def test_khe_giua_cac_dong(self):
        g = {"W": 390, "khoi": 195, "than": 195, "tran": False, "con": [["vong-rong", 195], ["t20", 195], ["phu", 195], ["mau", 195]]}
        ca = lambda **doi: {"ten": "M36_tcrong", "kho": "390x844", "chedo": "sang", "gt": {**g, "khe": [10, 10, 10], "mau_tran": False, **doi}}
        self.assertEqual(maythu_ci.cham("M32", ca()), [])
        for ten, doi, cau in (("dòng dính nhau", {"khe": [0, 10, 0]}, "khe giữa các dòng"), ("thiếu số đo khe", {"khe": []}, "khe giữa các dòng"),
                              ("câu hỏi mẫu tràn khung", {"mau_tran": True}, "câu hỏi mẫu")):
            with self.subTest(ten):
                loi = maythu_ci.cham("M32", ca(**doi))
                self.assertEqual(len(loi), 1, loi)
                self.assertIn(cau, loi[0])


class KiemChamM37(unittest.TestCase):
    def test_dat(self):
        self.assertEqual(maythu_ci.cham("M32", so_do()), [])

    def test_bat_tung_kieu_lech(self):
        o4 = so_do()["gt"]["o4"]
        for ten, doi, cau in (("không thấy màn", {"loi_man": "không thấy màn Cổng nạp"}, "không thấy màn"), ("thiếu lô", {"hang": 0}, "ca rỗng"),
                              ("ô khác cỡ", {"o4": o4[:3] + [[187, 483, 150, 87]]}, "khác cỡ"),
                              ("dòng phụ cắt chữ", {"cat": ["Word, PDF, ảnh, ghi chú"]}, "cắt chữ"),
                              ("ô lệch hàng", {"o4": o4[:3] + [[187, 490, 165, 87]]}, "lệch hàng"),
                              ("tràn", {"tran": True}, "tràn ngang"), ("nút thấp", {"nut": [["Chọn tệp", 120, 27.5]]}, "cần từ 44"),
                              ("hộp ra ngoài màn", {"hop": [0, 0, 420, 844]}, "hộp Xem trước"), ("hộp thiếu hàng", {"bang": 3}, "hộp Xem trước"),
                              ("đáy trang khuất", {"day": {"cuon": 900, "cuoi": 843, "tab": 784, "dau": [0, 0]}}, "khuất dưới thanh tab"),
                              ("đầu màn trôi", {"day": {"cuon": 900, "cuoi": 759, "tab": 784, "dau": [0, -59]}}, "đầu màn trôi"),
                              ("trang không cuộn", {"day": None}, "không cuộn được")):
            with self.subTest(ten):
                loi = maythu_ci.cham("M32", so_do(**doi))
                self.assertEqual(len(loi), 1, loi)
                self.assertIn(cau, loi[0])

    def test_bo_ma_chung_cuon_het_trang(self):
        ca = lambda **doi: {"ten": "M38_bomachung", "kho": "390x844", "chedo": "sang", "gt": {"hang": 115, "day": so_do()["gt"]["day"], **doi}}      # 115 dòng giả theo ca M38 (QĐ685)
        self.assertEqual(maythu_ci.cham("M32", ca()), [])
        for doi, cau in (({"hang": 0}, "ca rỗng"), ({"day": None}, "không cuộn được"), ({"loi_man": "không thấy màn Bộ mã chung"}, "không thấy màn"),
                         ({"day": {"cuon": 900, "cuoi": 836, "tab": 784, "dau": [0, 0]}}, "khuất dưới thanh tab")):
            with self.subTest(cau):
                loi = maythu_ci.cham("M32", ca(**doi))
                self.assertEqual(len(loi), 1, loi)
                self.assertIn(cau, loi[0])

    def test_le_trai_cau_tra_loi(self):
        o = lambda trai=14, phai=38, tran=False: {"trai": trai, "phai": phai, "tran": tran}
        ca = lambda mb=True, **doi: {"ten": "M39_letin", "kho": "390x844", "chedo": "sang", "gt": {"mb": mb, "o": {**{k: o() if mb else o(544, 45) for k in ("ngan", "dai", "bang", "tep", "cho")}, **doi}}}
        self.assertEqual(maythu_ci.cham("M32", ca()), [])
        self.assertEqual(maythu_ci.cham("M32", ca(mb=False)), [])
        for mb, doi, cau in ((True, {"ngan": o(151)}, "cách mép trái"), (True, {"bang": o(phai=0)}, "cách mép phải"), (True, {"dai": o(tran=True)}, "tràn ngang"),
                             (True, {"cho": None}, "không thấy"), (False, {"ngan": o(600, 45)}, "cách mép trái")):
            with self.subTest(cau, mb=mb):
                loi = maythu_ci.cham("M32", ca(mb=mb, **doi))
                self.assertEqual(len(loi), 1, loi)
                self.assertIn(cau, loi[0])
        self.assertEqual(len(maythu_ci.cham("M32", {"ten": "M39_letin", "kho": "390x844", "chedo": "sang", "gt": {"mb": True, "o": {}}})), 1)

    def test_hop_bao_tren_khoi_trich(self):
        o = lambda **doi: {"khe": 8, "de": 0, "bam": True, "con": [True, "Vì sao", 1], **doi}
        ca = lambda **doi: {"ten": "M40_hoptrich", "kho": "390x844", "chedo": "sang", "gt": {"o": {**{k: o() for k in ("dang_tai", "loi", "mat_khau")}, **doi}}}
        self.assertEqual(maythu_ci.cham("M32", ca()), [])
        for doi, cau in (({"dang_tai": o(khe=-52, de=43)}, "đè khối trích"), ({"loi": o(khe=60)}, "cách ô nhập"), ({"loi": o(bam=False)}, "không bấm được"),
                         ({"mat_khau": None}, "không thấy"), ({"dang_tai": o(con=[False, "Vì sao", 1])}, "mất trích")):
            with self.subTest(cau):
                loi = maythu_ci.cham("M32", ca(**doi))
                self.assertEqual(len(loi), 1, loi)
                self.assertIn(cau, loi[0])
        self.assertEqual(len(maythu_ci.cham("M32", {"ten": "M40_hoptrich", "kho": "390x844", "chedo": "sang", "gt": {"o": {}}})), 1)

    def test_ca_nam_trong_luot_chay(self):
        luot = [bien for ma, bien in maythu_ci.LUOT if ma == "M32"]
        self.assertEqual(len(luot), 2)
        for bien in luot:
            self.assertIn("M37", bien["BAI"].split(","))
            self.assertIn("M38", bien["BAI"].split(","))
            self.assertIn("M39", bien["BAI"].split(","))
            self.assertIn("M40", bien["BAI"].split(","))


if __name__ == "__main__":
    unittest.main()
