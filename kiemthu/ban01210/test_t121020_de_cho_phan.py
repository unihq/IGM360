"""T1210-20 (QĐ1134, QĐ1138): gõ "hàng … để chờ" ở "Sửa cách hiểu" – số đã rõ vẫn ghi, chỉ phần chưa rõ chờ. Số bịa, tên giả, AI giả, 0 mạng."""
import unittest

from kiemthu.ban0129.test_t129m4_gopcau import NenGop
from kiemthu.ban0129.test_t129m4_ngangngay import DON, GMV, HUY, KiemNgangNgay
from kiemthu.ban0129.test_t129tdc_thu import x
from kiemthu.ban0129.test_t129tdd_caugo import tt

HANG = (["2026-12-15", "Shop A", 1203, 5, 30], ["2026-12-16", "Shop A", 1450, 6, 31], ["2026-12-17", "Shop B", 1697, 7, 32])
TD, TIEN_CHUA_RO = ("Ngày", "Shop", "GMV (RM)", "Số đơn", "Số tiền (RM)"), ("Ngày", "Shop", "GMV", "Số đơn", "Số tiền (RM)")
LA_HOAN, LA_BO = (x("nghia_cot", {}, cot="E", truong=f) for f in ("giatri_hoan", "khong_dung"))
CAU_E, CAU_TIEN = "CH2:T:1:E", "CH3:T:1"
H3 = {"hang": [[3, 3]]}
DU, KHONG_E, CHO_HET = {"gmv", "so_don", "giatri_hoan"}, {"gmv", "so_don"}, set()


def cho(_cho):
    return x("de_cho", _cho)


class KiemDeChoPhan(NenGop):
    def lam(self, goc, ds, truoc=(), sau=(), hang=HANG, td=TD, truong=("ngay", "shop", "gmv", "so_don", "?"), cot_moi=None):
        """Nạp, trả lời `truoc`, gõ `goc` ở "Sửa cách hiểu", trả lời `sau`, ghi → {ngày: các số vào sổ}."""
        self.doCleanups()
        self.setUp()
        lo = self.nap_gop(("T", [*map(list, hang)]), td=[*td], truong=truong)
        m = self.xem(lo)
        for i, c in truoc:
            m = self.tra(lo, i, c)
        t = self.go(lo, goc, tt(*ds), phan="p1")
        self.assertEqual(t["trangthai"], "cho_ap", t["hoi"] or t["loi_ma"])
        m = self.ap(lo, t)
        for i, c in sau:
            if i in self.hoi(m):          # cột E ghi rõ RM: trả lời cột E xong thì máy tự biết loại tiền
                m = self.tra(lo, i, c)
        self.assertTrue(m["duoc_ghi"], self.hoi(m))
        self.ghi(lo)
        self.cho_ = [y["so_dong"] for y in self.xem(lo)["cho"]]
        ra = {h[0][-2:]: set() for h in hang if h[0]}
        for _, n, f in self.so_kho():
            ra[n[-2:]].add(f)
        return ra

    def soat(self, kq, *mong):
        self.assertEqual(kq, dict(zip(kq, mong)))

    def test_cau_go_noi_nghia_cot(self):
        """Cùng câu gõ nói cột E là gì: hàng để chờ chỉ chờ cột E, dù máy còn hỏi hay đã rõ cột đó."""
        for ten, goc, pham_vi, mong in (("hàng", "hàng 3 để chờ", H3, (DU, KHONG_E, DU)), ("shop", "Shop A để chờ", {"ten": "Shop A"}, (KHONG_E, KHONG_E, DU)),
                                        ("ngày", "ngày 16/12 để chờ", {"tu": "2026-12-16", "den": "2026-12-16"}, (DU, KHONG_E, DU))):
            for truoc in ((), ((CAU_E, "giatri_hoan"),)):
                with self.subTest(ten, da_ro=bool(truoc)):
                    self.soat(self.lam(f"cột E là giá trị hoàn, {goc}", [LA_HOAN, cho(pham_vi)], truoc), *mong)
                    self.assertEqual(self.cho_, [mong.count(KHONG_E)])

    def test_con_lai_de_cho(self):
        self.soat(self.lam("cột E là giá trị hoàn, Shop B là đúng, còn lại để chờ", [LA_HOAN, x("hang", {"ten": "Shop B"}, lay=True), cho({"con_lai": True})]), KHONG_E, KHONG_E, DU)

    def test_khong_noi_thi_cho_so_con_hoi(self):
        """Chỉ gõ để chờ: chờ đúng số câu còn hỏi đang nghi; trả lời câu đó sau thì hàng khác theo, hàng này vẫn chờ."""
        self.soat(self.lam("hàng 3 để chờ", [cho(H3)], sau=((CAU_E, "giatri_hoan"),)), DU, KHONG_E, DU)
        self.soat(self.lam("Shop A để chờ", [cho({"ten": "Shop A"})], sau=((CAU_E, "giatri_hoan"),)), KHONG_E, KHONG_E, DU)

    def test_vuong_hai_cau(self):
        """Hàng vướng 02 câu (nghĩa cột E, loại tiền của GMV): số tiền chờ, số đơn vẫn ghi."""
        kq = self.lam("hàng 3 để chờ", [cho(H3)], td=TIEN_CHUA_RO, sau=((CAU_E, "giatri_hoan"), (CAU_TIEN, "MYR")))
        self.soat(kq, DU, {"so_don"}, DU)

    def test_noi_cot_thi_so_tien_theo_cau_sau(self):
        """Câu gõ chỉ nói cột E: loại tiền trả lời sau thì GMV của hàng đó ghi, chỉ cột E chờ."""
        self.soat(self.lam("cột E là giá trị hoàn, hàng 3 để chờ", [LA_HOAN, cho(H3)], td=TIEN_CHUA_RO, sau=((CAU_TIEN, "MYR"),)), DU, KHONG_E, DU)

    def test_noi_loai_tien_don_vi(self):
        """Nói loại tiền thì các số tiền của hàng chờ; nói đơn vị của 01 cột thì chỉ cột đó."""
        truoc = ((CAU_E, "giatri_hoan"),)
        self.soat(self.lam("tính bằng MYR, hàng 3 để chờ", [x("cach_doc", {}, tien="MYR"), cho(H3)], truoc), DU, {"so_don"}, DU)
        self.soat(self.lam("cột E số đã đủ, hàng 3 để chờ", [x("cach_doc", {"cot": "E"}, he_so=1), cho(H3)], truoc), DU, KHONG_E, DU)

    def test_cot_khong_dung(self):
        """Cột E không dùng: không còn gì chưa rõ, để chờ là chờ cả hàng."""
        self.soat(self.lam("cột E không dùng, hàng 3 để chờ", [LA_BO, cho(H3)]), KHONG_E, CHO_HET, KHONG_E)

    def test_da_ro_het_thi_cho_ca_hang(self):
        self.soat(self.lam("hàng 3 để chờ", [cho(H3)], ((CAU_E, "giatri_hoan"),)), DU, CHO_HET, DU)

    def test_o_trong_thi_cho_ca_hang(self):
        """Câu gõ nói cột E mà ô E của hàng để chờ trống: hàng đó không còn gì chưa rõ, chờ cả hàng, không lặng lẽ ghi."""
        hang = [HANG[0], [*HANG[1][:4], ""], HANG[2]]
        for truoc in ((), ((CAU_E, "giatri_hoan"),)):
            for goc, y in (("cột E là giá trị hoàn, hàng 3 để chờ", LA_HOAN), ("cột E số đã đủ, hàng 3 để chờ", x("cach_doc", {"cot": "E"}, he_so=1))):
                if y is LA_HOAN or truoc:
                    with self.subTest(goc, truoc=truoc):
                        self.soat(self.lam(goc, [y, cho(H3)], truoc, hang=hang), DU, CHO_HET, DU)
                        self.assertEqual(self.cho_, [1])
        self.soat(self.lam("cột E là giá trị hoàn, Shop A để chờ", [LA_HOAN, cho({"ten": "Shop A"})], hang=hang), KHONG_E, CHO_HET, DU)

    def test_chua_ro_shop_hoac_ngay_thi_cho_ca_hang(self):
        for i, o in ((1, "Tiệm X"), (0, "")):
            with self.subTest(o=o):
                hang = [HANG[0], [*HANG[1]], HANG[2]]
                hang[1][i] = o
                kq = self.lam("cột E là giá trị hoàn, hàng 3 để chờ", [LA_HOAN, cho(H3)], hang=hang)
                self.assertEqual({n: f for n, f in kq.items() if f}, {"15": DU, "17": DU})


