"""Bài kiểm 0.11.1 SUA-0111-07LOI: 07 lỗi giao diện sửa trước khi gộp main (QĐ791 "A. Sửa ngay 03 lỗi", QĐ792 "04 điểm có từ
0.11.0 => sửa luôn"), theo bản vá CDO VA-0111-07LOI đã đo 08 khổ × sáng / tối (144.Soat_0111/0.Bandung).

- (5) 768 Giọng nói "Cơ bản" cắt, (QĐ792) 768 ngăn Mức dùng, Giọng nói "Thử loa", màn Cập nhật cuộn ngang: Cài đặt dưới 560 px
  (bề rộng khối #p09) dùng mẫu 02 màn của điện thoại (QĐ573, QĐ576, Quychuan dòng 138 / 574; CPO duyệt áp, QĐ678).
- (6) hộp Mức suy nghĩ dòng cuối tràn khi chưa cuộn (1024–1440): mở hộp thì cuộn hộp vào khung (block nearest); điện thoại chừa
  thanh dưới 68 px.
- (QĐ792) Két khóa 360: "hết hạn", "sắp hết hạn" không ngắt. (7) tin chuông 360: bài ở test_t1014_truocsau.
Số đo trình duyệt thật: CDO đo lại trên commit. QĐ681 (4): bài tự chặn.
"""
import re
import unittest

from kiemthu.ban0110 import kn_node


class KiemVa07(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ix = kn_node.doc("index.html")
        cls.js = kn_node.doc("app.js")

    def test_caidat_hai_man_duoi_560(self):
        self.assertIn("#p09{container-type:inline-size}", self.ix)
        m = re.search(r"@container \(max-width: (\d+)px\)\{(#p09 [^@]*?)\}\}", self.ix)
        self.assertIsNotNone(m)
        self.assertEqual(int(m.group(1)), 559)   # 768 (khối < 560) → 02 màn; 1024 trở lên giữ 02 cột
        for x in ("#p09 .cd-cum{grid-template-columns:minmax(0,1fr)}", "#p09:not(.man2) .cd-ct{display:none}",
                  "#p09.man2 .cd-menu{display:none}", "#p09.man2 .cd-lui{display:flex"):
            self.assertIn(x, m.group(2) + "}")
        self.assertIn("p9.classList.toggle('man2', S.cdMan === 2)", self.js)       # man2 không phụ thuộc .mb
        self.assertIn("if (t.closest('#cd-menu')) S.cdMan = 2;", self.js)
        self.assertIn("else if ('cdLui' in d) S.cdMan = 1;", self.js)

    def test_hop_muc_suy_nghi_cuon_vao_khung(self):
        i = self.js.index("function mdlvGan() {")
        ham = self.js[i:self.js.index("\n}\n", i)]
        self.assertIn("MDLV.mo = MDLV.mo === t.dataset.lvmuc ? null : t.dataset.lvmuc; mdlvVe();\n"
                      "    if (MDLV.mo) { const n = document.querySelector('#ds-mohinh .muc-noi'); if (n && n.scrollIntoView) "
                      "n.scrollIntoView({block: 'nearest'}); } });", ham)
        self.assertIn(".mb #ds-mohinh .muc-noi{scroll-margin-bottom:68px}", self.ix)   # thanh dưới điện thoại không che

    def test_ket_khoa_khong_ngat_cum(self):
        self.assertIn("' hết\\u00a0hạn · ' + hai(s) + ' sắp\\u00a0hết\\u00a0hạn'", self.js)


if __name__ == "__main__":
    unittest.main()
