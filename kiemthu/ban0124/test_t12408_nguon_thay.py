"""Bài kiểm 0.12.4 T124-08 (L1) – mục có 01 nguồn là bản đã bị thay chuyển "chờ rà" kể cả còn nguồn khác dùng được
(QĐ507: "mục có nguồn là bản cũ chuyển chờ rà"; CDA phiếu 24 mục 6.37.5 L1). 0 CLI thật, 0 mạng, dữ liệu tạm.
"""
import unittest

from kiemthu.ban0123 import test_t12302_chimuc_trithuc as goc
from maychu.dulieu import chimuc, maso


class KiemT12408(goc.KiemT12302):
    # Chỉ mượn hàm dựng dữ liệu của bài 0.12.3; bài 0.12.3 đã chạy ở thư mục của nó (không chạy lặp ở đây),
    # trừ test_nguon_dong – chạy lại để chắc kết quả cũ giữ nguyên sau khi sửa.
    test_dung_lai = test_nguon_sai_dang = test_het_hieu_luc = None
    test_khong_lan_vao_kho = test_tach_bo_nao = test_nguon_khong_hop_le = None

    def test_bi_thay_con_nguon_khac(self):
        t, moi, con, g = maso.tao(), maso.tao(), maso.tao(), maso.tao()
        self.tl(t)
        self.tl(moi, thay_cho=t)
        self.tl(con)
        self.tl(g, go=True)
        a = self.them("Bị thay và còn nguồn sống", nguon=self.nguon(t, con))
        b = self.them("Chỉ nguồn sống", nguon=self.nguon(con))
        c = self.them("Đã gỡ và còn nguồn sống", nguon=self.nguon(g, con))
        d = self.them("Bị thay và đã gỡ", nguon=self.nguon(t, g))
        chimuc.dung_lai("chung", self.dl)
        kq = chimuc.nguon_dong("chung", self.dl)
        self.assertEqual(kq.get(a), "cho_ra")
        self.assertEqual(kq.get(d), "cho_ra")
        self.assertNotIn(b, kq)
        self.assertNotIn(c, kq)

    def test_ban_moi_chua_vao_kho_thi_chua_thay(self):
        t, moi, con = maso.tao(), maso.tao(), maso.tao()
        self.tl(t)
        self.tl(moi, thay_cho=t, trangthai="dang_boc")
        self.tl(con)
        a = self.them("Bản mới chưa bóc xong", nguon=self.nguon(t, con))
        chimuc.dung_lai("chung", self.dl)
        self.assertNotIn(a, chimuc.nguon_dong("chung", self.dl))


if __name__ == "__main__":
    unittest.main()
