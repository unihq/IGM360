"""Bài kiểm 0.11.0 P18 T9-05 – bộ chọn mô hình dưới ô nhập (HC-P17-11 + L-C9-MHBANG; CDO 117.Sansang_T905, tiêu chí T905-1…13).

- T905-1, 2, 5: mở bằng Enter / Space (sự kiện click detail 0) → tiêu điểm vào ô "Tìm nguồn, mô hình…"; chuột / chạm (detail ≥ 1)
  giữ nguyên – không đưa tiêu điểm (tránh bật bàn phím ảo điện thoại). Esc về nút giữ như L-T807-ESCMH.
- T905-3: ô tìm có tiêu điểm – viền 1 px --xanh-chu + vòng 3 px như .lop .o-nhap:focus-within (CPO HOI-T905-BONG).
- T905-7: nút Gửi có tên "Gửi" (CHU_TC '20' [2] đã duyệt). T905-8: nút mô hình aria-haspopup + aria-expanded.
- T905-9…12 (L-C9-MHBANG): bảng neo mép phải khung ô nhập (.tc-duoi), đáy cách đỉnh nút 14 (CPO T905-11) – 01 quy tắc cho mọi khổ,
  không phụ thuộc độ rộng nút. Số đo phần tử thật: kichban_cto (Edge 1440 / 1024 / 390 × Sáng / Tối) – bài này giữ hợp đồng.
"""
import re
import unittest

from kiemthu.ban0110 import kn_node


def khoi_t905(html):
    i = html.index("/* 0.11.0 P18 T9-05 ")
    return html[i:html.index("/* het T9-05 */", i)]


def luat(css):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return [(m.group(1).strip(), m.group(2).strip()) for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css)]


class KiemT905(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = kn_node.doc("index.html")
        cls.app = kn_node.doc("app.js")
        cls.ds = dict(luat(khoi_t905(cls.html)))

    def test_bang_neo_phai_khung_khe_14(self):   # T905-9, 10, 11, 12
        self.assertEqual(self.ds["#p08 .tc-duoi"], "position:relative")
        self.assertEqual(self.ds["#p08 .tc-duoi>#mh-chat"], "position:static")
        self.assertEqual(self.ds["#p08 #mh-chat .mh-bang"], "left:auto;right:0;bottom:calc(100% + 14px)")
        self.assertIn('<div class="tc-duoi"><div class="mh-chon" id="mh-chat"></div></div>', self.html)   # bảng nằm trong .tc-duoi

    def test_giu_kich_thuoc_bang(self):   # T905-13: rộng 330, cao tối đa 440 / 380 như 7803f65
        self.assertIn(".mh-bang{position:absolute;bottom:38px;left:0;width:330px;max-height:440px;", self.html)
        self.assertIn(".mb .mh-bang{width:330px;max-width:calc(100vw - 24px);max-height:380px}", self.html)
        for t in self.ds.values():
            self.assertNotIn("width", t)
            self.assertNotIn("height", t)

    def test_vien_chon_o_tim(self):   # T905-3
        self.assertEqual(self.ds[".mh-tim:focus-within"], "border-color:var(--xanh-chu);box-shadow:0 0 0 3px rgba(var(--xanh-rgb),.2)")
        self.assertIn(".lop .o-nhap:focus-within{border-color:var(--xanh-chu);box-shadow:0 0 0 3px rgba(var(--xanh-rgb),.2)}", self.html)   # mẫu

    def test_khong_ma_mau_khong_chuyen_dong(self):
        k = khoi_t905(self.html)
        self.assertIsNone(re.search(r"#[0-9a-fA-F]{3,8}\b(?![-\w])", re.sub(r"#(p08|mh-chat)\b", "", k)))
        for cam in ("transition", "animation", "@keyframes", "border-left"):
            self.assertNotIn(cam, k)

    def test_nut_mo_hinh_bao_trang_thai(self):   # T905-8
        self.assertIn("""'" data-mhnut aria-haspopup="dialog" aria-expanded="' + (MH.noi === 'chat') + '" title="'""", self.app)

    def test_phim_dua_tieu_diem_vao_o_tim(self):   # T905-1, 2, 5
        i = self.app.index("  if ('mhnut' in d) { MH.noi = MH.noi === 'chat' ? null : 'chat';")
        doan = self.app[i:self.app.index("return; }", i)]
        self.assertIn("veNutMh();", doan)
        self.assertIn("if (MH.noi && ev.detail === 0) { const t = $('#mh-chat [data-mhtim]'); if (t && t.focus) t.focus(); }", doan)
        self.assertLess(doan.index("veNutMh();"), doan.index("ev.detail === 0"))   # ô tìm có sau khi vẽ bảng
        self.assertLess(doan.index("ev.detail === 0"), doan.index("await napDsMh(true)"))   # không chờ tải danh sách
        self.assertIn("dongMh(); const n = $('#mh-chat .mh-nut'); if (n && n.focus) n.focus(); }, true);", self.app)   # Esc về nút giữ nguyên

    def test_nut_gui_co_ten(self):   # T905-7
        self.assertIn("const gui = document.querySelector('[data-tc-gui]'); if (gui) gui.setAttribute('aria-label', CHU_TC['20'][2]);", self.app)
        self.assertIn('"Thêm tệp", "Ghi âm thành chữ", "Gửi",', self.app)   # chữ đã duyệt, 0 chữ mới
        self.assertIn("data-tc-gui", self.html)


if __name__ == "__main__":
    unittest.main()