class KiemBangNgang(KiemNgangNgay):
    def test_moi_ngay_mot_nhom_cot(self):
        """Bảng ngang, đơn vị cột GMV còn hỏi: gõ Shop A để chờ thì mọi ngày chỉ GMV của Shop A chờ, số đơn và số hủy vẫn ghi."""
        lo = self.ngang(["GMV (nghìn RM)", "Số đơn", "Hủy (RM)"], [GMV, DON, HUY], {"Shop A": [100, 5, 7], "Shop B": [200, 6, 8]})
        q, = self.xem(lo)["cau"]
        self.assertEqual(q["ma"], "CH14")
        t = self.go(lo, "Shop A để chờ", tt(cho({"ten": "Shop A"})), phan="p1")
        self.assertEqual(t["trangthai"], "cho_ap", t["hoi"] or t["loi_ma"])
        m = self.tra(lo, self.ap(lo, t) and self.xem(lo)["cau"][0]["id"], 1000)
        self.assertTrue(m["duoc_ghi"], self.con(m))
        self.ghi(lo)
        ra = {}
        for s, n, f in self.so_kho():
            ra.setdefault(s, {}).setdefault(n[-2:], set()).add(f)
        self.assertEqual(ra, {"S1": {str(n): {"so_don", "giatri_huy"} for n in range(13, 17)}, "S2": {str(n): {"gmv", "so_don", "giatri_huy"} for n in range(13, 17)}})


for _t in [t for t in dir(KiemNgangNgay) if t.startswith("test_")]:          # các ca của lớp nền đã chạy ở tệp của lớp đó
    setattr(KiemBangNgang, _t, None)
del KiemNgangNgay


if __name__ == "__main__":
    unittest.main()
