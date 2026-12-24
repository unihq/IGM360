"""T129-M4: màn 04, gõ số thay số trong tệp (QĐ915, QĐ1005): bảng Dòng, Cột, Trong tệp, Số mới trước khi áp dụng; từng dòng "số cũ → số mới" sau khi áp dụng.

Số bịa, tên giả, 0 máy chủ, 0 AI, 0 mạng.
"""
from kiemthu.ban0129.test_t129m4_gopman import MYR, NEN, mot_dong
from kiemthu.ban0129.test_t129m4_man04 import ve
from kiemthu.ban0129.test_t129m4_ogo import NenOgo, cau

DEM = lambda so: {"tien": None, "so": so}
O3 = [{"trang": "(tệp CSV)", "hang": 5, "cot": "E", "ten": "Shop C", "truong": "so_don", "cu": DEM(-3), "moi": DEM(25)},
      {"trang": "(tệp CSV)", "hang": 7, "cot": "F", "ten": "Shop B", "truong": "qc_chung", "cu": None, "moi": MYR(5000)},
      {"trang": "(tệp CSV)", "hang": 9, "cot": "D", "ten": "Shop A", "truong": "gmv", "cu": None, "moi": MYR(125000), "chu": "#REF!"}]
SO = {"ma": "so", "cho": {}, "truong": "so_don", "so_dong": 1}


