"""T129-M4 (KT-0129-84, 85, 86; QĐ915, QĐ933, QĐ935): 01 câu gõ nói nhiều ý. Số bịa, tên giả, 0 mạng.

Chốt: mọi ý đã gõ được giữ tới khi chính người nạp đổi; nói theo thứ tự nào cũng ra cùng kết quả; bảng thử áp đủ các ý; ý chưa vào được thì hỏi lại;
gõ khác chữ trong tệp thì theo người nạp, có báo, và chỉ cho tệp này."""
import itertools
from unittest import mock

from kiemthu.ban0129.test_t129h3_chepso import khoi
from kiemthu.ban0129.test_t129m4_traloikhac import NenMan
from kiemthu.ban0129.test_t129tdc_thu import NenThu, ngay, x
from kiemthu.ban0129.test_t129tdd_caugo import tt
from maychu.hethong import xemso
from maychu.hethong.mohinh import tudogop

RM = ["Ngày", "Shop", "GMV (RM)", "Số đơn"]
A, USD, NGHIN = x("shop", shop="Shop A"), x("cach_doc", tien="USD"), x("cach_doc", he_so=1000)


def la(*gmv, ten="Shop La", tu=15):
    return [[f"2026-12-{tu + i:02d}", ten, g, 2] for i, g in enumerate(gmv)]


class NenY(NenThu):
    def gmv(self, ra):
        return [(y["tien"], y["so"]) for y in ra["tong"]["tien"] if y["truong"] == "gmv"]

    def so_(self, m):
        return {y["ten"]: (y["gmv"]["tien"], y["gmv"]["so"]) for y in m["theo_shop"]}


class KiemTienDonVi(NenY):
    def test_shop_va_nghin(self):
        self.mo([RM, *la(1250, 1300, 1400)])
        ra = self.go("CH8", "Shop A, theo nghìn", A, NGHIN)
        self.assertEqual((self.gmv(ra), ra["con_lai"]), ([("MYR", 395000000)], 0))
        m = self.nhan(ra)
        self.assertEqual((m["cau"], self.so_(m)), ([], {"Shop A": ("MYR", 395000000)}))

    def test_shop_va_tien_khac_tep(self):
        self.mo([RM, *la(100, 200, 300)])
        ra = self.go("CH8", "Shop A, tiền USD", A, USD)
        self.assertEqual((self.gmv(ra), ra["khac_tep"]), ([("USD", 60000)], [{"tien": "USD", "tep": "MYR", "ten": "Shop A", "so_dong": 3}]))
        m = self.nhan(ra)
        self.assertEqual((m["cau"], self.so_(m)), ([], {"Shop A": ("USD", 60000)}), "không hỏi lại loại tiền của shop")
        self.assertEqual([(b["so"], b["them"]["tep"], b["them"]["tien"]) for b in m["bao"] if b["ma"] == "tien_khac_tep"], [(3, "MYR", "USD")])

    def test_chi_cho_shop_dang_hoi(self):
        """Tệp 02 shop, chỉ nói shop đầu: shop kia giữ loại tiền, đơn vị của tệp."""
        self.mo([RM, *la(100, 200), *la(7, 8, ten="Shop B")])
        m = self.nhan(self.go("CH8", "Shop A, tiền USD, theo nghìn", A, USD, NGHIN))
        self.assertEqual((m["cau"], self.so_(m)), ([], {"Shop A": ("USD", 30000000), "Shop B": ("MYR", 1500)}))

    def test_doi_shop_bang_nut_con_don_vi(self):
        """Câu trả lời của 01 ý đổi thì ý khác gõ cùng câu còn nguyên."""
        self.mo([RM, *la(100, 200)])
        self.nhan(self.go("CH8", "Shop A, tiền USD, theo nghìn", A, USD, NGHIN))
        self.r = self.tinh(self.r["traloi"] | {"CH8::Shop La": {"chon": "S2", "them": None, "dau": self.r["xong"]["CH8::Shop La"]["dau"]}})
        self.assertEqual((self.man()["cau"], self.so_(self.man())), ([], {"Shop B": ("USD", 30000000)}))

    def test_khong_noi_shop(self):
        """Chỉ nói loại tiền, đơn vị ở câu hỏi tên shop: nhận 02 ý đó, câu tên shop còn hỏi."""
        self.mo([RM, *la(100, 200)])
        ra = self.go("CH8", "tiền USD, theo nghìn", USD, NGHIN)
        self.assertEqual((ra["hoi"], self.gmv(ra), ra["con_lai"]), (None, [("USD", 30000000)], 2))
        m = self.nhan(ra)
        self.assertEqual([(q["ma"], q["traloi"]) for q in m["cau"]], [("CH8", None)])
        self.assertFalse(m["duoc_ghi"])
        self.assertEqual(self.so_(self.bam("CH8", "S1")), {"Shop A": ("USD", 30000000)})

    def test_so_go_theo_don_vi_cung_cau(self):
        self.mo([RM, *la(100, 200)])
        so = x("so", ngay(15), truong="gmv", cum="s2")
        self.assertEqual(self.go("CH8", "Shop A, theo nghìn, gmv ngày 15 là 150", A, NGHIN, so)["hoi"]["ma"], "so", "150 hay 150 nghìn: chưa rõ thì hỏi")
        m = self.nhan(self.go("CH8", "Shop A, theo nghìn, gmv ngày 15 là 150 nghìn", A, NGHIN, so))
        self.assertEqual(self.so_(m), {"Shop A": ("MYR", 35000000)})

    def test_hang_tong_nhan_theo(self):
        """Hàng tổng của toàn dòng nhân như nhau thì vẫn khớp, không báo lệch."""
        self.mo([RM, *la(100, 200), ["Tổng", None, 300, 4]], khoi(hang_tong=[{"cot": "A", "phep": "bat_dau", "gia_tri": ["Tổng"]}]))
        m = self.nhan(self.go("CH8", "Shop A, theo nghìn", A, NGHIN))
        self.assertEqual([(k["cot"], k["tinh"]["so"], k["tep"]["so"], k["lech"]) for k in m["khop"] if k["cot"] == "gmv"], [("gmv", 30000000, 30000000, False)])
        self.assertEqual([b["ma"] for b in m["bao"] if b["ma"] == "lech_tong"], [])


