"""Trả lời phần đang chờ của tệp cũ rồi ghi: chỉ ghi ô vừa trả lời, số của tệp nạp sau giữ nguyên ở mọi cột, mọi ngày; chủ động ghi lại cả tệp, không trả lời gì, thì lấy số của tệp đó
(KT-0129-164; QĐ956, QĐ1027, QĐ54, QĐ988). Số bịa, tên giả, AI giả, 0 mạng."""
from kiemthu.ban0129.test_t129m4_bangy import NenBang, T

COT = {"gmv": ("GMV (RM)", "tien"), "so_don": ("Số đơn", "so"), "giatri_huy": ("Giá trị hủy (RM)", "tien")}
A = {16: ("1100", 4, "110"), 17: ("1.250", 5, "120"), 18: ("1300", 7, "130")}
A_SO = {(16, "gmv"): 1100, (16, "so_don"): 4, (16, "giatri_huy"): 110, (17, "gmv"): 1250, (17, "so_don"): 5, (17, "giatri_huy"): 120, (18, "gmv"): 1300, (18, "so_don"): 7, (18, "giatri_huy"): 130}


class KiemGhiPhanCho(NenBang):
    def nap_doc(self, ngay, ten, cot=tuple(COT)):
        chu = dict(zip(cot, "CDE"))
        k = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2, "cot": [
            {"cot": "A", "truong": "ngay", "kieu": "ngay"}, {"cot": "B", "truong": "shop", "kieu": "chu"}, *({"cot": chu[f], "truong": f, "kieu": COT[f][1]} for f in cot)]}
        lo = self.lo_moi("\n".join([";".join(["Ngày", "Shop", *(COT[f][0] for f in cot)]), *(";".join([f"2026-12-{n}", "Shop A", *(str(dict(zip(COT, v))[f]) for f in cot)]) for n, v in ngay.items())]).encode(), ten)
        self.doc(lo, {"tep_la": "Số bán", "loai_tep": "chiso_shop_ngay", "nguon_tep": "so_quanly", "khoi": [k]})
        return lo

    def so(self):
        return {(int(n[-2:]), f): v[1] / 100 for (_, n, f), v in self.so_kho().items()}

    def tep_a(self):
        a = self.nap_doc(A, "a.csv")
        self.cau, = self.hoi(self.xem(a))
        self.assertTrue(self.cau.startswith("CH4:"))
        self.tra(a, self.cau, "de_cho")
        self.ghi(a)
        self.assertEqual(self.so(), {k: v for k, v in A_SO.items() if k != (17, "gmv")})
        return a

    def ghi_b(self, b, cot=tuple(COT)):
        lo = self.nap_doc(b, "b.csv", cot)
        for i in self.hoi(self.xem(lo)):          # ngày chỉ tệp A có: giữ
            self.assertEqual(i, "CH13::dong_mat")
            self.tra(lo, i, "giu")
        self.ghi(lo)
        return lo

    def kiem(self, b, cot=tuple(COT), chon="cham"):
        """Nạp A có ô chờ, nạp B, trả lời ô chờ ở A rồi ghi → (sổ trước, sổ sau, lô A)."""
        self.doCleanups(); self.setUp()
        a = self.tep_a()
        if b:
            self.ghi_b(b, cot)
        truoc = self.so()
        m = self.tra(a, self.cau, chon)
        self.assertEqual(self.hoi(m), [])
        self.assertEqual([(y["ngay"][-2:], y["cot"], y["truoc"], y["loai"]) for y in m["sosanh"]["dong"]], [("17", "gmv", None if (v := truoc.get((17, "gmv"))) is None else v * 100, "doi")], "bảng so nêu đúng 01 dòng đổi số trước khi Ghi (QĐ1027)")
        self.ghi(a, ghi_lai=True)
        return truoc, self.so(), a

    def test_chi_ghi_o_vua_tra_loi(self):
        for ten, b, cot in (("không có B", {}, tuple(COT)), ("B 1 ngày", {17: ("1217", 8, "157")}, tuple(COT)), ("B không có GMV", {17: ("", 8, "157")}, ("so_don", "giatri_huy")),
                            ("B đủ 3 ngày", {16: ("1216", 6, "146"), 17: ("1217", 8, "157"), 18: ("1218", 9, "168")}, tuple(COT)),
                            ("B thêm ngày", {17: ("1217", 8, "157"), 19: ("1219", 9, "169")}, tuple(COT))):
            for chon, so in (("cham", 1250), ("phay", 1.25)):
                with self.subTest(b=ten, chon=chon):
                    truoc, sau, _ = self.kiem(b, cot, chon)
                    bo = lambda d: {k: v for k, v in d.items() if k != (17, "gmv")}
                    self.assertEqual(bo(sau), bo(truoc))
                    self.assertEqual(sau[17, "gmv"], so, "ô vừa trả lời ghi số vừa trả lời (QĐ1027)")

    def test_chu_dong_ghi_lai_ca_tep(self):
        """Mở tệp cũ, không trả lời gì mới, ghi lại: cả tệp lấy số tệp cũ, kể cả ngay sau lần chỉ ghi phần chờ."""
        *_, a = self.kiem({16: ("1216", 6, "146"), 17: ("1217", 8, "157"), 18: ("1218", 9, "168")})
        self.assertTrue(self.xem(a)["con_ghi"])
        self.ghi(a, ghi_lai=True)
        self.assertEqual(self.so(), A_SO)
        self.assertFalse(self.xem(a)["con_ghi"])

    def test_gui_lai_khong_doi_gi(self):
        """Bấm Ghi 02 lần, mất mạng gửi lại: cùng dấu thì không ghi gì thêm; không có dấu, hoặc dấu cũ hơn thì từ chối. Chỉ yêu cầu với dấu của màn mới mới ghi lại cả tệp."""
        for b in ({}, {17: ("1217", 8, "157")}, {16: ("1216", 6, "146"), 17: ("1217", 8, "157"), 18: ("1218", 9, "168")}):
            with self.subTest(b=len(b)):
                self.doCleanups(); self.setUp()
                a = self.tep_a()
                dau0 = self.xem(a)["dau_xem"]
                if b:
                    self.ghi_b(b)
                dau = self.tra(a, self.cau, "cham")["dau_xem"]
                self.ghi(a, dau=dau, ghi_lai=True)
                so = self.so()
                for _ in range(2):
                    self.assertTrue(self.ghi(a, dau=dau, ghi_lai=True)["trung"])
                    self.assertEqual(self.so(), so)
                self.ghi(a, 409, dau=dau0, ghi_lai=True)
                self.assertEqual(self.goi_api(a, "ghi", {"dau_xem": None, "ghi_lai": True}).status_code, 409)
                self.assertEqual(self.so(), so)
                if b:
                    self.assertNotEqual(self.xem(a)["dau_xem"], dau)
                    self.ghi(a, ghi_lai=True)
                    self.assertEqual(self.so(), A_SO)

    def test_man_dung_nhu_so(self):
        """Số trên màn trước khi ghi bằng số nằm trong sổ sau khi ghi."""
        self.tep = self.tep_a()
        self.ghi_b({16: ("1216", 6, "146"), 18: ("1218", 9, "168")})
        m = self.tra(self.tep, self.cau, "cham")
        self.ghi(self.tep, ghi_lai=True)
        s = self.so()
        self.assertEqual(m["theo_shop"][0]["gmv"]["so"] / 100, sum(v for (_, f), v in s.items() if f == "gmv"))
        self.assertEqual((s[16, "gmv"], s[17, "gmv"], s[18, "gmv"]), (1216, 1250, 1218))
