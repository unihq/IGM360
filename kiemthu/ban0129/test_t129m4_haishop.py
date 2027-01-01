"""Tệp có 02 shop, câu gõ gán shop mà không nêu tên shop trong tệp: máy hỏi là shop nào, không gán, kể cả khi 01 shop đang chờ, đã bỏ; nêu tên thì đúng shop đó
(KT-0129-200; QĐ956, QĐ915). 03 kiểu bảng, 01 và 02 shop. Số bịa, tên giả, AI giả, 0 mạng."""
from kiemthu.ban0129.test_t129m4_bangy import NGAY, T, NenBang, tt
from kiemthu.ban0129.test_t129m4_giudong import BO, CHO, D1, KIEU, KiemGiuDong
from kiemthu.ban0129.test_t129tdc_thu import x
from maychu.hethong.mohinh import tudo

X = {"ten": "Tiệm X"}
TRUOC = (None, ("Tiệm X để chờ", x("de_cho", X)), ("bỏ Tiệm X", x("hang", X, lay=False)), CHO, BO)
THIEU = (("là Shop A", {}), ("còn lại là Shop A", {"con_lai": True}), ("ngày 14/12 là Shop A", D1))
HOI = {"cau": "Câu này nói về “Tiệm X” hay “Shop B”?", "goi_y": ["Tiệm X", "Shop B"]}


