"""Các ca còn lại của Cổng nạp 0.12.9 M4: cột toàn số 0, tệp mới trống số đang có, tổng 02 loại tiền (QĐ50, QĐ921, QĐ931, QĐ935, QĐ995). Số bịa, tên giả, AI giả, 0 mạng."""
from unittest import mock

from kiemthu.ban0129.test_t129m4_bangy import NGAY, T, doc_
from kiemthu.ban0129.test_t129m4_phamvi import HAI, N2, NGHIN_DU, NenPhamVi
from maychu.hethong import doctep


class KiemCotKhong(NenPhamVi):
    """Cột tiền toàn số 0: đủ hay theo nghìn đều là 0, không có gì để hỏi (QĐ935 điểm 3: có căn cứ thì không hỏi)."""

    def test_bang_doc_tieu_de_ghi_nghin(self):
        for gmv in ("GMV (RM)", "GMV (nghìn RM)"):
            with self.subTest(gmv):
                self.moi()
                _, m = self.cot_nghin(gmv=gmv, so=(3000, 0, 5000, 0))
                self.assertEqual([i[-1] for i in self.hoi(m)], ["C"] if "nghìn" in gmv else [])

    def test_mot_shop_toan_khong(self):
        """Shop B toàn số 0, Shop A đã nhớ theo nghìn: tệp sau không hỏi riêng Shop B."""
        lo, m = self.cot_nghin()
        self.ap(lo, self.go_y(lo, HAI, NGHIN_DU, cau=self.cau_cot(m, "E")))
        self.ghi(lo)
        _, m = self.cot_nghin(N2, so=(3000, 2, 5000, 0), ten="b.csv")
        self.assertEqual((self.hoi(m), self.so(m, "huyhoan")), ([], {"S1": 600_000, "S2": 0}))

    def test_tep_sau_doi_tieu_de_huy_khong(self):
        lo, m = self.cot_nghin(gmv="GMV (RM)", huy="Giá trị hủy (RM)", so=(20, 2, 22, 2))
        self.ap(lo, self.go_y(lo, "số ghi theo nghìn", [doc_(he_so=1000)], phan="p1"))
        self.ghi(lo)
        _, m = self.cot_nghin(N2, gmv="GMV (RM)", huy="Tiền hủy (RM)", so=(20, 0, 22, 0), ten="b.csv")
        self.assertEqual([i for i in self.hoi(m) if i.endswith(":E")], [])

    def test_bang_ngang_va_bang_nhan(self):
        lap = {"cot_dau": "B", "cot_cuoi": "E", "buoc": 2, "tieu_de": [{"truong": "shop", "hang": 1, "kieu": "chu"}], "cot": [{"lech": 0, "truong": "gmv", "kieu": "tien"}, {"lech": 1, "truong": "giatri_huy", "kieu": "tien"}]}
        k = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1, 2], "hang_dau": 3, "cot": [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}], "nhom_lap": lap}
        _, m = self.doc_ct([";Shop A;;Shop B;", "Ngày;GMV (RM);Hủy (nghìn RM);GMV (RM);Hủy (nghìn RM)", *(f"{n};3000;0;5000;4" for n in NGAY)], [k], "a.csv", False)
        self.assertEqual([i[-1] for i in self.hoi(m)], ["E"])
        self.moi()
        k = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2, "cot": [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}, {"cot": "B", "truong": "shop", "kieu": "chu"}],
             "truong_theo_nhan": {"cot_nhan": "C", "cot_gia_tri": "D", "nhan": [{"nhan": "GMV (RM)", "truong": "gmv", "kieu": "tien"}, {"nhan": "Hủy (nghìn RM)", "truong": "giatri_huy", "kieu": "tien"}]}}
        _, m = self.doc_ct(["Ngày;Shop;Chỉ số;Giá trị", *(f"{n};Shop A;{t};{v}" for n in NGAY for t, v in (("GMV (RM)", 3000), ("Hủy (nghìn RM)", 0)))], [k], "a.csv", False)
        self.assertEqual((self.hoi(m), self.so(m), self.so(m, "huyhoan")), ([], {"S1": 900_000}, {"S1": 0}))


