"""Bài kiểm 0.11.0 P18 T9-04 – khóa khung điện thoại (QĐ677; Quychuan 139, tiêu chí 20, 22; HC-P17-7 + LC-390-DAU; CDO
115.Doichieu_LC390 mục D, tiêu chí T904-1…6) + HC-P17-14 (a) tên cuộc #tc-tieude cắt "…" (Quychuan 132, 449, 450).

Gốc lỗi (CDO SANSANG-T904): điện thoại `.kh` min-height 100dvh + `#app.mb` đệm đáy 60 → trang = cửa sổ + 60, cả trang cuộn;
`.tc-than` cao theo nội dung → ô nhập chỉ dính đáy khi tin dài hơn màn. Sửa (chỉ CSS, chỉ điện thoại, chỉ màn cuộc đang mở –
#p08 hiện, không phải danh sách `.ds-mb`): `.kh` cao = cửa sổ − thanh tab, chuỗi flex min-height 0 xuống `.tc-than` cuộn trong
khối. JS không đổi: `vungCuon()` đã chọn `.tc-than` khi khối có thanh cuộn (app.js "SUA-H5").
Đo phần tử thật (24 ca 390 / 360 / 414 × 04 trạng thái × Sáng / Tối) bằng kichban_cto/bam_t904.py – bài này giữ hợp đồng CSS.
"""
import re
import unittest

from kiemthu.ban0110 import kn_node

KHOA = "body.dien-thoai #app.mb .kh:has(#p08:not([hidden]):not(.ds-mb))"


def khoi_t904(html):
    i = html.index("/* T9-04 ")
    return html[i:html.index("/* het T9-04 */", i)]


def luat(css):
    """[(bộ chọn, thân)] của khối CSS (đã bỏ chú thích)."""
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return [(m.group(1).strip(), m.group(2).strip()) for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css)]


class KiemKhoaKhung(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = kn_node.doc("index.html")
        cls.k = khoi_t904(cls.html)
        cls.ds = luat(cls.k)

    def than(self, chon):
        kq = [t for c, t in self.ds if c == chon]
        self.assertEqual(len(kq), 1, chon)
        return kq[0]

    def test_chi_dien_thoai_man_cuoc(self):
        # T904-6: mọi luật khung chỉ áp điện thoại + màn cuộc đang mở → 1440 / 1024 và danh sách cuộc (ds-mb) không đổi
        for c, _ in self.ds:
            for phan in c.split(","):
                phan = phan.strip()
                self.assertTrue(phan.startswith(KHOA) or phan == "#tc-tieude", phan)

    def test_kh_cao_bang_cua_so_tru_tab(self):
        # T904-1: trang = .kh + đệm đáy #app.mb 60 (thanh tab) = cửa sổ; min-height 100dvh cũ (dòng .dien-thoai #app.mb .kh) bị đè
        t = self.than(KHOA)
        self.assertIn("height:calc(100vh - var(--cao-tab,60px));height:calc(100dvh - var(--cao-tab,60px))", t)
        self.assertIn("min-height:0", t)
        self.assertIn(".dien-thoai #app.mb .kh{min-height:100vh;min-height:100dvh}", self.html)   # luật cũ giữ cho các màn khác
        self.assertIn(".dien-thoai #app.mb{padding-bottom:var(--cao-tab)}", self.html)

    def test_chuoi_flex_toi_vung_tin(self):
        # T904-3: chuỗi min-height 0 từ .kh xuống .tc-than; chỉ .tc-than cuộn
        self.assertIn("min-height:0", self.than(KHOA + " .vung"))
        t = self.than(KHOA + " .cuon-trong")
        for k in ("flex:1", "min-height:0", "display:flex", "flex-direction:column"):
            self.assertIn(k, t)
        for c in (KHOA + " #p08", KHOA + " #p08>.tc", KHOA + " #p08 .tc-giua"):   # .tc: lớp bọc .tc-trai + .tc-giua (đo 06/12: thiếu thì .tc-than 413 / #p08 728)
            t = self.than(c)
            self.assertIn("flex:1", t)
            self.assertIn("min-height:0", t)
        t = self.than(KHOA + " #p08 .tc-than")
        for k in ("flex:1 1 auto", "min-height:0", "overflow-y:auto"):
            self.assertIn(k, t)

    def test_tieu_de_cat_ba_cham(self):
        # HC-P17-14 (a): như .td8-dong .f1 (index.html) – tên cuộc cắt "…", không vẽ chồng nút mốc
        t = self.than("#tc-tieude")
        self.assertIn("overflow:hidden", t)
        self.assertIn("text-overflow:ellipsis", t)
        self.assertRegex(self.html, r'<b class="f1 nw" id="tc-tieude">')

    def test_khong_mau_khong_vach(self):
        self.assertNotRegex(self.k, r"#[0-9a-fA-F]{3,8}\b")                       # 0 mã màu ngoài :root
        self.assertNotIn("border-left", self.k)                                    # QĐ575
        self.assertNotIn("position:fixed", re.sub(r"/\*.*?\*/", "", self.k, flags=re.S))

    def test_js_vung_cuon_chon_tc_than(self):
        # Chỗ JS dựa vào: vùng cuộn thật = .tc-than khi khối có thanh cuộn (không đổi ở T9-04)
        js = kn_node.doc("app.js")
        self.assertIn("const vungCuon = () => { const c = $('.tc-than'); if (c && c.scrollHeight > c.clientHeight) return c;", js)


if __name__ == "__main__":
    unittest.main()
