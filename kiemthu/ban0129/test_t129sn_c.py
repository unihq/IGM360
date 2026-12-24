"""T129-S04, T129-S05 (QĐ915, QĐ1014, QĐ1021): gõ lại sau khi bấm Đổi, Đổi câu gõ cho nhiều hàng, bỏ câu gõ cũ khi đã gõ số ở câu hỏi. Số bịa, tên giả, AI giả, 0 mạng."""
from kiemthu.ban0129.test_t129m4_bangy import NenBang, T, doc_
from kiemthu.ban0129.test_t129m4_haibang import KiemHaiBang as _Nen
from kiemthu.ban0129.test_t129tdc_thu import hang, x

NGAY = [f"2026-12-{n}" for n in (14, 15, 16, 17)]


class Nen(NenBang):
    doc_ct = _Nen.doc_ct

    def cau_ma(self, m, ma):
        return next(q for q in m["cau"] if q["ma"] == ma)

    def so_(self, *truong):
        return {(s, n[-2:], f): v[1] for (s, n, f), v in self.so_kho().items() if f in truong and v[1] is not None}


class KiemDoiNhieuHang(Nen):
    """KT-0129-180, KT-0129-172: hàng chỉ có ý để chờ thì để chờ là câu trả lời của hàng đó, bấm Đổi là mở lại đủ hàng."""

    def test_doi_mo_lai_du_hang(self):
        """Gõ "hàng 2 số đơn là 47, hàng 4 để chờ", ghi, Đổi: câu hỏi lại cả 02 hàng, sổ giữ số cũ tới khi ghi; gõ hàng 4 là 55 thì sổ nhận."""
        for da_ghi in (True, False):
            with self.subTest(da_ghi=da_ghi):
                self.doCleanups(); self.setUp()
                a = self.nap_bang([[NGAY[0], "Shop A", 1000, "abc", 10], [NGAY[1], "Shop A", 1100, 50, 10], [NGAY[2], "Shop A", 1200, "xyz", 10], [NGAY[3], "Shop A", 1300, 52, 10]])
                i, = self.hoi(self.xem(a))
                m = self.ap(a, self.go_y(a, "hàng 2 số đơn là 47, hàng 4 để chờ", [x("so", hang(2), truong="so_don", cum="47"), x("de_cho", hang(4))], cau=i))
                self.assertEqual(self.hoi(m), [])
                cu = {("S1", "14", "so_don"): 4700, ("S1", "15", "so_don"): 5000, ("S1", "17", "so_don"): 5200}
                if da_ghi:
                    self.ghi(a)
                    self.assertEqual(self.so_("so_don"), cu)
                m = self.tra(a, i, None)
                self.assertEqual((self.hoi(m), self.cau_ma(m, "CH12")["so_dong"], self.cau_ma(m, "CH12")["con_lai"], len(m["da_go"])), ([i], 2, 2, 0))
                if da_ghi:
                    self.assertEqual(self.so_("so_don"), cu, "chưa bấm ghi thì sổ giữ nguyên")
                self.ap(a, self.go_y(a, "hàng 4 số đơn là 55", [x("so", hang(4), truong="so_don", cum="55")], cau=i))
                self.ap(a, self.go_y(a, "hàng 2 số đơn là 48", [x("so", hang(2), truong="so_don", cum="48")], cau=i))
                self.ghi(a, ghi_lai=True) if da_ghi else self.ghi(a)
                self.assertEqual(self.so_("so_don"), cu | {("S1", "14", "so_don"): 4800, ("S1", "16", "so_don"): 5500})

    def _ten_la(self):
        kh = {"ten": "chính", "sheet": T, "khuon_dich": "chiso_shop_ngay", "hang_tieu_de": [1], "hang_dau": 2, "cot": [{"cot": c, "truong": f, "kieu": k} for c, f, k in (("A", "tuan", "chu"), ("B", "shop", "chu"), ("C", "gmv", "tien"), ("D", "so_don", "so"))]}
        return self.doc_ct(["Tuần;Shop;GMV (RM);Số đơn", "2026-W48;Shop A;100;5", "2026-W49;Shop La;110;5", "2026-W50;Shop La;120;5"], [kh], "a.csv", False)

    def test_go_lai_dung_cau_sau_khi_doi(self):
        """Câu tên shop, đã ghi: gõ, áp dụng, Đổi, gõ lại đúng câu đó thì nhận như lần đầu, sổ như cũ; đổi sang câu khác cũng nhận."""
        for goc, ds in (("hàng 3 để chờ, hàng 4 là Shop B", [x("de_cho", hang(3)), x("shop", hang(4), shop="Shop B")]),
                        ("bỏ hàng 3, hàng 4 là Shop B", [x("hang", hang(3), lay=False), x("shop", hang(4), shop="Shop B")]),
                        ("hàng 3 để chờ, còn lại là Shop B", [x("de_cho", hang(3)), x("shop", {"con_lai": True}, shop="Shop B")]),
                        ("là Shop B, hàng 3 để chờ", [x("shop", shop="Shop B"), x("de_cho", hang(3))])):
            with self.subTest(goc):
                self.doCleanups(); self.setUp()
                a, m = self._ten_la()
                i, = self.hoi(m)
                self.ap(a, self.go_y(a, goc, ds, cau=i))
                self.ghi(a)
                so = self.so_("gmv")
                self.assertEqual(so, {("S1", "48", "gmv"): 10000, ("S2", "50", "gmv"): 12000})
                for _ in range(2):
                    self.assertEqual(self.hoi(self.tra(a, i, None)), [i])
                    t = self.go_y(a, goc, ds, cau=i)
                    self.assertEqual((t["trangthai"], t["loi_ma"]), ("cho_ap", None))
                    self.assertEqual(self.hoi(self.ap(a, t)), [])
                self.ghi(a, ghi_lai=True)
                self.assertEqual(self.so_("gmv"), so)
                self.tra(a, i, None)
                self.assertEqual(self.hoi(self.ap(a, self.go_y(a, "hàng 3 là Shop A, hàng 4 là Shop B", [x("shop", hang(3), shop="Shop A"), x("shop", hang(4), shop="Shop B")], cau=i))), [])
                self.ghi(a, ghi_lai=True)
                self.assertEqual(self.so_("gmv"), so | {("S1", "49", "gmv"): 11000})

    def test_hai_y_trai_nhau_van_hoi(self):
        """02 ý trái nhau ở cùng hàng, cùng cột: vẫn hỏi lại, trước và sau khi bấm Đổi."""
        a, m = self._ten_la()
        i, = self.hoi(m)
        for lan in range(2):
            for goc, ds in (("hàng 3 là Shop A, hàng 3 là Shop B", [x("shop", hang(3), shop="Shop A"), x("shop", hang(3), shop="Shop B")]),
                            ("hàng 3 để chờ, hàng 3 là Shop B", [x("de_cho", hang(3)), x("shop", hang(3), shop="Shop B")]),
                            ("cả cột theo nghìn, cả cột theo triệu", [doc_(he_so=1000), doc_(he_so=1000000)])):
                with self.subTest(goc, lan=lan):
                    t = self.go_y(a, goc, ds, cau=i)
                    self.assertEqual((t["trangthai"], t["loi_ma"]), ("loi", "chua_hieu"))
                    self.goi_tudo(a, f"/{t['id']}/bo")
            self.ap(a, self.go_y(a, "hàng 3 để chờ, còn lại là Shop B", [x("de_cho", hang(3)), x("shop", {"con_lai": True}, shop="Shop B")], cau=i))
            self.tra(a, i, None)


