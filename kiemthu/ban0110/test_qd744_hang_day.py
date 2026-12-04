"""0.11.0 P16 T7-09 QĐ744 (anh 04/12/2026 22:28 "Đúng, làm đi"; QĐ678 bố cục cân đối, Quychuan "Lưới hàng ngang"):
hàng chân cột danh sách "Đã lưu trữ · Đã xóa · 30 ngày" (.tc-chan) có viền trên trùng mép trên chung của chân thanh trái (.chan-menu)
và khối ô nhập (#p08 .tc-nhap) ở máy tính.

Số đo CDO QD744-KQ trên 38de396 (Sáng = Tối, thanh trái mở = thu gọn): .chan-menu = .tc-nhap = 797 (1440 × 900) / 665 (1024 × 768);
.tc-chan ở 807 / 675 (thấp 10 px), cao 84 = viền 01 + đệm 6 + 02 dòng 35,5 + đệm 6; đáy đã trùng 891 / 759.
Sửa: chỉ .tc-chan, chỉ máy tính, cao 84 → 94 giữ đáy = đệm trên / dưới 6 → 11. KHÔNG đổi chân thanh trái, ô nhập, điện thoại.
"""
import re
import unittest

from kiemthu.ban0110 import kn_node


def luat(html, chon):
    """Mọi khối khai báo của đúng bộ chọn `chon` (khớp nguyên bộ chọn)."""
    return re.findall(r"(?:^|[}\n])\s*" + re.escape(chon) + r"\{([^}]*)\}", html)


class KiemQD744HangDay(unittest.TestCase):
    def setUp(self):
        self.html = kn_node.doc("index.html")

    def test_qd744_hang_day(self):
        """Máy tính: .tc-chan đệm trên / dưới 11 → cao 01 + 11 + 71 + 11 = 94 = mép trên ô nhập; đáy giữ nguyên."""
        may = luat(self.html, "#app:not(.mb) .tc-chan")
        self.assertEqual(may, ["padding:11px 8px"])
        goc = luat(self.html, ".tc-chan")
        self.assertEqual(goc, ["flex:none;border-top:1px solid var(--ke);padding:6px 8px"])   # điện thoại giữ 06 (TC_menu_390)
        vien, dem_cu, dem_moi = 1, 6, 11
        cao_cu = 84
        noi_dung = cao_cu - vien - 2 * dem_cu                                                   # 02 dòng = 71 (CDO đo 35,5 × 2)
        self.assertEqual(vien + 2 * dem_moi + noi_dung, 94)                                      # = cao khối ô nhập 94 (CDO, CTO đo)

    def test_qd744_khong_doi_khoi_khac(self):
        """Chân thanh trái cao 52, ô nhập và hàng chân điện thoại giữ nguyên (QĐ744 chỉ chỉnh hàng chân cột danh sách)."""
        self.assertIn(".chan-menu{display:flex;align-items:center;justify-content:space-between;gap:8px;flex:none;box-sizing:border-box;"
                      "height:52px;margin:8px 12px 0 18px;border-top:1px solid var(--ke)}", self.html)
        self.assertIn(".mb #p08.ds-mb .tc-chan{position:sticky;bottom:60px;z-index:39;background:var(--khoi)}", self.html)
        self.assertEqual([x for x in re.findall(r"[^{}]*\.tc-chan[^{}]*\{[^}]*\}", self.html) if "height" in x], [])


if __name__ == "__main__":
    unittest.main()
