"""Bài kiểm 0.11.1 SUA-T1014: khối so token trước / sau – theo bề rộng khối, bấm tin trên điện thoại tới khối bảng.

Căn cứ: CDO SOAT-0111-CDO-T1014 CHƯA ĐẠT 06 điểm (QĐ785: bấm tin mở bảng Mức dùng; QĐ678 + không ngắt dòng giữa cụm từ / không
cắt chữ ở 1100 / 1024 / 900 / 768 / 360); bản vá CDO đã đo (t1014_197bff0_va2, va3: 0 ô cắt 08 khổ × sáng / tối, 360 bấm tin →
khối top 67,5); CPO SUA-T1014 (tiêu đề "07 ngày / trước" xuống 02 dòng chỉ sau cụm "07 ngày", duyệt 18:33). QĐ681 (4): bài tự chặn.
Số đo trình duyệt thật: CDO đo lại trên commit.
"""
import re
import unittest

from kiemthu.ban0110 import kn_node


class KiemKhoiHep(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ix = kn_node.doc("index.html")
        cls.js = kn_node.doc("app.js")

    def nguong(self):
        return {int(m.group(1)): m.group(2) + "}" for m in re.finditer(r"@container \(max-width: (\d+)px\)\{(\.md-ts-bang[^@]*?)\}\}?\n", self.ix)}

    def test_theo_be_rong_khoi(self):   # 1100 / 1024 / 900 / 768 cũng hẹp → không theo .mb
        self.assertIn(".md-ts{container-type:inline-size}", self.ix)
        self.assertNotRegex(self.ix, r"\.mb \.md-ts-bang")
        n = self.nguong()
        self.assertEqual(sorted(n), [239, 299, 559])                    # số đo CDO va2 / va3
        self.assertIn(".md-ts-bang>.dau0{display:none}.md-ts-bang>.ten{grid-column:1/-1", n[559])
        self.assertIn(".md-ts-bang>.dau.so{white-space:normal}", n[299])
        self.assertIn(".md-ts-bang>.so::before{content:attr(data-l);display:block", n[239])

    def test_chu_khong_ngat_cum(self):
        self.assertIn("role=\"columnheader\">' + cum(C.truoc)", self.js)          # "07 ngày" dính (CPO 18:33)
        self.assertIn("role=\"columnheader\">' + cum(C.sau)", self.js)
        self.assertIn("tieuDe: b => 'So token trước / sau bản\\u00a0' + b", self.js)
        self.assertIn("'Mốc: cập\\u00a0nhật\\u00a0' + b + ' lúc ' + g + '\\u00a0' + n", self.js)   # QA LOI-0111-QA-G14: 768 ngắt 'cập' / 'nhật'
        self.assertEqual(self.js.count("data-l=\"' + C.truoc + '\""), 1)            # nhãn cho khối ≤ 239 px xếp dọc
        self.assertEqual(self.js.count("data-l=\"' + C.sau + '\""), 1)
        self.assertEqual(self.js.count("data-l=\"' + C.doi + '\""), 1)

    def test_bam_tin_dien_thoai_toi_khoi(self):   # QĐ785: 360 / 390 bấm tin → màn 2 (khối), không dừng ở menu Cài đặt
        self.assertIn("{ S.trang = '09'; S.tab = d.di; S.cdMan = 2; napTab(); }", self.js)
        self.assertIn(".mb .md-ts{scroll-margin-top:68px}", self.ix)            # thanh trên 56 px không che tiêu đề khối


if __name__ == "__main__":
    unittest.main()