class KiemOTrong(NenPhamVi):
    def test_o_gmv_trong_nut_ghi_tong(self):
        """Tệp mới còn hàng 15/12 mà ô GMV trống: 02 nút ghi tổng GMV theo từng cách, đúng số sẽ có trong sổ (QĐ921)."""
        for chon, con in (("bo", 5000), ("giu", 12_000)):
            with self.subTest(chon):
                self.moi()
                self.ghi(self.nap_bang([[NGAY[0], "Shop A", 50, 1, 0], [NGAY[1], "Shop A", 70, 2, 0]]))
                lo = self.nap_bang([[NGAY[0], "Shop A", 50, 1, 0], [NGAY[1], "Shop A", None, 2, 0]], ten="b.csv")
                q, = self.xem(lo)["cau"]
                self.assertEqual({c["ma"]: c["ketqua"] for c in q["chon"]}, {"bo": [{"tien": "MYR", "so": 5000}], "giu": [{"tien": "MYR", "so": 12_000}]})
                m = self.tra(lo, q["id"], chon)
                self.assertEqual(next(x["sau"] for x in m["sosanh"]["tong"] if x["cot"] == "gmv"), con)
                self.ghi(lo)
                self.assertEqual(sum(self.kho("gmv").values()) * 100, con)


class KiemTongHaiTien(NenPhamVi):
    """Tệp có MYR và VND: hàng tổng chỉ so với các dòng cùng loại tiền (QĐ50, QĐ995 điểm 4). Shop A 500 MYR, 10 đơn; Shop B 4.500.000 VND, 15 đơn."""
    A = ((NGAY[0], "Shop A", 300, 4, "MYR"), (NGAY[1], "Shop A", 200, 6, "MYR"))
    B = ((NGAY[0], "Shop B", 2_000_000, 7, "VND"), (NGAY[1], "Shop B", 2_500_000, 8, "VND"))
    DU = [("gmv", "MYR", 50_000, 50_000, False), ("gmv", "VND", 4_500_000, 4_500_000, False), ("so_don", None, 25, 25, False)]

    def setUp(self):
        super().setUp()
        goc = doctep._shop
        p = mock.patch.object(doctep, "_shop", side_effect=lambda t: [s | ({"tien": "VND"} if s["ma"] == "S2" else {}) for s in goc(t)])
        p.start()
        self.addCleanup(p.stop)

    def tep(self, dong, o="A", cot_tien=True, cuoi=None, dinh=None):
        """`o` = cột ghi chữ của hàng tổng; `cuoi` = AI cho bảng dừng ở hàng đó, hàng tổng nằm ngay dưới."""
        k = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2, **({"hang_cuoi": cuoi} if cuoi else {}),
             "cot": [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}, {"cot": "B", "truong": "shop", "kieu": "chu"}, {"cot": "C", "truong": "gmv", "kieu": "tien"},
                     {"cot": "D", "truong": "so_don", "kieu": "so"}, *([{"cot": "E", "truong": "tien_ma", "kieu": "chu"}] if cot_tien else ())],
             "hang_tong": [{"cot": o, "phep": "bat_dau", "gia_tri": ["Tổng"], **({"pham_vi": dinh} if dinh else {})}]}
        ra = ["Ngày;Shop;GMV;Số đơn" + (";Loại tiền" if cot_tien else "")]
        for h in dong:
            if len(h) == 3:                          # (chữ, tiền, số đơn): hàng tổng
                h = ("", *h, "") if o == "B" else (h[0], "", *h[1:], "")
            ra.append(";".join(map(str, h if cot_tien else h[:4])))
        self.lo_nay, m = self.doc_ct(ra, [k], "a.csv", False)
        return m

    def khop(self, m):
        return sorted(((x["cot"], x["tep"]["tien"], x["tinh"]["so"], x["tep"]["so"], x["lech"]) for x in m["khop"] or ()), key=str)

    def lech(self, m):
        return [(b["them"]["truong"], b["them"]["tien"], b["them"]["tep"], b["them"]["tinh"]) for b in m["bao"] if b["ma"] == "lech_tong"]

    def test_ten_bat_dau_bang_tong_chi_khop_so_don(self):
        """Hàng "Tổng kho Mai" có số đơn tình cờ bằng tổng số đơn, tiền không khớp loại nào: vẫn hỏi, không lặng lẽ bỏ."""
        m = self.tep([self.A[0], self.B[0], ("Tổng kho Mai", 900, 11)], o="B", cot_tien=False)
        if ch3 := next((i for i in self.hoi(m) if i.startswith("CH3")), None):
            m = self.goi_api(self.lo_nay, "traloi", {"cau": ch3, "chon": "theo_shop", "them": {"Shop A": "MYR", "Shop B": "VND"}}).json()
        self.assertIn("CH7", {i.partition(":")[0] for i in self.hoi(m)})

    def test_hang_trong_o_tien_van_dem_so_don(self):
        """Hàng trống ô tiền mà cột loại tiền ghi MYR: số đơn của hàng đó thuộc "Tổng MYR", không báo lệch."""
        m = self.tep([*self.A, (NGAY[2], "Shop A", "", 3, "MYR"), ("Tổng MYR", 500, 13), *self.B, ("Tổng VND", 4_500_000, 15)])
        self.assertEqual(self.lech(m), [])

    def test_moi_loai_tien_mot_hang_tong(self):
        cuoi = [*self.A, *self.B, ("Tổng MYR", 500, 10), ("Tổng VND", 4_500_000, 15)]
        nhom = [*self.A, ("Tổng MYR", 500, 10), *self.B, ("Tổng VND", 4_500_000, 15)]
        nhom2 = [*self.A, ("Tổng", 500, 10), *self.B, ("Tổng", 4_500_000, 15)]
        lan = [self.A[0], self.B[0], self.A[1], self.B[1], ("Tổng", 500, 10), ("Tổng", 4_500_000, 15)]          # không ghi loại tiền, số chỉ khớp 01 loại
        for ten, d in (("cuoi", cuoi), ("nhom", nhom), ("nhom2", nhom2), ("lan", lan)):
            for o in "AB":
                for dinh in (None, "toan_khoi"):
                    with self.subTest(ten, o=o, dinh=dinh):
                        self.moi()
                        m = self.tep(d, o, dinh=dinh)
                        self.assertEqual((self.hoi(m), self.lech(m), self.khop(m)), ([], [], self.DU))

    def test_bang_dung_truoc_hang_tong(self):
        m = self.tep([*self.A, *self.B, ("Tổng MYR", 500, 10), ("Tổng VND", 4_500_000, 15)], cuoi=5)
        self.assertEqual((self.hoi(m), self.lech(m), self.khop(m)), ([], [], self.DU))

    def test_sai_mot_tong(self):
        """Báo đúng loại tiền bị lệch, không nêu số cộng lẫn 02 loại."""
        m = self.tep([*self.A, *self.B, ("Tổng MYR", 500, 10), ("Tổng VND", 4_400_000, 15)])
        self.assertEqual((self.hoi(m), self.lech(m)), ([], [("gmv", "VND", "4400000", "4500000")]))
        self.assertEqual(self.khop(m), [self.DU[0], ("gmv", "VND", 4_500_000, 4_400_000, True), self.DU[2]])

    def test_tong_chung_khong_ghi_loai_tien(self):
        for so in (4_500_500, 9_999):
            for o in "AB":
                with self.subTest(so, o=o):
                    self.moi()
                    m = self.tep([*self.A, *self.B, ("Tổng", so, 25)], o)
                    self.assertEqual((self.hoi(m), self.lech(m), self.khop(m)), ([], [], self.DU[2:]))

    def test_thieu_tong_mot_loai(self):
        m = self.tep([*self.A, *self.B, ("Tổng MYR", 500, 10)])
        self.assertEqual((self.hoi(m), self.lech(m), self.khop(m)), ([], [], self.DU[:1]))

    def test_loai_tien_theo_shop_khai(self):
        """Tệp không ghi loại tiền: trả lời theo từng shop xong thì so như thường."""
        m = self.tep([*self.A, *self.B, ("Tổng MYR", 500, 10), ("Tổng VND", 4_500_000, 15)], cot_tien=False)
        q, = (q for q in m["cau"] if q["ma"] == "CH3")
        if not q["traloi"]:
            r = self.goi_api(self.lo_nay, "traloi", {"cau": q["id"], "chon": "theo_shop", "them": {"Shop A": "MYR", "Shop B": "VND"}})
            self.assertEqual(r.status_code, 200, r.text[:300])
            m = r.json()
        self.assertEqual((self.hoi(m), self.lech(m), self.khop(m)), ([], [], self.DU))

    def test_ba_loai_tien(self):
        c = ((NGAY[2], "Shop A", 70, 1, "USD"),)
        m = self.tep([*self.A, *self.B, *c, ("Tổng USD", 70, 1), ("Tổng MYR", 500, 10), ("Tổng VND", 4_500_000, 15)])
        self.assertEqual((self.lech(m), [b for b in m["bao"] if b["ma"] == "lech_tong"]), ([], []))


