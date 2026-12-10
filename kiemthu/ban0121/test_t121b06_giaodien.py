"""Bài kiểm 0.12.1b T121b-06 – phần GIAO DIỆN ngăn kho (QĐ818 ngăn bên phải trong Trò chuyện, QĐ819 K01–K20; QĐ575; QĐ681 điểm 4).

Bài tĩnh đọc `app.js` / `index.html` (0 mạng, 0 trình duyệt): đủ chữ K01–K20, mọi nút `data-khn-*` có nơi xử lý, khối CSS
ngăn kho không dùng vạch màu mép trái (QĐ575), và lỗi đã gặp khi đo (tên tệp dài không dấu cách đẩy hộp gỡ cuộn ngang, đè nút
Đóng – M9) có luật chặn.
"""
import re
import unittest
from pathlib import Path

GD = Path(__file__).resolve().parents[2] / "maychu" / "web" / "giaodien"


def khoi(chu: str, mo: str, dong: str) -> str:
    a, b = chu.index(mo), chu.index(dong)
    return chu[a:b]


class KiemNganKho(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.js = khoi((GD / "app.js").read_text(encoding="utf-8"), "// <KHO>", "// </KHO>")
        cls.css = khoi((GD / "index.html").read_text(encoding="utf-8"), "/* <KHO>", "</KHO> */")

    def test_du_chu_qd819(self):
        chu = khoi(self.js, "const CHU_KHN = {", "};")
        for k in ["K%02d" % i for i in range(1, 21) if i not in (7, 11, 14)] + ["K07pdf", "K07xls", "K07doc", "K11a", "K11b", "K14a", "K14b"]:
            self.assertRegex(chu, r"\b%s: '" % k, k)
        self.assertIn("K12: 'Gỡ {tên} khỏi kho?'", chu)

    def test_moi_nut_co_noi_xu_ly(self):
        phat = set(re.findall(r"data-khn-([a-z]+)", self.js)) - {"id"}                # data-khn-id chỉ mang mã, không phải nút
        bat = set(re.findall(r"\[data-khn-([a-z]+)\]", self.js))
        self.assertEqual(phat - bat, set())

    def test_khong_vach_mau_mep_trai(self):                                            # QĐ575: cấm vạch màu đánh dấu mục / khối báo
        for v in re.findall(r"border-left\s*:\s*([^;}]*)", self.css):                     # chỉ cho đường kẻ ngăn 1 px màu kẻ trung tính, hoặc 0
            self.assertRegex(v.strip(), r"^(0|1px solid var\(--(ke|vien)\))$", v)
        self.assertNotRegex(self.css, r"box-shadow\s*:\s*inset\s+\d")

    def test_hop_go_ten_dai_xuong_dong(self):                                          # M9 – lỗi đo 11/12/2026 (390 / 1024)
        self.assertIn("#h-khngo .hop-dau b{min-width:0;overflow-wrap:anywhere}", self.css)

    def test_o_tim_va_nut_dien_thoai_44(self):                                         # AGENTS.md giao diện: điện thoại ≥ 44 px
        self.assertRegex(self.css, r"\.mb \.khn[^{]*\{[^}]*(min-height|height)\s*:\s*44px")


if __name__ == "__main__":
    unittest.main()