class KiemBoCho(NenY):
    BO, CHO = x("hang", ngay(16), lay=False), x("de_cho", ngay(16))

    def test_bo_cho_khong_theo_thu_tu(self):
        """Đều là Shop A, USD, bỏ (để chờ) ngày 16: 06 thứ tự gõ ra cùng 01 kết quả."""
        for dau, so_cho in ((self.BO, 0), (self.CHO, 1)):
            for ds in itertools.permutations((A, USD, dau)):
                with self.subTest([y["ma"] for y in ds]):
                    self.mo([RM, *la(100, 330, 200)])
                    ra = self.go("CH8", "đều là Shop A, tiền USD, trừ ngày 16", *ds)
                    self.assertEqual([y["ghi_vao"] for y in ra["thu"]], ["chiso_shop", "de_cho" if so_cho else "bo"], "dòng không ghi vẫn hiện ở bảng thử")
                    m = self.nhan(ra)
                    self.assertEqual((m["cau"], m["duoc_ghi"], self.so_(m)), ([], True, {"Shop A": ("USD", 30000)}))

    def test_go_cau_sau_giu_dau_bo(self):
        """Bỏ ngày 16 rồi mới gõ câu khác nói chung: dòng vẫn bỏ. Lấy lại thì đủ các ý đã nói."""
        y = lambda stt, r, **v: {"stt": stt, "ap": [{"dong": [["T", None, [[r, r]]]], "viec": v}]}
        k = ("T", 3, None)
        bo = [y(1, 3, shop=["S1", "A"], tien="USD"), y(2, 3, lay=False)]
        for sau in ({"tien": "MYR"}, {"he_so": 1000}, {"ky": "tuan_dau"}):
            self.assertIs(tudogop.gop([*bo, y(3, 3, **sau)])[k]["lay"], False, sau)
        self.assertEqual(tudogop.gop([*bo, y(3, 3, lay=True)])[k], {"shop": ["S1", "A"], "tien": "USD", "lay": True})
        self.assertEqual(tudogop.gop([*bo, y(3, 3, shop=["S2", "B"])])[k], {"shop": ["S2", "B"], "tien": "USD"})

    def test_con_lai_roi_lay_lai(self):
        """AI tách thành "bỏ ngày 16, còn lại là Shop A": ngày 16 vẫn là Shop A khi lấy lại."""
        lay = self.mo([RM, *la(100, 330, 200)]) and self.go("CH8", "đều là Shop A, bỏ ngày 16", x("shop", {"con_lai": True}, shop="Shop A"), self.BO)
        self.assertEqual(([h["so_dong"] for h in lay["hieu"]], [(y["ghi_vao"], y["so_dong"]) for y in lay["thu"]]), ([2, 1], [("chiso_shop", 2), ("bo", 1)]))
        td = self.nhan(lay) and self.r["traloi"]["CH8::Shop La"]["td"]
        v = tudogop.gop([*td, {"stt": 9, "ap": [{"dong": [["T", None, [[3, 3]]]], "viec": {"lay": True}}]}])
        self.assertEqual(v["T", 3, None], {"shop": ["S1", "Shop A"], "lay": True})

    def test_bo_phu_het_y_kia_thi_hoi(self):
        self.mo([RM, *la(100, 330, 200)])
        for bo in (self.BO, self.CHO):
            self.assertEqual(self.go("CH8", "ngày 16 là Shop A, ngày 16 bỏ", x("shop", ngay(16), shop="Shop A"), bo)["hoi"]["ma"], "dong")