class KiemHaiShop(NenBang):
    doc_ct, cau_ma, go_ap, moi = KiemGiuDong.doc_ct, KiemGiuDong.cau_ma, KiemGiuDong.go_ap, KiemGiuDong.moi

    def tep(self, kieu, n=2):
        """GMV ngày 14, 15, 16: Tiệm X 1.000, 1.001, 1.002; Shop B 2.000, 2.001, 2.002."""
        ngay, k = {"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}, {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay"}
        shop = (("Tiệm X", 1000), ("Shop B", 2000))[:n]
        if kieu == "ngang":
            lap = {"cot_dau": "B", "cot_cuoi": "BC"[n - 1], "buoc": 1, "tieu_de": [{"truong": "shop", "hang": 1, "kieu": "chu"}], "cot": [{"lech": 0, "truong": "gmv", "kieu": "tien"}]}
            k |= {"hang_tieu_de": [1, 2], "hang_dau": 3, "cot": [ngay], "nhom_lap": lap}
            d = ["".join(f";{s}" for s, _ in shop), "Ngày" + ";GMV (RM)" * n, *(y + "".join(f";{g + j}" for _, g in shop) for j, y in enumerate(NGAY))]
        else:
            cot = [ngay, {"cot": "B", "truong": "shop", "kieu": "chu"}]
            k |= {"hang_tieu_de": [1], "hang_dau": 2, "cot": cot}
            if kieu == "thường":
                k["cot"] = [*cot, {"cot": "C", "truong": "gmv", "kieu": "tien"}]
            else:
                k["truong_theo_nhan"] = {"cot_nhan": "C", "cot_gia_tri": "D", "nhan": [{"nhan": "GMV (RM)", "truong": "gmv", "kieu": "tien"}]}
            giua = "" if kieu == "thường" else "GMV (RM);"
            d = ["Ngày;Shop;GMV (RM)" if kieu == "thường" else "Ngày;Shop;Chỉ số;Giá trị", *(f"{y};{s};{giua}{g + j}" for j, y in enumerate(NGAY) for s, g in shop)]
        return self.doc_ct(d, [k], "a.csv", False)[0]

    def san(self, kieu, truoc, n=2):
        """Tệp đã trả lời câu "Tiệm X" là shop nào, có hay không có phần để chờ, bỏ."""
        self.moi()
        lo = self.tep(kieu, n)
        i = self.cau_ma(lo, "CH8")
        if truoc:
            self.go_ap(lo, i, *truoc)
        if any(q["id"] == i and q["con_lai"] for q in self.xem(lo)["cau"]):
            self.go_ap(lo, i, "còn lại là Shop A", x("shop", {"con_lai": True}, shop="Shop A"))
        return lo

    def so(self, lo):
        self.assertEqual([q["id"] for q in self.xem(lo)["cau"] if q["con_lai"]], [])
        self.ghi(lo)
        return {(s, n[-2:]): v[1] // 100 for (s, n, f), v in self.so_kho().items() if f == "gmv"}

    B = {("S2", "14"): 2000, ("S2", "15"): 2001, ("S2", "16"): 2002}
    A = {("S1", "14"): 1000, ("S1", "15"): 1001, ("S1", "16"): 1002}

    def test_thieu_ten_thi_hoi(self):
        """"Sửa cách hiểu" gõ gán shop không nêu tên trong tệp: máy hỏi, có nút từng tên; đáp "Tiệm X" thì chỉ Tiệm X đổi, Shop B giữ đủ 03 ngày."""
        for kieu in KIEU:
            for truoc in TRUOC:
                for goc, cho in THIEU:
                    with self.subTest(kieu=kieu, truoc=truoc and truoc[0], goc=goc):
                        lo = self.san(kieu, truoc)
                        t = self.go_y(lo, goc, [x("shop", cho, shop="Shop A")], phan="p1")
                        self.assertEqual((t["trangthai"], t["hoi"]), ("hoi_lai", HOI))
                        neu = X | {k: v for k, v in cho.items() if k != "con_lai"}
                        t = self.go_y(lo, "Tiệm X", [x("shop", neu, shop="Shop A")], phan="p1", tiep=t["id"])
                        self.assertEqual(t["trangthai"], "cho_ap", (t["hoi"], t["loi_ma"]))
                        self.ap(lo, t)
                        so = self.so(lo)
                        self.assertEqual({k: v for k, v in so.items() if k[0] == "S2"}, self.B)
                        self.assertEqual({k: v for k, v in so.items() if k[0] == "S1"}.items() - self.A.items(), set())
                        self.assertIn(("S1", "14" if "tu" in cho else "15"), so)

    def bo_sua(self, lo, t):
        """Còn câu ở "Sửa cách hiểu" chưa áp dụng: bấm ghi thì từ chối, không số nào vào sổ (QĐ1158); bấm Đóng thì hết chặn."""
        r = self.goi_api(lo, "ghi", {"dau_xem": self.xem(lo)["dau_xem"]})
        self.assertEqual((r.status_code, r.json()["detail"], self.so_kho()), (409, {"loi": "con_cau_hoi"}, {}))
        self.goi_tudo(lo, f"/{t['id']}/bo", {})

    def test_khong_ap_thi_so_giu_nguyen(self):
        """Máy hỏi rồi mà người nạp không đáp: bấm ghi thì từ chối (QĐ1158); bỏ câu gõ thì ghi được, số từng shop như trước câu gõ."""
        for kieu in KIEU:
            with self.subTest(kieu=kieu):
                lo = self.san(kieu, None)
                self.bo_sua(lo, self.go_y(lo, "ngày 14/12 là Shop A", [x("shop", D1, shop="Shop A")], phan="p1"))
                self.assertEqual(self.so(lo), self.A | self.B)

    def test_neu_ten_thi_lay_lai(self):
        """Cả Tiệm X đang chờ, đã bỏ: "Tiệm X là Shop A" thì lấy lại đủ 03 ngày; chỉ ngày 14 đang chờ thì 02 ngày kia đổi, ngày 14 vẫn chờ."""
        for kieu in KIEU:
            for truoc, mong in ((TRUOC[1], self.A), (TRUOC[2], self.A), (CHO, {k: v for k, v in self.A.items() if k[1] != "14"})):
                with self.subTest(kieu=kieu, truoc=truoc[0]):
                    lo = self.san(kieu, truoc)
                    self.go_ap(lo, None, "Tiệm X là Shop A", x("shop", X, shop="Shop A"))
                    self.assertEqual(self.so(lo), mong | self.B)

    def test_mot_shop_khong_hoi(self):
        """Tệp chỉ có Tiệm X: không hỏi thêm."""
        for kieu in KIEU:
            for goc, cho in THIEU:
                with self.subTest(kieu=kieu, goc=goc):
                    lo = self.san(kieu, None, 1)
                    self.go_ap(lo, None, goc, x("shop", cho, shop="Shop A"))
                    self.assertEqual(self.so(lo), self.A)

    def test_mot_shop_dang_cho_het(self):
        """Tệp chỉ có Tiệm X, cả tiệm đang chờ, đã bỏ: gán shop thì lấy lại đủ 03 ngày; chỉ ngày 14 đang chờ thì ngày 14 vẫn chờ."""
        for kieu in KIEU:
            for truoc in (*TRUOC[1:3], ("để chờ hết", x("de_cho", {"con_lai": True})), CHO, BO):
                for goc, cho in (*THIEU[:2], ("Tiệm X là Shop A", X)):
                    with self.subTest(kieu=kieu, truoc=truoc[0], goc=goc):
                        lo = self.san(kieu, truoc, 1)
                        self.go_ap(lo, None, goc, x("shop", cho, shop="Shop A"))
                        self.assertEqual(self.so(lo), {k: v for k, v in self.A.items() if k[1] != "14" or truoc not in (CHO, BO)})

    def test_ai_bo_sot_ten(self):
        """Câu gõ có "Tiệm X" mà AI trả thiếu tên: AI được viết lại, lần 02 vẫn thiếu thì máy hỏi, không gán."""
        for kieu in KIEU:
            with self.subTest(kieu=kieu):
                lo = self.san(kieu, None)
                t = self.go_y(lo, "Tiệm X ngày 14/12 là Shop A", [x("shop", D1, shop="Shop A")], phan="p1")
                self.assertEqual((t["trangthai"], t["hoi"]), ("hoi_lai", HOI))

    def test_ai_tu_them_ten(self):
        """Người nạp chỉ gõ "ngày 14/12 là Shop A", AI tự thêm tên shop trong tệp: vẫn hỏi, không gán."""
        for kieu in KIEU:
            for ten in ("Tiệm X", "Shop B"):
                with self.subTest(kieu=kieu, ten=ten):
                    lo = self.san(kieu, None)
                    t = self.go_y(lo, "ngày 14/12 là Shop A", [x("shop", D1 | {"ten": ten}, shop="Shop A")], phan="p1")
                    self.assertEqual((t["trangthai"], t["hoi"]), ("hoi_lai", HOI))

    def test_dap_ca_hai(self):
        """Máy hỏi rồi đáp "cả 2", "cả Tiệm X và Shop B": nhận ngay lượt đáp, không hỏi lại; đáp "Tiệm X" mà AI bỏ sót tên thì không gán cả 02, không hỏi lần 02."""
        ca = (("cả 2", [x("shop", shop="Shop A")], True), ("cả 2", [x("shop", {"ten": n}, shop="Shop A") for n in ("Tiệm X", "Shop B")], True), ("cái đầu", [x("shop", X, shop="Shop A")], True),
              ("cả Tiệm X và Shop B", [x("shop", shop="Shop A")], True), ("Tiệm X", [x("shop", shop="Shop A")], False), ("Tiệm X", [x("shop", {"ten": "Shop B"}, shop="Shop A")], False))
        for kieu in KIEU:
            for dap, ds, nhan in ca:
                with self.subTest(kieu=kieu, dap=dap, ds=ds):
                    lo = self.san(kieu, None)
                    t = self.go_y(lo, "tất cả là Shop A", [x("shop", shop="Shop A")], phan="p1")
                    self.assertEqual((t["trangthai"], t["hoi"]), ("hoi_lai", HOI))
                    t = self.go_y(lo, dap, ds, phan="p1", tiep=t["id"])
                    self.assertEqual((t["trangthai"], t["loi_ma"]), ("cho_ap", None) if nhan else ("loi", "chua_hieu"), t["hoi"])
                    if nhan:
                        self.ap(lo, t)

    def test_dap_khi_co_phan_dang_cho(self):
        """Cả Tiệm X đang chờ, gõ "là Shop A", máy hỏi. Đáp "cả 2" thì cả 02 shop, gồm phần đang chờ; đáp không rõ shop nào thì không gán số của Shop B."""
        hai = {("S1", n): v for (_, n), v in self.A.items()}
        ca = [(d, [x("shop", shop="Shop A")], False) for d in ("Shop A", "là Shop A", "không biết")]
        ca += [("Shop A", [x("shop", {"ten": "Shop B"}, shop="Shop A")], False), ("cả 2", [x("shop", shop="Shop A")], True), ("cả hai shop", [x("shop", {"ten": n}, shop="Shop A") for n in ("Tiệm X", "Shop B")], True)]
        for kieu in KIEU:
            for truoc in TRUOC[1:3]:
                for dap, ds, nhan in ca:
                    with self.subTest(kieu=kieu, truoc=truoc[0], dap=dap, n=len(ds)):
                        lo = self.san(kieu, truoc)
                        t = self.go_y(lo, "là Shop A", [x("shop", shop="Shop A")], phan="p1")
                        self.assertEqual((t["trangthai"], t["hoi"]), ("hoi_lai", HOI))
                        t = self.go_y(lo, dap, ds, phan="p1", tiep=t["id"])
                        self.assertEqual((t["trangthai"], t["loi_ma"]), ("cho_ap", None) if nhan else ("loi", "chua_hieu"), t["hoi"])
                        if nhan:          # 02 shop vào chung Shop A: trùng ngày nên máy hỏi tiếp, đủ 06 dòng
                            self.assertEqual(sum(y["so_dong"] for y in t["thu"] if y["shop"] == "S1"), 2 * len(hai))
                        else:
                            self.bo_sua(lo, t)
                            self.assertEqual({k: v for k, v in self.so(lo).items() if k[0] == "S2"}, self.B)

    def test_dap_khong_chi_ra_shop(self):
        """Đáp không chỉ ra shop nào mà AI tự nêu tên thì không gán; chỉ theo thứ tự, hoặc bằng chữ riêng của tên thì nhận."""
        ten_hoi = ["Tiệm X", "Shop B", tudo.TRONG]
        self.assertEqual([d for d in ("không biết", "shop nào cũng được", "là Shop A", "để sau") if any(tudo.chi_ra(d, y, ten_hoi) for y in ten_hoi)], [])
        self.assertEqual([d for d in ("cả 2", "tất cả", "thứ 2", "shop cuối", "2", "tiem x", "hàng trống", "b") if not any(tudo.chi_ra(d, y, ten_hoi) for y in ten_hoi)], [])
        ca = [(d, "Shop B", False) for d in ("không biết", "không biết shop nào", "để sau", "không biết đâu")]
        ca += [("cái đầu tiên", "Tiệm X", True), ("thứ 2", "Shop B", True), ("B", "Shop B", True)]
        for kieu in KIEU[:2]:
            for dap, ten, nhan in ca:
                with self.subTest(kieu=kieu, dap=dap):
                    lo = self.san(kieu, None)
                    t = self.go_y(lo, "là Shop A", [x("shop", shop="Shop A")], phan="p1")
                    self.assertEqual((t["trangthai"], t["hoi"]), ("hoi_lai", HOI))
                    t = self.go_y(lo, dap, [x("shop", {"ten": ten}, shop="Shop A")], phan="p1", tiep=t["id"])
                    self.assertEqual((t["trangthai"], t["loi_ma"]), ("cho_ap", None) if nhan else ("loi", "chua_hieu"), t["hoi"])

    def test_dap_khong_chi_ra_thi_khong_viet_lai(self):
        """Tiệm X để chờ, gõ "là Shop A", máy hỏi, đáp "không biết", AI không nêu tên: báo chưa hiểu ngay, không bắt AI viết lại để điền tên."""
        for kieu in KIEU:
            with self.subTest(kieu=kieu):
                lo = self.san(kieu, TRUOC[1])
                t = self.go_y(lo, "là Shop A", [x("shop", shop="Shop A")], phan="p1")
                self.assertEqual((t["trangthai"], t["hoi"]), ("hoi_lai", HOI))
                t = self.go(lo, "không biết", tt(x("shop", shop="Shop A")), tt(x("shop", {"ten": "Shop B"}, shop="Shop A")), phan="p1", tiep=t["id"])
                self.assertEqual((t["trangthai"], t["loi_ma"], len(self.goi)), ("loi", "chua_hieu", 1))
                self.bo_sua(lo, t)
                self.assertEqual({k: v for k, v in self.so(lo).items() if k[0] == "S2"}, self.B)

    def test_dap_ten_kem_con_lai(self):
        """"còn lại là Shop A", máy hỏi, đáp "Tiệm X", AI trả cả "còn lại" và tên (sai khuôn) rồi viết lại đúng: nhận, Shop B giữ nguyên."""
        for kieu in KIEU:
            for truoc in TRUOC:
                with self.subTest(kieu=kieu, truoc=truoc and truoc[0]):
                    lo = self.san(kieu, truoc)
                    t = self.go_y(lo, "còn lại là Shop A", [x("shop", {"con_lai": True}, shop="Shop A")], phan="p1")
                    self.assertEqual((t["trangthai"], t["hoi"]), ("hoi_lai", HOI))
                    t = self.go(lo, "Tiệm X", *(tt(x("shop", c, shop="Shop A")) for c in (X | {"con_lai": True}, X)), phan="p1", tiep=t["id"])
                    self.assertEqual(t["trangthai"], "cho_ap", (t["hoi"], t["loi_ma"]))
                    self.ap(lo, t)
                    self.assertEqual(self.so(lo), self.B | {k: v for k, v in self.A.items() if truoc not in (CHO, BO) or k[1] != "14"})

    def test_hang_trong_ten_shop(self):
        """Tệp có hàng trống tên shop và Shop B: "là Shop A" thì hỏi, không gán số của Shop B."""
        k = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2,
             "cot": [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}, {"cot": "B", "truong": "shop", "kieu": "chu"}, {"cot": "C", "truong": "gmv", "kieu": "tien"}]}
        lo = self.doc_ct(["Ngày;Shop;GMV (RM)", f"{NGAY[0]};;1000", f"{NGAY[1]};Shop B;2001"], [k], "a.csv", False)[0]
        t = self.go_y(lo, "là Shop A", [x("shop", shop="Shop A")], phan="p1")
        self.assertEqual((t["trangthai"], t["hoi"]), ("hoi_lai", {"cau": "Câu này nói về 01 hàng trống tên shop hay “Shop B”?", "goi_y": ["Hàng trống tên shop", "Shop B"]}))      # QĐ1053
        t = self.go_y(lo, "Hàng trống tên shop", [x("dien_trong", truong="shop", shop="Shop A")], phan="p1", tiep=t["id"])
        self.assertEqual(t["trangthai"], "cho_ap", (t["hoi"], t["loi_ma"]))
        self.ap(lo, t)
        self.assertEqual(self.so(lo), {("S1", "14"): 1000, ("S2", "15"): 2001})

    def test_neu_hang(self):
        """Nêu số hàng: các hàng đó có 02 shop thì hỏi; đúng 01 shop thì nhận."""
        for kieu in KIEU:
            with self.subTest(kieu=kieu):
                lo = self.san(kieu, None)
                t = self.go_y(lo, "hàng 3 tới 5 là Shop A", [x("shop", {"hang": [[3, 5]]}, shop="Shop A")], phan="p1")
                self.assertEqual((t["trangthai"], t["hoi"]["cau"], sorted(t["hoi"]["goi_y"])), ("hoi_lai", "Câu này nói về “{}” hay “{}”?".format(*t["hoi"]["goi_y"]), ["Shop B", "Tiệm X"]))
                t = self.go_y(lo, "Tiệm X", [x("shop", X | {"hang": [[3, 5]]}, shop="Shop A")], phan="p1", tiep=t["id"])
                self.assertEqual(t["trangthai"], "cho_ap", (t["hoi"], t["loi_ma"]))
                self.ap(lo, t)
                self.assertEqual(self.so(lo), self.A | self.B)
                if kieu != "ngang":          # hàng 2 chỉ có Tiệm X
                    lo = self.san(kieu, None)
                    self.go_ap(lo, None, "hàng 2 là Shop A", x("shop", {"hang": [[2, 2]]}, shop="Shop A"))
                    self.assertEqual(self.so(lo), self.A | self.B)

    def test_hai_y_trong_mot_cau(self):
        """"Tiệm X là Shop A, còn lại là Shop B": mỗi ý 01 tên, không hỏi."""
        for kieu in KIEU:
            with self.subTest(kieu=kieu):
                lo = self.san(kieu, None)
                t = self.go_y(lo, "Tiệm X là Shop A, còn lại là Shop B", [x("shop", X, shop="Shop A"), x("shop", {"con_lai": True}, shop="Shop B")], phan="p1")
                self.assertEqual(t["trangthai"], "cho_ap", (t["hoi"], t["loi_ma"]))
                self.ap(lo, t)
                self.assertEqual(self.so(lo), self.A | self.B)

    def test_ten_nam_trong_ten_dai(self):
        """"Tiệm X 2" không phải đã nêu "Tiệm X"; nêu cả hai thì nhận đủ hai; không kể dấu, hoa thường."""
        ten = ["Tiệm X", "Tiệm X 2"]
        self.assertEqual([tudo.neu_ten(c, ten) for c in ("tiem x 2 là Shop A", "Tiệm X là Shop A", "cả Tiệm X và tiệm x 2", "cả 2")], [["Tiệm X 2"], ["Tiệm X"], ten, []])

    def test_chu_cau_hoi(self):
        self.assertEqual(tudo.hoi_shop(["A", "B", "C"]), {"cau": "Câu này nói về “A”, “B” hay “C”?", "goi_y": ["A", "B", "C"]})
        self.assertEqual(tudo.hoi_shop([*"ABCDEF"]), {"cau": "Câu này nói về “A”, “B”, “C”, “D” hay 02 shop khác?", "goi_y": [*"ABCD"]})      # QĐ1053

    def test_chu_cau_hoi_dung_anh_duyet(self):
        """QĐ1053: 04 trường hợp, đúng từng chữ và đúng nút."""
        ten = ["Tiệm X", "Shop B", "Shop C", "Shop D", "Shop E", "Shop F"]
        for ds, cau, nut in ((ten[:2], "Câu này nói về “Tiệm X” hay “Shop B”?", ten[:2]), (ten[:3], "Câu này nói về “Tiệm X”, “Shop B” hay “Shop C”?", ten[:3]),
                             (ten, "Câu này nói về “Tiệm X”, “Shop B”, “Shop C”, “Shop D” hay 02 shop khác?", ten[:4]),
                             ([tudo.TRONG, "Shop B"], "Câu này nói về 01 hàng trống tên shop hay “Shop B”?", ["Hàng trống tên shop", "Shop B"])):
            self.assertEqual(tudo.hoi_shop(ds, 1), {"cau": cau, "goi_y": nut})

    def test_dem_hang_trong(self):
        """Số hàng trống là số hàng trong tệp: bảng ngang 01 hàng có nhiều ngày vẫn là 01 hàng."""
        ngay = {"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}
        k = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2, "cot": [ngay, {"cot": "B", "truong": "shop", "kieu": "chu"}, {"cot": "C", "truong": "gmv", "kieu": "tien"}]}
        lo = self.doc_ct(["Ngày;Shop;GMV (RM)", f"{NGAY[0]};;1000", f"{NGAY[1]};;1001", f"{NGAY[2]};Shop B;2001"], [k], "a.csv", False)[0]
        t = self.go_y(lo, "là Shop A", [x("shop", shop="Shop A")], phan="p1")
        self.assertEqual(t["hoi"]["cau"], "Câu này nói về 02 hàng trống tên shop hay “Shop B”?")
        d = lambda h, n, ten: {"trang": T, "hang": h, "nhom": n, "ten": ten, "ngay": n, "hoi": True}
        ds = [d(2, n, None) for n in NGAY[:3]] + [d(3, n, "Shop B") for n in NGAY[:3]]
        kq = tudo._Kiem("là Shop A", [], {"chon": None, "phan": [T], "dong": ds})
        with self.assertRaises(tudo._Hoi) as e:
            kq._mot_shop({}, {}, "Shop A")
        self.assertEqual((e.exception.ten, e.exception.trong), ([tudo.TRONG, "Shop B"], 1))
