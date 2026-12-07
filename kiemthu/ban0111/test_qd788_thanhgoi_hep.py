"""Bài kiểm 0.11.1 QĐ788 – thanh gọi giọng khi thanh hẹp (khổ 1024 cắt chữ trạng thái "Đa…").

Căn cứ: QĐ788 (anh 07/12/2026 15:53 "Sửa trong 0.11.1"); bản vẽ CDO 0.Thietke_Giaodien/145.Ve_Thanhgoi_1024 (ảnh
QD788_Thanhgoi_Hep.png): thanh rộng ≤ 479 px → nút Tắt mic / Bật mic / Cúp máy chỉ còn icon 32 × 32 (cách điện thoại QĐ691,
giữ aria-label), title = đúng chữ aria-label (0 chữ mới); theo bề rộng thanh (container query), không theo khổ màn; .dt giữ.
Ngưỡng từ số đo CDO: phần cố định khi nút có chữ 396,9 px (Live, Bật mic) + chữ trạng thái dài nhất 81 px = 477,9 px; Cơ bản
352,5 + 91 = 443,5 px; @container so phần nội dung (thanh − 20 px viền + đệm) → 457,9 / 423,5, CSS 459 (SOAT-0111-CDO-QD788). QĐ681 (4): bài tự chặn – ngưỡng trong CSS không được nhỏ hơn chỗ cần cho chữ dài nhất.
Số đo thật trên trình duyệt: CDO đo lại trên commit (ca_qd788.mjs).
"""
import re
import unittest

from kiemthu.ban0110 import kn_node

VIEN = 20                 # CDO SOAT-0111-CDO-QD788: @container so phần nội dung = thanh − 20 px viền + đệm
CAN_LIVE = 396.9 + 81 - VIEN     # bản vẽ 145 mục 2 (đo trên a9414f1)
CAN_COBAN = 352.5 + 91 - VIEN
THANH_1100 = 490                  # thanh ở khổ 1100 (900: 494) phải giữ chữ (bản vẽ 145)


class KiemThanhHep(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = kn_node.doc("index.html")
        cls.js = kn_node.doc("app.js")

    def test_container_theo_be_rong_thanh(self):
        self.assertIn("font-size:13px;color:var(--chu);container-type:inline-size}\n.goi-thanh .goi-dot{", self.html)   # gộp vào luật .goi-thanh (G01)
        m = re.search(r"@container \(max-width: (\d+(?:\.\d+)?)px\)\{([^@]*?)\}\}", self.html)
        self.assertIsNotNone(m)
        self.assertIn(".goi-thanh .goi-nut .nhan{display:none}", m.group(2))
        self.assertIn(".goi-thanh .goi-nut{width:32px;padding:0;justify-content:center", m.group(2))
        nguong = float(m.group(1))
        self.assertGreaterEqual(nguong, CAN_LIVE)    # chữ trạng thái dài nhất (Live) không bị cắt khi nút còn chữ
        self.assertGreaterEqual(nguong, CAN_COBAN)
        self.assertLess(nguong, THANH_1100 - VIEN)   # khổ 1100 / 900 giữ chữ (lỗi 479 của 9def7e7)
        self.assertNotRegex(self.html, r"@media[^{]*\{[^}]*\.goi-nut \.nhan\{display:none")   # theo thanh, không theo khổ màn

    def test_dien_thoai_giu_nguyen(self):   # QĐ691: .dt 44 × 44
        self.assertIn(".goi-thanh.dt .goi-nut{width:44px;height:44px;padding:0;justify-content:center}", self.html)
        self.assertIn(".goi-thanh.dt .may,.goi-thanh.dt .nhan{display:none}", self.html)

    def test_title_bang_aria_label(self):   # 0 chữ mới: title = đúng chữ aria-label
        self.assertIn("data-goicup aria-label=\"'\n    + CHU_GOI.cup + '\" title=\"' + CHU_GOI.cup + '\">'", self.js)
        self.assertIn("m.setAttribute('aria-label', nhan); m.title = nhan;", self.js)
        self.assertIn("'<span class=\"nhan\">' + nhan + '</span>'", self.js)   # chữ vẫn có trong nút (ẩn bằng CSS khi hẹp)


if __name__ == "__main__":
    unittest.main()
