"""01 luật phạm vi cho mọi câu trả lời (0.12.9 M4; QĐ915, QĐ935, QĐ956, QĐ958): gõ hay bấm chỉ đổi đúng trang, bảng, cột, shop, hàng của câu đang hỏi. Số bịa, tên giả, AI giả, 0 mạng."""
from unittest import mock

from kiemthu.ban0129.test_t129m4_bangy import KIEU, NGAY, doc_, khoang
from kiemthu.ban0129.test_t129m4_haibang import N2, KiemHaiBang as _Nen
from kiemthu.ban0129.test_t129m4_bangy import T
from maychu.hethong import napghi
from maychu.hethong.mohinh import tudo

A, B = {"ten": "Shop A"}, {"ten": "Shop B"}
NGHIN_DU = [doc_(he_so=1000) | {"cho": A}, doc_(he_so=1) | {"cho": B}]
HAI = "Shop A theo nghìn, Shop B số đã đủ"


class NenPhamVi(_Nen):
    def cot_nghin(self, ngay=NGAY, gmv="GMV (RM)", huy="Giá trị hủy (nghìn RM)", ten="a.csv", nho=False, so=(3000, 2, 5000, 4)):
        """Ngày · Shop · GMV · Số đơn · Giá trị hủy: mỗi ngày 01 hàng Shop A, 01 hàng Shop B."""
        ga, ha, gb, hb = so
        lo = self.nap_bang([h for n in ngay for h in ([n, "Shop A", ga, 1, ha], [n, "Shop B", gb, 1, hb])], gmv=gmv, e=huy, truong_e="giatri_huy", ten=ten, nho=nho)
        return lo, self.xem(lo)

    def cau_cot(self, m, cot):
        return next(i for i in self.hoi(m) if i.startswith("CH14") and i.endswith(f":{cot}"))

    def kho(self, f):
        return {(s, n): so // 100 for (s, n, x), (_, so) in self.so_kho().items() if x == f}


class KiemCot(NenPhamVi):
    # ---- 126: đơn vị gõ ở câu của 01 cột chỉ là của cột đó
    def test_go_o_cau_cot_huy_khong_nhan_gmv(self):
        for goc, y in ((HAI, NGHIN_DU), ("Shop A ngày 14 tới 16 theo nghìn, Shop B số đã đủ", [NGHIN_DU[0] | {"cho": A | {"tu": NGAY[0], "den": NGAY[2]}}, NGHIN_DU[1]]),
                       ("hàng 2, 4, 6 theo nghìn, Shop B số đã đủ", [NGHIN_DU[0] | {"cho": {"hang": [[2, 2], [4, 4], [6, 6]]}}, NGHIN_DU[1]])):
            with self.subTest(goc):
                self.moi()
                lo, m = self.cot_nghin()
                r = self.go_y(lo, goc, y, cau=self.cau_cot(m, "E"))
                self.assertEqual({(d["ten"], x["truong"], x["so"]) for d in r["thu"] for x in d["tien"] if x["truong"] in ("gmv", "giatri_huy")},
                                 {("Shop A", "gmv", 900_000), ("Shop A", "giatri_huy", 600_000), ("Shop B", "gmv", 1_500_000), ("Shop B", "giatri_huy", 1200)})
                m = self.ap(lo, r)
                self.assertEqual((self.hoi(m), self.so(m), self.so(m, "huyhoan")), ([], {"S1": 900_000, "S2": 1_500_000}, {"S1": 600_000, "S2": 1200}))
                self.ghi(lo)
                self.assertEqual((self.kho("gmv")["S1", NGAY[0]], self.kho("giatri_huy")["S1", NGAY[0]]), (3000, 2000))

    def test_go_o_cau_cot_gmv_khong_nhan_huy(self):
        lo, m = self.cot_nghin(gmv="GMV (nghìn RM)", huy="Giá trị hủy (RM)", so=(3, 200, 5000, 400))
        m = self.ap(lo, self.go_y(lo, HAI, NGHIN_DU, cau=self.cau_cot(m, "C")))
        self.assertEqual((self.hoi(m), self.so(m), self.so(m, "huyhoan")), ([], {"S1": 900_000, "S2": 1_500_000}, {"S1": 60_000, "S2": 120_000}))

    def test_cot_kia_con_hoi_du_dong(self):
        """GMV và giá trị hủy đều ghi nghìn: trả lời ở câu GMV, câu cột hủy vẫn hỏi đủ mọi dòng; mỗi cột 01 câu trả lời riêng, đổi ở cột nào chỉ bỏ ý cột đó."""
        lo, m = self.cot_nghin(gmv="GMV (nghìn RM)")
        gmv, huy = self.cau_cot(m, "C"), self.cau_cot(m, "E")
        m = self.ap(lo, self.go_y(lo, "Shop A số đã đủ, Shop B theo nghìn", [doc_(he_so=1) | {"cho": A}, doc_(he_so=1000) | {"cho": B}], cau=gmv))
        self.assertEqual([(q["id"], q["so_dong"]) for q in m["cau"] if q["id"] in self.hoi(m)], [(huy, 6)])
        m = self.ap(lo, self.go_y(lo, "Shop A theo nghìn, Shop B số đã đủ", NGHIN_DU, cau=huy))
        self.assertEqual((self.hoi(m), self.so(m), self.so(m, "huyhoan")), ([], {"S1": 900_000, "S2": 1_500_000_000}, {"S1": 600_000, "S2": 1200}))

    def test_doi_cau_cot_nao_chi_bo_y_cot_do(self):
        """Gõ riêng Shop A ở cả 02 câu, còn Shop B bấm nút; Đổi ở câu cột hủy: chỉ hỏi lại Shop B ở cột đó, đơn vị đã gõ còn nguyên."""
        lo, m = self.cot_nghin(gmv="GMV (nghìn RM)")
        gmv, huy = self.cau_cot(m, "C"), self.cau_cot(m, "E")
        for i in (gmv, huy):
            m = self.ap(lo, self.go_y(lo, "Shop A theo nghìn", NGHIN_DU[:1], cau=i))
            m = self.tra(lo, i, 1)
        self.assertEqual((self.hoi(m), self.so(m), self.so(m, "huyhoan")), ([], {"S1": 900_000_000, "S2": 1_500_000}, {"S1": 600_000, "S2": 1200}))
        m = self.tra(lo, huy, None)
        self.assertEqual([(q["id"], q["so_dong"]) for q in m["cau"] if q["id"] in self.hoi(m)], [(huy, 3)])
        m = self.tra(lo, huy, 1000)
        self.assertEqual((self.hoi(m), self.so(m), self.so(m, "huyhoan")), ([], {"S1": 900_000_000, "S2": 1_500_000}, {"S1": 600_000, "S2": 1_200_000}))

    def test_tep_ghi_nghin_shop_moi_va_doi_chu(self):
        """Tiêu đề ghi "nghìn", 02 shop đã nhớ khác nhau: shop khác thì hỏi riêng shop đó; tiêu đề tệp sau không còn ghi "nghìn" thì hỏi lại, không tự nhân."""
        lo, m = self.cot_nghin()
        self.ap(lo, self.go_y(lo, HAI, NGHIN_DU, cau=self.cau_cot(m, "E")))
        self.ghi(lo)
        for huy in ("Giá trị hủy (RM)", "Giá trị hủy"):
            lo, m = self.cot_nghin(N2, ten="b.csv", nho=True, huy=huy)
            self.assertEqual([(i[:4], i[-2:]) for i in self.hoi(m)], [("CH14", ":E")])

    def test_tep_sau_nho_rieng_tung_cot(self):
        for bo_cuc in (True, False):
            for doi in (False, True):
                with self.subTest(bo_cuc=bo_cuc, gmv_nghin=doi):
                    self.moi()
                    kw = {"gmv": "GMV (nghìn RM)"} if doi else {}
                    lo, m = self.cot_nghin(**kw)
                    if doi:
                        m = self.tra(lo, self.cau_cot(m, "C"), 1000)
                    self.ap(lo, self.go_y(lo, HAI, NGHIN_DU, cau=self.cau_cot(m, "E")))
                    self.ghi(lo)
                    lo, m = self.cot_nghin(N2, ten="b.csv", nho=bo_cuc, **kw)
                    n = 1000 if doi else 1
                    self.assertEqual((self.hoi(m), self.so(m), self.so(m, "huyhoan")), ([], {"S1": 900_000 * n, "S2": 1_500_000 * n}, {"S1": 600_000, "S2": 1200}))

    def test_sua_cach_hieu_khong_neu_cot_thi_moi_cot(self):
        lo, m = self.cot_nghin(huy="Giá trị hủy (RM)")
        m = self.ap(lo, self.go_y(lo, "Shop A theo nghìn", NGHIN_DU[:1], phan="p1"))
        self.assertEqual((self.hoi(m), self.so(m), self.so(m, "huyhoan")), ([], {"S1": 900_000_000, "S2": 1_500_000}, {"S1": 600_000, "S2": 1200}))

    def test_sua_cach_hieu_neu_ro_cot(self):
        """"Giá trị hủy ghi theo nghìn": chỉ cột đó, mọi shop; thêm tên shop thì chỉ shop đó; bảng ghi tên chỉ số theo hàng thì nêu tên chỉ số."""
        for cho, b in (({"cot": "E"}, 1_200_000), ({"cot": "E"} | A, 1200)):
            with self.subTest(cho):
                self.moi()
                lo, m = self.cot_nghin(huy="Giá trị hủy (RM)")
                m = self.ap(lo, self.go_y(lo, "Giá trị hủy của Shop A ghi theo nghìn", [doc_(he_so=1000) | {"cho": cho}], phan="p1"))
                self.assertEqual((self.hoi(m), self.so(m), self.so(m, "huyhoan")), ([], {"S1": 900_000, "S2": 1_500_000}, {"S1": 600_000, "S2": b}))
        self.moi()
        lo, m = self.nhan(NGAY, "a.csv", False)
        m = self.ap(lo, self.go_y(lo, "Giá trị hủy ghi theo nghìn", [doc_(he_so=1000) | {"cho": {"cot": "Giá trị hủy (RM)"}}], phan="p1"))
        for i in self.hoi(m):
            self.assertTrue(i.endswith(":huy_qua_gmv"), i)
            m = self.tra(lo, i, "dung")
        self.assertEqual((self.hoi(m), self.so(m), self.so(m, "huyhoan")), ([], {"S1": 330_000, "S2": 330_000}, {"S1": 16_500_000, "S2": 16_500_000}))
        self.moi()
        lo, m = self.nhan(NGAY, "a.csv", False)
        r = self.go_y(lo, "cột D ghi theo nghìn", [doc_(he_so=1000) | {"cho": {"cot": "D"}}], phan="p1")
        self.assertEqual((r["loi_ma"], tudo.LY["cot"] in self.goi[1][0]), ("chua_hieu", True))          # cột D chứa mọi chỉ số: phải hỏi là chỉ số nào

    def test_ngang_moi_shop_mot_nhom_cot(self):
        lap = {"cot_dau": "B", "cot_cuoi": "E", "buoc": 2, "tieu_de": [{"truong": "shop", "hang": 1, "kieu": "chu"}], "cot": [{"lech": 0, "truong": "gmv", "kieu": "tien"}, {"lech": 1, "truong": "giatri_huy", "kieu": "tien"}]}
        k = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1, 2], "hang_dau": 3, "cot": [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}], "nhom_lap": lap}
        lo, m = self.doc_ct([";Shop A;;Shop B;", "Ngày;GMV (RM);Hủy (nghìn RM);GMV (RM);Hủy (nghìn RM)", *(f"{n};3000;2;5000;4" for n in NGAY)], [k], "a.csv", False)
        m = self.ap(lo, self.go_y(lo, "Shop A theo nghìn", NGHIN_DU[:1], cau=self.cau_cot(m, "C")))
        self.assertEqual(self.hoi(m), [self.cau_cot(m, "E")])
        m = self.tra(lo, self.cau_cot(m, "E"), 1)
        self.assertEqual((self.hoi(m), self.so(m), self.so(m, "huyhoan")), ([], {"S1": 900_000, "S2": 1_500_000}, {"S1": 600_000, "S2": 1200}))

    def test_nhan_moi_ten_mot_cau(self):
        k = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2,
             "cot": [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}, {"cot": "B", "truong": "shop", "kieu": "chu"}],
             "truong_theo_nhan": {"cot_nhan": "C", "cot_gia_tri": "D", "nhan": [{"nhan": "GMV (RM)", "truong": "gmv", "kieu": "tien"}, {"nhan": "Hủy (nghìn RM)", "truong": "giatri_huy", "kieu": "tien"}]}}
        lo, m = self.doc_ct(["Ngày;Shop;Chỉ số;Giá trị", *(f"{n};{s};{t};{v}" for n in NGAY for s, g, h in (("Shop A", 3000, 2), ("Shop B", 5000, 4)) for t, v in (("GMV (RM)", g), ("Hủy (nghìn RM)", h)))], [k], "a.csv", False)
        m = self.ap(lo, self.go_y(lo, HAI, NGHIN_DU, cau=self.hoi(m)[0]))
        self.assertEqual((self.hoi(m), self.so(m), self.so(m, "huyhoan")), ([], {"S1": 900_000, "S2": 1_500_000}, {"S1": 600_000, "S2": 1200}))

    def test_so_go_kem_don_vi_cot_khac(self):
        """Số gõ kèm ở cột khác không nhân theo đơn vị của cột đang hỏi."""
        lo, m = self.cot_nghin()
        so = {"ma": "so", "cho": khoang(NGAY[0]) | A, "truong": "gmv", "cum": "3500"}
        m = self.ap(lo, self.go_y(lo, "theo nghìn, GMV Shop A ngày 14 là 3500", [doc_(he_so=1000), so], cau=self.cau_cot(m, "E")))
        self.assertEqual((self.hoi(m), self.so(m), self.so(m, "huyhoan")), ([], {"S1": 950_000, "S2": 1_500_000}, {"S1": 600_000, "S2": 1_200_000}))


