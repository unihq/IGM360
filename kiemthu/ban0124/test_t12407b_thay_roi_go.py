"""Bài kiểm 0.12.4 T124-07b – mục có nguồn là bản đã bị THAY chỉ chờ rà, không bị đóng hạn khi gỡ một tài liệu khác (QĐ507:
thay → chờ mẻ rà; gỡ → hết hiệu lực). Lỗi QA KD2-N1 (có từ 0.12.3): thay cũng đặt `go_luc` cho bản cũ nên lần gỡ sau
đóng nhầm mục. Đường gọi thật (Drive giả, 0 mạng, 0 CLI).
"""
import unittest
from urllib.parse import quote

from kiemthu.ban0121.test_t121a06_kho import H, pdf_mau
from kiemthu.ban0123.test_t12306a_go_trithuc import KiemT12306a
from maychu.dulieu import kho


class KiemT12407b(KiemT12306a):
    test_het_hieu_luc = test_hai_commit = test_hoc_loi = test_bo_nao_va_khong_muc = None   # không chạy lặp bài 0.12.3

    def thay(self, h16, chu, ten="A_v2.pdf"):
        r = self.c.post(f"/api/nhomtc/{self.h15}/kho/{h16}/thay", content=pdf_mau([chu]), headers={**H, "x-ten-tep": quote(ten)})
        kho.cho_nen(30)
        return r.json()["tailieu_id"]

    def test_thay_roi_go_khac(self):
        a, c = self.nap_xong("A.pdf"), self.nap_xong("C.pdf")
        chi_a = self.them("Chỉ từ tài liệu A", a)
        chi_c = self.them("Chỉ từ tài liệu C", c)
        self.thay(a, "Doanh thu thang hai")
        self.assertIsNotNone(self.sql("Bot", "SELECT go_luc FROM tailieu_gan WHERE id = ?", a)[0][0])
        self.assertEqual(self.go(c).status_code, 200)
        self.assertIsNone(self.muc(chi_a).den)       # bị thay → chờ rà, không đóng hạn
        self.assertIsNotNone(self.muc(chi_c).den)    # chỉ từ tài liệu đã gỡ → hết hiệu lực


    # CDA SOAT KD2-N1: thay A rồi gỡ bản mới A2 → A vẫn là "bị thay" (như chimuc.nguon_dong) → mục chờ rà, không đóng
    def test_thay_roi_go_ban_moi(self):
        a = self.nap_xong("A.pdf")
        m = self.them("Chỉ từ tài liệu A", a)
        a2 = self.thay(a, "Doanh thu thang hai")
        self.assertEqual(self.go(a2).status_code, 200)
        self.assertIsNone(self.muc(m).den)

if __name__ == "__main__":
    unittest.main()
