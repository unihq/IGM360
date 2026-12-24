"""Chủ động ghi lại tệp cũ mà máy hỏi thêm câu về số đang có trong sổ: trả lời xong thì cả tệp lấy số tệp cũ, loại bỏ được tệp nạp sau
(KT-0129-181; QĐ926, QĐ937, QĐ988). Số bịa, tên giả, AI giả, 0 mạng."""
from kiemthu.ban0129 import test_t129tdh_ghiphancho as nen
from kiemthu.ban0129.test_t129tde_sotay import KiemSoTay
from kiemthu.ban0129.test_t129tdd_caugo import tt
from kiemthu.ban0129.test_t129tdc_thu import hang, x
from maychu.hethong import congnap

DAY = (305, 318, 343, 356, 374, 393, 405, 421)
SAU = {n: v + 7 for n, v in enumerate(DAY, 13)}


class KiemGhiLaiCau(nen.NenBang):
    nap_doc, so = nen.KiemGhiPhanCho.nap_doc, nen.KiemGhiPhanCho.so

    def tra_het(self, lo, tl):
        hoi = []
        while cau := self.hoi(self.xem(lo)):
            hoi.append(cau[0])
            self.tra(lo, cau[0], tl[cau[0].partition(":")[0]])
        return [i.partition(":")[0] for i in hoi]

    def nap_ghi(self, gmv, ten, **tl):
        lo = self.nap_doc({n: (str(v), 5 + i, "10") for i, (n, v) in enumerate(gmv.items())}, ten)
        self.tra_het(lo, tl)
        self.ghi(lo)
        return lo

    def ghi_lai(self, a, b, hoi, **tl):
        """Nạp A, nạp B, mở lại A, trả lời câu máy hỏi rồi ghi: các ngày của A lấy đủ số của A; loại bỏ B thì sổ y như chưa nạp B."""
        self.doCleanups(); self.setUp()
        lo_a = self.nap_ghi(a, "a.csv")
        so_a = self.so()
        lo_b = self.nap_ghi(b, "b.csv", CH15="ghi", CH13="giu")
        self.assertNotEqual({k: self.so().get(k) for k in so_a}, so_a)
        self.assertEqual(self.tra_het(lo_a, tl), hoi)
        m = self.xem(lo_a)
        self.assertGreater(m["sosanh"]["doi"], 0, "bảng so nêu số sắp đổi")
        self.ghi(lo_a, ghi_lai=True)
        so = self.so()
        self.assertEqual({k: so.get(k) for k in so_a}, so_a)
        self.assertFalse(self.xem(lo_a)["con_ghi"])
        self.assertEqual(self.goi_api(lo_b, "loaibo", {}).status_code, 200)
        self.assertEqual(self.so(), so_a)

    def test_trung_day_so(self):
        for chon in ("ghi", "thay"):
            with self.subTest(chon=chon):
                self.ghi_lai(dict(enumerate(DAY, 13)), dict(enumerate(DAY, 15)), ["CH15"], CH15=chon)

    def test_o_cho_kem_cau_trung_so(self):
        """Vừa trả lời ô để chờ, vừa chọn "Vẫn ghi" ở câu trùng số: chỉ ghi ô đó, bảng so nêu đúng ô đó, còn nút ghi lại cả tệp (QĐ1027)."""
        a = {n: v for n, v in enumerate(DAY, 13)} | {20: "1.250"}
        for truoc in (True, False):
            with self.subTest(tra_o_cho_truoc=truoc):
                self.doCleanups(); self.setUp()
                lo = self.nap_ghi(a, "a.csv", CH4="de_cho")
                so_a = self.so()
                self.nap_ghi(dict(enumerate(DAY, 15)), "b.csv", CH15="ghi", CH13="giu")
                b = self.so()
                if not truoc:
                    self.assertEqual(self.tra_het(lo, {"CH15": "ghi"}), ["CH15"])
                self.tra(lo, f"CH4:{nen.T}:1:C", "cham")
                self.tra_het(lo, {"CH15": "ghi", "CH4": "cham"})
                m = self.xem(lo)
                self.assertEqual([(y["ngay"][-2:], y["cot"]) for y in m["sosanh"]["dong"]], [("20", "gmv")])
                self.ghi(lo, ghi_lai=True)
                self.assertEqual(self.so(), b | {(20, "gmv"): 1250})
                self.assertTrue(self.xem(lo)["con_ghi"])
                self.ghi(lo, ghi_lai=True)
                self.assertEqual({k: v for k, v in self.so().items() if k[0] <= 20}, so_a | {(20, "gmv"): 1250})

    def test_so_cu_khong_con(self):
        """Tệp sau có thêm 01 ngày ở giữa: máy hỏi bỏ hay giữ ngày đó."""
        for chon in ("giu", "bo"):
            with self.subTest(chon=chon):
                self.ghi_lai({n: v for n, v in enumerate(DAY, 13) if n != 16}, SAU, ["CH13"], CH13=chon)