class KiemBoCauGiuSo(Nen):
    """KT-0129-188: bỏ câu nào chỉ gỡ ý của câu đó; số đã gõ là của ô, chỉ mất khi bỏ đúng câu đã gõ số đó."""

    def _dung(self):
        a = self.nap_bang([(n, "Shop A", 100, 100) for n in NGAY[:3]], gmv="Tiền bán (RM)")
        so, cot = self.go_y(a, "GMV hàng 2 là 90", [x("so", hang(2), truong="gmv", cum="90")], phan="p1"), None
        self.ap(a, so)
        cot = self.go_y(a, "cột C là đơn hủy", [x("nghia_cot", {}, cot="C", truong="don_huy")], phan="p1")
        i, = self.hoi(self.ap(a, cot))
        return a, so, cot, i

    def bo(self, a, t):
        r = self.goi_tudo(a, f"/{t['id']}/bo")
        self.assertEqual(r.status_code, 200, r.text[:300])
        return r.json()

    def test_bo_cau_so_cu(self):
        """Gõ "90 đơn hủy" tại câu rồi bỏ câu "GMV hàng 2 là 90": 90 đơn hủy còn trên màn và vào sổ; bỏ chính câu "90 đơn hủy" thì về số trong tệp."""
        for bo_ca in (False, True):
            with self.subTest(bo_ca=bo_ca):
                self.doCleanups(); self.setUp()
                a, so, _, i = self._dung()
                moi = self.go_y(a, "hàng 2 là 90 đơn hủy", [x("so", hang(2), truong="don_huy", cum="90")], cau=i)
                self.assertEqual(self.hoi(self.ap(a, moi)), [])
                m = self.bo(a, so)
                self.assertEqual((self.hoi(m), len(m["da_go"])), ([], 2), "câu đã gõ số còn chỗ để xem, để bỏ riêng")
                if bo_ca:
                    self.assertEqual(self.hoi(self.bo(a, moi)), [])
                self.ghi(a)
                self.assertEqual(self.so_("don_huy", "gmv"), {("S1", "14", "don_huy"): 10000 if bo_ca else 9000, ("S1", "15", "don_huy"): 10000, ("S1", "16", "don_huy"): 10000})

    def test_bo_cau_so_cu_giu_hang_da_bo(self):
        """Trả lời "hàng 2 là 90 đơn hủy, bỏ hàng 3" (hoặc "hàng 3 để chờ") rồi bỏ câu gõ GMV cũ: hàng 3 vẫn bỏ, vẫn chờ, không lặng lẽ vào sổ."""
        for goc, y in (("bỏ hàng 3", x("hang", hang(3), lay=False)), ("hàng 3 để chờ", x("de_cho", hang(3)))):
            with self.subTest(goc):
                self.doCleanups(); self.setUp()
                self._bo_giu_hang(goc, y)

    def _bo_giu_hang(self, goc, y):
        a = self.nap_bang([(n, "Shop A", 100, 100) for n in NGAY[:3]], gmv="Tiền bán (RM)")
        cu = self.go_y(a, "GMV hàng 2 là 90, hàng 3 là 80", [x("so", hang(2), truong="gmv", cum="90"), x("so", hang(3), truong="gmv", cum="80")], phan="p1")
        self.ap(a, cu)
        i, = self.hoi(self.ap(a, self.go_y(a, "cột C là đơn hủy", [x("nghia_cot", {}, cot="C", truong="don_huy")], phan="p1")))
        self.ap(a, self.go_y(a, "hàng 2 là 90 đơn hủy, " + goc, [x("so", hang(2), truong="don_huy", cum="90"), y], cau=i))
        m = self.bo(a, cu)
        self.assertEqual((self.hoi(m), [c["so_dong"] for c in m["cho"]]), ([], [1] if y["ma"] == "de_cho" else []))
        self.ghi(a)
        self.assertEqual(self.so_("don_huy", "gmv"), {("S1", "14", "don_huy"): 9000, ("S1", "16", "don_huy"): 10000})

    def test_bo_cau_nghia_cot(self):
        """Gõ "90 đơn hủy" rồi bỏ câu "cột C là đơn hủy": số 90 còn, máy hỏi lại số đó, không lặng lẽ bỏ hay ghi."""
        a, _, cot, i = self._dung()
        self.ap(a, self.go_y(a, "hàng 2 là 90 đơn hủy", [x("so", hang(2), truong="don_huy", cum="90")], cau=i))
        m = self.bo(a, cot)
        q, = [q for q in m["cau"] if q["id"] in self.hoi(m)]
        self.assertEqual((q["ma"], q["ly"], m["duoc_ghi"]), ("CH12", "cot_khac", False))

    def test_bo_cau_gmv_con_gia_tri_huy(self):
        """Cột nay là giá trị hủy, gõ 70 tại câu, bỏ câu GMV cũ: sổ là 70; bỏ nốt câu gõ 70 thì về số trong tệp."""
        for bo_ca in (False, True):
            with self.subTest(bo_ca=bo_ca):
                self.doCleanups(); self.setUp()
                a = self.nap_bang([(n, "Shop A", 100, 100) for n in NGAY[:3]], gmv="Tiền bán (RM)")
                cu = self.go_y(a, "GMV hàng 2 là 90", [x("so", hang(2), truong="gmv", cum="90")], phan="p1")
                self.ap(a, cu)
                i, = self.hoi(self.ap(a, self.go_y(a, "cột C là giá trị hủy", [x("nghia_cot", {}, cot="C", truong="giatri_huy")], phan="p1")))
                moi = self.go_y(a, "giá trị hủy hàng 2 là 70", [x("so", hang(2), truong="giatri_huy", cum="70")], cau=i)
                self.assertEqual(self.hoi(self.ap(a, moi)), [])
                self.assertEqual(self.hoi(self.bo(a, cu)), [])
                if bo_ca:
                    self.assertEqual(self.hoi(self.bo(a, moi)), [])
                self.ghi(a)
                self.assertEqual(self.so_("giatri_huy", "gmv"), {("S1", "14", "giatri_huy"): 10000 if bo_ca else 7000, ("S1", "15", "giatri_huy"): 10000, ("S1", "16", "giatri_huy"): 10000})

    def test_nut_theo_cau_bo(self):
        """Số do nút lập từ câu gõ cũ: bỏ câu cũ thì số đó cũng hết, về số trong tệp."""
        a, so, _, i = self._dung()
        self.assertEqual(self.hoi(self.tra(a, i, "go_doi")), [])
        self.assertEqual(self.hoi(self.bo(a, so)), [])
        self.ghi(a)
        self.assertEqual(self.so_("don_huy"), {("S1", n, "don_huy"): 10000 for n in ("14", "15", "16")})


del _Nen, NenBang