class KiemDuong(NenMan):
    """Đi hết đường API: xem thử → áp dụng → ghi → tệp sau."""
    def test_tien_go_chi_cho_tep_nay(self):
        """Tệp ghi RM, gõ USD: ghi theo USD, màn báo rõ; tệp sau cùng bố cục vẫn theo chữ trong tệp."""
        lo = self.nap_doc((1, "Tiệm X", 10, 1), (2, "Tiệm X", 20, 1))
        t = self.go(lo, "đều là Shop A, tiền USD", tt(A, USD))
        self.assertEqual((t["trangthai"], t["khac_tep"]), ("cho_ap", [{"tien": "USD", "tep": "MYR", "ten": "Shop A", "so_dong": 2}]))
        cau = "02 hàng của Shop A trong tệp ghi MYR: lấy USD theo câu trả lời."      # QĐ991
        self.man_(self.xem(lo), (cau,))
        self.man_(self.ap(lo, t), (cau,))
        self.ghi(lo)
        self.assertEqual([(y["shop"], y["gmv"]["tien"], y["gmv"]["so"]) for y in self.xem(lo)["theo_shop"]], [("S1", "USD", 3000)])
        lo = self.nap_doc((3, "Tiệm X", 30, 1), ten="b.csv", bocuc_cu=True)
        m = self.xem(lo)
        self.assertEqual([(y["shop"], y["gmv"]["tien"]) for y in m["theo_shop"]], [("S1", "MYR")], "tệp sau có ghi loại tiền thì theo chữ trong tệp")
        self.assertEqual([b["ma"] for b in m["bao"] if b["ma"] == "tien_khac_tep"], [])

    def test_don_vi_da_go_tep_sau_hoi_lai(self):
        """Gõ "theo nghìn" mà tệp không ghi chữ nào: tệp sau cùng bố cục phải hỏi, không lặng lẽ ghi số chưa nhân."""
        lo = self.nap_doc((1, "Tiệm X", 10, 1), (2, "Tiệm X", 20, 1))
        self.ap(lo, self.go(lo, "đều là Shop A, số ghi theo nghìn", tt(A, NGHIN)))
        self.ghi(lo)
        self.assertEqual(self.so("gmv"), {("S1", 1, "gmv"): 1000000, ("S1", 2, "gmv"): 2000000})
        lo = self.nap_doc((3, "Tiệm X", 30, 1), ten="b.csv", bocuc_cu=True)
        m = self.xem(lo)
        self.assertTrue([q for q in m["cau"] if q["ma"] == "CH14"] or m["theo_shop"][0]["gmv"]["so"] == 3000000, [q["ma"] for q in m["cau"]])

    def test_don_vi_cua_mot_shop_tep_sau_van_hoi(self):
        """Chỉ 01 trong 02 shop được gõ theo nghìn: tệp sau cùng bố cục phải hỏi đơn vị, không lặng lẽ ghi 30 thay vì 30.000."""
        lo = self.nap_doc((1, "Shop A", 10, 1), (1, "Shop B", 20, 1))
        m = self.ap(lo, self.go(lo, "Shop A theo nghìn", tt(NGHIN | {"cho": {"ten": "Shop A"}}), phan="p1"))
        self.assertEqual({y["ten"]: y["gmv"]["so"] for y in m["theo_shop"]}, {"Shop A": 1000000, "Shop B": 2000})
        self.assertEqual([(b["so"], b["them"]["he_so"]) for b in m["bao"] if b["ma"] == "don_vi_go"], [(1, 1000)])
        self.ghi(lo)
        lo = self.nap_doc((2, "Shop A", 30, 1), (2, "Shop B", 40, 1), ten="b.csv", bocuc_cu=True)
        self.assertEqual([q["ma"] for q in self.xem(lo)["cau"]], ["CH14"])

    def test_bao_don_vi_da_go(self):
        """KT-0129-90: số đang nhân theo câu đã gõ thì màn có 01 dòng báo, cả khi câu tên shop đã đổi."""
        lo = self.nap_doc((1, "Tiệm X", 41, 1), (2, "Tiệm X", 42, 1), (3, "Tiệm X", 43, 1))
        self.assertEqual([b for b in self.xem(lo)["bao"] if b["ma"] == "don_vi_go"], [])
        self.ap(lo, self.go(lo, "đều là Shop A, số ghi theo nghìn", tt(A, NGHIN)))
        for m, s in ((self.xem(lo), "Shop A"), (self.tra(lo, "CH8::Tiệm X", "S2"), "Shop B")):
            self.assertEqual([(b["so"], b["them"]["he_so"]) for b in m["bao"] if b["ma"] == "don_vi_go"], [(3, 1000)])
            self.man_(m, (f"03 hàng của {s} tính theo nghìn như câu trả lời: 41 trong tệp = 41.000.",))      # QĐ991

    def test_treo_khong_tinh_vao_so(self):
        tl = {"a": {"chon": "S1", "treo": True}, "b": {"chon": "S2"}}
        self.assertEqual(xemso.dang_dung(tl), {"b": {"chon": "S2"}})