class KiemPhamViGhi(KiemSoTay):
    """Mỗi loại câu ghi đúng phạm vi của nó khi mở lại tệp đã bị tệp sau ghi đè (KT-0129-181; QĐ915, QĐ956, QĐ990, QĐ1003, QĐ1027)."""
    A, B = ((14, "Shop A", 100, 5), (15, "Shop A", 110, 6), (16, "Shop A", 120, 7)), ((14, "Shop A", 104, 5), (15, "Shop A", 114, 6), (16, "Shop A", 124, 7))
    BA = {14: 10000, 15: 11000, 16: 12000}

    def sua(self, lo, goc, *ds):
        t = self.go(lo, goc, tt(*ds), phan="p1")
        self.assertEqual(t["trangthai"], "cho_ap", (t["hoi"], t["loi_ma"]))
        return self.ap(lo, t)

    def xong(self, lo):
        while c := self.hoi(self.xem(lo)):
            self.tra(lo, c[0], "dung")
        self.ghi(lo)

    def gmv(self):
        return {n: v for (_, n, _), v in self.so("gmv").items()}

    def hai_tep(self, a=None, b=None, sua=None):
        self.doCleanups(); self.setUp()
        lo = self.nap_doc(*(a or self.A), ten="a.csv")
        if sua:
            sua(lo)
        self.xong(lo)
        self.xong(self.nap_doc(*(b or self.B), ten="b.csv"))
        return lo

    def test_go_so_bang_so_lan_truoc(self):
        """A ghi 100, B ghi 104; mở A gõ 100: ô đó thành 100, ngày khác giữ số của B."""
        a = self.hai_tep()
        self.go_so(a, "GMV hàng 2 là 100 RM", 2)
        self.ghi(a, ghi_lai=True)
        self.assertEqual(self.gmv(), {14: 10000, 15: 11400, 16: 12400})

    def test_lay_so_trong_tep(self):
        """B gõ 95 thay số ngày 14; mở A chọn lấy số trong tệp ở hàng đó: về số của A, ngày khác giữ số của B."""
        self.doCleanups(); self.setUp()
        a = self.nap_doc(*self.A, ten="a.csv")
        self.xong(a)
        b = self.nap_doc(*self.B, ten="b.csv")
        self.go_so(b, "GMV hàng 2 là 95 RM", 2)
        self.xong(b)
        self.sua(a, "lấy lại số trong tệp", x("lay_so_tep", hang(2), truong="gmv"))
        self.ghi(a, ghi_lai=True)
        self.assertEqual(self.gmv(), {14: 10000, 15: 11400, 16: 12400})

    def test_go_y_khong_doi_so(self):
        """Gõ một ý không làm đổi số nào: không ghi đè số của tệp sau."""
        a = self.hai_tep()
        self.sua(a, "GMV theo đơn vị đủ", x("cach_doc", he_so=1))
        self.ghi(a, ghi_lai=True)
        self.assertEqual(self.gmv(), {14: 10400, 15: 11400, 16: 12400})

    def test_bo_mot_hang(self):
        """Gõ bỏ hàng 4: chỉ ngày đó rời phần của A; số của B ở mọi ngày giữ nguyên."""
        a = self.hai_tep()
        self.sua(a, "bỏ hàng 4", x("hang", hang(4), lay=False))
        while c := self.hoi(self.xem(a)):
            self.tra(a, c[0], "giu")
        self.ghi(a, ghi_lai=True)
        self.assertEqual(self.gmv(), {14: 10400, 15: 11400, 16: 12400})

    def test_lech_co_moi_hien(self):
        """Tệp sau làm mức thường của shop khác đi nên mở A máy hỏi số lệch cỡ; trả lời "đúng" thì cả tệp lấy số của A."""
        a = self.hai_tep(b=[(n, s, v * 1000, d) for n, s, v, d in self.B])
        self.assertEqual([i.split(":")[0] for i in self.hoi(self.xem(a))], ["CH11"])
        self.xong_lai(a)

    def test_shop_da_ngung(self):
        """Shop chuyển sang đã ngừng sau khi ghi: trả lời "đúng" thì cả tệp lấy số của A."""
        a = self.hai_tep()
        congnap._giao_dich("Dulieu_Chinh", self.dl, lambda c: c.execute("UPDATE shop SET trangthai = 'ngung', hieuluc_tu = '2026-12-10' WHERE ma = 'S1'"))
        self.assertEqual([i.split(":")[0] for i in self.hoi(self.xem(a))], ["CH8"])
        self.xong_lai(a)

    def xong_lai(self, a):
        while c := self.hoi(self.xem(a)):
            self.tra(a, c[0], "dung")
        self.ghi(a, ghi_lai=True)
        self.assertEqual(self.gmv(), self.BA)

    def test_ghi_lai_sau_khi_da_go(self):
        """Số gõ đã ghi rồi, mở lại không đổi gì mà ghi thì vẫn là ghi lại cả tệp."""
        a = self.hai_tep(sua=lambda lo: self.go_so(lo, "GMV hàng 2 là 90 RM", 2))
        self.ghi(a, ghi_lai=True)
        self.assertEqual(self.gmv(), {14: 9000, 15: 11000, 16: 12000})


for _n in [n for n in dir(KiemSoTay) if n.startswith("test_") and n not in vars(KiemPhamViGhi)]:
    setattr(KiemPhamViGhi, _n, None)
del KiemSoTay
