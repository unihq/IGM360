"""T1210-06 lỗi 16, 12 (QĐ956, QĐ957, QĐ1115): cùng 01 khoản thì danh sách lần nạp và trong tệp cùng 01 tên; "ngày 01 tháng 10", "cả tháng" không ngắt dòng.

AI giả, tệp giả dựng trong bài, 0 mạng, 0 CLI."""
import re

from kiemthu.ban0129.test_t129m4_man04 import chu, ve
from kiemthu.ban0129.test_t129m4_ogo import DS, NenOgo
from kiemthu.ban0129.test_t129tdc_thu import x
from kiemthu.ban0129.test_t129tdd_caugo import tt

COT = "03 hàng ở cột “Số tiền”"


class KiemTenKhoan(NenOgo):
    def ghi_(self, *tra):
        """Gõ cho câu cột tiền, áp dụng, ghi → (mã lô, màn 01 tệp, hàng của tệp ở danh sách)."""
        lo = self.hai_cot()
        t = self.go(lo, "tiền thuê kho", tt(*tra), ma="CH2")
        self.ap(lo, t)
        self.ghi(lo)
        return lo, self.xem(lo), self.hang(lo)

    def hang(self, lo):
        return next(y for y in self.c.get("/api/congnap/lo").json()["ds"] if y["lonap_id"] == lo)

    def ten(self, d, r):
        """Tên của khoản ở chân trang trong tệp, ở danh sách."""
        chan = " ".join(chu('<div class="' + ve(d).rsplit('<div class="the cna-c', 1)[1]))
        return [re.findall("Chờ xác nhận|Chưa ghi", t) for t in (chan, " ".join(chu(ve({}, viec=DS, r=r))))]

    def test_chua_co_cho_ghi(self):
        lo, d, r = self.ghi_(x("de_cho", ly="chua_co_cho"))
        self.assertEqual(self.ten(d, r), [["Chưa ghi"], ["Chưa ghi"]])
        self.assertIn("Chưa ghi: / " + COT, " ".join(chu(ve({}, viec=DS, r=r))))
        self.assertEqual(d["cho"], r["cho"])

    def test_con_cho_tra_loi(self):
        lo, d, r = self.ghi_(x("de_cho"))
        self.assertEqual(self.ten(d, r), [["Chờ xác nhận"], ["Chờ xác nhận"]])
        self.assertNotIn("chua_ghi", r["cho"][0])

    def test_ca_hai_loai(self):
        """02 phần khác bản chất: mỗi phần 01 dòng, mỗi dòng mở tới đúng câu của mình."""
        ds = [{"cau": "CH4::a", "ma": "CH4", "trang": None, "cot": "C", "tieu_de": "GMV", "so_dong": 2}, {"cau": "CH2::b", "ma": "CH2", "trang": None, "cot": "E", "tieu_de": "Số tiền", "so_dong": 3, "chua_ghi": True}]
        h = ve({}, viec=DS, r={"lonap_id": "L1", "nhom": "a", "cho": ds, "doc": {"trangthai": "da_ghi"}})
        self.assertEqual(re.findall('data-cna-toi="([^"]*)"', h), ["CH4::a", "CH2::b"])
        self.assertIn("Chờ xác nhận: / 02 hàng ở cột “GMV”", " ".join(chu(h)))
        self.assertIn("Chưa ghi: / " + COT, " ".join(chu(h)))


class KiemNgatDong(NenOgo):
    def test_ngay_thang_di_lien(self):
        nb = ve({}, viec="console.log(JSON.stringify(['là ngày 01 tháng 10', 'lấy cả tháng 12', 'Ngày 05/12', 'ngày 23/12. Báo', '05 ngày liền nhau'].map(cnaNb)))")
        self.assertEqual([t.replace("\u00a0", "_") for t in nb], ["là ngày_01_tháng_10", "lấy cả_tháng_12", "Ngày 05/12", "ngày 23/12. Báo", "05_ngày liền nhau"])
