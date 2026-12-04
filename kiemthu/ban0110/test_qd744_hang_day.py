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

    def test_c7b01_hai_trang_thai_nguon(self):
        """KT-0110-C7B-01 (QA lượt ⑦b, CPO SUA-C7B-01): máy tính – khối ô nhập cao 94 dù hàng chọn mô hình rỗng (0), chữ (18) hay nút (30).

        CTO đo 0ed7052 (1440 × 900): rỗng → ô nhập 815, chữ 18 → 797, nút 30 → 785 (QA). Sau sửa hàng luôn cao 30, lề dưới 4.
        """
        self.assertEqual(luat(self.html, "#app:not(.mb) .tc-duoi"), ["height:30px;margin-bottom:4px"])
        self.assertIn(".tc-duoi{display:flex;align-items:center;gap:8px;margin:-12px 24px 16px;max-width:860px;align-self:center;"
                      "width:calc(100% - 48px)}", self.html)                                  # lề trên -12 giữ; điện thoại giữ
        self.assertIn(".mb .tc-duoi{margin:-6px 12px 10px;width:calc(100% - 24px)}", self.html)
        self.assertIn(".tc-nhap{display:flex;align-items:center;gap:8px;margin:0 24px 20px;", self.html)
        o_nhap, le_nhap, le_tren, hang, le_duoi = 52, 20, -12, 30, 4                          # ô nhập 52 (CTO đo)
        for noi_dung in (0, 18, 30):                                                             # rỗng · chữ · nút mô hình
            self.assertEqual(o_nhap + le_nhap + le_tren + max(hang, noi_dung) + le_duoi, 94)     # = .tc-chan 94 → mép trên trùng

    def test_m26_mo_the_thoi_theo_day(self):
        """GitHub #271 M26 (390): bấm Xem toàn văn / Thu gọn thẻ đề xuất kỹ năng → thôi theo đáy TRƯỚC khi vẽ lại thẻ (PD57 không kéo thẻ)."""
        js = kn_node.doc("app.js")
        i = js.index("else if (d.dxkMo) {")
        doan = js[i:js.index("else if (d.dxkTep)", i)]
        self.assertLess(doan.index("CU.theo = false;"), doan.index("dxkVeLai(d.dxkMo);"))
        self.assertIn("c.scrollTop += the1.getBoundingClientRect().top - t0;", doan)          # giữ đầu thẻ đứng yên (M26) như cũ


if __name__ == "__main__":
    unittest.main()
