"""Bài kiểm 0.11.0 P17 T8-07 – lỗi L-T807-ESCMH (QA LUOTA-C9-T901-E ghi nhận, có từ a33c54d; CPO giao 05/12/2026).

Lỗi: Esc không đóng bộ chọn mô hình dưới ô nhập (bộ Esc chung cuối app.js chỉ đóng hộp / bảng thả); lần bấm nút ngay sau đó lại
thành đóng, phải bấm thêm 01 lần mới mở. Căn cứ: Quychuan dòng 447 (Esc dừng lượt chỉ khi không có hộp / bảng đang mở – Esc đóng
hộp trước); cùng cách Esc của menu nút + (tkDong) T5-06 / T8-07.
Sửa: móc keydown pha bắt – bộ chọn đang mở → Esc đóng (dongMh), trả con trỏ về nút mở, chặn lan (không dừng lượt). Không đổi chữ,
bố cục, việc Esc dừng lượt khi không có hộp mở. Đo thật: bam_t807 ca escmh (Esc → đóng → bấm 01 lần mở lại).
"""
import re
import unittest

from kiemthu.ban0110 import kn_node


class KiemEscMh(unittest.TestCase):
    def setUp(self):
        self.js = kn_node.doc("app.js")
        i = self.js.index("// L-T807-ESCMH")
        self.moc = self.js[i:i + 900]

    def test_moc_pha_bat_dong_bo_chon(self):
        self.assertIn("ev.key === 'Escape' && MH.noi === 'chat'", self.moc)
        self.assertIn("ev.stopImmediatePropagation()", self.moc)                     # không tới bộ dừng lượt / bộ Esc chung
        self.assertIn("dongMh()", self.moc)                                           # MH.noi = null → bấm 01 lần là mở lại
        self.assertIn("$('#mh-chat .mh-nut')", self.moc)                              # con trỏ về nút mở
        self.assertIn("}, true)", self.moc)                                           # pha bắt: chạy trước bộ dừng lượt (2861)

    def test_dong_mh_dat_trang_thai_dong(self):
        m = re.search(r"function dongMh\(\) \{([^}]*)\}", self.js)
        self.assertIn("MH.noi = null", m.group(1))

    def test_khong_doi_bo_esc_chung_va_dung_luot(self):
        self.assertIn("if (ev.key === 'Escape') { dongHop(); dongTha(); ve(); } });", self.js)
        self.assertIn("if (ev.key !== 'Escape' || ev.defaultPrevented || S.tc !== 'dang' || !LUOT.id) return;", self.js)


if __name__ == "__main__":
    unittest.main()
