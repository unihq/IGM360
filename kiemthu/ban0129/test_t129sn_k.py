"""QĐ956: cột đã gõ là khoản phần mềm chưa có chỗ ghi. Sau khi áp dụng, sau khi ghi, chân trang vẫn nêu cột, tên khoản, tổng; cột chỉ để chờ thì vẫn là "Chờ xác nhận". Số giả, tên giả, 0 mạng."""
import unittest

from kiemthu.ban0129 import test_t129m4_ogo as ogo
from kiemthu.ban0129.test_t129m4_man04 import chu, ve
from kiemthu.ban0129.test_t129m4_ngangngay import KiemNgangNgay as NenNgang
from kiemthu.ban0129.test_t129tdc_thu import ngay, x
from maychu.hethong.mohinh.apcach import CHUA_BIET


class KiemNgangNgay(NenNgang):
    """Chỉ mượn cách dựng tệp bảng ngang, không chạy lại bài của lớp đó."""


for _n in [n for n in dir(NenNgang) if n.startswith("test")]:
    setattr(KiemNgangNgay, _n, None)


class KiemKhoanChuaCoCho(ogo.NenOgo):
    def man(self, d):
        return " ".join(chu(ve(d))).replace("\u00a0", " ")

    def test_sau_khi_ap_dung(self):
        for y, co, khong in ((x("de_cho", ly="chua_co_cho"), "Chưa ghi: cột “Số tiền”, tiền thuê kho, tổng 60,00 MYR", "Chờ xác nhận"), (x("de_cho"), "Chờ xác nhận: 03 hàng ở cột “Số tiền”", "Chưa ghi")):
            with self.subTest(co):
                self.doCleanups()
                self.setUp()
                lo = self.hai_cot()
                self.go(lo, "Tiền thuê kho", ogo.tt(y), ma="CH2")
                self.ap(lo, self.xem(lo)["tudo"])
                for ghi in (False, True):
                    if ghi:
                        self.ghi(lo)
                    t = self.man(self.xem(lo))
                    self.assertIn(co, t)
                    self.assertNotIn(khong, t)

    def test_hai_cau_cung_tep(self):
        """Cùng 01 tệp: cột tiền thuê kho nêu "Chưa ghi", hàng chờ vì tên shop vẫn là "Chờ xác nhận" (QĐ956, QĐ957)."""
        lo = self.nap_trang(("Bán", [ogo.TD5, *([f"2026-12-{n:02d}", "Tiệm X" if n == 3 else "Shop A", n * 100, n, n * 10] for n in range(1, 4))]))
        for ma, goc in (("CH2", "Tiền thuê kho"), ("CH8", "chia đôi")):
            self.go(lo, goc, ogo.tt(x("de_cho", ly="chua_co_cho")), ma=ma)
            self.ap(lo, self.xem(lo)["tudo"])
        for ghi in (False, True):
            if ghi:
                self.ghi(lo)
            t = self.man(self.xem(lo))
            self.assertIn("Chờ xác nhận: 01 hàng của “Tiệm X”", t)
            self.assertIn("Chưa ghi: cột “Số tiền”, tiền thuê kho, tổng 60,00 MYR", t)

    def _dan(self, tong, ten, *buoc):
        """Trả lời câu hỏi cột tiền theo từng bước (câu gõ hoặc nút) → chân trang nêu đúng tổng của các hàng nằm lại, trước và sau khi ghi."""
        lo = self.hai_cot()      # 10, 20, 30
        for b in buoc:
            if isinstance(b, str):
                self.tra(lo, self.cau(self.xem(lo), "CH2")["id"], b)
            else:
                self.go(lo, b[0], ogo.tt(b[1]), ma="CH2")
                self.ap(lo, self.xem(lo)["tudo"])
        for ghi in (False, True):
            if ghi:
                self.ghi(lo)
            t = self.man(self.xem(lo))
            self.assertIn(f"Chưa ghi: cột “Số tiền”, {ten}tổng {tong} MYR", t)
            self.assertNotIn("Chờ xác nhận", t)

    def test_mot_ngay(self):
        """Ngày 1 là tiền thuê kho, 02 ngày kia là giá trị hủy: tổng 10, không phải 60 của cả cột."""
        self._dan("10,00", "ngày 1 tiền thuê kho, ", ("ngày 1 tiền thuê kho", x("de_cho", ngay(1), ly="chua_co_cho")), "giatri_huy")

    def test_hai_khoan(self):
        """02 khoản khác nhau trong 01 cột: tổng đúng bằng các hàng nằm lại, đủ cột và một phần cột."""
        kho, goi = ("ngày 1 tiền thuê kho", x("de_cho", ngay(1), ly="chua_co_cho")), ("ngày 2 phí đóng gói", x("de_cho", ngay(2), ly="chua_co_cho"))
        self._dan("30,00", "", kho, goi, "giatri_huy")
        self.doCleanups()
        self.setUp()
        self._dan("60,00", "", kho, ("phí đóng gói", x("de_cho", {"con_lai": True}, ly="chua_co_cho")))

    def test_co_hang_bo(self):
        """Bỏ ngày 2, ngày 3 rồi ngày còn lại là tiền thuê kho: tổng 10."""
        self._dan("10,00", "tiền thuê kho, ", ("bỏ ngày 2 và 3", x("hang", ngay(2, 3), lay=False)), ("tiền thuê kho", x("de_cho", {"con_lai": True}, ly="chua_co_cho")))

    def test_xem_truoc_khoan_thu_hai(self):
        """Lúc xem trước: khoản thứ hai chỉ là một phần cột thì không nêu tổng 60 của cả cột; hàng đã bỏ không tính vào cột."""
        lo = self.hai_cot()
        self.go(lo, "ngày 1 tiền thuê kho", ogo.tt(x("de_cho", ngay(1), ly="chua_co_cho")), ma="CH2")
        self.ap(lo, self.xem(lo)["tudo"])
        self.go(lo, "phí đóng gói", ogo.tt(x("de_cho", {"con_lai": True}, ly="chua_co_cho")), ma="CH2")
        t = self.man(self.xem(lo))
        self.assertIn("Chưa ghi: cột “Số tiền”, phí đóng gói Phần mềm chưa có chỗ ghi", t)
        self.doCleanups()
        self.setUp()
        lo = self.hai_cot()
        self.go(lo, "bỏ ngày 2 và 3", ogo.tt(x("hang", ngay(2, 3), lay=False)), ma="CH2")
        self.ap(lo, self.xem(lo)["tudo"])
        self.go(lo, "tiền thuê kho", ogo.tt(x("de_cho", {"con_lai": True}, ly="chua_co_cho")), ma="CH2")
        self.assertIn("Chưa ghi: cột “Số tiền”, tiền thuê kho, tổng 10,00 MYR", self.man(self.xem(lo)))

    def test_cho_truoc_bo_sau(self):
        """Để chờ ngày 1 trước, bỏ ngày 2, ngày 3 sau: số của ngày 1 vẫn được nêu là nằm lại, như khi gõ ngược thứ tự."""
        bo = ("bỏ ngày 2 và 3", x("hang", ngay(2, 3), lay=False))
        self._dan("10,00", "ngày 1 tiền thuê kho, ", ("ngày 1 tiền thuê kho", x("de_cho", ngay(1), ly="chua_co_cho")), bo)
        self.doCleanups()
        self.setUp()
        lo = self.hai_cot()
        for goc, y in (("ngày 1 để chờ", x("de_cho", ngay(1))), bo):
            self.go(lo, goc, ogo.tt(y), ma="CH2")
            self.ap(lo, self.xem(lo)["tudo"])
        for ghi in (False, True):
            if ghi:
                self.ghi(lo)
            m = self.xem(lo)
            self.assertIn("Chờ xác nhận: 01 hàng ở cột “Số tiền”", self.man(m))
            self.assertEqual([(b["them"]["so_dong"], b["them"]["tong"]) for b in m["bao"] if b["ma"] == "cot_cho"], [(1, "10")])

    def test_bo_ca_hang_dang_cho(self):
        """Để chờ ngày 1 rồi bỏ cả 03 ngày: hàng đã bỏ thì không còn báo là đang chờ."""
        lo = self.hai_cot()
        for goc, y in (("ngày 1 để chờ", x("de_cho", ngay(1))), ("bỏ ngày 1 tới ngày 3", x("hang", ngay(1, 3), lay=False))):
            self.go(lo, goc, ogo.tt(y), ma="CH2")
            self.ap(lo, self.xem(lo)["tudo"])
        m = self.xem(lo)
        self.assertEqual((m["cho"], [b for b in m["bao"] if b["ma"] == "cot_cho"]), ([], []))

    def _do_dang(self, lo, y, mong):
        """Gõ 01 phần, chưa ghi: tổng ở dòng "Chờ xác nhận" là của đúng các hàng còn hỏi."""
        self.go(lo, "ngày 1 tiền thuê kho", ogo.tt(y), ma="CH2")
        self.ap(lo, self.xem(lo)["tudo"])
        t = self.man(self.xem(lo))
        dong = t[t.index("Chờ xác nhận:"):][:160]
        for chu_ in mong:
            self.assertIn(chu_, dong)
        self.assertNotIn("60,00", dong)

    def test_tra_loi_do(self):
        for y in (x("de_cho", ngay(1), ly="chua_co_cho"), x("de_cho", ngay(1)), x("hang", ngay(1), lay=False)):
            with self.subTest(y):
                self.doCleanups()
                self.setUp()
                self._do_dang(self.hai_cot(), y, ("02 hàng ở cột “Số tiền”", "tổng 50,00"))

    def test_tra_loi_do_hai_loai_tien(self):
        lo = self.nap_trang(("Bán", [ogo.TD5, *([f"2026-12-{n:02d}", "Shop A", n * 100, n, o] for n, o in ((1, "RM 10"), (2, "RM 20"), (3, "USD 30")))]))
        self._do_dang(lo, x("de_cho", ngay(1), ly="chua_co_cho"), ("02 hàng ở cột “Số tiền”", "20,00 MYR", "30,00 USD"))

    def test_loai_tien(self):
        """Nêu loại tiền dù tên cột có ghi hay không; loại tiền chưa rõ thì để trống, không đoán."""
        for cot, tien, co in (("Số tiền", True, "cột “Số tiền”, tiền thuê kho, tổng 60,00 MYR"), ("Số tiền (MYR)", True, "cột “Số tiền (MYR)”, tiền thuê kho, tổng 60,00 MYR"), ("Số tiền", False, "cột “Số tiền”, tiền thuê kho, tổng 60,00")):
            with self.subTest(cot, tien=tien):
                self.doCleanups()
                self.setUp()
                lo = self.nap_trang(("Bán", [[*ogo.TD5[:4], cot], *([f"2026-12-{n:02d}", "Shop A", n * 100, n, n * 10] for n in range(1, 4))]))
                self.go(lo, "Tiền thuê kho", ogo.tt(x("de_cho", ly="chua_co_cho")), ma="CH2")
                for ap in (False, True):
                    if ap:
                        self.ap(lo, self.xem(lo)["tudo"])
                    d = self.xem(lo)
                    if not tien:
                        for q in d["cau"]:
                            q["dulieu"]["tien_shop"] = None
                    t = self.man(d)
                    self.assertIn("Chưa ghi: " + co, t)
                    if not tien:
                        self.assertNotIn(co + " MYR", t)


class KiemBangNgang(KiemNgangNgay):
    def test_tra_loi_do(self):
        """Bảng ngang, 03 ngày, 02 shop: gõ ngày đầu là khoản riêng thì tổng còn hỏi là của 02 ngày sau."""
        lo = self.ngang(["GMV (RM)", "Số đơn", "Khoản (RM)"], [("gmv", "tien"), ("so_don", "so"), (CHUA_BIET, "tien")], {"Shop A": [100, 5, 10], "Shop B": [200, 5, 30]}, ngay=3)
        self.go(lo, "ngày 13 tiền thuê kho", ogo.tt(x("de_cho", ngay(13), ly="chua_co_cho")), ma="CH2")
        self.ap(lo, self.xem(lo)["tudo"])
        t = " ".join(chu(ve(self.xem(lo)))).replace("\u00a0", " ")
        self.assertIn("tổng 80,00", t[t.index("Chờ xác nhận:"):][:160])


if __name__ == "__main__":
    unittest.main()