class KiemDoi(NenMan):
    """Bấm Đổi, chọn lại nút ở 01 câu chỉ đổi ý của câu đó; ý khác gõ cùng câu còn nguyên."""
    CAU = "CH8::Tiệm X"
    SO = x("so", ngay(1), truong="so_don", cum="s2")

    def _ap(self, goc, *ds):
        lo = self.nap_doc((1, "Tiệm X", 10, 3), (2, "Tiệm X", 20, 3))
        self.ap(lo, self.go(lo, goc, tt(*ds)))
        return lo

    def kq(self, lo):
        self.ghi(lo)
        return {(n, f): v for f in ("gmv", "so_don", "don_huy") for (_, n, _), v in self.so(f).items()}

    def test_doi_roi_chon_lai(self):
        cu = {(1, "gmv"): 1000, (2, "gmv"): 2000, (1, "so_don"): 3, (2, "so_don"): 3}
        for ten, goc, y, mong in (
                ("nghĩa cột", "Shop A, cột D là đơn hủy", x("nghia_cot", cot="D", truong="don_huy"), {(1, "gmv"): 1000, (2, "gmv"): 2000, (1, "don_huy"): 3, (2, "don_huy"): 3}),
                ("sửa số", "Shop A, đơn ngày 1 là 9", self.SO, cu | {(1, "so_don"): 9}),
                ("đơn vị", "Shop A, theo nghìn", NGHIN, cu | {(1, "gmv"): 1000000, (2, "gmv"): 2000000}),
                ("bỏ ngày", "Shop A, bỏ ngày 1", x("hang", ngay(1), lay=False), {(2, "gmv"): 2000, (2, "so_don"): 3})):
            for mo_lai in (True, False):
                with self.subTest(ten, mo_lai=mo_lai):
                    self.doCleanups()
                    self.setUp()
                    lo = self._ap(goc, A, y)
                    if mo_lai:
                        self.assertEqual(self.hoi(self.tra(lo, self.CAU, None)), [self.CAU])
                    m = self.tra(lo, self.CAU, "S1")
                    self.assertEqual(self.hoi(m), [])
                    self.assertEqual(len(m["da_go"]), 1, "câu đã gõ còn chỗ để xem, để bỏ riêng")
                    self.assertEqual(self.kq(lo), mong)

    def test_doi_cau_ve_so_con_ky(self):
        """Câu hỏi về số ("có đúng không"), gõ "số đúng, là số cả tuần": Đổi thì chỉ câu đó hỏi lại, số vẫn là số cả tuần."""
        self.nap_ghi(*((f"11-{n}", "Shop A", 100_000 + n, 10) for n in range(20, 31)), *((n, "Shop A", 100_000 + n, 10) for n in range(1, 14)))
        lo = self.nap_doc((14, "Shop A", 100, 10), ten="b.csv")
        q, = self.xem(lo)["cau"]
        self.assertEqual(q["ma"], "CH11")
        m = self.ap(lo, self.go(lo, "số đúng, là số cả tuần", tt({"ma": "chon", "chon": "dung"}, x("cach_doc", ky_dai="tuan_dau")), ma="CH11"))
        self.assertEqual((m["tu"], m["den"]), ("2026-12-14", "2026-12-20"))
        m = self.tra(lo, q["id"], None)
        self.assertEqual((m["tu"], m["den"]), ("2026-12-14", "2026-12-20"))

    def test_doi_ca_tuan(self):
        lo = self.nap_doc(("11-16", "Tiệm X", 10, 3), ("11-23", "Tiệm X", 20, 3))
        self.ap(lo, self.go(lo, "Shop A, mỗi dòng là số cả tuần", tt(A, x("cach_doc", ky_dai="tuan_dau"))))
        self.assertEqual(self.hoi(self.xem(lo)), [])
        self.assertEqual(self.hoi(self.tra(lo, self.CAU, "S1")), [], "không hỏi lại kỳ của số")

    def test_doi_ky_kem_bo_cot(self):
        """Tệp đã ghi số từng ngày, gõ lại "là số cả tuần, cột số đơn không dùng": GMV đổi kỳ, còn số đơn thật sự rời báo cáo, phải nêu đủ."""
        lo = self.nap_doc(("11-16", "Shop A", 100, 1), ("11-23", "Shop A", 200, 2), ("11-30", "Shop A", 301, 3))
        for q in self.xem(lo)["cau"]:
            self.tra(lo, q["id"], "dung")
        self.ghi(lo)
        t = self.go(lo, "là số cả tuần, cột số đơn không dùng", tt(x("cach_doc", ky_dai="tuan_dau"), x("nghia_cot", cot="D", truong="khong_dung")), phan="p1")
        s = self.ap(lo, t)["sosanh"]
        self.assertEqual((s["khong_con"], sorted((y["ngay"], y["cot"]) for y in s["dong"] if y["loai"] == "khong_con")), (3, [("2026-11-16", "so_don"), ("2026-11-23", "so_don"), ("2026-11-30", "so_don")]))
        self.assertEqual([(y["cot"], y["truoc"], y["sau"]) for y in s["tong"]], [("gmv", 60100, 60100), ("so_don", 6, 0)])

    def test_chi_noi_de_cho_thi_doi_la_hoi_lai(self):
        """Câu gõ chỉ là "để chờ", "bỏ hết": đó là câu trả lời của chính câu này, Đổi thì câu hiện lại đủ dòng."""
        for goc, y in (("để chờ", x("de_cho")), ("bỏ hết", x("hang", lay=False))):
            with self.subTest(goc):
                self.doCleanups()
                self.setUp()
                lo = self._ap(goc, y)
                m = self.tra(lo, self.CAU, None)
                self.assertEqual([(q["id"], q["so_dong"]) for q in m["cau"] if not q["traloi"]], [(self.CAU, 2)])
                self.assertTrue(self.tra(lo, self.CAU, "S1")["duoc_ghi"])


