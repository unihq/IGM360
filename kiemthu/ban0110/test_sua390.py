"""0.11.0 P16 sửa lỗi 390 (CPO QD747-T707 + SUA-390-MH44; CDO RA-COCHU-NHOM1). Căn cứ bản vẽ QĐ448 TC_thumuc_390, TC_menu_390;
Quychuan 5.19 (vùng bấm điện thoại ≥ 44); Quychuan dòng 110, 121 (06 cỡ chữ 28 / 20 / 16 / 14 / 13 / 12). Máy tính không đổi.

(a) Hàng ô lọc + nút thư mục màn danh sách 390 ở 24–366 (cha .tc-trai đệm 12 + lề .tc-loc 12) → 12–378 trùng ô tìm (CDO đo 0ed7052).
    CPO SUA390-THEM (TC_thumuc_390; Quychuan 447): hàng lọc 127–171 → 122–166 (cách nút Trò chuyện mới 10 = lề 4 + khe 6);
    ô tìm cao 38 (181–219) → 44 (176–220).
(b) Nút "Trò chuyện mới" màn danh sách 390 "không thấy" (ảnh CDO T709_ds_390): nút VẪN CÓ nhưng trang còn cuộn 60 px từ màn cuộc
    (CTO đo 519e5b1: html.scrollTop = 60, nút top 8 nằm dưới thanh trên 0–56). Có từ f6dbd4c (0.11.0 P14 cụm 5b, thêm p14MbDs) –
    không có ở 0.10.1. Sửa: điện thoại về màn danh sách thì cuộn trang về đầu ngay (behavior instant – cuộn mượt bị ngắt, kẹt 60).
(c) Nút chọn mô hình .mh-nut ở 390 cao 30 → 44.
(d) 02 cỡ chữ lệch sinh ở 0.11.0: .ht-nhan 11 → 12 (8bcedef P14); .xt-go-tieude 15 / 700 → 16 / 600 (1ea71ab P19).
"""
import re
import unittest

from kiemthu.ban0110 import kn_node


def luat(html, chon):
    """Mọi khối khai báo của đúng bộ chọn `chon` (khớp nguyên bộ chọn)."""
    return re.findall(r"(?:^|[}\n])\s*" + re.escape(chon) + r"\{([^}]*)\}", html)


def ham(js, ten):
    """Thân 01 hàm cấp đầu `function ten(...) { ... }` (đếm ngoặc)."""
    i = js.index("function " + ten + "(")
    j = js.index("{", i)
    sau, k = 0, j
    while True:
        if js[k] == "{":
            sau += 1
        elif js[k] == "}":
            sau -= 1
            if sau == 0:
                return js[j:k + 1]
        k += 1


class KiemSua390(unittest.TestCase):
    def setUp(self):
        self.html = kn_node.doc("index.html")
        self.js = kn_node.doc("app.js")

    def test_390a_hang_loc_tham_mep_o_tim(self):
        """(a) Điện thoại: .tc-loc bỏ lề trái phải (cha đã đệm 12) → 12–378 như ô tìm; máy tính giữ luật riêng."""
        self.assertEqual(luat(self.html, ".mb #p08 .tc-loc"), ["margin:4px 0 0"])   # nút 68–112 + khe 6 + lề 4 → 122
        self.assertEqual(luat(self.html, "#app:not(.mb) #p08 .tc-loc"), ["margin:9px 12px 0"])
        self.assertIn(".mb #p08.ds-mb .tc-trai{display:flex;width:100%;border:0;padding:12px 12px 0;gap:6px}", self.html)

    def test_390a_o_tim_44(self):
        """(a) Điện thoại: ô tìm cao 44 (Quychuan 447); lề .tim 4 + khe 6 → 176–220; máy tính giữ 40, .tim dùng chung giữ 38."""
        self.assertEqual(luat(self.html, ".mb #p08 #tc-tim"), ["height:44px"])
        self.assertEqual(luat(self.html, ".tim"), ["height:38px;margin:4px 0 6px"])
        self.assertEqual(luat(self.html, "#app:not(.mb) #p08 #tc-tim"), ["flex:none;height:40px;margin:9px 12px 6px;width:auto"])

    def test_390b_ve_danh_sach_cuon_dau(self):
        """(b) p14MbDs(true) ở điện thoại cuộn trang về đầu – nút "Trò chuyện mới" không nằm dưới thanh trên; máy tính không cuộn."""
        than = ham(self.js, "p14MbDs")
        self.assertIn("if (P14.mbDs && $('#app.mb')) window.scrollTo({top: 0, behavior: 'instant'});", than)   # cuộn mượt bị ngắt khi vẽ lại danh sách (CTO đo: 344 → 60)
        self.assertEqual(than.count("scrollTo"), 1)
        # Theo đáy (T7-06 PD57) không kéo trang khi điện thoại đang ở màn danh sách (CTO đo: ResizeObserver đưa 0 → 60); máy tính giữ.
        self.assertIn("const cuonDsMb = () => typeof P14 === 'object' && P14.mbDs && !!$('#app.mb');", self.js)
        self.assertIn("if (CU.theo && !(typeof P14 === 'object' && P14.dangTin) && !cuonDsMb()) { const c = vungCuon(); if (c) c.scrollTop = c.scrollHeight; }",
                      self.js)
        day = ham(self.js, "cuonDay")
        self.assertLess(day.index("if (cuonDsMb()) return;"), day.index("if (CU.theo) { if (c) c.scrollTop = c.scrollHeight; }"))
        self.assertGreater(day.index("if (cuonDsMb()) return;"), day.index("if (ep) { CU.theo = true; CU.moi = false; }"))   # trạng thái vẫn ghi

    def test_390c_nut_mo_hinh_44(self):
        """(c) Điện thoại: nút chọn mô hình cao 44, bo tròn 22 (nửa chiều cao như bản gốc 30 / 15); máy tính giữ 24 (QĐ751)."""
        self.assertEqual(luat(self.html, ".mb .mh-nut"), ["height:44px;border-radius:22px"])
        self.assertEqual(luat(self.html, "#app:not(.mb) .tc-duoi .mh-nut"), ["height:24px;padding:0 8px"])
        self.assertIn(".mh-nut{height:30px;padding:0 10px;border:1px solid var(--ke);border-radius:15px;", self.html)

    def test_390d_co_chu_nhom1(self):
        """(d) 02 cỡ chữ sinh ở 0.11.0 về 06 cỡ chuẩn: .ht-nhan 12; .xt-go-tieude 16 / 600."""
        self.assertEqual(luat(self.html, ".ht-nhan"),
                         ["flex:none;font-size:12px;color:var(--phu);border:1px solid var(--ke);border-radius:999px;padding:0 6px"])
        self.assertEqual(luat(self.html, ".xt-go-tieude"), ["font-size:16px;font-weight:600;color:var(--chu)"])


if __name__ == "__main__":
    unittest.main()
