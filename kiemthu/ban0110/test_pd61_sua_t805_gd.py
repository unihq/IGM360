"""Bài kiểm 0.11.0 P17 – SUA-T805-GD (CDO SOAT-T805-GD-KQ @d46bc35, 100.Soatcheo_T805 mục A: 04 lệch nhỏ, chỉ CSS).

- L1 lớp thả tệp: chữ "Thả tệp vào đây…" 16 / 700 (bản vẽ TC_keotha tc0110.js 462; cỡ 18 nằm ngoài thang).
- L2 390: nút Tải lại trong thẻ lỗi cao ≥ 44 (Quychuan dòng 450; tc0110.js 321).
- L3 tin đã gửi: khe thẻ → bong bóng 06 (margin 2 + gap); khối thẻ rộng tối đa bằng bong bóng (70% / 390 88%) (tc0110.js 391).
- L4 dòng "Tệp không còn trên máy chủ…" sát trái, khe 18 (tc0110.js 253).
0 chữ mới, 0 bảng, 0 cột. Số đo Edge thật: CDO soát chéo (3.Anh_Thu_Sua), CTO bam_t805.
"""
import re
import unittest

from kiemthu.ban0110 import kn_node


def luat(html, chon):   # cùng cách đọc luật CSS của test_pd58_giaodien
    return re.findall(r"(?:^|[}\n])\s*" + re.escape(chon) + r"\{([^}]*)\}", html)


class KiemCss(unittest.TestCase):
    def setUp(self):
        self.h = kn_node.doc("index.html").replace("\r\n", "\n")

    def test_l1_chu_lop_tha(self):
        self.assertEqual(luat(self.h, ".tk-tha b"), ["font-size:16px;font-weight:700"])
        self.assertNotIn("font-size:18px", "".join(luat(self.h, ".tk-tha b") + luat(self.h, ".tk-tha span")))

    def test_l2_tai_lai_44_tren_390(self):
        self.assertEqual(luat(self.h, ".mb .tcm-the .tk-lai"), ["min-height:44px"])

    def test_l3_khoi_the_tren_bong_bong(self):
        t = luat(self.h, ".tk-tin")
        self.assertEqual(len(t), 1)
        self.assertIn("max-width:70%", t[0])
        self.assertIn("margin-bottom:2px", t[0])
        self.assertNotIn("margin-bottom:6px", t[0])
        self.assertIn("order:-1", t[0])                                # thẻ vẫn trên bong bóng
        self.assertEqual(luat(self.h, ".mb .tk-tin"), ["max-width:88%"])

    def test_l4_dong_da_don_sat_trai(self):
        self.assertEqual(luat(self.h, ".tk-dadon"), ["align-self:stretch;justify-content:flex-start;margin-top:14px"])


if __name__ == "__main__":
    unittest.main()
