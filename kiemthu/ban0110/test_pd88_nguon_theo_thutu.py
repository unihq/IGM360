"""Bài kiểm 0.11.0 P20 – PD88 (QĐ705 (1), (3); QĐ705-DL (a)): Trò chuyện AI không xét mô hình mặc định – chạy theo
"Thứ tự dùng"; loại việc khác giữ mặc định màn 13; ghim cuộc vẫn chạy trước."""
import unittest

from kiemthu.ban0110.khung_p20 import NenP20
from maychu.hethong.mohinh import congai, dangnhap_goi
from maychu.hethong.mohinh import danhmuc_mohinh as dm


class KiemPD88(NenP20):
    def test_pd88_nguon_theo_thutu(self):
        dm.dat_macdinh("trochuyen", khoa="goi_claude|sonnet")   # dữ liệu cũ (trước QĐ705): G08 có `trochuyen`
        dm.dat_macdinh("baocaosang", khoa="goi_claude|sonnet")
        dangnhap_goi.dat_thu_tu([self.g1, self.c1], self.ng)       # kéo ChatGPT lên 1
        congai.goi("hỏi", loai_viec="trochuyen")
        self.assertEqual(self.goi[-1], ("chatgpt", 1, None))      # cuộc mới chạy ChatGPT (mô hình mặc định CLI)
        congai.goi("hỏi", loai_viec="baocaosang")
        self.assertEqual(self.goi[-1], ("claude", 1, "sonnet"))   # loại việc khác giữ mặc định (QĐ705 (3))
        self.assertEqual([d["id"] for d in congai._nguon(loai_viec="trochuyen")], [self.g1, self.c1])

    def test_pd88_ghim_van_truoc(self):
        dangnhap_goi.dat_thu_tu([self.g1, self.c1], self.ng)
        kq = congai.goi("hỏi", loai_viec="trochuyen", mohinh_id="goi_claude|opus")   # ghim Opus ở 01 cuộc
        self.assertEqual((self.goi[-1], kq["mohinh"]), (("claude", 1, "opus"), "opus"))
        congai.goi("hỏi", loai_viec="trochuyen")                                       # cuộc khác (không ghim)
        self.assertEqual(self.goi[-1], ("chatgpt", 1, None))


if __name__ == "__main__":
    unittest.main()