for _ten in [t for t in dir(_Nen) if t.startswith("test_")]:          # bài của lớp nền đã chạy ở tệp của nó
    setattr(NenPhamVi, _ten, None)
del _Nen


# ---- 02 bảng cạnh nhau trong 01 trang tính, cùng số hàng
def ghep(*bang, trong=1):
    """Các bảng (danh sách hàng) đặt cạnh nhau, cách nhau `trong` cột trống → các dòng csv."""
    rong, cao = [max(len(h) for h in b) for b in bang], max(len(b) for b in bang)
    o = lambda b, i, n: [*(b[i] if i < len(b) else []), *[""] * (n + trong)][:n + trong]
    return [";".join(str(x) for b, n in zip(bang, rong) for x in o(b, i, n)) for i in range(cao)]


class KiemCanhNhau(NenPhamVi):
    def thuong(self, ten, ngay, gmv, don, huy, dau=0, chu_gmv="GMV (RM)", chu_huy="Giá trị hủy (RM)"):
        """Bảng thường Ngày · Shop · GMV · Số đơn · Giá trị hủy → (các hàng, phần của cách tách); `dau` = số hàng trống phía trên."""
        def khoi(c):
            cot = [chr(ord(c) + i) for i in range(5)]
            k = [{"cot": x, "truong": f, "kieu": y} | ({"kieu_ngay": ["yyyy-mm-dd"]} if f == "ngay" else {}) for x, f, y in zip(cot, ("ngay", "shop", "gmv", "so_don", "giatri_huy"), ("ngay", "chu", "tien", "so", "tien"))]
            return {"ten": ten, "sheet": T, "khuon_dich": "chiso_shop_ngay", "cot_dau": cot[0], "cot_cuoi": cot[-1], "hang_tieu_de": [1 + dau], "hang_dau": 2 + dau, "hang_cuoi": 1 + dau + len(ngay), "cot": k}
        return [[]] * dau + [["Ngày", "Shop", chu_gmv, "Số đơn", chu_huy], *([n, ten, g, don, huy] for n, g in zip(ngay, gmv))], khoi

    def chiso(self, ten, ngay, gmv, don, huy, dau=0, chu_gmv="GMV (RM)", chu_huy="Giá trị hủy (RM)"):
        """Bảng ghi tên chỉ số theo hàng: Ngày · Shop · Chỉ số · Giá trị."""
        def khoi(c):
            cot = [chr(ord(c) + i) for i in range(4)]
            return {"ten": ten, "sheet": T, "khuon_dich": "chiso_shop_ngay", "cot_dau": cot[0], "cot_cuoi": cot[-1], "hang_tieu_de": [1 + dau], "hang_dau": 2 + dau, "hang_cuoi": 1 + dau + 3 * len(ngay),
                    "cot": [{"cot": cot[0], "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}, {"cot": cot[1], "truong": "shop", "kieu": "chu"}],
                    "truong_theo_nhan": {"cot_nhan": cot[2], "cot_gia_tri": cot[3], "nhan": [{"nhan": chu_gmv, "truong": "gmv", "kieu": "tien"}, {"nhan": "Số đơn", "truong": "so_don", "kieu": "so"}, {"nhan": chu_huy, "truong": "giatri_huy", "kieu": "tien"}]}}
        return [[]] * dau + [["Ngày", "Shop", "Chỉ số", "Giá trị"], *([n, ten, t, v] for n, g in zip(ngay, gmv) for t, v in ((chu_gmv, g), ("Số đơn", don), (chu_huy, huy)))], khoi

    def canh(self, kieu, ngay=NGAY, a=(1000, 1100, 1200), b=(2000, 2100, 2200), ten="a.csv", bo_cuc=False, dau=(0, 0), **k):
        (ha, ka), (hb, kb) = (getattr(self, x)(s, ngay, g, d, h, y, **k) for x, s, g, d, h, y in zip(kieu, ("Shop A", "Shop B"), (a, b), (5, 8), (10, 20), dau))
        rong = max(len(h) for h in ha)
        return self.doc_ct(ghep(ha, hb), [ka("A"), kb(chr(ord("A") + rong + 1))], ten, bo_cuc)

    CAP = [(kieu, dau) for kieu in (("thuong", "thuong"), ("chiso", "chiso"), ("thuong", "chiso"), ("chiso", "thuong")) for dau in ((0, 0), (0, 2))]          # `dau`: bảng phải lệch hàng

    # ---- 127: để chờ 01 dòng ở bảng này không giữ lại dòng cùng hàng của bảng kia
    def test_o_loi_de_cho_mot_bang(self):
        for kieu, dau in self.CAP:
            with self.subTest(kieu=kieu, dau=dau):
                self.moi()
                for loi in ("a", "b"):
                    with self.subTest(loi=loi):
                        self.moi()
                        gia = {"a": (1000, 1100, 1200), "b": (2000, 2100, 2200)}
                        lo, m = self.canh(kieu, dau=dau, **{**gia, loi: ("#REF!", *gia[loi][1:])})
                        self.assertEqual([i[:4] for i in self.hoi(m)], ["CH12"])
                        m = self.tra(lo, self.hoi(m)[0], "de_cho")
                        self.assertEqual(self.hoi(m), [])
                        self.ghi(lo)
                        ten, kia = ("S1", "S2") if loi == "a" else ("S2", "S1")
                        gmv = self.kho("gmv")
                        self.assertEqual({k: v for k, v in gmv.items() if k[0] == kia}, dict(zip(((kia, n) for n in NGAY), gia["b" if loi == "a" else "a"])))
                        self.assertEqual({k: v for k, v in gmv.items() if k[0] == ten}, {(ten, n): v for n, v in list(zip(NGAY, gia[loi]))[1:]})

    # ---- 128: đơn vị gõ ở bảng này không áp cho bảng kia, tệp sau cũng vậy
    def test_go_don_vi_mot_bang(self):
        for kieu, dau in self.CAP:
            with self.subTest(kieu=kieu, dau=dau):
                self.moi()
                for bo_cuc in (True, False):
                    with self.subTest(bo_cuc=bo_cuc):
                        self.moi()
                        lo, m = self.canh(kieu, dau=dau)
                        self.assertEqual(self.hoi(m), [])
                        r = self.go_y(lo, "số Shop B ghi theo nghìn", [doc_(he_so=1000) | {"cho": B}], phan="p2")
                        m = self.ap(lo, r)
                        dung = ([], {"S1": 330_000, "S2": 630_000_000}, {"S1": 3000, "S2": 6_000_000})
                        self.assertEqual((self.hoi(m), self.so(m), self.so(m, "huyhoan")), dung)
                        self.ghi(lo)
                        lo, m = self.canh(kieu, N2, ten="b.csv", bo_cuc=bo_cuc, dau=dau)
                        self.assertEqual((self.hoi(m), self.so(m), self.so(m, "huyhoan"), bool(self.goi)), (*dung, not bo_cuc))

    def test_go_o_cau_don_vi_bang_trai(self):
        """Tiêu đề 02 bảng đều ghi nghìn: mỗi bảng, mỗi cột 01 câu riêng; gõ ở bảng trái thì câu của bảng phải vẫn hỏi đủ dòng."""
        for kieu, dau in self.CAP:
            with self.subTest(kieu=kieu, dau=dau):
                self.moi()
                lo, m = self.canh(kieu, dau=dau, chu_gmv="GMV (nghìn RM)")
                trai, phai = self.hoi(m)
                m = self.ap(lo, self.go_y(lo, "theo nghìn", [doc_(he_so=1000)], cau=trai))
                self.assertEqual([(q["id"], q["so_dong"]) for q in m["cau"] if q["id"] in self.hoi(m)], [(phai, 3)])
                m = self.tra(lo, phai, 1)
                self.assertEqual((self.hoi(m), self.so(m), self.so(m, "huyhoan")), ([], {"S1": 330_000_000, "S2": 630_000}, {"S1": 3000, "S2": 6000}))

    def test_bo_bang_phai_giu_y_bang_trai(self):
        for kieu, dau in self.CAP:
            with self.subTest(kieu=kieu, dau=dau):
                self.moi()
                lo, m = self.canh(kieu, dau=dau)
                self.ap(lo, self.go_y(lo, "số ghi theo nghìn", [doc_(he_so=1000)], phan="p1"))
                m = self.ap(lo, self.go_y(lo, "bỏ hết phần này", [{"ma": "hang", "cho": {}, "lay": False}], phan="p2"))
                self.assertEqual((self.hoi(m), self.so(m), self.so(m, "huyhoan")), ([], {"S1": 330_000_000}, {"S1": 3_000_000}))
                self.ghi(lo)
                self.assertEqual({s for s, _ in self.kho("gmv")}, {"S1"})

    def test_hang_cung_so_go_o_bang_nao_thi_bang_do(self):
        for kieu, dau in self.CAP:
            with self.subTest(kieu=kieu, dau=dau):
                self.moi()
                lo, m = self.canh(kieu, dau=dau)
                m = self.ap(lo, self.go_y(lo, "bỏ ngày 14", [{"ma": "hang", "cho": khoang(NGAY[0]), "lay": False}], phan="p1"))
                self.assertEqual((self.hoi(m), self.so(m)), ([], {"S1": 230_000, "S2": 630_000}))

    # ---- 165: câu gõ về bảng này chỉ đối chiếu với cột, hàng, đơn vị của bảng này (QĐ915)
    def test_go_nghia_cot_hai_loai_bang(self):
        """Bảng hóa đơn nằm bên trái bảng số liệu shop: nghĩa cột gõ cho bảng số liệu theo loại của chính bảng đó, không theo bảng đầu tiên của trang tính (KT-0129-165)."""
        hd = {"ten": "Hóa đơn", "sheet": T, "khuon_dich": "hoadon_quangcao", "cot_dau": "A", "cot_cuoi": "E", "hang_tieu_de": [1], "hang_dau": 2, "hang_cuoi": 4,
              "cot": [{"cot": "A", "truong": "so_hoadon", "kieu": "ma"}, {"cot": "B", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}, {"cot": "C", "truong": "tien_co_thue", "kieu": "tien"}]}
        trai = [["Số hóa đơn", "Ngày", "Tiền (RM)", "", ""], *([f"HD{i}", n, 300 + i, "", ""] for i, n in enumerate(NGAY))]
        phai, k = self.thuong("Shop A", NGAY, (1000, 1100, 1200), 5, 10)
        lo, m = self.doc_ct(ghep(trai, phai), [hd, k("G")], "hd.csv", False)
        self.assertEqual(self.hoi(m), [])
        r = self.go_y(lo, "cột K là giá trị hoàn", [{"ma": "nghia_cot", "cho": {}, "cot": "K", "truong": "giatri_hoan"}], phan="p2")
        self.assertEqual(r["trangthai"], "cho_ap", r)
        self.ap(lo, r)
        self.ghi(lo)
        self.assertEqual((self.kho("giatri_hoan"), self.kho("giatri_huy")), ({("S1", n): 10 for n in NGAY}, {}))

    def test_go_nghia_cot_mot_bang(self):
        """02 bảng đều có đủ các cột: đổi nghĩa 01 cột của bảng phải, cột cùng tên của bảng trái không bị coi là trùng."""
        for dau in ((0, 0), (0, 2)):
            for phan in ("p1,p2", "p2"):
                with self.subTest(dau=dau, phan=phan):
                    self.moi()
                    lo, m = self.canh(("thuong", "thuong"), dau=dau)
                    r = self.go_y(lo, "cột K là giá trị hoàn", [{"ma": "nghia_cot", "cho": {}, "cot": "K", "truong": "giatri_hoan"}], phan=phan)
                    m = self.ap(lo, r)
                    self.assertEqual((self.hoi(m), self.so(m)), ([], {"S1": 330_000, "S2": 630_000}))
                    self.ghi(lo)
                    self.assertEqual((self.kho("giatri_huy"), self.kho("giatri_hoan")), ({("S1", n): 10 for n in NGAY}, {("S2", n): 20 for n in NGAY}))

    def test_go_nghia_cot_trung_trong_mot_bang(self):
        """01 bảng không lấy 01 số từ 02 cột: vẫn hỏi lại."""
        lo, _ = self.canh(("thuong", "thuong"))
        for phan, truong in (("p2", "gmv"), ("p1", "giatri_hoan")):          # trùng nghĩa trong bảng; cột của bảng khác, ngoài phần đang sửa
            r = self.go_y(lo, "cột K là số đó", [{"ma": "nghia_cot", "cho": {}, "cot": "K", "truong": truong}], phan=phan)
            self.assertEqual((r["trangthai"], r["hieu"]), ("loi", None))

    def test_go_hang_o_cau_mot_bang(self):
        """Câu chỉ hỏi bảng trái: "bỏ hàng 3, còn lại đúng" chỉ nói hàng 3 của bảng trái."""
        for dau in ((0, 0), (0, 2)):
            with self.subTest(dau=dau):
                self.moi()
                lo, m = self.canh(("thuong", "thuong"), dau=dau, a=("1.100", "1.200", "1.300"))
                i, = self.hoi(m)
                r = self.go_y(lo, "bỏ hàng 3, còn lại dấu chấm là hàng nghìn", [{"ma": "hang", "cho": {"hang": [[3, 3]]}, "lay": False}, doc_(kieu_so="chau_au")], cau=i)
                m = self.ap(lo, r)
                self.assertEqual((self.hoi(m), self.so(m)), ([], {"S1": 240_000, "S2": 630_000}))

    def test_go_so_theo_don_vi_cua_bang(self):
        """Bảng phải ghi nghìn, bảng trái ghi đủ: số gõ thay ở bảng trái theo đơn vị bảng trái."""
        lo, m = self.canh(("thuong", "thuong"))
        self.ap(lo, self.go_y(lo, "số ghi theo nghìn", [doc_(he_so=1000)], phan="p2"))
        r = self.go_y(lo, "hàng 2 GMV là 500", [{"ma": "so", "cho": {"hang": [[2, 2]]}, "truong": "gmv", "cum": "500"}], phan="p1")
        m = self.ap(lo, r)
        self.assertEqual(self.so(m), {"S1": 280_000, "S2": 630_000_000})

    def test_o_loi_lech_dong_so_lieu(self):
        """Trái: tên chỉ số theo hàng, phải: bảng thường có ô GMV ngày hai là chữ; để chờ thì các dòng khác, số khác cùng dòng không mất."""
        lo, m = self.canh(("chiso", "thuong"), a=(1000, 1000, 1000), b=(2000, "abc", 2000))
        m = self.tra(lo, self.hoi(m)[0], "de_cho")
        self.assertEqual((self.hoi(m), self.so(m)), ([], {"S1": 300_000, "S2": 400_000}))
        self.ghi(lo)
        self.assertEqual(self.kho("so_don"), {("S1", n): 5 for n in NGAY} | {("S2", n): 8 for n in NGAY})


# ---- để chờ 01 cột, 01 ô lỗi: chỉ số đó nằm lại, số khác cùng dòng vẫn ghi (QĐ956)
class KiemDeCho(NenPhamVi):
    def nut(self, m, i):
        q = next(q for q in m["cau"] if q["id"] == i)
        return q["con_ro"], "de_cho" in [c["ma"] for c in q["chon"]]

    def test_cot_don_vi_de_cho_bam_va_go(self):
        for go in (False, True):
            with self.subTest(go=go):
                self.moi()
                lo, m = self.cot_nghin()
                i = self.cau_cot(m, "E")
                self.assertEqual(self.nut(m, i), (True, True))
                m = self.ap(lo, self.go_y(lo, "để chờ, chưa rõ", [{"ma": "de_cho", "cho": {}}], cau=i)) if go else self.tra(lo, i, "de_cho")
                self.assertEqual((self.hoi(m), self.so(m), self.so(m, "huyhoan")), ([], {"S1": 900_000, "S2": 1_500_000}, {"S1": None, "S2": None}))
                cho = [(b["them"]["cau"], b["them"]["so_dong"], b["them"]["cot"]) for b in m["bao"] if b["ma"] == "cot_cho"]
                self.assertEqual((cho, [b for b in m["bao"] if b["ma"] == "cho"]), ([(i, 6, "E")], []))
                self.ghi(lo)
                self.assertEqual((len(self.kho("gmv")), len(self.kho("so_don")), self.kho("giatri_huy")), (6, 6, {}))

    def test_o_loi_de_cho_so_khac_van_ghi(self):
        for hang_, giu, mat in (((1000, "#REF!"), "gmv", "so_don"), (("#REF!", 5), "so_don", "gmv")):
            with self.subTest(mat=mat):
                self.moi()
                lo = self.nap_bang([(NGAY[0], "Shop A", *hang_), (NGAY[1], "Shop A", 1100, 6)])
                m = self.xem(lo)
                self.assertEqual([i[:4] for i in self.hoi(m)], ["CH12"])
                self.assertEqual(self.nut(m, self.hoi(m)[0]), (True, True))
                m = self.tra(lo, self.hoi(m)[0], "de_cho")
                self.assertEqual(self.hoi(m), [])
                self.ghi(lo)
                self.assertEqual(({n for _, n in self.kho(giu)}, {n for _, n in self.kho(mat)}), ({*NGAY[:2]}, {NGAY[1]}))

    def test_o_loi_o_tep_sau_giu_so_cu(self):
        lo = self.nap_bang([(NGAY[0], "Shop A", 1000, 5), (NGAY[1], "Shop A", 1100, 6)])
        self.ghi(lo)
        lo = self.nap_bang([(NGAY[0], "Shop A", 1050, "#REF!"), (NGAY[1], "Shop A", 1100, 7)], ten="b.csv")
        self.tra(lo, self.hoi(self.xem(lo))[0], "de_cho")
        self.ghi(lo)
        self.assertEqual((self.kho("gmv"), self.kho("so_don")), ({("S1", NGAY[0]): 1050, ("S1", NGAY[1]): 1100}, {("S1", NGAY[0]): 5, ("S1", NGAY[1]): 7}))

    def test_dong_chi_co_o_loi_thi_cho_ca_dong(self):
        lo = self.nap_bang([(NGAY[0], "Shop A", "#REF!", ""), (NGAY[1], "Shop A", 1100, 6)])
        m = self.tra(lo, self.hoi(self.xem(lo))[0], "de_cho")
        self.assertEqual((self.hoi(m), [b["so"] for b in m["bao"] if b["ma"] == "cho"], self.so(m)), ([], [1], {"S1": 110_000}))

    def test_cot_nghin_bang_ten_chi_so_theo_hang(self):
        lo, m = KiemCanhNhau.canh(self, ("chiso", "chiso"), chu_huy="Giá trị hủy (nghìn RM)")
        for i in self.hoi(m):
            m = self.tra(lo, i, "de_cho")
        self.assertEqual((self.hoi(m), self.so(m), self.so(m, "huyhoan")), ([], {"S1": 330_000, "S2": 630_000}, {"S1": None, "S2": None}))

    thuong, chiso = KiemCanhNhau.thuong, KiemCanhNhau.chiso


# ---- loại tiền: trả lời cho hàng ghi 01 loại tiền không đổi hàng ghi loại khác (QĐ935)
class KiemLoaiTien(NenPhamVi):
    def nhieu_tien(self, tien, ten="a.csv", nho=False, ngay=NGAY):
        """Mỗi hàng 01 ngày của Shop A (khai MYR), cột cuối ghi loại tiền; None = ô trống."""
        with mock.patch.dict(KIEU, {"tien_ma": "chu"}):
            return self.nap_bang([(n, "Shop A", g, 5, "", t) for (n, g), t in zip(zip(ngay, (900_000, 30, 200)), tien)], gmv="GMV", e="Hủy", them=[("Loại tiền", "tien_ma")], ten=ten, nho=nho)

    def tien_kho(self):
        return {n[-2:]: (t, so // 100 if t != "VND" else so) for (_, n, f), (t, so) in self.so_kho().items() if f == "gmv"}

    def test_hai_loai_tien_khac_khai_hai_cau(self):
        lo = self.nhieu_tien(("VND", "USD", "MYR"))
        m = self.xem(lo)
        self.assertEqual({(q["id"], q["so_dong"], q["dulieu"]["ghi"]) for q in m["cau"] if q["id"] in self.hoi(m)}, {("CH3::S1:VND", 1, "VND"), ("CH3::S1:USD", 1, "USD")})
        m = self.tra(lo, "CH3::S1:VND", "VND")
        self.assertEqual(self.hoi(m), ["CH3::S1:USD"])
        m = self.tra(lo, "CH3::S1:USD", "USD")
        self.assertEqual(self.hoi(m), [])
        self.ghi(lo)
        self.assertEqual(self.tien_kho(), {"14": ("VND", 900_000), "15": ("USD", 30), "16": ("MYR", 200)})
        lo = self.nhieu_tien(("VND", "USD", "MYR"), "b.csv", True, N2)
        self.assertEqual(self.hoi(self.xem(lo)), [])

    def test_hang_khong_ghi_tien_tra_loi_rieng(self):
        lo = self.nhieu_tien((None, "USD", "MYR"))
        m = self.xem(lo)
        for _ in range(3):
            for i in self.hoi(m)[:1]:
                m = self.tra(lo, i, "USD" if i.startswith("CH3::") else "VND")
        self.assertEqual(self.hoi(m), [])
        self.ghi(lo)
        self.assertEqual(self.tien_kho(), {"14": ("VND", 900_000), "15": ("USD", 30), "16": ("MYR", 200)})


# ---- không dòng nào rơi mất im lặng (QĐ956, QĐ990)
class KiemNamLa(NenPhamVi):
    def test_nam_ngoai_2000_2099_phai_hoi(self):
        for la in ("1926-12-15", "1999-12-15", "2126-12-15", "15/12/1926"):
            with self.subTest(la=la):
                self.moi()
                lo = self.nap_bang([(NGAY[0], "Shop A", 1000, 5), (la, "Shop A", 1100, 6), (NGAY[2], "Shop A", 1200, 7)])
                m = self.xem(lo)
                self.assertEqual([i[:4] for i in self.hoi(m)], ["CH12"])
                m = self.tra(lo, self.hoi(m)[0], "de_cho")
                self.assertEqual((self.hoi(m), [b["so"] for b in m["bao"] if b["ma"] == "cho"]), ([], [1]))
                self.ghi(lo)
                self.assertEqual(self.kho("gmv"), {("S1", NGAY[0]): 1000, ("S1", NGAY[2]): 1200})

    def test_ca_tep_nam_la(self):
        lo = self.nap_bang([(f"1926-12-{n}", "Shop A", 1000, 5) for n in (14, 15)])
        m = self.tra(lo, self.hoi(self.xem(lo))[0], "de_cho")
        self.assertEqual((self.hoi(m), self.kho("gmv")), ([], {}))
        self.ghi(lo, ma=409)

    def test_go_ngay_la(self):
        lo = self.nap_bang([(NGAY[0], "Shop A", 1000, 5), ("", "Shop A", 1100, 6)])
        m = self.xem(lo)
        r = self.go_y(lo, "ngày 15/12/1926", [{"ma": "dien_trong", "cho": {}, "truong": "ngay", "ngay": "1926-12-15"}], cau=self.hoi(m)[0])
        self.assertEqual((r["trangthai"], r["loi_ma"]), ("loi", "chua_hieu"))

    def test_hang_tep_lap_mot_lan(self):
        """Ghi nhiều dòng: danh sách hàng của tệp chỉ dựng 01 lần cho mỗi việc, không dựng lại theo từng dòng."""
        lo = self.nap_bang([(NGAY[0], "Shop A", 1000, 5), (NGAY[1], "Shop A", 1100, 6), (NGAY[2], "Shop A", 1200, 7)])
        self.xem(lo)
        with mock.patch.object(napghi, "_hang_tep", wraps=napghi._hang_tep) as g:
            self.ghi(lo)
        self.assertLessEqual(g.call_count, 2)
        self.assertEqual(len(self.kho("gmv")), 3)


# ---- thẻ tính thử nêu đủ mọi shop, mọi cột có số bị đổi (QĐ935, QĐ958)
class KiemTheThu(NenPhamVi):
    def the(self, m, r):
        """So thẻ với kết quả thật: shop nào có GMV hay giá trị hủy đổi sau khi áp thì phải có trên thẻ, đúng số sẽ ghi."""
        truoc = {f: self.so(m, f) for f in ("gmv", "huyhoan")}
        tren = {(d["ten"], x["truong"]): x["so"] for d in r["thu"] for x in d["tien"] if d["ghi_vao"] == "chiso_shop"}
        return truoc, tren

    def kiem_the(self, lo, m, goc, y, **k):
        r = self.go_y(lo, goc, y, **k)
        self.assertEqual(r["trangthai"], "cho_ap", r["hoi"])
        truoc, tren = self.the(m, r)
        m = self.ap(lo, r)
        doi = 0
        for f, cot in (("gmv", "gmv"), ("huyhoan", "giatri_huy")):
            sau = self.so(m, f)
            for s, ten in (("S1", "Shop A"), ("S2", "Shop B")):
                if sau[s] != truoc[f][s]:
                    doi += 1
                    self.assertEqual(tren.get((ten, cot)), sau[s], (ten, cot))
        return m, doi, r

    def test_sua_cach_hieu(self):
        for goc, y in (("Giá trị hủy ghi theo nghìn", [doc_(he_so=1000) | {"cho": {"cot": "E"}}]), ("Shop A theo nghìn", NGHIN_DU[:1])):
            with self.subTest(goc):
                self.moi()
                lo, m = self.cot_nghin(huy="Giá trị hủy (RM)")
                _, doi, _ = self.kiem_the(lo, m, goc, y, phan="p1")
                self.assertEqual(doi, 2)


# ---- tệp lẫn nhiều loại tiền: mỗi loại so với mức thường ngày của chính nó (QĐ990)
class KiemCoTungTien(NenPhamVi):
    def tep(self, hang, ten):
        with mock.patch.dict(KIEU, {"tien_ma": "chu"}):
            lo = self.nap_bang([(n, "Shop A", g, d, "", t) for n, g, d, t in hang], gmv="GMV", e="Hủy", them=[("Loại tiền", "tien_ma")], ten=ten)
        m = self.xem(lo)
        for i in [i for i in self.hoi(m) if i.startswith("CH3")]:
            m = self.tra(lo, i, i.rpartition(":")[2])
        return lo, m

    def test_lan_hai_loai_tien(self):
        for don in ("", 5):
            with self.subTest(don=don):
                self.moi()
                lo, m = self.tep([(f"2026-11-{n:02}", 5000, don, "USD") for n in range(1, 21)] + [(f"2026-11-{n}", 4000, don, "MYR") for n in range(21, 28)], "a.csv")
                self.assertEqual(self.hoi(m), [])
                self.ghi(lo)
                lo, m = self.tep([(NGAY[0], 5, don, "USD"), (NGAY[1], 5, don, "USD"), (NGAY[2], 4000, don, "MYR")], "b.csv")
                self.assertEqual([(q["id"], q["so_dong"]) for q in m["cau"] if q["id"] in self.hoi(m)], [("CH11::S1@USD:co", 2)])
                x, = next(q for q in m["cau"] if q["ma"] == "CH11")["dulieu"]["cot_lech"]
                self.assertEqual((x["tep"]["tien"], x["thuong"]["tien"], x["lan"], x["cao"], x["so_dong"]), ("USD", "USD", 1000, False, 2))
                m = self.tra(lo, "CH11::S1@USD:co", "chon_lai")
                self.assertEqual({(q["id"], q["so_dong"]) for q in m["cau"] if q["id"].endswith(":lai")}, {("CH3::S1@USD:lai", 2), ("CH14::S1@USD:lai", 2)})
                m = self.tra(lo, "CH3::S1@USD:lai", "USD")
                m = self.tra(lo, "CH14::S1@USD:lai", 1000)
                self.assertEqual(self.hoi(m), [])
                self.ghi(lo)
                self.assertEqual({n: x for (_, n, f), x in self.so_kho().items() if f == "gmv" and n in NGAY}, {NGAY[0]: ("USD", 500_000), NGAY[1]: ("USD", 500_000), NGAY[2]: ("MYR", 400_000)})

    def test_hai_loai_cung_nho_moi_loai_mot_cau(self):
        lo, _ = self.tep([(f"2026-11-{n:02}", 5000, "", "USD") for n in range(1, 21)] + [(f"2026-11-{n}", 4000, "", "MYR") for n in range(21, 28)], "a.csv")
        self.ghi(lo)
        lo, m = self.tep([(NGAY[0], 5, "", "USD"), (NGAY[1], 4, "", "MYR")], "b.csv")
        self.assertEqual(sorted(self.hoi(m)), ["CH11::S1@MYR:co", "CH11::S1@USD:co"])
        self.tra(lo, "CH11::S1@USD:co", "dung")
        self.tra(lo, "CH11::S1@MYR:co", "chon_lai")
        self.tra(lo, "CH3::S1@MYR:lai", "MYR")
        m = self.tra(lo, "CH14::S1@MYR:lai", 1000)
        self.assertEqual(self.hoi(m), [])
        self.ghi(lo)
        self.assertEqual({n: x for (_, n, f), x in self.so_kho().items() if f == "gmv" and n in NGAY}, {NGAY[0]: ("USD", 500), NGAY[1]: ("MYR", 400_000)})

    def test_khong_lech_thi_khong_hoi(self):
        lo, _ = self.tep([(f"2026-11-{n:02}", 5000, "", "USD") for n in range(1, 21)] + [(f"2026-11-{n}", 200, "", "MYR") for n in range(21, 28)], "a.csv")
        self.ghi(lo)
        _, m = self.tep([(NGAY[0], 5100, "", "USD"), (NGAY[1], 210, "", "MYR"), (NGAY[2], 9_000_000, "", "VND")], "b.csv")
        self.assertEqual(self.hoi(m), [])