class KiemNhoDonVi(NenPhamVi):
    """Tệp sau: tên chỉ số đã trả lời đơn vị thì không hỏi lại, đơn vị gõ cho 01 shop thì shop khác phải hỏi (QĐ931, QĐ958)."""
    A, B = ("GMV (nghìn RM)", "Giá trị hủy (RM)"), ("Doanh số (nghìn RM)", "Tiền đơn hủy (RM)")
    SO = (((30, 2), (50, 4)), ((40, 3), (60, 5)))

    def nhan_doi(self, ngay, ten, tep, bo_cuc=True):
        k = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2,
             "cot": [{"cot": "A", "truong": "ngay", "kieu": "ngay", "kieu_ngay": ["yyyy-mm-dd"]}, {"cot": "B", "truong": "shop", "kieu": "chu"}],
             "truong_theo_nhan": {"cot_nhan": "C", "cot_gia_tri": "D", "nhan": [{"nhan": t, "truong": f, "kieu": "tien"} for t, f in zip(ten, ("gmv", "giatri_huy"))]}}
        return self.doc_ct(["Ngày;Shop;Chỉ số;Giá trị", *(f"{n};Shop {s};{t};{self.SO[x][i][j]}" for x, n in enumerate(ngay) for i, s in enumerate("AB") for j, t in enumerate(ten))], [k], tep, bo_cuc)

    def test_doi_ten_chi_so_roi_tro_lai(self):
        N1, N3 = ("2026-12-14", "2026-12-15"), ("2026-12-20", "2026-12-21")
        for cach in ("nut", "go", "goA"):
            with self.subTest(cach):
                self.moi()
                for n, (ngay, ten) in enumerate(((N1, self.A), (("2026-12-17", "2026-12-18"), self.B), (N3, self.A), (("2026-12-22", "2026-12-23"), self.B))):
                    lo, m = self.nhan_doi(ngay, ten, f"{n}.csv")
                    if n > 1:
                        self.assertEqual((n, self.hoi(m)), (n, []))
                    for i in self.hoi(m):
                        m = self.tra(lo, i, 1000) if cach == "nut" else self.ap(lo, self.go_y(lo, "số ghi theo nghìn", [doc_(he_so=1000)], cau=i) if cach == "go" else self.go_y(lo, HAI, NGHIN_DU, cau=i))
                    self.assertEqual((self.hoi(m), self.so(m), self.so(m, "huyhoan")), ([], {"S1": 7_000_000, "S2": 11_000 if cach == "goA" else 11_000_000}, {"S1": 500, "S2": 900}))
                    self.ghi(lo)

    def test_don_vi_go_kem_ten_shop_khong_nhan_shop_moi(self):
        for goc, y, hoi_b in (("Shop A theo nghìn", doc_(he_so=1000) | {"cho": {"ten": "Shop A"}}, True), ("số ghi theo nghìn", doc_(he_so=1000), False)):
            for nho in (True, False):
                with self.subTest(goc, nho=nho):
                    self.moi()
                    tep = lambda ngay, shop, ten: self.nap_bang([[n, s, 3000, 1, 2] for n in ngay for s in shop], e="Giá trị hủy (nghìn RM)", truong_e="giatri_huy", ten=ten, nho=nho)
                    lo = tep(NGAY, ("Shop A",), "a.csv")
                    self.ap(lo, self.go_y(lo, goc, [y], cau=self.cau_cot(self.xem(lo), "E")))
                    self.ghi(lo)
                    lo = tep(N2, ("Shop A", "Shop B"), "b.csv")
                    m = self.xem(lo)
                    self.assertEqual([i[-1] for i in self.hoi(m)], ["E"] if hoi_b else [])
                    if hoi_b:
                        q, = (q for q in m["cau"] if q["id"] in self.hoi(m))
                        self.assertEqual(q["so_dong"], 3, "chỉ hỏi Shop B")
                        m = self.tra(lo, q["id"], 1)
                        self.assertEqual(self.so(m, "huyhoan"), {"S1": 600_000, "S2": 600})