class KiemYChuaVao(NenY):
    """Ý đã gõ mà không tới được dòng thì hỏi lại, kể cả khi tệp còn câu hỏi khác; không cho áp dụng."""
    HANG = [RM, ["2026-12-07", "Shop La", 100, 2], ["2026-12-14", "Shop La", 200, 2], ["2026-12-07", "Shop Kia", 300, 2], ["2026-12-14", "Shop Kia", 400, 2]]

    def _hoi(self, goc, *tt_, lam_hong):
        """`lam_hong` = ý bị bỏ mất giữa đường; câu tên shop còn lại vẫn hỏi."""
        that = tudogop.cua_may
        self.mo(self.HANG)
        with mock.patch.object(tudogop, "cua_may", lambda tl: {k: {y: v for y, v in viec.items() if not y.startswith(lam_hong)} for k, viec in that(tl).items()}):
            return self.go("CH8", goc, *tt_)["hoi"]

    def test_mat_y_thi_hoi(self):
        for ten, y, goc, hong, ma in (
                ("tên shop", NGHIN, "Shop La là Shop A, theo nghìn", "shop", "shop"),
                ("bỏ hàng", x("hang", ngay(7), lay=False), "Shop La là Shop A, bỏ ngày 7", "lay", "dong"),
                ("để chờ", x("de_cho", ngay(7)), "Shop La là Shop A, ngày 7 để chờ", "cho", "dong"),
                ("đơn vị", NGHIN, "Shop La là Shop A, theo nghìn", "he_so", "dong"),
                ("loại tiền", USD, "Shop La là Shop A, tiền USD", "tien", "dong"),
                ("số gõ", x("so", ngay(14), truong="so_don", cum="s2"), "Shop La là Shop A, đơn ngày 14 là 9", "so:", "so"),
                ("kỳ", x("cach_doc", ky_dai="tuan_dau"), "Shop La là Shop A, số cả tuần", "ky", "dong")):
            self.assertIsNone(self._hoi(goc, A, y, lam_hong="-"), ten)
            with self.subTest(ten):
                h = self._hoi(goc, A, y, lam_hong=hong)
                self.assertEqual((h or {}).get("ma"), ma)