class KiemGoSo(NenOgo):
    def cau_(self, **o):
        return cau("CH12", 5, ("ghi_con_lai", "de_cho"), dong=[]) | o

    def truoc(self, so, hieu=(SO,), **o):
        t = {"id": "g1", "cau": "CH12:1", "phan": None, "goc": "gõ số", "chuoi": [{"goc": "gõ số"}], "trangthai": "cho_ap", "hieu": list(hieu), "hoi": None, "thu": [], "tong": {"so_dong": 0, "tien": []}, "con_lai": 2, "so_doi": so} | o
        q = self.cau_() | {"id": "CH12:1"}
        return ve({}, viec="console.log(JSON.stringify([cnaTudo({...VAO.v.nen, cau: [VAO.v.q], tudo: VAO.v.t}, {...cnaV(), nhap: {}}, 'q:CH12:1', VAO.v.q)]))", nen=NEN, q=q, t=t)[0]

    def sau(self, so, hieu=(SO,), chon="tudo"):
        q = self.cau_(so_dong=3, con_lai=0, traloi={"chon": chon, "boi": "nguoi", "them": {"tudo": ["g1"]}}) | {"id": "CH12:1"}
        return ve({}, viec="console.log(JSON.stringify([cnaDongTl({...VAO.v.nen, cau: [VAO.v.q], da_go: VAO.v.g}, VAO.v.q)]))", nen=NEN, q=q, g={"g1": {"goc": "gõ số", "hieu": list(hieu), "so": so}})[0]

    def test_bang_truoc_khi_ap(self):
        h = self.truoc(O3)
        t, = mot_dong(h)
        self.assertIn("Dòng | Cột | Trong tệp | Số mới Shop C, hàng 5 | Số đơn | -3 | 25 sửa tay Shop B, hàng 7 | Quảng cáo (MYR) | – | 50,00 sửa tay Shop A, hàng 9 | GMV (MYR) | #REF! | 1.250,00 sửa tay", t.replace("−", "-"))
        self.assertIn("Đã nhận câu trả lời", t)
        self.assertIn("Còn 02 hàng chưa rõ, vẫn chờ xác nhận", t)
        self.assertIn("Đúng, áp dụng", t)
        self.assertEqual(h.count("<table"), 1)

    def test_trung_chu_thi_neu_cot(self):
        """02 ô cùng shop, cùng hàng, cùng chỉ số: thêm cột trong tệp; khác trang tính thì thêm tên trang."""
        t, = mot_dong(self.truoc([O3[0], O3[0] | {"cot": "G"}]))
        self.assertIn("Shop C, hàng 5, cột E | Số đơn", t)
        self.assertIn("Shop C, hàng 5, cột G | Số đơn", t)
        t, = mot_dong(self.truoc([O3[0] | {"trang": "Tuần 1"}, O3[0] | {"trang": "Tuần 2"}]))
        self.assertIn("Tuần 1, Shop C, hàng 5 | Số đơn", t)
        self.assertNotIn("cột E", t)

    def test_kem_y_khac(self):
        """Vừa gõ số thay vừa nêu ý khác: hiện đủ cả hai."""
        t, = mot_dong(self.truoc(O3[:1], (SO, {"ma": "cach_doc", "cho": {}, "he_so": 1000, "so_dong": 1})))
        self.assertIn("Shop C, hàng 5 | Số đơn", t)
        self.assertIn("Theo nghìn", t)
        self.assertIn("theo nghìn", mot_dong(self.sau(O3[:1], (SO, {"ma": "cach_doc", "cho": {}, "he_so": 1000, "so_dong": 1})))[0])

    def test_sau_khi_ap(self):
        h = self.sau(O3)
        t, = mot_dong(h)
        t = t.replace("−", "-")
        for s in ("Shop C, hàng 5, số đơn: -3 → 25 sửa tay", "Shop B, hàng 7, quảng cáo (MYR): – → 50,00 sửa tay", "Shop A, hàng 9, GMV (MYR): #REF! → 1.250,00 sửa tay", "Đã nhận câu trả lời: “gõ số”"):
            self.assertIn(s, t)
        self.assertNotIn("theo câu trả lời", t)
        self.assertEqual(t.count("Đổi"), 1)
        self.assertIn("để chờ", mot_dong(self.sau(O3, chon="de_cho"))[0].lower())

    def test_hoi_lai_so_da_go(self):
        """Đơn vị, nghĩa của cột đổi sau khi gõ số: câu hỏi nêu 02 cách hiểu, bảng số đã gõ, 02 nút; vẫn ghi được phần đã rõ. Không có cách chung thì bớt nút."""
        def hoi(ly, chon, so, lai, cot=("C",)):
            q = cau("CH12", len(so), chon, dong=[], so_go=so, so_o=len(so), cot_go=list(cot), lai=lai) | {"ly": ly, "con_ro": True}
            t, = mot_dong(ve(NEN | {"cau": [q], "da_go": {}}, viec="console.log(JSON.stringify(cnaHoi(VAO.d, cnaV())))"))
            return t[t.index("câu") + 4:]
        a = {"trang": "(tệp CSV)", "hang": 3, "cot": "C", "ten": "Shop A", "truong": "gmv", "cu": {"tien": "VND", "so": 100}, "moi": {"tien": "VND", "so": 90}}
        bang = "Dòng | Cột | Trong tệp | Số mới Shop A, hàng 3 | GMV (VND) | 100 | 90 sửa tay"
        dv, cot = ("go_du", "go_theo", "de_cho"), ("go_giu", "go_doi", "de_cho")
        t = hoi("don_vi_khac", dv, [a], {"he_so": 1000})
        self.assertEqual(t, f"Số 90 là 90 đồng hay 90 nghìn đồng? | Cột GMV ghi theo nghìn {bang} 90 đồng 90 nghìn đồng Trả lời khác Ghi nhận phần đã rõ Chờ xác nhận: 01 hàng ở cột GMV")
        t = hoi("don_vi_khac", dv, [a, a | {"hang": 4}], {"he_so": 1000})
        for c in ("02 số đã gõ ghi đủ hay theo nghìn?", "Ghi đủ Theo nghìn Trả lời khác", "Chờ xác nhận: 02 hàng ở cột GMV"):
            self.assertIn(c, t)
        m = a | {"cu": MYR(10000), "moi": MYR(9000)}
        self.assertIn("Số 90 là 90 MYR hay 90 triệu MYR?", hoi("don_vi_khac", dv, [m], {"he_so": 1000000}))
        t = hoi("cot_khac", cot, [a], {"truong": "giatri_huy"})
        self.assertEqual(t, f"Số 90 thuộc khoản tiền gì? | Cột C nay là giá trị hủy {bang} GMV Giá trị hủy Trả lời khác Ghi nhận phần đã rõ Chờ xác nhận: 01 hàng ở cột C")
        self.assertIn("02 số đã gõ thuộc khoản tiền gì?", hoi("cot_khac", cot, [a, a | {"hang": 4}], {"truong": "giatri_huy"}))
        self.assertIn("Số 90 thuộc loại số liệu gì?", hoi("cot_khac", cot, [a], {"truong": "so_don"}))
        t = hoi("cot_khac", ("go_giu", "de_cho"), [a], None)
        self.assertIn("sửa tay GMV Trả lời khác", t)
        t = hoi("don_vi_khac", ("de_cho",), [a, a | {"hang": 4}], None)
        self.assertIn("02 số đã gõ theo đơn vị nào?", t)      # QĐ1019
        self.assertIn("sửa tay Trả lời khác", t)
        self.assertNotIn("undefined", t)

    def test_chu_o_loi_khong_chay_ma(self):
        for h in (self.truoc([O3[2] | {"chu": "<img src=x onerror=1>", "ten": "<b>x"}]), self.sau([O3[2] | {"chu": "<img src=x onerror=1>", "ten": "<b>x"}])):
            self.assertNotIn("<img", h)
            self.assertNotIn("<b>x", h)
